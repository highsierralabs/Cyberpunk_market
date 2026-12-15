"""core.anim: loop timing, periodic writers, flicker patterns, the layered-action reader.

Adapted from Cyberpunk_building (MIT), tests/core/test_anim.py, 2026-12-14.
"""
import bpy
from cpm.core import anim


def _empty(name="test.e"):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    return o


def test_timing():
    assert anim.FPS == 24 and anim.LOOP_FRAMES == 288 and anim.FRAME_START == 1 and anim.FRAME_END == 288
    assert anim.phase(1) == 0.0 and anim.phase(145) == 0.5 and anim.phase(289) == 0.0
    assert anim.loop_frame(289) == 1 and anim.loop_frame(288) == 288 and anim.loop_frame(0) == 288
    assert anim.divides(48) and not anim.divides(5)
    assert 96 in anim.periods() and 7 not in anim.periods()
    assert anim.FILM_FRAMES == 2160 and anim.FILM_SHOT == 192 and anim.FILM_DISSOLVE == 24 and anim.FILM_CLOSE == 432


def test_stepped_periodic_and_reader():
    o = _empty()
    fc = anim.stepped(o, "location", [0.0, 1.0, 2.0], hold=8, index=2)
    assert fc.data_path == "location" and fc.array_index == 2
    assert any(m.type == "CYCLES" for m in fc.modifiers)
    assert [anim.evaluate(o, "location", f, index=2) for f in (1, 8, 9, 17, 25, 289)] == [0, 0, 1, 2, 0, 0]
    assert anim.is_periodic(o, "location", index=2)
    assert anim.fcurve(o, "location", 2) == fc and anim.curve_for(o, "location", 2) == fc
    assert len(anim.fcurves(o)) == 1 and anim.drivers(o) == []
    assert o.animation_data.action.name == "test.e.anim"
    try:
        anim.stepped(o, "location", [0.0] * 5, hold=1, index=0)
        raise AssertionError("a period that does not divide the loop was accepted")
    except ValueError:
        pass


def test_smooth_and_wave_are_seamless():
    o = _empty()
    anim.smooth(o, "location", [(0, 0.0), (72, 1.0), (144, 0.0), (216, -1.0)], index=0)
    a, b = anim.evaluate(o, "location", 1, 0), anim.evaluate(o, "location", 289, 0)
    assert abs(a - b) < 1e-6 and abs(anim.evaluate(o, "location", 73, 0) - 1.0) < 1e-6
    # slope across the seam matches (cycle-aware handles): no kink
    d_before = anim.evaluate(o, "location", 288.5, 0) - anim.evaluate(o, "location", 288, 0)
    d_after = anim.evaluate(o, "location", 289.5, 0) - anim.evaluate(o, "location", 289, 0)
    assert abs(d_before - d_after) < 0.01, (d_before, d_after)
    anim.wave(o, "rotation_euler", 0.0, 0.2, cycles=2, index=2)
    assert anim.is_periodic(o, "rotation_euler", index=2)
    assert abs(anim.evaluate(o, "rotation_euler", 1 + 36, 2) - 0.2) < 1e-6
    for bad in ([(5, 0.0)], [(0, 0.0), (300, 1.0)]):
        try:
            anim.smooth(o, "scale", bad, index=1)
            raise AssertionError("bad smooth keys accepted")
        except ValueError:
            pass
    try:
        anim.wave(o, "scale", 1.0, 0.1, cycles=1.5, index=0)
        raise AssertionError("a fractional cycle count was accepted")
    except ValueError:
        pass


def test_flicker_patterns():
    for kind in anim.FLICKER_KINDS:
        p = anim.flicker_pattern(7, kind)
        assert len(p) == anim.LOOP_FRAMES and p == anim.flicker_pattern(7, kind), kind
    assert set(anim.flicker_pattern(1, "steady")) == {1.0}
    assert len(set(anim.flicker_pattern(1, "buzz"))) == 2
    assert anim.flicker_pattern(1, "blink", rate=48)[:24] == [1.0] * 24
    assert anim.flicker_pattern(1, "dead").count(0.05) > anim.LOOP_FRAMES // 2
    assert anim.flicker_pattern(1, "buzz") != anim.flicker_pattern(2, "buzz")
    try:
        anim.flicker_pattern(1, "nope")
        raise AssertionError("unknown kind accepted")
    except ValueError:
        pass


def test_flicker_on_a_light_and_write_pattern():
    ld = bpy.data.lights.new("test.lamp", "POINT")
    fc = anim.flicker(ld, "energy", seed=3, kind="stutter", on=100.0, off=2.0)
    assert anim.is_periodic(ld, "energy") and fc.data_path == "energy"
    vals = {anim.evaluate(ld, "energy", f) for f in range(1, 289)}
    assert vals <= {100.0, 2.0} and len(vals) == 2
    try:
        anim.write_pattern(ld, "shadow_soft_size", [1.0] * 10)
        raise AssertionError("a short pattern was accepted")
    except ValueError:
        pass


def test_socket_target_lives_on_node_tree():
    m = bpy.data.materials.new("test.sockmat")
    v = m.node_tree.nodes.new("ShaderNodeValue")
    v.name = "cpm_frame"
    anim.stepped(v.outputs[0], "default_value", [0.0, 1.0], hold=144)
    fcs = anim.fcurves(m.node_tree)
    assert len(fcs) == 1 and fcs[0].data_path == 'nodes["cpm_frame"].outputs[0].default_value'
    assert m.node_tree.animation_data.action.name == "test.sockmat.anim"
    assert anim.evaluate(v.outputs[0], "default_value", 145) == 1.0


def test_no_driver_is_written():
    o = _empty("test.nd")
    anim.wave(o, "location", 0.0, 1.0, index=1)
    assert anim.drivers(o) == []
