"""Every public function and class of `cpm.core` has a docstring and is named in a test
under tests/core (plan T00 §4: "every function a module will call has a docstring and a
unit test").

Adapted from Cyberpunk_building (MIT), tests/core/test_coverage.py, 2026-12-14.
"""
import importlib
import inspect
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CORE_MODULES = ("layout", "palette", "font", "pixel", "materials", "geom", "anim", "scene", "render",
                "runner", "stage")


def _public(modname):
    mod = importlib.import_module("cpm.core." + modname)
    for name, obj in vars(mod).items():
        if name.startswith("_") or not (inspect.isfunction(obj) or inspect.isclass(obj)):
            continue
        if getattr(obj, "__module__", "") != mod.__name__:
            continue
        yield name, obj


def test_every_public_callable_has_a_docstring():
    missing = [m + "." + n for m in CORE_MODULES for n, o in _public(m) if not (o.__doc__ or "").strip()]
    assert not missing, "no docstring: " + ", ".join(missing)


def test_every_public_callable_is_named_in_a_test():
    text = ""
    for f in os.listdir(HERE):
        if f.startswith("test_") and f.endswith(".py") and f != os.path.basename(__file__):
            text += open(os.path.join(HERE, f), encoding="utf-8").read()
    missing = [m + "." + n for m in CORE_MODULES for n, _ in _public(m) if n not in text]
    assert not missing, "not named in any tests/core test: " + ", ".join(missing)
