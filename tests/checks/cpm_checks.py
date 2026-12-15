"""The scene-check framework: a registry of checks over a built, saved .blend, each a case
that passes, fails or skips, and the helpers they share.

A check is a function `fn(env) -> Outcome`, registered with

    @check("food-stalls", req="R3", partial=("food", "people", "atmos"))
    def food_stalls(env): ...

needs: modules that must be present (else the case is skipped, saying which). needs_any:
skip only when no module at all is present. partial: modules whose parts of the case are
checked when present; a case with no needs runs when at least one of them is; a pass names
each missing one as a qualification (the runner adds it). kind: "state" (reads the scene's data) or "picture"
(renders). scope: "module" (meaningful with one module built: the per-task check runs it) or
"scene" (only the whole scene: the gate runs it).

A module's test folder contributes checks with a file `tests/<module>/checks_*.py` that
imports this module (`from cpm_checks import check, passed, failed`); the runner finds it.

Adapted from Cyberpunk_building (MIT), tests/checks/cpb_checks.py, 2026-12-14.
"""
import os
from dataclasses import dataclass, field

import bpy
import numpy as np
from mathutils import Vector

CHECKS = {}


@dataclass
class Check:
    id: str
    req: str
    fn: object
    needs: tuple = ()
    needs_any: bool = False
    partial: tuple = ()
    kind: str = "state"
    scope: str = "module"
    doc: str = ""


@dataclass
class Outcome:
    outcome: str
    note: str = ""
    qualifications: list = field(default_factory=list)


def check(cid, req, needs=(), needs_any=False, partial=(), kind="state", scope="module"):
    """Register a check function under a plain case id."""
    def deco(fn):
        if cid in CHECKS:
            raise ValueError("check %s registered twice" % cid)
        CHECKS[cid] = Check(cid, req, fn, tuple(needs), needs_any, tuple(partial), kind, scope,
                            (fn.__doc__ or "").strip())
        return fn
    return deco


def passed(note="", qualifications=()):
    return Outcome("pass", note, list(qualifications))


def failed(note):
    return Outcome("fail", note)


def skipped(note):
    return Outcome("skip", note, [note])


class Env:
    """What a check sees: the repository root, an output folder for pictures, the render
    size and samples, the modules present, the build record, a render cache, and the
    qualifications the environment adds (a CPU fallback)."""

    def __init__(self, root, outdir, res=(480, 270), samples=16):
        from cpm.core import scene as cscene
        self.root = root
        self.outdir = outdir
        self.res = res
        self.samples = samples
        self.info = cscene.build_info(bpy.context.scene)
        self.present = list(self.info.get("present", []))
        self.missing = list(self.info.get("missing", []))
        self.cache = {}
        self.device = None
        self.env_qualifications = []
        self.strict = False
        """True in the gate without --allow-missing (run_checks --allow-missing 0): a part of a
        case that cannot run because its camera or its thing is absent fails instead of
        qualifying the pass (`seen_part`)."""

    # -- pictures
    def ensure_render_setup(self):
        from cpm.core import render
        if self.device is None:
            sc = bpy.context.scene
            info = render.configure(sc, samples=self.samples, resolution=self.res)
            self.device = info["device"]
            if info.get("fallback"):
                self.env_qualifications.append("rendered on the CPU: %s" % info.get("reason", ""))

    def render(self, key, camera, frame=1):
        """Render camera at a frame once per key at the check size (saved as
        <outdir>/<key>.png); return the (h, w, 4) display array, row 0 the top."""
        from cpm.core import render
        if key in self.cache:
            return self.cache[key]
        self.ensure_render_setup()
        path = os.path.join(self.outdir, "%s.png" % key)
        render.render_camera(camera, path, bpy.context.scene, frame=frame)
        bpy.context.scene.frame_set(1)
        arr = read_png(path)
        self.cache[key] = arr
        return arr

    def view_camera(self, view_name):
        """A temporary camera (not tagged, removed at exit) at a layout view."""
        from cpm.core import layout, render
        name = "checks.view_%s" % view_name
        cam = bpy.data.objects.get(name)
        if cam is None:
            cam = render.camera_from_view(name, layout.MODULE_VIEWS[view_name])
        return cam

    def shot_camera(self, shot, fallback_view):
        """The camera tagged cpm_shot == shot, else a temporary camera at the layout view;
        returns (camera, qualification or None)."""
        for o in bpy.data.objects:
            if o.type == "CAMERA" and o.get("cpm_shot") == shot:
                return o, None
        return self.view_camera(fallback_view), "no camera tagged cpm_shot=%s: the layout's %s view was used" % (shot, fallback_view)


# ----------------------------------------------------------------------------- helpers

