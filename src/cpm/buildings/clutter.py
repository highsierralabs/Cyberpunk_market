"""What hangs on the faces: balconies (open, enclosed, caged) with their clutter, window cages,
air-conditioners on brackets with wet stains under them, laundry on poles, fire escapes
zigzagging up, downpipes and conduits, horizontal cable runs, small dishes and balcony lamps.

Each piece is its own object, tagged `cpm_building=<side>` and `cpm_prop=<kind>` (balcony,
cage, ac_unit, laundry, fire_escape, pipe, conduit, dish); lamps' lights carry
`cpm_module_light=window`.
"""
import math

import bpy

from cpm.core import layout as L, palette, scene

from . import plan as P
from .facade import FIT, frame_of, tag
from .mesh import MB

LIMIT = 2800


def _emit(ctx, mb, name, mats, side, prop):
    if not len(mb):
        return None
    return tag(mb.emit(ctx, name, mats), side, prop)


def _rail(fr, mb, u0, u1, z0, h, d0, d1, mi, at_u=None):
    """A railing panel 1 m texture (64 x 32 = 2 m x 1 m) along u at depth d1 (at_u None) or
    along d at u = at_u."""
    if at_u is None:
        ln = abs(u1 - u0)
        fr.rect(mb, u0, u1, z0, z0 + h, d1, mi, uv=[(0, 0), (ln / 2, 0), (ln / 2, h), (0, h)])
    else:
        ln = abs(d1 - d0)
        fr.poly(mb, [(at_u, z0, d0), (at_u, z0, d1), (at_u, z0 + h, d1), (at_u, z0 + h, d0)], mi,
                uv=[(0, 0), (ln / 2, 0), (ln / 2, h), (0, h)], facing=fr.U)


def _stuff(fr, mb, r, u0, u1, z, d0, d1, mi_box, mi_pot, mi_leaf, mi_plastic, n=None):
    """A few things on a floor: pots with plants, boxes, a barrel, a stool."""
    n = n if n is not None else r.randint(2, 5)
    for k in range(n):
        u = r.uniform(u0 + 0.2, u1 - 0.2)
        d = r.uniform(d0 + 0.15, d1 - 0.15)
        q = fr.p(u, z, d)
        kind = r.random()
        if kind < 0.4:
            rr = r.uniform(0.1, 0.18)
            h = r.uniform(0.18, 0.32)
            mb.prism(q[0], q[1], z, rr, h, 6, mi_pot, r_top=rr * 1.15)
            lh = r.uniform(0.25, 0.8)
            mb.prism(q[0], q[1], z + h, rr * 1.4, lh * 0.6, 5, mi_leaf, r_top=rr * 1.7, rot=r.uniform(0, 1))
            mb.prism(q[0], q[1], z + h + lh * 0.6, rr * 1.7, lh * 0.4, 5, mi_leaf, r_top=rr * 0.3, rot=r.uniform(0, 1))
        elif kind < 0.7:
            s = r.uniform(0.25, 0.45)
            hh = 0.0
            for j in range(r.randint(1, 3)):
                mb.cbox((q[0] + r.uniform(-0.04, 0.04), q[1] + r.uniform(-0.04, 0.04), z + hh + s * 0.4),
                        (s, s * 0.9, s * 0.8), mi_box)
                hh += s * 0.8
                s *= 0.85
        elif kind < 0.85:
            mb.prism(q[0], q[1], z, r.uniform(0.18, 0.25), r.uniform(0.5, 0.8), 8, mi_plastic)
        else:
            mb.prism(q[0], q[1], z + 0.42, 0.17, 0.04, 6, mi_plastic)
            mb.prism(q[0], q[1], z, 0.03, 0.42, 4, mi_plastic)


