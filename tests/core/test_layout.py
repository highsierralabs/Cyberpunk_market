"""core.layout: the frozen layout is consistent with itself and with architecture.md §3 and §5.

Pure Python: these tests need no Blender (they run under the in-Blender runner like the rest,
and under a plain Python with `src` on the path)."""
import itertools
import math

from cpm.core import layout as L

MODULE_NAMES = ("atmos", "buildings", "ends", "alley", "food", "parts", "signs", "people", "shots")


def test_frame():
    assert (L.ALLEY_X0, L.ALLEY_X1, L.ALLEY_Y, L.AISLE_Y, L.FLOOR_Z) == (0.0, 96.0, 4.5, 2.5, 0.0)
    assert L.ALLEY_LENGTH >= 80.0 and L.ALLEY_WIDTH == 9.0
    assert L.side_sign("south") == -1.0 and L.side_sign("north") == 1.0
    assert L.face_y("south") == -4.5 and L.face_y("north") == 4.5
    assert L.band_y("south", 0.0, 2.0) == (-4.5, -2.5) and L.band_y("north", 0.0, 2.0) == (2.5, 4.5)
    try:
        L.side_sign("east")
        raise AssertionError("a bad side was accepted")
    except ValueError:
        pass
    assert L.ALLEY_FLOOR.size[:2] == (96.0, 9.0) and L.AISLE.y1 == 2.5
    assert L.FORECOURT.x1 == L.ALLEY_X1 and L.FORECOURT.x1 - L.FORECOURT.x0 >= 6.0


def test_box_helpers():
    b = L.Box(0, 2, 0, 4, 0, 6)
    assert b.center == (1, 2, 3) and b.size == (2, 4, 6)
    assert b.contains((1, 1, 1)) and not b.contains((3, 1, 1)) and b.contains((2.05, 1, 1), margin=0.1)
    assert b.contains_xy((1, 3, 99))
    assert b.overlaps(L.Box(1, 3, 1, 5, 1, 7)) and not b.overlaps(L.Box(2, 3, 0, 4, 0, 6))
    assert b.overlaps_xy(L.Box(1, 3, 1, 5, 50, 60)) and not b.overlaps_xy(L.Box(3, 4, 0, 4, 0, 6))


def test_headings():
    fx, fy, _ = L.facing(0)
    assert abs(fx - 1) < 1e-9 and abs(fy) < 1e-9
    fx, fy, _ = L.facing(90)
    assert abs(fx) < 1e-9 and abs(fy - 1) < 1e-9
    assert abs(L.heading_to((0, 0), (0, -2)) + 90.0) < 1e-9
    assert abs(L.yaw(90.0) - math.pi / 2) < 1e-9 and abs(L.yaw(90.0, model_front=-90.0) - math.pi) < 1e-9


def test_buildings():
    assert len(L.BUILDING_MASSES) >= 4
    assert L.storey_z(0) == 0.0 and L.storey_z(1) == 4.5 and L.storey_z(2) == 7.5
    for side in L.SIDES:
        ms = L.masses_of(side)
        assert ms[0].x0 == L.ALLEY_X0 and ms[-1].x1 == L.ALLEY_X1, side
        assert all(a.x1 == b.x0 for a, b in zip(ms, ms[1:])), side
        assert len({m.height for m in ms}) >= 3, "%s: the skyline does not step" % side
        assert ms[0].street_face and not ms[1].street_face
    for m in L.BUILDING_MASSES:
        assert 12 <= m.storeys <= 15 and 36.0 <= m.height <= 48.0, m.name
        assert m.face_y == L.face_y(m.side) and m.box.z1 == m.height
        assert (m.box.y1 == m.face_y) if m.side == "south" else (m.box.y0 == m.face_y)
        assert m.setback_z <= m.height and (m.setback == 0) == (m.setback_storeys == 0)