def read_png(path):
    """A PNG as a float32 array (h, w, 4) in 0..1, row 0 the top, display values."""
    im = bpy.data.images.load(os.path.abspath(path), check_existing=False)
    try:
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        return a.reshape(h, w, 4)[::-1].copy()
    finally:
        bpy.data.images.remove(im)


def luminance(arr):
    """Rec. 709 luma of display values."""
    return arr[..., 0] * 0.2126 + arr[..., 1] * 0.7152 + arr[..., 2] * 0.0722


SEEN_NOISE = 0.00055
"""The largest difference of mean luma between two renders of one still camera at the check
size (480x270, 16 samples, frame 1) with Cycles seeds 0 and 1, over the club, grill_smoke,
parts_bins, holograms and hero cameras at 8f130ba (2026-12-15, planted-fault gaps). Two renders
with the same seed in one process differ by 0.0000 (club) and 0.00004 (hero, as a mean
absolute difference): hiding a transparent thing reshuffles the samples behind it, so the
seed-to-seed figure is the noise a `seen_part` reads against. Its thresholds are at least five
times this (plans/T00-foundation.md, Decision log D15)."""


def tagged_camera(shot):
    """The camera tagged cpm_shot == shot, or None."""
    return next((o for o in bpy.data.objects if o.type == "CAMERA" and o.get("cpm_shot") == shot), None)


def seen_part(env, what, shot, objs, threshold):
    """Whether a thing can be seen from a still camera: the camera tagged cpm_shot=shot rendered
    at the check size at frame 1 (the same picture `cameras-render` reads, from the cache), and
    again with objs hidden from render; the absolute difference of the two pictures' mean luma
    must be at least threshold. A mean of luma, not a mean absolute difference: the noise that
    hiding a transparent thing reshuffles averages out of it (SEEN_NOISE).

    Returns (issue or None, note, qualifications). When the camera or the thing is absent (one
    module built, as in check-task) the part is not run: its reason is an issue when env.strict
    (the gate), else a qualification."""
    cam = tagged_camera(shot)
    absent = []
    if cam is None:
        absent.append("no camera tagged cpm_shot=%s" % shot)
    if not objs:
        absent.append("no %s in the file" % what)
    if absent:
        why = "%s seen from the %s camera: not checked (%s)" % (what, shot, "; ".join(absent))
        return (why if env.strict else None), "", ([] if env.strict else [why])
    full = env.render("shot_%s" % shot, cam)
    old = [(o, o.hide_render) for o in objs]
    try:
        for o in objs:
            o.hide_render = True
        hid = env.render("seen_%s_hidden" % what.replace(" ", "_"), cam)
    finally:
        for o, v in old:
            o.hide_render = v
    lf, lh = float(luminance(full).mean()), float(luminance(hid).mean())
    d = abs(lf - lh)
    note = "%s seen from %s (mean luma %.4f, %.4f without: %.4f, at least %.4f)" % (what, shot, lf, lh, d, threshold)
    issue = None
    if d < threshold:
        issue = ("%s not seen from the %s camera: hidden from render, the picture's mean luma moves by %.4f "
                 "(at least %.4f)" % (what, shot, d, threshold))
    return issue, note, list(env.env_qualifications)


def module_objects(module):
    """The objects in a module's collection `CPM_<module>`."""
    col = bpy.data.collections.get("CPM_" + module)
    return list(col.all_objects) if col else []


def roots(key):
    """{tag value: [objects]} of the objects carrying tag key."""
    out = {}
    for o in bpy.data.objects:
        if key in o.keys():
            out.setdefault(o[key], []).append(o)
    return out


def distance_xy(obj, p):
    """The XY distance from an object's world origin to point p."""
    t = obj.matrix_world.translation
    return ((t.x - p[0]) ** 2 + (t.y - p[1]) ** 2) ** 0.5


def animated_ids(obj):
    """The IDs whose animation could move or change an object: the object, its data, its
    materials and their node trees, its modifiers' node groups (and their nested groups)."""
    ids = [obj]
    if obj.data is not None:
        ids.append(obj.data)
    for s in getattr(obj, "material_slots", []):
        if s.material is not None:
            ids.append(s.material)
            if s.material.node_tree is not None:
                ids.append(s.material.node_tree)
    todo = [m.node_group for m in getattr(obj, "modifiers", []) if m.type == "NODES" and m.node_group]
    seen = set()
    while todo:
        g = todo.pop()
        if g.name in seen:
            continue
        seen.add(g.name)
        ids.append(g)
        todo += [n.node_tree for n in g.nodes if getattr(n, "node_tree", None) is not None]
    return ids


