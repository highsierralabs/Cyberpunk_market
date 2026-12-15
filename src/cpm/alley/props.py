"""alley.props: the low-poly prop builders. Each takes the module's Ctx and a `plan.Item` and
returns a `kit.Mesh` in the prop's own frame: centred on x and y, standing on z = 0 (a hanging
one hangs from its hook at the origin), its front toward -Y, inside the item's size. `build`
emits it as one object tagged `cpm_prop=<kind>` at the item's place.

Every texture is drawn by `alley.tex`; every name and mark is invented.
"""
import math

from cpm.core import layout as L

from . import kit, mats, tex
from .kit import Mesh

PLASTIC = ("#a82a2a", "#1f4aa0", "#2a7a3a", "#d8d8dc")
"""Stool and chair plastics: red, blue, green, white."""
CRATE_COLORS = ("wood", "#2a4aa0", "#a02a2a", "#c9a227")
GAS_COLORS = ("#a82a22", "#1f4a8a", "#d06a1a", "#2a6a3a", "#6a6e76")
DRUM_COLORS = ("#1f4a8a", "#6a3a22", "#c9a227", "#2a5a3a")
BIN_COLORS = ("#2a5a3a", "#1f3a6a", "#3a3d44")
BAG_COLORS = ("#0e1014", "#14203a", "#c8c8cc", "#1a3a24")
SCOOTER_COLORS = ("#c81e3a", "#1f6ab0", "#e8e4d8", "#2a2a30", "#3aa06a")


def _m(ctx, key, draw, **kw):
    return mats.surf(ctx, key, draw, **kw)


# ----------------------------------------------------------------------------- the floor's props


def drain(ctx, it):
    m = Mesh()
    g = _m(ctx, "drain", tex.drain_grate, roughness=0.4, metallic=0.7)
    w, d, _ = it.size
    m.quad([(-w / 2, -d / 2, 0.004), (w / 2, -d / 2, 0.004), (w / 2, d / 2, 0.004), (-w / 2, d / 2, 0.004)], g)
    return m


def manhole(ctx, it):
    m = Mesh()
    g = _m(ctx, "manhole_%d" % (it.seed % 2), lambda: tex.manhole(it.seed % 2), roughness=0.35, metallic=0.6)
    n, r = 14, it.size[0] / 2 - 0.01
    pts, uvs = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((r * math.cos(a), r * math.sin(a), 0.005))
        uvs.append((0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
    m.polygon(pts, g, uvs)
    return m


def floor_cable(ctx, it):
    """A fat power cable lying across the aisle from one stall's counter foot to the other,
    under a yellow-and-black ramp where people walk over it."""
    m = Mesh()
    rubber = mats.flat(ctx, "cable", "#0b0c10", roughness=0.45)
    ramp = _m(ctx, "ramp", tex.hazard, roughness=0.55)
    half = it.size[1] / 2
    sk = it.extra.get("skew", 0.0)
    pts = []
    for k in range(9):
        t = k / 8
        y = -half + 2 * half * t
        x = sk * math.sin(math.pi * t * 2) * 0.5
        pts.append((x, y, 0.016))
    m.tube(pts, 0.016, rubber, sides=4, caps=True)
    # the ramp: a trapezoid prism across the cable, 1.2 m long along it
    hw, hl, h = 0.22, 0.6, 0.045
    prof = [(-hw, 0.0), (-0.06, h), (0.06, h), (hw, 0.0)]
    for y0, y1 in ((-hl, -0.02), (0.02, hl)):
        v = [(x, y0, z) for x, z in prof] + [(x, y1, z) for x, z in prof]
        f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 2, 1, 0), (4, 5, 6, 7)]
        m.add(v, f, ramp)
    return m


