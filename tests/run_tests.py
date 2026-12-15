"""The in-Blender unit test runner.

  blender -b --factory-startup --python-exit-code 1 -P tests/run_tests.py -- \
      [--module core] [--result out.json] [--extra-modules DIR]

Discovers `tests/<module>/test_*.py` (every module folder, or the one given), imports each
file, and runs its functions named `test_*` in the order they appear. Before each test the
scene is emptied (`core.scene.wipe`) and set up again, so every test starts in a fresh
scene. A test fails by raising (assert); it is skipped by raising `unittest.SkipTest`.
Writes {"cases": [{"id", "outcome", "note"}]} to --result and exits 1 on any failure.
`node scripts/test.mjs` runs this.

Adapted from Cyberpunk_building (MIT), tests/run_tests.py, 2026-12-14.
"""
import importlib.util
import inspect
import json
import os
import sys
import time
import traceback
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
TESTS = os.path.join(ROOT, "tests")
for p in (SRC,):
    if p not in sys.path:
        sys.path.insert(0, p)

NOT_MODULE_DIRS = {"checks", "__pycache__"}


def _args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {"module": None, "result": None, "extra": []}
    i = 0
    while i < len(argv):
        if argv[i] == "--module":
            opt["module"] = argv[i + 1]
        elif argv[i] == "--result":
            opt["result"] = argv[i + 1]
        elif argv[i] == "--extra-modules":
            opt["extra"].append(os.path.abspath(argv[i + 1]))
        else:
            raise SystemExit("[test] unknown argument %r" % argv[i])
        i += 2
    return opt


def discover(module=None):
    """[(module, path)] of every tests/<module>/test_*.py, sorted."""
    out = []
    dirs = [module] if module else sorted(d for d in os.listdir(TESTS)
                                          if os.path.isdir(os.path.join(TESTS, d)) and d not in NOT_MODULE_DIRS)
    for d in dirs:
        folder = os.path.join(TESTS, d)
        if not os.path.isdir(folder):
            continue
        for f in sorted(os.listdir(folder)):
            if f.startswith("test_") and f.endswith(".py"):
                out.append((d, os.path.join(folder, f)))
    return out


def _load(module, path):
    name = "cpmtest_%s_%s" % (module, os.path.splitext(os.path.basename(path))[0])
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _fresh():
    import bpy
    from cpm.core import scene as cscene
    cscene.wipe(bpy.context.scene)
    cscene.setup_scene(bpy.context.scene)


def main():
    opt = _args()
    from cpm.core import runner
    for p in opt["extra"]:
        runner.add_module_path(p)
    cases = []
    files = discover(opt["module"])
    if opt["module"] and not files:
        print("[test] no tests in tests/%s" % opt["module"])
    t_all = time.time()
    for module, path in files:
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        try:
            mod = _load(module, path)
        except Exception:
            cases.append({"id": "%s.%s.import" % (module, os.path.basename(path)[:-3]), "outcome": "fail",
                          "note": traceback.format_exc(limit=3)})
            print("[test] FAIL import %s" % rel)
            continue
        fns = [(n, f) for n, f in vars(mod).items() if n.startswith("test_") and callable(f)]
        fns.sort(key=lambda nf: inspect.getsourcelines(nf[1])[1])
        for n, f in fns:
            cid = "%s.%s.%s" % (module, os.path.basename(path)[:-3], n)
            _fresh()
            t0 = time.time()
            try:
                f()
                outcome, note = "pass", ""
            except unittest.SkipTest as ex:
                outcome, note = "skip", str(ex)
            except Exception:
                outcome, note = "fail", traceback.format_exc(limit=4)
            dt = time.time() - t0
            cases.append({"id": cid, "outcome": outcome, "note": note})
            print("[test] %-4s %s (%.2f s)%s" % (outcome.upper(), cid, dt, (" - " + note.strip().splitlines()[-1]) if note else ""))
    n_fail = sum(c["outcome"] == "fail" for c in cases)
    n_pass = sum(c["outcome"] == "pass" for c in cases)
    n_skip = sum(c["outcome"] == "skip" for c in cases)
    print("[test] %d passed, %d failed, %d skipped in %.1f s" % (n_pass, n_fail, n_skip, time.time() - t_all))
    if opt["result"]:
        os.makedirs(os.path.dirname(os.path.abspath(opt["result"])), exist_ok=True)
        with open(opt["result"], "w", encoding="utf-8") as fh:
            json.dump({"cases": cases}, fh, indent=1)
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
