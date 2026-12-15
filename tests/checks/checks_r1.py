"""R1, opens and renders as delivered: `file-reopens`, `cameras-render`.

Adapted from Cyberpunk_building (MIT), tests/checks/checks_r1.py, 2026-12-14.
"""
import itertools

import bpy
import numpy as np

from cpm.core import scene as cscene
from cpm_checks import all_ids_with_animation, all_node_trees, check, failed, luminance, passed

NOT_BLACK_MEAN = 0.004
NOT_BLACK_P99 = 0.05
DIFFERENT_MEAN = 0.01


def hidden_module_collections(scene):
    """["CPM_x hidden from render" | "CPM_x excluded in view layer V", ...]: module
    collections a render of the scene would leave out, by their own setting or a parent's."""
    out = []

    def walk(lc, layer, hidden, excluded):
        c = lc.collection
        hidden = hidden or c.hide_render
        excluded = excluded or lc.exclude
        if c.name.startswith(cscene.COLLECTION_PREFIX):
            if hidden:
                out.append("%s hidden from render" % c.name)
            if excluded:
                out.append("%s excluded in view layer %s" % (c.name, layer.name))
        for ch in lc.children:
            walk(ch, layer, hidden, excluded)

    for vl in scene.view_layers:
        for ch in vl.layer_collection.children:
            walk(ch, vl, False, False)
    return sorted(set(out))


@check("file-reopens", req="R1")
def file_reopens(env):
    """This process opened the saved file without allowing scripts. Fails on an image that
    is not packed or has no pixels, an image node without an image (renders pink), a
    linked library, an external file path, a text registered to run on load, a driver
    whose expression is not simple (it would need scripts), or a module collection (CPM_)
    hidden from render or excluded in a view layer (its objects would not render)."""
    issues = []
    issues += hidden_module_collections(bpy.context.scene)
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
    for label, nt in all_node_trees():
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image is None and any(o.is_linked for o in n.outputs):
                issues.append("%s: image node %s has no image (renders pink)" % (label, n.name))
    if len(bpy.data.libraries):
        issues.append("%d linked libraries" % len(bpy.data.libraries))
    ext = [p for p in bpy.utils.blend_paths(absolute=False, packed=False, local=False) if p]
    if ext:
        issues.append("%d external file paths, e.g. %s" % (len(ext), ext[0].replace("\\", "/").split("/")[-1]))
    for t in bpy.data.texts:
        if t.use_module:
            issues.append("text %s is registered to run when the file opens" % t.name)
    n_drv = 0
    for label, idb in all_ids_with_animation():
        for fc in idb.animation_data.drivers:
            n_drv += 1
            d = fc.driver
            if d.type == "SCRIPTED" and not d.is_simple_expression:
                issues.append("%s: driver on %s needs Python (%r)" % (label, fc.data_path, d.expression[:40]))
    if getattr(bpy.app, "autoexec_fail", False):
        issues.append("Blender blocked a script when the file opened")
    if issues:
        return failed("; ".join(issues[:6]) + (" (+%d more)" % (len(issues) - 6) if len(issues) > 6 else ""))
    return passed("%d images packed, %d drivers all simple, no external path" % (n_img, n_drv))


@check("cameras-render", req="R1", needs_any=True, kind="picture", scope="scene")
def cameras_render(env):
    """Renders every camera tagged cpm_shot (or the layout's hero view when there is none)
    at the check size; each picture must not be black and must differ from the others."""
    cams = [o for o in bpy.data.objects if o.type == "CAMERA" and "cpm_shot" in o.keys()]
    quals = []
    if not cams:
        cams = [env.view_camera("hero")]
        quals.append("no camera tagged cpm_shot: the layout's hero view was rendered")
    pics = {}
    issues = []
    for c in cams:
        key = "shot_%s" % (c.get("cpm_shot") or "hero_view")
        a = env.render(key, c)
        lum = luminance(a)
        mean, p99 = float(lum.mean()), float(np.percentile(lum, 99))
        if mean < NOT_BLACK_MEAN or p99 < NOT_BLACK_P99:
            issues.append("%s is black (mean %.4f, p99 %.3f)" % (key, mean, p99))
        pics[key] = a[..., :3]
    for (k1, a1), (k2, a2) in itertools.combinations(pics.items(), 2):
        d = float(np.abs(a1 - a2).mean())
        if d < DIFFERENT_MEAN:
            issues.append("%s and %s are the same picture (mean difference %.4f)" % (k1, k2, d))
    if issues:
        return failed("; ".join(issues))
    return passed("%d cameras rendered, none black, all different" % len(pics), quals)
