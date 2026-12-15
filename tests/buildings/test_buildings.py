"""T01, the buildings: the plan keeps its promises (deterministic, keep-outs respected, no window
on a sign's rectangle, a third of the rooms lit) and the build delivers tagged, prefixed,
flat, low-poly objects whose two sides stand at least 30 m and run at least 80 m.
"""
import bpy

from cpm.buildings import plan as P
from cpm.core import anim, geom, layout as L, materials, pixel
from cpm.core.scene import make_ctx


def _fresh_plan():
    P._PLAN = None
    return P.make()


def test_plan_is_deterministic():
    a = _fresh_plan()
    ka = [(w.face, w.storey, round(w.u0, 4), w.room, w.cell, w.treat, w.door) for w in a.windows]
    pa = [(p.kind, p.face, round(p.u0, 4), round(p.z0, 4), p.seed) for p in a.protrusions]
    b = _fresh_plan()
    kb = [(w.face, w.storey, round(w.u0, 4), w.room, w.cell, w.treat, w.door) for w in b.windows]
    pb = [(p.kind, p.face, round(p.u0, 4), round(p.z0, 4), p.seed) for p in b.protrusions]
    assert ka == kb and pa == pb
    c = P.counts()
    assert c["windows"] > 900 and c["balcony"] > 100 and c["ac"] > 150 and c.get("fire", 0) >= 4, c


def _box_of(p, f):
    """The world box a protrusion's geometry fills (as the plan checked it)."""
    z0, z1, d1 = p.z0, p.z1, p.d1
    if p.kind == "pipe":
        z0, d1 = max(z0, P.STALL_BAND_TOP + 0.01), 0.25
    elif p.kind == "ac":
        z0 -= 0.4
    return f.aabb(p.u0, p.u1, z0, z1, 0.0, d1)


def test_protrusions_stay_out_of_the_keepouts():
    p = _fresh_plan()
    bad = []
    for x in p.protrusions:
        hit = P.blocked(_box_of(x, p.faces[x.face]), p.keepouts)
        if hit:
            bad.append("%s on %s at u %.2f z %.2f meets %s" % (x.kind, x.face, x.u0, x.z0, hit))
    assert not bad, "\n".join(bad[:10])


def test_keepouts_cover_every_slot_on_the_faces():
    names = {k for k, _ in P.keepouts()}
    for k, s in L.SIGN_SLOTS.items():
        if s.mount in ("wall", "blade"):
            assert k in names, k
    for k, h in L.HOLO_SLOTS.items():
        assert k in names, k
    for k in L.CABLE_SPANS:
        assert k + "_p0" in names and k + "_p1" in names
    # a balcony-sized box in front of a wall sign is caught (the check can fail)
    s = L.SIGN_SLOTS["wall_s_b01"]
    probe = L.Box(s.center[0] - 1.0, s.center[0] + 1.0, -4.5, -3.5, s.center[2] - 0.2, s.center[2] + 0.2)
    assert P.blocked(probe, P.keepouts()) == "wall_s_b01"


def test_no_window_on_a_sign_rectangle():
    p = _fresh_plan()
    for w in p.windows:
        f = p.faces[w.face]
        for a, b, c, e in P.plain_rects(f):
            assert not (w.u0 < b and a < w.u1 and w.z0 < e and c < w.z1), (w.face, w.storey, w.u0)


def test_rooms_are_a_mix_mostly_dark():
    p = _fresh_plan()
    dealt = [w for w in p.windows if not w.stair]
    lit = sum(w.lit for w in dealt) / len(dealt)
    assert 0.25 <= lit <= 0.45, lit
    kinds = {w.room for w in dealt}
    assert set(P.ROOM_KINDS) <= kinds, kinds
    assert all(0 <= w.cell < P.ATLAS_CELLS for w in p.windows)
    assert all(w.lit for w in p.windows if w.stair)


def test_build_tags_budgets_and_frame():
    ctx = make_ctx("buildings")
    import cpm.buildings as B
    made = B.build(ctx)
    objs = list(ctx.collection.all_objects)
    assert len(made) > 500 and len(objs) == len(set(objs))
    meshes = [o for o in objs if o.type == "MESH"]
    lights = [o for o in objs if o.type == "LIGHT"]
    for o in objs:
        assert o.name.startswith("buildings."), o.name
        assert list(o.users_collection) == [ctx.collection], o.name
    for o in meshes:
        assert o.get("cpm_building") in L.SIDES, o.name
        assert len(o.data.polygons) <= 3000, (o.name, len(o.data.polygons))
        assert not any(p.use_smooth for p in o.data.polygons), o.name
        assert not o.modifiers, o.name
    for o in lights:
        assert o.get("cpm_module_light") in ("window", "door"), o.name
    for m in bpy.data.materials:
        assert m.name.startswith("buildings."), m.name
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE":
                assert n.interpolation == pixel.INTERPOLATION, (m.name, n.name)
                w, h = n.image.size
                assert w <= pixel.MAX_SIZE and h <= pixel.MAX_SIZE, n.image.name
    for im in bpy.data.images:
        if im.type == "IMAGE":
            assert im.name.startswith("buildings."), im.name
    glass = [o for o in meshes if o.get("cpm_glass")]
    assert len(glass) >= 8
    props = {}
    for o in meshes:
        if "cpm_prop" in o.keys():
            props[o["cpm_prop"]] = props.get(o["cpm_prop"], 0) + 1
    for k in ("balcony", "ac_unit", "pipe", "fire_escape", "laundry", "water_tank", "antenna", "cage", "bracket"):
        assert props.get(k, 0) > 0, (k, props)
    assert sum(props.values()) >= 400, props
    # the alley-frame reading: each side's height and its run along the face (matrix_world is
    # stale until the view layer updates, AGENTS.md)
    bpy.context.view_layer.update()
    for side in L.SIDES:
        parts = [o for o in meshes if o.get("cpm_building") == side]
        bounds = [geom.world_bounds(o) for o in parts]
        top = max(hi.z for lo, hi in bounds)
        fy = L.face_y(side)
        spans = sorted((lo.x, hi.x) for lo, hi in bounds if lo.y - 1.0 <= fy <= hi.y + 1.0)
        run, cur = 0.0, None
        for a, b in spans:
            a, b = max(a, L.ALLEY_X0), min(b, L.ALLEY_X1)
            if b <= a:
                continue
            if cur is None or a > cur[1]:
                run += (cur[1] - cur[0]) if cur else 0.0
                cur = [a, b]
            else:
                cur[1] = max(cur[1], b)
        run += (cur[1] - cur[0]) if cur else 0.0
        assert top >= 36.0 and run >= 80.0, (side, top, run)


def test_aircraft_lights_blink_on_the_loop():
    ctx = make_ctx("buildings")
    from cpm.buildings.mats import Mats
    M = Mats(ctx)
    for k in range(4):
        m = M.blink("aircraft_%d" % k, k)
        s = materials.emission_socket(m)
        assert anim.is_periodic(s, "default_value")
        vals = {round(anim.evaluate(s, "default_value", f), 3) for f in range(1, anim.LOOP_FRAMES + 1)}
        assert len(vals) == 2 and max(vals) > 1.0 and min(vals) < 0.5, vals
