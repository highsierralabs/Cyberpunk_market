"""The pieces signs are made of: a slot's local frame, backing boxes and their pixel
textures (with the neon's stepped glow halo), brackets, cables, neon text, rims, lines and
shapes, lit box faces, spill lights, hologram panels, projectors and light cones.

A slot's frame: u along the slot's `right`, v up (+Z), w along its normal (toward the
viewer). `Frame.p(u, v, w)` is a world point. Boxes made with `Frame.box` turn with the
slot, their local x along u, local z up.

Adapted from Cyberpunk_building (MIT), src/cpb/signs/parts.py, 2026-12-14 (frame, backing,
neon tubes, projector, light cone); the halo panels, lit boxes, shapes and spill lights are
new.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

from cpm.core import anim, geom, materials, palette, pixel, render, scene
from . import draw as D
from . import shapes, strokes
from .names import say

TEX_DENSITY = 32
"""Texels a metre on the backing boxes and hardware (architecture.md §5)."""
NEON = 2.0
"""Emission strength of the letter tubes (AGENTS.md: about 1.5 to 3 under AgX)."""
RIM = 1.8
"""Emission strength of rims and shapes' accents."""
HALO = 0.9
"""Emission strength of the glow halo painted on a backing."""
LIGHTBOX = 0.75
"""Emission strength of a lit box's printed face."""
HOLO = 1.8
"""Emission strength of the hologram panels (AGENTS.md: about 1.8 keeps the colours)."""


class Frame:
    """The local frame of a sign: origin, right (u), up (v) and normal (w)."""

    def __init__(self, center, normal, right=None):
        self.o = Vector(center)
        self.n = Vector(normal).normalized()
        if right is None:
            right = (-self.n.y, self.n.x, 0.0) if (abs(self.n.x) + abs(self.n.y)) > 1e-9 else (1.0, 0.0, 0.0)
        self.r = Vector(right).normalized()
        self.up = Vector((0.0, 0.0, 1.0))
        self.rot_z = math.atan2(self.r.y, self.r.x)

    @classmethod
    def of(cls, slot):
        return cls(slot.center, slot.normal, slot.right)

    def p(self, u, v, w=0.0):
        """The world point at (u, v, w)."""
        return self.o + self.r * u + self.up * v + self.n * w

    def flipped(self, depth):
        """The frame of the back face of a two-faced sign `depth` thick (normal reversed)."""
        return Frame(tuple(self.o - self.n * depth), tuple(-self.n))

    def box(self, ctx, name, size, at, material, uv="box"):
        """A box of (width along u, depth along w, height) centred at local `at`."""
        return geom.box(ctx, name, (size[0], size[1], size[2]), tuple(self.p(*at)), material,
                        rotation=(0.0, 0.0, self.rot_z), uv=uv, density=TEX_DENSITY)


# ----------------------------------------------------------------------------- textures

_CACHE = {}
"""Per-build cache of shared images and materials (cleared by `reset`)."""


def reset():
    _CACHE.clear()


