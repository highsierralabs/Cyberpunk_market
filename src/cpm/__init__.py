"""Cyberpunk Market: the scene package.

`cpm.core` is the shared kit and the contracts (T00). Each part of the scene is a
subpackage `cpm.<module>` with one entry point, `build(ctx)`, run by `src/build.py` in the
order of `cpm.core.scene.MODULES`. A module that is not on disk is reported as not present
and the build goes on without it.

Adapted from Cyberpunk_building (MIT), src/cpb/__init__.py, 2026-12-14.
"""