def test_street_end_and_club_end():
    se = L.STREET_END
    assert se.near_sidewalk.x1 == 0.0 and se.near_sidewalk.z1 == 0.0
    assert se.kerb.x1 == se.near_sidewalk.x0 and se.road.x1 == se.kerb.x0 and se.far_sidewalk.x1 == se.road.x0
    assert se.far_sidewalk.x0 == se.far_face_x == -16.0 and se.far_buildings.x1 == se.far_face_x
    assert se.road.z1 == se.road_z < se.sidewalk_z
    assert len(se.lanes) == 2 and {ln.direction for ln in se.lanes} == {1.0, -1.0}
    for ln in se.lanes:
        assert se.road.x0 < ln.x < se.road.x1 and ln.z == se.road_z and ln.y1 - ln.y0 >= 60.0
    assert se.near_sidewalk.contains_xy(se.signal)
    ce = L.CLUB_END
    assert ce.front_x == L.ALLEY_X1 and ce.building.x0 == ce.front_x
    assert ce.entrance.x1 == ce.front_x and ce.entrance.y0 < 0.0 < ce.entrance.y1
    assert ce.sign_slot in L.SIGN_SLOTS and L.SIGN_SLOTS[ce.sign_slot].module == "ends"
    assert all(L.FORECOURT.contains_xy(p) for p in ce.rope_line) and len(ce.rope_line) >= 3
    assert all(L.FORECOURT.contains_xy(p, 0.5) for p in ce.queue_line)
    assert all(L.FORECOURT.contains_xy(p) for p in ce.speakers)
    assert L.MARKET_SIGN is L.SIGN_SLOTS["market_sign"] and L.MARKET_SIGN.module == "ends"


def test_stall_counts_and_bodies():
    food, parts = L.stalls_of("food"), L.stalls_of("parts")
    assert len(L.STALL_SLOTS) >= 28 and len(food) >= 14 and len(parts) >= 10
    assert set(L.stalls_of(side="south")) | set(L.stalls_of(side="north")) == set(L.STALL_SLOTS)
    for k, s in L.STALL_SLOTS.items():
        assert s.name == k and s.kind in ("food", "parts"), k
        assert s.sub in (L.FOOD_SUBS if s.kind == "food" else L.PARTS_SUBS), k
        assert not s.bar or s.kind == "food", k
        assert 2.0 - 1e-9 <= s.width <= 3.6 + 1e-9, k
        assert L.ALLEY_X0 < s.x0 and s.x1 <= L.FORECOURT.x0, k
        fp = s.footprint
        assert abs(min(abs(fp.y0), abs(fp.y1)) - L.AISLE_Y) < 1e-9 and abs(max(abs(fp.y0), abs(fp.y1)) - 4.5) < 1e-9, k
        for part in (s.counter, s.work, s.back):
            assert fp.contains((part.x0, part.y0, 0.0), 1e-9) and fp.contains((part.x1, part.y1, 0.0), 1e-9), k
        assert not s.counter.overlaps(s.work) and not s.work.overlaps(s.back), k
        assert s.awning.z0 == s.awning_z > 2.2 and abs(s.awning_edge[0][1]) == L.AISLE_Y - L.AWNING_OVERHANG
        assert L.facing(s.heading)[1] * s.sign < 0, "%s faces away from the aisle" % k
        assert abs(s.front_y) == L.AISLE_Y and s.front_point(s.cx)[1] * s.sign > 0
    for a, b in itertools.combinations(L.STALL_SLOTS.values(), 2):
        assert not a.footprint.overlaps(b.footprint), (a.name, b.name)


def test_zones_and_interleaving():
    def share(kind, x0, x1):
        ss = [s for s in L.STALL_SLOTS.values() if x0 <= s.cx < x1]
        return sum(s.kind == kind for s in ss) / float(len(ss))
    assert share("food", 0.0, 33.0) >= 0.7, "the street end is not mostly food"
    assert share("parts", 33.0, 66.0) >= 0.7, "the middle is not mostly parts"
    assert share("food", 66.0, 89.0) >= 0.85, "the club end is not food"
    assert sum(s.bar for s in L.STALL_SLOTS.values() if s.cx >= 66.0) >= 4, "few food bars near the club"
    neighbours = 0
    for side in L.SIDES:
        ss = list(L.stalls_of(side=side).values())
        neighbours += sum(a.kind != b.kind for a, b in zip(ss, ss[1:]))
    assert neighbours >= 8, "food and parts stalls hardly stand alongside each other (%d seams)" % neighbours
    assert len({s.sub for s in L.stalls_of("food").values()}) == len(L.FOOD_SUBS)
    assert len({s.sub for s in L.stalls_of("parts").values()}) == len(L.PARTS_SUBS)


def test_band_gaps():
    for side in L.SIDES:
        gaps = L.band_gaps(side)
        assert gaps and gaps[0][0] == 0.0 and gaps[-1][1] == L.FORECOURT.x0
        for x0, x1 in gaps:
            assert x1 > x0 and not any(s.x0 < x1 - 1e-9 and s.x1 > x0 + 1e-9 for s in L.stalls_of(side=side).values())
        assert all(b - a >= 1.4 for a, b in L.band_gaps(side, 1.4))
        assert len(L.band_gaps(side, 1.4)) >= 3, side


