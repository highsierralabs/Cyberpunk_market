"""ends (T04): the street end and the club end, built alone into a fresh scene.

What these tests hold the module to: every object named `ends.` in `CPM_ends`; a road at the
street end; vehicles in both lanes, keyed periodically over the loop, at least two moving in
the first second and passing the mouth (y = 0) every few seconds; the club's front, entrance
and an emissive sign; the two sign slots it fills lettered in coloured neon by the same
measure `neon-holo` uses (tests/checks/checks_r5.py's own helpers); every keyed value the
same at f and f + 288; the queue's line and the bouncer's spot kept clear; the street passers
standing on its sidewalk; the face and texture budgets.
"""
import importlib.util
import os
import sys

import bpy

from cpm.core import anim, layout, materials, pixel
from cpm.core import scene as cscene

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHECKS = os.path.join(ROOT, "tests", "checks")


def _build():
    import cpm.ends
    ctx = cscene.make_ctx("ends")
    cpm.ends.build(ctx)
    bpy.context.view_layer.update()  # matrix_world is stale until the depsgraph updates
    return ctx


def _objs():
    return list(bpy.data.collections["CPM_ends"].all_objects)


def _bounds(o):
    from cpm.core.geom import world_bounds
    return world_bounds(o)


def _checks_r5():
    """tests/checks/checks_r5.py, loaded once (its helpers measure neon as `neon-holo` does)."""
    name = "ends_test_checks_r5"
    if name in sys.modules:
        return sys.modules[name]
    if CHECKS not in sys.path:
        sys.path.insert(0, CHECKS)
    import cpm_checks
    cpm_checks.CHECKS.pop("neon-holo", None)
    cpm_checks.CHECKS.pop("rain-and-fog", None)
    cpm_checks.CHECKS.pop("dark-with-accents", None)
    spec = importlib.util.spec_from_file_location(name, os.path.join(CHECKS, "checks_r5.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_path_keys_repeat_and_cross_the_mouth():
    from cpm.ends import traffic
    for lane_i, kind, col, cross, travel in traffic.FLEET:
        lane = layout.STREET_END.lanes[lane_i]
        keys = traffic.path_keys(lane, cross, travel)
        assert keys[0][0] == 1.0 and keys[-1][0] == 1.0 + anim.LOOP_FRAMES, keys
        assert abs(keys[0][1] - keys[-1][1]) < 1e-9, (kind, keys)
        assert all(min(lane.y0, lane.y1) - 1e-9 <= v <= max(lane.y0, lane.y1) + 1e-9 for _, v, _ in keys)


def test_names_collection_and_tags():
    ctx = _build()
    objs = _objs()
    assert len(objs) > 40, len(objs)
    for o in objs:
        assert o.name.startswith("ends."), o.name
        assert [c.name for c in o.users_collection] == ["CPM_ends"], (o.name, o.users_collection[:])
    for pool in (bpy.data.materials, bpy.data.images):
        for d in pool:
            if getattr(d, "type", "") in {"RENDER_RESULT", "COMPOSITING"}:
                continue
            if d.users and not d.name.startswith(("ends.", "core.")):
                raise AssertionError("%s lacks a module prefix" % d.name)
    roads = [o for o in objs if o.get("cpm_road")]
    assert len(roads) == 1 and _bounds(roads[0])[1].x <= layout.ALLEY_X0 + 0.5
    club = {}
    for o in objs:
        if "cpm_club" in o.keys():
            club.setdefault(o["cpm_club"], []).append(o)
    assert set(club) == {"front", "entrance", "sign"}, club.keys()
    front_x = min(_bounds(o)[0].x for o in club["front"])
    assert front_x - layout.ALLEY_X0 >= 80.0, front_x
    assert any(materials.is_emissive(s.material) for o in club["sign"] for s in o.material_slots)
    lights = [o for o in objs if o.type == "LIGHT"]
    assert lights and all("cpm_module_light" in o.keys() for o in lights)
    assert {o["cpm_module_light"] for o in lights} >= {"vehicle", "door", "window"}


def test_vehicles_move_both_ways_and_pass_often():
    _build()
    veh = [o for o in _objs() if "cpm_vehicle" in o.keys()]
    lanes = {o["cpm_vehicle"] for o in veh}
    assert lanes == {ln.name for ln in layout.STREET_END.lanes}, lanes
    moving = 0
    for o in veh:
        fc = anim.fcurve(o, "location", 1)
        assert fc is not None and any(m.type == "CYCLES" for m in fc.modifiers), o.name
        if abs(fc.evaluate(1) - fc.evaluate(25)) > 1e-3:
            moving += 1
    assert moving >= 2, moving
    # passes of the mouth (y = 0) over one loop, all lanes together: at least one every 3 s
    passes = []
    for o in veh:
        fc = anim.fcurve(o, "location", 1)
        prev = fc.evaluate(1)
        for f in range(2, 2 + anim.LOOP_FRAMES):
            v = fc.evaluate(f)
            if (prev < 0 <= v) or (prev > 0 >= v):
                passes.append(f)
            prev = v
    passes.sort()
    gaps = [b - a for a, b in zip(passes, passes[1:])] + [passes[0] + anim.LOOP_FRAMES - passes[-1]]
    assert len(passes) >= len(veh) and max(gaps) <= 3 * anim.FPS, (len(passes), max(gaps))


def test_everything_keyed_repeats_over_the_loop():
    _build()
    ids = []
    for o in _objs():
        ids.append(o)
        if o.data is not None:
            ids.append(o.data)
        for s in getattr(o, "material_slots", []):
            if s.material is not None and s.material.node_tree is not None:
                ids.append(s.material.node_tree)
    n = 0
    for idb in ids:
        for fc in anim.fcurves(idb):
            n += 1
            for f in (1, 13, 37, 100, 145, 211, 288):
                a, b = fc.evaluate(f), fc.evaluate(f + anim.LOOP_FRAMES)
                assert abs(a - b) < 1e-5, (idb.name, fc.data_path, f, a, b)
                c = fc.evaluate(f + 7 * anim.LOOP_FRAMES)
                assert abs(a - c) < 1e-5, (idb.name, fc.data_path, f, a, c)
    assert n > 15, n


def test_the_two_signs_are_coloured_neon_as_neon_holo_counts_them():
    _build()
    r5 = _checks_r5()
    neon = [o for o in bpy.data.objects if o.get("cpm_neon") and any(materials.is_emissive(m) for m in r5._mats(o))]
    coloured = [o for o in neon if any(materials.is_emissive(m) and r5._emission_saturation(m) >= r5.NEON_SATURATION_MIN
                                       for m in r5._mats(o))]
    slots = {o.get("cpm_slot") for o in coloured if o.get("cpm_slot") in layout.SIGN_SLOTS}
    assert slots == {"market_sign", "club_sign"}, slots
    assert set(layout.slots_for("ends")) == slots
    flick = [o for o in neon if any(r5._animated_emission(m) for m in r5._mats(o))]
    assert flick, "no neon of the module flickers or pulses"
    # the lettering stands in its slot's rectangle
    for name in slots:
        b = layout.SIGN_SLOTS[name].bounds(depth=0.6)
        for o in coloured:
            if o.get("cpm_slot") != name:
                continue
            lo, hi = _bounds(o)
            assert b.x0 - 0.2 <= lo.x and hi.x <= b.x1 + 0.2 and b.y0 - 0.6 <= lo.y and hi.y <= b.y1 + 0.6, (name, lo, hi)


def test_queue_bouncer_entrance_and_street_passers_kept_clear():
    from cpm.ends import kit
    _build()
    boxes = kit.queue_clear_boxes()
    e = layout.CLUB_END.entrance
    boxes.append(("entrance", layout.Box(e.x0, e.x1 - 0.05, e.y0 + 0.05, e.y1 - 0.05, 0.1, e.z1 - 0.1)))
    for k, a in layout.anchors_supported_by("ends").items():
        boxes.append((k, layout.Box(a.x - 0.35, a.x + 0.35, a.y - 0.35, a.y + 0.35, a.z + 0.05, a.z + 1.9)))
    floor_level = {"carpet", "sidewalk", "road_markings", "drain"}
    for o in _objs():
        if o.type != "MESH" or o.get("cpm_road") or o.get("cpm_prop") in floor_level or "cpm_vehicle" in o.keys():
            continue
        mw = o.matrix_world
        pts = [mw @ v.co for v in o.data.vertices]
        for n, b in boxes:
            inside = [p for p in pts if b.contains(p)]
            assert not inside, (o.name, n, tuple(inside[0]))
    # the street passers stand on the module's near sidewalk, at its top
    side = next(o for o in _objs() if o.get("cpm_prop") == "sidewalk")
    lo, hi = _bounds(side)
    for k, a in layout.anchors_supported_by("ends").items():
        assert layout.STREET_END.near_sidewalk.contains_xy(a.pos) and abs(hi.z - a.z) < 1e-6, k


def test_low_poly_and_pixel_textures():
    _build()
    for o in _objs():
        if o.type != "MESH":
            continue
        assert len(o.data.polygons) <= 3000, (o.name, len(o.data.polygons))
        assert not any(p.use_smooth for p in o.data.polygons), o.name
        assert not any(m.type in {"SUBSURF", "MULTIRES"} for m in o.modifiers), o.name
    n = 0
    for m in bpy.data.materials:
        if not m.name.startswith("ends.") or m.node_tree is None:
            continue
        for nd in m.node_tree.nodes:
            if nd.type == "TEX_IMAGE":
                n += 1
                assert nd.interpolation == pixel.INTERPOLATION, (m.name, nd.name)
                w, h = nd.image.size
                assert w <= pixel.MAX_SIZE and h <= pixel.MAX_SIZE, (nd.image.name, w, h)
    assert n > 20, n
