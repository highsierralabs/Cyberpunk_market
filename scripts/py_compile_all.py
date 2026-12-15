"""Byte-compile Python files with Blender's own Python, writing nothing into the tree.

  blender -b --factory-startup --python-exit-code 1 -P scripts/py_compile_all.py -- <dir or file> ...

Prints "[compile] N files, M errors" and each error; exits 1 on an error.

Adapted from Cyberpunk_building (MIT), scripts/py_compile_all.py, 2026-12-14.
"""
import os
import py_compile
import sys
import tempfile

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
files = []
for a in argv:
    if os.path.isdir(a):
        for dp, _, fs in os.walk(a):
            if "__pycache__" in dp:
                continue
            files += [os.path.join(dp, f) for f in fs if f.endswith(".py")]
    elif a.endswith(".py") and os.path.isfile(a):
        files.append(a)
errors = []
with tempfile.TemporaryDirectory() as d:
    for i, f in enumerate(sorted(files)):
        try:
            py_compile.compile(f, cfile=os.path.join(d, "%d.pyc" % i), doraise=True)
        except py_compile.PyCompileError as ex:
            errors.append(str(ex).strip().splitlines()[-1] + " in " + f.replace("\\", "/"))
for e in errors:
    print("[compile] ERROR %s" % e)
print("[compile] %d files, %d errors" % (len(files), len(errors)))
sys.exit(1 if errors else 0)
