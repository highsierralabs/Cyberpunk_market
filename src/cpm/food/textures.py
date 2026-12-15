"""The food stalls' pixel textures, drawn with `core.pixel`, and the materials that wear
them. `mat(ctx, key)` makes (or returns) the material `food.<key>`; every image is
`food.<key>` too, made once per build, and sampled Closest by the kit's image nodes.

Kinds: "surface" (a Principled surface), "metal" (a metallic surface), "emit" (a glowing
picture: menus, light boxes), "glow" (a surface that also glows by its own image: coals, lit
liquid), "fit" (a surface whose texture spans each face once: labels, printed boards),
"plain" (a flat colour, for parts too small to show a texel). Menus and name boards are
drawn per stall by `menu_board` and `name_board`.

All names and words are invented; the glyphs are the kit's Latin capitals and its invented
kana-like set (`core.font`).
"""
import bpy
import numpy as np

from cpm.core import font, materials, palette
from cpm.core.pixel import Canvas


def _rng(seed):
    return np.random.default_rng(seed)


def _jit(c, rng, amt=0.06):
    r, g, b = palette.srgb(c) if isinstance(c, str) else c[:3]
    f = 1.0 + amt * (2 * rng.random() - 1)
    return (min(1.0, r * f), min(1.0, g * f), min(1.0, b * f))


def _dark(c, f):
    r, g, b = palette.srgb(c) if isinstance(c, str) else c[:3]
    return (r * f, g * f, b * f)


# ----------------------------------------------------------------------------- structure


def stripes(c1, c2, seed):
    """Awning canvas: stripes running from the wall to the aisle (along d), faded, with rain
    streaks and soot. 64 x 64 at 32 a metre: 25 cm stripes."""
    rng = _rng(seed)
    c = Canvas(64, 64, c1)
    for k in range(0, 64, 16):
        c.rect(k, 0, 8, 64, c2)
    c.noise(0.10, seed=seed + 1)
    for _ in range(10):
        x = int(rng.integers(64))
        c.rect(x, 0, 1, int(rng.integers(20, 64)), (0.0, 0.0, 0.0, 0.18))
    c.dither("#1a1410", 0.12, seed=seed + 2, region=(0, 0, 64, 64))
    return c


def corrugated(col, seed):
    """Corrugated sheet: 2-texel ribs, rust blooms and a paint edge."""
    rng = _rng(seed)
    c = Canvas(32, 32, col)
    for x in range(0, 32, 4):
        c.rect(x, 0, 2, 32, _dark(col, 0.72))
        c.rect(x + 2, 0, 1, 32, _jit(col, rng, 0.1))
    c.noise(0.08, seed=seed)
    for _ in range(5):
        x, y = int(rng.integers(32)), int(rng.integers(32))
        c.rect(x, y, int(rng.integers(2, 6)), int(rng.integers(2, 8)), (0.42, 0.22, 0.13, 0.7))
    return c


def tarp(col, seed):
    """Plastic tarp: woven noise, creases, a grommet row along one edge."""
    rng = _rng(seed)
    c = Canvas(64, 64, col)
    c.noise(0.12, seed=seed)
    for _ in range(6):
        y = int(rng.integers(64))
        c.line(0, y, 63, int(np.clip(y + rng.integers(-8, 9), 0, 63)), _dark(col, 0.7))
    for x in range(4, 64, 16):
        c.rect(x, 2, 2, 2, "#c8ccd0")
    c.dither(_dark(col, 0.6), 0.10, seed=seed + 1)
    return c


def timber():
    """Weathered planks with dark gaps and grain."""
    rng = _rng(21)
    c = Canvas(64, 64, "warm_wood_dark")
    for k in range(8):
        c.rect(0, k * 8, 64, 7, _jit("#5e3a22", rng, 0.12))
        for _ in range(4):
            y = k * 8 + int(rng.integers(7))
            c.rect(int(rng.integers(40)), y, int(rng.integers(8, 24)), 1, "#3a2414")
    c.noise(0.08, seed=22)
    return c


def stainless():
    """Brushed stainless: horizontal streaks, a few scratches."""
    rng = _rng(31)
    c = Canvas(32, 32, "#8a9098")
    for y in range(32):
        c.rect(0, y, 32, 1, _jit("#8a9098", rng, 0.07))
    for _ in range(6):
        x, y = int(rng.integers(32)), int(rng.integers(32))
        c.line(x, y, min(31, x + int(rng.integers(3, 10))), y, "#b8bec6")
    return c


