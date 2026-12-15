"""The build loop shared by `src/build.py` and `src/harness.py`.

`run(scene, only, skip)` imports `cpm.<module>` for each name of `scene.MODULES` in order,
gives it a `Ctx` and calls its `build(ctx)`; a module that does not import (no package on
disk) is reported as not present and the build goes on. Then every image is packed and the
build's record is stored on the scene as `scene["cpm_build"]` (JSON) for the checks.

Adapted from Cyberpunk_building (MIT), src/cpb/core/runner.py, 2026-12-14.
"""
import importlib
import json
import sys
import time

import bpy

from . import render, scene as cscene

RECORD_VERSION = 1


def add_module_path(path):
    """Let `cpm.<module>` also be found in directory path (test-only toy modules)."""
    import cpm
    if path not in cpm.__path__:
        cpm.__path__.append(path)


def _import(name):
    full = "cpm." + name
    try:
        return importlib.import_module(full), None
    except ModuleNotFoundError as ex:
        if ex.name in (full,):
            return None, "not present"
        raise


def pack_images():
    """Pack every image that is not yet packed (generated or from a file). A generated
    image whose pixels were never written does not pack in Blender (observed); its pixels
    are touched first so it does. Returns how many were packed."""
    n = 0
    for im in bpy.data.images:
        if im.type in {"RENDER_RESULT", "COMPOSITING"}:
            continue
        if im.packed_file is None:
            if im.source == "GENERATED" and len(im.pixels):
                im.pixels[0] = im.pixels[0]
                im.update()
            im.pack()
            n += 1 if im.packed_file is not None else 0
    return n


def run(sc=None, only=None, skip=None, options=None, log=print, factory_startup=False):
    """Build the modules into the scene (which the caller has emptied and set up).

    only / skip: lists of module names (None for all / none). Returns the record (also
    stored in scene["cpm_build"]): present, missing, skipped, per-module object counts and
    seconds, total objects and seconds.
    """
    sc = sc or bpy.context.scene
    only = None if only is None else list(only)
    skip = list(skip or [])
    unknown = [m for m in (only or []) + skip if m not in cscene.MODULES and m != "none"]
    if unknown:
        raise ValueError("unknown module(s): %s; the registry is %s" % (", ".join(unknown), ", ".join(cscene.MODULES)))
    rec = {"version": RECORD_VERSION, "present": [], "missing": [], "skipped": [], "modules": {},
           "factory_startup": bool(factory_startup), "blender": bpy.app.version_string,
           "only": only, "skip": skip}
    t_all = time.time()
    for name in cscene.MODULES:
        if (only is not None and name not in only) or name in skip:
            rec["skipped"].append(name)
            continue
        mod, why = _import(name)
        if mod is None:
            rec["missing"].append(name)
            log("[build] %s: %s" % (name, why))
            continue
        if not hasattr(mod, "build"):
            raise AttributeError("cpm.%s has no build(ctx)" % name)
        ctx = cscene.make_ctx(name, sc, options=options)
        t0 = time.time()
        mod.build(ctx)
        dt = time.time() - t0
        n = len(ctx.collection.all_objects)
        rec["present"].append(name)
        rec["modules"][name] = {"objects": n, "seconds": round(dt, 3)}
        log("[build] %s: %d objects, %.1f s" % (name, n, dt))
    packed = pack_images()
    rec["packed"] = packed
    rec["objects"] = len(sc.objects)
    rec["seconds"] = round(time.time() - t_all, 3)
    sc["cpm_build"] = json.dumps(rec)
    log("[build] total: %d objects, %d modules present, %d not present, %d skipped, %.1f s"
        % (rec["objects"], len(rec["present"]), len(rec["missing"]), len(rec["skipped"]), rec["seconds"]))
    return rec


def fresh(sc=None):
    """Empty the scene and set it up for a build (units, loop frames, default world,
    default render settings without touching device preferences)."""
    sc = sc or bpy.context.scene
    cscene.wipe(sc)
    cscene.setup_scene(sc)
    render.configure(sc, samples=64, resolution=(1920, 1080), set_device=False)
    return sc


def reload_cpm():
    """Forget every loaded `cpm` module so the next import reads the files again."""
    for k in [k for k in sys.modules if k == "cpm" or k.startswith("cpm.")]:
        del sys.modules[k]