def test_cooktops():
    assert len(L.COOKTOPS) >= len(L.stalls_of("food"))
    for k, s in L.stalls_of("food").items():
        assert L.cooktops_of(k), "%s has no cooktop" % k
    for k, c in L.COOKTOPS.items():
        s = L.STALL_SLOTS[c.stall]
        assert c.name == k and s.kind == "food" and c.kind == L.COOKTOP_KIND[s.sub], k
        assert s.counter.contains_xy(c.pos) and c.z == L.COUNTER_Z, k
        assert c.x - 0.45 >= s.x0 and c.x + 0.45 <= s.x1, "%s too close to its stall's end" % k
        assert c.steam_origin[2] > c.z and c.steam_origin[:2] == c.pos[:2]
    for a, b in itertools.combinations(L.COOKTOPS.values(), 2):
        assert math.hypot(a.x - b.x, a.y - b.y) >= 0.9, (a.name, b.name)


def test_seats():
    assert len(L.SEATS) >= 14
    for k, seat in L.SEATS.items():
        s = L.STALL_SLOTS[seat.stall]
        assert seat.name == k and s.bar, k
        assert s.x0 < seat.x < s.x1 and abs(seat.y) < L.AISLE_Y and seat.y * s.sign > 0, k
        assert seat.z == L.SEAT_Z and seat.heading == -s.heading, k
        assert all(abs(seat.x - c.x) >= 0.6 for c in L.cooktops_of(s.name).values()), "%s in front of the cooktop" % k
    for s in L.STALL_SLOTS.values():
        if s.bar:
            assert len(L.seats_of(s.name)) >= 3, s.name
    for a, b in itertools.combinations(L.SEATS.values(), 2):
        assert math.hypot(a.x - b.x, a.y - b.y) >= 0.55, (a.name, b.name)


def test_tables():
    assert len(L.STANDING_TABLES) >= 4
    for k, t in L.STANDING_TABLES.items():
        assert t.name == k and L.ALLEY_FLOOR.contains_xy((t.x, t.y)) and 0.9 <= t.z <= 1.2, k
        assert not any(s.footprint.overlaps_xy(t.footprint) for s in L.STALL_SLOTS.values()), k
        assert t.group in L.groups(), k


def test_people_counts():
    by = {r: L.anchors_of(role=r) for r in L.ROLES}
    assert len(L.PEOPLE_ANCHORS) >= 90
    assert len(by["browser"]) >= 15 and len(by["seated"]) >= 12 and len(by["bouncer"]) == 1
    assert len(by["queue"]) >= 5 and len(by["passer"]) >= 6
    gs = L.groups()
    assert len(gs) >= 4 and all(3 <= len(m) <= 6 for m in gs.values()), gs
    cooks = {a.stall for a in by["cook"].values()}
    assert cooks == set(L.stalls_of("food")), "a food stall without a cook"
    assert len(by["cook"]) == len(L.COOKTOPS)
    assert {a.stall for a in by["merchant"].values()} == set(L.stalls_of("parts"))
    assert len(by["merchant"]) == len(L.stalls_of("parts"))


def test_people_fields():
    for k, a in L.PEOPLE_ANCHORS.items():
        assert a.name == k and a.role in L.ROLES and a.pose in L.POSES[a.role], k
        assert a.support in MODULE_NAMES, k
        assert (a.seat_height > 0) == (a.pose in ("repair_sit",) or a.role == "seated"), k
        assert (a.group != "") == (a.role in ("group", "queue")), k
        if a.role in ("cook", "merchant", "browser"):
            assert a.stall in L.STALL_SLOTS, k
        if a.role == "seated":
            seat = L.SEATS[a.seat]
            assert (a.x, a.y) == (seat.x, seat.y) and a.seat_height == seat.z and a.support == "food", k
            assert a.heading == seat.heading, k
        assert a.pos == (a.x, a.y, a.z) and a.z == L.FLOOR_Z, k


def test_every_anchor_on_free_floor():
    obs = L.obstacles()
    assert any(k.startswith("table ") for k in obs) and "club entrance" in obs
    for k, a in L.PEOPLE_ANCHORS.items():
        assert L.walkable(a.pos), "%s is off the floor" % k
        if a.role in ("cook", "merchant"):
            s = L.STALL_SLOTS[a.stall]
            assert s.work.contains_xy(a.pos), "%s is not on its stall's work floor" % k
            assert not s.counter.contains_xy(a.pos) and not s.back.contains_xy(a.pos), k
            others = {n: b for n, b in obs.items() if n != "stall " + a.stall}
        else:
            others = obs
        hits = [n for n, b in others.items() if b.contains_xy(a.pos)]
        assert not hits, "%s stands inside %s" % (k, hits[0])
    for a, b in itertools.combinations(L.PEOPLE_ANCHORS.values(), 2):
        assert math.hypot(a.x - b.x, a.y - b.y) >= 0.5, "%s inside %s's 0.5 m circle" % (a.name, b.name)