def a_board(ctx, it):
    """An A-frame chalkboard menu standing in the aisle by a food stall."""
    m = Mesh()
    w, d, h = it.size
    board = _m(ctx, "menu_%d" % (it.seed % 4), lambda: tex.menu_board(it.seed % 4), roughness=0.85)
    frame = _m(ctx, "wood_dark", lambda: tex.wood(71, "#3a2414"), roughness=0.8)
    lean = math.atan2(d / 2 - 0.03, h)
    for sgn in (-1, 1):
        rot = (sgn * lean, 0.0, 0.0)
        c = (0.0, sgn * (d / 4 - 0.01), h / 2)
        m.box((w - 0.02, 0.025, h - 0.02), c, frame, rot=rot)
        # the board face on the outside of each leaf, fit UVs
        off = kit.rot_xyz((0.0, sgn * 0.014, 0.0), rot)
        fc = (c[0] + off[0], c[1] + off[1], c[2] + off[2])
        hw, hh = (w - 0.08) / 2, (h - 0.12) / 2
        corners = [(-hw, 0.0, -hh), (hw, 0.0, -hh), (hw, 0.0, hh), (-hw, 0.0, hh)]
        if sgn > 0:
            corners = [(hw, 0.0, -hh), (-hw, 0.0, -hh), (-hw, 0.0, hh), (hw, 0.0, hh)]
        q = [kit.add3(kit.rot_xyz(p, rot), fc) for p in corners]
        m.quad(q, board)
    return m


def litter(ctx, it):
    """A piece of litter: a can or a bottle on its side, a paper cup, a sheet of wet paper, a
    flattened carton, a takeaway box."""
    m = Mesh()
    t = it.extra.get("type", "can")
    sx, sy, sz = it.size
    if t == "can":
        v = it.seed % 3
        col = mats.flat(ctx, "can_%d" % v, ("#a82a2a", "#c8ccd0", "#2a6a3a")[v], roughness=0.3, metallic=0.8)
        m.prism(sx / 2 - 0.002, sy - 0.004, (0.0, -sy / 2 + 0.002, sz / 2), col, sides=6, rot=(-math.pi / 2, 0.0, 0.0))
    elif t == "bottle":
        g = mats.flat(ctx, "bottle_green", "#1f4a2a", roughness=0.15)
        m.prism(sx / 2 - 0.004, sy * 0.65, (0.0, -sy / 2 + 0.002, sz / 2), g, sides=6, rot=(-math.pi / 2, 0.0, 0.0))
        m.prism(sx / 4, sy * 0.33, (0.0, -sy / 2 + sy * 0.65, sz / 2), g, sides=6, rot=(-math.pi / 2, 0.0, 0.0))
    elif t == "cup":
        w = mats.flat(ctx, "paper_white", "#d8d4c8", roughness=0.8)
        m.prism(sx * 0.36, sz, (0, 0, 0), w, sides=6, radius_top=sx / 2 - 0.003)
    elif t == "paper":
        w = mats.flat(ctx, "paper_wet", "#8a8778", roughness=0.25)
        m.quad([(-sx / 2, -sy / 2, 0.003), (sx / 2, -sy / 2, 0.004), (sx / 2, sy / 2, 0.003), (-sx / 2, sy / 2, 0.005)], w,
               uv=None)
    elif t == "carton":
        b = _m(ctx, "carton_%d" % (it.seed % 3), lambda: tex.cardboard(130 + it.seed % 3), roughness=0.4)
        m.box((sx, sy, sz - 0.004), (0, 0, sz / 2), b)
    else:
        w = mats.flat(ctx, "paper_white", "#d8d4c8", roughness=0.8)
        m.box((sx, sy, sz), (0, 0, sz / 2), w, taper=(0.85, 0.85))
    return m


# ----------------------------------------------------------------------------- clutter


