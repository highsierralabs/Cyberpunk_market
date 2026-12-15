"""Old monitors and small screens with animated pixel pictures: static, boot text, colour
bars, an oscilloscope trace, a hex dump, an invented advert, a disk scan, a NO SIGNAL card,
a scrolling grid and a camera view. Each picture is a sprite sheet (`core.pixel.SpriteSheet`)
played by `core.materials.screen`, which keys its frame index with a Cycles modifier over the
loop (no Python). Each sheet gets several materials whose sequences start at different
frames, so neighbouring monitors do not play in step.
"""
import math

import numpy as np

from cpm.core import font, materials, pixel, scene as cscene
from . import mesh

FW, FH = 48, 36
"""A screen frame's size in texels (4:3)."""


def _frame(sheet, i, bg):
    f = sheet.frame(i)
    f.fill(bg)
    return f


def _scan(f, alpha=0.25):
    for y in range(0, f.h, 2):
        f.rect(0, y, f.w, 1, (0.0, 0.0, 0.0, alpha))
    return f


def sheet_static(seed=1):
    """Grey snow with a rolling bar: 8 frames."""
    s = pixel.SpriteSheet(FW, FH, 8, (0, 0, 0, 1))
    rng = np.random.default_rng(seed)
    for i in range(8):
        f = s.frame(i)
        v = rng.random((FH, FW)).astype(np.float32)
        v = (v * 0.8 + 0.1)
        f.a[..., 0] = v * 0.85
        f.a[..., 1] = v * 0.9
        f.a[..., 2] = v
        f.a[..., 3] = 1.0
        y = (i * 5) % FH
        f.rect(0, y, FW, 4, (1.0, 1.0, 1.0, 0.35))
    return s, 2


BOOT_LINES = ("SYS 2.07", "MEM 640K", "  OK", "HDD0 ....", " OK", "NET ----", "LOAD 7%",
              "LOAD 54%", "LOAD 99%", "READY_", "", "")


def sheet_boot(color="screen_green"):
    """Boot text typed out a line a frame, then a blinking prompt: 12 frames."""
    s = pixel.SpriteSheet(FW, FH, 12, (0, 0, 0, 1))
    for i in range(12):
        f = _frame(s, i, "#031208" if color == "screen_green" else "#140c02")
        lines = [ln for ln in BOOT_LINES[:min(i + 1, 10)]][-4:]
        for k, ln in enumerate(lines):
            f.text(ln[:7], 2, 1 + k * 9, color)
        if i >= 10 and i % 2 == 0:
            f.rect(2, 30, 5, 5, color)
        _scan(f, 0.3)
    return s, 6


def sheet_bars():
    """Colour bars with a rolling dark band: 8 frames."""
    s = pixel.SpriteSheet(FW, FH, 8, (0, 0, 0, 1))
    cols = ("#c8c8c8", "#c8c800", "#00c8c8", "#00c800", "#c800c8", "#c80000", "#0000c8")
    for i in range(8):
        f = _frame(s, i, "#000000")
        bw = FW / 7.0
        for k, c in enumerate(cols):
            f.rect(int(k * bw), 0, int(bw) + 1, 26, c)
        for k in range(4):
            f.rect(k * 12, 26, 12, 10, ("#101020", "#e8e8e8", "#200a30", "#000000")[k])
        f.rect(0, (i * 9) % FH, FW, 3, (0.0, 0.0, 0.0, 0.5))
    return s, 3


def sheet_scope():
    """A green oscilloscope trace on a grid, its phase moving: 12 frames."""
    s = pixel.SpriteSheet(FW, FH, 12, (0, 0, 0, 1))
    for i in range(12):
        f = _frame(s, i, "#020a04")
        for x in range(0, FW, 8):
            f.rect(x, 0, 1, FH, "#0a2a12")
        for y in range(0, FH, 6):
            f.rect(0, y, FW, 1, "#0a2a12")
        prev = None
        for x in range(FW):
            y = int(FH / 2 + 11 * math.sin(2 * math.pi * (x / 24.0 + i / 12.0)) * (0.6 + 0.4 * math.sin(x / 7.0)))
            if prev is not None:
                f.line(x - 1, prev, x, y, "screen_green")
            prev = y
    return s, 2


