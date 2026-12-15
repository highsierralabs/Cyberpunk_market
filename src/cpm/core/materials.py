"""The shared material factory. Every factory is get-or-create by name: a second call with
a name that exists returns that material unchanged, whatever its other arguments, so two
modules asking for the shared neon of one colour get one material.

Shared materials are named `core.<...>` (made when `name` is left out). A module's own
material passes its prefixed name (`ctx.name("tile")` -> "food.tile").

Kit nodes carry fixed names (node names are not localised when set by a script): the
image node `cpm_tex`, the emission node `cpm_emission`, the hologram's frame index Value
node `cpm_frame`, the BSDF `cpm_bsdf`. Every image node uses Closest interpolation.

No Python drivers, ever: animation is keyframed through `core.anim`.

Adapted from Cyberpunk_building (MIT), src/cpb/core/materials.py, 2026-12-14.
"""
import bpy

from . import anim, palette, pixel

NODE_TEX = "cpm_tex"
NODE_EMISSION = "cpm_emission"
NODE_FRAME = "cpm_frame"
NODE_BSDF = "cpm_bsdf"


# ----------------------------------------------------------------------------- helpers


def _existing(name):
    return bpy.data.materials.get(name)


def _new(name):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        bsdf.name = NODE_BSDF
    return m


def _output(nt):
    return next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")


def _bsdf(mat):
    return mat.node_tree.nodes.get(NODE_BSDF) or next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _strip(mat):
    """Remove the default Principled BSDF; return (node_tree, output node)."""
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    return nt, _output(nt)


def _hexname(c):
    if isinstance(c, str):
        return palette.hex_of(c)[1:]
    return "%02x%02x%02x" % tuple(int(round(max(0.0, min(1.0, v)) * 255)) for v in c[:3])


def _lin(c):
    """Linear RGBA from a palette name / hex (sRGB) or an (r, g, b[, a]) linear tuple."""
    if isinstance(c, str):
        return palette.rgba(c)
    c = tuple(float(v) for v in c)
    return c if len(c) == 4 else c + (1.0,)


def sock(sockets, identifier):
    """A node socket by its identifier (names repeat across a Mix node's data types)."""
    return next(x for x in sockets if x.identifier == identifier)


def image_node(nt, image, name=NODE_TEX, location=(-400, 0)):
    """An Image Texture node for image in node tree nt, Closest interpolation."""
    t = nt.nodes.new("ShaderNodeTexImage")
    t.name = name
    t.image = image
    t.interpolation = pixel.INTERPOLATION
    t.location = location
    return t


def texture_size(mat):
    """(w, h) of the material's `cpm_tex` image (or its first image node), or None."""
    if mat is None or mat.node_tree is None:
        return None
    n = mat.node_tree.nodes.get(NODE_TEX)
    if n is None:
        n = next((x for x in mat.node_tree.nodes if x.type == "TEX_IMAGE" and x.image), None)
    if n is None or n.image is None:
        return None
    return tuple(n.image.size)


def emission_socket(mat):
    """The Strength input of the material's `cpm_emission` node (to flicker it), or None."""
    n = mat.node_tree.nodes.get(NODE_EMISSION) if mat and mat.node_tree else None
    return n.inputs["Strength"] if n is not None else None


def frame_socket(mat):
    """The output socket of a hologram's frame index node `cpm_frame`, or None."""
    n = mat.node_tree.nodes.get(NODE_FRAME) if mat and mat.node_tree else None
    return n.outputs[0] if n is not None else None


def is_emissive(mat, threshold=0.5):
    """True when a material emits: an Emission node with strength above threshold, or a
    Principled BSDF with Emission Strength above threshold and a non-black colour."""
    if mat is None or mat.node_tree is None:
        return False
    for n in mat.node_tree.nodes:
        if n.type == "EMISSION":
            s = n.inputs["Strength"]
            if s.is_linked or s.default_value > threshold:
                return True
        if n.type == "BSDF_PRINCIPLED":
            s = n.inputs["Emission Strength"]
            c = n.inputs["Emission Color"]
            if (s.is_linked or s.default_value > threshold) and (c.is_linked or max(c.default_value[:3]) > 0):
                return True
    return False


# ----------------------------------------------------------------------------- factories