def test_roles_stand_where_they_should():
    for k, a in L.PEOPLE_ANCHORS.items():
        if a.role == "cook":
            c = L.COOKTOPS[a.note.split()[-1]]
            assert abs(a.x - c.x) < 1e-9 and abs(a.y) > abs(c.y), "%s is not behind its cooktop" % k
            assert L.facing(a.heading)[1] * c.y < 0, "%s faces away from the cooktop" % k
        elif a.role == "browser":
            s = L.STALL_SLOTS[a.stall]
            assert s.x0 <= a.x <= s.x1 and abs(a.y) < L.AISLE_Y and L.AISLE_Y - abs(a.y) <= 0.6, k
            assert L.facing(a.heading)[1] * s.sign > 0.8, "%s does not look at its stall" % k
        elif a.role == "group" and a.note.startswith("around "):
            t = L.STANDING_TABLES[a.note.split()[-1]]
            d = math.hypot(a.x - t.x, a.y - t.y)
            turn = (L.heading_to(a.pos, (t.x, t.y)) - a.heading + 180.0) % 360.0 - 180.0
            assert 0.5 <= d <= 1.0 and abs(turn) < 0.01, k
        elif a.role in ("queue", "bouncer"):
            assert L.FORECOURT.contains_xy(a.pos, 0.3), k
    assert set(L.anchors_of(group="g1")) == set(L.groups()["g1"])
    assert set(L.anchors_supported_by("food")) == set(L.anchors_of(role="seated"))
    assert len(L.anchors_supported_by("ends")) >= 1


def test_sign_slots():
    assert len(L.SIGN_SLOTS) >= 48
    mounts = {"wall", "blade", "arch", "front", "air", "span"}
    for k, s in list(L.SIGN_SLOTS.items()) + list(L.HOLO_SLOTS.items()):
        assert s.name == k and s.module in MODULE_NAMES and s.mount in mounts, k
        assert abs(math.sqrt(sum(c * c for c in s.normal)) - 1.0) < 1e-9, k
        assert len(s.corners()) == 4 and s.bounds().contains(s.center)
        assert L.scene_bounds().contains(s.center), k
    for k, s in L.SIGN_SLOTS.items():
        if s.mount in ("wall", "blade"):
            b = s.bounds(0.0)
            assert min(abs(b.y0), abs(b.y1)) >= L.AISLE_Y - 1e-9, "%s reaches over the aisle" % k
            assert b.z0 >= 3.3, "%s hangs low enough to hit an awning" % k
    allslots = list(L.SIGN_SLOTS.values()) + list(L.HOLO_SLOTS.values())
    for a, b in itertools.combinations(allslots, 2):
        assert not a.bounds().overlaps(b.bounds()), (a.name, b.name)
    assert set(L.slots_for("ends")) == {"market_sign", "club_sign"}
    assert len(L.slots_for("signs")) == len(L.SIGN_SLOTS) - 2 + len(L.HOLO_SLOTS)
    r = L.SignSlot("x", "signs", (0.0, 4.45, 5.0), (0.0, -1.0, 0.0), (2.0, 1.0), "wall").right
    assert abs(r[0] - 1.0) < 1e-9, "a north wall sign's right is +X for a viewer facing it (facing north)"
    r = L.SignSlot("x", "signs", (0.0, -4.45, 5.0), (0.0, 1.0, 0.0), (2.0, 1.0), "wall").right
    assert abs(r[0] + 1.0) < 1e-9, "a south wall sign's right is -X for a viewer facing it"


def test_hologram_slots():
    assert len(L.HOLO_SLOTS) >= 6
    for k, h in L.HOLO_SLOTS.items():
        b = h.bounds(0.0)
        assert b.z0 >= 6.0 and b.z1 <= 22.0, "%s is outside 6 to 22 m" % k
        assert -L.ALLEY_Y < b.y0 and b.y1 < L.ALLEY_Y and L.ALLEY_X0 < b.x0 and b.x1 < L.ALLEY_X1, k
        assert h.size[0] >= 3.5 and h.size[1] >= 3.5, "%s is not large" % k
        assert h.module == "signs" and h.mount in ("air", "span"), k


