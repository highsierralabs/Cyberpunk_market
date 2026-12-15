"""The gate's `moves-through-stills` (architecture.md §6, R8; T00 D14), on a built file:

  blender -b <built.blend> -Y --python-exit-code 1 -P showcase/check_moves.py -- --result <json> --root <repo>

The film's poses are made here exactly as the render driver makes them (showcase/moves.py on
this file's still cameras, tagged `cpm_shot`, else the layout's rough STILLS) and compared with
the stills: each of the first nine shots' still frame (its middle, frame 96 of 192) is its
still's pose, and the closing shot's last travelling frame and every frame after it (the 10 s
hold and the fade) are the hero's. Equal means location within 1 mm, rotation within 0.01
degree, lens and lens shift equal (1e-6). The timeline's shape is checked too (ten shots in
the layout's order, 192 frames each and 432 for the close, 24-frame dissolves, 1,944 film
frames). Exit 0 when all hold; {"note": ...} goes to --result.

Said in the note, not failed on: stills taken from the layout (no camera tagged yet), and a
showcase/timeline.json written for other poses than this file's (render it again).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {"result": None, "root": os.path.dirname(HERE)}
    for i, a in enumerate(argv):
        if a in ("--result", "--root"):
            opt[a[2:]] = argv[i + 1]
    return opt


OPT = _args()
for p in (os.path.join(OPT["root"], "src"), HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402

import moves  # noqa: E402
from cpm.core import layout  # noqa: E402

LOC_TOL = 0.001
ROT_TOL_DEG = 0.01
LENS_TOL = 1e-6


def differs(pose, still):
    """What differs between a pose and a still's pose beyond the tolerances, or ''."""
    out = []
    d = (pose.loc - still.loc).length
    if d > LOC_TOL:
        out.append("location %.4f m off" % d)
    a = moves.angle_deg(pose.rot, still.rot)
    if a > ROT_TOL_DEG:
        out.append("rotation %.4f deg off" % a)
    if abs(pose.lens - still.lens) > LENS_TOL:
        out.append("lens %.4f against %.4f mm" % (pose.lens, still.lens))
    if max(abs(pose.shift[0] - still.shift[0]), abs(pose.shift[1] - still.shift[1])) > LENS_TOL:
        out.append("shift %s against %s" % (pose.shift, still.shift))
    return ", ".join(out)


def main():
    st = moves.stills(bpy)
    shots = moves.shots(st)
    plan = moves.timeline(shots)
    fails, lines, quals = [], [], []
    names = [m.name for m in shots]
    if names != list(layout.STILL_ORDER):
        fails.append("shots %s, not the layout's order %s" % (names, list(layout.STILL_ORDER)))
    for m, start in plan:
        want = moves.CLOSE if m.name == "hero" else moves.SHOT
        if m.frames != want:
            fails.append("%s: %d frames, not %d" % (m.name, m.frames, want))
    total = moves.film_frames(shots)
    if total != 1944 or moves.DISSOLVE != 24:
        fails.append("the film is %d frames with %d-frame dissolves, not 1944 with 24" % (total, moves.DISSOLVE))
    worst_loc = worst_rot = 0.0
    for m, start in plan:
        s = m.still.pose
        if m.name != "hero":
            if m.meets != m.frames // 2:
                fails.append("%s meets its still at frame %d, not its middle %d" % (m.name, m.meets, m.frames // 2))
            frames = [m.meets]
        else:
            frames = list(range(moves.ARRIVE, m.frames))
            held = m.frames - moves.FADE - (moves.ARRIVE + 1)
            if held < 240:
                fails.append("hero held %d frames after its arrival before the fade, not 240" % held)
        bad = []
        for i in frames:
            p = m.pose(i)
            worst_loc = max(worst_loc, (p.loc - s.loc).length)
            worst_rot = max(worst_rot, moves.angle_deg(p.rot, s.rot))
            why = differs(p, s)
            if why:
                bad.append("frame %d (timeline %d): %s" % (i, start + i, why))
        src = m.still.source
        if src == "layout":
            quals.append(m.name)
        if bad:
            fails.append("%s does not pass through its still (%s): %s%s" % (
                m.name, src, "; ".join(bad[:3]), " and %d more" % (len(bad) - 3) if len(bad) > 3 else ""))
        lines.append("%s %s at timeline %d%s" % (m.name, "ok" if not bad else "OFF", start + m.meets,
                                                 " to %d" % (start + m.frames - 1) if m.name == "hero" else ""))
    # The timeline written by the last render, read against these poses (said, not failed).
    stale = ""
    tl_file = os.path.join(OPT["root"], "showcase", "timeline.json")
    if os.path.exists(tl_file):
        with open(tl_file, encoding="utf-8") as fh:
            tl = json.load(fh)
        by = {s["name"]: s for s in tl.get("shots", [])}
        off = []
        for m, start in plan:
            t = by.get(m.name)
            if not t or len(t.get("camera", [])) != m.frames:
                off.append("%s missing" % m.name)
                continue
            d = max(abs(a - b) for a, b in zip(t["camera"][m.meets], m.pose(m.meets).loc))
            if d > 0.002:
                off.append("%s %.3f m" % (m.name, d))
        if off:
            stale = "; showcase/timeline.json was written for other poses (%s): render it again" % ", ".join(off[:4])
    else:
        stale = "; no showcase/timeline.json yet"
    for l in lines:
        print("[moves] " + l)
    if fails:
        note = "FAIL: " + " | ".join(fails)
    else:
        note = ("10 shots pass through their stills (worst %.2g m, %.2g deg; the hero %d frames from its arrival)"
                % (worst_loc, worst_rot, moves.CLOSE - moves.ARRIVE))
    if quals:
        note += "; qualified: %d stills from the layout's rough places, no camera tagged cpm_shot (%s)" % (
            len(quals), ", ".join(quals))
    note += stale
    print("[moves] " + note)
    if OPT["result"]:
        with open(OPT["result"], "w", newline="\n", encoding="utf-8") as fh:
            json.dump({"note": note, "fails": fails, "layout_stills": quals}, fh, indent=1)
    if fails:
        sys.exit(1)


main()
