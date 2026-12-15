"""The showcase film's render driver (T10): poses one camera per frame through each still and
renders the timeline's frames from a built `.blend`, which it never saves.

  blender -b --factory-startup <built.blend> --python-exit-code 1 -P showcase/render_showcase.py --
      [--out DIR] [--res WxH] [--samples N] [--shots a,b] [--every N] [--full a,b]
      [--skip-existing] [--timeline FILE|none] [--timeline-only] [--check] [--contact DIR]

  --out DIR        frames as DIR/<shot>/frame_NNNN.png, NNNN the timeline frame (default
                   renders/film); DIR/render.json records what was rendered with what: for
                   each shot its size, samples, --every, the .blend's path, size and
                   modification time, and the timeline text's SHA-1 (written fresh for each
                   shot rendered)
  --skip-existing  keep the frames already there; refused, before anything is written, when a
                   shot folder holding frames has a record that differs from this run in size,
                   samples, .blend or timeline (RUN_KEYS), or has none
  --every N        every Nth frame of each shot (always its first, its still's frame and its
                   last), for a quick look; --full a,b names shots rendered at every frame anyway
  --timeline FILE  where the timeline goes (default showcase/timeline.json; `none`: not written):
                   fps, dissolve, res, and each shot's start, frames, note, still and camera
                   position on every frame (architecture.md §4); written on every run
  --timeline-only  write the timeline and stop
  --check          render nothing: each still's source, each shot's travel, lens and clip
                   ranges, and any surface within 0.5 m of the camera on any frame checked
                   (every 6th, and every frame of the pull-back; exact distances, each at its
                   own scene frame)
  --contact DIR    render each shot's first, still and last frames as DIR/<shot>_<k>.png (the
                   closing shot also its last opening frame and its arrival)

The poses come from showcase/moves.py (the still cameras read from this file every run, tagged
`cpm_shot`, else the layout's rough STILLS, said in the output). The scene frame is the
timeline frame plus the shot's `moves.SCENE_OFFSET` (0 for all but the mouth since M3, whose
traffic is shown at a clearer moment of its loop). Only the resolution, samples, the camera and the output format are
changed in memory; the file is not saved.

Adapted from Cyberpunk_building (MIT), showcase/render_showcase.py, 2026-12-14.
"""
import hashlib
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (os.path.join(ROOT, "src"), HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import moves  # noqa: E402

NEAR = 0.5
"""--check reports geometry nearer the camera than this (metres)."""
CHECK_STEP = 6
IGNORE_NEAR = ("atmos.",)
"""Objects --check does not count as near: the atmosphere's rain, fog volume, steam and sky."""


def rel(path):
    a = os.path.abspath(path)
    r = os.path.relpath(a, ROOT) if os.path.splitdrive(a)[0].lower() == os.path.splitdrive(ROOT)[0].lower() else a
    return os.path.basename(a) if r.startswith("..") or os.path.isabs(r) else r.replace(os.sep, "/")


def _args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {"out": os.path.join(ROOT, "renders", "film"), "res": "1920x1080", "samples": "32", "shots": None,
           "every": "1", "full": "", "timeline": os.path.join(ROOT, "showcase", "timeline.json"), "contact": None}
    flags = {"--check": False, "--skip-existing": False, "--timeline-only": False}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in flags:
            flags[a] = True
            i += 1
        elif a.startswith("--") and a[2:] in opt:
            opt[a[2:]] = argv[i + 1]
            i += 2
        else:
            raise SystemExit("[showcase] unknown argument %r" % a)
    opt.update({k[2:].replace("-", "_"): v for k, v in flags.items()})
    return opt


def make_camera(sc):
    data = bpy.data.cameras.new("showcase.cam")
    cam = bpy.data.objects.new("showcase.cam", data)
    sc.collection.objects.link(cam)
    cam.rotation_mode = "QUATERNION"
    sc.camera = cam
    return cam


def fit_camera(cam, still):
    """The still camera's own settings on the film camera (sensor, clip end, depth of field)."""
    cd, x = cam.data, still.extra
    cd.type = x.get("type", "PERSP")
    cd.sensor_width = x.get("sensor_width", 36.0)
    if "sensor_height" in x:
        cd.sensor_height = x["sensor_height"]
    cd.sensor_fit = x.get("sensor_fit", "AUTO")
    cd.clip_end = x.get("clip_end", 400.0)
    cd.dof.use_dof = bool(x.get("use_dof", False))
    if cd.dof.use_dof:
        cd.dof.aperture_fstop = x.get("aperture_fstop", 2.8)
        cd.dof.focus_object = x.get("focus_object")


def apply(cam, pose):
    cam.location = pose.loc
    cam.rotation_quaternion = pose.rot
    cd = cam.data
    cd.lens = pose.lens
    cd.shift_x, cd.shift_y = pose.shift
    cd.clip_start = pose.clip
    if pose.focus is not None:
        cd.dof.focus_distance = pose.focus


def timeline_text(plan, st, res, blend):
    """The timeline file's text (as write_timeline writes it) and the document."""
    total = moves.film_frames([m for m, _ in plan])
    shots = []
    for m, start in plan:
        s = {"name": m.name, "start": start, "frames": m.frames, "note": m.note, "kind": m.kind, "params": m.params,
             "meets": m.meets, "scene_offset": m.scene_offset, "still": {"source": m.still.source, "pivot": round(m.still.pivot, 3), **m.still.pose.as_dict()},
             "camera": [[round(v, 4) for v in m.pose(i).loc] for i in range(m.frames)]}
        if m.name == "hero":
            s["arrive"] = start + moves.ARRIVE
            s["hold"] = [start + moves.ARRIVE + 1, start + moves.ARRIVE + moves.HOLD]
            s["fade"] = [start + m.frames - moves.FADE, start + m.frames - 1]
        shots.append(s)
    doc = {"fps": moves.FPS, "dissolve": moves.DISSOLVE, "res": list(res), "film_frames": total,
           "rendered_frames": sum(m.frames for m, _ in plan), "seconds": round(total / moves.FPS, 4),
           "written_by": "showcase/render_showcase.py", "blend": rel(blend),
           "stills": {k: v.source for k, v in st.items()}, "shots": shots}
    return json.dumps(doc, indent=1) + "\n", doc


def write_timeline(path, text, doc):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="\n", encoding="utf-8") as fh:
        fh.write(text)
    print("[showcase] timeline: %d shots, %d film frames (%.2f s), %d rendered -> %s" % (
        len(doc["shots"]), doc["film_frames"], doc["film_frames"] / moves.FPS, doc["rendered_frames"], rel(path)))


