"""alley.tex: the alley's pixel textures, drawn on `core.pixel` canvases (numpy, no Blender).

Floor textures run at 32 texels a metre (core.pixel.TEXEL_DENSITY) and are mapped by the
floor's own UVs (`alley.floor`): on the aisle, canvas column c is x = c / 32 (mod 8 m) and row
r is y = 2.5 - (r + 0.5) / 32; on a stall band, row 0 is the aisle edge and the last row the
wall. The puddle mask is mapped by world position (`PUDDLE`). Props use their own densities.
Every function returns a Canvas (or a pair: colour and emission). Every name and mark is
invented.

The helpers (blocky noise, blotches, cracks, streaks, ripple normals) are adapted from
Cyberpunk_building (MIT), src/cpb/street/tex.py, 2026-12-14; the alley's pictures are new.
"""
import numpy as np

from cpm.core import font, layout as L, pixel

C = pixel.color

# ----------------------------------------------------------------------------- helpers


def blocky_noise(h, w, cell, rng):
    """A (h, w) field in 0..1 of random values held over cell x cell texel blocks."""
    gh, gw = -(-h // cell), -(-w // cell)
    g = rng.random((gh, gw)).astype(np.float32)
    return np.kron(g, np.ones((cell, cell), np.float32))[:h, :w]


def blotch(c, rng, amount=0.25, cell=4, region=None):
    """Darken or lighten in blocky patches."""
    x, y, w, h = region or (0, 0, c.w, c.h)
    x0, y0, x1, y1 = c._clip(x, y, w, h)
    if x1 <= x0 or y1 <= y0:
        return c
    n = blocky_noise(y1 - y0, x1 - x0, cell, rng)
    f = 1.0 - amount + n * (amount * 4 / 3)
    c.a[y0:y1, x0:x1, :3] = np.clip(c.a[y0:y1, x0:x1, :3] * f[..., None], 0, 1)
    return c


def scale(c, x, y, w, h, k):
    """Multiply a rectangle's colour by k."""
    x0, y0, x1, y1 = c._clip(x, y, w, h)
    if x1 > x0 and y1 > y0:
        c.a[y0:y1, x0:x1, :3] *= k
    return c


def crack(c, rng, x, y, steps, col="#101116"):
    """A random-walk crack from (x, y), wrapping at the edges."""
    dx, dy = int(rng.choice([-1, 1])), int(rng.choice([-1, 1]))
    for _ in range(steps):
        c.pixel(x % c.w, y % c.h, col)
        if rng.random() < 0.5:
            x += dx
        else:
            y += dy
        if rng.random() < 0.15:
            dx = -dx if rng.random() < 0.5 else dx
            dy = -dy if rng.random() < 0.5 else dy
    return c


def streak(c, rng, x, y, length, col="#000000", alpha=0.35, width=1):
    """A water or rust streak running down from (x, y), fading."""
    for i in range(length):
        a = alpha * (1 - i / max(1, length))
        if rng.random() < 0.85:
            c.rect(x, y + i, width, 1, C(col, a))
    return c


def stain(c, rng, x, y, w, h, col, density=0.6):
    """A dithered stain, wrapping across the edges."""
    for ox in (0, -c.w):
        for oy in (0, -c.h):
            c.dither(col, density, seed=int(rng.integers(1 << 30)), region=(x + ox, y + oy, w, h))
    return c


def kana(rng, n):
    return "".join(font.KANA_CHARS[int(rng.integers(len(font.KANA_CHARS)))] for _ in range(n))


def shade(col, k):
    return tuple(min(1.0, v * k) for v in C(col)[:3])


# ----------------------------------------------------------------------------- the floor

AISLE_PX = (256, 160)
BAND_PX = (256, 64)
FORE_PX = (256, 256)


def aisle(seed=1):
    """256 x 160 (8 m along the alley x 5 m across): worn concrete slabs 1 m x 0.625 m in
    staggered courses, dark joints, cracks, oil and food stains, gum, a patch of newer
    concrete; the drainage channel down the middle (y -0.125 .. 0.125); worn yellow dashed
    lines 0.2 m inside the stall fronts."""
    rng = np.random.default_rng(seed)
    W, H = AISLE_PX
    c = pixel.Canvas(W, H, "#33363f")
    for row, ty in enumerate(range(0, H, 20)):
        off = 16 if row % 2 else 0
        for tx in range(-off, W, 32):
            k = 0.78 + 0.3 * rng.random()
            col = shade("#363943", k)
            if rng.random() < 0.06:
                col = shade("#45463f", 0.9 + 0.2 * rng.random())
            c.rect(tx, ty, 32, 20, col)
            c.rect(tx, ty, 32, 1, "#1a1b20").rect(tx, ty, 1, 20, "#1a1b20")
            if rng.random() < 0.35:  # a chipped corner
                c.rect(tx + 1, ty + 1, 2, 2, "#202127")
    c.noise(0.14, seed=seed)
    blotch(c, rng, 0.32, cell=4)
    blotch(c, rng, 0.2, cell=16)
    for _ in range(22):
        crack(c, rng, int(rng.integers(W)), int(rng.integers(H)), int(rng.integers(10, 34)))
    for _ in range(16):  # oil and food stains
        x, y = int(rng.integers(W)), int(rng.integers(H))
        stain(c, rng, x, y, int(rng.integers(5, 18)), int(rng.integers(3, 10)),
              ("#17181c", "#22180f", "#1b1d17")[int(rng.integers(3))], 0.55)
    for _ in range(90):  # gum and grit
        c.pixel(int(rng.integers(W)), int(rng.integers(H)), ("#6a6c74", "#56585e", "#2a2018")[int(rng.integers(3))])
    # a newer patch
    px, py = int(rng.integers(20, 180)), int(rng.integers(20, 50))
    c.rect(px, py, 40, 26, "#3e4048").noise(0.1, seed=seed + 7, region=(px, py, 40, 26))
    c.rect(px, py, 40, 26, "#1e1f24", outline=True)
    # the drainage channel: rows 76..83 (y +0.125 .. -0.125)
    c.rect(0, 76, W, 8, "#1c1e24")
    c.rect(0, 76, W, 1, "#4a4c54").rect(0, 83, W, 1, "#4a4c54")
    c.rect(0, 79, W, 2, "#0e0f13")
    c.noise(0.2, seed=seed + 3, region=(0, 76, W, 8))
    c.dither("#3a2a1c", 0.12, seed=seed + 4, region=(0, 77, W, 6))
    # worn yellow dashes 2 m on, 1 m off, 0.08 m wide, at |y| = 2.3
    for r0 in (5, 152):
        for x0 in range(0, W, 96):
            c.rect(x0 + 4, r0, 60, 3, "#8a7a2c")
        c.dither("#33363f", 0.38, seed=seed + r0, region=(0, r0, W, 3))
        c.dither("#4a3f1a", 0.2, seed=seed + r0 + 1, region=(0, r0, W, 3))
    # a stencilled glyph mark in the aisle (an invented "keep the lane clear")
    c.text(kana(rng, 3), 150, 40, "#6e6a50", scale=2)
    c.dither("#33363f", 0.4, seed=seed + 9, region=(150, 40, 40, 14))
    return c


def band(seed=2):
    """256 x 64 (8 m x 2 m): the older concrete under the stalls and in the gaps between them,
    row 0 at the aisle edge: larger square slabs, the kerb of the stall fronts (rows 0..2),
    oil and rust stains, grime and moss toward the wall (the last rows)."""
    rng = np.random.default_rng(seed)
    W, H = BAND_PX
    c = pixel.Canvas(W, H, "#2c2e35")
    for tx in range(0, W, 32):
        for ty in range(3, H, 32):
            c.rect(tx, ty, 32, 32, shade("#2e3038", 0.8 + 0.3 * rng.random()))
            c.rect(tx, ty, 32, 1, "#17181c").rect(tx, ty, 1, 32, "#17181c")
    c.noise(0.16, seed=seed)
    blotch(c, rng, 0.35, cell=4)
    c.rect(0, 0, W, 3, "#4a4c52")
    c.rect(0, 2, W, 1, "#1a1b20")
    for x in range(0, W, 16):
        c.rect(x, 0, 1, 3, "#24252b")
    for _ in range(14):
        crack(c, rng, int(rng.integers(W)), int(rng.integers(3, H)), int(rng.integers(8, 24)))
    for _ in range(14):
        stain(c, rng, int(rng.integers(W)), int(rng.integers(4, H)), int(rng.integers(6, 20)), int(rng.integers(4, 12)),
              ("#141518", "#2a1a10", "#3a2414")[int(rng.integers(3))], 0.5)
    c.dither("#141618", 0.45, seed=seed + 5, region=(0, H - 10, W, 10))
    c.dither("#1f2a1a", 0.2, seed=seed + 6, region=(0, H - 6, W, 6))
    return c


def forecourt(seed=3):
    """256 x 256 (8 m x 8 m): the club's forecourt, polished black stone tiles 0.5 m with
    thin violet-grey joints, scuffs and a worn path."""
    rng = np.random.default_rng(seed)
    W, H = FORE_PX
    c = pixel.Canvas(W, H, "#141419")
    for tx in range(0, W, 16):
        for ty in range(0, H, 16):
            c.rect(tx, ty, 16, 16, shade("#16161c", 0.8 + 0.4 * rng.random()))
            c.rect(tx, ty, 16, 1, "#2e2838").rect(tx, ty, 1, 16, "#2e2838")
    c.noise(0.1, seed=seed)
    for _ in range(40):
        x, y = int(rng.integers(W)), int(rng.integers(H))
        c.line(x, y, x + int(rng.integers(-6, 7)), y + int(rng.integers(-2, 3)), "#2a2a30")
    c.dither("#202026", 0.25, seed=seed + 1, region=(0, 96, W, 64))
    return c


PUDDLE = {"seg": 32.0, "rows": 72, "ppm": 8, "px": (256, 216)}
"""The puddle mask's world mapping: the alley in three 32 m segments stacked in one 256 x 216
image, 8 texels a metre. For world (x, y): segment s = floor(x / 32), column (x - 32 s) * 8,
row 72 s + (4.5 - y) * 8 (row 0 the top). `alley.mats.wet` builds the same mapping in
nodes."""

PUDDLES_N = 64


def puddle_spots(seed=5):
    """[(x, y, rx, ry)] metres: the puddles, mostly in the aisle, some at the mouth, in the
    gaps between stalls and in the forecourt."""
    rng = np.random.default_rng(seed)
    out = []
    for k in range(PUDDLES_N):
        x = float(rng.uniform(1.0, 95.5))
        if k % 5 == 4:
            y = float(rng.choice([-1, 1]) * rng.uniform(1.6, 2.3))
        else:
            y = float(rng.uniform(-1.9, 1.9))
        rx, ry = float(rng.uniform(0.35, 1.5)), float(rng.uniform(0.2, 0.6))
        out.append((x, y, rx, ry))
    for (x, y, rx, ry) in ((0.8, -0.4, 1.0, 1.4), (2.0, 2.4, 0.6, 0.4), (91.2, 1.0, 1.4, 0.7), (93.6, -1.2, 1.0, 0.5),
                           (64.8, -3.6, 0.5, 0.5), (21.0, 2.0, 0.9, 0.35)):
        out.append((x, y, rx, ry))
    return out


def puddle_mask(seed=5):
    """256 x 216 Non-Color mask (white wet): damp everywhere in the aisle, drier under the
    stalls, wet along the drip lines under the awnings' edges (|y| ~2.15) and down the drainage
    channel, wet in the gaps between stalls where rain falls through, and pixel-edged puddles
    (`puddle_spots`), world-mapped by `PUDDLE`."""
    rng = np.random.default_rng(seed)
    W, H = PUDDLE["px"]
    seg, rows, ppm = PUDDLE["seg"], PUDDLE["rows"], PUDDLE["ppm"]
    out = np.zeros((H, W), np.float32)
    spots = puddle_spots(seed)
    gaps = {s: L.band_gaps(s) for s in L.SIDES}
    for s in range(3):
        xs = s * seg + (np.arange(W) + 0.5) / ppm
        ys = 4.5 - (np.arange(rows) + 0.5) / ppm
        X, Y = np.meshgrid(xs, ys)
        base = 0.34 + 0.18 * blocky_noise(rows, W, 3, rng) + 0.06 * rng.random((rows, W)).astype(np.float32)
        under = np.abs(Y) > 2.55
        base = np.where(under, 0.14 + 0.12 * blocky_noise(rows, W, 4, rng), base)
        for side in L.SIDES:
            sg = L.side_sign(side)
            for a, b in gaps[side]:
                m = (X > a + 0.1) & (X < b - 0.1) & (sg * Y > 2.5)
                base = np.where(m, np.maximum(base, 0.55 + 0.25 * blocky_noise(rows, W, 2, rng)), base)
        drip = (np.abs(np.abs(Y) - 2.12) < 0.14)
        base = np.where(drip, np.maximum(base, 0.62 + 0.2 * blocky_noise(rows, W, 2, rng)), base)
        base = np.where(np.abs(Y) < 0.13, 0.95, base)
        jitter = blocky_noise(rows, W, 2, rng) * 0.4
        for (px, py, rx, ry) in spots:
            if px + rx < s * seg - 1 or px - rx > (s + 1) * seg + 1:
                continue
            d = ((X - px) / rx) ** 2 + ((Y - py) / ry) ** 2
            base = np.where(d + jitter < 1.0, 1.0, base)
            base = np.where((d + jitter >= 1.0) & (d + jitter < 1.4), np.maximum(base, 0.76), base)
        out[s * rows:(s + 1) * rows] = np.clip(base, 0, 1)
    c = pixel.Canvas(W, H)
    c.a[..., 0] = c.a[..., 1] = c.a[..., 2] = out
    c.a[..., 3] = 1.0
    return c


def mask_value(x, y, mask=None):
    """The puddle mask's value at world (x, y) (for tests and placement)."""
    m = mask if mask is not None else puddle_mask()
    seg, rows, ppm = PUDDLE["seg"], PUDDLE["rows"], PUDDLE["ppm"]
    s = min(2, max(0, int(x // seg)))
    col = min(PUDDLE["px"][0] - 1, max(0, int((x - s * seg) * ppm)))
    row = min(rows - 1, max(0, int((4.5 - y) * ppm)))
    return float(m.a[s * rows + row, col, 0])


def ripple_normals(frames=8, size=64, sources=14, seed=17, slope=0.32):
    """World-space normals (Non-Color, 0.5 + 0.5 n) of rain rings on still water, `frames`
    frames of a size x size tile side by side: each drop spreads a two-texel ring that grows
    and fades, the drops starting at staggered frames and wrapping at the tile's edges."""
    rng = np.random.default_rng(seed)
    c = pixel.Canvas(size * frames, size, (0.5, 0.5, 1.0, 1.0))
    drops = [(rng.random() * size, rng.random() * size, int(rng.integers(frames))) for _ in range(sources)]
    for f in range(frames):
        for (x, y, start) in drops:
            age = (f - start) % frames
            r = 1.5 + age * 1.7
            a = slope * max(0.0, 1.0 - age / frames)
            n = max(10, int(r * 8))
            for k in range(n):
                ang = 2 * np.pi * k / n
                ca, sa = np.cos(ang), np.sin(ang)
                for dr, sgn in ((0.0, 1.0), (1.0, -1.0)):
                    px = int(round(x + (r + dr) * ca)) % size
                    py = int(round(y + (r + dr) * sa)) % size
                    nx, ny = sgn * a * ca, -sgn * a * sa
                    nz = (1.0 - nx * nx - ny * ny) ** 0.5
                    c.a[py, f * size + px, :3] = (0.5 + 0.5 * nx, 0.5 + 0.5 * ny, 0.5 + 0.5 * nz)
    return c


def drain_grate():
    """32 x 16 cast-iron drain grate (0.62 x 0.3 m, fit): bars across, rust, a rim."""
    c = pixel.Canvas(32, 16, "#2a2c32")
    for x in range(3, 30, 3):
        c.rect(x, 2, 2, 12, "#07080a")
    c.rect(0, 0, 32, 16, "#1c1d22", outline=True)
    c.rect(1, 1, 30, 14, "#3a3c44", outline=True)
    c.dither("#5a3820", 0.2, seed=31)
    return c.noise(0.15, seed=31)


def manhole(seed=0):
    """32 x 32 cast-iron cover seen from above (fit to the disc): rim, rings, cross-hatch and an
    invented utility mark."""
    rng = np.random.default_rng(40 + seed)
    c = pixel.Canvas(32, 32, "#24252b")
    yy, xx = np.mgrid[0:32, 0:32]
    r = np.hypot(xx - 15.5, yy - 15.5)
    c.a[(r > 14) & (r < 16), :3] = C("#3a3b42")[:3]
    c.a[(r > 9.5) & (r < 10.5), :3] = C("#3a3b42")[:3]
    grid = ((xx + yy) % 4 == 0) | ((xx - yy) % 4 == 0)
    c.a[(r < 9.5) & grid, :3] = C("#34353c")[:3]
    c.text(kana(rng, 1), 13, 12, "#4a4b52")
    c.dither("#4a3020", 0.14, seed=41 + seed)
    return c.noise(0.15, seed=41 + seed)


def hazard(seed=0):
    """32 x 16 cable-ramp plastic: yellow and black diagonal bands, scuffed."""
    c = pixel.Canvas(32, 16, "#1a1a1c")
    for y in range(16):
        for x in range(32):
            if ((x + y) // 4) % 2 == 0:
                c.pixel(x, y, "#c9a227")
    c.dither("#3a3420", 0.25, seed=50 + seed)
    return c.noise(0.12, seed=50 + seed)


# ----------------------------------------------------------------------------- props


def paint(color, seed, w=32, h=32, grime=0.25, scratches=6, stickers=0):
    """A painted-metal or plastic body: colour, noise, grime toward the bottom, scratches."""
    rng = np.random.default_rng(seed)
    c = pixel.Canvas(w, h, color).noise(0.1, seed=seed)
    blotch(c, rng, grime, cell=4)
    c.dither("#101012", 0.35, seed=seed + 1, region=(0, h - h // 5, w, h // 5))
    for _ in range(scratches):
        x, y = int(rng.integers(w)), int(rng.integers(h))
        c.line(x, y, x + int(rng.integers(-4, 5)), y + int(rng.integers(-2, 3)), "#8a8c90")
    for _ in range(stickers):
        x, y = int(rng.integers(0, w - 6)), int(rng.integers(0, h - 6))
        c.rect(x, y, int(rng.integers(3, 7)), int(rng.integers(3, 6)),
               ("#a8487e", "#3a8e96", "#a89640", "#d8d8dc")[int(rng.integers(4))])
    return c


def ribbed(color, seed, w=32, h=32, rib=4):
    """Plastic with vertical ribs (bins, drums)."""
    c = paint(color, seed, w, h, grime=0.3, scratches=3)
    for x in range(0, w, rib):
        c.rect(x, 0, 1, h, shade(color, 0.6))
    c.rect(0, 0, w, 2, shade(color, 1.2))
    return c


def crate(kind, seed):
    """32 x 32: 'wood' slats with a stencilled invented farm mark, or a plastic bottle crate's
    grid in `kind` colour."""
    rng = np.random.default_rng(seed)
    if kind == "wood":
        c = pixel.Canvas(32, 32, "#6a4a2a")
        for y in range(0, 32, 8):
            c.rect(0, y, 32, 7, shade("#6a4a2a", 0.75 + 0.35 * rng.random()))
            c.rect(0, y + 7, 32, 1, "#1a120a")
        c.noise(0.18, seed=seed)
        c.text(kana(rng, 2), 6, 12, "#2a1a0e")
    else:
        c = pixel.Canvas(32, 32, kind).noise(0.1, seed=seed)
        for y in range(5, 28, 6):
            for x in range(3, 30, 6):
                c.rect(x, y, 4, 4, "#0a0a0e")
        c.rect(0, 0, 32, 3, shade(kind, 1.25))
        c.rect(10, 1, 12, 3, "#0a0a0e")
    return blotch(c, rng, 0.3, cell=4)


def cardboard(seed):
    """32 x 32 carton: brown board, tape, an invented courier mark and arrows."""
    rng = np.random.default_rng(seed)
    c = pixel.Canvas(32, 32, ("#7a5a3a", "#6a4e30", "#8a6a44")[seed % 3]).noise(0.12, seed=seed)
    c.rect(14, 0, 4, 32, "#a8956a")
    c.text(kana(rng, 2), 3, 4, "#2a1e12")
    c.line(4, 22, 8, 18, "#2a1e12").line(8, 18, 12, 22, "#2a1e12").line(8, 18, 8, 28, "#2a1e12")
    c.dither("#3a2a1a", 0.15, seed=seed + 1)
    return blotch(c, rng, 0.2, cell=4)


def gas_bottle(color, seed):
    """32 x 32 cylinder body: paint, a white band with an invented supplier's glyphs, rust."""
    rng = np.random.default_rng(seed)
    c = paint(color, seed, grime=0.3, scratches=5)
    c.rect(0, 10, 32, 7, "#d0ccc0")
    c.text(kana(rng, 3), 3, 10, "#1a1a20")
    for _ in range(3):
        streak(c, rng, int(rng.integers(32)), 18, 10, "#4a2a18", 0.4)
    return c


def drum(color, seed):
    """32 x 32 steel drum: paint, two rolling hoops, a stencil, rust streaks."""
    rng = np.random.default_rng(seed)
    c = paint(color, seed, grime=0.35, scratches=8)
    for y in (9, 21):
        c.rect(0, y, 32, 2, shade(color, 0.55))
        c.rect(0, y - 1, 32, 1, shade(color, 1.3))
    c.text(kana(rng, 2), 8, 12, "#d8d4c4")
    for _ in range(4):
        streak(c, rng, int(rng.integers(32)), int(rng.integers(0, 12)), 14, "#5a3018", 0.5)
    return c


def bag(color, seed):
    """16 x 16 bin-bag plastic with sheen creases."""
    rng = np.random.default_rng(seed)
    c = pixel.Canvas(16, 16, color)
    for _ in range(5):
        x, y = int(rng.integers(16)), int(rng.integers(16))
        c.line(x, y, x + int(rng.integers(-5, 6)), y + int(rng.integers(-3, 4)), shade(color, 2.2))
    return c.noise(0.2, seed=seed)


def cooler(color, seed):
    """32 x 32 ice box: a body colour, a white lid band, an invented fish-market glyph."""
    rng = np.random.default_rng(seed)
    c = paint(color, seed, grime=0.2, scratches=4)
    c.rect(0, 0, 32, 8, "#d8d8dc").noise(0.1, seed=seed + 2, region=(0, 0, 32, 8))
    c.text(kana(rng, 2), 6, 14, "#f0f0f0")
    return c


def generator(seed):
    """32 x 32 small generator: red tank, black frame, vents, a warning label."""
    rng = np.random.default_rng(seed)
    c = paint(("#a02a22", "#c9a227")[seed % 2], seed, grime=0.3, scratches=6)
    for y in range(18, 28, 2):
        c.rect(4, y, 24, 1, "#101012")
    c.rect(20, 4, 9, 7, "#d8d4c4").text("!", 22, 4, "#1a1a1a")
    return c


def wood(seed, color="#6a4a2a"):
    """32 x 32 rough planks (pallets, table tops, spools)."""
    rng = np.random.default_rng(seed)
    c = pixel.Canvas(32, 32, color)
    for x in range(0, 32, 8):
        c.rect(x, 0, 7, 32, shade(color, 0.75 + 0.35 * rng.random()))
        c.rect(x + 7, 0, 1, 32, "#140e08")
    c.noise(0.2, seed=seed)
    for _ in range(4):
        c.pixel(int(rng.integers(32)), int(rng.integers(32)), "#2a1a0e")
    return blotch(c, rng, 0.25, cell=4)


def dumpster(color, seed):
    """64 x 32 bin: dented paint, an invented collector's glyphs and number, rust, a stripe."""
    rng = np.random.default_rng(seed)
    c = paint(color, seed, 64, 32, grime=0.4, scratches=14, stickers=4)
    c.rect(0, 4, 64, 2, "#c9a227")
    c.text(kana(rng, 3) + " 07", 4, 10, "#d8d4c4")
    for _ in range(8):
        streak(c, rng, int(rng.integers(64)), int(rng.integers(0, 10)), int(rng.integers(8, 20)), "#4a2a14", 0.5)
    return c


VENDING_THEMES = (("#0e3a5a", "#19f6ff", "AQUA+"), ("#4a0e3a", "#ff2ec4", "MENGO"), ("#3a320e", "#ffe14a", "GACHA"))
"""Body, glow and an invented name for each vending machine."""


def vending(variant, seed):
    """32 x 64 vending machine front (fit): a lit name panel, rows of lit goods behind glass,
    buttons, a coin slot and the flap. Returns (colour, emission)."""
    rng = np.random.default_rng(seed)
    body, glow, word = VENDING_THEMES[variant % len(VENDING_THEMES)]
    c = pixel.Canvas(32, 64, body).noise(0.08, seed=seed)
    e = pixel.Canvas(32, 64, "#000000")
    c.rect(1, 2, 30, 9, "#0a0a0c")
    tw, _ = pixel.text_size(word)
    c.text(word, max(1, (32 - tw) // 2), 3, glow)
    e.text(word, max(1, (32 - tw) // 2), 3, glow)
    e.rect(1, 2, 30, 9, C(glow, 0.15))
    goods = ("#ff4a3a", "#3aff7a", "#ffe14a", "#19f6ff", "#ff9a3c", "#e8f4ff", "#d61aff")
    for row in range(4):
        y = 14 + row * 8
        c.rect(2, y, 28, 7, "#1a2a30")
        e.rect(2, y, 28, 7, "#16262a")
        for k in range(5):
            col = goods[int(rng.integers(len(goods)))]
            c.rect(3 + k * 5 + 1, y + 2, 3, 5, col)
            e.rect(3 + k * 5 + 1, y + 2, 3, 5, shade(col, 0.7))
        c.rect(2, y + 6, 28, 1, "#8a8c92")
    for k in range(6):
        c.rect(4 + k * 4, 48, 2, 2, "#ff2a3a" if k % 3 == 0 else "#2a6bff")
        e.rect(4 + k * 4, 48, 2, 2, "#ff2a3a" if k % 3 == 0 else "#2a6bff")
    c.rect(24, 52, 4, 3, "#0a0a0c")
    c.rect(4, 56, 24, 5, "#0a0a0c")
    c.rect(0, 0, 32, 64, "#08080a", outline=True)
    c.text(kana(rng, 2), 2, 51, "#9a9ca2")
    return c, e


def menu_board(seed):
    """32 x 32 A-frame chalkboard (fit): an invented dish name in glyphs, prices, a doodle."""
    rng = np.random.default_rng(seed)
    c = pixel.Canvas(32, 32, "#15201a").noise(0.1, seed=seed)
    c.rect(0, 0, 32, 32, "#4a3020", outline=True)
    c.text(kana(rng, 3), 3, 3, ("#ffe2b8", "#ffb36b", "#e8f4ff")[seed % 3])
    for k in range(3):
        y = 13 + k * 6
        c.text(kana(rng, 2), 3, y, "#c8ccd8")
        c.text(str(int(rng.integers(3, 19))), 22, y, "#ffe14a")
    return c


def lantern(color, seed):
    """32 x 32 paper lantern (box UVs): the paper colour bright in the middle, dark ribs every
    4 texels, black bands top and bottom, a big glyph. Returns (colour, emission)."""
    rng = np.random.default_rng(seed)
    base = {"red": "#c81e1e", "orange": "#e86a1a", "white": "#e8dcc0", "pink": "#e8389a"}[color]
    c = pixel.Canvas(32, 32, base).noise(0.08, seed=seed)
    for y in range(0, 32, 4):
        c.rect(0, y, 32, 1, shade(base, 0.55))
    c.rect(0, 0, 32, 3, "#141010").rect(0, 29, 32, 3, "#141010")
    g = kana(rng, 1)
    c.text(g, 13, 12, "#1a0a08", scale=1)
    e = c.copy()
    e.rect(0, 0, 32, 3, "#000000").rect(0, 29, 32, 3, "#000000")
    return c, e


def tarp(variant, seed):
    """32 x 32 tarp: blue woven plastic, green, orange, or the red-white-blue striped bag
    plastic; grommets along the edge, dirt and sag creases."""
    rng = np.random.default_rng(seed)
    if variant == 3:
        c = pixel.Canvas(32, 32, "#d8d8dc")
        for x in range(0, 32, 8):
            c.rect(x, 0, 3, 32, "#a8222a")
            c.rect(x + 4, 0, 2, 32, "#1f3a8a")
    else:
        col = ("#1f4aa0", "#2a6a3a", "#c85a1a")[variant]
        c = pixel.Canvas(32, 32, col)
        for y in range(0, 32, 2):
            c.rect(0, y, 32, 1, shade(col, 0.88))
    c.noise(0.12, seed=seed)
    for x in range(2, 32, 8):
        c.rect(x, 1, 2, 2, "#c8c8c8")
    blotch(c, rng, 0.3, cell=4)
    c.dither("#101012", 0.18, seed=seed + 3)
    return c


def flags():
    """64 x 8 bunting atlas: eight 8 x 8 pennant colours side by side, each with a light edge."""
    cols = ("#ff2ec4", "#19f6ff", "#ffe14a", "#39ff7a", "#ff7a1a", "#2a6bff", "#e8f4ff", "#ff2a3a")
    c = pixel.Canvas(64, 8, "#000000")
    for k, col in enumerate(cols):
        c.rect(k * 8, 0, 8, 8, shade(col, 0.7))
        c.rect(k * 8, 0, 8, 1, col)
    return c.noise(0.1, seed=61)


def rust_pipe(seed):
    """32 x 32 painted pipe going to rust, with streaks and a faded band."""
    rng = np.random.default_rng(seed)
    c = paint(("#4a5a52", "#5c6470", "#6a3a22")[seed % 3], seed, grime=0.35, scratches=4)
    c.rect(0, 12, 32, 3, "#8a7a2c")
    c.dither("#6a3a22", 0.3, seed=seed + 2)
    for _ in range(4):
        streak(c, rng, int(rng.integers(32)), int(rng.integers(0, 16)), 16, "#3a1a0a", 0.4)
    return c


def scooter_body(color, seed):
    """32 x 32 scooter panels: glossy paint, a pin stripe, an invented model glyph, scuffs."""
    rng = np.random.default_rng(seed)
    c = paint(color, seed, grime=0.15, scratches=7, stickers=1)
    c.rect(0, 12, 32, 1, "#d8d8dc")
    c.text(kana(rng, 2), 4, 18, shade(color, 1.8))
    return c
