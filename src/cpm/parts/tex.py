"""The parts module's pixel textures, drawn with `core.pixel.Canvas` (no file is read).

Each function returns a Canvas; `kinds`, `stalls` and `screens` turn them into packed images
named `parts.<...>`. Part atlases are small (16 to 64 texels a side) and their regions are
named in `ATLAS` (canvas texels x, y, w, h), which `kinds` hands to `mesh.atlas_uv`.
"""
import numpy as np

from cpm.core import font, pixel

C = pixel.Canvas

# ----------------------------------------------------------------------------- part atlases


def chip(seed=0):
    """A DIP chip: top 24x8 (black, notch, marking), sides 24x4 (silver legs), ends 8x4."""
    c = C(32, 16, "chip_black")
    c.rect(0, 0, 24, 8, "#141418").pixel(0, 3, "#3a3a44").pixel(0, 4, "#3a3a44")
    c.pixel(2, 1, "#9a9aa4")
    for i in range(4, 22, 2):
        c.pixel(i, 3, "#7a7a84")
    for i in range(6, 18, 3):
        c.pixel(i, 5, "#5a5a64")
    for i in range(0, 24, 3):
        c.rect(i + 1, 8, 1, 4, "solder").rect(i + 1, 8, 1, 1, "#d8dae0")
    c.rect(24, 8, 8, 4, "#101014")
    return c


def qfp():
    """A flat square chip: top 16x16 (dark, dot, text marks), sides 16x4 (silver pin rows)."""
    c = C(16, 20, "#1a1a20")
    c.rect(1, 1, 14, 14, "#22222a").pixel(3, 3, "#8a8a94")
    c.rect(4, 7, 8, 1, "#6a6a74").rect(5, 10, 6, 1, "#4a4a54")
    for i in range(0, 16, 2):
        c.rect(i, 16, 1, 4, "solder")
    return c


def cpu():
    """A processor: top 32x32 (green substrate, silver lid with invented marking), sides
    32x4 (green and gold)."""
    c = C(32, 36, "pcb_green")
    c.rect(0, 0, 32, 32, "#1d4a2c").rect(4, 4, 24, 24, "#a8adb6").rect(4, 4, 24, 1, "#d0d4dc")
    c.rect(4, 27, 24, 1, "#70747c").text("QX9", 8, 8, "#3a3c44").text("", 9, 17, "#50525a")
    for i in range(1, 31, 3):
        c.pixel(i, 1, "#c8a040").pixel(i, 30, "#c8a040")
    c.rect(0, 32, 32, 4, "#1d4a2c")
    for i in range(0, 32, 2):
        c.pixel(i, 34, "#c8a040")
    return c


def cap():
    """A capacitor: side 16x8 (sleeve with a stripe and print; tinted per instance), top 8x8
    (silver with a vent cross)."""
    c = C(16, 16, "#d8d8dc")
    c.rect(0, 0, 16, 8, "#e0e0e4").rect(11, 0, 3, 8, "#707078")
    for y in (2, 5):
        c.rect(2, y, 6, 1, "#a0a0a8")
    c.rect(0, 8, 8, 8, "#b8bcc4").line(1, 9, 6, 14, "#70747c").line(6, 9, 1, 14, "#70747c")
    return c


def ram():
    """A memory stick: top 64x12 (green board, eight chips, gold fingers), sides 64x4."""
    c = C(64, 16, "pcb_green")
    c.rect(0, 0, 64, 12, "#1f5a32")
    for i in range(8):
        c.rect(2 + i * 8, 2, 6, 5, "chip_black").pixel(3 + i * 8, 3, "#5a5a64")
    for i in range(1, 63, 2):
        c.rect(i, 9, 1, 3, "#d8b048")
    c.rect(30, 9, 2, 3, "#1f5a32")
    c.pixel(1, 1, "#e8e8e8").pixel(62, 1, "#e8e8e8")
    c.rect(0, 12, 64, 4, "#184a28")
    return c


