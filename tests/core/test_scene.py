"""core.scene: registry, collections, Ctx, tags, seeds, wipe and setup.

Adapted from Cyberpunk_building (MIT), tests/core/test_scene.py, 2026-12-14.
"""
import json

import bpy
from cpm.core import anim, scene as S


def test_registry_order():
    assert S.MODULES == ("atmos", "buildings", "ends", "alley", "food", "parts", "signs", "people", "shots")
    assert S.collection_name("food") == "CPM_food" and S.KIT_PREFIXES == ("core",)


def test_ctx_names_links_and_seeds():
    ctx = S.make_ctx("food")
    assert ctx.collection.name == "CPM_food" and ctx.collection.name in bpy.context.scene.collection.children
    assert ctx.name("counter") == "food.counter" and ctx.name("food.counter") == "food.counter"
    o = bpy.data.objects.new("food.x", None)
    bpy.context.scene.collection.objects.link(o)
    ctx.link(o)
    assert list(o.users_collection) == [ctx.collection] and ctx.objects() == [o]
    a = S.make_ctx("food").rng.random()
    b = S.make_ctx("food").rng.random()
    c = S.make_ctx("parts").rng.random()
    assert a == b and a != c
    assert ctx.child_rng("menu").random() == S.seeded("food.menu").random()
    assert S.np_seeded("x").random() == S.np_seeded("x").random()
    assert S.module_collection("food") == ctx.collection
    assert repr(ctx) == "Ctx(food)" and S.Ctx("signs", options={"atmos": True}).options["atmos"]
    assert S.prefix_of("food.counter") == "food" and S.prefix_of("plain") is None


def test_tags():
    o = bpy.data.objects.new("alley.crate", None)
    bpy.context.scene.collection.objects.link(o)
    assert S.tag(o, "cpm_prop", "crate") is o
    S.tag(o, "cpm_neon")
    assert S.tag_value(o, "cpm_prop") == "crate" and S.tag_value(o, "cpm_stall") is None
    assert S.tagged("cpm_prop") == [o] and S.tagged("cpm_prop", "bin") == []
    S.tag(o, "cpm_neon", 0)
    assert o["cpm_neon"] is False or o["cpm_neon"] == 0
    for bad in (("cpm_nope", 1), ("cpm_stall", 3), ("cpm_person", ""), ("cpm_slot", None)):
        try:
            S.tag(o, *bad)
            raise AssertionError("bad tag accepted: %r" % (bad,))
        except (KeyError, TypeError):
            pass
    need = {"cpm_building", "cpm_stall", "cpm_cooktop", "cpm_flame", "cpm_steam", "cpm_seat", "cpm_bin", "cpm_part",
            "cpm_screen", "cpm_person", "cpm_role", "cpm_group", "cpm_neon", "cpm_slot", "cpm_hologram", "cpm_fog",
            "cpm_rain", "cpm_instancer", "cpm_vehicle", "cpm_road", "cpm_club", "cpm_prop", "cpm_shot", "cpm_glass",
            "cpm_module_light"}
    assert need <= set(S.TAGS)
    for k, (kind, doc) in S.TAGS.items():
        assert kind in (bool, int, str) and "Read by" in doc, k


def test_wipe_and_setup():
    sc = bpy.context.scene
    S.make_ctx("parts")
    me = bpy.data.meshes.new("parts.m")
    o = bpy.data.objects.new("parts.o", me)
    S.module_collection("parts").objects.link(o)
    bpy.data.materials.new("parts.mat")
    txt = bpy.data.texts.new("keep_me")
    sc["cpm_build"] = json.dumps({"present": ["parts"]})
    assert S.modules_present(sc) == ["parts"] and S.build_info(sc)["present"] == ["parts"]
    S.wipe(sc)
    assert len(bpy.data.objects) == 0 and len(bpy.data.collections) == 0 and len(bpy.data.meshes) == 0
    assert "parts.mat" not in bpy.data.materials and "keep_me" in bpy.data.texts
    assert S.build_info(sc) == {} and sc.world is None
    bpy.data.texts.remove(txt)
    S.setup_scene(sc)
    assert sc.frame_start == anim.FRAME_START and sc.frame_end == anim.FRAME_END and sc.render.fps == anim.FPS
    assert sc.world is not None and sc.world.name == "core.world"
    sc["cpm_build"] = "not json"
    assert S.build_info(sc) == {}