RUN_KEYS = ("res", "samples", "blend", "blend_bytes", "blend_mtime_ns", "timeline_sha1")
"""What a shot's render record must share with a run that keeps its frames (--skip-existing):
the size, the samples, the .blend (its path as `rel` gives it, its size and modification
time) and the SHA-1 of the timeline text (review round 1, finding 4)."""


def run_settings(w, h, samples, blend, tl_sha1):
    stt = os.stat(blend)
    return {"res": [w, h], "samples": int(samples), "blend": rel(blend), "blend_bytes": stt.st_size,
            "blend_mtime_ns": stt.st_mtime_ns, "timeline_sha1": tl_sha1}


def refuse_resume(out, plan, now):
    """--skip-existing keeps a folder's frames only if its record says they were made as this
    run makes them: else old frames (a preview's 8 samples, an earlier .blend or camera move)
    would be relabelled as this run's. Every shot of the plan whose folder holds a frame is
    compared; any difference stops the run (SystemExit) before anything is written."""
    record_file = os.path.join(out, "render.json")
    record = {}
    if os.path.exists(record_file):
        with open(record_file, encoding="utf-8") as fh:
            record = json.load(fh)
    refuse = []
    for m, start in plan:
        d = os.path.join(out, m.name)
        have = [f for f in (os.listdir(d) if os.path.isdir(d) else [])
                if f.startswith("frame_") and f.endswith(".png") and os.path.getsize(os.path.join(d, f)) > 0]
        diffs = record_differs(record.get("shots", {}).get(m.name), now) if have else []
        if diffs:
            refuse.append("%s (%d frames there: %s)" % (m.name, len(have), "; ".join(diffs)))
    if refuse:
        raise SystemExit("[showcase] --skip-existing refused: frames in %s were rendered otherwise than this run "
                         "would render them: %s. Render into an empty folder, or without --skip-existing"
                         % (rel(out), ", ".join(refuse)))


