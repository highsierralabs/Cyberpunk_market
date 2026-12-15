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