def balcony(ctx, S, f, pr, windows):
    """A balcony slab with railings (or sheet panels, or a cage), its clutter, maybe washing
    under the slab above and a bare lamp by the door."""
    fr = frame_of(f)
    r = P.rng("balcony_%d" % pr.seed)
    st = pr.info["style"]
    floor = pr.info["floor"]
    u0, u1, d = pr.u0, pr.u1, pr.d1
    mats = [S["coping"], S["railing"], S["railing_b"], S["corrugated"], S["cage"], S["cardboard"], S["pot"],
            S["foliage"], S["plastic"], S["laundry"], S["laundry_b"], S["tube"], S["steel"]]
    mb = MB()
    fr.box(mb, u0, u1, floor - 0.18, floor, 0.0, d, 0)
    fr.box(mb, u0, u1, floor - 0.26, floor - 0.18, d - 0.06, d, 0)
    if st == "caged":
        h = 2.55
        _rail(fr, mb, u0, u1, floor, h, 0, d, 4)
        _rail(fr, mb, u0, u1, floor, h, 0.0, d, 4, at_u=u0)
        _rail(fr, mb, u0, u1, floor, h, 0.0, d, 4, at_u=u1)
        fr.poly(mb, [(u0, floor + h, 0), (u1, floor + h, 0), (u1, floor + h, d), (u0, floor + h, d)], 4,
                uv=[(0, 0), ((u1 - u0) / 1.5, 0), ((u1 - u0) / 1.5, d / 1.5), (0, d / 1.5)], facing=fr.Z)
    elif st == "enclosed":
        _rail(fr, mb, u0, u1, floor, 1.05, 0, d, 3)
        _rail(fr, mb, u0, u1, floor, 1.05, 0.0, d, 3, at_u=u0)
        _rail(fr, mb, u0, u1, floor, 1.05, 0.0, d, 3, at_u=u1)
        fr.box(mb, u0, u1, floor + 1.05, floor + 1.09, d - 0.04, d, 12)
    else:
        mi = 1 if r.random() < 0.5 else 2
        _rail(fr, mb, u0, u1, floor, 1.05, 0, d, mi)
        _rail(fr, mb, u0, u1, floor, 1.05, 0.0, d, mi, at_u=u0)
        _rail(fr, mb, u0, u1, floor, 1.05, 0.0, d, mi, at_u=u1)
    _stuff(fr, mb, r, u0, u1, floor, 0.0, d, 5, 6, 7, 8)
    if r.random() < 0.45:
        # washing on a line under the slab above
        zt = floor + 2.55
        zb = zt - r.uniform(0.6, 0.95)
        dd = r.uniform(0.35, d - 0.1)
        ln = u1 - u0 - 0.2
        off = r.uniform(0, 3)
        fr.rect(mb, u0 + 0.1, u1 - 0.1, zb, zt, dd, 9 + r.randrange(2),
                uv=[(off, 0), (off + ln / 4, 0), (off + ln / 4, 1), (off, 1)])
        fr.box(mb, u0 + 0.05, u1 - 0.05, zt - 0.01, zt + 0.01, dd - 0.01, dd + 0.01, 12)
    o = _emit(ctx, mb, "%s_balcony_%.1f_%d" % (f.name, u0, int(floor)), mats, f.side, "balcony")
    out = [o]
    if r.random() < 0.4:
        lm = MB()
        uc = u0 + 0.25 if r.random() < 0.5 else u1 - 0.65
        fr.box(lm, uc, uc + 0.4, floor + 2.35, floor + 2.4, 0.0, 0.05, 0)
        lo = lm.emit(ctx, "%s_balcony_lamp_%.1f_%d" % (f.name, u0, int(floor)), [S["tube"] if r.random() < 0.7 else S["tube_pink"]])
        out.append(tag(lo, f.side))
        li = bpy.data.lights.new(ctx.name("%s_bl_%.1f_%d" % (f.name, u0, int(floor))), "POINT")
        li.energy = r.uniform(18.0, 32.0)
        li.color = palette.linear(r.choice(("#e8fff0", "#ffd8a8", "#d8e8ff")))
        li.shadow_soft_size = 0.15
        lob = bpy.data.objects.new(li.name, li)
        lob.location = fr.p(uc + 0.2, floor + 2.25, 0.25)
        ctx.link(lob)
        lob.visible_transmission = False
        lob.visible_glossy = False
        scene.tag(lob, "cpm_module_light", "window")
        out.append(lob)
    return out


