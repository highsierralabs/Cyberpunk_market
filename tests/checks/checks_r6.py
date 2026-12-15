"""R6, pixel textures on low-poly forms: `pixel-textures`, `low-poly`.

Adapted from Cyberpunk_building (MIT), tests/checks/checks_r4.py, 2026-12-14.
"""
import bpy
import numpy as np

from cpm.core import pixel
from cpm.core import scene as cscene
from cpm_checks import all_node_trees, check, failed, passed, skipped

EQUAL_SHARE_8F130BA = {"alley": 0.144, "atmos": 0.621, "buildings": 0.440, "ends": 0.334, "food": 0.725,
                       "parts": 0.165, "people": 0.062, "signs": 0.285}
"""Each module's median, over its images (named `<module>.*`), of the share of adjacent texel
pairs, across and down, whose RGB values are equal: measured at 8f130ba (2026-12-15). A texture
softened before packing loses its runs of equal texels: two 1-2-1 blur passes over the buildings'
`surf` and `metal` canvases took the buildings' median from 0.440 to 0.215 (F08)."""
EQUAL_SHARE_FRACTION = 0.6
"""A module's median must be at least this fraction of its figure in EQUAL_SHARE_8F130BA (a module
not in it: at least EQUAL_SHARE_FLOOR). Not one floor for all: people's dithered textures have a
median of 0.062 and alley's 0.144, both under the blurred buildings' 0.215, so no single floor
passes them and fails F08 (plans/T00-foundation.md D16)."""
EQUAL_SHARE_FLOOR = 0.15
NORMAL_MODIFIERS = {"SUBSURF", "MULTIRES", "WEIGHTED_NORMAL", "NORMAL_EDIT"}
"""Modifiers that smooth or bend the shading normals."""
FACES_PER_OBJECT_MAX = 3000
FACES_SCENE_MAX = 1200000
"""architecture.md §5: at most 3,000 faces an object, 1,200,000 evaluated in the scene, rain
and other instancers aside."""
IMAGE_NODE_TYPES = {"TEX_IMAGE", "IMAGE_TEXTURE"}


def _equal_share(im):
    """The share of adjacent texel pairs, across and down, with equal RGB values."""
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[..., :3]
    eh = np.all(a[:, 1:] == a[:, :-1], axis=2)
    ev = np.all(a[1:, :] == a[:-1, :], axis=2)
    n = eh.size + ev.size
    return float(eh.sum() + ev.sum()) / n if n else 1.0


def texel_runs():
    """([issue], [note]) of the per-module medians of `_equal_share` against their floors."""
    per = {}
    for im in bpy.data.images:
        mod = im.name.split(".")[0]
        if mod in cscene.MODULES and im.type == "IMAGE" and im.size[0] > 1 and im.size[1] > 1:
            per.setdefault(mod, []).append(_equal_share(im))
    issues, notes = [], []
    for mod, v in sorted(per.items()):
        med = float(np.median(v))
        floor = EQUAL_SHARE_FRACTION * EQUAL_SHARE_8F130BA[mod] if mod in EQUAL_SHARE_8F130BA else EQUAL_SHARE_FLOOR
        notes.append("%s %.3f (at least %.3f)" % (mod, med, floor))
        if med < floor:
            issues.append("textures of %s softened: the median share of equal adjacent texels over its %d images "
                          "is %.3f < %.3f" % (mod, len(v), med, floor))
    return issues, notes


