"""core.runner: modules missing, a toy module found on an extra path, packing, the record.

Adapted from Cyberpunk_building (MIT), tests/core/test_runner.py, 2026-12-14.
"""
import json
import os
import sys
import tempfile

import bpy
from cpm.core import runner, scene as S

TOY = '''
from cpm.core import geom, materials, pixel, scene

def build(ctx):
    img = pixel.Canvas(8, 8, "brick").to_image(ctx.name("tex"))
    geom.box(ctx, "crate", (1, 1, 1), (0, 0, 0.5), materials.pixel_surface(ctx.name("crate"), img))
'''


def test_all_missing_then_toy_module():
    # the registry is swapped for two made-up names, so the test holds whatever real
    # modules exist on disk: "toyx" is found on an extra path, "ghost" is nowhere
    import cpm
    sc = runner.fresh(bpy.context.scene)
    logs = []
    rec = runner.run(sc, only=[], log=logs.append)
    assert rec["present"] == [] and rec["skipped"] == list(S.MODULES)
    saved = S.MODULES
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "toyx"))
        with open(os.path.join(d, "toyx", "__init__.py"), "w") as fh:
            fh.write(TOY)
        S.MODULES = ("toyx", "ghost")
        try:
            sc = runner.fresh(bpy.context.scene)
            rec = runner.run(sc, log=logs.append)
            assert rec["present"] == [] and rec["missing"] == ["toyx", "ghost"]
            assert any(line == "[build] ghost: not present" for line in logs)
            assert json.loads(sc["cpm_build"])["missing"] == ["toyx", "ghost"]
            runner.add_module_path(d)
            sc = runner.fresh(bpy.context.scene)
            rec = runner.run(sc, log=logs.append)
            assert rec["present"] == ["toyx"] and rec["missing"] == ["ghost"]
            assert rec["modules"]["toyx"]["objects"] == 1 and rec["factory_startup"] is False
            o = bpy.data.objects["toyx.crate"]
            assert list(o.users_collection) == [bpy.data.collections["CPM_toyx"]]
            assert all(im.packed_file is not None for im in bpy.data.images if im.type == "IMAGE")
            rec2 = runner.run(runner.fresh(bpy.context.scene), skip=["toyx"], log=logs.append)
            assert rec2["skipped"] == ["toyx"] and "toyx.crate" not in bpy.data.objects
        finally:
            S.MODULES = saved
            if d in cpm.__path__:
                cpm.__path__.remove(d)
            sys.modules.pop("cpm.toyx", None)
    try:
        runner.run(sc, only=["kitchen"], log=logs.append)
        raise AssertionError("an unknown module was accepted")
    except ValueError:
        pass


def test_pack_images_and_reload():
    im = bpy.data.images.new("test.unpacked", 4, 4)  # never written: Blender will not pack it as is
    assert im.packed_file is None
    assert runner.pack_images() >= 1 and im.packed_file is not None
    runner.reload_cpm()
    assert "cpm.core.runner" not in sys.modules
    import cpm.core.runner as again  # noqa: F401  (imports cleanly again)
    assert "cpm.core.runner" in sys.modules
    assert runner.RECORD_VERSION == 1