def cage(ctx, S, f, pr):
    """A window cage: a mesh box out from the wall round a window, a plate floor, things in it."""
    fr = frame_of(f)
    r = P.rng("cage_%d" % pr.seed)
    u0, u1, z0, z1, d = pr.u0, pr.u1, pr.z0, pr.z1, pr.d1
    mats = [S["cage"], S["steel"], S["cardboard"], S["pot"], S["foliage"], S["plastic"]]
    mb = MB()
    hw, hh = (u1 - u0) / 1.5, (z1 - z0) / 1.5
    fr.rect(mb, u0, u1, z0, z1, d, 0, uv=[(0, 0), (hw, 0), (hw, hh), (0, hh)])
    for u in (u0, u1):
        fr.poly(mb, [(u, z0, 0), (u, z0, d), (u, z1, d), (u, z1, 0)], 0,
                uv=[(0, 0), (d / 1.5, 0), (d / 1.5, hh), (0, hh)], facing=fr.U if u == u0 else -fr.U)
    fr.poly(mb, [(u0, z1, 0), (u1, z1, 0), (u1, z1, d), (u0, z1, d)], 0,
            uv=[(0, 0), (hw, 0), (hw, d / 1.5), (0, d / 1.5)], facing=fr.Z)
    fr.box(mb, u0, u1, z0 - 0.04, z0, 0.0, d, 1)
    _stuff(fr, mb, r, u0, u1, z0, 0.0, d, 2, 3, 4, 5, n=r.randint(1, 3))
    return [_emit(ctx, mb, "%s_cage_%.1f_%d" % (f.name, u0, int(z0)), mats, f.side, "cage")]


def ac_unit(ctx, S, f, pr, windows, stains):
    """An air-conditioner on two brackets, its grille, a pipe stub, and a wet stain under it
    (into the face's stain sheet, stopping above the window below)."""
    fr = frame_of(f)
    r = P.rng("ac_%d" % pr.seed)
    u0, u1, z0, z1, d = pr.u0, pr.u1, pr.z0, pr.z1, pr.d1
    mb = MB()
    fr.box(mb, u0, u1, z0, z1, 0.03, d, 0)
    fr.rect(mb, u0 + 0.06, u1 - 0.06, z0 + 0.06, z1 - 0.06, d + 0.002, 1, uv=FIT)
    for u in (u0 + 0.08, u1 - 0.12):
        fr.box(mb, u, u + 0.04, z0 - 0.05, z0, 0.0, d + 0.02, 2)
        q0, q1 = fr.p(u + 0.02, z0 - 0.04, d), fr.p(u + 0.02, z0 - 0.35, 0.0)
        mb.tube([q0, q1], 0.012, 3, 2)
    side = r.choice((u0 + 0.1, u1 - 0.1))
    mb.tube([fr.p(side, z0 + 0.1, 0.15), fr.p(side, z0 - 0.25, 0.15), fr.p(side + 0.05, z0 - 0.35, 0.05)],
            0.015, 4, 3)
    o = _emit(ctx, mb, "%s_ac_%.1f_%d" % (f.name, u0, int(z0 * 10)), [S["ac_body"], S["ac_grille"], S["steel"],
                                                                          S["conduit"]], f.side, "ac_unit")
    # the stain: from under the unit down, above the next window or the stall band
    uc = (u0 + u1) / 2 + r.uniform(-0.15, 0.15)
    below = [w.z1 for w in windows if w.face == f.name and w.u0 - 0.3 < uc < w.u1 + 0.3 and w.z1 < z0]
    bottom = max([z0 - r.uniform(1.2, 2.6)] + [b + 0.15 for b in below] + [P.STALL_BAND_TOP + 0.1, f.z0 + 0.05])
    if z0 - bottom > 0.3:
        w = r.uniform(0.2, 0.4)
        off = r.randrange(4) * 0.25
        fr.rect(stains, uc - w / 2, uc + w / 2, bottom, z0, 0.012, 0,
                uv=[(off, 0), (off + 0.25, 0), (off + 0.25, 1), (off, 1)])
    return [o]


