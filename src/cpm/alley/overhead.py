"""alley.overhead: the alley's ceiling of clutter, from `plan.overhead_lines` and `plan.tarps`:
sagging power and data cables from wall to wall, strings of bulbs (emissive geometry, with a few
real point lights), paper lanterns that sway, bunting, power drops down the faces to the
awnings, pipes across, tarps between neighbouring awnings and clear plastic sheets high over
the aisle.

Every line, string and tarp is one object tagged `cpm_prop=<kind>` (cable, string_lights,
bunting, pipe, tarp, plastic_sheet); every lantern is its own object, `cpm_prop=lantern`, its
origin at its hook, swaying periodically over the loop (`core.anim.wave`). The real lights are
`cpm_module_light=string` (under the strings of bulbs) and `cpm_module_light=lantern`. One
bulb and its light stutter together over the loop.
"""
import math

import bpy

from cpm.core import anim, layout as L

from . import kit, mats, plan, tex
from .kit import Mesh

BULB_SETS = {
    "warm": ("warm_lamp", "warm_cream", "warm_lamp", "warm_amber"),
    "party": ("neon_pink", "warm_lamp", "neon_cyan", "neon_yellow", "warm_lamp", "neon_green"),
    "amber": ("warm_amber", "warm_lamp"),
}
BULB_STRENGTH = 6.0
LANTERN_STRENGTH = 2.2
STRING_LIGHT_W = 70.0
LANTERN_LIGHT_W = 45.0
FLICKER_LINE = "span_span_07"
FLICKER_SEED = 5077
SWAY_DEG = (3.0, 5.0)


def _bulb_mat(ctx, color):
    return mats.glow(ctx, "bulb_%s" % color, color, BULB_STRENGTH)


def _cable(ctx, m, pts, r, mat=None):
    mat = mat or mats.flat(ctx, "cable", "#0b0c10", roughness=0.45)
    m.tube(pts, r, mat, sides=4, caps=True)


def _string(ctx, ln, set_name, flicker_index=None):
    m = Mesh()
    _cable(ctx, m, ln.points, ln.radius)
    holder = mats.flat(ctx, "bulb_holder", "#16171a", roughness=0.5)
    cols = BULB_SETS[set_name]
    for i, p in enumerate(ln.bulbs):
        col = cols[i % len(cols)]
        if flicker_index is not None and i == flicker_index:
            mat = mats.flicker_glow(ctx, "bulb_flicker", "warm_lamp", FLICKER_SEED, BULB_STRENGTH)
        else:
            mat = _bulb_mat(ctx, col)
        m.box((0.03, 0.03, 0.035), (p[0], p[1], p[2] - 0.03), holder)
        m.lathe([(0.012, -0.0), (0.034, 0.03), (0.03, 0.06), (0.0, 0.075)], (p[0], p[1], p[2] - 0.125), mat, sides=5,
                caps=True)
    o = m.emit(ctx, ln.name)
    return kit.tag(o, "cpm_prop", "string_lights")


def _point_light(ctx, name, p, color, watts, what, flicker=False):
    ld = bpy.data.lights.new(ctx.name(name), "POINT")
    ld.energy = watts
    ld.color = mats.lin(color)
    ld.shadow_soft_size = 0.12
    if hasattr(ld, "use_soft_falloff"):
        ld.use_soft_falloff = True
    lo = bpy.data.objects.new(ctx.name(name), ld)
    ctx.link(lo)
    lo.location = p
    kit.tag(lo, "cpm_module_light", what)
    if flicker:
        anim.flicker(ld, "energy", FLICKER_SEED, kind="stutter", on=watts, off=watts * 0.04)
    return lo


