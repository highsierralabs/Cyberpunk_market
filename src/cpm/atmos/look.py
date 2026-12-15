"""The look: AgX, and the compositor node group `atmos.look` set as
`scene.compositing_node_group` (Blender 5: no `scene.use_nodes`).

Render Layers -> Glare (Bloom: the neon bleeds into the haze) -> colour grade (the dark end
pulled toward deep blue and violet, the bright end kept warm and a little magenta) -> a touch
more saturation (AgX desaturates bright neon; this gives some of it back) -> vignette (a radial
falloff from the Image Coordinates node, the same at any resolution) -> Group Output.

`core.render.configure` resets the view's look to None and the exposure to 0, so the whole
grade lives here (AGENTS.md). Resolution and samples are the stills' and the film's (T09,
T10); this sets only the view transform and what the atmosphere needs to render right:
transparent bounces for the rain, steam cards and holograms stacked in a ray.
"""
import bpy

from cpm.core.materials import sock

BLOOM_THRESHOLD = 0.8
BLOOM_STRENGTH = 0.55
BLOOM_SIZE = 0.6
VIGNETTE_INNER = 0.5
VIGNETTE_OUTER = 1.45
VIGNETTE_EDGE = 0.55
"""What the corners keep of their light."""
SHADOW_TINT = (0.86, 0.9, 1.12)
"""Multiplier on the dark end: red and green pulled down, blue kept: deep blue-violet shadows."""
HIGHLIGHT_TINT = (1.05, 0.96, 1.03)
"""Multiplier on the bright end: green pulled down a little: warm magenta highlights."""
KEY = (0.01, 0.5)
"""Luminance (scene linear) over which the grade moves from the shadow tint to the highlight's."""
SATURATION = 1.2
TRANSPARENT_BOUNCES = 48


def _menu(node, socket, value):
    s = node.inputs[socket]
    try:
        s.default_value = value
    except TypeError as ex:
        raise ValueError("%s.%s refused %r: %s" % (node.bl_idname, socket, value, ex))


def build_compositor(ctx):
    name = ctx.name("look")
    old = bpy.data.node_groups.get(name)
    if old is not None:
        bpy.data.node_groups.remove(old)
    ng = bpy.data.node_groups.new(name, "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    N, L = ng.nodes, ng.links
    x = [0]

    def new(kind):
        n = N.new(kind)
        n.location = (x[0], 0)
        x[0] += 220
        return n

    rl = new("CompositorNodeRLayers")
    rl.scene = ctx.scene
    glare = new("CompositorNodeGlare")
    glare.name = "atmos_bloom"
    _menu(glare, "Type", "Bloom")
    _menu(glare, "Quality", "High")
    glare.inputs["Threshold"].default_value = BLOOM_THRESHOLD
    glare.inputs["Strength"].default_value = BLOOM_STRENGTH
    glare.inputs["Size"].default_value = BLOOM_SIZE
    L.new(rl.outputs["Image"], glare.inputs["Image"])

    # grade: a luminance key picks shadows from highlights; each end gets its tint
    bw = new("CompositorNodeRGBToBW")
    L.new(glare.outputs["Image"], bw.inputs[0])
    key = new("ShaderNodeMapRange")
    key.interpolation_type = "SMOOTHSTEP"
    key.inputs["From Min"].default_value = KEY[0]
    key.inputs["From Max"].default_value = KEY[1]
    L.new(bw.outputs[0], key.inputs["Value"])
    tint = new("ShaderNodeMix")
    tint.data_type = "RGBA"
    L.new(key.outputs["Result"], sock(tint.inputs, "Factor_Float"))
    sock(tint.inputs, "A_Color").default_value = SHADOW_TINT + (1.0,)
    sock(tint.inputs, "B_Color").default_value = HIGHLIGHT_TINT + (1.0,)
    graded = new("ShaderNodeMix")
    graded.data_type = "RGBA"
    graded.blend_type = "MULTIPLY"
    graded.clamp_result = False
    sock(graded.inputs, "Factor_Float").default_value = 1.0
    L.new(glare.outputs["Image"], sock(graded.inputs, "A_Color"))
    L.new(sock(tint.outputs, "Result_Color"), sock(graded.inputs, "B_Color"))
    hs = new("CompositorNodeHueSat")
    hs.name = "atmos_saturation"
    hs.inputs["Saturation"].default_value = SATURATION
    L.new(sock(graded.outputs, "Result_Color"), hs.inputs["Image"])

    # vignette: 1 in the middle, VIGNETTE_EDGE in the corners
    co = new("CompositorNodeImageCoordinates")
    L.new(hs.outputs["Image"], co.inputs["Image"])
    ln = new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    L.new(co.outputs["Normalized"], ln.inputs[0])
    vg = new("ShaderNodeMapRange")
    vg.interpolation_type = "SMOOTHSTEP"
    vg.inputs["From Min"].default_value = VIGNETTE_INNER
    vg.inputs["From Max"].default_value = VIGNETTE_OUTER
    vg.inputs["To Min"].default_value = 1.0
    vg.inputs["To Max"].default_value = VIGNETTE_EDGE
    L.new(ln.outputs["Value"], vg.inputs["Value"])
    vig = new("ShaderNodeMix")
    vig.data_type = "RGBA"
    vig.blend_type = "MULTIPLY"
    vig.clamp_result = False
    sock(vig.inputs, "Factor_Float").default_value = 1.0
    L.new(hs.outputs["Image"], sock(vig.inputs, "A_Color"))
    gray = new("CompositorNodeCombineColor")
    for ch in ("Red", "Green", "Blue"):
        L.new(vg.outputs["Result"], gray.inputs[ch])
    gray.inputs["Alpha"].default_value = 1.0
    L.new(gray.outputs[0], sock(vig.inputs, "B_Color"))

    go = new("NodeGroupOutput")
    L.new(sock(vig.outputs, "Result_Color"), go.inputs[0])
    ctx.scene.compositing_node_group = ng
    ctx.scene.render.use_compositing = True
    return ng


def build(ctx):
    sc = ctx.scene
    try:
        sc.view_settings.view_transform = "AgX"
    except TypeError as ex:
        print("[atmos] AgX refused: %s" % ex)
    if hasattr(sc, "cycles"):
        sc.cycles.transparent_max_bounces = max(sc.cycles.transparent_max_bounces, TRANSPARENT_BOUNCES)
    return build_compositor(ctx)
