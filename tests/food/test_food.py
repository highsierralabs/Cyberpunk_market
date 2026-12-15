"""cpm.food (T02): the food stalls in their slots, cooktops at their places, stools under the
seats, the cook's floor left empty, flames that move and repeat, names and budgets.

Each test builds the module into a fresh scene (the runner empties it before every test).
"""
import bpy
from mathutils import Vector

from cpm import food
from cpm.core import anim, layout as L, scene as S
from cpm.core.geom import world_bounds

PLACE_TOL = 0.05
"""A cooktop's origin within this of its layout place; a stool's within this of its seat (x, y)."""
SLOT_TOL = 0.3
"""As `food-stalls`: a stall body's origin inside its footprint grown by this."""
WORK_MARGIN = 0.01
"""A vertex counts as inside a work box only when it is this far inside every face."""


def _build():
    ctx = S.make_ctx("food")
    food.build(ctx)
    bpy.context.view_layer.update()
    return ctx


def _by(key):
    out = {}
    for o in bpy.data.objects:
        if key in o.keys():
            out.setdefault(o[key], []).append(o)
    return out


def test_bodies_cooktops_and_stools_in_place():
    _build()
    bodies = _by("cpm_stall")
    for name, s in L.stalls_of("food").items():
        objs = bodies.get(name, [])
        assert len(objs) >= 3, "%s: %d bodies" % (name, len(objs))
        for o in objs:
            assert s.footprint.contains_xy(tuple(o.matrix_world.translation), SLOT_TOL), "%s outside %s" % (o.name, name)
    assert not set(bodies) - set(L.stalls_of("food")), "bodies tagged with unknown slots"
    tops = _by("cpm_cooktop")
    assert set(tops) == set(L.COOKTOPS), sorted(set(L.COOKTOPS) ^ set(tops))
    for name, c in L.COOKTOPS.items():
        assert len(tops[name]) == 1
        p = tops[name][0].matrix_world.translation
        assert (p - Vector(c.pos)).length <= PLACE_TOL, "%s at %s, not %s" % (name, tuple(p), c.pos)
    stools = _by("cpm_seat")
    assert set(stools) == set(L.SEATS), sorted(set(L.SEATS) ^ set(stools))
    for name, st in L.SEATS.items():
        p = stools[name][0].matrix_world.translation
        assert abs(p.x - st.x) <= PLACE_TOL and abs(p.y - st.y) <= PLACE_TOL and abs(p.z) <= PLACE_TOL, name
        lo, hi = world_bounds(stools[name][0])
        assert abs(hi.z - st.z) <= 0.02, "%s: seat top %.3f, layout %.3f" % (name, hi.z, st.z)


def test_flames_at_every_fire_move_and_repeat():
    _build()
    flames = [o for o in bpy.data.objects if o.get("cpm_flame")]
    assert len(flames) >= len(L.COOKTOPS), len(flames)
    for name, c in L.COOKTOPS.items():
        near = [o for o in flames if (o.matrix_world.translation.xy - Vector(c.pos[:2])).length < 0.8]
        assert near, "no flame at %s" % name
    for o in flames:
        if o.name.endswith("_coals"):
            m = o.material_slots[0].material
            curves = anim.fcurves(m.node_tree)
            assert curves, "%s: coals do not glow over the loop" % o.name
        else:
            curves = anim.fcurves(o)
            assert len(curves) >= 4, "%s: %d F-curves" % (o.name, len(curves))
        for fc in curves:
            assert any(m.type == "CYCLES" for m in fc.modifiers), "%s %s: no Cycles modifier" % (o.name, fc.data_path)
            vals = {round(fc.evaluate(f), 5) for f in (1, 4, 7, 10)}
            assert len(vals) > 1, "%s %s does not change" % (o.name, fc.data_path)
            for f in (1, 50, 133, 288):
                assert abs(fc.evaluate(f) - fc.evaluate(f + anim.LOOP_FRAMES)) < 1e-5, "%s not periodic" % o.name
    lights = [o for o in bpy.data.objects if o.type == "LIGHT" and o.get("cpm_module_light") == "stall"]
    flick = [o for o in lights if anim.fcurves(o.data)]
    assert len(flick) >= 6, "%d flickering fire lights" % len(flick)


