"""alley.mats: the alley's materials, get-or-create by name (`alley.<key>`), made from
`alley.tex` canvases through the kit's factories. Each material and its image are made once
(a second image of the same name would leave the first material pink, AGENTS.md).

The wet floor (`wet`) is `core.materials.wet_ground` with its puddle mask read by world
position through `tex.PUDDLE` (not by UV), so the puddles lie where `tex.puddle_spots` puts
them on every floor piece, and rain rings ripple in them (a stepped sprite-sheet index, so the
loop repeats exactly).

The world-mapped mask and the ripples are adapted from Cyberpunk_building (MIT),
src/cpb/street/mats.py, 2026-12-14; the three-segment mapping is new.
"""
import bpy

from cpm.core import anim, materials as M, palette

from . import tex


def _get(ctx, key):
    return bpy.data.materials.get(ctx.name(key))


def surf(ctx, key, draw, roughness=0.8, metallic=0.0, strength=0.0, alpha=False):
    """A pixel surface from draw() (a Canvas, or (colour, emission or None))."""
    m = _get(ctx, key)
    if m:
        return m
    name = ctx.name(key)
    out = draw()
    col, em = out if isinstance(out, tuple) else (out, None)
    img = col.to_image(name)
    emi = em.to_image(name + "_emit") if em is not None else None
    return M.pixel_surface(name, img, roughness=roughness, metallic=metallic, emission_image=emi,
                           emission_strength=strength if emi is not None else 0.0, alpha=alpha)


def flat(ctx, key, color, roughness=0.6, metallic=0.0):
    """A plain colour (small parts: tyres, cables, bolts)."""
    return _get(ctx, key) or M.plain(ctx.name(key), color, roughness, metallic)


def glow(ctx, key, color, strength=4.0):
    """A module-owned emission (bulbs, lamps, LEDs)."""
    return _get(ctx, key) or M.neon(color, strength, name=ctx.name(key))


def flicker_glow(ctx, key, color, seed, strength=4.0, kind="stutter"):
    """A bulb's emission that flickers over the loop (periodic, `core.anim.flicker`)."""
    return _get(ctx, key) or M.neon_flicker(ctx.name(key), color, seed, kind=kind, strength=strength, off=0.04)


def sheet(ctx, key="sheet", tint="#dfe8f0"):
    """Clear plastic sheeting: Transparent mixed with Glossy (reads better than Principled
    transmission for a one-sided sheet, AGENTS.md), a faint tint."""
    m = _get(ctx, key)
    if m:
        return m
    m = bpy.data.materials.new(ctx.name(key))
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = palette.rgba(tint)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.12
    gl.inputs["Color"].default_value = (0.45, 0.47, 0.5, 1.0)
    fr = nt.nodes.new("ShaderNodeLayerWeight")
    fr.inputs["Blend"].default_value = 0.2
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fr.outputs["Fresnel"], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    m.diffuse_color = (0.8, 0.85, 0.9, 0.25)
    return m


def puddle_image(ctx):
    name = ctx.name("puddles")
    return bpy.data.images.get(name) or tex.puddle_mask().to_image(name, data=True)


RIPPLE_FRAMES = 8
RIPPLE_HOLD = 4
RIPPLE_TILE = 1.0
"""Ripples: an 8-frame sprite sheet of ring normals over a 1 m tile, each frame held 4 loop
frames (a 32-frame cycle, 9 times a loop)."""


def ripple_image(ctx):
    name = ctx.name("ripples")
    im = bpy.data.images.get(name)
    if im is None:
        im = tex.ripple_normals(RIPPLE_FRAMES).to_image(name, data=True, sprite_sheet=True)
        im["cpm_frames"] = RIPPLE_FRAMES
    return im


