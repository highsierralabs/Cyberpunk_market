"""The dev harness: one module alone on a neutral stage, through a preset camera.

  blender -b --factory-startup --python-exit-code 1 -P src/harness.py -- \
      --only <module|none> --view <name> --out <png> [--res 960x540] [--samples 32]
      [--atmos] [--frame N] [--cam "x,y,z;tx,ty,tz;lens"] [--massing] [--ghosts] [--save x.blend]
      [--extra-modules DIR]

Builds the stage (ground, dim moonlight, dark world; with `--only none` the pixel test wall
and the ghost buildings), then the module (and `atmos` with `--atmos`, which then supplies the
world and the night's light instead of the stage's), places a camera from
`core.layout.MODULE_VIEWS[view]` (or `--cam`), and renders a PNG. `--massing` adds the layout's
diagram (every stall, cooktop, seat, table, anchor, slot, span and still), to see where the
siblings' parts go; the `top` view turns it on by itself. `--ghosts` adds grey boxes of the
buildings. `node scripts/harness.mjs` runs this.

Adapted from Cyberpunk_building (MIT), src/harness.py, 2026-12-14.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy  # noqa: E402


def _args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {"only": "none", "view": None, "out": None, "res": "960x540", "samples": "32", "atmos": False,
           "frame": "1", "cam": None, "massing": False, "ghosts": False, "save": None, "extra": []}
    i = 0
    flags = {"--atmos": "atmos", "--massing": "massing", "--ghosts": "ghosts"}
    while i < len(argv):
        a = argv[i]
        if a in flags:
            opt[flags[a]] = True
            i += 1
        elif a == "--extra-modules":
            opt["extra"].append(os.path.abspath(argv[i + 1]))
            i += 2
        elif a.startswith("--") and a[2:] in opt:
            opt[a[2:]] = argv[i + 1]
            i += 2
        else:
            raise SystemExit("[harness] unknown argument %r" % a)
    if not opt["out"]:
        raise SystemExit("[harness] --out <png> is required")
    return opt


def main():
    opt = _args()
    from cpm.core import layout, render, runner, scene as cscene, stage
    for p in opt["extra"]:
        runner.add_module_path(p)
    t0 = time.time()
    sc = runner.fresh(bpy.context.scene)
    only = [] if opt["only"] in ("none", "") else [s for s in opt["only"].split(",") if s]
    atmos_present = opt["atmos"] and runner._import("atmos")[0] is not None
    if opt["atmos"] and not atmos_present:
        print("[harness] --atmos: atmos not present, using the stage's light")
    if atmos_present and "atmos" not in only:
        only = ["atmos"] + only
    alone = opt["only"] in ("none", "")
    stage.build(sc, ground=True, lights=not atmos_present, world=not atmos_present, test_wall=alone,
                ghosts=opt["ghosts"] or alone, massing=opt["massing"] or opt["view"] == "top")
    rec = runner.run(sc, only=only, options={"harness": True, "atmos": atmos_present})
    if opt["cam"]:
        loc, tgt, lens = opt["cam"].split(";")
        view = layout.View(tuple(float(v) for v in loc.split(",")), tuple(float(v) for v in tgt.split(",")),
                           float(lens))
        vname = "custom"
    else:
        vname = opt["view"] or (only[-1] if only else "hero")
        # a module view first, else a still's rough camera (orchestrator, 2026-12-14: AGENTS.md
        # promised the still names and the harness refused them)
        if vname in layout.MODULE_VIEWS:
            view = layout.MODULE_VIEWS[vname]
        elif vname in layout.STILLS:
            view = layout.STILLS[vname].view
        else:
            raise SystemExit("[harness] unknown view %r; the views are %s and the stills %s"
                             % (vname, ", ".join(layout.MODULE_VIEWS), ", ".join(layout.STILLS)))
    cam = render.camera_from_view("stage.camera", view, cscene.module_collection("stage", sc), sc)
    w, h = (int(v) for v in opt["res"].lower().split("x"))
    info = render.configure(sc, samples=int(opt["samples"]), resolution=(w, h))
    if opt["save"]:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt["save"]), compress=False)
    t1 = time.time()
    render.render_camera(cam, opt["out"], sc, frame=int(opt["frame"]))
    print("[harness] view=%s modules=%s res=%dx%d samples=%s frame=%s device=%s render=%.1f s total=%.1f s"
          % (vname, ",".join(rec["present"]) or "none", w, h, opt["samples"], opt["frame"], info["device"],
             time.time() - t1, time.time() - t0))
    print("[harness] wrote %s" % os.path.abspath(opt["out"]))


if __name__ == "__main__":
    main()
