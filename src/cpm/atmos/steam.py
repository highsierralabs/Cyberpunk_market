"""Steam and smoke over every cooktop: one object per cooktop (`atmos.steam.<cooktop>`, tagged
`cpm_steam=<cooktop>` and `cpm_instancer`), its origin at the layout's `Cooktop.steam_origin`.

Why the layout's points and not `food`'s cooktop objects: `atmos` builds first in the registry
order (`core.scene.MODULES`), so no food object exists when it runs; the layout is the shared
authority both modules read (architecture.md D-10).

Each object is a handful of puff cards (pixel-drawn, sampled Closest) that rise from the
cooktop, swell, and fade. A puff follows its own curve (a cubic Bezier from the cooktop): up
under the awning, out toward the aisle past the awning's front edge, then up into the night,
so the steam spills from under the awning the way it does at a real stall. Each card turns
about Z to face the active camera (a card seen edge-on from down the alley would vanish), and
fades out near the camera. Geometry Nodes move them from point attributes on the loop clock
(`gn.loop_time`), and store `atmos_fade` for the material: exactly periodic.

What cooks what (`STYLE`): woks, pots and steamers give white steam, grills and griddles a
greyer smoke, fryers and kettles a thin wisp.
"""
import math

import bpy
import numpy as np

from cpm.core import layout, materials, palette, pixel
from cpm.core.materials import sock
from cpm.core.scene import tag

from . import gn, params

PUFF = 64
"""Texels a side of one puff drawing; the atlas holds 2 x 2 of them (128 x 128). A puff grows
to about 1 m, so a texel is about 1.5 cm."""
ALPHA_STEPS = 8.0
"""Alpha levels in a puff drawing (the dither breaks the edge between two levels)."""

# (cards, period in frames, size m, rise above the awning m, grow, material)
STYLE = {
    "wok": (12, 72, 0.34, 1.3, 1.9, "steam"),
    "pot": (12, 96, 0.32, 1.2, 1.8, "steam"),
    "steamer": (14, 72, 0.36, 1.4, 2.0, "steam"),
    "grill": (20, 96, 0.46, 1.8, 2.3, "smoke"),   # T11: 14 cards of 0.40 m read faint (grill_smoke)
    "griddle": (10, 96, 0.32, 1.2, 1.9, "smoke"),
    "fryer": (8, 96, 0.28, 0.9, 1.6, "steam"),
    "kettle": (6, 96, 0.20, 0.7, 1.4, "steam"),
}
"""Every period divides the loop (288)."""

LOOK = {
    # (puff colour, opacity, occlusion, glow, glow colour)
    "steam": ("#dcdde2", 0.62, 0.28, 0.035, "#b8b4b0"),
    "smoke": ("#a4a6ae", 0.8, 0.45, 0.03, "#8a8680"),   # T11: from #90939c, 0.7, 0.02: faint
}
"""opacity: how much of a puff's own light it shows (its alpha times this); occlusion: how much
of what is behind it it hides, per unit of opacity (steam scatters more than it blocks, so a
puff over a lamp brightens it rather than smudging it); glow: a faint light of its own (the
city's light caught in it)."""
TRANSLUCENT = 0.8
"""Share of the lit part that is light passing through (steam glows when backlit)."""
BACKLIT_GAIN = 1.4


