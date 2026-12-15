"""The tops: each mass's roof slab, parapet and coping (and the setback terrace's railing),
then what stands on the roofs against the sky: water tanks on legs, lattice masts and poles
with blinking red aircraft lights, television aerials, dishes, stair huts with a lamp,
vents, condensers, a shack with a lit window, planters and junk on the terraces.

Every object is tagged `cpm_building=<side>`; the things on the roofs `cpm_prop=<kind>`
(water_tank, antenna, aerial, dish, roof_hut, vent, condenser, shack, planter, junk).
"""
import math

from cpm.core import layout as L

from . import plan as P
from .facade import tag
from .mesh import MB, Frame

PROP = {"tank": "water_tank", "mast": "antenna", "aerial": "aerial", "dish": "dish", "hut": "roof_hut",
        "vent": "vent", "condenser": "condenser", "shack": "shack", "planter": "planter", "junk": "junk"}


def parapets(ctx, S):
    """Roof slab, parapet (1 m) and coping of every mass; the terrace railing of a setback."""
    out = []
    for m in L.BUILDING_MASSES:
        s = L.side_sign(m.side)
        fy = m.face_y
        y_face = fy + s * m.setback
        yb = fy + s * m.depth
        z, t, h = m.height, 0.25, L.PARAPET_H
        st = P.STYLES[m.name]
        mb = MB()
        y0, y1 = sorted((y_face, yb))
        mb.box(m.x0, m.x1, y0, y1, z - 0.2, z, 0, skip=("bottom",))
        # parapet: front (the wall carried up), ends and back
        yi = y_face + s * t
        a0, a1 = sorted((y_face, yi))
        mb.box(m.x0, m.x1, a0, a1, z, z + h, 1)
        b0, b1 = sorted((yb - s * t, yb))
        mb.box(m.x0, m.x1, b0, b1, z, z + h, 3)
        mb.box(m.x0, m.x0 + t, y0, y1, z, z + h, 3)
        mb.box(m.x1 - t, m.x1, y0, y1, z, z + h, 3)
        # coping on the front parapet
        c0, c1 = sorted((y_face - s * 0.05, yi + s * 0.04))
        mb.box(m.x0, m.x1, c0, c1, z + h, z + h + 0.08, 2)
        o = mb.emit(ctx, m.name + "_roof", [S["roof"], S["wall_" + st.wall], S["coping"], S["party"]])
        out.append(tag(o, m.side))
        if m.setback_storeys:
            fr = Frame((0.0, fy, 0.0), (1.0, 0.0, 0.0), (0.0, -s, 0.0))
            rm = MB()
            zt = m.setback_z
            ln = m.x1 - m.x0
            fr.rect(rm, m.x0, m.x1, zt, zt + 1.05, 0.0, 0, uv=[(0, 0), (ln / 2, 0), (ln / 2, 1.05), (0, 1.05)])
            fr.box(rm, m.x0, m.x1, zt + 1.03, zt + 1.08, -0.04, 0.02, 1)
            post = m.x0 + 0.1
            while post < m.x1:
                fr.box(rm, post, post + 0.05, zt, zt + 1.05, -0.03, 0.02, 1)
                post += 2.0
            o = rm.emit(ctx, m.name + "_terrace_rail", [S["railing_b"], S["steel"]])
            out.append(tag(o, m.side))
    return out


