"""Render the stills from a saved .blend, headless (run by tools/render-stills.mjs and
tools/release-build.mjs; T09).

  blender -b --factory-startup -Y <file.blend> --python-exit-code 1 -P tools/render_stills.py -- \
      --out DIR [--shots a,b] [--res WxH] [--samples N] [--format jpg|png] [--quality 95]
      [--frame N] [--summary FILE]

Renders every camera tagged `cpm_shot` (in the stills' order, `cpm.shots.poses.STILL_ORDER`,
then any other tagged camera by name), or those named by --shots, to <DIR>/<name>.<jpg|png>.
Without --res, --samples or --frame it uses the file's own settings (the stills' 3840x2160,
128 samples, frame 1). The GPU is turned on (CUDA, or the CPU fallback, printed). The view
transform and the compositor are the file's: nothing else is changed, and the file is never
saved. Prints one line per still with its render time and writes a JSON summary to --summary.
"""
import json
import os
import sys
import time

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)


def _args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {"out": None, "shots": None, "res": None, "samples": None, "format": "jpg", "quality": "95",
           "frame": None, "summary": None}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--") and a[2:] in opt and i + 1 < len(argv):
            opt[a[2:]] = argv[i + 1]
            i += 2
        else:
            raise SystemExit("[render] unknown argument %r" % a)
    if not opt["out"]:
        raise SystemExit("[render] --out DIR is required")
    if opt["format"] not in ("jpg", "png"):
        raise SystemExit("[render] --format is jpg or png")
    return opt


def still_cameras():
    """{name: camera object} of the cameras tagged cpm_shot, in the stills' order."""
    cams = {o["cpm_shot"]: o for o in bpy.data.objects if o.type == "CAMERA" and "cpm_shot" in o.keys()}
    try:
        from cpm.shots.poses import STILL_ORDER
    except ImportError:
        STILL_ORDER = ()
    order = [n for n in STILL_ORDER if n in cams] + sorted(n for n in cams if n not in STILL_ORDER)
    return {n: cams[n] for n in order}


def main():
    opt = _args()
    from cpm.core import render as crender
    sc = bpy.context.scene
    cams = still_cameras()
    if not cams:
        raise SystemExit("[render] no camera tagged cpm_shot in %s" % os.path.basename(bpy.data.filepath))
    names = list(cams)
    if opt["shots"]:
        want = [s for s in opt["shots"].split(",") if s]
        unknown = [s for s in want if s not in cams]
        if unknown:
            raise SystemExit("[render] no still camera named %s; the stills are %s" % (", ".join(unknown), ", ".join(names)))
        names = [n for n in names if n in want]
    info = crender.use_gpu(sc)
    r = sc.render
    if opt["res"]:
        w, h = (int(v) for v in opt["res"].lower().split("x"))
        r.resolution_x, r.resolution_y = w, h
    r.resolution_percentage = 100
    if opt["samples"]:
        sc.cycles.samples = int(opt["samples"])
    frame = int(opt["frame"]) if opt["frame"] else sc.frame_current
    sc.frame_set(frame)
    if opt["format"] == "jpg":
        r.image_settings.file_format = "JPEG"
        r.image_settings.color_mode = "RGB"
        r.image_settings.quality = int(opt["quality"])
    else:
        r.image_settings.file_format = "PNG"
        r.image_settings.color_mode = "RGB"
        r.image_settings.color_depth = "8"
    out = os.path.abspath(opt["out"])
    os.makedirs(out, exist_ok=True)
    summary = {"blend": os.path.basename(bpy.data.filepath), "device": info["device"], "fallback": info["fallback"],
               "res": [r.resolution_x, r.resolution_y], "samples": sc.cycles.samples, "denoise": sc.cycles.use_denoising,
               "frame": frame, "format": opt["format"], "stills": []}
    print("[render] %d stills at %dx%d, %d samples%s, frame %d, %s, device %s" % (
        len(names), r.resolution_x, r.resolution_y, sc.cycles.samples, " denoised" if sc.cycles.use_denoising else "",
        frame, opt["format"], info["device"]))
    t_all = time.time()
    for n in names:
        path = os.path.join(out, "%s.%s" % (n, opt["format"]))
        sc.camera = cams[n]
        r.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        summary["stills"].append({"name": n, "seconds": round(dt, 2), "file": os.path.basename(path),
                                  "bytes": os.path.getsize(path) if os.path.exists(path) else 0})
        print("[render] still %-11s %.1f s -> %s" % (n, dt, os.path.basename(path)))
    summary["seconds"] = round(time.time() - t_all, 2)
    print("[render] %d stills in %.1f s" % (len(names), summary["seconds"]))
    if opt["summary"]:
        with open(opt["summary"], "w", newline="\n") as f:
            json.dump(summary, f, indent=1)


main()