def board(seed=0):
    """A circuit board: top 48x40 (traces, chips, parts, silk), sides 16x4."""
    rng = np.random.default_rng(seed)
    c = C(64, 40, "#1f5a32")
    c.rect(0, 0, 48, 40, "#1d5530").noise(0.06, seed=seed)
    for _ in range(26):
        x, y = int(rng.integers(1, 46)), int(rng.integers(1, 38))
        x2, y2 = int(rng.integers(1, 46)), int(rng.integers(1, 38))
        col = "#3f8a52" if rng.random() < 0.7 else "#b87333"
        c.line(x, y, x2, y, col).line(x2, y, x2, y2, col)
    for _ in range(5):
        w, h = int(rng.integers(5, 12)), int(rng.integers(4, 9))
        x, y = int(rng.integers(1, 47 - w)), int(rng.integers(1, 39 - h))
        c.rect(x, y, w, h, "chip_black").pixel(x + 1, y + 1, "#5a5a64")
    for _ in range(14):
        x, y = int(rng.integers(1, 46)), int(rng.integers(1, 38))
        c.rect(x, y, 2, 1, ("#2a6bff", "#ffe14a", "#c8c8d0", "#d42a1a", "#18181c")[int(rng.integers(0, 5))])
    for _ in range(10):
        c.pixel(int(rng.integers(1, 47)), int(rng.integers(1, 39)), "#e8e8e0")
    c.rect(0, 0, 48, 1, "#c8a040").rect(0, 39, 48, 1, "#c8a040")
    c.rect(48, 0, 16, 4, "#1a4a2a").rect(48, 2, 16, 1, "#c8a040")
    return c


def gpu():
    """A graphics card: top 48x24 (black shroud, two fans), sides 48x8 (board, gold
    fingers), ends 8x24 (a vented silver bracket)."""
    c = C(64, 32, "#18181c")
    c.rect(0, 0, 48, 24, "#30303a").rect(0, 0, 48, 1, "#4a4a54").rect(0, 23, 48, 1, "#16161c")
    for cx in (12, 35):
        for y in range(-9, 10):
            for x in range(-9, 10):
                r = (x * x + y * y) ** 0.5
                if r <= 9.2:
                    col = "#2a2a34" if r > 7.5 else ("#101014" if (x + y) % 3 == 0 else "#3a3a46")
                    if r <= 2.5:
                        col = "neon_red"
                    c.pixel(cx + x, 12 + y, col)
    c.rect(0, 24, 48, 8, "#1f5a32").rect(6, 30, 30, 2, "#d8b048")
    c.rect(48, 0, 8, 24, "#5a5e66")
    for y in range(2, 22, 3):
        c.rect(50, y, 4, 1, "#24262c")
    return c


def coil():
    """A cable coil: one 16x8 region, pale with darker bands, tinted per instance."""
    c = C(16, 8, "#e8e8ec")
    for x in range(0, 16, 4):
        c.rect(x, 0, 1, 8, "#b8b8c0")
    c.rect(0, 0, 16, 1, "#f8f8ff").rect(0, 7, 16, 1, "#a0a0a8")
    return c


def plug():
    """A connector: 16x16, a dark body with silver pins on one end."""
    c = C(16, 16, "#2a2a30")
    c.rect(0, 0, 16, 8, "#32323a").rect(2, 2, 12, 4, "#18181c")
    for x in range(3, 13, 2):
        c.pixel(x, 3, "solder").pixel(x, 4, "#d8dae0")
    c.rect(0, 8, 16, 8, "#26262c").rect(0, 11, 16, 1, "#3a3a44")
    return c


def drive():
    """A 3.5 inch drive: top 48x32 (silver lid, label with text lines, barcode), sides 48x8
    (black, screw holes), ends 16x8 (connector)."""
    c = C(64, 40, "#2a2c32")
    c.rect(0, 0, 48, 32, "#9ea3ac").noise(0.05, seed=3, region=(0, 0, 48, 32))
    c.rect(4, 4, 30, 22, "#bcb8a8").rect(4, 4, 30, 4, "#2a6bff")
    c.text("", 6, 10, "#202024")
    for y in (19, 21):
        c.rect(6, y, 22, 1, "#606064")
    for x in range(6, 28, 2):
        c.rect(x, 23, 1, 2, "#202024")
    c.rect(38, 4, 6, 6, "#7a7e86").rect(39, 5, 4, 4, "#b8bcc4")
    for p in ((1, 1), (46, 1), (1, 30), (46, 30)):
        c.pixel(p[0], p[1], "#50545c")
    c.rect(0, 32, 48, 8, "#1e2026")
    for x in (6, 22, 40):
        c.pixel(x, 35, "#6a6e76")
    c.rect(48, 32, 16, 8, "#18181c").rect(50, 34, 10, 2, "#d8b048")
    return c