def plywood():
    """A plywood counter front plastered with stickers and kana handbills."""
    rng = _rng(41)
    c = Canvas(64, 64, "#9a7a52")
    for y in range(0, 64, 3):
        c.rect(0, y, 64, 1, _jit("#8a6a44", rng, 0.08))
    c.noise(0.08, seed=42)
    cols = ["neon_pink", "neon_yellow", "neon_cyan", "cloth_white", "neon_green", "neon_red"]
    for k in range(9):
        w, h = int(rng.integers(6, 14)), int(rng.integers(5, 11))
        x, y = int(rng.integers(0, 64 - w)), int(rng.integers(0, 64 - h))
        col = cols[k % len(cols)]
        c.rect(x, y, w, h, _dark(col, 0.85))
        c.rect(x + 1, y + 1, w - 2, 1, "#202020")
    c.text(font.kana(3, seed=43), 6, 46, "#202020")
    c.dither("#2a1c10", 0.12, seed=44, region=(0, 48, 64, 16))
    return c


def tiles(col, seed, grime=0.12):
    """Small square tiles with grout a shade darker than the glaze, a few chipped, grime."""
    rng = _rng(seed)
    c = Canvas(32, 32, _dark(col, 0.62))
    for ty in range(8):
        for tx in range(8):
            c.rect(tx * 4, ty * 4, 3, 3, _jit(col, rng, 0.07))
    for _ in range(3):
        tx, ty = int(rng.integers(8)), int(rng.integers(8))
        c.pixel(tx * 4 + 1, ty * 4 + 1, _dark(col, 0.72))
    # T11: grime a shade, not half, darker: scattered half-dark texels inside 3-texel tiles read as
    # a QR code on the wok stall's back wall at the close still's distance (P8)
    c.dither(_dark(col, 0.84), grime, seed=seed + 1)
    return c


def painted(col, seed, number=True):
    """Painted sheet metal: scratches, a rust band at the bottom, a faded stencilled number."""
    rng = _rng(seed)
    c = Canvas(64, 32, col)
    c.noise(0.10, seed=seed)
    for _ in range(8):
        x, y = int(rng.integers(64)), int(rng.integers(32))
        c.line(x, y, x + int(rng.integers(-3, 4)), y + int(rng.integers(1, 3)), _dark(col, 1.5))
    c.dither("#5a2e1a", 0.35, seed=seed + 1, region=(0, 26, 64, 6))
    if number:
        c.text(str(int(rng.integers(10, 99))), 46, 4, _dark(col, 1.6))
    return c


def shelf_back(col="#8a8676", seed=51):
    """The splash-back behind a stall: greasy tiles, soot along the top."""
    c = tiles(col, seed, grime=0.22)
    c.dither(_dark(col, 0.6), 0.3, seed=seed + 1, region=(0, 0, 32, 8))   # T11: soot a shade, not near-black
    return c


def crate(col, seed):
    """A plastic crate side: a grid of holes, a rim."""
    c = Canvas(16, 16, col)
    for y in range(3, 14, 4):
        for x in range(2, 14, 4):
            c.rect(x, y, 2, 2, _dark(col, 0.35))
    c.rect(0, 0, 16, 2, _dark(col, 1.15))
    c.noise(0.06, seed=seed)
    return c


# ----------------------------------------------------------------------------- cooking


def wok_steel():
    """A seasoned wok: dark steel with blue-bronze heat tint and burnt specks (T11: lifted from
    near-black so the flame lights its bowl and it reads as a wok, not a dark slab)."""
    c = Canvas(32, 32, "#34343c")
    c.dither("#5a5a8c", 0.22, seed=61)
    c.dither("#8a6232", 0.14, seed=62)
    c.noise(0.15, seed=63)
    return c


def bamboo():
    """Bamboo steamer slats: horizontal bands with dark joints."""
    rng = _rng(71)
    c = Canvas(32, 32, "bamboo")
    for y in range(0, 32, 4):
        c.rect(0, y, 32, 3, _jit("bamboo", rng, 0.12))
        c.rect(0, y + 3, 32, 1, "#6a4a22")
    for x in range(0, 32, 11):
        c.rect(x, 0, 1, 32, "#7a5a2a")
    return c