def sheet_hex(seed=3):
    """An amber hex dump scrolling up a line a frame: 12 frames."""
    s = pixel.SpriteSheet(FW, FH, 12, (0, 0, 0, 1))
    rng = np.random.default_rng(seed)
    rows = ["".join("0123456789ABCDEF"[int(x)] for x in rng.integers(0, 16, 7)) for _ in range(16)]
    for i in range(12):
        f = _frame(s, i, "#120800")
        for k in range(4):
            f.text(rows[(i + k) % 16], 2, 1 + k * 9, "screen_amber")
        _scan(f, 0.3)
    return s, 3


def sheet_ad():
    """An invented advert, blinking: SALE and glyphs, magenta and cyan: 6 frames."""
    s = pixel.SpriteSheet(FW, FH, 6, (0, 0, 0, 1))
    for i in range(6):
        on = i % 2 == 0
        f = _frame(s, i, "#14001e" if on else "#001418")
        f.text("SALE", 12, 3, "neon_pink" if on else "neon_cyan")
        f.text("-50%", 12, 13, "neon_yellow")
        f.text(font.kana(4, 7 + i // 2), 12, 25, "neon_cyan" if on else "neon_pink")
        f.rect(0, 0, FW, FH, "neon_magenta" if on else "neon_cyan", outline=True)
    return s, 8


def sheet_disk():
    """A disk scan: a bar filling, sector blocks turning from grey to cyan: 16 frames."""
    s = pixel.SpriteSheet(FW, FH, 16, (0, 0, 0, 1))
    for i in range(16):
        f = _frame(s, i, "#000a30")
        f.text("SCAN", 2, 1, "#c8d8ff")
        for k in range(40):
            x, y = 2 + (k % 10) * 4, 11 + (k // 10) * 4
            done = k < i * 40 // 15
            f.rect(x, y, 3, 3, "neon_cyan" if done else "#2a3050")
            if k == 13 and done:
                f.rect(x, y, 3, 3, "neon_red")
        f.rect(2, 29, 44, 5, "#2a3050").rect(2, 29, max(1, i * 44 // 15), 5, "neon_cyan")
    return s, 6


def sheet_nosignal():
    """A blue NO SIGNAL card whose text drifts: 12 frames."""
    s = pixel.SpriteSheet(FW, FH, 12, (0, 0, 0, 1))
    for i in range(12):
        f = _frame(s, i, "#0a1a8a")
        x = int(1 + 10 * (0.5 + 0.5 * math.sin(2 * math.pi * i / 12)))
        y = int(4 + 16 * (0.5 + 0.5 * math.cos(2 * math.pi * i / 12)))
        f.text("NO", x + 12, y, "#e8f0ff").text("SIGNAL", x, y + 9, "#e8f0ff")
    return s, 4


def sheet_grid():
    """A magenta perspective grid scrolling toward the viewer under a striped sun: 8 frames."""
    s = pixel.SpriteSheet(FW, FH, 8, (0, 0, 0, 1))
    for i in range(8):
        f = _frame(s, i, "#0a0214")
        for y in range(4, 16):
            w = int(math.sqrt(max(0, 64 - (y - 14) ** 2 * 0.9)) * 1.6)
            if y % 3 != 0:
                f.rect(24 - w, y, 2 * w, 1, "neon_orange" if y > 9 else "neon_yellow")
        f.rect(0, 16, FW, 1, "neon_magenta")
        for k in range(8):
            z = (k + i / 8.0) / 8.0
            y = int(16 + 20 * z * z)
            f.rect(0, y, FW, 1, "neon_magenta")
        for k in range(-6, 7):
            f.line(24 + k * 2, 16, 24 + k * 12, 35, "neon_magenta")
    return s, 3


def sheet_cam():
    """A grey camera view of the alley with a red REC dot and a running counter: 6 frames."""
    s = pixel.SpriteSheet(FW, FH, 6, (0, 0, 0, 1))
    for i in range(6):
        f = _frame(s, i, "#101214")
        f.rect(0, 0, 14, 36, "#202428").rect(34, 0, 14, 36, "#1a1e22")
        f.line(14, 36, 22, 14, "#3a3e44").line(34, 36, 26, 14, "#3a3e44")
        f.rect(16 + i % 3, 20, 3, 8, "#50545a").rect(24 - i % 2, 18, 2, 9, "#46494e")
        if i % 2 == 0:
            f.rect(2, 2, 3, 3, "neon_red")
        f.text("0%d" % (i + 1), 32, 2, "#c8c8c8")
        _scan(f, 0.25)
    return s, 12


SHEETS = (("static", sheet_static), ("boot_g", lambda: sheet_boot("screen_green")),
          ("boot_a", lambda: sheet_boot("screen_amber")), ("bars", sheet_bars), ("scope", sheet_scope),
          ("hex", sheet_hex), ("ad", sheet_ad), ("disk", sheet_disk), ("nosignal", sheet_nosignal),
          ("grid", sheet_grid), ("cam", sheet_cam))
"""The screen pictures: name to a function giving (SpriteSheet, hold)."""


class Screens:
    """The screen materials: for each picture, `variants` materials whose sequences start at
    different frames. `pick(rng, prefer)` gives one."""

    def __init__(self, ctx, variants=3, strength=1.6):
        self.ctx = ctx
        self.mats = {}
        for name, fn in SHEETS:
            sheet, hold = fn()
            img = sheet.to_image(ctx.name("screen.%s" % name))
            n = sheet.frames
            out = []
            for v in range(variants):
                off = (v * n) // variants
                seq = [(k + off) % n for k in range(n)]
                out.append(materials.screen(ctx.name("screen.%s.%d" % (name, v)), img, n, hold=hold, sequence=seq,
                                            strength=strength))
            self.mats[name] = out

    def pick(self, rng, prefer=None):
        """A screen material: of a picture from prefer (names) if given, else any."""
        names = list(prefer) if prefer else list(self.mats)
        name = names[rng.randrange(len(names))]
        lst = self.mats[name]
        return lst[rng.randrange(len(lst))]


def monitor(ctx, name, body_mat, body_img_size, screen_mat, location, rz, w=0.36, h=0.3, depth=0.36, flat=False):
    """A monitor standing at location (its base centre), screen toward local +Y turned by rz:
    a CRT (front box, tapered back) or, with flat, a thin panel on a foot. Tagged
    `cpm_screen`. The screen face has UVs 0..1."""
    if flat:
        v1, f1 = mesh.box_vf(w, 0.04, h, 0.0, 0.0, 0.06)
        v2, f2 = mesh.box_vf(0.05, 0.03, 0.06, 0.0, -0.01, 0.0)
        v3, f3 = mesh.box_vf(0.18, 0.12, 0.012, 0.0, -0.01, 0.0)
        sw, sh = w - 0.03, h - 0.03
        ys = 0.022
        v4 = [(-sw / 2, ys, 0.06 + 0.015), (sw / 2, ys, 0.06 + 0.015), (sw / 2, ys, 0.06 + 0.015 + sh),
              (-sw / 2, ys, 0.06 + 0.015 + sh)]
        V, F = mesh.merge((v1, f1), (v2, f2), (v3, f3), (v4, [(1, 0, 3, 2)]))
        fm = [0] * (len(F) - 1) + [1]
    else:
        V, F, fm = mesh.crt_vf(w, h, depth)
    regions = {"+y": (0, 0, 32, 32), "*": (0, 0, 32, 32)}
    o = mesh.atlas_mesh(ctx, name, V, F, [body_mat, screen_mat], regions, body_img_size, location, (0.0, 0.0, rz),
                        face_materials=fm)
    mesh.set_screen_uv(o, len(F) - 1)
    cscene.tag(o, "cpm_screen", True)
    return o
