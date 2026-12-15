"""Run the scene checks on a saved .blend, in a fresh Blender that does not allow scripts.

  blender -b --factory-startup -Y <file.blend> --python-exit-code 1 -P tests/checks/run_checks.py -- \
      --result out.json [--outdir DIR] [--ids a,b] [--module NAME|all] [--res 480x270] [--samples 16]
      [--root DIR]  (the source tree rebuild-from-source scans; default this repository)
      [--allow-missing 1|0]  (0: a skipped case fails: the gate without --allow-missing)

Loads every `tests/checks/checks_*.py` and every `tests/<module>/checks_*.py` (a module's
contributed checks), then runs the selected checks: state checks first, then picture
checks. `--module all` (the gate) runs every check; `--module X` (the per-task check) runs
the checks of scope "module" whose needs are all X, or whose partial modules include X, or that
need no module. A check whose modules are not present is skipped, saying which; with
`--allow-missing 0` a skip is a failure, and so is a part of a case that renders a still camera
to see a thing (`cpm_checks.seen_part`) when the camera or the thing is absent (with 1 it
qualifies the pass). A pass of a check with partial modules is qualified
by each one not present. Writes {"cases": [...], "device", "present", "missing"}
and exits 1 when a case fails.

Adapted from Cyberpunk_building (MIT), tests/checks/run_checks.py, 2026-12-14.
"""
import importlib.util
import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (os.path.join(ROOT, "src"), HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402
import cpm_checks  # noqa: E402
from cpm.core import scene as cscene  # noqa: E402


def _args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {"result": None, "outdir": os.path.join(ROOT, ".tmp", "checks"), "ids": None, "module": "all",
           "res": "480x270", "samples": "16", "root": ROOT, "allow-missing": "1"}
    i = 0
    while i < len(argv):
        k = argv[i][2:]
        if not argv[i].startswith("--") or k not in opt:
            raise SystemExit("[checks] unknown argument %r" % argv[i])
        opt[k] = argv[i + 1]
        i += 2
    return opt


def load_check_files():
    """Import tests/checks/checks_*.py and tests/<module>/checks_*.py; returns the files."""
    files = sorted(os.path.join(HERE, f) for f in os.listdir(HERE) if f.startswith("checks_") and f.endswith(".py"))
    for m in cscene.MODULES:
        d = os.path.join(ROOT, "tests", m)
        if os.path.isdir(d):
            files += sorted(os.path.join(d, f) for f in os.listdir(d) if f.startswith("checks_") and f.endswith(".py"))
    for f in files:
        name = "cpmcheck_" + os.path.relpath(f, ROOT).replace(os.sep, "_").replace("/", "_")[:-3]
        spec = importlib.util.spec_from_file_location(name, f)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return files


def select(module, ids):
    """The checks to run, state ones first."""
    chosen = []
    for c in cpm_checks.CHECKS.values():
        if ids and c.id not in ids:
            continue
        if module != "all":
            if c.scope != "module" or c.needs_any:
                continue
            if any(n != module for n in c.needs):
                continue
            if c.partial and not c.needs and module not in c.partial:
                continue
        chosen.append(c)
    chosen.sort(key=lambda c: (c.kind != "state",))
    return chosen


def main():
    opt = _args()
    files = load_check_files()
    w, h = (int(v) for v in opt["res"].lower().split("x"))
    env = cpm_checks.Env(os.path.abspath(opt["root"]), os.path.abspath(opt["outdir"]), (w, h), int(opt["samples"]))
    env.strict = opt["allow-missing"] == "0"
    os.makedirs(env.outdir, exist_ok=True)
    ids = set(opt["ids"].split(",")) if opt["ids"] else None
    chosen = select(opt["module"], ids)
    print("[checks] %d check files, %d checks chosen; modules present: %s" % (len(files), len(chosen),
                                                                             ", ".join(env.present) or "none"))
    cases = []
    any_fail = False
    for c in chosen:
        t0 = time.time()
        missing = [n for n in c.needs if n not in env.present]
        if missing:
            out = cpm_checks.skipped("needs %s: not present" % ", ".join(missing))
        elif c.needs_any and not env.present:
            out = cpm_checks.skipped("needs a module: none present")
        elif c.partial and not c.needs and not any(m in env.present for m in c.partial):
            out = cpm_checks.skipped("needs one of %s: none present" % ", ".join(c.partial))
        else:
            try:
                out = c.fn(env)
            except Exception:
                out = cpm_checks.failed("the check raised: " + traceback.format_exc(limit=3).strip().splitlines()[-1])
                print(traceback.format_exc(limit=5))
            if c.kind == "picture" and out.outcome == "pass":
                out.qualifications += env.env_qualifications
            if out.outcome == "pass":
                out.qualifications += ["%s not present: its part of the case not checked" % m
                                       for m in c.partial if m not in env.present]
        if out.outcome == "skip" and opt["allow-missing"] == "0":
            out = cpm_checks.failed("skipped, and the gate does not allow it: " + out.note)
        dt = time.time() - t0
        any_fail |= out.outcome == "fail"
        cases.append({"id": c.id, "req": c.req, "kind": c.kind, "outcome": out.outcome, "note": out.note,
                      "qualifications": out.qualifications, "seconds": round(dt, 2)})
        print("[checks] %-4s %-24s %s (%.1f s)" % (out.outcome.upper(), c.id, out.note, dt))
        for q in out.qualifications:
            if out.outcome == "pass":
                print("[checks]      qualified: %s" % q)
    res = {"cases": cases, "device": env.device or "not rendered", "present": env.present, "missing": env.missing}
    if opt["result"]:
        os.makedirs(os.path.dirname(os.path.abspath(opt["result"])), exist_ok=True)
        with open(opt["result"], "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
    for o in [o for o in bpy.data.objects if o.name.startswith("checks.")]:
        bpy.data.objects.remove(o)
    sys.exit(1 if any_fail else 0)


if __name__ == "__main__":
    main()
