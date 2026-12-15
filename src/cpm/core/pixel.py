"""Pixel textures: a numpy RGBA canvas with drawing primitives and the bitmap font, made
into packed Blender images that are always sampled with Closest interpolation.

Coordinates are in texels with (0, 0) the top-left corner: row 0 is the top. Colours are
sRGB-encoded (display) values in 0..1, given as a palette name, a '#rrggbb' string, or an
(r, g, b) / (r, g, b, a) tuple. `to_image` flips the rows (Blender's pixels start at the
bottom row) and packs the image into the file (R1, R8).

Drawing works without Blender; only `to_image` needs `bpy`.

Adapted from Cyberpunk_building (MIT), src/cpb/core/pixel.py, 2026-12-14.
"""
import numpy as np

from . import font, palette

TEXEL_DENSITY = 32
"""Texels per metre on architecture (architecture.md §5: 16 to 64 allowed)."""
MAX_SIZE = 256
"""The largest side of an ordinary texture, in texels."""
SHEET_MAX = (2048, 256)
"""The largest sprite sheet (width, height)."""
INTERPOLATION = "Closest"
"""Every image texture node the kit makes uses this."""


def color(c, alpha=None):
    """An RGBA tuple (sRGB-encoded, 0..1) from a palette name, hex string or tuple."""
    if isinstance(c, str):
        rgb = palette.srgb(c)
        a = 1.0
    else:
        c = tuple(float(v) for v in c)
        if len(c) == 3:
            rgb, a = c, 1.0
        elif len(c) == 4:
            rgb, a = c[:3], c[3]
        else:
            raise ValueError("a colour has 3 or 4 channels: %r" % (c,))
    if alpha is not None:
        a = float(alpha)
    return (rgb[0], rgb[1], rgb[2], a)


_BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16.0


class Canvas:
    """A w x h RGBA canvas (numpy float32, shape (h, w, 4), row 0 the top).

    Every drawing call returns the canvas, so calls chain:
    `Canvas(64, 64, "concrete").noise(0.15, seed=3).rect(0, 0, 64, 2, "stain")`.
    """

    def __init__(self, w, h, fill=(0.0, 0.0, 0.0, 1.0), data=None):
        if data is not None:
            self.a = data
        else:
            if w < 1 or h < 1:
                raise ValueError("a canvas is at least 1 x 1")
            self.a = np.empty((int(h), int(w), 4), np.float32)
            self.a[...] = color(fill)

    # -- shape
    @property
    def w(self):
        return self.a.shape[1]

    @property
    def h(self):
        return self.a.shape[0]

    def copy(self):
        """An independent copy."""
        return Canvas(0, 0, data=self.a.copy())

    def _clip(self, x, y, w, h):
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(self.w, int(x) + int(w)), min(self.h, int(y) + int(h))
        return x0, y0, x1, y1

    # -- primitives
    def fill(self, c):
        """Fill the whole canvas with a colour."""
        self.a[...] = color(c)
        return self

    def rect(self, x, y, w, h, c, outline=False):
        """A filled rectangle (or its 1-texel outline) with top-left (x, y), clipped. Alpha
        below 1 blends over what is there."""
        if outline:
            self.rect(x, y, w, 1, c).rect(x, y + h - 1, w, 1, c)
            return self.rect(x, y, 1, h, c).rect(x + w - 1, y, 1, h, c)
        x0, y0, x1, y1 = self._clip(x, y, w, h)
        if x1 <= x0 or y1 <= y0:
            return self
        col = np.array(color(c), np.float32)
        if col[3] >= 1.0:
            self.a[y0:y1, x0:x1] = col
        else:
            reg = self.a[y0:y1, x0:x1]
            reg[..., :3] = reg[..., :3] * (1 - col[3]) + col[:3] * col[3]
            reg[..., 3] = np.maximum(reg[..., 3], col[3])
        return self

    def pixel(self, x, y, c):
        """One texel, if inside."""
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[int(y), int(x)] = color(c)
        return self

    def line(self, x0, y0, x1, y1, c):
        """A 1-texel line from (x0, y0) to (x1, y1) inclusive (Bresenham)."""
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        col = color(c)
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            if 0 <= x0 < self.w and 0 <= y0 < self.h:
                self.a[y0, x0] = col
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy
        return self

    def gradient(self, c_top, c_bottom, region=None):
        """A vertical gradient from c_top to c_bottom over the region (x, y, w, h) or all,
        banded to whole texel rows."""
        x, y, w, h = region or (0, 0, self.w, self.h)
        x0, y0, x1, y1 = self._clip(x, y, w, h)
        if y1 <= y0:
            return self
        t = np.linspace(0.0, 1.0, y1 - y0, dtype=np.float32)[:, None, None]
        a, b = np.array(color(c_top), np.float32), np.array(color(c_bottom), np.float32)
        self.a[y0:y1, x0:x1] = a * (1 - t) + b * t
        return self

    def noise(self, amount=0.1, seed=0, mono=True, region=None):
        """Scale brightness by 1 +/- amount per texel (seeded); mono keeps the hue."""
        rng = np.random.default_rng(seed)
        x, y, w, h = region or (0, 0, self.w, self.h)
        x0, y0, x1, y1 = self._clip(x, y, w, h)
        shape = (y1 - y0, x1 - x0, 1 if mono else 3)
        f = 1.0 + amount * (2 * rng.random(shape, dtype=np.float32) - 1)
        reg = self.a[y0:y1, x0:x1, :3]
        reg[...] = np.clip(reg * f, 0.0, 1.0)
        return self

    def dither(self, c, density=0.5, seed=None, region=None):
        """Sprinkle colour c over a region with the given density (0..1): an ordered 4x4
        Bayer pattern when seed is None, else seeded random texels."""
        x, y, w, h = region or (0, 0, self.w, self.h)
        x0, y0, x1, y1 = self._clip(x, y, w, h)
        hh, ww = y1 - y0, x1 - x0
        if hh <= 0 or ww <= 0:
            return self
        if seed is None:
            yy, xx = np.mgrid[y0:y1, x0:x1]
            mask = _BAYER4[yy % 4, xx % 4] < density
        else:
            mask = np.random.default_rng(seed).random((hh, ww)) < density
        self.a[y0:y1, x0:x1][mask] = color(c)
        return self

    def stamp(self, src, x, y, use_alpha=True):
        """Copy another canvas (or an (h, w, 4) array) with its top-left at (x, y),
        alpha-blended when use_alpha, clipped."""
        arr = src.a if isinstance(src, Canvas) else np.asarray(src, np.float32)
        h, w = arr.shape[:2]
        x0, y0, x1, y1 = self._clip(x, y, w, h)
        if x1 <= x0 or y1 <= y0:
            return self
        s = arr[y0 - int(y):y1 - int(y), x0 - int(x):x1 - int(x)]
        d = self.a[y0:y1, x0:x1]
        if use_alpha:
            al = s[..., 3:4]
            d[..., :3] = d[..., :3] * (1 - al) + s[..., :3] * al
            d[..., 3:4] = np.maximum(d[..., 3:4], al)
        else:
            d[...] = s
        return self

    def text(self, s, x, y, c, scale=1, spacing=1, line_gap=2):
        """Draw text with the bitmap font (5 x 7 glyphs, `core.font`) at top-left (x, y),
        each texel scaled to scale x scale; '\\n' starts a new line. Returns the canvas;
        `text_size` gives the extent."""
        col = color(c)
        cx, cy = int(x), int(y)
        for ch in s:
            if ch == "\n":
                cx = int(x)
                cy += (font.GLYPH_H + line_gap) * scale
                continue
            rows = font.glyph(ch)
            for r, row in enumerate(rows):
                for k, bit in enumerate(row):
                    if bit == "#":
                        self.rect(cx + k * scale, cy + r * scale, scale, scale, col)
            cx += (font.GLYPH_W + spacing) * scale
        return self

    def vtext(self, s, x, y, c, scale=1, gap=2):
        """Draw text in a column, one glyph under the next (for vertical signs)."""
        for i, ch in enumerate(s):
            self.text(ch, x, y + i * (font.GLYPH_H + gap) * scale, c, scale=scale)
        return self

    def flip_x(self):
        """Mirror left to right."""
        self.a[...] = self.a[:, ::-1].copy()
        return self

    # -- output
    def to_image(self, name, data=False, sprite_sheet=False, alpha=True):
        """A packed Blender image named `name` holding the canvas (rows flipped for Blender).

        data=True marks it Non-Color (masks, roughness); otherwise sRGB. sprite_sheet=True
        allows the sheet size (SHEET_MAX) and marks the image `cpm_sprite_sheet`. An image of
        that name is replaced. Raises ValueError over the size targets (architecture.md §5).
        """
        import bpy
        limit = SHEET_MAX if sprite_sheet else (MAX_SIZE, MAX_SIZE)
        if self.w > limit[0] or self.h > limit[1]:
            raise ValueError("image %s is %dx%d, over the %dx%d target" % (name, self.w, self.h, limit[0], limit[1]))
        old = bpy.data.images.get(name)
        if old is not None:
            bpy.data.images.remove(old)
        im = bpy.data.images.new(name, self.w, self.h, alpha=alpha)
        if data:
            im.colorspace_settings.name = "Non-Color"
        im.pixels.foreach_set(np.ascontiguousarray(self.a[::-1]).ravel())
        im.update()
        im.pack()
        if sprite_sheet:
            im["cpm_sprite_sheet"] = True
        return im


