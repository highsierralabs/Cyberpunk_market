"""people (T07): a person at every anchor, tagged, light, flat, sharing meshes; every pose
built; hands reach their targets; motion periodic over the loop; props tagged and held."""
import math

import bpy
from mathutils import Vector

from cpm import people
from cpm.core import anim, layout
from cpm.core.scene import make_ctx
from cpm.people import body, poses


def _build():
    ctx = make_ctx("people")
    return ctx, people.build(ctx)


def test_every_pose_of_the_layout_has_a_function():
    names = {p for ps in layout.POSES.values() for p in ps}
    missing = sorted(names - set(poses.POSE_FUNCS))
    assert not missing, missing
    used = {a.pose for a in layout.PEOPLE_ANCHORS.values()}
    assert used <= set(poses.POSE_FUNCS)


def test_a_person_at_every_anchor_tagged_light_and_flat():
    ctx, ppl = _build()
    assert set(ppl) == set(layout.PEOPLE_ANCHORS)
    roots = [o for o in bpy.data.objects if "cpm_person" in o.keys()]
    assert len(roots) == len(layout.PEOPLE_ANCHORS)
    for o in roots:
        a = layout.PEOPLE_ANCHORS[o["cpm_person"]]
        assert (o.location - Vector(a.pos)).length < 1e-6, a.name
        assert o["cpm_role"] == a.role and o["cpm_group"] == (a.group or "none")
        meshes = [c for c in o.children_recursive if c.type == "MESH"]
        faces = sum(len(c.data.polygons) for c in meshes)
        assert 40 <= faces <= 600, (a.name, faces)
        assert all(not p.use_smooth for c in meshes for p in c.data.polygons)
        assert not any(c.get("cpm_person") for c in o.children_recursive)
    for o in ctx.objects():
        assert o.name.startswith("people.") and list(o.users_collection) == [ctx.collection], o.name


def test_root_turns_to_the_heading():
    _, ppl = _build()
    for name in ("cook_s01_wok_a", "seated_s04_noodles_seat1", "bouncer", "group_g5_1"):
        p = ppl[name]
        a = p.anchor
        fwd = p.root.matrix_basis.to_3x3() @ Vector((0.0, -1.0, 0.0))
        # T11: the module may turn a person from the anchor's heading (body.heading_of)
        from cpm.people import body
        want = layout.facing(body.heading_of(a))
        assert abs(fwd.x - want[0]) < 1e-5 and abs(fwd.y - want[1]) < 1e-5, name


def test_meshes_are_shared():
    ctx, _ = _build()
    objs = [o for o in ctx.objects() if o.type == "MESH"]
    meshes = {o.data.name for o in objs}
    assert len(meshes) * 4 < len(objs), (len(meshes), len(objs))
    # an object wears its own materials over the shared mesh's placeholder slots
    o = next(o for o in objs if o.name.endswith(".torso"))
    assert all(s.link == "OBJECT" and s.material and s.material.name != "people.slot" for s in o.material_slots)


def test_hands_reach_their_targets():
    _, ppl = _build()
    worst, at = 0.0, None
    n = 0
    for name, p in ppl.items():
        spec = p.spec
        for side, k in ((1, "l"), (-1, "r")):
            s = spec.get("arm_" + k)
            if not s or s[0] != "ik" or p.objs.get("upper_" + k) is None:
                continue
            if any(fc.data_path == "rotation_euler" for fc in anim.fcurves(p.objs["upper_" + k])):
                continue  # animated: posed at phase 0 of its motion, not at the static target
            d = (p.hand_point(side) - Vector(s[1])).length
            if d > worst:
                worst, at = d, (name, k)
            n += 1
    assert n > 100, n
    assert worst < 0.12, (worst, at)


def test_motion_is_periodic():
    ctx, _ = _build()
    n = 0
    for o in ctx.objects():
        for fc in anim.fcurves(o):
            assert any(m.type == "CYCLES" for m in fc.modifiers), (o.name, fc.data_path)
            for f in (1, 37, 100, 211):
                assert abs(fc.evaluate(f) - fc.evaluate(f + anim.LOOP_FRAMES)) < 1e-5, (o.name, fc.data_path)
            n += 1
    assert n >= 135, n
    moving = {o.name.split(".")[1] for o in ctx.objects() if anim.fcurves(o)}
    assert len(moving) >= 120, len(moving)


def test_props_tagged_and_held():
    ctx, ppl = _build()
    props_ = [o for o in ctx.objects() if "cpm_prop" in o.keys()]
    kinds = {o["cpm_prop"] for o in props_}
    assert {"bowl", "chopsticks", "phone", "umbrella", "ladle"} <= kinds, kinds
    for o in props_:
        r = o
        while r.parent is not None:
            r = r.parent
        assert "cpm_person" in r.keys(), o.name
    umb = [o for o in props_ if o["cpm_prop"] == "umbrella"]
    assert len(umb) == sum(1 for a in layout.PEOPLE_ANCHORS.values() if a.pose == "walk_umbrella")


def test_toss_phase_pinned():
    """The wok cook's toss phase: zlib.crc32(cooktop name) / 2**32, the one formula `food` uses
    for the wok (tests/food pins the same number; review round 1, finding 5)."""
    assert poses.toss_phase("s01_wok_a") == 0.19734591827727854, poses.toss_phase("s01_wok_a")
    assert poses.toss_phase("n04_wok_a") == 0.2390562053769827, poses.toss_phase("n04_wok_a")


def test_seated_people_sit_at_the_seat():
    _, ppl = _build()
    for name, p in ppl.items():
        a = p.anchor
        if a.role != "seated":
            continue
        j = body.leg_joints(p.b, "seat_bar", a.seat_height)
        assert abs(j["pelvis"].z - (a.seat_height + 0.09)) < 1e-6
        # the knees stay clear of the bar's front, 0.4 m ahead
        for side in (1, -1):
            assert j[side][1].y >= body.KNEE_LIMIT - 1e-3, (name, j[side][1].y)
        assert abs(p.root.location.z - layout.FLOOR_Z) < 1e-9