def _math(nt, op, a=None, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = float(v)
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def world_mask_vector(nt, position):
    """Nodes mapping a world Position to the puddle mask's (u, v) (`tex.PUDDLE`): segment
    s = floor(x / 32); u = fract(x / 32); v = 1 - s / 3 - (4.5 - y) / 27."""
    P = tex.PUDDLE
    seg_len = P["seg"]
    H = P["px"][1]
    nseg = H / P["rows"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(position, sep.inputs["Vector"])
    xs = _math(nt, "DIVIDE", sep.outputs["X"], seg_len)
    seg = _math(nt, "FLOOR", xs)
    seg = _math(nt, "MINIMUM", seg, nseg - 1)
    seg = _math(nt, "MAXIMUM", seg, 0.0)
    u = _math(nt, "SUBTRACT", xs, seg)
    # v = 1 - seg / nseg - (4.5 - y) * ppm / H
    a = _math(nt, "DIVIDE", seg, nseg)
    dy = _math(nt, "SUBTRACT", 4.5, sep.outputs["Y"])
    b = _math(nt, "MULTIPLY", dy, P["ppm"] / H)
    v = _math(nt, "SUBTRACT", _math(nt, "SUBTRACT", 1.0, a), b)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u, comb.inputs["X"])
    nt.links.new(v, comb.inputs["Y"])
    return comb.outputs["Vector"]


def wet(ctx, key, draw, rough_dry=0.55, rough_wet=0.03, darken=0.5, ripples=True):
    """Wet ground (`core.materials.wet_ground`, marked cpm_wet) whose puddle mask is read at the
    world position, with rain rings in the puddles."""
    m = _get(ctx, key)
    if m:
        return m
    name = ctx.name(key)
    img = draw().to_image(name)
    m = M.wet_ground(name, img, puddle_image(ctx), rough_dry, rough_wet, darken)
    nt = m.node_tree
    pn = nt.nodes.get("cpm_puddles")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(world_mask_vector(nt, geo.outputs["Position"]), pn.inputs["Vector"])
    if ripples:
        _ripples(ctx, m, geo, pn)
    return m


def _ripples(ctx, m, geo, mask_node):
    """Rings spreading in the puddles: a stepped sprite-sheet frame index picks the frame of
    world-space normals, applied with the puddle mask (its wettest part) as strength."""
    nt = m.node_tree
    Ln = nt.links
    bsdf = nt.nodes.get(M.NODE_BSDF)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.vector_type = "POINT"
    mp.inputs["Scale"].default_value = (1.0 / RIPPLE_TILE, 1.0 / RIPPLE_TILE, 1.0)
    Ln.new(geo.outputs["Position"], mp.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    Ln.new(mp.outputs["Vector"], sep.inputs["Vector"])
    fx = _math(nt, "FRACT", sep.outputs["X"])
    val = nt.nodes.new("ShaderNodeValue")
    val.name = "alley_ripple_frame"
    val.label = "ripple frame"
    add = _math(nt, "ADD", fx, val.outputs[0])
    div = _math(nt, "DIVIDE", add, float(RIPPLE_FRAMES))
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    Ln.new(div, comb.inputs["X"])
    Ln.new(sep.outputs["Y"], comb.inputs["Y"])
    t = M.image_node(nt, ripple_image(ctx), name="alley_ripples", location=(-400, -900))
    Ln.new(comb.outputs["Vector"], t.inputs["Vector"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.space = "WORLD"
    Ln.new(t.outputs["Color"], nm.inputs["Color"])
    only = nt.nodes.new("ShaderNodeMapRange")
    only.clamp = True
    only.inputs["From Min"].default_value = 0.7
    only.inputs["From Max"].default_value = 1.0
    Ln.new(mask_node.outputs["Color"], only.inputs["Value"])
    Ln.new(only.outputs["Result"], nm.inputs["Strength"])
    Ln.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    anim.stepped(val.outputs[0], "default_value", [float(i) for i in range(RIPPLE_FRAMES)], hold=RIPPLE_HOLD)


def lin(name):
    return palette.linear(name)
