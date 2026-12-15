"""The night: a near-black blue world with a faint violet city glow low in the sky and dim
clouds catching it, a dim cold moon, and a faint fill from the sky's slot.

The world is `atmos.world`. The moon `atmos.moon` (a sun lamp, `cpm_module_light = "sky"`)
grazes the upper floors and the roofs; the fill `atmos.fill` (a weak sun from straight above,
`cpm_module_light = "fill"`) keeps the canyon's floor and forms from black where no lamp
reaches. Neither lights the fog (`visible_volume_scatter` off: a lit haze is a grey veil over
the whole frame; the fog is lit by the neon and the lamps, where the halos belong; the world
does not light it either) nor the
atmosphere's own objects (light linking excludes `CPM_atmos`: a broad light on the rain turns
it into a curtain, AGENTS.md).
"""
import math

import bpy

from cpm.core import palette, render
from cpm.core.materials import sock
from cpm.core.scene import tag

ZENITH = "#05051a"
HORIZON = "#241b44"
"""The skyglow near the horizon: violet-blue, the city's light on the cloud base. Seen up the
alley's slot the sky must stay a shade lighter than the buildings' unlit walls, or the
skyline's steps do not read (the first sky, the neighbour's #020309 zenith, did not)."""
CLOUD = "#3a2c5e"
MOON_COLOR = "#9db4ff"
MOON_ENERGY = 0.12
"""W/m^2: a moonlit night, enough to model the roofs and the upper floors' edges."""
FILL_COLOR = "#5a66a8"
FILL_ENERGY = 0.012
"""W/m^2 from straight above: the sky's slot, faint."""
UNLIT = "atmos.unlit"
"""The light-linking collection: CPM_atmos as an excluded child (the objects stay in one
collection, which `rebuild-from-source` requires)."""


def build_world(ctx):
    name = ctx.name("world")
    w = bpy.data.worlds.get(name) or bpy.data.worlds.new(name)
    nt = w.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_WORLD":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    L = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs["Vector"])
    # height in the sky: 1 at the horizon, 0 high up (a glow that hugs the rooftops)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value = 0.85
    mr.inputs["From Max"].default_value = -0.02
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    L.new(sep.outputs["Z"], mr.inputs["Value"])
    # clouds: a broad noise on the direction, lit mostly where the glow is
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.2
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.55
    L.new(tc.outputs["Generated"], noise.inputs["Vector"])
    cl = nt.nodes.new("ShaderNodeMapRange")
    cl.inputs["From Min"].default_value = 0.45
    cl.inputs["From Max"].default_value = 0.72
    L.new(noise.outputs["Fac"], cl.inputs["Value"])
    sky = nt.nodes.new("ShaderNodeMix")
    sky.data_type = "RGBA"
    L.new(mr.outputs["Result"], sock(sky.inputs, "Factor_Float"))
    sock(sky.inputs, "A_Color").default_value = palette.rgba(ZENITH)
    sock(sky.inputs, "B_Color").default_value = palette.rgba(HORIZON)
    cf = nt.nodes.new("ShaderNodeMath")
    cf.operation = "MULTIPLY"
    L.new(cl.outputs["Result"], cf.inputs[0])
    cg = nt.nodes.new("ShaderNodeMath")
    cg.operation = "MULTIPLY_ADD"
    cg.inputs[1].default_value = 0.7
    cg.inputs[2].default_value = 0.3
    L.new(mr.outputs["Result"], cg.inputs[0])
    L.new(cg.outputs[0], cf.inputs[1])
    clouds = nt.nodes.new("ShaderNodeMix")
    clouds.data_type = "RGBA"
    clouds.blend_type = "SCREEN"
    L.new(cf.outputs[0], sock(clouds.inputs, "Factor_Float"))
    L.new(sock(sky.outputs, "Result_Color"), sock(clouds.inputs, "A_Color"))
    sock(clouds.inputs, "B_Color").default_value = palette.rgba(CLOUD)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    L.new(sock(clouds.outputs, "Result_Color"), bg.inputs["Color"])
    L.new(bg.outputs["Background"], out.inputs["Surface"])
    w.color = palette.linear(ZENITH)
    # the sky does not light the fog: over the open street a sky-lit haze is a blue veil that
    # hangs behind the rain like a curtain (seen in the wok view, T08 Surprises)
    w.cycles_visibility.scatter = False
    ctx.scene.world = w
    return w


def unlit_collection(ctx):
    """The receiver collection that keeps a light off the atmosphere's own objects."""
    c = bpy.data.collections.get(UNLIT)
    if c is None:
        c = bpy.data.collections.new(UNLIT)
        c.children.link(ctx.collection)
        for ch in c.collection_children:
            ch.light_linking.link_state = "EXCLUDE"
    return c


def _sun(ctx, name, energy, color, angle, location, target, what):
    lt = bpy.data.lights.new(ctx.name(name), "SUN")
    lt.energy = energy
    lt.color = palette.linear(color)
    lt.angle = math.radians(angle)
    o = bpy.data.objects.new(ctx.name(name), lt)
    ctx.link(o)
    o.location = location
    render.look_at(o, target)
    o.visible_volume_scatter = False
    o.light_linking.receiver_collection = unlit_collection(ctx)
    tag(o, "cpm_module_light", what)
    return o


def build(ctx):
    w = build_world(ctx)
    # high over the street end and a little south: it rims the north face's upper floors
    moon = _sun(ctx, "moon", MOON_ENERGY, MOON_COLOR, 0.8, (-40.0, -30.0, 60.0), (30.0, 2.0, 0.0), "sky")
    fill = _sun(ctx, "fill", FILL_ENERGY, FILL_COLOR, 12.0, (48.0, 0.0, 60.0), (48.0, 0.3, 0.0), "fill")
    fill.data.use_shadow = True
    return w, moon, fill
