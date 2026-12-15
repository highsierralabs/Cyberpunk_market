"""The buildings' pixel textures, drawn with `core.pixel.Canvas` (numpy only, no Blender).

Architecture is drawn at 32 texels a metre: a storey band of 256 x 96 is 8 m by one 3 m storey,
its bottom rows the slab line (box UVs put them on each floor); a ground band of 256 x 144 is
8 m by the 4.5 m ground storey. Room atlases are 256 x 256, sixteen 64 x 64 rooms (row-major,
cell 0 at the top left). Alpha cut-outs (railings, grilles, cages, laundry, posters, stains)
are transparent where nothing is drawn.

Helpers adapted from Cyberpunk_building (MIT), src/cpb/building/tex.py, 2026-12-14; the
textures themselves are new.
"""
import numpy as np

from cpm.core import font, pixel
from cpm.core.pixel import Canvas

CELL = 64
GRID = 4


def rgb(c):
    """(3,) float32 sRGB of a colour."""
    return np.array(pixel.color(c)[:3], np.float32)


def shade(c, k):
    """A colour scaled by k (clipped)."""
    r, g, b = pixel.color(c)[:3]
    return (min(1.0, r * k), min(1.0, g * k), min(1.0, b * k))


def blend(cv, x0, y0, x1, y1, c, alpha):
    """Blend colour c over a clipped region with alpha (a scalar or an array of the region's shape)."""
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(cv.w, int(x1)), min(cv.h, int(y1))
    if x1 <= x0 or y1 <= y0:
        return cv
    reg = cv.a[y0:y1, x0:x1, :3]
    a = np.asarray(alpha, np.float32)
    if a.ndim == 2:
        a = a[: y1 - y0, : x1 - x0][..., None]
    reg[...] = reg * (1 - a) + rgb(c) * a
    return cv


def streaks(cv, rng, n, c="stain", alpha=0.45, top=(0, 10), length=(10, 60), width=(1, 3), region=None):
    """Grime streaks running down from near the top of a region, fading as they go."""
    rx, ry, rw, rh = region or (0, 0, cv.w, cv.h)
    for _ in range(n):
        x = rx + int(rng.integers(0, max(1, rw)))
        y = ry + int(rng.integers(top[0], max(top[0] + 1, top[1])))
        ln = int(rng.integers(length[0], max(length[0] + 1, length[1])))
        w = int(rng.integers(width[0], width[1] + 1))
        a0 = alpha * (0.6 + 0.4 * rng.random())
        for k in range(ln):
            yy = y + k
            if yy >= ry + rh:
                break
            jit = 1 if rng.random() < 0.08 else 0
            blend(cv, x + jit, yy, x + jit + w, yy + 1, c, a0 * (1 - k / ln) ** 1.3)
    return cv