def fan():
    """A case fan: top 32x32 (black frame, blades round a hub), sides 32x8."""
    c = C(32, 40, "#16161a")
    c.rect(0, 0, 32, 32, "#1a1a20")
    for y in range(-14, 15):
        for x in range(-14, 15):
            r = (x * x + y * y) ** 0.5
            if r <= 14:
                ang = np.arctan2(y, x)
                blade = (np.sin(ang * 7 + r * 0.25) > 0.1)
                col = "#30303a" if blade else "#0c0c10"
                if r <= 4:
                    col = "#40404c" if r > 2 else "#8a8a94"
                c.pixel(16 + x, 16 + y, col)
    for p in ((2, 2), (29, 2), (2, 29), (29, 29)):
        c.rect(p[0], p[1], 2, 2, "#5a5a64")
    c.rect(0, 32, 32, 8, "#1c1c22").rect(0, 35, 32, 1, "#2a2a32")
    return c


def keyboard(seed=0):
    """A keyboard: top 64x24 (rows of keycaps), sides 64x6. Pale, tinted per instance."""
    c = C(64, 32, "#cfc8b4")
    c.rect(0, 0, 64, 24, "#c8bfa6")
    for r in range(5):
        y = 2 + r * 4
        x = 2 + (r % 2)
        while x < 60:
            w = 3 if not (r == 4 and 18 < x < 40) else 20
            if x + w > 62:
                break
            c.rect(x, y, w, 3, "#e4dcc8").rect(x, y + 2, w, 1, "#a8a08c")
            x += w + 1
    c.rect(52, 2, 9, 3, "#d8d0bc").pixel(54, 3, "#39ff7a")
    c.rect(0, 24, 64, 8, "#b8b09a").rect(0, 24, 64, 1, "#d8d0bc")
    return c


def psu():
    """A power supply: top 32x32 (vent grille), sides 32x16 (a sticker), ends 16x16 (fan)."""
    c = C(48, 48, "#7a7e86")
    c.rect(0, 0, 32, 32, "#8a8e96")
    for y in range(2, 30, 3):
        for x in range(2, 30, 3):
            c.pixel(x, y, "#3a3c42")
    c.rect(0, 32, 32, 16, "#6e727a").rect(4, 35, 14, 9, "#e0c040").text("", 6, 36, "#202024")
    c.rect(32, 0, 16, 16, "#2a2c32")
    for y in range(-6, 7):
        for x in range(-6, 7):
            if x * x + y * y <= 36 and (x + y) % 2 == 0:
                c.pixel(40 + x, 8 + y, "#5a5e66")
    return c


def lcd():
    """A small display module: top 32x24 (board, teal glass with pixel text), sides 32x4."""
    c = C(32, 28, "#1f5a32")
    c.rect(0, 0, 32, 24, "#1d5530").rect(2, 3, 28, 15, "#0d2a2c").rect(3, 4, 26, 13, "#1a5a58")
    c.text("12", 4, 6, "#7affe8").rect(18, 7, 8, 1, "#7affe8")
    for x in range(4, 28, 3):
        c.pixel(x, 21, "#d8b048")
    c.rect(0, 24, 32, 4, "#184a28")
    return c


def ictube():
    """A component tube: side 64x8 (pale translucent plastic with chips inside), ends 8x8
    (a coloured plug)."""
    c = C(72, 8, "#c8d8e0")
    c.rect(0, 0, 64, 8, "#b8ccd8").rect(0, 1, 64, 1, "#e8f4ff")
    for x in range(3, 61, 6):
        c.rect(x, 3, 4, 3, "#202028").pixel(x, 6, "solder")
    c.rect(64, 0, 8, 8, "#2fb04a")
    return c