@check("pixel-textures", req="R6")
def pixel_textures(env):
    """Every image texture node (shader and geometry nodes) samples Closest, and every image
    is within the size target: 256 a side, or 2048 x 256 for a sprite sheet. Each module's
    median share of equal adjacent texels (`texel_runs`) is at least its floor: a texture
    softened before packing passes the node settings but not this."""
    nodes, issues, images = 0, [], set()
    for label, nt in all_node_trees():
        for n in nt.nodes:
            if n.type in IMAGE_NODE_TYPES or n.bl_idname == "GeometryNodeImageTexture":
                nodes += 1
                interp = getattr(n, "interpolation", None)
                if interp is None and "Interpolation" in n.inputs:
                    interp = n.inputs["Interpolation"].default_value
                if interp != pixel.INTERPOLATION:
                    issues.append("%s: %s samples %s" % (label, n.name, interp))
                if getattr(n, "image", None) is not None:
                    images.add(n.image.name)
    for name in images:
        im = bpy.data.images[name]
        w, h = im.size
        lim = pixel.SHEET_MAX if im.get("cpm_sprite_sheet") else (pixel.MAX_SIZE, pixel.MAX_SIZE)
        if w > lim[0] or h > lim[1]:
            issues.append("image %s is %dx%d, over %dx%d" % (name, w, h, lim[0], lim[1]))
    if nodes == 0:
        return skipped("no image texture node in the file")
    runs, run_notes = texel_runs()
    issues = runs + issues
    if issues:
        return failed("; ".join(issues[:6]) + (" (+%d more)" % (len(issues) - 6) if len(issues) > 6 else ""))
    return passed("%d image nodes Closest, %d images within size; median share of equal adjacent texels: %s"
                  % (nodes, len(images), ", ".join(run_notes)))


def _exempt(o):
    return bool(o.get("cpm_rain") or o.get("cpm_instancer"))


def _smoothing_groups(group, seen=None):
    """Names of the node groups at or under group (nested groups too) that smooth the shading:
    a Set Shade Smooth node whose Shade Smooth input is linked or true, or a group named Smooth
    by Angle."""
    seen = set() if seen is None else seen
    if group is None or group.name in seen:
        return []
    seen.add(group.name)
    out = ["%s (Smooth by Angle)" % group.name] if "smooth by angle" in group.name.lower() else []
    for n in group.nodes:
        if n.bl_idname == "GeometryNodeSetShadeSmooth":
            s = n.inputs.get("Shade Smooth")
            if s is None or s.is_linked or bool(s.default_value):
                out.append("%s (Set Shade Smooth, node %s)" % (group.name, n.name))
        if getattr(n, "node_tree", None) is not None:
            out += _smoothing_groups(n.node_tree, seen)
    return out


@check("low-poly", req="R6")
def low_poly(env):
    """No mesh with custom split normals; no modifier that smooths or bends the shading normals
    (NORMAL_MODIFIERS: Subdivision, Multiresolution, Weighted Normal, Normal Edit) and no
    Geometry Nodes modifier whose group (or a group nested in it) sets faces smooth or is
    'Smooth by Angle' (`_smoothing_groups`); no smooth-shaded face; at most FACES_PER_OBJECT_MAX
    evaluated faces an object and FACES_SCENE_MAX in the scene (rain and tagged instancers
    aside). Every module's meshes, rain and instancers among them."""
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        return skipped("no mesh in the file")
    dg = bpy.context.evaluated_depsgraph_get()
    issues, total = [], 0
    for o in meshes:
        if o.data.has_custom_normals:
            issues.append("%s has custom split normals" % o.name)
        for m in o.modifiers:
            if m.type in NORMAL_MODIFIERS:
                issues.append("%s has a %s modifier" % (o.name, m.type))
            if m.type == "NODES" and m.node_group:
                for g in _smoothing_groups(m.node_group):
                    issues.append("%s's modifier %s smooths the shading: %s" % (o.name, m.name, g))
        if any(p.use_smooth for p in o.data.polygons):
            issues.append("%s has smooth-shaded faces" % o.name)
        if _exempt(o):
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        try:
            n = len(me.polygons)
            if any(p.use_smooth for p in me.polygons) and not any(p.use_smooth for p in o.data.polygons):
                issues.append("%s's evaluated mesh has smooth-shaded faces" % o.name)
        finally:
            ev.to_mesh_clear()
        total += n
        if n > FACES_PER_OBJECT_MAX:
            issues.append("%s has %d faces > %d" % (o.name, n, FACES_PER_OBJECT_MAX))
    if total > FACES_SCENE_MAX:
        issues.append("%d faces in the scene > %d" % (total, FACES_SCENE_MAX))
    if issues:
        return failed("; ".join(issues[:6]) + (" (+%d more)" % (len(issues) - 6) if len(issues) > 6 else ""))
    return passed("%d meshes flat, %d faces in all" % (len(meshes), total))