def plain(name, color, roughness=0.7, metallic=0.0):
    """A flat-coloured Principled material (for small parts too small for a texture)."""
    m = _existing(name)
    if m:
        return m
    m = _new(name)
    b = _bsdf(m)
    b.inputs["Base Color"].default_value = _lin(color)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = metallic
    m.diffuse_color = _lin(color)
    return m


def pixel_surface(name, image, roughness=0.8, metallic=0.0, emission_image=None,
                  emission_strength=0.0, roughness_image=None, alpha=False):
    """A Principled surface wearing a pixel texture (Closest), on the object's UVs.

    emission_image + emission_strength: a second image (e.g. lit windows) that glows.
    roughness_image: a Non-Color mask mapped to roughness 0.05 .. roughness.
    alpha: use the image's alpha as the surface's alpha (cut-outs).
    """
    m = _existing(name)
    if m:
        return m
    m = _new(name)
    nt = m.node_tree
    b = _bsdf(m)
    t = image_node(nt, image)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if alpha:
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = metallic
    if roughness_image is not None:
        rt = image_node(nt, roughness_image, name="cpm_rough", location=(-400, -300))
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 0.05
        mr.inputs["To Max"].default_value = roughness
        nt.links.new(rt.outputs["Color"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    if emission_image is not None:
        et = image_node(nt, emission_image, name="cpm_emit_tex", location=(-400, -600))
        nt.links.new(et.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emission_strength
    return m


def neon(color, strength=30.0, name=None):
    """A neon tube: pure emission of `color` (palette name, hex, or linear tuple).

    With no name the material is shared: `core.neon.<hex>.<strength>`, one per colour and
    strength. Give a module name for a neon of your own (e.g. one to flicker with
    `anim.flicker(emission_socket(mat), "default_value", seed)`).
    """
    name = name or "core.neon.%s.%g" % (_hexname(color), strength)
    m = _existing(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    nt, out = _strip(m)
    e = nt.nodes.new("ShaderNodeEmission")
    e.name = NODE_EMISSION
    e.inputs["Color"].default_value = _lin(color)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs["Emission"], out.inputs["Surface"])
    m.diffuse_color = _lin(color)
    m["cpm_neon_color"] = _hexname(color)
    return m


def neon_flicker(name, color, seed, kind="buzz", strength=30.0, off=0.03):
    """A module's own neon whose strength flickers over the loop (`anim.flicker_pattern`)."""
    m = _existing(name)
    if m:
        return m
    m = neon(color, strength, name=name)
    anim.flicker(emission_socket(m), "default_value", seed, kind=kind, on=strength, off=strength * off)
    return m


def glass(name=None, tint="#e8f0f4", roughness=0.03, ior=1.45):
    """Clear glass (Transmission Weight 1). Shared `core.glass` when name is left out; tag
    the pane objects `cpm_glass`."""
    name = name or "core.glass"
    m = _existing(name)
    if m:
        return m
    m = _new(name)
    b = _bsdf(m)
    b.inputs["Base Color"].default_value = _lin(tint)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = ior
    m.diffuse_color = (0.6, 0.7, 0.8, 0.3)
    return m


def metal(name=None, color="steel", roughness=0.35, image=None):
    """Metal: Metallic 1 with a colour or a pixel texture. Shared `core.metal.<hex>` when
    name is left out and no image is given."""
    if name is None:
        if image is not None:
            raise ValueError("a textured metal needs a module name")
        name = "core.metal.%s" % _hexname(color)
    m = _existing(name)
    if m:
        return m
    m = _new(name)
    nt = m.node_tree
    b = _bsdf(m)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = roughness
    if image is not None:
        t = image_node(nt, image)
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = _lin(color)
    return m


def wet_ground(name, image, puddle_mask=None, roughness_dry=0.6, roughness_wet=0.03, wet_darken=0.55):
    """Wet ground: a pixel texture whose puddles (white in the Non-Color mask) are dark and
    nearly mirror-smooth, so they reflect the neon. Marked `cpm_wet` for the checks."""
    m = _existing(name)
    if m:
        return m
    m = _new(name)
    nt = m.node_tree
    b = _bsdf(m)
    t = image_node(nt, image)
    b.inputs["Roughness"].default_value = roughness_dry
    if puddle_mask is None:
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = (roughness_dry + roughness_wet) / 2
    else:
        pt = image_node(nt, puddle_mask, name="cpm_puddles", location=(-400, -300))
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = roughness_dry
        mr.inputs["To Max"].default_value = roughness_wet
        nt.links.new(pt.outputs["Color"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        nt.links.new(pt.outputs["Color"], sock(mix.inputs, "Factor_Float"))
        nt.links.new(t.outputs["Color"], sock(mix.inputs, "A_Color"))
        sock(mix.inputs, "B_Color").default_value = (wet_darken, wet_darken, wet_darken, 1.0)
        nt.links.new(sock(mix.outputs, "Result_Color"), b.inputs["Base Color"])
    m["cpm_wet"] = True
    return m


def emissive_backdrop(name, image, strength=1.0):
    """A flat picture that glows by itself: room backdrops behind windows, menu boards,
    screens. Emission from the image (Closest) at `strength`."""
    m = _existing(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    nt, out = _strip(m)
    t = image_node(nt, image)
    e = nt.nodes.new("ShaderNodeEmission")
    e.name = NODE_EMISSION
    e.inputs["Strength"].default_value = strength
    nt.links.new(t.outputs["Color"], e.inputs["Color"])
    nt.links.new(e.outputs["Emission"], out.inputs["Surface"])
    return m


def _check_sequence(frames, seq, hold):
    if any(not 0 <= s < frames for s in seq):
        raise ValueError("a sequence index is outside 0..%d" % (frames - 1))
    if (len(seq) * hold) == 0 or anim.LOOP_FRAMES % (len(seq) * hold):
        raise ValueError("len(sequence) * hold = %d does not divide the loop (%d)" % (len(seq) * hold, anim.LOOP_FRAMES))


def _sprite_vector(nt, frames, seq):
    """Nodes that pick sprite frame `cpm_frame` out of a sheet of `frames` frames side by
    side, on the object's UVs (0..1 over the panel). Returns (the frame index Value node, the
    image Vector output socket, the UV's SeparateXYZ node)."""
    L = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["UV"], sep.inputs["Vector"])
    clamp = nt.nodes.new("ShaderNodeClamp")
    clamp.inputs["Min"].default_value = 0.0
    clamp.inputs["Max"].default_value = 0.9999
    L.new(sep.outputs["X"], clamp.inputs["Value"])
    val = nt.nodes.new("ShaderNodeValue")
    val.name = NODE_FRAME
    val.label = "frame index"
    val.outputs[0].default_value = float(seq[0])
    fl = nt.nodes.new("ShaderNodeMath")
    fl.operation = "FLOOR"
    L.new(val.outputs[0], fl.inputs[0])
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    L.new(clamp.outputs["Result"], add.inputs[0])
    L.new(fl.outputs[0], add.inputs[1])
    div = nt.nodes.new("ShaderNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = float(frames)
    L.new(add.outputs[0], div.inputs[0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    L.new(div.outputs[0], comb.inputs["X"])
    L.new(sep.outputs["Y"], comb.inputs["Y"])
    return val, comb.outputs["Vector"], sep


def hologram(name, image, frames, hold=3, sequence=None, strength=6.0, tint="#ffffff",
             scanlines=90.0, opacity=1.0):
    """A hologram: a sprite sheet (`pixel.SpriteSheet`, frames side by side) played by a
    keyframed frame index, emissive where the sheet is opaque and see-through elsewhere,
    with horizontal scanlines.

    frames: sprite frames in the sheet. sequence: the order to play them (default 0 ..
    frames-1). hold: loop frames each sprite frame shows (3 = 8 sprite frames a second).
    len(sequence) * hold must divide the loop (288). The index lives in the Value node
    `cpm_frame`, keyed CONSTANT with a Cycles modifier through `core.anim.stepped`.
    scanlines: lines across the panel's height (0 for none). The panel's UVs span 0..1.
    """
    m = _existing(name)
    if m:
        return m
    seq = list(range(frames)) if sequence is None else list(sequence)
    _check_sequence(frames, seq, hold)
    m = bpy.data.materials.new(name)
    nt, out = _strip(m)
    L = nt.links
    val, vec, sep = _sprite_vector(nt, frames, seq)
    tex = image_node(nt, image)
    L.new(vec, tex.inputs["Vector"])
    tint_mix = nt.nodes.new("ShaderNodeMix")
    tint_mix.data_type = "RGBA"
    tint_mix.blend_type = "MULTIPLY"
    sock(tint_mix.inputs, "Factor_Float").default_value = 1.0
    L.new(tex.outputs["Color"], sock(tint_mix.inputs, "A_Color"))
    sock(tint_mix.inputs, "B_Color").default_value = _lin(tint)
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = NODE_EMISSION
    em.inputs["Strength"].default_value = strength
    L.new(sock(tint_mix.outputs, "Result_Color"), em.inputs["Color"])
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    fac.use_clamp = True
    L.new(tex.outputs["Alpha"], fac.inputs[0])
    fac.inputs[1].default_value = opacity
    last = fac
    if scanlines > 0:
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = scanlines * 6.2831853
        L.new(sep.outputs["Y"], mul.inputs[0])
        sn = nt.nodes.new("ShaderNodeMath")
        sn.operation = "SINE"
        L.new(mul.outputs[0], sn.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = -1.0
        mr.inputs["From Max"].default_value = 1.0
        mr.inputs["To Min"].default_value = 0.45
        mr.inputs["To Max"].default_value = 1.0
        L.new(sn.outputs[0], mr.inputs["Value"])
        f2 = nt.nodes.new("ShaderNodeMath")
        f2.operation = "MULTIPLY"
        f2.use_clamp = True
        L.new(fac.outputs[0], f2.inputs[0])
        L.new(mr.outputs["Result"], f2.inputs[1])
        last = f2
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    L.new(last.outputs[0], mix.inputs[0])
    L.new(tr.outputs[0], mix.inputs[1])
    L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    m["cpm_hologram_frames"] = int(frames)
    anim.stepped(val.outputs[0], "default_value", [float(s) for s in seq], hold=hold)
    return m


def screen(name, image, frames, hold=3, sequence=None, strength=2.0, glass_roughness=0.25):
    """An animated pixel screen (a monitor, a menu board, a small display): a sprite sheet
    (`pixel.SpriteSheet`) played by a keyframed frame index like `hologram`, but opaque: a dark
    glossy glass whose emission is the current frame.

    frames, hold, sequence: as `hologram` (len(sequence) * hold divides the loop). The index is
    the Value node `cpm_frame`; the BSDF `cpm_bsdf` carries the emission (Emission Strength
    `strength`), so `is_emissive` is true. The panel's UVs span 0..1 (geom.panel's "fit").
    Marked `cpm_screen_frames`.
    """
    m = _existing(name)
    if m:
        return m
    seq = list(range(frames)) if sequence is None else list(sequence)
    _check_sequence(frames, seq, hold)
    m = _new(name)
    nt = m.node_tree
    b = _bsdf(m)
    val, vec, _ = _sprite_vector(nt, frames, seq)
    tex = image_node(nt, image)
    nt.links.new(vec, tex.inputs["Vector"])
    b.inputs["Base Color"].default_value = (0.01, 0.012, 0.015, 1.0)
    b.inputs["Roughness"].default_value = glass_roughness
    nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = strength
    m["cpm_screen_frames"] = int(frames)
    anim.stepped(val.outputs[0], "default_value", [float(s) for s in seq], hold=hold)
    return m


NODE_DENSITY = "cpm_density"
NODE_PHASE = "cpm_phase"


def steam(name=None, color="steam", density=0.6, strength=0.25, seed=0, breaths=2, drift=3, texels=24):
    """Steam or smoke on a card: a soft transparent sheet whose density moves with the loop.

    Apply it to an upright panel with UVs 0..1 (geom.panel's "fit"), v up: it fades in from
    the bottom, out toward the top and at both sides, and its body is a 4D noise whose W
    drifts back and forth `drift` times a loop (the Value node `cpm_phase`, keyed by
    `anim.wave`), while its overall density breathes `breaths` times a loop around `density`
    (the Value node `cpm_density`). Translucent (lit from behind, it glows) plus a little
    emission of `color`, mixed with Transparent. texels: the card's UVs are snapped to a grid
    of this many cells across (and up), so the steam is drawn in blocks like the pixel
    textures (0 for smooth). Shared `core.steam.<hex>.<seed>` when name is left out; seed
    varies the noise between cards. Marked `cpm_steam`. No image node.
    """
    name = name or "core.steam.%s.%d" % (_hexname(color), seed)
    m = _existing(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    nt, out = _strip(m)
    L = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord")
    uv = tc.outputs["UV"]
    if texels:
        snap = nt.nodes.new("ShaderNodeVectorMath")
        snap.operation = "SNAP"
        snap.inputs[1].default_value = (1.0 / texels, 1.0 / texels, 1.0)
        L.new(uv, snap.inputs[0])
        uv = snap.outputs["Vector"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(uv, sep.inputs["Vector"])
    # shape: rise from v 0 to 0.15, fall from 0.45 to 1; fall off to both sides
    up = nt.nodes.new("ShaderNodeMapRange")
    up.inputs["From Min"].default_value, up.inputs["From Max"].default_value = 0.0, 0.15
    L.new(sep.outputs["Y"], up.inputs["Value"])
    down = nt.nodes.new("ShaderNodeMapRange")
    down.inputs["From Min"].default_value, down.inputs["From Max"].default_value = 1.0, 0.45
    L.new(sep.outputs["Y"], down.inputs["Value"])
    side = nt.nodes.new("ShaderNodeMath")
    side.operation = "PINGPONG"
    side.inputs[1].default_value = 0.5
    L.new(sep.outputs["X"], side.inputs[0])
    sidek = nt.nodes.new("ShaderNodeMath")
    sidek.operation = "MULTIPLY"
    sidek.use_clamp = True
    sidek.inputs[1].default_value = 3.0
    L.new(side.outputs[0], sidek.inputs[0])
    shape = nt.nodes.new("ShaderNodeMath")
    shape.operation = "MULTIPLY"
    L.new(up.outputs["Result"], shape.inputs[0])
    L.new(down.outputs["Result"], shape.inputs[1])
    shape2 = nt.nodes.new("ShaderNodeMath")
    shape2.operation = "MULTIPLY"
    L.new(shape.outputs[0], shape2.inputs[0])
    L.new(sidek.outputs[0], shape2.inputs[1])
    # body: 4D noise drifting with the loop
    phase = nt.nodes.new("ShaderNodeValue")
    phase.name = NODE_PHASE
    phase.label = "noise phase"
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = 2.5
    noise.inputs["Detail"].default_value = 2.0
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Location"].default_value = (float(seed) * 3.7, float(seed) * 1.3, 0.0)
    mapping.inputs["Scale"].default_value = (1.0, 2.0, 1.0)
    L.new(uv, mapping.inputs["Vector"])
    L.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    L.new(phase.outputs[0], noise.inputs["W"])
    body = nt.nodes.new("ShaderNodeMapRange")
    body.inputs["From Min"].default_value, body.inputs["From Max"].default_value = 0.4, 0.75
    L.new(noise.outputs["Fac"], body.inputs["Value"])
    dens = nt.nodes.new("ShaderNodeValue")
    dens.name = NODE_DENSITY
    dens.label = "density"
    f1 = nt.nodes.new("ShaderNodeMath")
    f1.operation = "MULTIPLY"
    L.new(shape2.outputs[0], f1.inputs[0])
    L.new(body.outputs["Result"], f1.inputs[1])
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    fac.use_clamp = True
    L.new(f1.outputs[0], fac.inputs[0])
    L.new(dens.outputs[0], fac.inputs[1])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tl.inputs["Color"].default_value = _lin(color)
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = NODE_EMISSION
    em.inputs["Color"].default_value = _lin(color)
    em.inputs["Strength"].default_value = strength
    addn = nt.nodes.new("ShaderNodeAddShader")
    L.new(tl.outputs[0], addn.inputs[0])
    L.new(em.outputs[0], addn.inputs[1])
    mix = nt.nodes.new("ShaderNodeMixShader")
    L.new(fac.outputs[0], mix.inputs[0])
    L.new(tr.outputs[0], mix.inputs[1])
    L.new(addn.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    m.diffuse_color = _lin(color)[:3] + (0.3,)
    m["cpm_steam"] = True
    anim.wave(phase.outputs[0], "default_value", 0.0, 1.5, cycles=drift, phase_offset=(seed % 8) / 8.0)
    anim.wave(dens.outputs[0], "default_value", density, density * 0.3, cycles=breaths,
              phase_offset=((seed * 3) % 8) / 8.0)
    return m


def density_socket(mat):
    """The output socket of a steam material's density Value node `cpm_density`, or None."""
    n = mat.node_tree.nodes.get(NODE_DENSITY) if mat and mat.node_tree else None
    return n.outputs[0] if n is not None else None