def _metal_canvas(rng, w, h, kind="black"):
    base, rim, streak = {"steel": ("#181c26", "#262b36", "#3a2418"),
                         "lacquer": ("#2a0c12", "#3a141a", "#140808"),
                         "black": ("#0c0d12", "#181a22", "#2a1a12"),
                         "navy": ("#0c1022", "#161c34", "#1a1020")}[kind]
    c = pixel.Canvas(w, h, base).noise(0.18, seed=rng.randrange(1 << 16))
    for y in range(0, h, 21):
        c.rect(0, y, w, 1, rim)
        for x in range(3, w, 10):
            c.pixel(x, y + 3, "#2e333e")
    for _ in range(max(2, w * h // 600)):
        x = rng.randrange(w)
        y0 = rng.randrange(max(1, h))
        for y in range(y0, min(h, y0 + rng.randrange(3, 14))):
            c.pixel(x, y, streak)
    c.dither("#06070a", 0.12, seed=rng.randrange(1 << 16), region=(0, max(0, h - h // 4), w, h // 4 + 1))
    return c


def backing_material(ctx, kind="steel"):
    """A 64 x 64 painted-metal pixel material for sign boxes and hardware, shared in a build."""
    key = "backing_" + kind
    m = bpy.data.materials.get(ctx.name(key))
    if m is not None:
        return m
    c = _metal_canvas(ctx.child_rng(key), 64, 64, kind)
    return materials.pixel_surface(ctx.name(key), c.to_image(ctx.name("tex_" + key)), roughness=0.5, metallic=0.4)


def steel(ctx):
    return materials.metal(color="#2a2f38", roughness=0.45)


def dark(ctx):
    return materials.plain(ctx.name("dark_plastic"), "#101218", roughness=0.6)


# ----------------------------------------------------------------------------- neon tubes


def neon_material(ctx, key, colour, strength, flicker=None):
    """The shared neon of a colour and strength, or this module's own flickering one when
    flicker is (kind, seed) with a kind other than steady."""
    if flicker and flicker[0] not in ("steady", "none"):
        kind, seed = flicker
        return materials.neon_flicker(ctx.name("neon_" + key), colour, seed, kind=kind, strength=strength)
    return materials.neon(colour, strength)


def tube_object(ctx, fr, slot, name, segs_uv, w, radius, mat, sides=6, extend=None):
    """One neon object: tubes along segments [((u0, v0), (u1, v1))] at depth w in the frame,
    tagged cpm_neon and cpm_slot. Returns it (None when there is no segment)."""
    if not segs_uv:
        return None
    pts = [(fr.p(a[0], a[1], w), fr.p(b[0], b[1], w)) for a, b in segs_uv]
    centre = sum((a + b for a, b in pts), Vector((0.0, 0.0, 0.0))) / (2 * len(pts))
    local = [(a - centre, b - centre) for a, b in pts]
    verts, faces = strokes.tube_mesh(local, radius, fr.n, sides=sides, extend=extend)
    o = geom.mesh_object(ctx, name, verts, faces, mat, location=tuple(centre), uv=None)
    o.visible_shadow = False
    scene.tag(o, "cpm_neon", True)
    scene.tag(o, "cpm_slot", slot)
    return o


def text_runs(text, origin, cell, vertical=False, gap=1.5):
    """[(index, char, segments in (u, v))] of a text block whose top-left (horizontal) or
    top-centre (vertical) is origin (u, v); cell metres a font cell."""
    u0, v0 = origin
    out = []
    for k, ch, (c0, r0) in strokes.text_cells(text, vertical, gap):
        segs = strokes.glyph_segments(ch)
        if not segs:
            continue
        uv = [((u0 + (c0 + a[0]) * cell, v0 - (r0 + a[1]) * cell), (u0 + (c0 + b[0]) * cell, v0 - (r0 + b[1]) * cell))
              for a, b in segs]
        out.append((k, ch, uv))
    return out


def neon_text(ctx, fr, slot, key, text, origin, cell, w, radius, colour, strength=NEON, flicker=None, letters=None,
              vertical=False, gap=1.5, sides=6):
    """Bend a string into neon: the steady letters in one object (flickering together when
    `flicker` is (kind, seed)), each letter in `letters` ({index: (kind, seed)}: a dead or
    stuttering letter) its own object. Returns (objects, every segment for the halo)."""
    say(text)
    letters = letters or {}
    runs = text_runs(text, origin, cell, vertical, gap)
    steady = [s for k, ch, segs in runs if k not in letters for s in segs]
    objs = []
    o = tube_object(ctx, fr, slot, "neon_%s" % key, steady, w, radius, neon_material(ctx, key, colour, strength, flicker),
                    sides=sides)
    if o is not None:
        objs.append(o)
    for k, ch, segs in runs:
        if k in letters:
            mat = neon_material(ctx, "%s_%d" % (key, k), colour, strength, letters[k])
            objs.append(tube_object(ctx, fr, slot, "neon_%s_%02d" % (key, k), segs, w, radius, mat, sides=sides))
    return objs, [s for _, _, segs in runs for s in segs]


def rect_ring(u0, v0, u1, v1, chamfer=0.06):
    """The segments of a chamfered rectangle (u0, v0)-(u1, v1)."""
    c = chamfer
    ring = [(u0 + c, v0), (u1 - c, v0), (u1, v0 + c), (u1, v1 - c), (u1 - c, v1), (u0 + c, v1), (u0, v1 - c), (u0, v0 + c)]
    return strokes.polyline_segments(ring, closed=True)


def neon_loop(ctx, fr, slot, key, u0, v0, u1, v1, w, radius, colour, strength=RIM, chamfer=0.06, flicker=None):
    """A neon tube round a rectangle, corners chamfered; one object. Returns (object, segments)."""
    segs = rect_ring(u0, v0, u1, v1, chamfer)
    o = tube_object(ctx, fr, slot, "neon_%s" % key, segs, w, radius, neon_material(ctx, key, colour, strength, flicker),
                    extend=radius * 0.5)
    return o, segs


def neon_line(ctx, fr, slot, key, points_uv, w, radius, colour, strength=RIM, flicker=None, closed=False):
    """A neon tube along a polyline of (u, v) points; one object. Returns (object, segments)."""
    segs = strokes.polyline_segments(points_uv, closed)
    o = tube_object(ctx, fr, slot, "neon_%s" % key, segs, w, radius, neon_material(ctx, key, colour, strength, flicker),
                    extend=radius * 0.5)
    return o, segs


def neon_shape(ctx, fr, slot, key, name, box, w, radius, colour, accent, strength=NEON, flicker=None):
    """A neon shape (`shapes`) fitted to box (u0, v0 top-left, width, height): its main runs in
    colour (flickering with `flicker`), the rest in accent. Returns (objects, [(segments,
    colour)])."""
    u0, v0, su, sv = box
    main, acc = [], []
    for pts, closed, is_acc in shapes.runs(name):
        uv = [(u0 + x * su, v0 - y * sv) for x, y in pts]
        (acc if is_acc else main).extend(strokes.polyline_segments(uv, closed))
    objs = []
    o = tube_object(ctx, fr, slot, "neon_%s" % key, main, w, radius, neon_material(ctx, key, colour, strength, flicker),
                    extend=radius * 0.5)
    if o is not None:
        objs.append(o)
    o = tube_object(ctx, fr, slot, "neon_%s_acc" % key, acc, w, radius * 0.85, materials.neon(accent, RIM),
                    extend=radius * 0.5)
    if o is not None:
        objs.append(o)
    return objs, [(main, colour), (acc, accent)]


# ----------------------------------------------------------------------------- backings


def halo_panel(ctx, fr, key, size, centre_uv, w, runs, texel, kind="black", strength=HALO, radius=0.02):
    """The front of a sign's backing: a painted-metal pixel texture whose emission is the
    stepped glow of the tubes in front of it. runs: [(segments in (u, v), colour)]. texel:
    metres a texel. Returns the panel."""
    W, H = size
    tw, th = max(4, int(round(W / texel))), max(4, int(round(H / texel)))
    tw, th = min(tw, pixel.MAX_SIZE), min(th, pixel.MAX_SIZE)
    sx, sy = tw / W, th / H
    cu, cv = centre_uv
    rng = ctx.child_rng("halo_" + key)
    base = _metal_canvas(rng, tw, th, kind)
    glow = pixel.Canvas(tw, th, (0.0, 0.0, 0.0, 1.0))
    core_w = max(1.2, 2.0 * radius * sx + 0.6)
    for segs, col in runs:
        px = [(((a[0] - (cu - W / 2)) * sx, ((cv + H / 2) - a[1]) * sy), ((b[0] - (cu - W / 2)) * sx,
               ((cv + H / 2) - b[1]) * sy)) for a, b in segs]
        if px:
            D.halo(glow, px, col, core_w=core_w)
    base.a[..., :3] = np.clip(base.a[..., :3] + glow.a[..., :3] * 0.35, 0.0, 1.0)
    bi = base.to_image(ctx.name("tex_%s_face" % key))
    gi = glow.to_image(ctx.name("tex_%s_glow" % key))
    mat = materials.pixel_surface(ctx.name("%s_face" % key), bi, roughness=0.45, metallic=0.3, emission_image=gi,
                                  emission_strength=strength)
    o = geom.panel(ctx, "%s_face" % key, (W, H), tuple(fr.p(cu, cv, w)), tuple(fr.n), mat, uv="fit")
    o.visible_shadow = False
    return o


def lit_face(ctx, fr, key, size, centre_uv, w, canvas, strength=LIGHTBOX):
    """A lit box's printed face: the canvas, glowing by itself (Closest) on a panel."""
    img = canvas.to_image(ctx.name("tex_%s_lit" % key))
    dim = canvas.copy()
    dim.a[..., :3] *= 0.2
    base = dim.to_image(ctx.name("tex_%s_lit_base" % key))
    mat = materials.pixel_surface(ctx.name("%s_lit" % key), base, roughness=0.3, emission_image=img,
                                  emission_strength=strength)
    o = geom.panel(ctx, "%s_lit" % key, size, tuple(fr.p(centre_uv[0], centre_uv[1], w)), tuple(fr.n), mat, uv="fit")
    o.visible_shadow = False
    return o


def wall_box(ctx, fr, key, size, at_uv, kind="black"):
    """A backing box flat on the wall: its back on the wall plane (w = -0.05, the slots stand
    0.05 m off the face), size (width, depth, height). Returns the w of its front face."""
    depth = size[1]
    fr.box(ctx, key, size, (at_uv[0], at_uv[1], -0.05 + depth / 2), backing_material(ctx, kind))
    return -0.05 + depth


# ----------------------------------------------------------------------------- hardware


def oriented_boxes(boxes, origin):
    """Vertices and faces of many small boxes in one mesh. boxes: [(centre, (X, Y, Z) unit
    axes, (hx, hy, hz) half sizes)], world; verts are made relative to origin."""
    faces_of = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    verts, faces = [], []
    O = Vector(origin)
    for c, (X, Y, Z), (hx, hy, hz) in boxes:
        base = len(verts)
        C = Vector(c) - O
        for sz in (-1, 1):
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                verts.append(tuple(C + X * (sx * hx) + Y * (sy * hy) + Z * (sz * hz)))
        faces += [tuple(base + i for i in f) for f in faces_of]
    return verts, faces


def clips(ctx, fr, name, points_uv, back_w, front_w, size=0.03):
    """Standoffs: one small dark block from the backing (back_w) to each tube point (u, v), as
    one object."""
    if not points_uv:
        return None
    d = max(0.005, (front_w - back_w) / 2)
    boxes = [(fr.p(u, v, (back_w + front_w) / 2), (fr.r, fr.up, fr.n), (size / 2, size / 2, d)) for u, v in points_uv]
    verts, faces = oriented_boxes(boxes, boxes[0][0])
    return geom.mesh_object(ctx, name, verts, faces, dark(ctx), location=tuple(boxes[0][0]), uv=None)


def clip_points(segs, every=0.35):
    """Points along long segments where a standoff holds the tube (one per `every` metres)."""
    out = []
    for a, b in segs:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < every * 0.8:
            continue
        n = max(1, int(L / every))
        for k in range(n):
            t = (k + 0.5) / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def transformer(ctx, fr, key, at, size=(0.36, 0.2, 0.26), conduit_to=None):
    """A neon transformer box at local `at` (u, v, w) with a conduit down to local v
    `conduit_to` (on the wall), if given."""
    fr.box(ctx, "xfmr_%s" % key, size, at, backing_material(ctx, "steel"))
    if conduit_to is not None:
        a = fr.p(at[0] + size[0] * 0.3, at[1] - size[2] / 2, at[2])
        b = fr.p(at[0] + size[0] * 0.3, conduit_to, at[2])
        geom.tube(ctx, "xfmr_%s_conduit" % key, [tuple(a), tuple(b)], 0.018, steel(ctx), sides=4, uv="box")


def cable(ctx, name, a, b, sag=0.15, radius=0.012):
    """A sagging black power cable from world point a to b."""
    pts = geom.catenary(tuple(a), tuple(b), sag, segments=8)
    return geom.tube(ctx, name, pts, radius, dark(ctx), sides=4, uv=None)


def bracket_arm(ctx, name, a, b, thickness=0.04):
    """A square steel bar from world point a to world point b."""
    return geom.tube(ctx, name, [tuple(a), tuple(b)], thickness, steel(ctx), sides=4, uv="box")


# ----------------------------------------------------------------------------- lights


def spill_light(ctx, key, location, colour, energy, radius=0.35, flicker=None, kind="POINT", target=None,
                spot=None):
    """The light a sign or hologram throws on the walls, the ground and the rain, tagged
    `cpm_module_light=sign_spill`. flicker (kind, seed) keys its energy like the tubes'.
    kind "SPOT" with a target and a spot angle (radians) for a beam. Returns the object."""
    li = bpy.data.lights.new(ctx.name("spill_" + key), kind)
    li.energy = energy
    li.color = materials._lin(colour)[:3]
    li.shadow_soft_size = radius
    if kind == "SPOT":
        li.spot_size = spot or math.radians(90)
        li.spot_blend = 0.6
    lo = bpy.data.objects.new(ctx.name("spill_" + key), li)
    ctx.link(lo)
    lo.location = tuple(location)
    if target is not None:
        render.look_at(lo, tuple(target))
    if hasattr(lo, "visible_volume_scatter") and kind != "SPOT":
        lo.visible_volume_scatter = False
    scene.tag(lo, "cpm_module_light", "sign_spill")
    if flicker and flicker[0] not in ("steady", "none"):
        anim.flicker(li, "energy", flicker[1], kind=flicker[0], on=energy, off=energy * 0.03)
    return lo


# ----------------------------------------------------------------------------- holograms


def shimmer_pattern(sheet, strength, seed, depth=0.12):
    """Per-frame emission strength for a hologram: slow small steps (a shimmer), and a
    stutter of dips and surges while a glitch frame shows. A list of LOOP_FRAMES values."""
    import random
    rnd = random.Random(seed)
    levels = [1.0 - depth, 1.0 - depth / 2, 1.0]
    pat = []
    cur = 1.0
    for f in range(anim.LOOP_FRAMES):
        if f % 6 == 0:
            cur = rnd.choice(levels)
        pat.append(strength * cur)
    for j, s in enumerate(sheet.sequence):
        if s in sheet.glitch:
            for k in range(sheet.hold):
                f = j * sheet.hold + k
                if f < anim.LOOP_FRAMES:
                    pat[f] = strength * (1.35 if k % 2 == 0 else 0.3)
    return pat


def hologram(ctx, fr, slot, key, sheet, size, at, strength=HOLO, opacity=0.88, scanlines=None, seed=1):
    """A hologram panel: the sheet played by `core.materials.hologram`, its strength
    shimmering and stuttering on glitch frames, tagged cpm_hologram and cpm_slot. size (w, h)
    in metres, at (u, v, w) its centre. Returns the panel."""
    img = sheet.sheet.to_image(ctx.name("sheet_" + key))
    rows = sheet.sheet.fh
    mat = materials.hologram(ctx.name("holo_" + key), img, sheet.frames, hold=sheet.hold, sequence=sheet.sequence,
                             strength=strength, scanlines=rows / 2.0 if scanlines is None else scanlines,
                             opacity=opacity)
    anim.write_pattern(materials.emission_socket(mat), "default_value", shimmer_pattern(sheet, strength, seed))
    o = geom.panel(ctx, "holo_" + key, size, tuple(fr.p(*at)), tuple(fr.n), mat, uv="fit")
    o.visible_shadow = False
    scene.tag(o, "cpm_hologram", True)
    scene.tag(o, "cpm_slot", slot)
    return o


def projector(ctx, fr, key, at, colour, size=(0.5, 0.36, 0.26), lens_strength=3.0):
    """A projector box with a glowing lens on its top, at local `at` (its centre). Returns
    (box, lens world centre)."""
    b = fr.box(ctx, "proj_%s" % key, size, at, backing_material(ctx, "black"))
    su, sw, sv = size
    c = fr.p(at[0], at[1] + sv / 2 + 0.006, at[2])
    lens = geom.panel(ctx, "proj_%s_lens" % key, (su * 0.6, sw * 0.55), tuple(c), (0.0, 0.0, 1.0),
                      materials.neon(colour, lens_strength), uv=None, up=tuple(-fr.n))
    lens.visible_shadow = False
    for k, du in enumerate((-su * 0.42, su * 0.42)):
        fr.box(ctx, "proj_%s_fin_%d" % (key, k), (0.03, sw * 1.1, sv * 0.8), (at[0] + du, at[1], at[2]), steel(ctx))
    return b, c


def cone_texture(ctx):
    """16 x 16 Non-Color mask for the light cones: rays (columns of different strength)
    fading in pixel steps from the projector (bottom row, v 0) to nothing at the image."""
    name = ctx.name("tex_cone_rays")
    im = bpy.data.images.get(name)
    if im is not None:
        return im
    rng = ctx.child_rng("cone_rays")
    g = pixel.Canvas(16, 16, (0, 0, 0, 1))
    rays = [rng.choice([0.0, 0.1, 0.25, 0.25, 0.5, 1.0]) for _ in range(16)]
    for y in range(16):
        fade = (y / 15.0) ** 1.6
        g.a[y, :, :3] = (np.array(rays, np.float32) * 0.7 + 0.3 * (y / 15.0))[:, None] * fade
    return g.to_image(name, data=True)


def cone_material(ctx, colour, strength=1.6, opacity=0.1):
    """A faint emissive sheet of rays that fades along its V (0 at the projector, 1 at the
    image), pixel-stepped (Closest). One for each colour, strength and opacity."""
    name = ctx.name("cone_%s_s%.2f_o%.3f" % (palette.hex_of(colour)[1:] if isinstance(colour, str) else "c",
                                             float(strength), float(opacity)))
    m = bpy.data.materials.get(name)
    if m:
        return m
    img = cone_texture(ctx)
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    tex = materials.image_node(nt, img)
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.use_clamp = True
    mul.inputs[1].default_value = opacity
    nt.links.new(tex.outputs["Color"], mul.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = materials._lin(colour)
    em.inputs["Strength"].default_value = strength
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    m.diffuse_color = materials._lin(colour)[:3] + (0.2,)
    return m


def light_cone(ctx, fr, key, apex, panel_at, panel_size, colour, strength=1.4, opacity=0.09):
    """The light-cone hint: four faint ray sheets from a small square at the projector's lens
    (world point apex) to the edges of the hologram panel (centre local panel_at)."""
    hw, hh = panel_size[0] / 2, panel_size[1] / 2
    pu, pv, pw = panel_at
    far = [fr.p(pu + su * hw, pv + sv * hh, pw) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    s = 0.08
    A = Vector(apex)
    near = [A - fr.r * s - fr.n * s, A + fr.r * s - fr.n * s, A + fr.r * s + fr.n * s, A - fr.r * s + fr.n * s]
    verts = [tuple(v - A) for v in near + far]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = geom.mesh_object(ctx, "cone_%s" % key, verts, faces, cone_material(ctx, colour, strength, opacity),
                         location=tuple(A), uv=None)
    me = o.data
    layer = me.uv_layers.new(name="UVMap")
    uv = []
    for f in me.polygons:
        for j, li in enumerate(f.loop_indices):
            vi = me.loops[li].vertex_index
            uv += [1.0 if j in (1, 2) else 0.0, 0.0 if vi < 4 else 1.0]
    layer.data.foreach_set("uv", uv)
    o.visible_shadow = False
    return o, far
