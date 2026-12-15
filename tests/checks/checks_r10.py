"""R10, rebuildable from this repository: `rebuild-from-source`.

Adapted from Cyberpunk_building (MIT), tests/checks/checks_r8.py, 2026-12-14.
"""
import os
import re

import bpy

from cpm.core import scene as cscene
from cpm_checks import check, failed, passed

_NET_MODULES = r"(requests|socket|urllib[23]?|http\.client|httpx|aiohttp|ftplib|smtplib)"
NETWORK = re.compile(r"\burllib[23]?\b|\bhttp\.client\b|\burlopen\b|https?://|\bfetch\("
                     # imports, also in a list (`import os, socket`) or by name (`__import__("socket")`)
                     r"|^\s*import\s+([\w.]+\s*(as\s+\w+\s*)?,\s*)*" + _NET_MODULES + r"\b"
                     # a quoted module name only as what `__import__` or `import_module` is given
                     # (a material called "socket" is not a network module: orchestrator, 2026-12-14)
                     r"|^\s*from\s+" + _NET_MODULES + r"\b"
                     r"|\b(__import__|import_module)\(\s*[\"']" + _NET_MODULES + r"(\.\w+)*[\"']"
                     # calls (`socket` alone is a node socket here, so only its module's functions)
                     r"|\brequests\.(get|post|put|patch|head|delete|request|Session|session)\b"
                     r"|\bsocket\.(socket|create_connection|create_server|getaddrinfo|socketpair|fromfd)\b")
OUTSIDE_READ_SRC = re.compile(r"\bopen\(|images\.load|libraries\.load|wm\.append|wm\.link|import_scene|import_image"
                              r"|load_post"
                              # numpy's file readers
                              r"|\b(np|numpy)\.(lib\.\w+\.)?(load|loadtxt|genfromtxt|fromfile|fromregex|memmap"
                              r"|open_memmap)\b|^\s*from\s+numpy(\.\w+)*\s+import\s+.*\b(load|loadtxt|genfromtxt"
                              r"|fromfile|fromregex|memmap|open_memmap)\b"
                              # pathlib and io reads (`Path.open(` is caught by `open(`)
                              r"|\.read_(text|bytes)\(|\bFileIO\(")
OUTSIDE_READ_TOOLS = re.compile(r"libraries\.load|wm\.append|wm\.link|import_scene|import_image")
DATA_POOLS = ("materials", "images", "node_groups", "worlds")


def _scan(folder, patterns, root):
    hits = []
    if not os.path.isdir(folder):
        return hits
    for dp, _, fs in os.walk(folder):
        if "__pycache__" in dp:
            continue
        for f in fs:
            if not f.endswith((".py", ".mjs", ".js")):
                continue
            p = os.path.join(dp, f)
            with open(p, encoding="utf-8", errors="replace") as fh:
                for i, line in enumerate(fh, 1):
                    if any(pat.search(line) for pat in patterns):
                        hits.append("%s:%d" % (os.path.relpath(p, root).replace("\\", "/"), i))
    return hits


@check("rebuild-from-source", req="R10")
def rebuild_from_source(env):
    """The file was made by the build from an empty factory scene; it links no library and
    names no external file; every object sits in exactly one CPM_<module> collection of a
    module that ran, named `<module>.`; every material, image, node group and world carries
    a module's or the kit's prefix; no source under src/ reads the network or any file, and
    none under tools/ or showcase/ reads the network or links outside data."""
    issues = []
    info = env.info
    if not info:
        issues.append("no build record: the file was not made by src/build.py")
    elif not info.get("factory_startup"):
        issues.append("the build did not start from factory settings")
    if len(bpy.data.libraries):
        issues.append("%d linked libraries" % len(bpy.data.libraries))
    if [p for p in bpy.utils.blend_paths(absolute=False, packed=False, local=False) if p]:
        issues.append("external file paths in the file")
    present = set(env.present)
    for o in bpy.data.objects:
        cols = list(o.users_collection)
        mods = [c.name[len(cscene.COLLECTION_PREFIX):] for c in cols if c.name.startswith(cscene.COLLECTION_PREFIX)]
        if len(cols) != 1 or len(mods) != 1:
            issues.append("object %s is in %s" % (o.name, ", ".join(c.name for c in cols) or "no collection"))
        elif mods[0] not in present:
            issues.append("object %s is in CPM_%s, which is not a module that ran" % (o.name, mods[0]))
        elif not o.name.startswith(mods[0] + "."):
            issues.append("object %s in CPM_%s lacks the prefix %s." % (o.name, mods[0], mods[0]))
    allowed = set(cscene.MODULES) | set(cscene.KIT_PREFIXES)
    for pool in DATA_POOLS:
        for d in getattr(bpy.data, pool):
            if pool == "images" and d.type in {"RENDER_RESULT", "COMPOSITING"}:
                continue
            if cscene.prefix_of(d.name) not in allowed:
                issues.append("%s %s has no module prefix" % (pool[:-1], d.name))
    hits = _scan(os.path.join(env.root, "src"), (NETWORK, OUTSIDE_READ_SRC), env.root)
    for folder in ("tools", "showcase"):
        hits += _scan(os.path.join(env.root, folder), (NETWORK, OUTSIDE_READ_TOOLS), env.root)
    if hits:
        issues.append("source reads the network or an outside file at %s" % ", ".join(hits[:5]))
    if issues:
        return failed("; ".join(issues[:6]) + (" (+%d more)" % (len(issues) - 6) if len(issues) > 6 else ""))
    return passed("built from factory settings by the build; %d objects in their modules' collections; source clean"
                  % len(bpy.data.objects))