def bamboo_lid():
    """A steamer lid from above: woven checker."""
    c = Canvas(16, 16, "#a8824a")
    for y in range(16):
        for x in range(16):
            if (x // 2 + y // 2) % 2 == 0:
                c.pixel(x, y, "#c8a060")
    return c


def coals():
    """Glowing charcoal: black lumps with orange and yellow hearts."""
    c = Canvas(32, 32, "#1a0c06")
    c.dither("#5a1a06", 0.35, seed=81)
    c.dither("coal", 0.28, seed=82)
    c.dither("flame_orange", 0.14, seed=83)
    c.dither("neon_yellow", 0.04, seed=84)
    return c


def broth():
    """Broth from above: amber with fat dots, spring onion and chili flecks."""
    c = Canvas(16, 16, "broth")
    c.dither("#e8b060", 0.18, seed=91)
    c.dither("greens", 0.10, seed=92)
    c.dither("chili", 0.04, seed=93)
    return c


def noodles():
    """A tray of fresh noodles: tangled pale strands."""
    rng = _rng(95)
    c = Canvas(16, 16, "#b8a060")
    for _ in range(20):
        x, y = int(rng.integers(16)), int(rng.integers(16))
        c.line(x, y, x + int(rng.integers(-5, 6)), y + int(rng.integers(-3, 4)), "noodle")
    return c


def oil():
    """Hot oil: dark amber with bright bubbles."""
    c = Canvas(16, 16, "#7a4a0a")
    c.dither("#c88a1a", 0.20, seed=101)
    c.dither("#ffe08a", 0.06, seed=102)
    return c


def griddle_top():
    """A seasoned griddle plate: black-brown, oil sheen, scraped streaks."""
    rng = _rng(111)
    c = Canvas(32, 32, "#1c1814")
    for _ in range(14):
        y = int(rng.integers(32))
        c.line(int(rng.integers(8)), y, int(rng.integers(20, 32)), y, "#2e2620")
    c.dither("#4a3a28", 0.06, seed=112)
    return c


def grate():
    """A wire grate from above: thin bars over the coals' glow (cut-out)."""
    c = Canvas(16, 16, (0, 0, 0, 0))
    for x in range(0, 16, 3):
        c.rect(x, 0, 1, 16, "#2a2a2e")
    c.rect(0, 7, 16, 1, "#2a2a2e")
    return c


def liquid(col, seed):
    """A lit drink in a jar: the colour with bright bubbles (pearls at the bottom)."""
    c = Canvas(16, 32, col)
    c.dither(_dark(col, 1.3), 0.15, seed=seed)
    c.dither("#1a0c08", 0.6, seed=seed + 1, region=(0, 26, 16, 6))
    return c


def gas_label(col, seed):
    """A gas bottle: its colour, a white band and an invented kana warning."""
    c = Canvas(32, 32, col)
    c.noise(0.08, seed=seed)
    c.rect(0, 12, 32, 8, "cloth_white")
    c.text(font.kana(4, seed=seed), 3, 13, "#202020")
    c.dither("#3a2a1a", 0.2, seed=seed + 1, region=(0, 26, 32, 6))
    return c


def jar_label(seed):
    """Shelf jars: coloured contents behind glass, a paper label."""
    rng = _rng(seed)
    c = Canvas(16, 16, "#2a1c10")
    cols = ["chili", "greens", "egg", "soy", "broth", "tofu"]
    for x in range(0, 16, 4):
        c.rect(x, 0, 4, 16, cols[int(rng.integers(len(cols)))])
    c.rect(0, 6, 16, 4, "#e8e0cc")
    c.text(font.kana(1, seed=seed), 1, 4, "#202020")
    return c


def bun_tray():
    """A tray of white buns and pleated dumplings."""
    c = Canvas(16, 16, "#d8d0bc")
    for y in range(1, 16, 5):
        for x in range(1, 16, 5):
            c.rect(x, y, 4, 4, "rice")
            c.pixel(x + 1, y + 1, "#ffffff")
            c.pixel(x + 2, y + 3, "#b8ac94")
    return c


def skewer_tray():
    """Raw skewers on a steel tray: meat and peppers in rows."""
    c = Canvas(16, 16, "#9aa0a8")
    for y in range(1, 16, 3):
        c.rect(0, y, 16, 1, "bamboo")
        for x in range(2, 14, 3):
            c.rect(x, y - 1, 2, 2, "meat" if (x + y) % 2 else "greens")
    return c


def fried():
    """Fried things: golden lumps with dark edges."""
    c = Canvas(16, 16, "#c88a2a")
    c.dither("#8a5a1a", 0.3, seed=121)
    c.dither("#f0c060", 0.15, seed=122)
    return c


def greens():
    c = Canvas(16, 16, "greens")
    c.dither("#7ac04a", 0.3, seed=131)
    c.dither("#2a5a1a", 0.2, seed=132)
    return c


def chili():
    c = Canvas(16, 16, "chili")
    c.dither("#ff6a3a", 0.25, seed=141)
    c.dither("#6a1a10", 0.2, seed=142)
    return c


def meat():
    c = Canvas(16, 16, "meat")
    c.dither("#c86a4a", 0.25, seed=151)
    c.dither("#4a1a10", 0.2, seed=152)
    return c


def roast():
    """A roast duck's lacquered skin: deep red-brown, glossy highlights."""
    c = Canvas(16, 16, "#4a1c0c")
    c.dither("#6a2a10", 0.3, seed=161)
    c.dither("#a8602a", 0.05, seed=162)
    return c


def vinyl(col, seed):
    """A stool's vinyl seat: its colour with a stitched rim and a split."""
    c = Canvas(16, 16, col)
    c.rect(0, 0, 16, 16, _dark(col, 0.6), outline=True)
    c.noise(0.08, seed=seed)
    c.line(5, 6, 9, 8, _dark(col, 0.4))
    return c


def cups():
    """A paper cup sleeve: white with a coloured band and a kana mark."""
    c = Canvas(16, 16, "cloth_white")
    c.rect(0, 5, 16, 6, "neon_pink")
    c.text(font.kana(2, seed=171), 2, 5, "cloth_white")
    return c


def bowl_rim():
    """Ceramic bowls: white glaze with a blue rim band."""
    c = Canvas(16, 16, "#e4e0d8")
    c.rect(0, 0, 16, 3, "#2a4a8a")
    c.rect(0, 4, 16, 1, "#2a4a8a")
    return c


def lantern(col, seed):
    """A paper lantern: ribs and a kana glyph, glowing from inside."""
    c = Canvas(16, 32, col)
    for y in range(0, 32, 4):
        c.rect(0, y, 16, 1, _dark(col, 0.6))
    c.text(font.kana(1, seed=seed), 5, 12, "#2a0a0a")
    return c


def tube_light():
    """A fluorescent tube: cool white with a dark cap at each end."""
    c = Canvas(16, 4, "#e8f8ff")
    c.rect(0, 0, 2, 4, "#404040")
    c.rect(14, 0, 2, 4, "#404040")
    return c


# ----------------------------------------------------------------------------- menus and names

NAMES = {
    "wok": ("FIRE WOK", "WOK 77", "HOT PAN", "RED IRON"),
    "noodles": ("NOODLE 9", "MOON BOWL", "SLURP", "LONG BROTH"),
    "grill": ("SKEWER 5", "COAL BAR", "YAKI 3", "EMBER"),
    "steamer": ("BUN STACK", "DIM 8", "STEAM 4", "PUFF"),
    "griddle": ("FLAT TOP", "CREPE 2", "IRON PAN", "SIZZLE"),
    "fryer": ("DEEP GOLD", "CRISP 4", "FRY 6", "CRUNCH"),
    "drinks": ("NEON TEA", "COLD 24", "PEARL", "SIP SIP"),
}
"""Invented stall names, by sub-kind (no real brand)."""

KIND_COLOR = {"wok": "neon_red", "noodles": "neon_yellow", "grill": "neon_orange", "steamer": "neon_green",
              "griddle": "neon_pink", "fryer": "warm_amber", "drinks": "neon_cyan"}
"""Each sub-kind's signature colour (menus, name boards, bar strips)."""

ICONS = {
    "wok": ["..#..", ".###.", "#####", ".###.", "..#.."],
    "noodles": ["#.#.#", "#.#.#", "#####", ".###.", "..#.."],
    "grill": ["#####", ".#.#.", "#####", ".#.#.", "#####"],
    "steamer": [".###.", "#####", "#...#", "#####", ".###."],
    "griddle": [".....", "#####", "#####", ".#.#.", "....."],
    "fryer": ["#...#", "#####", "#.#.#", "#####", ".###."],
    "drinks": [".###.", ".#.#.", ".###.", ".###.", ".###."],
}


def _icon(c, rows, x, y, col):
    for r, row in enumerate(rows):
        for k, ch in enumerate(row):
            if ch == "#":
                c.pixel(x + k, y + r, col)


def menu_board(sub, name, seed):
    """A lit menu board, 96 x 64: the stall's name in its colour, then rows of invented kana
    dishes with prices and little pixel pictures, on a dark board."""
    rng = _rng(seed)
    col = KIND_COLOR[sub]
    c = Canvas(96, 64, "#0c0a10")
    c.rect(0, 0, 96, 12, _dark(col, 0.35))
    w = len(name) * 6 - 1
    c.text(name, max(1, (96 - w) // 2), 2, col)
    alt = ["neon_white", "warm_cream", col]
    for i in range(5):
        y = 15 + i * 9
        _icon(c, ICONS[sub], 3, y + 1, _dark(col, 0.9))
        c.text(font.kana(int(rng.integers(3, 6)), seed=seed + i), 11, y, alt[i % 2])
        price = "%d" % int(rng.integers(3, 29))
        c.text(price, 95 - len(price) * 6, y, "neon_yellow")
    c.rect(0, 0, 96, 64, _dark(col, 0.6), outline=True)
    return c


def name_board(sub, name, seed, lit):
    """A stall's name on its valance (128 x 16): the name and kana, on the awning's colour
    (printed) or dark (a light box)."""
    col = KIND_COLOR[sub]
    c = Canvas(128, 16, "#0c0a10" if lit else _dark(col, 0.45))
    w = len(name) * 6 - 1
    k = font.kana(3, seed=seed)
    c.text(name, 4, 4, col if lit else "cloth_white")
    c.text(k, 124 - 17, 4, "neon_white" if lit else _dark("cloth_white", 0.85))
    if w < 80:
        _icon(c, ICONS[sub], 4 + w + 6, 5, col if lit else "cloth_white")
    return c


def price_card(seed, col):
    """A small hand-written price card for the counter (16 x 12)."""
    c = Canvas(16, 12, "warm_cream")
    c.text(str(int(_rng(seed).integers(2, 9))), 5, 2, col)
    return c


# ----------------------------------------------------------------------------- materials

REGISTRY = {
    "timber": (timber, "surface", {"roughness": 0.85}),
    "stainless": (stainless, "metal", {"roughness": 0.3}),
    "plywood": (plywood, "surface", {"roughness": 0.8}),
    "tiles_teal": (lambda: tiles("tile_teal", 201), "surface", {"roughness": 0.35}),
    "tiles_white": (lambda: tiles("#a8a89e", 202), "surface", {"roughness": 0.35}),
    "tiles_red": (lambda: tiles("#8a2a2a", 203), "surface", {"roughness": 0.35}),
    "painted_green": (lambda: painted("paint_green", 211), "surface", {"roughness": 0.55}),
    "painted_red": (lambda: painted("paint_red", 212), "surface", {"roughness": 0.55}),
    "painted_blue": (lambda: painted("#2a3a5a", 213), "surface", {"roughness": 0.55}),
    "painted_yellow": (lambda: painted("#8a7a2a", 214), "surface", {"roughness": 0.55}),
    "shelf_back": (shelf_back, "surface", {"roughness": 0.4}),
    "splash_teal": (lambda: shelf_back("#3a6a64", 55), "surface", {"roughness": 0.4}),
    "splash_red": (lambda: shelf_back("#7a3a30", 57), "surface", {"roughness": 0.4}),
    "side_green": (lambda: painted("paint_green", 215, number=False), "surface", {"roughness": 0.55}),
    "side_red": (lambda: painted("paint_red", 216, number=False), "surface", {"roughness": 0.55}),
    "side_blue": (lambda: painted("#2a3a5a", 217, number=False), "surface", {"roughness": 0.55}),
    "awn_red": (lambda: stripes("#8a1a20", "#d8d0c0", 221), "surface", {"roughness": 0.35}),
    "awn_green": (lambda: stripes("#1f5a3a", "#d8d0c0", 222), "surface", {"roughness": 0.35}),
    "awn_blue": (lambda: stripes("#1a3a7a", "#c8c8c0", 223), "surface", {"roughness": 0.35}),
    "awn_yellow": (lambda: stripes("#b88a1a", "#2a2a2a", 224), "surface", {"roughness": 0.35}),
    "awn_pink": (lambda: stripes("#8a1a5a", "#e0d0d8", 225), "surface", {"roughness": 0.35}),
    "corr_rust": (lambda: corrugated("#6a4a3a", 231), "metal", {"roughness": 0.45}),
    "corr_teal": (lambda: corrugated("#2a5a5a", 232), "metal", {"roughness": 0.45}),
    "tarp_blue": (lambda: tarp("#1a4a9a", 241), "surface", {"roughness": 0.25}),
    "tarp_orange": (lambda: tarp("#b85a1a", 242), "surface", {"roughness": 0.25}),
    "tarp_green": (lambda: tarp("#2a6a3a", 243), "surface", {"roughness": 0.25}),
    "crate_red": (lambda: crate("#9a2020", 251), "surface", {"roughness": 0.5}),
    "crate_blue": (lambda: crate("#1a4aa0", 252), "surface", {"roughness": 0.5}),
    "crate_yellow": (lambda: crate("#c8a020", 253), "surface", {"roughness": 0.5}),
    "wok_steel": (wok_steel, "metal", {"roughness": 0.4}),
    "bamboo": (bamboo, "surface", {"roughness": 0.7}),
    "bamboo_lid": (bamboo_lid, "surface", {"roughness": 0.7}),
    "coals": (coals, "glow", {"strength": 3.0}),
    "broth": (broth, "surface", {"roughness": 0.08}),
    "noodles": (noodles, "surface", {"roughness": 0.6}),
    "oil": (oil, "surface", {"roughness": 0.05}),
    "griddle_top": (griddle_top, "metal", {"roughness": 0.25}),
    "grate": (grate, "cutout", {"roughness": 0.5}),
    "liq_pink": (lambda: liquid("#ff3aa0", 261), "glow", {"strength": 0.8, "roughness": 0.1}),
    "liq_green": (lambda: liquid("#3aff8a", 262), "glow", {"strength": 0.8, "roughness": 0.1}),
    "liq_amber": (lambda: liquid("#ffa020", 263), "glow", {"strength": 0.8, "roughness": 0.1}),
    "liq_violet": (lambda: liquid("#a04aff", 264), "glow", {"strength": 0.8, "roughness": 0.1}),
    "gas_red": (lambda: gas_label("#a81c1c", 271), "surface", {"roughness": 0.4}),
    "gas_blue": (lambda: gas_label("#1c4aa8", 272), "surface", {"roughness": 0.4}),
    "gas_yellow": (lambda: gas_label("#c8a01c", 273), "surface", {"roughness": 0.4}),
    "jars_a": (lambda: jar_label(281), "surface", {"roughness": 0.15}),
    "jars_b": (lambda: jar_label(282), "surface", {"roughness": 0.15}),
    "buns": (bun_tray, "surface", {"roughness": 0.7}),
    "skewers": (skewer_tray, "surface", {"roughness": 0.5}),
    "fried": (fried, "surface", {"roughness": 0.6}),
    "greens": (greens, "surface", {"roughness": 0.6}),
    "chili": (chili, "surface", {"roughness": 0.5}),
    "meat": (meat, "surface", {"roughness": 0.5}),
    "roast": (roast, "surface", {"roughness": 0.45}),
    "vinyl_red": (lambda: vinyl("#b01a1a", 291), "surface", {"roughness": 0.35}),
    "vinyl_teal": (lambda: vinyl("#1a8a8a", 292), "surface", {"roughness": 0.35}),
    "vinyl_yellow": (lambda: vinyl("#c8a01a", 293), "surface", {"roughness": 0.35}),
    "cups": (cups, "surface", {"roughness": 0.6}),
    "bowls": (bowl_rim, "surface", {"roughness": 0.2}),
    "lantern_red": (lambda: lantern("#d8281a", 301), "glow", {"strength": 1.6}),
    "lantern_amber": (lambda: lantern("#e88a1a", 302), "glow", {"strength": 1.6}),
    "tube_light": (tube_light, "emit", {"strength": 3.0}),
    "heat_lamp": (lambda: Canvas(4, 4, "#ff5a1a"), "emit", {"strength": 3.0}),
    "oil_hot": (oil, "glow", {"strength": 0.6, "roughness": 0.05}),
}

PLAIN = {
    "pipe": ("#3a4048", 0.45, 0.8),
    "pipe_red": ("#7a1a1a", 0.5, 0.3),
    "black": ("#101012", 0.6, 0.0),
    "burner": ("#1c1c20", 0.5, 0.6),
    "steel_dark": ("steel_dark", 0.4, 0.8),
    "aluminium": ("#a0a6ae", 0.3, 0.9),
    "copper": ("copper", 0.35, 0.9),
    "rubber": ("#141414", 0.8, 0.0),
    "hose": ("#2a2a2a", 0.6, 0.0),
    "wood_handle": ("warm_wood", 0.7, 0.0),
    "bamboo_stick": ("bamboo", 0.7, 0.0),
    "egg": ("egg", 0.4, 0.0),
    "rice": ("rice", 0.6, 0.0),
    "tofu": ("tofu", 0.5, 0.0),
    "soy_bottle": ("#2a1408", 0.15, 0.0),
    "chili_bottle": ("#c01a10", 0.2, 0.0),
    "oil_bottle": ("#c8a02a", 0.15, 0.0),
    "green_bottle": ("#1a5a2a", 0.15, 0.0),
    "cream": ("#e8e0cc", 0.6, 0.0),
    "plastic_white": ("#d8d8d4", 0.4, 0.0),
    "plastic_red": ("#b81a1a", 0.4, 0.0),
    "plastic_yellow": ("#e0b81a", 0.4, 0.0),
    "plastic_blue": ("#1a5ab8", 0.4, 0.0),
    "cord": ("#181818", 0.6, 0.0),
    "glass_dark": ("#20282c", 0.08, 0.0),
    "pancake": ("#d89a4a", 0.5, 0.0),
    "batter": ("#e8d090", 0.3, 0.0),
    "cloth_towel": ("#c8c0a8", 0.9, 0.0),
    "apron_hook": ("#5a5a5a", 0.4, 0.8),
}
"""Flat colours: key -> (colour, roughness, metallic)."""

_IMAGES = {}


def mat(ctx, key):
    """The material `food.<key>` (made on first use, its image drawn and packed once)."""
    name = ctx.name(key)
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    if key in PLAIN:
        col, rough, met = PLAIN[key]
        return materials.plain(name, col, roughness=rough, metallic=met)
    draw, kind, opt = REGISTRY[key]
    img = draw().to_image(name)
    return _make(name, img, kind, opt)


def _make(name, img, kind, opt):
    if kind == "surface":
        return materials.pixel_surface(name, img, roughness=opt.get("roughness", 0.7))
    if kind == "metal":
        return materials.metal(name, image=img, roughness=opt.get("roughness", 0.35))
    if kind == "emit":
        return materials.emissive_backdrop(name, img, strength=opt.get("strength", 1.0))
    if kind == "glow":
        return materials.pixel_surface(name, img, roughness=opt.get("roughness", 0.6), emission_image=img,
                                       emission_strength=opt.get("strength", 1.0))
    if kind == "cutout":
        return materials.pixel_surface(name, img, roughness=opt.get("roughness", 0.5), metallic=0.6, alpha=True)
    raise ValueError("unknown kind %r" % kind)


def picture(ctx, key, canvas, kind="emit", strength=1.4, roughness=0.6):
    """A material `food.<key>` wearing a canvas drawn for one stall (menus, name boards),
    its UVs fitted to each face (`food_fit`)."""
    name = ctx.name(key)
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    img = canvas.to_image(name)
    if kind == "emit":
        m = materials.emissive_backdrop(name, img, strength=strength)
    else:
        m = materials.pixel_surface(name, img, roughness=roughness)
    m["food_fit"] = True
    return m


def bulb(ctx, key="bulb", color="#ffc890", strength=8.0):
    """A glowing bulb (the module's own emission, not a sign's neon)."""
    name = ctx.name(key)
    m = bpy.data.materials.get(name)
    return m if m is not None else materials.neon(color, strength, name=name)