def record_differs(rec, now):
    """How a shot's render record differs from this run's settings ([] when it does not)."""
    if rec is None:
        return ["no render record for its frames"]
    out = []
    for k in RUN_KEYS:
        if k not in rec:
            out.append("the record has no %s" % k)
        elif rec[k] != now[k]:
            out.append("%s %s there, %s now" % (k, rec[k], now[k]))
    return out


GEOM_TYPES = {"MESH", "CURVE", "FONT", "SURFACE", "META"}


def _animated(o):
    """Whether an object or any of its parents carries an action (it may move)."""
    while o is not None:
        ad = o.animation_data
        if ad is not None and ad.action is not None:
            return True
        o = o.parent
    return False


def _sphere(ob, mw):
    """World bounding sphere (centre, radius) of an evaluated object under matrix mw."""
    bb = [Vector(c) for c in ob.bound_box]
    c = sum(bb, Vector()) / 8.0
    r = max((v - c).length for v in bb) * max(mw.to_scale())
    return mw @ c, r


class Near:
    """Exact nearest surfaces to a camera, from BVH trees queried in each object's own space.
    Candidates per shot: every object or instance whose bounding sphere comes within NEAR + 1 m
    of the shot's path at its first frame, and every animated object (people, vehicles), whose
    place is read again at each sampled frame. A real object's tree is built once from its
    evaluated geometry; an instance's (Geometry Nodes bins, parts) from its mesh when the shot's
    candidates are gathered, with its matrix then (instances here do not move)."""

    def __init__(self):
        self.trees = {}

    def tree(self, ob, dg):
        from mathutils.bvhtree import BVHTree
        if ob.name not in self.trees:
            try:
                self.trees[ob.name] = BVHTree.FromObject(ob.evaluated_get(dg), dg)
            except Exception:  # an object with no surface
                self.trees[ob.name] = None
        return self.trees[ob.name]

    def candidates(self, dg, lo, hi, margin):
        """[('real', original object, animated) | ('inst', tree, matrix, name)] near the box."""
        from mathutils.bvhtree import BVHTree
        out, inst_trees = [], {}
        for inst in dg.object_instances:
            ob = inst.object
            if ob.type not in GEOM_TYPES or ob.name.startswith(IGNORE_NEAR):
                continue
            if inst.is_instance and inst.parent is not None and inst.parent.name.startswith(IGNORE_NEAR):
                continue
            mw = inst.matrix_world.copy()
            moving = (not inst.is_instance) and _animated(ob.original)
            c, r = _sphere(ob, mw)
            q = Vector([min(max(c[k], lo[k]), hi[k]) for k in range(3)])
            if not moving and (q - c).length - r > margin:
                continue
            if not inst.is_instance:
                out.append(("real", ob.original, moving))
                continue
            me = ob.data if ob.type == "MESH" else None
            if me is None or not len(me.polygons):
                continue
            key = me.as_pointer()
            if key not in inst_trees:
                inst_trees[key] = BVHTree.FromPolygons([v.co.copy() for v in me.vertices],
                                                       [tuple(p.vertices) for p in me.polygons])
            name = "%s (instance of %s)" % (inst.parent.name if inst.parent else "?", ob.name)
            out.append(("inst", inst_trees[key], mw, name))
        return out

    def nearest(self, dg, cands, p):
        """{name: distance} of every surface within NEAR of p."""
        out = {}
        for c in cands:
            if c[0] == "real":
                ob = c[1].evaluated_get(dg)
                m = ob.matrix_world
                if c[2]:
                    cen, r = _sphere(ob, m)
                    if (cen - p).length - r > NEAR:
                        continue
                t, name = self.tree(c[1], dg), c[1].name
            else:
                t, m, name = c[1], c[2], c[3]
            if t is None:
                continue
            hit = t.find_nearest(m.inverted() @ p, NEAR * 4.0)
            if hit[0] is None:
                continue
            d = (m @ hit[0] - p).length
            if d < NEAR and d < out.get(name, 9.0):
                out[name] = d
        return out


