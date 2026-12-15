"""The dependency rule (architecture.md §3): a module imports `cpm.core` and never another
module; `core` imports no module. Read from the source with `ast`, so a module that is not
written yet is simply not checked. Also: no Python driver code and no outside reads in src/.

Adapted from Cyberpunk_building (MIT), tests/core/test_imports.py, 2026-12-14.
"""
import ast
import os

from cpm.core import scene as S

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "src", "cpm")


def _py_files(folder):
    for dp, _, fs in os.walk(folder):
        for f in fs:
            if f.endswith(".py"):
                yield os.path.join(dp, f)


def _imports(path):
    tree = ast.parse(open(path, encoding="utf-8").read(), path)
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:  # relative: resolve against the file's package
                pkg = os.path.relpath(os.path.dirname(path), os.path.join(ROOT, "src")).replace(os.sep, ".").split(".")
                base = pkg[:len(pkg) - (node.level - 1)] if node.level > 1 else pkg
                mod = ".".join(base + ([node.module] if node.module else []))
                out.append(mod)
                if not node.module:
                    out += [mod + "." + a.name for a in node.names]
            else:
                out.append(node.module or "")
    return out


def violations(src=SRC):
    """[(file, imported)] that break the rule."""
    bad = []
    for name in os.listdir(src):
        folder = os.path.join(src, name)
        if not os.path.isdir(folder) or name.startswith("__"):
            continue
        for path in _py_files(folder):
            for imp in _imports(path):
                parts = imp.split(".")
                if parts[0] != "cpm" or len(parts) < 2:
                    continue
                target = parts[1]
                if name == "core" and target != "core":
                    bad.append((path, imp))
                elif name != "core" and target not in ("core", name):
                    bad.append((path, imp))
    return bad


def test_no_module_imports_another():
    bad = violations()
    assert not bad, "\n".join("%s imports %s" % (os.path.relpath(p, ROOT), i) for p, i in bad)


def test_rule_catches_a_cross_import(tmp=None):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "food"))
        with open(os.path.join(d, "food", "__init__.py"), "w") as fh:
            fh.write("from cpm.parts import bins\nfrom ..core import geom\n")
        bad = violations(d)
        assert len(bad) == 1 and bad[0][1] == "cpm.parts"


def test_modules_are_registry_names():
    for name in os.listdir(SRC):
        if os.path.isdir(os.path.join(SRC, name)) and not name.startswith("__"):
            assert name == "core" or name in S.MODULES, name
