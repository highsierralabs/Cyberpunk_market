"""The showcase film's render driver (T10): poses one camera per frame through each still and
renders the timeline's frames from a built `.blend`, which it never saves.

  blender -b --factory-startup <built.blend> --python-exit-code 1 -P showcase/render_showcase.py --
      [--out DIR] [--res WxH] [--samples N] [--shots a,b] [--every N] [--full a,b]
      [--skip-existing] [--timeline FILE|none] [--timeline-only] [--check] [--contact DIR]

  --out DIR        frames as DIR/<shot>/frame_NNNN.png, NNNN the timeline frame (default
                   renders/film); DIR/render.json records what was rendered with what
  --every N        every Nth frame of each shot (always its first, its still's frame and its
                   last), for a quick look; --full a,b names shots rendered at every frame anyway
  --timeline FILE  where the timeline goes (default showcase/timeline.json; `none`: not written):
                   fps, dissolve, res, and each shot's start, frames, note, still and camera
                   position on every frame (architecture.md §4); written on every run
  --timeline-only  write the timeline and stop
  --check          render nothing: each still's source, each shot's travel, lens and clip
                   ranges, and anything within 0.5 m of the camera on any frame checked
  --contact DIR    render each shot's first, still and last frames as DIR/<shot>_<k>.png (the
                   closing shot also its last opening frame and its arrival)

The poses come from showcase/moves.py (the still cameras read from this file every run, tagged
`cpm_shot`, else the layout's rough STILLS, said in the output). The scene frame is the
timeline frame, so two shots overlapping in a dissolve render the same moment of the rain,
steam and holograms. Only the resolution, samples, the camera and the output format are
changed in memory; the file is not saved.

Adapted from Cyberpunk_building (MIT), showcase/render_showcase.py, 2026-12-14.
"""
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


def write_timeline(path, plan, st, res, blend):
    total = moves.film_frames([m for m, _ in plan])
    shots = []
    for m, start in plan:
        s = {"name": m.name, "start": start, "frames": m.frames, "note": m.note, "kind": m.kind, "params": m.params,
             "meets": m.meets, "still": {"source": m.still.source, "pivot": round(m.still.pivot, 3), **m.still.pose.as_dict()},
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
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="\n", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
        fh.write("\n")
    print("[showcase] timeline: %d shots, %d film frames (%.2f s), %d rendered -> %s" % (
        len(shots), total, total / moves.FPS, doc["rendered_frames"], rel(path)))


def check(sc, cam, plan):
    dg = bpy.context.evaluated_depsgraph_get()
    dirs = [Vector(d).normalized() for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1),
                                              (1, 1, 1), (1, 1, -1), (1, -1, 1), (1, -1, -1), (-1, 1, 1),
                                              (-1, 1, -1), (-1, -1, 1), (-1, -1, -1))]
    for m, start in plan:
        idx = list(range(0, m.frames, CHECK_STEP)) + [m.meets, m.frames - 1]
        if m.name == "hero":
            idx += list(range(moves.CLOSE_LEAD - 1, moves.ARRIVE + 1))
        clips, lenses, near = [], [], {}
        for i in sorted(set(idx)):
            pose = m.pose(i)
            clips.append(pose.clip)
            lenses.append(pose.lens)
            for d in dirs:
                hit, loc, _n, _k, obj, _mx = sc.ray_cast(dg, pose.loc, d, distance=NEAR)
                if hit and obj is not None and not obj.name.startswith(IGNORE_NEAR):
                    dist = (loc - pose.loc).length
                    if dist < near.get(obj.name, (9.0, 0))[0]:
                        near[obj.name] = (dist, start + i)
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
    if opt["timeline"] and opt["timeline"].lower() != "none":
        write_timeline(opt["timeline"], plan_all, st, (w, h), blend)
    if opt["timeline_only"]:
        return
    want = [n for n in (opt["shots"] or "").split(",") if n] or [m.name for m in all_moves]
    bad = [n for n in want if n not in [m.name for m in all_moves]]
    if bad:
        raise SystemExit("[showcase] no shot %s (shots: %s)" % (", ".join(bad), ", ".join(m.name for m in all_moves)))
    plan = [(m, s) for m, s in plan_all if m.name in want]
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
                sc.frame_set(start + i)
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
                sc.frame_set(f)
                apply(cam, m.pose(i))
                t0 = time.time()
                render_png(sc, path)
                n += 1
                k_shot += 1
                print("[showcase] frame %s %d %dx%d samples=%s clip=%.2f seconds=%.1f" % (
                    m.name, f, w, h, opt["samples"], cam.data.clip_start, time.time() - t0), flush=True)
            record["shots"][m.name] = {"res": [w, h], "samples": int(opt["samples"]), "every": 1 if m.name in full else every,
                                       "frames": len(idx), "rendered_now": k_shot, "still": m.still.source,
                                       "blend": rel(blend), "seconds": round(time.time() - t_shot, 1),
                                       "when": time.strftime("%Y-%m-%d %H:%M:%S")}
            with open(record_file, "w", newline="\n", encoding="utf-8") as fh:
                json.dump(record, fh, indent=1)
                fh.write("\n")
    dt = time.time() - t_all
    print("[showcase] rendered %d pictures in %.1f s (%.2f s each)" % (n, dt, dt / max(1, n)))


if __name__ == "__main__":
    main()