class SpriteSheet:
    """`frames` frames of fw x fh texels side by side in one canvas, frame 0 at the left.

    `frame(i)` is a Canvas that draws straight into frame i (a numpy view). The hologram
    material (`materials.hologram`) plays the frames with a keyframed index.
    """

    def __init__(self, fw, fh, frames, fill=(0.0, 0.0, 0.0, 0.0)):
        if fw * frames > SHEET_MAX[0] or fh > SHEET_MAX[1]:
            raise ValueError("sheet %dx%d over the %dx%d target" % (fw * frames, fh, SHEET_MAX[0], SHEET_MAX[1]))
        self.fw, self.fh, self.frames = int(fw), int(fh), int(frames)
        self.canvas = Canvas(self.fw * self.frames, self.fh, fill)

    def frame(self, i):
        """Frame i as a Canvas sharing the sheet's memory."""
        if not 0 <= i < self.frames:
            raise IndexError("frame %d of %d" % (i, self.frames))
        return Canvas(0, 0, data=self.canvas.a[:, i * self.fw:(i + 1) * self.fw])

    def to_image(self, name):
        """The packed sheet image (marked `cpm_sprite_sheet`, `cpm_frames`)."""
        im = self.canvas.to_image(name, sprite_sheet=True)
        im["cpm_frames"] = self.frames
        return im


def text_size(s, scale=1, spacing=1, line_gap=2):
    """(width, height) in texels that `Canvas.text` covers for s."""
    lines = s.split("\n")
    w = max(len(ln) for ln in lines) * (font.GLYPH_W + spacing) * scale - spacing * scale
    h = len(lines) * (font.GLYPH_H + line_gap) * scale - line_gap * scale
    return max(w, 0), max(h, 0)


def texels_for(metres, density=TEXEL_DENSITY):
    """How many texels a length in metres takes at a density (at least 1)."""
    return max(1, int(round(metres * density)))