def _tank(mb, it, r):
    x, y, z, rad = it.x, it.y, it.z, it.size
    legs, th = it.info["legs"], it.info["h"]
    zp = z + legs
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        lx, ly = x + rad * 0.8 * math.cos(a), y + rad * 0.8 * math.sin(a)
        mb.box(lx - 0.07, lx + 0.07, ly - 0.07, ly + 0.07, z, zp, 0)
    for k in range(4):
        a0 = math.pi / 4 + k * math.pi / 2
        a1 = a0 + math.pi / 2
        p0 = (x + rad * 0.8 * math.cos(a0), y + rad * 0.8 * math.sin(a0))
        p1 = (x + rad * 0.8 * math.cos(a1), y + rad * 0.8 * math.sin(a1))
        mb.tube([(p0[0], p0[1], z + 0.15), (p1[0], p1[1], zp - 0.1)], 0.02, 3, 0)
    mb.box(x - rad * 0.95, x + rad * 0.95, y - rad * 0.95, y + rad * 0.95, zp, zp + 0.1, 0)
    mb.prism(x, y, zp + 0.1, rad, th, 10, 1)
    mb.prism(x, y, zp + 0.1 + th, rad * 1.05, 0.55 * rad, 10, 2, r_top=0.08)
    mb.tube([(x - rad - 0.05, y, zp + th - 0.2), (x - rad - 0.15, y, zp + th - 0.4), (x - rad - 0.15, y, z + 0.05)],
            0.05, 4, 0)
    ly = y - rad - 0.1
    for dx in (-0.18, 0.18):
        mb.box(x + dx - 0.02, x + dx + 0.02, ly - 0.02, ly + 0.02, z, zp + th + 0.1, 0)
    zz = z + 0.3
    while zz < zp + th:
        mb.box(x - 0.18, x + 0.18, ly - 0.015, ly + 0.015, zz, zz + 0.03, 0)
        zz += 0.3


def _mast(mb, it, r, lights):
    x, y, z, h = it.x, it.y, it.z, it.size
    if h > 4.5:
        # a lattice of three legs with braces
        w = 0.35
        legs = [(x + w * math.cos(a), y + w * math.sin(a)) for a in (0.3, 0.3 + 2.094, 0.3 + 4.189)]
        for lx, ly in legs:
            mb.tube([(lx, ly, z), (x + (lx - x) * 0.3, y + (ly - y) * 0.3, z + h)], 0.03, 4, 0)
        zz = z + 0.6
        while zz < z + h - 0.4:
            t = (zz - z) / h
            pts = [(x + (lx - x) * (1 - 0.7 * t), y + (ly - y) * (1 - 0.7 * t), zz) for lx, ly in legs]
            for k in range(3):
                mb.tube([pts[k], pts[(k + 1) % 3]], 0.012, 3, 0, caps=False)
            zz += 0.8
        for k in range(r.randint(2, 4)):
            zz = z + h * r.uniform(0.5, 0.95)
            a = r.uniform(0, math.pi)
            dx, dy = 0.7 * math.cos(a), 0.7 * math.sin(a)
            mb.tube([(x - dx, y - dy, zz), (x + dx, y + dy, zz)], 0.015, 3, 0)
            if r.random() < 0.5:
                mb.box(x + dx - 0.06, x + dx + 0.06, y + dy - 0.06, y + dy + 0.06, zz - 0.4, zz + 0.4, 1)
        mb.tube([(x, y, z + h), (x, y, z + h + 1.2)], 0.02, 4, 0)
        top = (x, y, z + h + 1.25)
    else:
        mb.tube([(x, y, z), (x, y, z + h)], 0.04, 5, 0)
        for k in range(3):
            zz = z + h * (0.55 + 0.15 * k)
            mb.tube([(x - 0.5, y, zz), (x + 0.5, y, zz)], 0.012, 3, 0)
        top = (x, y, z + h + 0.05)
    if it.info.get("light"):
        lights.append(top)


def _aerial(mb, it, r):
    x, y, z, h = it.x, it.y, it.z, it.size
    mb.tube([(x, y, z), (x, y, z + h)], 0.02, 4, 0)
    a = r.uniform(0, math.pi)
    for k in range(r.randint(4, 7)):
        zz = z + h - 0.12 * k
        ln = 0.6 - 0.05 * k
        dx, dy = ln * math.cos(a), ln * math.sin(a)
        mb.tube([(x - dx, y - dy, zz), (x + dx, y + dy, zz)], 0.008, 3, 0, caps=False)
    mb.tube([(x, y, z + h * 0.6), (x + 0.6, y + 0.4, z)], 0.006, 3, 0, caps=False)