def pole(ctx, S, f, pr):
    """A laundry pole out of the window's head with washing hung along it."""
    fr = frame_of(f)
    r = P.rng("pole_%d" % pr.seed)
    uc = (pr.u0 + pr.u1) / 2 + r.uniform(-0.2, 0.2)
    zt = pr.z1 - 0.05
    ln = pr.d1
    mb = MB()
    mb.tube([fr.p(uc, zt - 0.05, -0.1), fr.p(uc, zt + 0.12, ln)], 0.025, 5, 0)
    zb = zt - r.uniform(0.55, 0.95)
    off = r.uniform(0, 3)
    span = (ln - 0.3) / 4
    fr.poly(mb, [(uc, zb, 0.3), (uc, zb, ln - 0.05), (uc, zt + 0.1, ln - 0.05), (uc, zt + 0.01, 0.3)],
            1 + r.randrange(2), uv=[(off, 0), (off + span, 0), (off + span, 1), (off, 1)], facing=fr.U)
    out = [_emit(ctx, mb, "%s_pole_%.1f_%d" % (f.name, uc, int(zt * 10)), [S["tank_wood"], S["laundry"],
                                                                           S["laundry_b"]], f.side, "laundry")]
    if zt < POLE_LIT_BELOW:
        # T11: the windows' light either side of the washing, which hangs edge-on to the face and
        # faces along the alley (unlit, the laundry was not seen in any still)
        for k, du in enumerate((-0.7, 0.7)):
            li = bpy.data.lights.new(ctx.name("%s_pl_%.1f_%d_%d" % (f.name, uc, int(zt * 10), k)), "POINT")
            li.energy = 35.0
            li.color = palette.linear("#ffd8a8")
            li.shadow_soft_size = 0.2
            lob = bpy.data.objects.new(li.name, li)
            lob.location = fr.p(uc + du, zb + 0.1, min(ln * 0.5, 0.8))
            ctx.link(lob)
            lob.visible_transmission = False
            lob.visible_glossy = False
            scene.tag(lob, "cpm_module_light", "window")
            out.append(lob)
    return out


POLE_LIT_BELOW = 22.0
"""Laundry poles whose top is below this (metres) get a warm light under their washing (T11)."""


def fire_escape(ctx, S, f, pr):
    """Landings at each storey of the run (grating, frame, railings), stairs zigzagging between
    them, struts into the wall, and a drop ladder under the lowest."""
    fr = frame_of(f)
    r = P.rng("fire_%d" % pr.seed)
    u0, u1, d = pr.u0, pr.u1, pr.d1
    runs = pr.info["storeys"]
    mats = [S["fe"], S["grating"], S["railing_b"]]
    out, mb, part = [], MB(), 0
    for k, i in enumerate(runs):
        z = L.storey_z(i)
        if len(mb) > LIMIT - 200:
            out.append(_emit(ctx, mb, "%s_fire_%.1f_%d" % (f.name, u0, part), mats, f.side, "fire_escape"))
            mb, part = MB(), part + 1
        fr.poly(mb, [(u0, z, 0.02), (u1, z, 0.02), (u1, z, d), (u0, z, d)], 1,
                uv=[(0, 0), ((u1 - u0), 0), ((u1 - u0), d), (0, d)], facing=fr.Z)
        fr.box(mb, u0, u1, z - 0.08, z, d - 0.05, d, 0)
        fr.box(mb, u0, u0 + 0.05, z - 0.08, z, 0.0, d, 0)
        fr.box(mb, u1 - 0.05, u1, z - 0.08, z, 0.0, d, 0)
        _rail(fr, mb, u0, u1, z, 1.0, 0, d, 2)
        _rail(fr, mb, u0, u1, z, 1.0, 0.0, d, 2, at_u=u0)
        _rail(fr, mb, u0, u1, z, 1.0, 0.0, d, 2, at_u=u1)
        fr.box(mb, u0, u1, z + 0.98, z + 1.03, d - 0.04, d, 0)
        for u in (u0 + 0.1, u1 - 0.1):
            mb.tube([fr.p(u, z - 0.05, d - 0.1), fr.p(u, z - 0.9, 0.0)], 0.025, 4, 0)
        if k + 1 < len(runs):
            z2 = L.storey_z(runs[k + 1])
            a, b = (u0 + 0.3, u1 - 0.6) if k % 2 == 0 else (u1 - 0.3, u0 + 0.6)
            da, db = 0.35, d - 0.12
            for dd in (da, db):
                mb.tube([fr.p(a, z + 0.02, dd), fr.p(b, z2 - 0.02, dd)], 0.03, 4, 0)
            n = 10
            for j in range(1, n):
                t = j / n
                u = a + (b - a) * t
                zz = z + (z2 - z) * t
                lo, hi = sorted((u - 0.12, u + 0.12))
                fr.box(mb, lo, hi, zz - 0.02, zz + 0.02, da, db, 0)
            mb.tube([fr.p(a, z + 1.0, db), fr.p(b, z2 + 1.0, db)], 0.02, 4, 0)
    z = L.storey_z(runs[0])
    lad = u0 + 0.35 if r.random() < 0.5 else u1 - 0.75
    for du in (0.0, 0.4):
        mb.tube([fr.p(lad + du, z, d - 0.1), fr.p(lad + du, z - 2.6, d - 0.1)], 0.02, 4, 0)
    zz = z - 0.25
    while zz > z - 2.55:
        mb.tube([fr.p(lad, zz, d - 0.1), fr.p(lad + 0.4, zz, d - 0.1)], 0.012, 3, 0)
        zz -= 0.3
    out.append(_emit(ctx, mb, "%s_fire_%.1f_%d" % (f.name, u0, part), mats, f.side, "fire_escape"))
    return out