def _lantern(ctx, name, hook, r_, seed):
    """A paper lantern hung from `hook` (the object's origin), body below a short string."""
    color = plan.LANTERN_COLORS[seed % len(plan.LANTERN_COLORS)]
    paper = mats.surf(ctx, "lantern_%s" % color, lambda: tex.lantern(color, 220 + len(color)), roughness=0.9,
                      strength=LANTERN_STRENGTH)
    cap = mats.flat(ctx, "lantern_cap", "#1a1212", roughness=0.6)
    tassel = mats.flat(ctx, "tassel", "#e8c040", roughness=0.8)
    m = Mesh()
    rad = 0.14 + 0.08 * r_.random()
    h = rad * (1.6 + 0.6 * r_.random())
    drop = 0.12 + 0.15 * r_.random()
    m.tube([(0.0, 0.0, 0.0), (0.0, 0.0, -drop)], 0.006, cap, sides=3, caps=False)
    top = -drop
    m.prism(rad * 0.45, 0.04, (0, 0, top - 0.04), cap, sides=8)
    prof = [(rad * 0.45, 0.0), (rad * 0.88, h * 0.18), (rad, h * 0.5), (rad * 0.88, h * 0.82), (rad * 0.45, h)]
    m.lathe(prof, (0, 0, top - 0.04 - h), paper, sides=8, caps=False)
    m.prism(rad * 0.45, 0.04, (0, 0, top - 0.08 - h), cap, sides=8)
    m.prism(0.02, 0.14, (0, 0, top - 0.22 - h), tassel, sides=4, radius_top=0.008)
    o = m.emit(ctx, name, location=hook)
    kit.tag(o, "cpm_prop", "lantern")
    amp = math.radians(SWAY_DEG[0] + (SWAY_DEG[1] - SWAY_DEG[0]) * r_.random())
    cyc = r_.choice((1, 2, 3))
    ph = r_.random()
    anim.wave(o, "rotation_euler", 0.0, amp, cycles=cyc, index=0, phase_offset=ph)
    anim.wave(o, "rotation_euler", 0.0, amp * 0.6, cycles=cyc, index=1, phase_offset=(ph + 0.25) % 1.0)
    return o


def _bunting(ctx, ln):
    m = Mesh()
    _cable(ctx, m, ln.points, ln.radius)
    atlas = mats.surf(ctx, "flags", tex.flags, roughness=0.7)
    pts = ln.points
    for i, p in enumerate(ln.flags):
        # the line's direction near p
        j = min(range(len(pts) - 1), key=lambda k: math.dist(pts[k], p))
        a, b = pts[j], pts[j + 1]
        dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        n = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        t = (dx / n * 0.1, dy / n * 0.1, dz / n * 0.1)
        c = (i * 3) % 8
        u0, u1 = c / 8 + 0.01, (c + 1) / 8 - 0.01
        tri = [(p[0] - t[0], p[1] - t[1], p[2] - t[2] - 0.005), (p[0] + t[0], p[1] + t[1], p[2] + t[2] - 0.005),
               (p[0], p[1], p[2] - 0.24)]
        m.polygon(tri, atlas, [(u0, 1.0), (u1, 1.0), ((u0 + u1) / 2, 0.0)])
    o = m.emit(ctx, ln.name)
    return kit.tag(o, "cpm_prop", "bunting")


def _pipe(ctx, ln):
    m = Mesh()
    i = ln.extra.get("index", 0)
    body = mats.surf(ctx, "pipe_%d" % i, lambda: tex.rust_pipe(230 + i), roughness=0.5, metallic=0.4)
    steel = mats.flat(ctx, "bracket", "#30353d", roughness=0.5, metallic=0.8)
    m.tube(ln.points, ln.radius, body, sides=8, caps=True)
    for p in ln.points[1:-1]:
        m.prism(ln.radius * 1.35, 0.06, (p[0], p[1] - 0.03, p[2]), steel, sides=8, rot=(math.pi / 2, 0.0, 0.0))
    for p in (ln.points[0], ln.points[-1]):
        s = 1.0 if p[1] > 0 else -1.0
        m.box((0.16, 0.12, 0.02), (p[0], p[1] - s * 0.06, p[2] - ln.radius - 0.01), steel)
        m.box((0.16, 0.02, 0.22), (p[0], p[1] - s * 0.01, p[2] - ln.radius - 0.1), steel)
    o = m.emit(ctx, ln.name)
    return kit.tag(o, "cpm_prop", "pipe")


def _tarp(ctx, t):
    m = Mesh()
    if t["kind"] == "sheet":
        mat = mats.sheet(ctx)
        kind = "plastic_sheet"
    else:
        v = t["variant"]
        mat = mats.surf(ctx, "tarp_%d" % v, lambda: tex.tarp(v, 240 + v), roughness=0.45)
        kind = "tarp"
    m.grid(t["rows"], mat)
    if t["kind"] == "sheet":
        rope = mats.flat(ctx, "rope", "#c8c0a8", roughness=0.9)
        for row in (t["rows"][0], t["rows"][-1]):
            for p in (row[0], row[-1]):
                m.tube([(p[0], p[1], p[2]), (p[0], p[1], p[2] + 0.06)], 0.006, rope, sides=3)
    o = m.emit(ctx, t["name"])
    return kit.tag(o, "cpm_prop", kind)