def handheld():
    """An old handheld: top 32x48 (body, green screen, buttons), sides 32x8. Pale, tinted per
    instance."""
    c = C(32, 56, "#d0ccc0")
    c.rect(0, 0, 32, 48, "#d8d4c8").rect(3, 3, 26, 22, "#50524a").rect(5, 5, 22, 18, "#7a9a3a")
    c.rect(7, 8, 6, 3, "#3a5a1a").rect(14, 14, 8, 2, "#3a5a1a")
    c.rect(4, 32, 9, 3, "#3a3a40").rect(7, 29, 3, 9, "#3a3a40")
    c.rect(19, 30, 4, 4, "neon_red").rect(24, 34, 4, 4, "neon_red")
    c.rect(0, 48, 32, 8, "#c0bcb0")
    return c


# ----------------------------------------------------------------------------- bins, furniture


def crate():
    """A plastic crate side: 32x32, pale (tinted per object) with a grid of holes and a rim."""
    c = C(32, 32, "#d8d8dc")
    c.rect(0, 0, 32, 3, "#f0f0f4").rect(0, 29, 32, 3, "#b8b8c0")
    for y in range(6, 27, 5):
        for x in range(3, 29, 5):
            c.rect(x, y, 3, 3, "#58585e")
    c.noise(0.06, seed=7)
    return c


def tray():
    """A parts tray: 32x32 of pink anti-static foam with a faint grid, so dark chips show."""
    c = C(32, 32, "#b86a8a")
    for i in range(0, 32, 8):
        c.rect(i, 0, 1, 32, "#9a5070").rect(0, i, 32, 1, "#9a5070")
    return c.noise(0.08, seed=5)


def cardboard(seed=0, label=""):
    """A cardboard box side: 32x32, brown with tape and a marker label."""
    c = C(32, 32, "#8a6a42").noise(0.08, seed=seed)
    c.rect(0, 13, 32, 5, "#b89a6a").rect(0, 13, 32, 1, "#c8aa7a")
    if label:
        c.text(label[:5], 2, 22, "#1a1a1a")
    return c


def junk(seed=0):
    """The heap under the parts: 64x64 of tiny part colours on dark."""
    rng = np.random.default_rng(seed)
    c = C(64, 64, "#121216")
    cols = ["#1f5a32", "#18181c", "#a8aab0", "#b87333", "#2a2c32", "#c8bfa6", "#1d5530", "#7a1f2a",
            "#2a6bff", "#e0c040", "#3a3a44", "#8a8e96"]
    for _ in range(420):
        w, h = int(rng.integers(1, 5)), int(rng.integers(1, 4))
        if rng.random() < 0.5:
            w, h = h, w
        c.rect(int(rng.integers(0, 64)), int(rng.integers(0, 64)), w, h, cols[int(rng.integers(0, len(cols)))])
    return c


def drawers():
    """A small-parts drawer cabinet front: 32x32, beige frame with 4x6 drawers and labels."""
    c = C(32, 32, "#b8b0a0")
    for r in range(6):
        for k in range(4):
            x, y = 1 + k * 8, 1 + r * 5
            c.rect(x, y, 7, 4, "#d8d4c8").rect(x + 2, y + 1, 3, 1, "#f0ecd8").rect(x + 3, y + 3, 1, 1, "#504c44")
    return c


def steel():
    """Shelving steel: 32x32, dark blue-grey with a row of slots."""
    c = C(32, 32, "#3a4048").noise(0.1, seed=2)
    for y in range(2, 32, 4):
        c.rect(1, y, 1, 2, "#14161a").rect(17, y, 1, 2, "#14161a")
    return c


def plywood():
    """A worn table top: 64x64 plywood, grain and stains."""
    c = C(64, 64, "#6a5236").noise(0.04, seed=4)
    rng = np.random.default_rng(9)
    for _ in range(40):
        y = int(rng.integers(0, 64))
        c.rect(int(rng.integers(0, 50)), y, int(rng.integers(8, 30)), 1, "#5e482e")
    for _ in range(6):
        c.rect(int(rng.integers(0, 60)), int(rng.integers(0, 60)), 3, 2, "#4e3a24")
    return c


def mat_top():
    """A green rubber work mat: 64x64 with a faint grid (the repair bench)."""
    c = C(64, 64, "#1f4a3a").noise(0.05, seed=6)
    for i in range(0, 64, 8):
        c.rect(i, 0, 1, 64, "#2a5a48").rect(0, i, 64, 1, "#2a5a48")
    return c


