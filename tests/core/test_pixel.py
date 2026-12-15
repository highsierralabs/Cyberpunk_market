"""core.pixel and core.font: drawing, the font, packed Closest images.

Adapted from Cyberpunk_building (MIT), tests/core/test_pixel.py, 2026-12-14.
"""
import numpy as np

import bpy
from cpm.core import font, pixel


def test_canvas_fill_rect_pixel_and_size():
    c = pixel.Canvas(8, 4, "#000000")
    assert (c.w, c.h) == (8, 4) and c.a.shape == (4, 8, 4)
    c.fill("#ffffff").rect(1, 1, 2, 2, "#ff0000")
    assert tuple(c.a[1, 1]) == (1.0, 0.0, 0.0, 1.0) and tuple(c.a[0, 0]) == (1.0, 1.0, 1.0, 1.0)
    c.rect(0, 0, 8, 4, "#0000ff", outline=True)
    assert c.a[0, 3, 2] == 1.0 and c.a[2, 2, 2] == 0.0
    c.rect(-5, -5, 100, 1, "#00ff00")  # clipped, no error
    c.pixel(7, 3, "#123456").pixel(99, 99, "#ffffff")
    half = pixel.Canvas(2, 1, "#000000").rect(0, 0, 1, 1, (1.0, 1.0, 1.0, 0.5))
    assert abs(half.a[0, 0, 0] - 0.5) < 1e-6
    assert pixel.color("neon_pink", alpha=0.2)[3] == 0.2
    try:
        pixel.color((1, 2))
        raise AssertionError("2-channel colour accepted")
    except ValueError:
        pass


def test_line_gradient_noise_dither_stamp_copy():
    c = pixel.Canvas(10, 10, "#000000").line(0, 0, 9, 9, "#ffffff")
    assert all(c.a[i, i, 0] == 1.0 for i in range(10)) and c.a[0, 9, 0] == 0.0
    g = pixel.Canvas(4, 8).gradient("#000000", "#ffffff")
    assert g.a[0, 0, 0] == 0.0 and g.a[7, 0, 0] == 1.0
    n1 = pixel.Canvas(16, 16, "#808080").noise(0.3, seed=5)
    n2 = pixel.Canvas(16, 16, "#808080").noise(0.3, seed=5)
    assert np.array_equal(n1.a, n2.a) and n1.a[..., 0].std() > 0.01
    d = pixel.Canvas(8, 8, "#000000").dither("#ffffff", 0.5)
    assert abs(d.a[..., 0].mean() - 0.5) < 1e-6
    r = pixel.Canvas(32, 32, "#000000").dither("#ffffff", 0.25, seed=1)
    assert 0.1 < r.a[..., 0].mean() < 0.4
    s = pixel.Canvas(4, 4, "#000000").stamp(pixel.Canvas(2, 2, "#ffffff"), 3, 3)
    assert s.a[3, 3, 0] == 1.0 and s.a[2, 2, 0] == 0.0
    cp = s.copy()
    cp.fill("#ff0000")
    assert s.a[0, 0, 0] == 0.0
    f = pixel.Canvas(3, 1, "#000000").pixel(0, 0, "#ffffff").flip_x()
    assert f.a[0, 2, 0] == 1.0


def test_font_and_text():
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.:!?-+/":
        rows = font.glyph(ch)
        assert len(rows) == font.GLYPH_H and all(len(r) == font.GLYPH_W for r in rows), ch
        assert font.has_glyph(ch)
    assert len(font.KANA_CHARS) >= 20
    assert all(font.has_glyph(k) for k in font.KANA_CHARS)
    assert font.glyph("a") == font.glyph("A") and font.glyph("☃") == font.glyph("?")
    assert len(font.kana(6, seed=3)) == 6 and font.kana(6, seed=3) == font.kana(6, seed=3)
    assert all(ch in font.LATIN_CHARS for ch in "AZ09")
    shapes = {tuple(font.glyph(k)) for k in font.KANA_CHARS}
    assert len(shapes) == len(font.KANA_CHARS), "two invented glyphs are the same"
    c = pixel.Canvas(40, 10, "#000000").text("HI", 1, 1, "#ffffff")
    assert c.a[1, 1, 0] == 1.0  # H's top-left
    w, h = pixel.text_size("HI")
    assert (w, h) == (11, 7)
    assert pixel.text_size("A\nB") == (5, 16)
    v = pixel.Canvas(7, 30, "#000000").vtext("AB", 1, 1, "#ffffff")
    assert v.a[1 + 9 + 3, 1, 0] == 1.0  # B's left stroke on the second glyph row block
    assert pixel.texels_for(2.0) == 64 and pixel.texels_for(0.001) == 1


def test_to_image_packs_flips_and_limits():
    c = pixel.Canvas(4, 2, "#000000").rect(0, 0, 4, 1, "#ff0000")  # top row red
    im = c.to_image("test.flip")
    assert im.packed_file is not None and tuple(im.size) == (4, 2)
    px = np.empty(4 * 2 * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(2, 4, 4)
    assert px[1, 0, 0] > 0.99 and px[0, 0, 0] < 0.01  # Blender row 1 (top) is red
    m = pixel.Canvas(4, 4).to_image("test.mask", data=True)
    assert m.colorspace_settings.name == "Non-Color"
    try:
        pixel.Canvas(300, 8).to_image("test.big")
        raise AssertionError("an image over the size target was made")
    except ValueError:
        pass
    again = pixel.Canvas(4, 2).to_image("test.flip")
    assert again.name == "test.flip" and len([i for i in bpy.data.images if i.name.startswith("test.flip")]) == 1


def test_sprite_sheet():
    sh = pixel.SpriteSheet(16, 8, 4)
    sh.frame(2).fill("#ffffff")
    assert sh.canvas.a[0, 32, 0] == 1.0 and sh.canvas.a[0, 31, 0] == 0.0
    im = sh.to_image("test.sheet")
    assert tuple(im.size) == (64, 8) and im["cpm_sprite_sheet"] and im["cpm_frames"] == 4
    try:
        sh.frame(4)
        raise AssertionError("frame out of range accepted")
    except IndexError:
        pass
    try:
        pixel.SpriteSheet(512, 64, 5)
        raise AssertionError("over-size sheet accepted")
    except ValueError:
        pass
    assert pixel.TEXEL_DENSITY == 32 and pixel.MAX_SIZE == 256 and pixel.SHEET_MAX == (2048, 256)
    assert pixel.INTERPOLATION == "Closest"