def check(sc, cam, plan):
    """Each sampled pose at its own scene frame (people, vehicles and loops where they are
    then): the exact nearest surface within NEAR (BVH trees of the geometry near the shot's
    path), instances included, the atmosphere's rain, fog, steam and sky left out. M2 cast 14
    rays at frame 1; rays here cost about 5 ms each through `scene.ray_cast`."""
    finder = Near()
    for m, start in plan:
        idx = list(range(0, m.frames, CHECK_STEP)) + [m.meets, m.frames - 1]
        if m.name == "hero":
            idx += list(range(moves.CLOSE_LEAD - 1, moves.ARRIVE + 1))
        clips, lenses, near = [], [], {}
        locs = [m.pose(i).loc for i in range(m.frames)]
        lo = Vector([min(v[k] for v in locs) for k in range(3)])
        hi = Vector([max(v[k] for v in locs) for k in range(3)])
        sc.frame_set(m.scene_frame(start))
        cands = finder.candidates(bpy.context.evaluated_depsgraph_get(), lo, hi, NEAR + 1.0)
        for i in sorted(set(idx)):
            pose = m.pose(i)
            clips.append(pose.clip)
            lenses.append(pose.lens)
            sc.frame_set(m.scene_frame(start + i))
            dg = bpy.context.evaluated_depsgraph_get()
            for name, dist in finder.nearest(dg, cands, pose.loc).items():
                if dist < near.get(name, (9.0, 0))[0]:
                    near[name] = (dist, start + i)
        a, b = m.pose(0), m.pose(m.frames - 1)
        travel = max((m.pose(i).loc - a.loc).length for i in range(m.frames))
        turn = max(moves.angle_deg(m.pose(i).rot, a.rot) for i in range(m.frames))
        print("[showcase] check %-11s frames %4d-%4d  %s  from %s to %s (travel %.2f m, turn %.1f deg)  lens %.1f..%.1f  clip %.2f..%.2f" % (
            m.name, start, start + m.frames - 1, m.still.source, tuple(round(v, 2) for v in a.loc),
            tuple(round(v, 2) for v in b.loc), travel, turn, min(lenses), max(lenses), min(clips), max(clips)))
        print("[showcase]       near (< %.1f m): %s" % (NEAR, ", ".join(
            "%s %.2f m at %d" % (k, v[0], v[1]) for k, v in sorted(near.items(), key=lambda kv: kv[1][0])) or "none"))


def render_png(sc, path):
    s = sc.render.image_settings
    s.file_format = "PNG"
    s.color_mode = "RGB"
    s.color_depth = "8"
    s.compression = 15
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def frames_for(m, every, full):
    if every <= 1 or m.name in full:
        return list(range(m.frames))
    keep = {0, m.meets, m.frames - 1}
    if m.name == "hero":
        keep.add(moves.CLOSE_LEAD - 1)
    return sorted(set(range(0, m.frames, every)) | keep)


