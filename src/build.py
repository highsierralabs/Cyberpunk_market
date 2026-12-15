"""Build the scene headless and save it.

  blender -b --factory-startup --python-exit-code 1 -P src/build.py -- \
      [--out build/cyberpunk_market.blend] [--only a,b] [--skip a,b] [--extra-modules DIR]

Prints one line per module ("[build] food: 412 objects, 0.8 s" or "[build] food: not
present"), the totals, and the saved path. `--extra-modules DIR` adds a directory where
`cpm.<module>` may also be found (test-only toy modules; never used by the gate's build).
`node scripts/build.mjs` runs this.

Adapted from Cyberpunk_building (MIT), src/build.py, 2026-12-14.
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
    opt = {"out": os.path.join(os.path.dirname(HERE), "build", "cyberpunk_market.blend"),
           "only": None, "skip": [], "extra": []}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--out":
            opt["out"] = argv[i + 1]
            i += 2
        elif a == "--only":
            opt["only"] = [] if argv[i + 1] == "none" else [s for s in argv[i + 1].split(",") if s]
            i += 2
        elif a == "--skip":
            opt["skip"] = [s for s in argv[i + 1].split(",") if s]
            i += 2
        elif a == "--extra-modules":
            opt["extra"].append(os.path.abspath(argv[i + 1]))
            i += 2
        else:
            raise SystemExit("[build] unknown argument %r" % a)
    return opt


def _forget_home_folder():
    """Factory startup points the Shading workspace's file browser at the user's Documents
    folder, and a saved file carries that path (the account name in it). Point every file
    browser at the file's own folder instead. The field is a fixed buffer saved whole: a
    short string leaves the old path's tail behind its terminator, so it is overwritten
    with a long neutral one first. Returns how many were changed."""
    n = 0
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params is not None:
                    space.params.directory = b"//" + b"_" * 254
                    space.params.directory = b"//"
                    n += 1
    return n


def main():
    opt = _args()
    from cpm.core import runner
    for p in opt["extra"]:
        runner.add_module_path(p)
        print("[build] extra module path: %s" % os.path.basename(p))
    print("[build] Blender %s" % bpy.app.version_string)
    t0 = time.time()
    sc = runner.fresh(bpy.context.scene)
    rec = runner.run(sc, only=opt["only"], skip=opt["skip"], factory_startup="--factory-startup" in sys.argv)
    out = os.path.abspath(opt["out"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    print("[build] file browsers pointed at the file's folder: %d" % _forget_home_folder())
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=False, relative_remap=True)
    try:
        shown = os.path.relpath(out, os.path.dirname(HERE))
    except ValueError:  # on another Windows drive there is no relative path
        shown = out
    print("[build] saved %s (%.1f MB) in %.1f s" % (shown, os.path.getsize(out) / 1e6, time.time() - t0))
    print("[build] modules not present: %s" % (", ".join(rec["missing"]) or "none"))


if __name__ == "__main__":
    main()
