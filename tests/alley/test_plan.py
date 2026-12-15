"""alley.plan: every planned prop keeps the alley's rules, before anything is built.

Pure Python (no Blender needed): the runner runs it in Blender like the rest; it also runs
under a plain Python with `src` on the path."""
import math

from cpm.alley import plan, tex
from cpm.core import layout as L


def _all_floor():
    f, c = plan.floor_items(), plan.clutter_items()
    return f.items + c.items


def test_floor_props_clear_of_stalls_people_and_zones():
    bad = []
    for it in _all_floor():
        hits = plan.floor_conflicts(it.box())
        if hits:
            bad.append("%s: %s" % (it.name, ", ".join(hits[:3])))
    assert not bad, "%d items conflict: %s" % (len(bad), "; ".join(bad[:8]))


def test_floor_props_do_not_overlap_each_other():
    items = _all_floor()
    bad = []
    for i, a in enumerate(items):
        ba = a.box()
        for b in items[i + 1:]:
            if a.name.rsplit("_", 1)[0] == b.name.rsplit("_", 1)[0]:
                continue  # one arrangement: a stack of stools nests, bags heap
            bb = b.box()
            if ba.overlaps(bb, 0.005):
                bad.append("%s / %s" % (a.name, b.name))
    assert not bad, "%d overlapping pairs: %s" % (len(bad), "; ".join(bad[:8]))


def test_anchor_circles_in_words():
    """The rule restated directly: no floor prop's footprint comes within 0.5 m of a person."""
    for it in _all_floor():
        b = it.box()
        for k, a in L.PEOPLE_ANCHORS.items():
            assert plan.dist_xy_to_box((a.x, a.y), b) >= 0.5, (it.name, k)
        for k, s in L.STALL_SLOTS.items():
            assert not b.overlaps(s.footprint), (it.name, k)


def test_tables_inside_their_footprints():
    tables = plan.standing_tables()
    assert len(tables) == len(L.STANDING_TABLES) == 5
    for it in tables:
        t = L.STANDING_TABLES[it.extra["table"]]
        assert abs(it.x - t.x) < 1e-9 and abs(it.y - t.y) < 1e-9
        assert it.size[0] / 2 <= t.radius and it.size[2] == t.z
        assert not [h for h in plan.floor_conflicts(it.box(), is_table=True) if not h.startswith("table ")], it.name


def test_overhead_clear_of_signs_and_holograms():
    lines, refused = plan.overhead_lines()
    for ln in lines:
        assert not plan.line_conflicts(ln.points), ln.name
        for p in ln.bulbs + ln.lanterns + ln.flags:
            drop = [(p[0], p[1], p[2] - 0.9)]
            assert not plan.line_conflicts([p] + drop), (ln.name, p)
    for t in plan.tarps():
        pts = [p for row in t["rows"] for p in row]
        assert not plan.line_conflicts(pts), t["name"]
        b = plan.tarp_box(t)
        for k, s in L.STALL_SLOTS.items():
            assert not b.overlaps(s.footprint), (t["name"], k)


def test_density():
    s = plan.summary()
    assert s["clutter"] >= 200, s
    assert s["floor"] >= 25, s
    assert s["lanterns"] >= 40 and s["bulbs"] >= 150 and s["flags"] >= 60, s
    assert s["lines"] >= 60 and s["tarps"] >= 15, s
    kinds = s["kinds"]
    for k in ("crate", "bin", "gas_bottle", "scooter", "bicycle", "trash_bag", "chair", "drain", "manhole"):
        assert kinds.get(k, 0) >= 1, (k, kinds)


def test_plan_is_stable():
    a = [(i.name, round(i.x, 6), round(i.y, 6)) for i in plan.clutter_items().items]
    b = [(i.name, round(i.x, 6), round(i.y, 6)) for i in plan.clutter_items().items]
    assert a == b


def test_puddle_mask_by_world_position():
    m = tex.puddle_mask()
    assert m.w <= 256 and m.h <= 256
    assert tex.mask_value(40.0, 0.0, m) > 0.9, "the drainage channel runs wet"
    dry = [tex.mask_value(x, -4.0, m) for x in (4.0, 14.0, 36.0)]
    assert max(dry) < 0.4, dry
    spots = tex.puddle_spots()
    wet = sum(tex.mask_value(x, y, m) >= 0.99 for x, y, rx, ry in spots if 0.5 < x < 95.5 and abs(y) < 4.4)
    assert wet >= 0.9 * len(spots), (wet, len(spots))
    # the three segments differ: the mask does not repeat along the alley
    assert any(abs(tex.mask_value(x, 0.9, m) - tex.mask_value(x + 32.0, 0.9, m)) > 0.2 for x in range(1, 31))


def test_lines_hang_below_their_ends():
    lines, _ = plan.overhead_lines()
    for ln in lines:
        if ln.kind == "pipe":
            continue
        zs = [p[2] for p in ln.points]
        assert min(zs) <= min(zs[0], zs[-1]) + 1e-9, ln.name
        assert min(zs) > 2.7, (ln.name, min(zs))
        assert math.isclose(abs(ln.points[0][1]), L.ALLEY_Y, abs_tol=0.5) or ln.kind.startswith(("zig", "bunting")) or ln.name.startswith("along"), ln.name