def main():
    opt = _args()
    sc = bpy.context.scene
    blend = bpy.data.filepath
    st = moves.stills(bpy)
    for name, s in st.items():
        print("[showcase] still %-11s from %s (pivot %.1f m)" % (name, s.source, s.pivot))
    all_moves = moves.shots(st)
    plan_all = moves.timeline(all_moves)
    w, h = (int(v) for v in opt["res"].lower().split("x"))
    tl_text, tl_doc = timeline_text(plan_all, st, (w, h), blend)
    tl_sha1 = hashlib.sha1(tl_text.encode("utf-8")).hexdigest()
    want = [n for n in (opt["shots"] or "").split(",") if n] or [m.name for m in all_moves]
    plan = [(m, s) for m, s in plan_all if m.name in want]
    if opt["skip_existing"] and not (opt["timeline_only"] or opt["check"] or opt["contact"]):
        # Before anything is written (the timeline included).
        refuse_resume(os.path.abspath(opt["out"]), plan, run_settings(w, h, opt["samples"], blend, tl_sha1))
    if opt["timeline"] and opt["timeline"].lower() != "none":
        write_timeline(opt["timeline"], tl_text, tl_doc)
    if opt["timeline_only"]:
        return
    bad = [n for n in want if n not in [m.name for m in all_moves]]
    if bad:
        raise SystemExit("[showcase] no shot %s (shots: %s)" % (", ".join(bad), ", ".join(m.name for m in all_moves)))
    cam = make_camera(sc)
    if opt["check"]:
        check(sc, cam, plan)
        return
    from cpm.core import render
    info = render.use_gpu(sc)
    print("[showcase] device %s%s" % (info.get("device"), " (fallback: %s)" % info.get("reason") if info.get("fallback") else ""))
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    sc.cycles.samples = int(opt["samples"])
    r.use_persistent_data = True
    t_all, n = time.time(), 0
    if opt["contact"]:
        out = os.path.abspath(opt["contact"])
        os.makedirs(out, exist_ok=True)
        for m, start in plan:
            fit_camera(cam, m.still)
            idx = [0, m.meets, m.frames - 1] if m.name != "hero" else [0, moves.CLOSE_LEAD - 1, 24 + moves.PULL // 2, moves.ARRIVE, m.frames - 1]
            for k, i in enumerate(idx):
                sc.frame_set(m.scene_frame(start + i))
                apply(cam, m.pose(i))
                t0 = time.time()
                render_png(sc, os.path.join(out, "%s_%d.png" % (m.name, k)))
                n += 1
                print("[showcase] contact %s frame %d (shot frame %d) %.1f s" % (m.name, start + i, i, time.time() - t0), flush=True)
    else:
        out = os.path.abspath(opt["out"])
        every = max(1, int(opt["every"]))
        full = {s for s in opt["full"].split(",") if s}
        record_file = os.path.join(out, "render.json")
        record = {"shots": {}}
        if os.path.exists(record_file):
            with open(record_file, encoding="utf-8") as fh:
                record = json.load(fh)
        now = run_settings(w, h, opt["samples"], blend, tl_sha1)
        for m, start in plan:
            d = os.path.join(out, m.name)
            os.makedirs(d, exist_ok=True)
            fit_camera(cam, m.still)
            idx = frames_for(m, every, full)
            t_shot, k_shot = time.time(), 0
            for i in idx:
                f = start + i
                path = os.path.join(d, "frame_%04d.png" % f)
                if opt["skip_existing"] and os.path.exists(path) and os.path.getsize(path) > 0:
                    continue
                sc.frame_set(m.scene_frame(f))
                apply(cam, m.pose(i))
                t0 = time.time()
                render_png(sc, path)
                n += 1
                k_shot += 1
                print("[showcase] frame %s %d %dx%d samples=%s clip=%.2f seconds=%.1f" % (
                    m.name, f, w, h, opt["samples"], cam.data.clip_start, time.time() - t0), flush=True)
            # A fresh record for the shot (replacing the old one whole); with --skip-existing the
            # old one matched `now` above.
            record["shots"][m.name] = {**now, "every": 1 if m.name in full else every,
                                       "frames": len(idx), "rendered_now": k_shot, "still": m.still.source,
                                       "scene_offset": m.scene_offset,
                                       "seconds": round(time.time() - t_shot, 1),
                                       "when": time.strftime("%Y-%m-%d %H:%M:%S")}
            with open(record_file, "w", newline="\n", encoding="utf-8") as fh:
                json.dump(record, fh, indent=1)
                fh.write("\n")
    dt = time.time() - t_all
    print("[showcase] rendered %d pictures in %.1f s (%.2f s each)" % (n, dt, dt / max(1, n)))


if __name__ == "__main__":
    main()
