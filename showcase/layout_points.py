"""The layout's places the film's sound reads (T10), as JSON: the alley's ends, the cooktops,
the stills' rough cameras and the film's frame counts.

    blender -b --factory-startup --python-exit-code 1 -P showcase/layout_points.py -- --out <file.json>

Read from the frozen layout (`src/cpm/core/layout.py`) and `core.anim`'s film constants; it
reads no other file and opens no scene. `showcase.mjs` runs it and reads the JSON.
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from cpm.core import anim, layout  # noqa: E402


def points():
    return {
        "alley": {"x0": layout.ALLEY_X0, "x1": layout.ALLEY_X1, "half_width": layout.ALLEY_Y},
        "cooktops": [{"name": c.name, "stall": c.stall, "kind": c.kind, "pos": [c.x, c.y, c.z]}
                     for c in layout.COOKTOPS.values()],
        "stills": [{"name": s.name, "location": list(s.location), "target": list(s.target), "lens": s.lens,
                    "note": s.note} for s in layout.STILLS.values()],
        "film": {"fps": anim.FPS, "shot": anim.FILM_SHOT, "dissolve": anim.FILM_DISSOLVE,
                 "close": anim.FILM_CLOSE, "rendered": anim.FILM_FRAMES},
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    text = json.dumps(points(), indent=1)
    if out:
        with open(out, "w", newline="\n", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print("[showcase] layout points -> %s" % out)
    else:
        print(text)


if __name__ == "__main__":
    main()