def crate(ctx, it):
    m = Mesh()
    sx, sy, sz = it.size
    v = it.variant % len(CRATE_COLORS)
    kind = CRATE_COLORS[v]
    mat = _m(ctx, "crate_%d" % v, lambda: tex.crate(kind, 80 + v), roughness=0.75 if v == 0 else 0.5)
    if v == 0:
        m.box((sx, sy, sz), (0, 0, sz / 2), mat)
        dark = _m(ctx, "wood_dark", lambda: tex.wood(71, "#3a2414"), roughness=0.8)
        for x in (-sx / 2 + 0.02, sx / 2 - 0.02):
            for y in (-sy / 2 + 0.02, sy / 2 - 0.02):
                m.box((0.045, 0.045, sz), (x, y, sz / 2), dark)
    else:
        # an open bottle crate: four walls and a bottom, so the top shows the inside
        t = 0.02
        m.box((sx, sy, t), (0, 0, t / 2), mat)
        m.box((sx, t, sz), (0, -sy / 2 + t / 2, sz / 2), mat)
        m.box((sx, t, sz), (0, sy / 2 - t / 2, sz / 2), mat)
        m.box((t, sy - 2 * t, sz), (-sx / 2 + t / 2, 0, sz / 2), mat)
        m.box((t, sy - 2 * t, sz), (sx / 2 - t / 2, 0, sz / 2), mat)
        if it.seed % 3 == 0:  # a few bottles inside
            glass = mats.flat(ctx, "bottle_green", "#1f4a2a", roughness=0.15)
            for k in range(4):
                bx, by = (-sx / 4 if k % 2 else sx / 4), (-sy / 5 if k // 2 else sy / 5)
                m.prism(0.035, sz * 0.9, (bx, by, t), glass, sides=6, radius_top=0.012)
    return m


def gas_bottle(ctx, it):
    m = Mesh()
    d, _, h = it.size
    r = d / 2 - 0.005
    v = it.variant % len(GAS_COLORS)
    body = _m(ctx, "gas_%d" % v, lambda: tex.gas_bottle(GAS_COLORS[v], 90 + v), roughness=0.45, metallic=0.3)
    steel = mats.flat(ctx, "steel", "#5c6470", roughness=0.35, metallic=1.0)
    m.lathe([(r * 0.85, 0.0), (r, 0.04), (r, h * 0.78), (r * 0.7, h * 0.88), (r * 0.35, h * 0.92)], (0, 0, 0), body,
            sides=10)
    m.prism(0.05, 0.07, (0, 0, h * 0.92), steel, sides=6)
    m.box((0.1, 0.02, 0.025), (0.0, 0.0, h * 0.95), steel)
    return m


def bin_(ctx, it):
    m = Mesh()
    sx, sy, sz = it.size
    v = it.variant % len(BIN_COLORS)
    if it.extra.get("type") == "wheelie":
        body = _m(ctx, "bin_%d" % v, lambda: tex.paint(BIN_COLORS[v], 100 + v, grime=0.35, scratches=8, stickers=2),
                  roughness=0.55)
        black = mats.flat(ctx, "tyre", "#0d0e10", roughness=0.8)
        m.box((sx * 0.86, sy * 0.86, sz - 0.12), (0, 0.02, (sz - 0.12) / 2 + 0.06), body, taper=(1.12, 1.1))
        m.box((sx, sy, 0.05), (0, 0.0, sz - 0.03), body, rot=(0.05, 0.0, 0.0))
        m.box((sx * 0.8, 0.04, 0.04), (0, sy / 2 - 0.02, sz - 0.1), black)
        for x in (-sx / 2 + 0.07, sx / 2 - 0.07):
            m.prism(0.08, 0.05, (x, sy / 2 - 0.1, 0.08), black, sides=8, rot=(0.0, math.pi / 2, 0.0))
    else:
        body = _m(ctx, "rbin_%d" % v, lambda: tex.ribbed(("#1f4a8a", "#4a4c55", "#c85a1a")[v], 110 + v), roughness=0.5)
        r = sx / 2 - 0.01
        m.lathe([(r * 0.82, 0.0), (r, sz - 0.08), (r * 1.0, sz - 0.04)], (0, 0, 0), body, sides=10)
        m.lathe([(r * 1.02, 0.0), (r * 1.02, 0.03), (r * 0.6, 0.06), (0.0, 0.07)], (0, 0, sz - 0.07), body, sides=10)
    return m


def trash_bag(ctx, it):
    m = Mesh()
    sx, sy, sz = it.size
    v = it.variant % len(BAG_COLORS)
    plastic = _m(ctx, "bag_%d" % v, lambda: tex.bag(BAG_COLORS[v], 120 + v), roughness=0.3)
    r = min(sx, sy) / 2 - 0.01
    w = (it.seed % 7) / 7.0
    m.lathe([(r * 0.7, 0.0), (r, sz * 0.25), (r * (0.92 + 0.08 * w), sz * 0.6), (r * 0.45, sz * 0.86),
             (0.04, sz * 0.92)], (0, 0, 0), plastic, sides=7, phase=w)
    m.prism(0.03, sz * 0.08, (0, 0, sz * 0.92), plastic, sides=4, radius_top=0.05)
    return m


def chair(ctx, it):
    m = Mesh()
    v = it.variant % len(PLASTIC)
    pl = mats.flat(ctx, "plastic_%d" % v, PLASTIC[v], roughness=0.45)
    sx, sy, sz = it.size
    if it.extra.get("type") == "stool":
        m.prism(sx / 2 - 0.01, 0.04, (0, 0, sz - 0.04), pl, sides=8)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            x, y = math.cos(a) * sx * 0.32, math.sin(a) * sx * 0.32
            m.box((0.035, 0.035, sz - 0.04), (x, y, (sz - 0.04) / 2), pl, taper=(0.7, 0.7))
    else:
        seat = 0.44
        m.box((sx - 0.02, sy * 0.85, 0.035), (0, -0.02, seat), pl)
        m.box((sx - 0.04, 0.03, sz - seat), (0, sy / 2 - 0.05, (sz + seat) / 2), pl, rot=(-0.12, 0.0, 0.0))
        for x in (-sx / 2 + 0.04, sx / 2 - 0.04):
            for y in (-sy / 2 + 0.04, sy / 2 - 0.1):
                m.box((0.03, 0.03, seat), (x, y, seat / 2), pl)
    return m


def box(ctx, it):
    m = Mesh()
    v = it.variant % 3
    board = _m(ctx, "carton_%d" % v, lambda: tex.cardboard(130 + v), roughness=0.85)
    sx, sy, sz = it.size
    m.box((sx, sy, sz), (0, 0, sz / 2), board)
    return m


def drum(ctx, it):
    m = Mesh()
    v = it.variant % len(DRUM_COLORS)
    body = _m(ctx, "drum_%d" % v, lambda: tex.drum(DRUM_COLORS[v], 140 + v), roughness=0.45, metallic=0.5)
    r = it.size[0] / 2 - 0.01
    h = it.size[2]
    m.lathe([(r, 0.0), (r, h)], (0, 0, 0), body, sides=12)
    return m


def jug(ctx, it):
    m = Mesh()
    pl = mats.flat(ctx, "jug_%d" % (it.variant % 2), ("#4a8ac8", "#a8c8e0")[it.variant % 2], roughness=0.15)
    cap = mats.flat(ctx, "plastic_1", PLASTIC[1], roughness=0.45)
    r = it.size[0] / 2 - 0.01
    h = it.size[2]
    m.lathe([(r * 0.9, 0.0), (r, 0.03), (r, h * 0.7), (r * 0.4, h * 0.88), (r * 0.3, h * 0.92)], (0, 0, 0), pl, sides=8)
    m.prism(r * 0.32, h * 0.08, (0, 0, h * 0.92), cap, sides=6)
    return m


def bucket(ctx, it):
    m = Mesh()
    v = it.variant % 3
    pl = mats.flat(ctx, "bucket_%d" % v, ("#c9a227", "#1f4aa0", "#a82a2a")[v], roughness=0.5)
    stick = mats.flat(ctx, "stick", "#8a6a44", roughness=0.7)
    mop = mats.flat(ctx, "mop", "#8a8478", roughness=0.95)
    r = it.size[0] / 2 - 0.01
    m.lathe([(r * 0.75, 0.0), (r, 0.3)], (0, 0, 0), pl, sides=8, caps=True)
    m.lathe([(r * 0.6, 0.0), (r * 0.4, 0.14)], (0.02, 0.0, 0.1), mop, sides=6)
    m.tube([(0.02, 0.0, 0.18), (0.06, 0.04, it.size[2] - 0.02)], 0.014, stick, sides=4)
    return m


def cooler(ctx, it):
    m = Mesh()
    v = it.variant % 3
    body = _m(ctx, "cooler_%d" % v, lambda: tex.cooler(("#1f4aa0", "#a82a2a", "#d8d8dc")[v], 150 + v), roughness=0.4)
    sx, sy, sz = it.size
    m.box((sx, sy, sz - 0.06), (0, 0, (sz - 0.06) / 2), body)
    m.box((sx + 0.01, sy + 0.01, 0.06), (0, 0, sz - 0.03), body)
    return m


def generator(ctx, it):
    m = Mesh()
    v = it.variant % 2
    body = _m(ctx, "generator_%d" % v, lambda: tex.generator(160 + v), roughness=0.45, metallic=0.3)
    frame = mats.flat(ctx, "frame_black", "#141518", roughness=0.5, metallic=0.6)
    sx, sy, sz = it.size
    m.box((sx * 0.8, sy * 0.75, sz * 0.75), (0, 0, sz * 0.42), body)
    for x in (-sx / 2 + 0.02, sx / 2 - 0.02):
        m.tube([(x, -sy / 2 + 0.02, 0.0), (x, -sy / 2 + 0.02, sz - 0.02), (x, sy / 2 - 0.02, sz - 0.02),
                (x, sy / 2 - 0.02, 0.0)], 0.015, frame, sides=4)
    m.prism(0.03, 0.12, (sx * 0.3, sy * 0.25, sz * 0.8), frame, sides=6)
    return m


def pallet(ctx, it):
    m = Mesh()
    w = _m(ctx, "pallet", lambda: tex.wood(170, "#8a6a44"), roughness=0.85)
    sx, sy, sz = it.size
    lean = 0.12
    for k in range(5):
        z = 0.08 + k * (sz - 0.14) / 4
        m.box((sx, 0.03, 0.09), (0, -sy / 2 + 0.035 + lean * z, z), w)
    for x in (-sx / 2 + 0.05, 0.0, sx / 2 - 0.05):
        m.box((0.09, 0.04, sz - 0.04), (x, -sy / 2 + 0.06 + lean * sz / 2, sz / 2), w, rot=(-lean, 0.0, 0.0))
    return m


def _wheel(m, center, r, tyre, hub, axis="x"):
    m.ring(center, r, 0.022, tyre, axis=axis, segments=12, sides=4)
    m.box((0.02, 0.06, 0.06) if axis == "x" else (0.06, 0.02, 0.06), center, hub)


def bicycle(ctx, it):
    """A bicycle along its own X (its length), front wheel at +X."""
    m = Mesh()
    v = it.variant % 4
    frame = mats.flat(ctx, "bike_%d" % v, ("#a82a2a", "#1f6ab0", "#2a2a30", "#c9a227")[v], roughness=0.35, metallic=0.6)
    tyre = mats.flat(ctx, "tyre", "#0d0e10", roughness=0.8)
    chrome = mats.flat(ctx, "chrome", "#a8aab0", roughness=0.2, metallic=1.0)
    r = 0.33
    fx, bx = 0.55, -0.55
    _wheel(m, (fx, 0.0, r), r, tyre, chrome, axis="y")
    _wheel(m, (bx, 0.0, r), r, tyre, chrome, axis="y")
    bb = (-0.05, 0.0, 0.32)
    seat = (-0.2, 0.0, 0.82)
    head = (0.38, 0.0, 0.85)
    for a, b in ((bx, 0.0, r), bb), (bb, seat), (seat, head), (bb, head), ((bx, 0.0, r), seat), (head, (fx, 0.0, r)):
        m.tube([a, b], 0.018, frame, sides=4)
    m.tube([(0.36, -0.24, 0.98), (0.4, 0.0, 0.95), (0.36, 0.24, 0.98)], 0.014, chrome, sides=4)
    m.box((0.22, 0.09, 0.04), (seat[0] - 0.02, 0.0, seat[2] + 0.06), tyre)
    m.tube([seat, (seat[0], 0.0, seat[2] + 0.04)], 0.015, chrome, sides=4)
    m.box((0.3, 0.26, 0.16), (0.62, 0.0, 0.82), _m(ctx, "crate_1", lambda: tex.crate(CRATE_COLORS[1], 81),
                                                  roughness=0.5))
    return m


def scooter(ctx, it):
    """A small motor scooter along its own X, front at +X: floorboard, leg shield, seat, two
    small wheels, handlebar with a dim headlight, a red tail light."""
    m = Mesh()
    v = it.variant % len(SCOOTER_COLORS)
    body = _m(ctx, "scooter_%d" % v, lambda: tex.scooter_body(SCOOTER_COLORS[v], 180 + v), roughness=0.3)
    tyre = mats.flat(ctx, "tyre", "#0d0e10", roughness=0.8)
    seat = mats.flat(ctx, "seat", "#141416", roughness=0.6)
    chrome = mats.flat(ctx, "chrome", "#a8aab0", roughness=0.2, metallic=1.0)
    lamp = mats.glow(ctx, "scooter_lamp", "#ffe2b8", 3.0)
    tail = mats.glow(ctx, "scooter_tail", "#ff2a3a", 2.0)
    r = 0.22
    for x in (0.62, -0.6):
        m.prism(r, 0.1, (x, 0.05, r), tyre, sides=10, rot=(math.pi / 2, 0.0, 0.0))
    m.box((0.7, 0.32, 0.08), (0.02, 0.0, 0.28), body)
    m.box((0.12, 0.42, 0.62), (0.45, 0.0, 0.6), body, rot=(0.0, -0.25, 0.0), taper=(1.0, 0.75))
    m.box((0.62, 0.38, 0.3), (-0.42, 0.0, 0.52), body, taper=(0.9, 0.85))
    m.box((0.58, 0.3, 0.09), (-0.38, 0.0, 0.72), seat)
    m.box((0.18, 0.2, 0.2), (0.62, 0.0, 0.32), body)
    m.tube([(0.5, 0.0, 0.88), (0.56, 0.0, 1.0)], 0.03, chrome, sides=4)
    m.tube([(0.56, -0.31, 1.02), (0.56, 0.31, 1.02)], 0.016, chrome, sides=4)
    m.box((0.1, 0.2, 0.1), (0.6, 0.0, 1.0), body)
    m.box((0.02, 0.12, 0.06), (0.655, 0.0, 1.0), lamp)
    m.box((0.02, 0.12, 0.04), (-0.735, 0.0, 0.56), tail)
    for y in (-0.22, 0.22):
        m.tube([(0.56, y, 1.02), (0.52, y * 1.15, 1.06)], 0.008, chrome, sides=3)
        m.box((0.02, 0.06, 0.04), (0.52, y * 1.15, 1.07), chrome)
    return m


def dumpster(ctx, it):
    m = Mesh()
    v = it.variant % 2
    body = _m(ctx, "dumpster_%d" % v, lambda: tex.dumpster(("#2a4a3a", "#1f3a6a")[v], 190 + v), roughness=0.55,
              metallic=0.4)
    lid = mats.flat(ctx, "lid_black", "#121316", roughness=0.4)
    tyre = mats.flat(ctx, "tyre", "#0d0e10", roughness=0.8)
    sx, sy, sz = it.size
    h = sz - 0.18
    m.box((sx - 0.08, sy - 0.16, h), (0, 0.02, 0.12 + h / 2), body, taper=(1.04, 1.12))
    m.box((sx / 2 - 0.02, sy - 0.06, 0.05), (-sx / 4, 0.0, sz - 0.05), lid, rot=(0.0, 0.03, 0.0))
    m.box((sx / 2 - 0.02, sy - 0.06, 0.05), (sx / 4, 0.0, sz - 0.03), lid, rot=(0.0, -0.05, 0.0))
    for x in (-sx / 2 + 0.15, sx / 2 - 0.15):
        for y in (-sy / 2 + 0.15, sy / 2 - 0.15):
            m.prism(0.06, 0.05, (x, y - 0.025, 0.06), tyre, sides=8, rot=(math.pi / 2, 0.0, 0.0))
    return m


def vending(ctx, it):
    m = Mesh()
    v = it.variant % len(tex.VENDING_THEMES)
    front = _m(ctx, "vending_%d" % v, lambda: tex.vending(v, 200 + v), roughness=0.25, strength=1.4)
    body = mats.flat(ctx, "vending_body_%d" % v, tex.VENDING_THEMES[v][0], roughness=0.4, metallic=0.3)
    sx, sy, sz = it.size
    m.box((sx, sy - 0.02, sz), (0, 0.01, sz / 2), body)
    m.quad([(-sx / 2 + 0.02, -sy / 2 - 0.001, 0.04), (sx / 2 - 0.02, -sy / 2 - 0.001, 0.04),
            (sx / 2 - 0.02, -sy / 2 - 0.001, sz - 0.04), (-sx / 2 + 0.02, -sy / 2 - 0.001, sz - 0.04)], front)
    return m


# ----------------------------------------------------------------------------- tables


def table(ctx, it):
    """A standing table: an oil drum with a round plank top, or an upturned cable spool, inside
    the table's radius (its top's radius is the layout's minus 2 cm)."""
    m = Mesh()
    R = it.size[0] / 2
    h = it.size[2]
    top = _m(ctx, "table_top", lambda: tex.wood(210, "#6a4a2a"), roughness=0.7)
    if it.extra.get("type") == "drum_table":
        body = _m(ctx, "drum_1", lambda: tex.drum(DRUM_COLORS[1], 141), roughness=0.45, metallic=0.5)
        m.lathe([(R * 0.82, 0.0), (R * 0.82, h - 0.05)], (0, 0, 0), body, sides=12)
        m.prism(R, 0.05, (0, 0, h - 0.05), top, sides=12)
    else:
        m.prism(R, 0.06, (0, 0, h - 0.06), top, sides=12)
        m.prism(R, 0.06, (0, 0, 0.0), top, sides=12)
        m.prism(R * 0.45, h - 0.12, (0, 0, 0.06), top, sides=8)
        rubber = mats.flat(ctx, "cable", "#0b0c10", roughness=0.45)
        for k in range(3):
            m.prism(R * 0.47 + 0.012, 0.04, (0, 0, 0.2 + k * 0.05), rubber, sides=8)
    return m


BUILDERS = {"drain": drain, "manhole": manhole, "floor_cable": floor_cable, "a_board": a_board, "crate": crate,
            "gas_bottle": gas_bottle, "bin": bin_, "trash_bag": trash_bag, "chair": chair, "box": box, "drum": drum,
            "jug": jug, "bucket": bucket, "cooler": cooler, "generator": generator, "pallet": pallet,
            "bicycle": bicycle, "scooter": scooter, "dumpster": dumpster, "vending": vending, "table": table,
            "litter": litter}


def build(ctx, it):
    """Emit item `it` as one object tagged cpm_prop=<kind>. Returns the object."""
    m = BUILDERS[it.kind](ctx, it)
    rot = (it.tilt[0], it.tilt[1], it.rot_z)
    o = m.emit(ctx, it.name, location=(it.x, it.y, it.z), rot=rot)
    return kit.tag(o, "cpm_prop", it.kind)
