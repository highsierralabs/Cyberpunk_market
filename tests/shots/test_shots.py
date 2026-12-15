"""shots (T09): the still cameras, their poses and the stills' render settings.

Each test runs in an emptied scene (the runner wipes it). The poses are read as the film (T10)
reads them, from `cpm.shots.poses`, and checked against the cameras `shots.build` makes.
"""
import math

import bpy
from mathutils import Euler, Vector

from cpm import shots
from cpm.core import layout, scene as cscene
from cpm.shots import poses


def _build():
    ctx = cscene.make_ctx("shots")
    return ctx, shots.build(ctx)


def _subject_point(pose):
    """A point the still is about, from the layout: the stall's work area, the group's middle,
    the hologram's centre, the club's entrance, the market sign."""
    s = pose.subject
    if s in layout.STALL_SLOTS:
        b = layout.STALL_SLOTS[s].footprint
        return (b.center[0], b.center[1], 1.2)
    if s in layout.groups():
        m = [layout.PEOPLE_ANCHORS[k] for k in layout.groups()[s]]
        return (sum(a.x for a in m) / len(m), sum(a.y for a in m) / len(m), 1.3)
    if s in layout.HOLO_SLOTS:
        return layout.HOLO_SLOTS[s].center
    if s == "club":
        return layout.CLUB_END.entrance.center
    if s == "market":
        return layout.SIGN_SLOTS["market_sign"].center
    raise AssertionError("unknown subject %r for %s" % (s, pose.name))


def test_poses_follow_the_layout_order():
    assert poses.STILL_ORDER == layout.STILL_ORDER, (poses.STILL_ORDER, layout.STILL_ORDER)
    assert poses.STILL_ORDER[-1] == poses.HERO
    assert len(poses.STILL_ORDER) >= 7


def test_rotation_matches_blender_look_at():
    """The pure-Python rotation equals Blender's to_track_quat('-Z', 'Y') for every pose."""
    worst = 0.0
    for p in poses.STILL_POSES.values():
        d = Vector(p.target) - Vector(p.location)
        m_ref = d.to_track_quat("-Z", "Y").to_matrix()
        m = Euler(p.rotation, "XYZ").to_matrix()
        worst = max(worst, max(abs(m[i][j] - m_ref[i][j]) for i in range(3) for j in range(3)))
    assert worst < 1e-6, worst


def test_build_makes_ten_tagged_cameras():
    ctx, cams = _build()
    tagged = [o for o in cscene.tagged("cpm_shot") if o.type == "CAMERA"]
    assert sorted(o["cpm_shot"] for o in tagged) == sorted(poses.STILL_ORDER)
    for name, obj in cams.items():
        p = poses.STILL_POSES[name]
        assert obj.name == "shots." + name and obj.data.name == "shots." + name
        assert obj.users_collection[0] == ctx.collection and len(obj.users_collection) == 1
        assert (Vector(obj.location) - Vector(p.location)).length < 1e-6
        assert max(abs(a - b) for a, b in zip(obj.rotation_euler, p.rotation)) < 1e-6
        assert obj.rotation_mode == "XYZ"
        assert obj.data.lens == p.lens and obj.data.sensor_width == 36.0
        assert obj.data.shift_x == 0.0 and obj.data.shift_y == 0.0
        assert abs(obj.data.clip_start - p.clip_start) < 1e-6
    assert ctx.scene.camera == cams[poses.HERO]


def test_still_settings():
    ctx, _ = _build()
    sc = ctx.scene
    assert (sc.render.resolution_x, sc.render.resolution_y) == poses.STILL_RES == (3840, 2160)
    assert sc.render.resolution_percentage == 100
    assert sc.render.engine == "CYCLES"
    assert sc.cycles.samples == poses.STILL_SAMPLES and sc.cycles.use_denoising
    assert sc.cycles.device == "GPU"
    assert sc.frame_current == poses.STILL_FRAME
    assert sc.render.image_settings.file_format == "JPEG"
    assert sc.render.image_settings.quality == poses.JPEG_QUALITY


def test_each_still_frames_its_subject():
    """The layout point a still is about projects inside its frame (16:9) and in front."""
    from bpy_extras.object_utils import world_to_camera_view
    ctx, cams = _build()
    sc = ctx.scene
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    bpy.context.view_layer.update()
    bad = []
    for name, obj in cams.items():
        v = world_to_camera_view(sc, obj, Vector(_subject_point(poses.STILL_POSES[name])))
        if not (0.0 <= v.x <= 1.0 and 0.0 <= v.y <= 1.0 and v.z > 0):
            bad.append("%s: subject at (%.2f, %.2f, %.1f)" % (name, v.x, v.y, v.z))
    assert not bad, bad


def test_stills_are_distinct_places_or_directions():
    """No two stills stand within 3 m of each other looking within 35 degrees of each other
    (R7: not the same thing from nearly the same place)."""
    ps = list(poses.STILL_POSES.values())
    close = []
    for i, a in enumerate(ps):
        for b in ps[i + 1:]:
            dist = (Vector(a.location) - Vector(b.location)).length
            ang = math.degrees(Vector(a.direction).angle(Vector(b.direction)))
            if dist < 3.0 and ang < 35.0:
                close.append("%s/%s %.1f m %.0f deg" % (a.name, b.name, dist, ang))
    assert not close, close


def test_cameras_stand_in_the_scene_and_clear_of_the_walls():
    """Each camera is inside the scene's bounds, above the floor, and not inside a building:
    in the alley (|y| < 4.5 between x 0 and 96) or over the cross street in front of the far
    buildings."""
    b = layout.scene_bounds()
    for p in poses.STILL_POSES.values():
        x, y, z = p.location
        assert b.contains(p.location), p.name
        assert z > 0.5, p.name
        in_alley = 0.0 <= x <= layout.CLUB_END.front_x and abs(y) < 4.5
        over_street = layout.STREET_END.far_face_x < x < 0.0
        assert in_alley or over_street, p.name