def keyed_change(obj, frames):
    """True when an F-curve on any of `animated_ids(obj)` takes different values at the given
    frames (keyframed motion of the object, a material's value, a node group's input)."""
    from cpm.core import anim
    for idb in animated_ids(obj):
        for fc in anim.fcurves(idb):
            if len({round(fc.evaluate(f), 5) for f in frames}) > 1:
                return True
    return False


def uses_scene_time(obj):
    """True when one of the object's geometry node groups (or a nested one) reads the scene
    time, so its evaluated geometry can change from frame to frame without keys."""
    for idb in animated_ids(obj):
        if isinstance(idb, bpy.types.NodeTree):
            if any(n.bl_idname == "GeometryNodeInputSceneTime" for n in idb.nodes):
                return True
    return False


def world_faces(obj, evaluated=True):
    """[(world normal, world centroid, area)] of an object's (evaluated) mesh faces."""
    out = []
    if obj.type != "MESH":
        return out
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg) if evaluated else obj
    me = ev.to_mesh() if evaluated else obj.data
    try:
        mw = obj.matrix_world
        nm = mw.to_3x3().inverted_safe().transposed()
        for p in me.polygons:
            n = (nm @ p.normal).normalized()
            c = mw @ p.center
            # area in world space
            vs = [mw @ me.vertices[i].co for i in p.vertices]
            a = 0.0
            for k in range(1, len(vs) - 1):
                a += (vs[k] - vs[0]).cross(vs[k + 1] - vs[0]).length / 2
            out.append((n, c, a))
    finally:
        if evaluated:
            ev.to_mesh_clear()
    return out


def _points(obj, dg, inst):
    ev = obj.evaluated_get(dg)
    pts = [np.array(ev.matrix_world.translation)[None, :]]
    if obj.type == "MESH":
        me = ev.to_mesh()
        try:
            co = np.empty(len(me.vertices) * 3, np.float64)
            me.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            mw = np.array(ev.matrix_world)
            pts.append(co @ mw[:3, :3].T + mw[:3, 3])
        finally:
            ev.to_mesh_clear()
    if inst.get(obj.name):
        pts.append(np.array(inst[obj.name]))
    return np.concatenate(pts)


def instance_points(dg=None):
    """{instancer object name: [world positions of its instances]} at the current frame."""
    dg = dg or bpy.context.evaluated_depsgraph_get()
    out = {}
    for i in dg.object_instances:
        if i.is_instance and i.parent is not None:
            out.setdefault(i.parent.original.name, []).append(tuple(i.matrix_world.translation))
    return out


def points_at(objs, frame):
    """{object name: (n, 3) array} of world points of several objects at a frame, with one
    frame change: each object's origin, its evaluated vertices, and its instances' origins."""
    sc = bpy.context.scene
    sc.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    inst = instance_points(dg)
    return {o.name: _points(o, dg, inst) for o in objs}


def world_points(obj, frame):
    """World positions of an object's origin, evaluated vertices and instances' origins at a
    frame, as an (n, 3) array."""
    return points_at([obj], frame)[obj.name]


def moving(objs, f0, f1, tol=1e-4):
    """{object name: True when it changes between frames f0 and f1}: a keyed value on it, its
    data, its materials or its node groups differs (cheap, tried first), or its evaluated
    points move by more than tol on average (two frame changes for all of them)."""
    out = {o.name: keyed_change(o, (f0, f1)) for o in objs}
    rest = [o for o in objs if not out[o.name]]
    if rest:
        a, b = points_at(rest, f0), points_at(rest, f1)
        for o in rest:
            pa, pb = a[o.name], b[o.name]
            out[o.name] = pa.shape != pb.shape or float(np.abs(pa - pb).mean()) > tol
    bpy.context.scene.frame_set(1)
    return out


def project(cam, points, res):
    """Image coordinates (x right, y down, in pixels) of world points through camera."""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    out = []
    for p in points:
        v = world_to_camera_view(sc, cam, Vector(p))
        out.append((v.x * res[0], (1.0 - v.y) * res[1], v.z))
    return out


def all_ids_with_animation():
    """Every ID (and embedded node tree) that has animation data, as (label, id) pairs."""
    pools = ("objects", "meshes", "materials", "node_groups", "worlds", "scenes", "cameras", "lights",
             "shape_keys", "textures", "curves", "images", "collections", "particles")
    out = []
    for attr in pools:
        for idb in getattr(bpy.data, attr, []):
            if getattr(idb, "animation_data", None) is not None:
                out.append(("%s %s" % (attr[:-1], idb.name), idb))
            nt = getattr(idb, "node_tree", None)
            if nt is not None and nt.animation_data is not None:
                out.append(("%s %s node tree" % (attr[:-1], idb.name), nt))
    return out


def all_node_trees():
    """Every node tree: materials', worlds', lights' and node groups', as (label, tree)."""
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