def puff_atlas(seed):
    """A 128 x 128 canvas of four puffs: soft blobs in stepped alpha with a dithered rim."""
    c = pixel.Canvas(PUFF * 2, PUFF * 2, (0.86, 0.89, 0.95, 0.0))
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:PUFF, 0:PUFF].astype(np.float32) + 0.5
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16.0
    by = bayer[np.arange(PUFF)[:, None] % 4, np.arange(PUFF)[None, :] % 4]
    for k in range(4):
        d = np.zeros((PUFF, PUFF), np.float32)
        for _ in range(5):
            cx, cy = rng.uniform(0.31, 0.69) * PUFF, rng.uniform(0.34, 0.69) * PUFF
            r = rng.uniform(0.17, 0.3) * PUFF
            d = np.maximum(d, 1.0 - np.hypot(xx - cx, yy - cy) / r)
        d = np.clip(d, 0.0, 1.0)
        q = np.floor(d * ALPHA_STEPS + by * 0.999) / ALPHA_STEPS
        a = np.clip(q, 0.0, 1.0) * 0.9
        shade = 0.82 + 0.18 * np.clip(d * 1.4, 0, 1)
        ox, oy = (k % 2) * PUFF, (k // 2) * PUFF
        reg = c.a[oy:oy + PUFF, ox:ox + PUFF]
        reg[..., 0] = 0.9 * shade
        reg[..., 1] = 0.92 * shade
        reg[..., 2] = 0.97 * shade
        reg[..., 3] = a
    return c


def steam_material(ctx, kind, image):
    """Transparent (dimmed by occlusion x opacity) + the puff's lit colour (diffuse and
    translucent, scaled by opacity) + a faint glow (scaled by opacity). Opacity = texture alpha
    x the GN attribute atmos_fade x the look's opacity."""
    name = ctx.name(kind)
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    color, opacity, occlusion, glow, glow_color = LOOK[kind]
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    L = nt.links

    def math_(op, a, b, clamp=True):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def scaled(color_sock, fac_sock, gain=1.0):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.clamp_result = False
        sock(mx.inputs, "Factor_Float").default_value = 1.0
        L.new(color_sock, sock(mx.inputs, "A_Color"))
        L.new(math_("MULTIPLY", fac_sock, gain, clamp=False), sock(mx.inputs, "B_Color"))
        return sock(mx.outputs, "Result_Color")

    tex = materials.image_node(nt, image)
    tint = nt.nodes.new("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.blend_type = "MULTIPLY"
    sock(tint.inputs, "Factor_Float").default_value = 1.0
    L.new(tex.outputs["Color"], sock(tint.inputs, "A_Color"))
    sock(tint.inputs, "B_Color").default_value = palette.rgba(color)
    col = sock(tint.outputs, "Result_Color")
    fade = nt.nodes.new("ShaderNodeAttribute")
    fade.attribute_type = "GEOMETRY"
    fade.attribute_name = "atmos_fade"
    a = math_("MULTIPLY", math_("MULTIPLY", tex.outputs["Alpha"], fade.outputs["Fac"]), opacity)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    L.new(math_("SUBTRACT", 1.0, math_("MULTIPLY", a, occlusion)), tr.inputs["Color"])
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    trl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    L.new(scaled(col, a), dif.inputs["Color"])
    L.new(scaled(col, a, BACKLIT_GAIN), trl.inputs["Color"])
    lit = nt.nodes.new("ShaderNodeMixShader")
    lit.inputs[0].default_value = TRANSLUCENT
    L.new(dif.outputs[0], lit.inputs[1])
    L.new(trl.outputs[0], lit.inputs[2])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = palette.rgba(glow_color)
    L.new(math_("MULTIPLY", a, glow, clamp=False), em.inputs["Strength"])
    add1 = nt.nodes.new("ShaderNodeAddShader")
    L.new(tr.outputs[0], add1.inputs[0])
    L.new(lit.outputs[0], add1.inputs[1])
    add2 = nt.nodes.new("ShaderNodeAddShader")
    L.new(add1.outputs[0], add2.inputs[0])
    L.new(em.outputs[0], add2.inputs[1])
    L.new(add2.outputs[0], out.inputs["Surface"])
    m.diffuse_color = palette.rgba(color, 0.3)
    m["cpm_steam"] = True
    return m


def _rise_graph(ctx):
    """t = loop_time(ph, per) / per; the puff's centre follows its Bezier (o, o + p1, o + p2,
    o + p3) by s = 1 - (1 - t)^1.5 (fast off the cooktop, slowing as it cools); its card, size
    `atmos_size` x (1 + grow t), turns about Z to face the active camera; atmos_fade rises over
    the first 12% of its life, falls from 35% to the end, and is zero near the camera."""
    g = gn.Graph(ctx.name("steam_rise"))
    geo, out = g.io()
    per = g.attr("atmos_per")
    t = g.math("DIVIDE", gn.loop_time(g, g.attr("atmos_ph"), per), per)    # 0 .. 1
    s = g.math("SUBTRACT", 1.0, g.math("POWER", g.math("SUBTRACT", 1.0, t), 1.5))
    r = g.math("SUBTRACT", 1.0, s)
    w1 = g.math("MULTIPLY", g.math("MULTIPLY", g.math("MULTIPLY", r, r), s), 3.0)
    w2 = g.math("MULTIPLY", g.math("MULTIPLY", g.math("MULTIPLY", s, s), r), 3.0)
    w3 = g.math("MULTIPLY", g.math("MULTIPLY", s, s), s)
    bez = g.vmath("ADD", g.vmath("SCALE", g.attr("atmos_p1", "FLOAT_VECTOR"), scale=w1),
                  g.vmath("ADD", g.vmath("SCALE", g.attr("atmos_p2", "FLOAT_VECTOR"), scale=w2),
                          g.vmath("SCALE", g.attr("atmos_p3", "FLOAT_VECTOR"), scale=w3)))
    cn = g.vmath("ADD", g.attr("atmos_o", "FLOAT_VECTOR"), bez)
    cam = g.camera_location()
    right = g.facing_right(cn, cam)
    size = g.math("MULTIPLY", g.attr("atmos_size"), g.math("MULTIPLY_ADD", t, g.attr("atmos_grow"), 1.0))
    ku, kv, _ = g.sep(g.attr("atmos_k", "FLOAT_VECTOR"))
    corner = g.vmath("ADD", g.vmath("SCALE", right, scale=ku), g.xyz(0.0, 0.0, kv))
    pos = g.vmath("ADD", cn, g.vmath("SCALE", corner, scale=size))
    fade = g.math("MINIMUM", g.map_range(t, 0.0, 0.12, 0.0, 1.0), g.map_range(t, 0.35, 1.0, 1.0, 0.0))
    near = g.map_range(g.vmath("DISTANCE", cn, cam), params.STEAM_NEAR[0], params.STEAM_NEAR[1], 0.0, 1.0)
    fade = g.math("MULTIPLY", fade, near)
    geo = g.set_position(geo, position=pos)
    geo = g.store(geo, "atmos_fade", fade)
    g.links.new(geo, out.inputs[0])
    return g.ng


def _bezier(p1, p2, p3, s):
    r = 1.0 - s
    return 3 * r * r * s * p1 + 3 * s * s * r * p2 + s ** 3 * p3


def puffs(rng, cooktop):
    """The puff cards of one cooktop, in its steam origin's frame: (verts (4n, 3), faces,
    uvs (4n, 2), attrs). Their base mesh is where the GN group puts them at frame 1, facing
    the aisle."""
    st = layout.STALL_SLOTS[cooktop.stall]
    count, per, size, rise, grow, _ = STYLE[cooktop.kind]
    e = np.array([0.0, -st.sign, 0.0])                     # toward the aisle
    ox, oy, oz = cooktop.steam_origin
    edge = abs(oy) - (layout.AISLE_Y - layout.AWNING_OVERHANG)   # to the awning's front edge
    clear = st.awning_z - oz                                # under the awning
    z = np.array([0.0, 0.0, 1.0])
    xv = np.array([1.0, 0.0, 0.0])
    V, U, A = [], [], {k: [] for k in ("atmos_o", "atmos_p1", "atmos_p2", "atmos_p3", "atmos_k", "atmos_ph",
                                       "atmos_per", "atmos_size", "atmos_grow")}
    right0 = np.array([st.sign, 0.0, 0.0])                 # facing the aisle
    for i in range(count):
        ph = math.floor((i + rng.uniform(-0.3, 0.3)) * per / count) % per
        o = np.array([rng.uniform(-0.12, 0.12), rng.uniform(-0.1, 0.1), rng.uniform(-0.05, 0.05)])
        j = rng.uniform(-0.12, 0.25)
        p1 = e * (0.1 + 0.2 * rng.uniform()) + z * clear * rng.uniform(0.55, 0.8) + xv * rng.uniform(-0.15, 0.15)
        p2 = e * (edge + 0.15 + j) + z * clear * rng.uniform(0.8, 0.95) + xv * rng.uniform(-0.3, 0.3)
        p3 = e * (edge + 0.45 + j) + z * (clear + rise * rng.uniform(0.75, 1.25)) + xv * rng.uniform(-0.2, 0.6)
        sz = size * rng.uniform(0.8, 1.2)
        gr = grow * rng.uniform(0.85, 1.15)
        roll = rng.uniform(0, 2 * math.pi)
        cr, sr = math.cos(roll), math.sin(roll)
        t = (ph % per) / per
        s = 1.0 - (1.0 - t) ** 1.5
        cn = o + _bezier(p1, p2, p3, s)
        sc = sz * (1.0 + gr * t)
        k4 = []
        for (du, dv) in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
            ku, kv = du * cr - dv * sr, du * sr + dv * cr
            k4.append((ku, kv, 0.0))
            V.append(cn + sc * (ku * right0 + kv * z))
        q = int(rng.integers(0, 4))
        qx, qy = (q % 2) * 0.5, 0.5 - (q // 2) * 0.5
        U += [(qx, qy), (qx + 0.5, qy), (qx + 0.5, qy + 0.5), (qx, qy + 0.5)]
        for kk in k4:
            A["atmos_o"].append(o)
            A["atmos_p1"].append(p1)
            A["atmos_p2"].append(p2)
            A["atmos_p3"].append(p3)
            A["atmos_k"].append(kk)
            A["atmos_ph"].append(float(ph))
            A["atmos_per"].append(float(per))
            A["atmos_size"].append(sz)
            A["atmos_grow"].append(gr)
    n = len(V) // 4
    attrs = {k: np.array(v, dtype=np.float32) for k, v in A.items()}
    return np.array(V), np.arange(4 * n).reshape(n, 4), np.array(U), attrs


def build(ctx):
    rng = np.random.default_rng(ctx.child_rng("steam").randrange(1 << 30))
    img = puff_atlas(int(rng.integers(0, 1 << 30))).to_image(ctx.name("puffs"))
    mats = {k: steam_material(ctx, k, img) for k in LOOK}
    ng = _rise_graph(ctx)
    out = []
    for name, c in layout.COOKTOPS.items():
        v, f, uv, attrs = puffs(rng, c)
        o = params.scatter_mesh(ctx, "steam.%s" % name, v, f, attrs, mats[STYLE[c.kind][5]], uvs=uv,
                                location=c.steam_origin)
        gn.modifier(o, ng, "steam_rise")
        o.visible_shadow = False
        tag(o, "cpm_steam", name)
        tag(o, "cpm_instancer", True)
        out.append(o)
    return out
