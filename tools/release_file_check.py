"""The Blender half of `release-file` (run by tools/release-check.mjs; T09).

  blender -b --factory-startup -Y <dir>/cyberpunk_market.blend --python-exit-code 1 \
      -P tools/release_file_check.py -- --result <json> --outdir <dir for small renders> [--res 320x180] [--samples 8]

Opened without allowing scripts, as a user would open the released file. Reports, as JSON:
issues (an image not packed or without pixels, an image node without an image, a linked
library, an external file path, a text registered to run on load, a driver that needs Python, a
script Blender blocked on load, a module collection hidden from render), the render size and
percentage the file was saved with (read before this script changes them), the still cameras
found (tagged cpm_shot) against the stills' list (`cpm.shots.poses.STILL_ORDER`), and each still
camera rendered small at the file's frame: its mean and 99th-percentile luminance and the PNG's
path (release-stills compares each still with these renders). The verdict is the Node side's.
"""
import json
import os
import sys
import time

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)


def _args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {"result": None, "outdir": None, "res": "320x180", "samples": "8"}
    i = 0
    while i < len(argv):
        if argv[i].startswith("--") and argv[i][2:] in opt and i + 1 < len(argv):
            opt[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            raise SystemExit("[release] unknown argument %r" % argv[i])
    if not opt["result"] or not opt["outdir"]:
        raise SystemExit("[release] --result and --outdir are required")
    return opt


def node_trees():
    out = []
    for m in bpy.data.materials:
        if m.node_tree:
            out.append(("material " + m.name, m.node_tree))
    for w in bpy.data.worlds:
        if w.node_tree:
            out.append(("world " + w.name, w.node_tree))
    for l in bpy.data.lights:
        if getattr(l, "node_tree", None):
            out.append(("light " + l.name, l.node_tree))
    for g in bpy.data.node_groups:
        out.append(("node group " + g.name, g))
    return out


def file_issues():
    issues = []
    n_img = 0
    for im in bpy.data.images:
        if im.type in {"RENDER_RESULT", "COMPOSITING"}:
            continue
        n_img += 1
        if im.packed_file is None:
            issues.append("image %s is not packed (source %s)" % (im.name, im.source))
            continue
        w, h = im.size
        if w == 0 or h == 0 or not im.has_data:
            issues.append("image %s has no pixels" % im.name)
    for label, nt in node_trees():
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image is None and any(o.is_linked for o in n.outputs):
                issues.append("%s: image node %s has no image (renders pink)" % (label, n.name))
    if len(bpy.data.libraries):
        issues.append("%d linked libraries" % len(bpy.data.libraries))
    ext = [p for p in bpy.utils.blend_paths(absolute=False, packed=False, local=False) if p]
    if ext:
        issues.append("%d external file paths, e.g. one named %s" % (len(ext), ext[0].replace("\\", "/").split("/")[-1]))
    for t in bpy.data.texts:
        if t.use_module:
            issues.append("text %s is registered to run when the file opens" % t.name)
    n_drv = 0
    for pool in ("objects", "meshes", "materials", "node_groups", "worlds", "scenes", "cameras", "lights",
                 "shape_keys", "curves"):
        for idb in getattr(bpy.data, pool, []):
            for owner in (idb, getattr(idb, "node_tree", None)):
                ad = getattr(owner, "animation_data", None) if owner is not None else None
                if ad is None:
                    continue
                for fc in ad.drivers:
                    n_drv += 1
                    d = fc.driver
                    if d.type == "SCRIPTED" and not d.is_simple_expression:
                        issues.append("%s %s: a driver on %s needs Python" % (pool[:-1], idb.name, fc.data_path))
    if getattr(bpy.app, "autoexec_fail", False):
        issues.append("Blender blocked a script when the file opened")
    sc = bpy.context.scene
    for vl in sc.view_layers:
        def walk(lc, hidden, excluded):
            c = lc.collection
            hidden = hidden or c.hide_render
            excluded = excluded or lc.exclude
            if c.name.startswith("CPM_") and (hidden or excluded):
                issues.append("%s is left out of the render" % c.name)
            for ch in lc.children:
                walk(ch, hidden, excluded)
        for ch in vl.layer_collection.children:
            walk(ch, False, False)
    return issues, n_img, n_drv


def read_png(path):
    im = bpy.data.images.load(os.path.abspath(path), check_existing=False)
    try:
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        return a.reshape(h, w, 4)[::-1, :, :3].copy()
    finally:
        bpy.data.images.remove(im)


def main():
    opt = _args()
    t0 = time.time()
    sc = bpy.context.scene
    # The render size as saved, read before anything here changes it: the user renders the
    # stills with the file's own resolution and percentage (review round 1, finding 7).
    saved = {"res": [sc.render.resolution_x, sc.render.resolution_y], "percentage": sc.render.resolution_percentage}
    from cpm.core import render as crender
    from cpm.shots import poses
    issues, n_img, n_drv = file_issues()
    cams = {o["cpm_shot"]: o for o in bpy.data.objects if o.type == "CAMERA" and "cpm_shot" in o.keys()}
    res = {"file": os.path.basename(bpy.data.filepath), "issues": issues, "images": n_img, "drivers": n_drv,
           "saved_render": saved, "still_res": list(poses.STILL_RES),
           "expected": list(poses.STILL_ORDER), "cameras": sorted(cams), "hero": poses.HERO,
           "scene_camera": sc.camera.get("cpm_shot") if sc.camera is not None else None,
           "frame": sc.frame_current, "renders": {}, "device": None}
    info = crender.use_gpu(sc)
    res["device"] = info["device"]
    w, h = (int(v) for v in opt["res"].split("x"))
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    sc.cycles.samples = int(opt["samples"])
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    os.makedirs(opt["outdir"], exist_ok=True)
    lum_w = np.array([0.2126, 0.7152, 0.0722], np.float32)
    for name in sorted(cams):
        path = os.path.join(os.path.abspath(opt["outdir"]), "%s.png" % name)
        sc.camera = cams[name]
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        a = read_png(path)
        lum = a @ lum_w
        res["renders"][name] = {"mean": round(float(lum.mean()), 4), "p99": round(float(np.percentile(lum, 99)), 4),
                                "png": path}
        print("[release] rendered %s small: mean %.4f" % (name, res["renders"][name]["mean"]))
    res["seconds"] = round(time.time() - t0, 1)
    with open(opt["result"], "w", newline="\n") as f:
        json.dump(res, f, indent=1)


main()