def tarp(color, seed=0):
    """A plastic tarp: 64x64 of `color` with seams, grommets and grime."""
    c = C(64, 64, color).noise(0.12, seed=seed)
    c.rect(0, 31, 64, 2, (0.0, 0.0, 0.0, 0.35))
    c.rect(31, 0, 1, 64, (0.0, 0.0, 0.0, 0.25))
    c.dither((0.0, 0.0, 0.0, 1.0), 0.06, seed=seed + 1)
    return c


def corrugated():
    """Corrugated sheet metal: 32x32, grey ridges with rust."""
    c = C(32, 32, "#5a5e66")
    for x in range(0, 32, 4):
        c.rect(x, 0, 2, 32, "#70747c").rect(x + 2, 0, 1, 32, "#3a3e44")
    c.dither("rust", 0.12, seed=12).noise(0.08, seed=13)
    return c


def pegboard():
    """Pegboard: 32x32 brown with a hole grid."""
    c = C(32, 32, "#7a6448").noise(0.06, seed=14)
    for y in range(2, 32, 4):
        for x in range(2, 32, 4):
            c.pixel(x, y, "#2a2018")
    return c


def cloth(color, seed=0):
    """A table skirt: 32x32 cloth of `color` with folds."""
    c = C(32, 32, color).noise(0.1, seed=seed)
    for x in range(0, 32, 6):
        c.rect(x, 0, 1, 32, (0.0, 0.0, 0.0, 0.3))
    return c


def metal_case():
    """An opened computer case: 64x64, grey outside (top 32x32 board inside)."""
    c = C(64, 64, "#7a7e86").noise(0.06, seed=15)
    c.rect(0, 0, 32, 32, "#1d5530")
    b = board(seed=31)
    c.stamp(C(0, 0, data=b.a[4:36, 4:36].copy()), 0, 0)
    c.rect(4, 4, 8, 8, "#a8adb6").rect(5, 5, 6, 6, "#70747c")
    return c


# ----------------------------------------------------------------------------- tags and signs

TAG_TEXTS = ("5CR", "2CR", "10", "1/3", "50", "FIX", "OK", "3CR", "20", "9", "", "1CR",
             "8CR", "4/10", "NEW", "15")


def tags():
    """The price tags' atlas: 64x64, 16 tags of 16x16 (each 15x10 used), dark text on white,
    yellow, pink or green card."""
    c = C(64, 64, "#000000")
    cards = ("#f0ece0", "#f0e060", "#ff9ad8", "#a8f0a0")
    for i, t in enumerate(TAG_TEXTS):
        x, y = (i % 4) * 16, (i // 4) * 16
        c.rect(x, y, 16, 11, cards[i % 4]).rect(x, y + 10, 16, 1, "#9a968a")
        w = pixel.text_size(t)[0]
        c.text(t, x + max(0, (16 - w) // 2), y + 2, "#18181c")
    return c


def tag_region(i):
    """The atlas region (x, y, w, h) of tag i."""
    i %= len(TAG_TEXTS)
    return ((i % 4) * 16, (i // 4) * 16, 16, 11)


SIGN_TEXTS = {
    "chips": ("CHIPS", "1CR"),
    "boards": ("BOARDS", ""),
    "cables": ("CABLE", "2CR/M"),
    "screens": ("SCREENS", ""),
    "repair": ("FIX IT", ""),
    "drives": ("DRIVES", "TB 9CR"),
}


def placard(sub, color):
    """A stall's cardboard placard: 64x32, the stall's wares in marker, a price."""
    a, b = SIGN_TEXTS[sub]
    c = C(64, 32, "#c8a878").noise(0.06, seed=len(a))
    c.rect(0, 0, 64, 2, "#9a7a4a").rect(0, 30, 64, 2, "#9a7a4a")
    w = pixel.text_size(a)[0]
    c.text(a, max(1, (64 - w) // 2), 4, color)
    w = pixel.text_size(b)[0]
    c.text(b, max(1, (64 - w) // 2), 18, "#18181c")
    return c


def kana_label(n, seed):
    """n invented glyphs (for labels)."""
    return font.kana(n, seed)
