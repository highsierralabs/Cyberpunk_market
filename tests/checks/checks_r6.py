"""R6, pixel textures on low-poly forms: `pixel-textures`, `low-poly`.

Adapted from Cyberpunk_building (MIT), tests/checks/checks_r4.py, 2026-12-14.
"""
import bpy

from cpm.core import pixel
from cpm_checks import all_node_trees, check, failed, passed, skipped

FACES_PER_OBJECT_MAX = 3000
FACES_SCENE_MAX = 1200000
"""architecture.md §5: at most 3,000 faces an object, 1,200,000 evaluated in the scene, rain
and other instancers aside."""
IMAGE_NODE_TYPES = {"TEX_IMAGE", "IMAGE_TEXTURE"}


@check("pixel-textures", req="R6")
def pixel_textures(env):
    """Every image texture node (shader and geometry nodes) samples Closest, and every image
    is within the size target: 256 a side, or 2048 x 256 for a sprite sheet."""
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
    if issues:
        return failed("; ".join(issues[:6]) + (" (+%d more)" % (len(issues) - 6) if len(issues) > 6 else ""))
    return passed("%d image nodes Closest, %d images within size" % (nodes, len(images)))


def _exempt(o):
    return bool(o.get("cpm_rain") or o.get("cpm_instancer"))


@check("low-poly", req="R6")
def low_poly(env):
    """No Subdivision or Multiresolution modifier and no 'Smooth by Angle' modifier; no
    smooth-shaded face; at most FACES_PER_OBJECT_MAX evaluated faces an object and
    FACES_SCENE_MAX in the scene (rain and tagged instancers aside)."""
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        return skipped("no mesh in the file")
    dg = bpy.context.evaluated_depsgraph_get()
    issues, total = [], 0
    for o in meshes:
        for m in o.modifiers:
            if m.type in {"SUBSURF", "MULTIRES"}:
                issues.append("%s has a %s modifier" % (o.name, m.type))
            if m.type == "NODES" and m.node_group and "smooth by angle" in m.node_group.name.lower():
                issues.append("%s has a Smooth by Angle modifier" % o.name)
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
