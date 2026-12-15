"""core.render and core.stage: configure, the GPU or its fallback, a camera from a view,
render and read back; the stage and its test wall.

Adapted from Cyberpunk_building (MIT), tests/core/test_render.py, 2026-12-14.
"""
import os
import tempfile

import bpy
import numpy as np
from cpm.core import layout, render, stage


def test_configure_sets_cycles_agx_and_seed():
    sc = bpy.context.scene
    info = render.configure(sc, samples=8, resolution=(64, 36), set_device=False)
    assert sc.render.engine == "CYCLES" and sc.cycles.samples == 8
    assert (sc.render.resolution_x, sc.render.resolution_y) == (64, 36)
    assert sc.cycles.use_animated_seed is False and sc.view_settings.view_transform == "AgX"
    assert info["device"] == "unchanged"
    try:
        render.configure(sc, engine="NO_SUCH_ENGINE")
        raise AssertionError("a bad engine was accepted")
    except ValueError:
        pass


def test_use_gpu_or_says_why():
    sc = bpy.context.scene
    render.configure(sc, samples=1, resolution=(16, 16), set_device=False)
    info = render.use_gpu(sc)
    assert info["device"] in ("CUDA", "CPU")
    if info["fallback"]:
        assert info["reason"] and sc.cycles.device == "CPU"
    else:
        assert info["devices"] and sc.cycles.device == "GPU"
    assert render.last_device()["device"] == info["device"]
    os.environ[render.FORCE_CPU_ENV] = "1"
    try:
        forced = render.use_gpu(sc)
        assert forced["fallback"] and sc.cycles.device == "CPU"
    finally:
        del os.environ[render.FORCE_CPU_ENV]


def test_camera_render_read_luminance():
    sc = bpy.context.scene
    ctx = stage.build(sc, ground=True, lights=True, world=True, test_wall=True, massing=False)
    assert "stage.test_wall" in bpy.data.objects and ctx.collection.name == "CPM_stage"
    cam = render.camera_from_view("test.cam", layout.MODULE_VIEWS["test_wall"])
    assert abs(cam.data.lens - 50.0) < 1e-9
    fwd = cam.rotation_euler.to_matrix() @ __import__("mathutils").Vector((0, 0, -1))
    assert fwd.y > 0.99  # looking at the wall
    render.look_at(cam, (1.5, 4.3, 1.6))
    render.configure(sc, samples=4, resolution=(96, 54), denoise=False)
    with tempfile.TemporaryDirectory() as d:
        p = render.render_camera(cam, os.path.join(d, "x.png"), sc, frame=1)
        im = bpy.data.images.load(p)
        a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(im.size[1], im.size[0], 4)
        bpy.data.images.remove(im)
    assert a.shape == (54, 96, 4)
    lum = render.luminance(a)
    assert lum.mean() > 0.02 and lum.max() > 0.3
    assert render.luminance(np.ones((1, 1, 3), np.float32))[0, 0] > 0.999


def test_configure_writes_no_metadata_into_pictures():
    """A rendered picture carries no stamp: Blender's default metadata writes the .blend's
    own path, the date and the render time into every PNG and JPEG (the stranger's pass
    found the build folder's path in all ten stills, 2026-12-15). Added by the orchestrator
    under T00."""
    sc = bpy.context.scene
    render.configure(sc, samples=1, resolution=(16, 16), denoise=False, set_device=False)
    on = [k for k in dir(sc.render) if k.startswith("use_stamp") and getattr(sc.render, k) is True]
    assert not on, "stamp settings on after configure: %s" % ", ".join(on)
    cam = render.camera_from_view("test.meta_cam", layout.MODULE_VIEWS["test_wall"])
    with tempfile.TemporaryDirectory() as d:
        p = render.render_camera(cam, os.path.join(d, "meta.png"), sc, frame=1)
        with open(p, "rb") as f:
            data = f.read()
    for key in (b"RenderTime", b"File", os.path.basename(d).encode()):
        assert key not in data, "the picture carries %r" % key


def test_test_wall_canvas_and_massing():
    c = stage.test_wall_canvas()
    assert (c.w, c.h) == (128, 96)
    stage.build(bpy.context.scene, ground=False, lights=False, world=False, test_wall=False, ghosts=True, massing=True)
    names = {o.name for o in bpy.data.objects}
    assert "stage.g.s1" in names and "stage.g.s2_top" in names and "stage.g.club" in names
    assert "stage.m.stall_s01_wok" in names and "stage.m.person_bouncer" in names and "stage.m.slot_market_sign" in names
    assert "stage.m.cooktop_s01_wok_a" in names and "stage.m.still_hero" in names and "stage.m.holo_holo_koi" in names
    assert set(stage.ROLE_COLORS) == set(layout.ROLES)


def test_ortho_view_and_straight_down():
    cam = render.camera_from_view("test.top", layout.MODULE_VIEWS["top"])
    assert cam.data.type == "ORTHO" and abs(cam.data.ortho_scale - layout.MODULE_VIEWS["top"].ortho) < 1e-6
    assert tuple(cam.rotation_euler) == (0.0, 0.0, 0.0)
    persp = render.camera_from_view("test.hero", layout.MODULE_VIEWS["hero"])
    assert persp.data.type == "PERSP"