def pipe(ctx, S, f, pr):
    """A downpipe, gas pipe or conduit with clamps; elbows into the wall at its ends (a foot out
    to the drain when it reaches the ground)."""
    fr = frame_of(f)
    r = P.rng("pipe_%d" % pr.seed)
    kind = pr.info["kind"]
    rad = pr.info["r"] if kind != "conduit" else 0.035
    uc = (pr.u0 + pr.u1) / 2
    d = 0.1 + rad
    mi = {"drain": 0, "gas": 1, "conduit": 2}[kind]
    mb = MB()
    pts = [fr.p(uc, pr.z1, -0.05), fr.p(uc, pr.z1 - 0.15, d), fr.p(uc, pr.z0 + 0.25, d)]
    if pr.z0 < 0.3:
        pts += [fr.p(uc, 0.12, d + 0.12), fr.p(uc, 0.1, d + 0.3)]
    else:
        pts += [fr.p(uc, pr.z0, -0.05)]
    mb.tube(pts, rad, 6 if kind == "drain" else 5, mi)
    z = pr.z1 - 0.6
    while z > pr.z0 + 0.4:
        fr.box(mb, uc - rad - 0.03, uc + rad + 0.03, z, z + 0.05, 0.0, d + rad + 0.02, 3)
        z -= r.uniform(1.6, 2.4)
    if kind == "conduit":
        for k in range(r.randint(1, 3)):
            zz = r.uniform(pr.z0 + 1.0, pr.z1 - 1.0)
            fr.box(mb, uc - 0.12, uc + 0.12, zz, zz + 0.25, 0.0, 0.16, 3)
    return [_emit(ctx, mb, "%s_pipe_%.1f" % (f.name, uc), [S["pipe"], S["gas"], S["conduit"], S["steel"]], f.side,
                  "pipe")]