def _dish(mb, it, r):
    x, y, z, rad = it.x, it.y, it.z, it.size
    mb.tube([(x, y, z), (x, y, z + 0.9)], 0.03, 4, 0)
    a = r.uniform(0, 2 * math.pi)
    ax = (math.cos(a) * 0.8, math.sin(a) * 0.8, 0.6)
    n = math.sqrt(sum(c * c for c in ax))
    ax = tuple(c / n for c in ax)
    side = (-ax[1], ax[0], 0.0)
    sl = math.hypot(side[0], side[1]) or 1.0
    side = (side[0] / sl, side[1] / sl, 0.0)
    up = (ax[1] * side[2] - ax[2] * side[1], ax[2] * side[0] - ax[0] * side[2], ax[0] * side[1] - ax[1] * side[0])
    c = (x, y, z + 1.0)
    base = len(mb.v)
    for k in range(8):
        t = 2 * math.pi * k / 8
        mb.v.append(tuple(c[i] + ax[i] * rad * 0.3 + (side[i] * math.cos(t) + up[i] * math.sin(t)) * rad
                          for i in range(3)))
    mb.v.append(c)
    for k in range(8):
        mb.f.append((base + (k + 1) % 8, base + k, base + 8))
        mb.m.append(1)
        mb.uv.append(None)
    mb.f.append(tuple(base + k for k in range(8)))
    mb.m.append(1)
    mb.uv.append(None)
    mb.tube([c, tuple(c[i] + ax[i] * rad * 1.1 for i in range(3))], 0.012, 3, 0)


