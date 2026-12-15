"""core.palette: names, encodings, conversions.

Adapted from Cyberpunk_building (MIT), tests/core/test_palette.py, 2026-12-14.
"""
from cpm.core import palette as P


def test_hex_of_and_srgb():
    assert P.hex_of("neon_pink") == "#ff2ec4"
    assert P.hex_of("FF2EC4") == "#ff2ec4"
    r, g, b = P.srgb("#ff0080")
    assert r == 1.0 and g == 0.0 and abs(b - 128 / 255) < 1e-9
    try:
        P.hex_of("no_such_colour")
        raise AssertionError("bad name accepted")
    except ValueError:
        pass


def test_linear_and_back():
    for v in (0.0, 0.02, 0.2, 0.5, 1.0):
        assert abs(P.to_srgb(P.to_linear(v)) - v) < 1e-6
    lin = P.linear("#808080")
    assert 0.21 < lin[0] < 0.22
    assert P.rgba("neon_cyan", 0.5)[3] == 0.5 and len(P.rgba("neon_cyan")) == 4


def test_sets_and_mix_and_warm():
    for n in P.NEON_SET + P.SKIN_RANGE + P.CLOTH_RANGE + P.FOOD_SET + P.FIRE_SET + P.PARTS_SET:
        assert n in P.COLORS
    assert {"broth", "noodle", "chili", "greens", "meat"} <= set(P.FOOD_SET)
    m = P.mix("#000000", "#ffffff", 0.5)
    assert abs(m[0] - 0.5) < 1e-9
    assert P.is_warm(P.srgb("warm_lamp")) and not P.is_warm(P.srgb("neon_cyan"))