def test_work_boxes_clear():
    ctx = _build()
    boxes = {k: s.work for k, s in L.stalls_of("food").items()}
    m = WORK_MARGIN
    bad = []
    for o in ctx.objects():
        if o.type == "LIGHT":
            p = o.matrix_world.translation
            pts = [p]
        elif o.type == "MESH":
            mw = o.matrix_world
            pts = [mw @ v.co for v in o.data.vertices]
        else:
            continue
        for k, b in boxes.items():
            if any(b.x0 + m < p.x < b.x1 - m and b.y0 + m < p.y < b.y1 - m and b.z0 + m < p.z < b.z1 - m for p in pts):
                bad.append("%s in %s" % (o.name, k))
    assert not bad, "; ".join(bad[:8])


def test_names_collection_budgets_and_sign_slots():
    ctx = _build()
    objs = ctx.objects()
    assert len(objs) == len([o for o in bpy.data.objects if o.name.startswith("food.")])
    slots = [s.bounds(0.3) for s in L.SIGN_SLOTS.values()] + [h.bounds(0.3) for h in L.HOLO_SLOTS.values()]
    for o in objs:
        assert o.name.startswith("food."), o.name
        assert list(o.users_collection) == [ctx.collection], o.name
        if o.type != "MESH":
            continue
        assert len(o.data.polygons) <= 3000, "%s: %d faces" % (o.name, len(o.data.polygons))
        assert not any(p.use_smooth for p in o.data.polygons), "%s is smooth" % o.name
        assert not any(md.type in {"SUBSURF", "MULTIRES"} for md in o.modifiers), o.name
        lo, hi = world_bounds(o)
        bb = L.Box(lo.x, hi.x, lo.y, hi.y, lo.z, hi.z)
        for sb in slots:
            assert not bb.overlaps(sb), "%s reaches into a sign or hologram slot" % o.name
        for s in o.material_slots:
            assert s.material is not None and S.prefix_of(s.material.name) in ("food", "core"), o.name
    for im in bpy.data.images:
        if im.type in {"RENDER_RESULT", "COMPOSITING"}:
            continue
        assert S.prefix_of(im.name) == "food", im.name
        assert max(im.size) <= 256, "%s is %s" % (im.name, tuple(im.size))
        assert im.packed_file is not None, "%s is not packed" % im.name
    for m in bpy.data.materials:
        for n in m.node_tree.nodes if m.node_tree else []:
            if n.type == "TEX_IMAGE":
                assert n.interpolation == "Closest", "%s: %s" % (m.name, n.interpolation)


TOSS_PHASE_S01_WOK_A = 0.19734591827727854
"""zlib.crc32(b"s01_wok_a") / 2**32: the toss phase of cooktop s01_wok_a. tests/people pins the
same number for the cook's hand (review round 1, finding 5): a change to either formula breaks
a test."""


def test_toss_phase_pinned():
    from cpm.food import cooktops
    assert cooktops.toss_phase("s01_wok_a") == TOSS_PHASE_S01_WOK_A, cooktops.toss_phase("s01_wok_a")
    assert cooktops.toss_phase("n04_wok_a") == 0.2390562053769827, cooktops.toss_phase("n04_wok_a")


def _wok_of(c):
    """The object that holds a wok cooktop's bowl: the food mesh made of wok steel whose bounds
    hold the cooktop's place (x, y)."""
    out = []
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.name.startswith("food."):
            continue
        if not any(s.material is not None and s.material.name == "food.wok_steel" for s in o.material_slots):
            continue
        lo, hi = world_bounds(o)
        if lo.x - 0.05 <= c.x <= hi.x + 0.05 and lo.y - 0.05 <= c.y <= hi.y + 0.05:
            out.append(o)
    assert len(out) == 1, (c.name, [o.name for o in out])
    return out[0]


