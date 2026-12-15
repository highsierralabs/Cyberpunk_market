"""Render setup: Cycles on the GPU through CUDA with a CPU fallback that says so, AgX
colour, deterministic sampling across frames; and helpers to make a camera from a layout
view and render it to a PNG. (Reading pictures back is the checks' and tools' business:
`src/` reads no file, `rebuild-from-source` checks that.)

GPU preferences are not stored in the .blend (observed): `configure` sets them in every
headless run. Pass `set_device=False` to leave the preferences alone and set only the
scene (the runner's `fresh` does, the harness and the checks do not). This build runs
Blender headless only (architecture.md D-02).

Adapted from Cyberpunk_building (MIT), src/cpb/core/render.py, 2026-12-14.
"""
import os

import bpy
import numpy as np

from . import anim

FORCE_CPU_ENV = "CPM_FORCE_CPU"
"""Set to 1 to take the CPU path on purpose (to see the fallback line)."""

_LAST = {"device": "unset", "fallback": False, "devices": []}


def _set_engine(scene, engine):
    try:
        scene.render.engine = engine
    except TypeError as ex:
        raise ValueError("render engine %r refused: %s" % (engine, ex))


def use_gpu(scene, prefer="CUDA"):
    """Turn on the CUDA devices in Cycles' preferences and render the scene on the GPU; if
    there is none (or CPM_FORCE_CPU=1), render on the CPU and print a line saying so.
    Returns a dict: device ("CUDA" or "CPU"), devices (names), fallback (bool), reason."""
    info = {"device": "CPU", "devices": [], "fallback": True, "reason": ""}
    if os.environ.get(FORCE_CPU_ENV) == "1":
        info["reason"] = "%s=1" % FORCE_CPU_ENV
    else:
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = prefer
            prefs.get_devices()
            found = [d for d in prefs.devices if d.type == prefer]
            for d in prefs.devices:
                d.use = d.type == prefer
            if found:
                info.update(device=prefer, devices=[d.name for d in found], fallback=False)
            else:
                info["reason"] = "no %s device found" % prefer
        except Exception as ex:  # a missing add-on or a driver error: fall back, say why
            info["reason"] = "%s setup failed: %s" % (prefer, ex)
    scene.cycles.device = "GPU" if not info["fallback"] else "CPU"
    if info["fallback"]:
        print("[render] CPU fallback: %s" % info["reason"])
    else:
        print("[render] device: %s (%s)" % (info["device"], ", ".join(info["devices"])))
    _LAST.update(info)
    return info


def last_device():
    """What the last `use_gpu` chose (a dict like its return value)."""
    return dict(_LAST)


def configure(scene=None, engine="CYCLES", samples=64, resolution=(1920, 1080), percentage=100,
              denoise=True, set_device=True, view_transform="AgX", look="None", exposure=0.0):
    """Set the scene up to render: engine (Cycles), samples, resolution, denoising, the
    GPU (or the CPU fallback, printed), AgX view transform, fps and frame range of the loop,
    and `use_animated_seed = False` so the noise is the same on every frame (the seam).
    Returns the device info (see `use_gpu`); {"device": "unchanged"} with set_device=False.
    """
    scene = scene or bpy.context.scene
    _set_engine(scene, engine)
    r = scene.render
    r.resolution_x, r.resolution_y = int(resolution[0]), int(resolution[1])
    r.resolution_percentage = int(percentage)
    r.fps, r.fps_base = anim.FPS, 1.0
    r.film_transparent = False
    # No stamp, burnt in or as metadata: Blender's defaults write the .blend's own path, the
    # date and the render time into every PNG and JPEG (orchestrator, under T00, 2026-12-15).
    for k in dir(r):
        if k.startswith("use_stamp") and isinstance(getattr(r, k), bool):
            try:
                setattr(r, k, False)
            except (AttributeError, TypeError):
                pass
    if engine == "CYCLES":
        c = scene.cycles
        c.samples = int(samples)
        c.use_denoising = bool(denoise)
        c.use_animated_seed = False
        c.seed = 0
        c.use_adaptive_sampling = True
    try:
        scene.view_settings.view_transform = view_transform
    except TypeError as ex:
        print("[render] view transform %s refused: %s" % (view_transform, ex))
    try:
        scene.view_settings.look = look
    except TypeError:
        pass
    scene.view_settings.exposure = exposure
    if engine == "CYCLES" and set_device:
        return use_gpu(scene)
    return {"device": "unchanged", "devices": [], "fallback": False, "reason": ""}


def look_at(obj, target):
    """Turn a camera (or light) at its location to look at target (x, y, z), up +Z. Looking
    straight down (or up), the picture's up is +Y and its right +X."""
    from mathutils import Euler, Vector
    d = Vector(target) - obj.location
    if d.length > 0 and abs(d.normalized().z) > 0.9999:
        obj.rotation_euler = Euler((0.0, 0.0, 0.0)) if d.z < 0 else Euler((3.14159265, 0.0, 0.0))
        return obj
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return obj


def camera_from_view(name, view, collection=None, scene=None):
    """A camera object from a `layout.View`, linked into collection (default the scene's
    root): perspective, or orthographic when the view has an `ortho` scale. Not tagged as a
    shot."""
    scene = scene or bpy.context.scene
    cam = bpy.data.cameras.new(name)
    cam.lens = view.lens
    cam.sensor_width = 36.0
    cam.sensor_fit = "AUTO"
    cam.shift_x, cam.shift_y = view.shift
    cam.clip_start, cam.clip_end = 0.05, 400.0
    if getattr(view, "ortho", 0.0):
        cam.type = "ORTHO"
        cam.ortho_scale = view.ortho
    obj = bpy.data.objects.new(name, cam)
    (collection or scene.collection).objects.link(obj)
    obj.location = view.location
    look_at(obj, view.target)
    return obj


def render_camera(camera, path, scene=None, frame=None):
    """Render through camera to a PNG at path (8-bit RGBA after the view transform);
    returns the path. The scene's settings (resolution, samples) are used as they are."""
    scene = scene or bpy.context.scene
    old_cam = scene.camera
    scene.camera = camera
    if frame is not None:
        scene.frame_set(frame)
    r = scene.render
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.image_settings.color_depth = "8"
    r.filepath = os.path.abspath(path)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    scene.camera = old_cam
    return os.path.abspath(path)


def luminance(arr):
    """Rec. 709 luma of an (h, w, >=3) array of display values."""
    return arr[..., 0] * 0.2126 + arr[..., 1] * 0.7152 + arr[..., 2] * 0.0722