def cable_runs(ctx, S, f, windows, kos):
    """Horizontal cable bundles under a few storeys' ceilings, sagging between clips, with
    junction boxes, kept out of the keep-outs and off the windows."""
    fr = frame_of(f)
    r = P.rng("runs_" + f.name)
    out = []
    for i in f.storeys:
        if i < 1 or r.random() > 0.35:
            continue
        z = L.storey_z(i) + 2.75
        if z > f.z1 - 0.2 or z < f.z0:
            continue
        a = r.uniform(f.u0 + 0.5, max(f.u0 + 0.6, f.u1 - 6.0))
        b = min(f.u1 - 0.4, a + r.uniform(3.0, 9.0))
        box = f.aabb(a, b, z - 0.4, z + 0.15, 0.0, 0.2)
        if P.blocked(box, kos):
            continue
        mb = MB()
        n_clip = max(2, int((b - a) / 1.2))
        pts = []
        for k in range(n_clip):
            u0 = a + (b - a) * k / (n_clip - 1)
            pts.append(fr.p(u0, z, 0.07))
            if k + 1 < n_clip:
                pts.append(fr.p(u0 + (b - a) / (n_clip - 1) / 2, z - r.uniform(0.08, 0.2), 0.07))
            fr.box(mb, u0 - 0.03, u0 + 0.03, z - 0.02, z + 0.05, 0.0, 0.1, 1)
        for k in range(r.randint(1, 3)):
            off = r.uniform(-0.03, 0.03)
            mb.tube([(p[0], p[1], p[2] + off - 0.03 * k) for p in pts], 0.018, 3, 0, caps=False)
        u = r.uniform(a, b)
        fr.box(mb, u - 0.14, u + 0.14, z - 0.35, z + 0.05, 0.0, 0.14, 1)
        out.append(_emit(ctx, mb, "%s_cables_%d" % (f.name, i), [S["conduit"], S["steel"]], f.side, "conduit"))
    return out


def wall_dishes(ctx, S, f, windows, prots, kos):
    """Small satellite dishes on arms beside a few windows."""
    fr = frame_of(f)
    r = P.rng("dishes_" + f.name)
    out = []
    for w in windows:
        if w.face != f.name or r.random() > 0.04 or w.door:
            continue
        u = w.u1 + 0.35 if r.random() < 0.5 else w.u0 - 0.35
        z = w.z0 + 0.8
        box = f.aabb(u - 0.3, u + 0.3, z - 0.3, z + 0.3, 0.0, 0.6)
        if P.blocked(box, kos) or any(p.face == f.name and p.u0 - 0.3 < u < p.u1 + 0.3 and p.z0 - 0.3 < z < p.z1 + 0.3
                                      for p in prots):
            continue
        mb = MB()
        q = fr.p(u, z, 0.32)
        mb.tube([fr.p(u, z - 0.1, 0.0), q], 0.02, 4, 1)
        rr = r.uniform(0.22, 0.32)
        ring = [(u + rr * math.cos(2 * math.pi * k / 8), z + rr * math.sin(2 * math.pi * k / 8), 0.36) for k in range(8)]
        fr.poly(mb, ring, 0, facing=fr.N)
        fr.poly(mb, [(a, b, 0.33) for a, b, _ in ring], 0, facing=-fr.N)
        fr.box(mb, u - 0.03, u + 0.03, z - 0.03, z + 0.03, 0.36, 0.6, 1)
        out.append(_emit(ctx, mb, "%s_dish_%.1f_%d" % (f.name, u, w.storey), [S["dish"], S["steel"]], f.side, "dish"))
    return out


def build_clutter(ctx, S):
    """Everything in `plan.make().protrusions`, the cable runs, the dishes and the stain sheets."""
    p = P.make()
    made = []
    stains = {}
    for pr in p.protrusions:
        f = p.faces[pr.face]
        if pr.kind == "balcony":
            made += balcony(ctx, S, f, pr, p.windows)
        elif pr.kind == "cage":
            made += cage(ctx, S, f, pr)
        elif pr.kind == "ac":
            sm = stains.setdefault(f.name, MB())
            made += ac_unit(ctx, S, f, pr, p.windows, sm)
        elif pr.kind == "pole":
            made += pole(ctx, S, f, pr)
        elif pr.kind == "fire":
            made += fire_escape(ctx, S, f, pr)
        elif pr.kind == "pipe":
            made += pipe(ctx, S, f, pr)
    for f in p.faces.values():
        if f.kind == "ground":
            continue
        made += cable_runs(ctx, S, f, p.windows, p.keepouts)
        made += wall_dishes(ctx, S, f, p.windows, p.protrusions, p.keepouts)
    for name, mb in stains.items():
        side = p.faces[name].side
        if len(mb):
            made.append(tag(mb.emit(ctx, name + "_stains", [S["stain"]]), side))
    return [o for o in made if o is not None]