def mottle(cv, rng, amount=0.12, cell=4):
    """Low-frequency brightness variation in blocks of `cell` texels."""
    h, w = cv.h, cv.w
    f = 1.0 + amount * (2 * rng.random((h // cell + 1, w // cell + 1)).astype(np.float32) - 1)
    f = np.repeat(np.repeat(f, cell, 0), cell, 1)[:h, :w]
    cv.a[..., :3] = np.clip(cv.a[..., :3] * f[..., None], 0, 1)
    return cv


def speckle(cv, rng, c, density, region=None):
    """Random single texels of a colour."""
    return cv.dither(c, density, seed=int(rng.integers(1 << 30)), region=region)


def crack(cv, rng, x, y, steps, c="stain"):
    """A random-walk crack line."""
    for _ in range(steps):
        cv.pixel(x, y, c)
        x += int(rng.integers(-1, 2))
        y += 1 if rng.random() < 0.7 else 0
    return cv


def _slab(cv, rng, base, rows=10):
    """The floor's slab line across the bottom rows of a storey band."""
    h = cv.h
    cv.rect(0, h - rows, cv.w, rows, shade(base, 0.8))
    cv.rect(0, h - rows, cv.w, 1, shade(base, 0.5))
    cv.rect(0, h - 1, cv.w, 1, shade(base, 0.55))
    cv.noise(0.12, seed=int(rng.integers(1 << 30)), region=(0, h - rows, cv.w, rows))
    streaks(cv, rng, 24, "#0e0f12", 0.5, top=(h - rows, h - rows + 1), length=(3, rows), region=(0, h - rows, cv.w, rows))
    return cv


def _tiles(cv, rng, tw, th, base, alt, grout, alt_share=0.18, tone=0.06):
    h, w = cv.h, cv.w
    yy, xx = np.mgrid[0:h, 0:w]
    tx, ty = xx // tw, yy // th
    t = rng.normal(0, tone, (h // th + 1, w // tw + 1)).astype(np.float32)
    pick = rng.random((h // th + 1, w // tw + 1)) < alt_share
    col = np.where(pick[ty, tx][..., None], rgb(alt), rgb(base)) * (1 + t[ty, tx][..., None])
    g = (xx % tw == tw - 1) | (yy % th == th - 1)
    cv.a[..., :3] = np.where(g[..., None], rgb(grout), np.clip(col, 0, 1))
    return cv


# ----------------------------------------------------------------------------- storey bands


def wall(style, seed):
    """A 256 x 96 storey band (8 m x 3 m) of a facade style: tile, tile_pink, mosaic, plaster,
    render, panel, brick, clad."""
    rng = np.random.default_rng(seed)
    w, h = 256, 96
    cv = Canvas(w, h, "#2a2d34")
    if style == "tile":
        _tiles(cv, rng, 4, 3, "#2f4648", "#3b544e", "#1d2526")
        slab = "concrete"
    elif style == "tile_pink":
        _tiles(cv, rng, 6, 4, "#5a4446", "#6a5050", "#2a2224", 0.22, 0.07)
        slab = "concrete_dark"
    elif style == "mosaic":
        _tiles(cv, rng, 3, 3, "#5c5648", "#4a5450", "#2c2a26", 0.3, 0.09)
        slab = "concrete"
    elif style == "plaster":
        cv.fill("#3e3540")
        mottle(cv, rng, 0.16, 6)
        cv.noise(0.07, seed=int(rng.integers(1 << 30)))
        for _ in range(18):
            crack(cv, rng, int(rng.integers(0, w)), int(rng.integers(0, h - 30)), int(rng.integers(6, 28)), "#1e181f")
        for _ in range(6):
            pw, ph = int(rng.integers(8, 20)), int(rng.integers(4, 10))
            x, y = int(rng.integers(0, w - pw)), int(rng.integers(0, h - 14 - ph))
            cv.rect(x, y, pw, ph, "#4a2828").noise(0.2, seed=int(rng.integers(1 << 30)), region=(x, y, pw, ph))
        slab = "concrete_dark"
    elif style == "render":
        cv.fill("#33403a")
        mottle(cv, rng, 0.14, 5)
        cv.noise(0.06, seed=int(rng.integers(1 << 30)))
        for _ in range(26):
            pw, ph = int(rng.integers(3, 14)), int(rng.integers(2, 8))
            x, y = int(rng.integers(0, w - pw)), int(rng.integers(0, h - 12 - ph))
            cv.rect(x, y, pw, ph, "#4a4a48")
        slab = "concrete"
    elif style == "panel":
        cv.fill("concrete")
        for i in range(4):
            cv.rect(i * 64, 0, 64, h, shade("concrete", 0.82 + 0.25 * rng.random()))
        mottle(cv, rng, 0.08, 5)
        cv.noise(0.07, seed=int(rng.integers(1 << 30)))
        for i in range(4):
            cv.rect(i * 64, 0, 1, h, "#18191e").rect(i * 64 + 1, 0, 1, h, shade("concrete", 1.12))
        cv.rect(0, 44, w, 1, "#1d1f25")
        slab = "concrete"
    elif style == "brick":
        b = brick(seed, w, h, "#4a2422")
        cv.a[...] = b.a
        slab = "concrete_dark"
    else:  # clad: vertical corrugated cladding panels, blue-grey, with rust
        yy, xx = np.mgrid[0:h, 0:w]
        rib = (xx % 6 < 2)
        base = np.where(rib[..., None], rgb("#3c4652"), rgb("#2e3742"))
        cv.a[..., :3] = base
        for i in range(0, w, 48):
            cv.rect(i, 0, 1, h, "#161a20")
        mottle(cv, rng, 0.12, 8)
        streaks(cv, rng, 30, "rust", 0.45, top=(0, 50), length=(6, 40), width=(1, 2))
        slab = "steel_dark"
    streaks(cv, rng, 55, "#101114", 0.5, top=(0, 60), length=(8, 60), width=(1, 3))
    streaks(cv, rng, 8, "rust", 0.3, top=(0, 40), length=(10, 40), width=(1, 1))
    _slab(cv, rng, slab)
    return cv


def brick(seed, w=64, h=64, base="brick"):
    """Brick courses (8 x 3 texels a brick) with mortar and soot streaks."""
    rng = np.random.default_rng(seed)
    cv = Canvas(w, h, "mortar")
    yy, xx = np.mgrid[0:h, 0:w]
    row = yy // 3
    off = (row % 2) * 4
    bx = (xx + off) // 8
    tone = rng.normal(0, 0.12, (h // 3 + 1, w // 8 + 2)).astype(np.float32)
    col = rgb(base) * (1 + tone[row, bx][..., None])
    mortar = (yy % 3 == 2) | ((xx + off) % 8 == 7)
    cv.a[..., :3] = np.where(mortar[..., None], rgb("#1c1819"), np.clip(col, 0, 1))
    streaks(cv, rng, w // 4, "#100c0d", 0.45, top=(0, h // 2), length=(6, h // 2))
    return cv


def party_wall(seed):
    """The masses' end and back walls: soot-dark brick with patched render, 128 x 96."""
    cv = brick(seed, 128, 96, "#3a2020")
    rng = np.random.default_rng(seed + 1)
    for _ in range(5):
        pw, ph = int(rng.integers(12, 40)), int(rng.integers(8, 30))
        x, y = int(rng.integers(0, 128 - pw)), int(rng.integers(0, 96 - ph))
        cv.rect(x, y, pw, ph, "#2c2c30").noise(0.12, seed=int(rng.integers(1 << 30)), region=(x, y, pw, ph))
    blend(cv, 0, 0, 128, 96, "#08070a", np.linspace(0.15, 0.4, 96)[:, None] * np.ones((1, 128)))
    return cv


def ground(style, seed):
    """A 256 x 144 ground-storey band (8 m x 4.5 m): a tiled dado to 1.2 m, grimy concrete or
    paint above, a fascia line at 3.1 m and a cornice band at the top; posters and tags."""
    rng = np.random.default_rng(seed)
    w, h = 256, 144
    if style == "ground_a":
        cv = Canvas(w, h, "#2c2f36")
        top, dado, dado2 = "#2c2f36", "#3a4a4c", "#2a3436"
    else:
        cv = Canvas(w, h, "#33292b")
        top, dado, dado2 = "#33292b", "#4a3a2a", "#2e241c"
    mottle(cv, rng, 0.12, 6)
    cv.noise(0.08, seed=int(rng.integers(1 << 30)))
    d0 = h - 38  # 1.2 m dado
    sub = Canvas(w, 38)
    _tiles(sub, rng, 8, 6, dado, dado2, "#151719", 0.25, 0.08)
    cv.stamp(sub, 0, d0, use_alpha=False)
    cv.rect(0, d0 - 1, w, 2, "#15161a")
    fz = h - 99  # 3.1 m fascia line
    cv.rect(0, fz, w, 3, shade(top, 0.6)).rect(0, fz + 3, w, 1, shade(top, 1.3))
    cv.rect(0, 0, w, 6, shade(top, 0.75)).rect(0, 6, w, 1, "#101114")
    streaks(cv, rng, 60, "#0d0e10", 0.55, top=(0, 50), length=(10, 90), width=(1, 4))
    for _ in range(int(rng.integers(5, 9))):
        p = poster(int(rng.integers(1 << 30)))
        cv.stamp(p, int(rng.integers(0, w - p.w)), int(rng.integers(fz + 8, d0 - p.h)))
    for _ in range(int(rng.integers(2, 4))):
        g = tag(int(rng.integers(1 << 30)))
        cv.stamp(g, int(rng.integers(0, w - g.w)), int(rng.integers(d0 - 16, h - g.h - 2)))
    return cv


def poster(seed, w=None, h=None):
    """A paper poster or flyer with invented text, faded and torn (alpha at the tears)."""
    rng = np.random.default_rng(seed)
    w = w or int(rng.integers(12, 20))
    h = h or int(rng.integers(16, 26))
    bg = ("#c8b890", "#a83030", "#2a6a8a", "#d8d0c0", "#e0a020", "#6a2a7a", "#3a8a4a")[int(rng.integers(0, 7))]
    cv = Canvas(w, h, bg)
    ink = "#101014" if sum(pixel.color(bg)[:3]) > 1.4 else "#e8e4d8"
    cv.text(font.kana(2, int(rng.integers(1 << 20))), 1, 1, ink)
    for y in range(10, h - 2, 3):
        cv.rect(1, y, int(rng.integers(w // 3, w - 1)), 1, shade(ink, 0.9))
    cv.noise(0.15, seed=int(rng.integers(1 << 30)))
    cv.a[..., :3] *= 0.55
    for _ in range(3):
        x, y = int(rng.integers(0, w)), int(rng.integers(0, h))
        cv.a[y:y + int(rng.integers(1, 4)), x:x + int(rng.integers(1, 5)), 3] = 0.0
    return cv


def tag(seed):
    """A graffiti tag: a loop of fat strokes in one spray colour, alpha elsewhere."""
    rng = np.random.default_rng(seed)
    w, h = int(rng.integers(30, 60)), int(rng.integers(10, 16))
    cv = Canvas(w, h, (0, 0, 0, 0))
    c = ("#d04a9a", "#3ac0d0", "#e0d040", "#e05030", "#9a5ae0", "#e8e8e8")[int(rng.integers(0, 6))]
    word = "".join(rng.choice(list("KAZROTEMVX")) for _ in range(int(rng.integers(3, 5))))
    cv.text(word, 1, 2, shade(c, 0.6), scale=1)
    cv.text(word, 0, 1, c, scale=1)
    cv.a[..., :3] *= 0.75
    return cv


def roof(seed):
    """Tar roof with gravel, patches and dark puddles, 128 x 128."""
    rng = np.random.default_rng(seed)
    cv = Canvas(128, 128, "#1c1d21")
    mottle(cv, rng, 0.2, 8)
    speckle(cv, rng, "#34353a", 0.18)
    for _ in range(8):
        pw, ph = int(rng.integers(10, 40)), int(rng.integers(10, 40))
        x, y = int(rng.integers(0, 128 - pw)), int(rng.integers(0, 128 - ph))
        cv.rect(x, y, pw, ph, "#131418")
    return cv


def coping(seed):
    """Concrete coping and trim, 64 x 32."""
    rng = np.random.default_rng(seed)
    cv = Canvas(64, 32, "#45474e")
    mottle(cv, rng, 0.1, 4)
    cv.noise(0.1, seed=int(rng.integers(1 << 30)))
    for x in range(0, 64, 32):
        cv.rect(x, 0, 1, 32, "#24252a")
    streaks(cv, rng, 10, "#15161a", 0.5, top=(0, 6), length=(6, 26))
    return cv


def metal(seed, base="steel_dark", rust=0.25, w=32, h=32):
    """Painted metal with rust blooms."""
    rng = np.random.default_rng(seed)
    cv = Canvas(w, h, base)
    mottle(cv, rng, 0.12, 4)
    cv.noise(0.08, seed=int(rng.integers(1 << 30)))
    speckle(cv, rng, "rust", rust * 0.3)
    streaks(cv, rng, int(w * rust), "rust", 0.5, top=(0, h // 2), length=(3, h // 2), width=(1, 1))
    return cv


def corrugated(seed, base="#4a4f57", w=64, h=64):
    """Corrugated sheet: vertical ribs, rust runs."""
    rng = np.random.default_rng(seed)
    cv = Canvas(w, h, base)
    yy, xx = np.mgrid[0:h, 0:w]
    cv.a[..., :3] *= np.where((xx % 4 < 2)[..., None], 1.15, 0.85)
    mottle(cv, rng, 0.1, 8)
    streaks(cv, rng, 14, "rust", 0.55, top=(0, 20), length=(10, 50), width=(1, 2))
    return cv


def shutter(seed, w=128, h=96):
    """A closed roller shutter: horizontal slats, a bottom rail, a padlock, tags and posters."""
    rng = np.random.default_rng(seed)
    base = ("#5a5e66", "#4a5a52", "#5a4a3a", "#3e4654")[int(rng.integers(0, 4))]
    cv = Canvas(w, h, base)
    for y in range(0, h, 3):
        cv.rect(0, y, w, 1, shade(base, 0.6)).rect(0, y + 1, w, 1, shade(base, 1.15))
    mottle(cv, rng, 0.14, 6)
    streaks(cv, rng, 30, "#16171a", 0.5, top=(0, 30), length=(10, 70), width=(1, 3))
    streaks(cv, rng, 10, "rust", 0.45, top=(0, 60), length=(6, 30), width=(1, 2))
    cv.rect(0, h - 4, w, 4, shade(base, 0.45))
    cx = w // 2 + int(rng.integers(-10, 10))
    cv.rect(cx - 2, h - 9, 5, 5, "#b0a060").rect(cx - 1, h - 12, 3, 3, "#707070")
    for _ in range(int(rng.integers(1, 4))):
        g = tag(int(rng.integers(1 << 30)))
        cv.stamp(g, int(rng.integers(0, max(1, w - g.w))), int(rng.integers(h // 3, h - g.h - 6)))
    for _ in range(int(rng.integers(0, 4))):
        p = poster(int(rng.integers(1 << 30)))
        cv.stamp(p, int(rng.integers(0, w - p.w)), int(rng.integers(4, h // 2)))
    return cv


def door(seed, w=32, h=72):
    """A steel or timber door with its frame, a number, stickers, a kick plate."""
    rng = np.random.default_rng(seed)
    base = ("#3a4048", "#5a2a2a", "#2a4a3a", "#4a3a28", "#6a6458")[int(rng.integers(0, 5))]
    cv = Canvas(w, h, "#1a1b1e")
    cv.rect(2, 2, w - 4, h - 2, base)
    mottle(cv, rng, 0.1, 4)
    cv.rect(4, 6, w - 8, 20, shade(base, 0.85)).rect(4, 30, w - 8, 30, shade(base, 0.85))
    cv.rect(w - 8, 36, 3, 3, "#b0a060")
    cv.rect(2, h - 8, w - 4, 6, shade(base, 0.6))
    cv.text(str(int(rng.integers(1, 99))), 6, 9, "#d8d0b0")
    if rng.random() < 0.6:
        p = poster(int(rng.integers(1 << 30)), 10, 12)
        cv.stamp(p, int(rng.integers(4, w - 14)), int(rng.integers(30, 50)))
    streaks(cv, rng, 8, "#101012", 0.5, top=(2, 20), length=(10, 50))
    return cv


def hatch(seed, w=24, h=24):
    """A service hatch: louvres or a meter box with a warning label."""
    rng = np.random.default_rng(seed)
    base = ("#5c6068", "#6a6a5a", "#3a4a50")[int(rng.integers(0, 3))]
    cv = Canvas(w, h, base)
    cv.rect(0, 0, w, h, "#1a1b1e", outline=True)
    if rng.random() < 0.5:
        for y in range(3, h - 3, 3):
            cv.rect(2, y, w - 4, 1, "#16171a")
    else:
        cv.rect(4, 4, 8, 5, "#d8c020").text("!", 6, 3, "#101010")
        cv.rect(w - 6, h // 2, 2, 3, "#202020")
    streaks(cv, rng, 5, "rust", 0.5, top=(0, 6), length=(4, 16), width=(1, 1))
    return cv


def shop_inside(seed, w=128, h=96):
    """The dim inside of a shopfront behind a stall: shelves of boxes, a back door, a lamp."""
    rng = np.random.default_rng(seed)
    cv = Canvas(w, h, "#1a1612")
    cv.gradient("#2a2018", "#0e0c0a")
    for y in range(14, h - 4, 12):
        cv.rect(0, y, w, 1, "#3a2a1a")
        x = int(rng.integers(0, 4))
        while x < w:
            bw, bh = int(rng.integers(2, 6)), int(rng.integers(3, 9))
            c = ("#6a5030", "#3a4a6a", "#7a2a2a", "#5a5a50", "#2a5a3a", "#8a8070")[int(rng.integers(0, 6))]
            cv.rect(x, y - bh, bw, bh, shade(c, 0.5))
            x += bw + int(rng.integers(0, 4))
    for x in range(0, w, int(rng.integers(30, 50))):
        cv.rect(x, 0, 2, h, "#120e0a")
    blend(cv, 0, 0, w, h, "#ffb36b", 0.08)
    return cv


def lobby(seed, w=96, h=84):
    """A lit building lobby: a fluorescent tube, mailboxes, stairs going up, a bicycle shape."""
    rng = np.random.default_rng(seed)
    cv = Canvas(w, h, "#a8b8a8")
    cv.gradient("#b8c8b4", "#5a6a5a")
    cv.rect(0, h - 14, w, 14, "#4a4a44")
    cv.rect(w // 2 - 18, 3, 36, 2, "#f4fff0")
    for i in range(3):
        for j in range(4):
            cv.rect(6 + j * 7, 26 + i * 6, 6, 5, "#8a8a7a").rect(6 + j * 7, 26 + i * 6, 6, 1, "#5a5a50")
    for k in range(9):
        cv.rect(w - 40 + k * 4, h - 16 - k * 5, 40 - k * 4, 5, shade("#6a6a60", 0.8 + 0.03 * k))
    cv.rect(w - 42, 10, 2, h - 26, "#3a3a34")
    p = poster(int(rng.integers(1 << 30)), 12, 16)
    cv.stamp(p, 40, 20)
    tag_ = tag(int(rng.integers(1 << 30)))
    cv.stamp(tag_, 4, h - 30)
    cv.noise(0.06, seed=int(rng.integers(1 << 30)))
    return cv


# ----------------------------------------------------------------------------- rooms

ROOM_PAL = {
    # wall top, wall bottom, ceiling, light, accent
    "warm": ("#d89858", "#7a4a2a", "#4a3020", "#fff0c0", "#7a3a20"),
    "tv": ("#1c2c5a", "#0c1230", "#0a0e20", "#bfe8ff", "#2a4a8a"),
    "fluoro": ("#a8bca4", "#56665a", "#2e3630", "#eafff0", "#46564a"),
    "neon": ("#3a1248", "#1a0a26", "#14081c", "#ff5ad8", "#19f6ff"),
    "grow": ("#3a1458", "#160a28", "#100818", "#e070ff", "#39ff7a"),
    "blinds": ("#d0904c", "#7a4a2a", "#4a3020", "#fff0c0", "#7a3a20"),
    "dark": ("#1c2030", "#0c0e16", "#08090e", "#3a4256", "#262a38"),
    "dark2": ("#2a1e1a", "#120c0a", "#0a0808", "#4a3a30", "#3a2a22"),
}


def _row(h_m):
    """The cell row for a height above the room's floor (the cell shows 0 .. 2.85 m)."""
    return int(round((2.85 - h_m) / 2.85 * (CELL - 1)))


def room(kind, seed):
    """One 64 x 64 room: the back wall of a room 2.85 m high, about 2.25 m wide, seen through
    a window whose opening covers the middle 60% from 0.9 to 2.45 m."""
    rng = np.random.default_rng(seed)
    top, bot, ceil, light, acc = ROOM_PAL[kind]
    cv = Canvas(CELL, CELL, bot)
    rc = _row(2.6)
    cv.gradient(top, bot, (0, rc, CELL, CELL - rc))
    mottle(cv, rng, 0.08, 3)
    cv.rect(0, 0, CELL, rc, ceil).rect(0, rc, CELL, 1, shade(ceil, 0.5))
    if kind in ("warm", "blinds", "dark2") and rng.random() < 0.5:
        for x in range(int(rng.integers(0, 5)), CELL, 5):
            blend(cv, x, rc + 1, x + 1, CELL, shade(bot, 0.8), 0.5)
    cx = CELL // 2 + int(rng.integers(-6, 7))
    lo, hi = int(CELL * 0.2), int(CELL * 0.8)
    pool = ["shelf", "poster", "cabinets", "wardrobe", "clock", "ac", "frames", "fridge", "boxes"]
    rng.shuffle(pool)
    thirds = [(0, lo + 8), (lo + 8, hi - 8), (hi - 8, CELL)]
    for (a, b), k in zip(thirds, pool[:3]):
        _furniture(cv, rng, k, a, b, kind, acc)
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    if kind in ("warm", "blinds"):
        ly = _row(2.4)
        cv.rect(cx, rc, 1, max(0, ly - rc), "#20140c")
        d = np.sqrt((xx - cx) ** 2 + ((yy - ly) / 1.3) ** 2)
        blend(cv, 0, 0, CELL, CELL, light, np.clip(1 - d / 40.0, 0, 1) ** 2 * 0.6)
        cv.rect(cx - 3, ly, 7, 2, shade(acc, 0.8)).rect(cx - 4, ly + 2, 9, 2, shade(acc, 1.0)).rect(cx - 1, ly + 4, 3, 1, light)
    elif kind == "fluoro":
        ly = _row(2.55)
        cv.rect(cx - 9, ly, 19, 2, "#f4fff8").rect(cx - 10, ly - 1, 21, 1, "#5a6a5c")
        d = np.abs(yy - ly) + np.maximum(0, np.abs(xx - cx) - 9) * 0.8
        blend(cv, 0, 0, CELL, CELL, light, np.clip(1 - d / 44.0, 0, 1) ** 2 * 0.5)
    elif kind == "tv":
        tvx = cx + int(rng.integers(-8, 9))
        d = np.sqrt((xx - tvx) ** 2 + (yy - CELL) ** 2)
        blend(cv, 0, 0, CELL, CELL, light, np.clip(1 - d / 60.0, 0, 1) ** 1.5 * 0.75)
        hx, hy = cx + int(rng.integers(-8, 9)), _row(1.25)
        cv.rect(hx - 2, hy, 5, 5, "#080a12").rect(hx - 5, hy + 5, 11, CELL, "#080a12")
    elif kind == "neon":
        word = font.kana(3, int(rng.integers(1 << 20)))
        tw, th = pixel.text_size(word)
        nx, ny = max(0, cx - tw // 2), _row(2.3)
        cv.rect(nx - 2, ny - 2, tw + 4, th + 4, "#22081a")
        cv.text(word, nx, ny, light)
        d = np.sqrt((xx - cx) ** 2 + (yy - ny - 3) ** 2)
        blend(cv, 0, 0, CELL, CELL, light, np.clip(1 - d / 34.0, 0, 1) ** 2 * 0.45)
        cv.rect(cx - 8, _row(1.1), 16, 2, acc)
    elif kind == "grow":
        for x in range(lo, hi, 4):
            cv.rect(x, _row(2.5), 3, 1, "#f8c8ff")
        for k in range(50):
            gx, gy = int(rng.integers(lo - 4, hi + 4)), _row(1.2) - int(rng.integers(0, 14))
            cv.pixel(gx, gy, ("#39ff7a", "#2ac860", "#1a8a40")[k % 3])
        blend(cv, 0, 0, CELL, CELL, light, 0.18)
    elif kind in ("dark", "dark2"):
        if rng.random() < 0.5:
            cv.pixel(int(rng.integers(lo, hi)), _row(1.0), "#ff2020")
        if rng.random() < 0.3:
            blend(cv, lo, _row(2.2), lo + 4, CELL, "#3a4a7a", 0.35)
    if kind in ("warm", "fluoro", "neon", "dark2") and rng.random() < 0.3:
        sx, hy = int(rng.integers(lo + 4, hi - 4)), _row(1.75)
        sil = "#120a08" if kind != "neon" else "#0a0410"
        cv.rect(sx - 2, hy, 5, 6, sil).rect(sx - 5, hy + 6, 11, CELL, sil)
    if kind == "blinds":
        c = ("#d8d0b8", "#c8b088", "#b8b8b0")[int(rng.integers(0, 3))]
        for y in range(_row(2.5), _row(0.85), 3):
            if rng.random() < 0.08:
                continue
            blend(cv, lo - 1, y, hi + 1, y + 2, c, 0.9)
    elif rng.random() < (0.45 if kind in ("warm", "fluoro", "dark2", "dark") else 0.2):
        cc = ("#8a2a2a", "#c8b890", "#3a5a8a", "#6a4a7a", "#a87a3a", "#2a5a4a")[int(rng.integers(0, 6))]
        if kind in ("dark", "dark2", "tv"):
            cc = shade(cc, 0.35)
        gap = rng.uniform(0.2, 0.6)
        span = hi - lo
        left = int(span * (1 - gap) * rng.uniform(0.3, 0.7))
        right = int(span * (1 - gap)) - left
        for a, b in ((lo - 2, lo + left), (hi - right, hi + 2)):
            if b > a:
                cv.rect(a, _row(2.55), b - a, _row(0.8) - _row(2.55), cc)
                for x in range(a, b, 3):
                    cv.rect(x, _row(2.55), 1, _row(0.8) - _row(2.55), shade(cc, 0.7))
        cv.rect(lo - 3, _row(2.57), span + 6, 1, "#2a2420")
    speckle(cv, rng, shade(bot, 0.8), 0.03)
    return cv


def _furniture(cv, rng, k, x0, x1, kind, acc):
    dim = 0.5 if kind in ("tv", "dark", "dark2") else 0.9
    if k == "shelf":
        for hh in (1.9, 1.4):
            y = _row(hh)
            cv.rect(x0, y, x1 - x0, 1, shade(acc, 0.7))
            x = x0
            while x < x1 - 1:
                bw, bh = int(rng.integers(1, 3)), int(rng.integers(3, 7))
                c = ("#8a2a2a", "#2a4a8a", "#c8a040", "#3a6a3a", "#d8d0c0", "#5a3a6a")[int(rng.integers(0, 6))]
                cv.rect(x, y - bh, bw, bh, shade(c, dim))
                x += bw + (1 if rng.random() < 0.3 else 0)
    elif k == "poster":
        p = poster(int(rng.integers(1 << 30)), int(rng.integers(8, 12)), int(rng.integers(10, 14)))
        p.a[..., :3] *= dim
        cv.stamp(p, x0 + max(0, (x1 - x0 - p.w) // 2), _row(2.3))
    elif k == "cabinets":
        y0, y1 = _row(2.35), _row(1.75)
        cv.rect(x0, y0, x1 - x0, y1 - y0, shade(acc, 1.1 * dim))
        for x in range(x0, x1, 8):
            cv.rect(x, y0, 1, y1 - y0, shade(acc, 0.5))
    elif k == "wardrobe":
        y0 = _row(2.15)
        cv.rect(x0, y0, x1 - x0, CELL - y0, shade(acc, 0.9 * dim))
        cv.rect((x0 + x1) // 2, y0, 1, CELL - y0, shade(acc, 0.4))
    elif k == "fridge":
        y0 = _row(1.8)
        cv.rect(x0 + 1, y0, min(12, x1 - x0 - 1), CELL - y0, shade("#c8ccc8", dim))
    elif k == "clock":
        y = _row(2.35)
        cv.rect(x0 + 2, y, 4, 4, shade("#e8e0d0", dim)).pixel(x0 + 3, y + 1, "#202020")
    elif k == "ac":
        cv.rect(x0 + 1, _row(2.5), 12, 4, shade("#d8d8d0", dim)).rect(x0 + 1, _row(2.5) + 3, 12, 1, "#7a7a74")
    elif k == "frames":
        for j in range(int(rng.integers(1, 3))):
            fx = x0 + int(rng.integers(0, max(1, x1 - x0 - 6)))
            fy = _row(2.1) + int(rng.integers(0, 4))
            cv.rect(fx, fy, 5, 4, "#2a1a10").rect(fx + 1, fy + 1, 3, 2, shade(("#6a8aa0", "#a08a5a")[j % 2], dim))
    elif k == "boxes":
        y = _row(0.9)
        x = x0
        while x < x1 - 3:
            bw, bh = int(rng.integers(4, 8)), int(rng.integers(3, 7))
            cv.rect(x, y - bh, bw, bh, shade("#8a6a40", dim * 0.8))
            x += bw + 1


def room_atlas(kind, seed):
    """A 256 x 256 atlas of 16 rooms of one kind (cell i at column i % 4, row i // 4)."""
    cv = Canvas(CELL * GRID, CELL * GRID, "#000000")
    for i in range(GRID * GRID):
        cv.stamp(room(kind, seed * 97 + i), (i % GRID) * CELL, (i // GRID) * CELL, use_alpha=False)
    return cv


def cell_uv(cell):
    """(u0, v0, u1, v1) of an atlas cell in UV space (v up), inset by a quarter texel."""
    c, r = cell % GRID, cell // GRID
    e = 0.25 / (CELL * GRID)
    u0, u1 = c / GRID + e, (c + 1) / GRID - e
    v1 = 1.0 - r / GRID - e
    v0 = 1.0 - (r + 1) / GRID + e
    return u0, v0, u1, v1


# ----------------------------------------------------------------------------- windows and cut-outs

PANE_FRAMES = {"alu": "#7a828c", "green": "#2c4636", "white": "#9c988e", "rust": "#4e3428"}


def pane(style, seed, w=44, h=52):
    """A window's pane picture: alpha 1 on the frame bars (their paint), small alpha on grime,
    0 on clear glass. Styles: alu (two sliding sashes and a transom), green (four lights), white
    (a top-hung light over a fixed one), rust (a steel grid of nine)."""
    rng = np.random.default_rng(seed)
    c = PANE_FRAMES[style]
    cv = Canvas(w, h, (0.0, 0.0, 0.0, 0.0))
    # grime: a little alpha in the lower corners and streaks
    yy, xx = np.mgrid[0:h, 0:w]
    g = np.clip((yy / h) ** 3 * 0.35 + rng.random((h, w)) * 0.06, 0, 0.4).astype(np.float32)
    cv.a[..., :3] = rgb("#2a2c2a")
    cv.a[..., 3] = g
    fr = 2
    cv.rect(0, 0, w, fr, c).rect(0, h - fr, w, fr, c).rect(0, 0, fr, h, c).rect(w - fr, 0, fr, h, c)
    if style == "alu":
        cv.rect(0, h // 4, w, 2, c).rect(w // 2 - 1, h // 4, 2, h, c)
    elif style == "green":
        cv.rect(0, h // 2 - 1, w, 2, c).rect(w // 2 - 1, 0, 2, h, c)
    elif style == "white":
        cv.rect(0, h // 3, w, 3, c)
    else:
        for k in (1, 2):
            cv.rect(k * w // 3 - 1, 0, 1, h, c).rect(0, k * h // 3 - 1, w, 1, c)
    # a cracked or patched light now and then
    if rng.random() < 0.25:
        x, y = int(rng.integers(fr, w - 8)), int(rng.integers(fr, h - 8))
        cv.rect(x, y, int(rng.integers(5, 12)), int(rng.integers(4, 10)), "#6a5a40")
    return cv


def grille(seed, w=40, h=48):
    """Security bars over a window, cut out."""
    rng = np.random.default_rng(seed)
    c = ("#2a2c30", "#3a2a22", "#2a3a30")[int(rng.integers(0, 3))]
    cv = Canvas(w, h, (0, 0, 0, 0))
    for x in range(0, w, 5):
        cv.rect(x, 0, 1, h, c)
    for y in (0, h // 2, h - 1):
        cv.rect(0, y, w, 1, c)
    cv.rect(0, 0, w, h, c, outline=True)
    return cv


def railing(seed, w=64, h=32):
    """A balcony railing (1.0 m high), cut out: a top rail, a mid rail, bars; some sheet panels."""
    rng = np.random.default_rng(seed)
    c = ("#2e3238", "#4a3a2e", "#3a4a44", "#6a6a64")[int(rng.integers(0, 4))]
    cv = Canvas(w, h, (0, 0, 0, 0))
    cv.rect(0, 0, w, 2, c).rect(0, h - 2, w, 2, c).rect(0, h // 2, w, 1, c)
    for x in range(0, w, 4):
        cv.rect(x, 0, 1, h, c)
    if rng.random() < 0.5:
        x = int(rng.integers(0, w // 2))
        cv.rect(x, 2, int(rng.integers(12, 30)), h - 4, shade(("#5a6a7a", "#7a5a3a", "#3a5a4a")[int(rng.integers(0, 3))], 0.8))
    return cv


def cage(seed, w=48, h=48):
    """A window cage's mesh: a diamond grid with a frame, cut out."""
    rng = np.random.default_rng(seed)
    c = ("#2a2c30", "#3a3028", "#2c3a34")[int(rng.integers(0, 3))]
    cv = Canvas(w, h, (0, 0, 0, 0))
    yy, xx = np.mgrid[0:h, 0:w]
    m = ((xx + yy) % 5 == 0) | ((xx - yy) % 5 == 0)
    cv.a[m] = (*pixel.color(c)[:3], 1.0)
    cv.rect(0, 0, w, h, c, outline=True)
    cv.rect(0, h // 2, w, 1, c)
    return cv


def grating(seed, w=32, h=32):
    """Fire-escape grating, cut out: bars one way, cross bars the other."""
    cv = Canvas(w, h, (0, 0, 0, 0))
    c = "#202326"
    for x in range(0, w, 3):
        cv.rect(x, 0, 1, h, c)
    for y in range(0, h, 8):
        cv.rect(0, y, w, 1, c)
    return cv


def laundry(seed, w=128, h=32):
    """A line of washing, cut out: shirts, towels, trousers, a sheet, in faded colours."""
    rng = np.random.default_rng(seed)
    cv = Canvas(w, h, (0, 0, 0, 0))
    x = 0
    cols = ("#c8c4b8", "#8a2a3a", "#2a4a7a", "#d8b040", "#3a6a4a", "#a8a8b0", "#6a3a6a", "#e8e0d0", "#2a2a30")
    while x < w - 6:
        kind = int(rng.integers(0, 4))
        c = cols[int(rng.integers(0, len(cols)))]
        if kind == 0:  # shirt
            sw = int(rng.integers(10, 14))
            cv.rect(x, 1, sw, 12, c).rect(x - 2, 1, 2, 6, c).rect(x + sw, 1, 2, 6, c)
            x += sw + 4
        elif kind == 1:  # towel
            sw = int(rng.integers(8, 14))
            cv.rect(x, 1, sw, int(rng.integers(12, 20)), c).rect(x, 6, sw, 1, shade(c, 0.7))
            x += sw + 2
        elif kind == 2:  # trousers
            cv.rect(x, 1, 8, 4, c).rect(x, 5, 3, 16, c).rect(x + 5, 5, 3, 16, c)
            x += 10
        else:  # a sheet
            sw = int(rng.integers(18, 30))
            cv.rect(x, 1, sw, int(rng.integers(20, 30)), c)
            x += sw + 2
        x += int(rng.integers(0, 4))
    cv.rect(0, 0, w, 1, "#1a1a1a")
    cv.a[..., :3] *= 0.8
    return cv


def stain(seed, w=16, h=48):
    """A wet stain running down from an air-conditioner or a sill: dark, alpha fading down."""
    rng = np.random.default_rng(seed)
    cv = Canvas(w, h, (0.02, 0.025, 0.03, 0.0))
    for _ in range(4):
        x = int(rng.integers(2, w - 3))
        ln = int(rng.integers(h // 2, h))
        bw = int(rng.integers(1, 4))
        for y in range(ln):
            a = 0.75 * (1 - y / ln) ** 1.2
            reg = cv.a[y, x:x + bw]
            reg[:, 3] = np.maximum(reg[:, 3], a)
    cv.a[0:3, :, 3] = np.maximum(cv.a[0:3, :, 3], 0.6)
    return cv


def plywood(seed, w=32, h=48):
    """A board nailed over a window: plywood grain, stencilled marks."""
    rng = np.random.default_rng(seed)
    cv = Canvas(w, h, "#6a5236")
    for y in range(0, h, 2):
        blend(cv, 0, y, w, y + 1, "#5a4228", 0.4 * rng.random())
    mottle(cv, rng, 0.12, 4)
    cv.text(font.kana(1, int(rng.integers(1 << 20))), w // 2 - 3, h // 3, "#2a2018")
    streaks(cv, rng, 6, "#2a1e14", 0.5, top=(0, 10), length=(10, 40))
    cv.a[..., :3] *= 0.6
    return cv


def wood_tank(seed):
    """A wooden water tank's staves and hoops, 64 x 64."""
    rng = np.random.default_rng(seed)
    cv = Canvas(64, 64, "#4a3a2a")
    for x in range(0, 64, 4):
        cv.rect(x, 0, 1, 64, "#2a2016")
    for y in (8, 24, 40, 56):
        cv.rect(0, y, 64, 2, "#3a3a3a")
    mottle(cv, rng, 0.15, 4)
    streaks(cv, rng, 20, "#1a140e", 0.5, top=(0, 30), length=(10, 40))
    return cv


def window_strip(seed, w=64, h=16):
    """A small transom or shack window strip: lit panes with mullions, 2 m x 0.5 m."""
    rng = np.random.default_rng(seed)
    cv = Canvas(w, h, "#1a1a1a")
    lit = ("#ffd890", "#c8f0ff", "#ff9ad8", "#a8ffb0")[int(rng.integers(0, 4))]
    for x in range(1, w - 1, 8):
        c = lit if rng.random() < 0.7 else "#202428"
        cv.rect(x, 2, 7, h - 4, c)
        cv.noise(0.15, seed=int(rng.integers(1 << 30)), region=(x, 2, 7, h - 4))
    return cv


def hut_door(seed, w=32, h=64):
    """A rooftop hut's steel door with a lit gap and a sign."""
    rng = np.random.default_rng(seed)
    cv = Canvas(w, h, "#3a3e44")
    cv.rect(0, 0, w, h, "#1a1b1e", outline=True)
    mottle(cv, rng, 0.12, 4)
    cv.rect(4, 8, 10, 6, "#c8b020").text("!", 7, 7, "#101010")
    cv.rect(w - 6, 30, 3, 3, "#a09060")
    streaks(cv, rng, 8, "rust", 0.5, top=(0, 10), length=(10, 40), width=(1, 1))
    return cv


def foliage(seed, w=32, h=32):
    """Leaves in three greens with dark gaps."""
    rng = np.random.default_rng(seed)
    cv = Canvas(w, h, "#10200e")
    for _ in range(int(w * h * 0.6)):
        cv.pixel(int(rng.integers(0, w)), int(rng.integers(0, h)), ("#2f5a2a", "#3f7a34", "#1f3a1a")[int(rng.integers(0, 3))])
    return cv


def cardboard(seed, w=32, h=32):
    """Cardboard boxes with tape and marks."""
    rng = np.random.default_rng(seed)
    cv = Canvas(w, h, "#7a5a36")
    mottle(cv, rng, 0.15, 4)
    cv.rect(0, h // 2, w, 2, "#a88a5a").rect(w // 2, 0, 1, h, "#5a4228")
    cv.text(font.kana(1, int(rng.integers(1 << 20))), 3, 3, "#2a1e10")
    return cv