def test_wok_tosses_with_the_cooks_hand():
    """Review round 1, finding 5: at every wok cooktop, over one loop, the wok moves at least
    about 3 cm, its highest frames are the cook's wok hand's highest frames (within 1 frame),
    the hand stays on the wok's handle side, and the wok stays out of the cook's work box."""
    import numpy as np
    from cpm import people
    _build()
    ppl = people.build(S.make_ctx("people"))
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    woks = {k: c for k, c in L.COOKTOPS.items() if c.kind == "wok"}
    assert len(woks) >= 5, sorted(woks)
    objs = {k: _wok_of(c) for k, c in woks.items()}
    local = {k: np.array([tuple(v.co) + (1.0,) for v in o.data.vertices]) for k, o in objs.items()}
    n = anim.LOOP_FRAMES
    wz = {k: np.empty(n) for k in woks}
    hz = {k: np.empty(n) for k in woks}
    gap = {k: 0.0 for k in woks}
    inside = []
    for i in range(n):
        sc.frame_set(anim.FRAME_START + i)
        for k, c in woks.items():
            o = objs[k]
            wv = (local[k] @ np.array(o.matrix_world).T)[:, :3]
            lo, hi = wv.min(axis=0), wv.max(axis=0)
            wz[k][i] = (lo[2] + hi[2]) / 2
            p = ppl["cook_" + k]
            h = p.objs["fore_l"].matrix_world @ Vector((0.0, 0.0, -(p.b.fore + p.b.hand * 0.5)))
            hz[k][i] = h.z
            gap[k] = max(gap[k], float(np.linalg.norm(wv - np.array(h), axis=1).min()))
            b = L.STALL_SLOTS[c.stall].work
            m = WORK_MARGIN
            if ((wv[:, 0] > b.x0 + m) & (wv[:, 0] < b.x1 - m) & (wv[:, 1] > b.y0 + m) & (wv[:, 1] < b.y1 - m)
                    & (wv[:, 2] > b.z0 + m) & (wv[:, 2] < b.z1 - m)).any():
                inside.append("%s at frame %d" % (k, anim.FRAME_START + i))
    for k in woks:
        z, h = wz[k], hz[k]
        rise = float(z.max() - z.min())
        assert rise >= 0.03, "%s: the wok moves %.3f m over a loop" % (k, rise)
        # its highest frames: each frame higher than the 7 before and after it (circular)
        peaks = [i for i in range(n) if z[i] > z.min() + rise / 2
                 and all(z[i] >= z[(i + d) % n] for d in range(-7, 8))]
        assert len(peaks) == 18, "%s: %d toss peaks, not 18" % (k, len(peaks))
        for i in peaks:
            win = [(i + d) % n for d in range(-7, 8)]
            j = max(win, key=lambda f: h[f])
            off = (j - i + n // 2) % n - n // 2
            assert abs(off) <= 1, "%s: the wok peaks at frame %d, the hand at %d" % (k, i + 1, j + 1)
        assert gap[k] <= 0.06, "%s: the hand comes %.3f m from the wok" % (k, gap[k])
    assert not inside, "the wok in the work box: " + "; ".join(inside[:6])


def test_every_kind_and_tags():
    _build()
    tops = _by("cpm_cooktop")
    kinds = {L.COOKTOPS[k].kind for k in tops}
    assert kinds == set(L.COOKTOP_KIND.values()), kinds
    props = _by("cpm_prop")
    for kind in ("menu", "gas_bottle", "shelf_goods", "utensils", "crate"):
        assert len(props.get(kind, [])) >= len(L.stalls_of("food")), "%s: %d" % (kind, len(props.get(kind, [])))
    lights = [o for o in bpy.data.objects if o.type == "LIGHT"]
    assert lights and all(o.get("cpm_module_light") == "stall" for o in lights)
    for name, s in L.stalls_of("food").items():
        near = [o for o in lights if s.footprint.contains_xy(tuple(o.matrix_world.translation), 0.4)]
        assert near, "%s has no light" % name
