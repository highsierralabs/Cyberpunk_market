"""shots (T09): the ten still cameras and the stills' render settings.

`build(ctx)` makes one camera per still in `CPM_shots`, named `shots.<still>` and tagged
`cpm_shot=<still>` (`core.scene.TAGS`), at the poses of `poses.STILL_POSES`; makes the hero
the scene's camera; and sets the stills' render settings on the scene (3840x2160, Cycles 128
samples denoised, the GPU asked for, frame `STILL_FRAME`, JPEG quality 95), so that choosing a
still's camera in the saved file and rendering gives that still (R1).

It reads only the poses: no other module's objects (the build order puts it last, but it does
not depend on that). The view transform and the grade are atmos's and are left alone.

`STILL_POSES` and the settings are importable without Blender (`cpm.shots.poses`); this file
imports `bpy` only inside `build`.
"""
from .poses import (CLIP_END, HERO, JPEG_QUALITY, STILL_FRAME, STILL_ORDER, STILL_POSES, STILL_RES,
                    STILL_SAMPLES, Pose, look_rotation)

__all__ = ["build", "STILL_POSES", "STILL_ORDER", "STILL_RES", "STILL_SAMPLES", "STILL_FRAME", "JPEG_QUALITY",
           "HERO", "Pose", "look_rotation", "make_camera", "apply_still_settings"]


def make_camera(ctx, pose):
    """The camera object `shots.<name>` for a Pose, linked into the module's collection and
    tagged; returns it."""
    import bpy
    from cpm.core import scene as cscene
    name = ctx.name(pose.name)
    cam = bpy.data.cameras.new(name)
    cam.type = "PERSP"
    cam.lens = float(pose.lens)
    cam.sensor_width = 36.0
    cam.sensor_fit = "AUTO"
    cam.shift_x = cam.shift_y = 0.0
    cam.clip_start = float(pose.clip_start)
    cam.clip_end = CLIP_END
    cam.dof.use_dof = False
    obj = bpy.data.objects.new(name, cam)
    ctx.link(obj)
    obj.location = pose.location
    obj.rotation_mode = "XYZ"
    obj.rotation_euler = pose.rotation
    cscene.tag(obj, "cpm_shot", pose.name)
    return obj


def apply_still_settings(scene, res=STILL_RES, samples=STILL_SAMPLES):
    """The stills' render settings on a scene: resolution, Cycles samples with denoising, the
    GPU asked for (a Blender with no GPU device renders on the CPU), the stills' frame, and JPEG
    output at JPEG_QUALITY. Leaves the view transform and the compositor alone."""
    try:
        scene.render.engine = "CYCLES"
    except TypeError as ex:
        raise ValueError("Cycles refused: %s" % ex)
    r = scene.render
    r.resolution_x, r.resolution_y = int(res[0]), int(res[1])
    r.resolution_percentage = 100
    r.film_transparent = False
    c = scene.cycles
    c.samples = int(samples)
    c.use_denoising = True
    c.use_adaptive_sampling = True
    c.use_animated_seed = False
    c.device = "GPU"
    r.image_settings.file_format = "JPEG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.quality = JPEG_QUALITY
    scene.frame_current = STILL_FRAME


def build(ctx):
    """Make the ten still cameras, make the hero the scene's camera, set the stills' render
    settings. Returns {name: camera object}."""
    cams = {}
    for name in STILL_ORDER:
        cams[name] = make_camera(ctx, STILL_POSES[name])
    ctx.scene.camera = cams[HERO]
    apply_still_settings(ctx.scene)
    ctx.scene.frame_set(STILL_FRAME)
    return cams