def test_cable_spans_clear_of_signs():
    assert len(L.CABLE_SPANS) >= 10
    keep = [s.bounds(0.2) for s in list(L.HOLO_SLOTS.values()) + list(L.SIGN_SLOTS.values())]
    for k, c in L.CABLE_SPANS.items():
        assert abs(c.p0[1] + L.ALLEY_Y) < 1e-9 and abs(c.p1[1] - L.ALLEY_Y) < 1e-9, k
        assert c.kind in ("power", "lights", "lanterns") and c.sag > 0, k
        for i in range(21):
            t = i / 20.0
            p = [c.p0[j] + (c.p1[j] - c.p0[j]) * t for j in range(3)]
            p[2] -= c.sag * 4 * t * (1 - t)
            assert p[2] > 4.0, "%s hangs into the stalls" % k
            hit = [b for b in keep if b.contains(tuple(p))]
            assert not hit, "%s runs through a sign or hologram at %s" % (k, p)


def test_stills():
    assert L.STILL_ORDER == ("mouth", "wok", "noodle_bar", "grill_smoke", "holograms", "parts_bins", "screens",
                             "groups", "club", "hero")
    names = set(L.STALL_SLOTS) | set(L.HOLO_SLOTS) | set(L.groups()) | {"club", "market"}
    for k, s in L.STILLS.items():
        assert s.name == k and s.subject in names, k
        assert L.scene_bounds().contains(s.target) and L.scene_bounds().contains(s.location), k
        assert 14.0 <= s.lens <= 60.0 and s.location != s.target, k
        assert not any(b.contains(s.location) for b in L.obstacles().values()), "%s stands in something" % k
        assert s.view.location == s.location and s.view.lens == s.lens
    for a, b in itertools.combinations(L.STILLS.values(), 2):
        da = [t - l for t, l in zip(a.target, a.location)]
        db = [t - l for t, l in zip(b.target, b.location)]
        cos = sum(x * y for x, y in zip(da, db)) / math.sqrt(sum(x * x for x in da) * sum(x * x for x in db))
        near = math.dist(a.location, b.location) < 3.0
        assert not (near and cos > math.cos(math.radians(25))), "%s and %s frame nearly the same" % (a.name, b.name)
    assert L.STILLS["hero"].location[2] >= 6.0 and L.STILLS["hero"].location[0] < L.ALLEY_X0


def test_module_views():
    need = set(MODULE_NAMES) | {"hero", "mouth", "club", "test_wall", "top"}
    assert need <= set(L.MODULE_VIEWS)
    for k, v in L.MODULE_VIEWS.items():
        assert 8.0 <= v.lens <= 100.0 and v.location != v.target, k
    assert L.MODULE_VIEWS["top"].ortho > L.ALLEY_LENGTH and L.MODULE_VIEWS["hero"].ortho == 0.0


def test_describe_and_frozen():
    lines = []
    L.describe(lines.append)
    text = "\n".join(lines)
    assert "s01_wok" in text and "people %d" % len(L.PEOPLE_ANCHORS) in text and "still hero" in text
    s = L.STALL_SLOTS["s01_wok"]
    try:
        s.x0 = 1.0
        raise AssertionError("a frozen slot was changed")
    except Exception as ex:
        assert type(ex).__name__ == "FrozenInstanceError"
    v = L.View((0.0, -5.0, 1.0), (0.0, 0.0, 1.0), 35.0)
    assert v.shift == (0.0, 0.0) and v.ortho == 0.0
    st = L.Still("x", (0, 0, 1), (1, 0, 1), 30.0, "market")
    assert st.view.target == (1, 0, 1)
    m = L.Mass("t", "south", 0.0, 10.0, 12)
    assert m.height == L.storey_z(12) and m.setback_z == m.height
    ln = L.Lane("t", -5.0, 1.0, -0.15, -10.0, 10.0)
    t = L.Table("t", 1.0, 1.0, 1.0, 0.3, "g1")
    c = L.Cooktop("t", "s01_wok", 4.0, -2.85, L.COUNTER_Z, "wok")
    seat = L.Seat("t", "s04_noodles", 14.0, -2.1, L.SEAT_Z, -90.0)
    cs = L.CableSpan("t", (1.0, -4.5, 6.0), (1.0, 4.5, 6.0), 0.5, "power")
    an = L.Anchor("t", 1.0, 0.0, 0.0, 0.0, "talk", "group", group="g1")
    se, ce = L.STREET_END, L.CLUB_END
    assert isinstance(se, L.StreetEnd) and isinstance(ce, L.ClubEnd) and ln.direction == 1.0
    assert abs(t.footprint.size[0] - 0.6) < 1e-9 and c.pos[2] == L.COUNTER_Z and seat.heading == -90.0 and cs.sag == 0.5
    assert an.support == "alley" and isinstance(s, L.Stall) and isinstance(L.MARKET_SIGN, L.SignSlot)