def build(ctx):
    """Every overhead object. Returns (objects, lights, lantern objects)."""
    r = plan.rng("lanterns")
    lines, _refused = plan.overhead_lines()
    objs, lights, lanterns = [], [], []
    string_no = 0
    for ln in lines:
        if ln.kind in ("cable", "drop"):
            m = Mesh()
            _cable(ctx, m, ln.points, ln.radius)
            objs.append(kit.tag(m.emit(ctx, ln.name), "cpm_prop", "cable"))
        elif ln.kind in ("string_lights", "zig_lights"):
            set_name = ("warm", "party", "amber")[string_no % 3] if ln.kind == "zig_lights" else "warm"
            fl = len(ln.bulbs) // 3 if ln.name == FLICKER_LINE else None
            objs.append(_string(ctx, ln, set_name, fl))
            string_no += 1
            if ln.kind == "string_lights":
                for k, f in enumerate((0.3, 0.7)):
                    p = plan.along(ln.points, plan.length(ln.points) * f)
                    flick = fl is not None and k == 0
                    if flick:
                        p = ln.bulbs[fl]
                    lights.append(_point_light(ctx, "light_%s_%d" % (ln.name, k), (p[0], p[1], p[2] - 0.2),
                                               "warm_lamp", STRING_LIGHT_W, "string", flicker=flick))
        elif ln.kind in ("lanterns", "zig_lanterns"):
            m = Mesh()
            _cable(ctx, m, ln.points, ln.radius)
            objs.append(kit.tag(m.emit(ctx, ln.name), "cpm_prop", "cable"))
            for k, p in enumerate(ln.lanterns):
                lanterns.append(_lantern(ctx, "lantern_%s_%02d" % (ln.name, k), p, r, r.randrange(1 << 16)))
            if ln.kind == "lanterns":
                for k, f in enumerate((0.33, 0.67)):
                    p = plan.along(ln.points, plan.length(ln.points) * f)
                    lights.append(_point_light(ctx, "light_%s_%d" % (ln.name, k), (p[0], p[1], p[2] - 0.55),
                                               "#ff6a3a", LANTERN_LIGHT_W, "lantern"))
        elif ln.kind == "bunting":
            objs.append(_bunting(ctx, ln))
        elif ln.kind == "pipe":
            objs.append(_pipe(ctx, ln))
    for t in plan.tarps():
        objs.append(_tarp(ctx, t))
    for name, hook in plan.sneaker_hooks():
        objs.append(_sneakers(ctx, name, hook))
    return objs, lights, lanterns


def _sneakers(ctx, name, hook):
    """A pair of sneakers hung over a cable by their knotted laces, heel up, toe down."""
    cloth = mats.flat(ctx, "sneaker", "#c8c8cc", roughness=0.7)
    stripe = mats.flat(ctx, "sneaker_stripe", "#ff2ec4", roughness=0.6)
    sole = mats.flat(ctx, "sole", "#e8e8ea", roughness=0.6)
    lace = mats.flat(ctx, "lace", "#d8d8dc", roughness=0.8)
    m = Mesh()
    for k, (dx, drop, yaw) in enumerate(((-0.07, 0.38, 0.3), (0.08, 0.52, -0.5))):
        m.tube([(dx * 0.3, 0.0, -0.01), (dx, 0.0, -drop)], 0.006, lace, sides=3, caps=False)
        cx, cz = dx, -drop - 0.12
        rot = (1.25 + 0.2 * k, 0.0, yaw)
        m.box((0.1, 0.27, 0.1), (cx, 0.0, cz), cloth, rot=rot)
        off = kit.rot_xyz((0.0, 0.0, -0.06), rot)
        m.box((0.11, 0.29, 0.03), (cx + off[0], off[1], cz + off[2]), sole, rot=rot)
        off = kit.rot_xyz((0.052, 0.0, 0.01), rot)
        m.box((0.004, 0.16, 0.03), (cx + off[0], off[1], cz + off[2]), stripe, rot=rot)
    o = m.emit(ctx, name, location=hook)
    return kit.tag(o, "cpm_prop", "sneakers")