def _hut(mb, it, r, s, lamps):
    x, y, z, w = it.x, it.y, it.z, it.size
    d = 2.2
    h = 2.6
    mb.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, 0)
    mb.box(x - w / 2 - 0.1, x + w / 2 + 0.1, y - d / 2 - 0.1, y + d / 2 + 0.1, z + h, z + h + 0.12, 3)
    # the door looks at the alley
    yd = y - s * (d / 2 + 0.01)
    fr = Frame((0.0, yd, 0.0), (1.0, 0.0, 0.0), (0.0, -s, 0.0))
    fr.rect(mb, x - 0.45, x + 0.45, z, z + 2.0, 0.0, 1, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    fr.box(mb, x - 0.1, x + 0.1, z + 2.15, z + 2.25, 0.0, 0.12, 2)
    lamps.append(fr.p(x, z + 2.1, 0.35))


def _vent(mb, it, r):
    x, y, z, w = it.x, it.y, it.z, it.size
    if r.random() < 0.5:
        mb.box(x - w / 2, x + w / 2, y - w / 3, y + w / 3, z, z + w * 0.8, 0)
        mb.box(x - w / 2 - 0.05, x + w / 2 + 0.05, y - w / 3 - 0.05, y + w / 3 + 0.05, z + w * 0.8, z + w * 0.85, 0)
    else:
        mb.prism(x, y, z, w * 0.25, w * 1.2, 6, 0)
        mb.prism(x, y, z + w * 1.2, w * 0.4, w * 0.2, 6, 0, r_top=0.02)


def _condenser(mb, it, r):
    x, y, z, w = it.x, it.y, it.z, it.size
    mb.box(x - w / 2, x + w / 2, y - w / 2.5, y + w / 2.5, z + 0.1, z + w * 0.75, 0)
    mb.prism(x, y, z + w * 0.75, w * 0.32, 0.02, 8, 1)
    for dx in (-w / 2 + 0.05, w / 2 - 0.1):
        mb.box(x + dx, x + dx + 0.05, y - w / 2.5, y + w / 2.5, z, z + 0.1, 2)
    mb.tube([(x + w / 2, y, z + 0.3), (x + w / 2 + 0.3, y, z + 0.3), (x + w / 2 + 0.3, y, z + 0.02)], 0.025, 4, 2)


def _shack(mb, it, r, s):
    x, y, z, w = it.x, it.y, it.z, it.size
    d, h = 2.0, 2.3
    mb.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, 0)
    mb.box(x - w / 2 - 0.2, x + w / 2 + 0.2, y - d / 2 - 0.2, y + d / 2 + 0.2, z + h, z + h + 0.08, 0)
    yd = y - s * (d / 2 + 0.01)
    fr = Frame((0.0, yd, 0.0), (1.0, 0.0, 0.0), (0.0, -s, 0.0))
    fr.rect(mb, x - w / 2 + 0.3, x - w / 2 + 1.3, z + 1.0, z + 1.5, 0.0, 1, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _planter(mb, it, r):
    x, y, z = it.x, it.y, it.z
    w = r.uniform(0.6, 1.2)
    mb.box(x - w / 2, x + w / 2, y - 0.25, y + 0.25, z, z + 0.4, 0)
    for k in range(r.randint(2, 4)):
        px = x + r.uniform(-w / 2 + 0.1, w / 2 - 0.1)
        h = r.uniform(0.3, 1.0)
        mb.prism(px, y, z + 0.4, 0.2, h * 0.6, 5, 1, r_top=0.3, rot=r.uniform(0, 1))
        mb.prism(px, y, z + 0.4 + h * 0.6, 0.3, h * 0.4, 5, 1, r_top=0.05, rot=r.uniform(0, 1))


def _junk(mb, it, r):
    x, y, z = it.x, it.y, it.z
    for k in range(r.randint(2, 5)):
        s = r.uniform(0.3, 0.7)
        px, py = x + r.uniform(-0.6, 0.6), y + r.uniform(-0.2, 0.2)
        mb.box(px - s / 2, px + s / 2, py - s / 2.4, py + s / 2.4, z, z + s * 0.8, r.randrange(2))


def roof_items(ctx, S):
    """Everything in `plan.make().roof`, each its own object; the aircraft lights (blinking
    emissive caps, four phases) and the huts' lamps."""
    from .facade import _lamp
    out = []
    lights, lamps = [], []
    for k, it in enumerate(P.make().roof):
        m = P.MASS[it.mass]
        s = L.side_sign(m.side)
        r = P.rng("roof_%s_%d" % (it.mass, k))
        mb = MB()
        if it.kind == "tank":
            _tank(mb, it, r)
            mats = [S["rusty"], S[it.info["mat"]], S["corrugated"]]
        elif it.kind == "mast":
            _mast(mb, it, r, lights)
            mats = [S["steel"], S["plastic_w"]]
        elif it.kind == "aerial":
            _aerial(mb, it, r)
            mats = [S["steel"]]
        elif it.kind == "dish":
            _dish(mb, it, r)
            mats = [S["steel"], S["dish"]]
        elif it.kind == "hut":
            _hut(mb, it, r, s, lamps)
            mats = [S["party"], S["hut_door"], S["lamp"], S["coping"]]
        elif it.kind == "vent":
            _vent(mb, it, r)
            mats = [S["steel"]]
        elif it.kind == "condenser":
            _condenser(mb, it, r)
            mats = [S["ac_body"], S["black"], S["steel"]]
        elif it.kind == "shack":
            _shack(mb, it, r, s)
            mats = [S["corrugated"], S["strip"]]
        elif it.kind == "planter":
            _planter(mb, it, r)
            mats = [S["cardboard"], S["foliage"]]
        else:
            _junk(mb, it, r)
            mats = [S["cardboard"], S["plastic"]]
        o = mb.emit(ctx, "%s_%s_%d" % (it.mass, it.kind, k), mats)
        out.append(tag(o, m.side, PROP.get(it.kind, it.kind)))
    # aircraft lights: a small cap at each light point, on one of four blink phases
    for k, (x, y, z) in enumerate(lights):
        mb = MB()
        mb.cbox((x, y, z + 0.06), (0.14, 0.14, 0.12), 0)
        side = "south" if y < 0 else "north"
        o = mb.emit(ctx, "aircraft_light_%d" % k, [S["blink_%d" % (k % 4)]])
        out.append(tag(o, side, "aircraft_light"))
    for k, q in enumerate(lamps):
        out.append(_lamp(ctx, q, "south" if q[1] < 0 else "north", "window", 30.0, "#ffd0a0", "hut_lamp_%d" % k))
    return out


def build_roofs(ctx, S):
    """Parapets, terraces and the roof items."""
    return parapets(ctx, S) + roof_items(ctx, S)
