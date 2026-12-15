"""Save the released .blend from a built one (run by tools/release-build.mjs; T09).

  blender -b --factory-startup -Y build/cyberpunk_market.blend --python-exit-code 1 \
      -P tools/release_save.py -- --out <dir>/cyberpunk_market.blend

Packs every image (the build already has; an unpacked one is packed or reported), points every
file browser at the file's own folder (the remembered folder would carry a home-folder path:
AGENTS.md), makes the hero the scene's camera at the stills' frame, and saves the file
compressed (Blender's Zstandard) so it stays well under GitHub's 100 MB file limit. Prints the
saved size. The opened file is not changed.
"""
import os
import sys

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)


def _args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(argv) != 2 or argv[0] != "--out":
        raise SystemExit("[release] usage: -- --out <file.blend>")
    return os.path.abspath(argv[1])


def forget_home_folder():
    """Point every file browser at the file's own folder; the field is a fixed buffer saved
    whole, so a long neutral string is written first (as src/build.py does). Returns how
    many were changed."""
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
    out = _args()
    from cpm.core import runner
    from cpm.shots import poses
    sc = bpy.context.scene
    before = [im.name for im in bpy.data.images if im.type not in {"RENDER_RESULT", "COMPOSITING"} and im.packed_file is None]
    packed = runner.pack_images()
    hero = next((o for o in bpy.data.objects if o.type == "CAMERA" and o.get("cpm_shot") == poses.HERO), None)
    if hero is None:
        raise SystemExit("[release] no hero camera (cpm_shot=hero) in the built file")
    sc.camera = hero
    sc.frame_set(poses.STILL_FRAME)
    n = forget_home_folder()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, relative_remap=True, copy=True)
    print("[release] images unpacked before: %d, packed now: %d; file browsers reset: %d" % (len(before), packed, n))
    print("[release] saved %s compressed: %.1f MB" % (os.path.basename(out), os.path.getsize(out) / 1e6))


main()
