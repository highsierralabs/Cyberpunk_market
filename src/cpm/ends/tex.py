"""ends.tex: the module's pixel textures, drawn with numpy on `core.pixel` canvases. Each
function returns a Canvas (or a pair); `mats` turns them into images and materials once.

Every name and word on them is invented (AGENTS.md "Never"): the market is NIGHTWIRE MARKET,
the club VELVET OHM; the shops, the bus line and the posters are made up here.
"""
import numpy as np

from cpm.core import font, pixel
from cpm.core.pixel import Canvas


def _rng(seed):
    return np.random.default_rng(seed)


def blotch(c, rng, amount=0.25, cell=4, region=None):
    """Darken and lighten blocks of cell x cell texels by up to amount (grime in blocks)."""
    x, y, w, h = region or (0, 0, c.w, c.h)
    gw, gh = max(1, w // cell + 1), max(1, h // cell + 1)
    g = 1.0 + amount * (2 * rng.random((gh, gw), dtype=np.float32) - 1)
    f = np.repeat(np.repeat(g, cell, axis=0), cell, axis=1)[:h, :w, None]
    reg = c.a[y:y + h, x:x + w, :3]
    reg[...] = np.clip(reg * f[:reg.shape[0], :reg.shape[1]], 0, 1)
    return c


def streaks(c, rng, n, alpha=0.3, top=0):
    """n vertical rain streaks of grime from row top down."""
    for _ in range(n):
        x = int(rng.integers(0, c.w))
        y = int(rng.integers(top, max(top + 1, c.h // 2)))
        ln = int(rng.integers(6, c.h // 2 + 8))
        reg = c.a[y:y + ln, x:x + 1, :3]
        reg *= (1 - alpha)
    return c


# ----------------------------------------------------------------------------- street


def asphalt():
    """128 x 128 (4 m): dark asphalt with aggregate, cracks, patches and oil stains."""
    rng = _rng(401)
    c = Canvas(128, 128, "asphalt")
    c.noise(0.35, seed=402)
    blotch(c, rng, 0.25, cell=8)
    c.dither("#26272e", 0.08, seed=403)
    c.dither("#08080a", 0.10, seed=404)
    # patches of newer asphalt
    for _ in range(3):
        x, y = int(rng.integers(0, 100)), int(rng.integers(0, 100))
        w, h = int(rng.integers(14, 30)), int(rng.integers(10, 26))
        c.rect(x, y, w, h, "#101116")
        c.noise(0.2, seed=int(rng.integers(1000)), region=(x, y, w, h))
        c.rect(x, y, w, h, "#1f2027", outline=True)
    # cracks
    for _ in range(6):
        x, y = int(rng.integers(0, 128)), int(rng.integers(0, 128))
        for _k in range(int(rng.integers(8, 22))):
            c.pixel(x % 128, y % 128, "#060608")
            x += int(rng.integers(-1, 2))
            y += 1
    # oil stains
    for _ in range(4):
        x, y = int(rng.integers(8, 120)), int(rng.integers(8, 120))
        r = int(rng.integers(3, 7))
        yy, xx = np.mgrid[0:128, 0:128]
        m = (xx - x) ** 2 + ((yy - y) * 1.6) ** 2 < r * r
        c.a[m, :3] *= 0.55
    return c


def puddles(seed=405, size=128, cover=0.32):
    """A Non-Color puddle mask: white where water stands, blocky edges."""
    rng = _rng(seed)
    g = rng.random((size // 8 + 2, size // 8 + 2))
    # smooth the blocks a little so puddles join
    g = (g + np.roll(g, 1, 0) + np.roll(g, 1, 1) + np.roll(np.roll(g, 1, 0), 1, 1)) / 4
    big = np.kron(g, np.ones((8, 8)))[:size, :size]
    fine = rng.random((size, size)) * 0.25
    v = big + fine
    thr = np.quantile(v, 1.0 - cover)
    m = (v > thr).astype(np.float32)
    c = Canvas(size, size, "#000000")
    c.a[..., 0] = m
    c.a[..., 1] = m
    c.a[..., 2] = m
    return c


def paving():
    """64 x 64 (2 m): sidewalk slabs 0.5 m square with dark joints, a few cracked or sunken."""
    rng = _rng(410)
    c = Canvas(64, 64, "#3c3e46")
    c.noise(0.18, seed=411)
    for j in range(4):
        for i in range(4):
            tone = 1.0 + float(rng.uniform(-0.12, 0.12))
            reg = c.a[j * 16:(j + 1) * 16, i * 16:(i + 1) * 16, :3]
            reg *= tone
    for k in range(0, 64, 16):
        c.rect(k, 0, 1, 64, "#1b1c21")
        c.rect(0, k, 64, 1, "#1b1c21")
    c.line(20, 3, 27, 13, "#202127")
    c.line(43, 37, 38, 46, "#202127")
    c.dither("#4c4f58", 0.05, seed=412)
    blotch(c, rng, 0.15, cell=4)
    return c


def kerb():
    """32 x 32: kerb stone, worn edge, dirt."""
    c = Canvas(32, 32, "#6a6c72")
    c.noise(0.2, seed=420)
    c.rect(0, 0, 32, 2, "#8a8c90")
    c.rect(0, 26, 32, 6, "#3a3b40")
    for k in range(0, 32, 16):
        c.rect(k, 0, 1, 32, "#2a2b30")
    return c


def marking(col="#d8d8d0"):
    """32 x 32: road paint worn by tyres."""
    c = Canvas(32, 32, col)
    c.dither("#3a3b40", 0.22, seed=430)
    c.dither("#1a1b20", 0.08, seed=431)
    c.noise(0.12, seed=432)
    return c


def grate():
    """32 x 16: a drain grate's bars."""
    c = Canvas(32, 16, "#0a0a0c")
    for x in range(1, 32, 3):
        c.rect(x, 1, 2, 14, "#3a3c42")
    c.rect(0, 0, 32, 16, "#2a2b30", outline=True)
    return c


def manhole():
    """32 x 32: a round lid's pattern (the lid is an octagon; the corners are road)."""
    c = Canvas(32, 32, "#202126")
    yy, xx = np.mgrid[0:32, 0:32]
    r = np.hypot(xx - 15.5, yy - 15.5)
    c.a[(r > 13) & (r < 15), :3] = (0.12, 0.12, 0.13)
    for k in range(4, 28, 4):
        c.rect(k, 6, 2, 20, "#2e3036")
    c.text("NW", 10, 12, "#3a3c44")
    return c


# ----------------------------------------------------------------------------- facades


def facade(seed, base="#2c2e36", frame="#16171c", bays=4, storeys=2, lit=0.38, warm=0.6, tile=(256, 192)):
    """A facade tile of `bays` x `storeys` windows (each storey 96 texels = 3 m), and its
    emission image: lit windows show a room (a lamp's colour, a figure or a blind), unlit ones
    stay black. Returns (colour Canvas, emission Canvas)."""
    rng = _rng(seed)
    w, h = tile
    c = Canvas(w, h, base)
    c.noise(0.16, seed=seed + 1)
    blotch(c, rng, 0.2, cell=8)
    e = Canvas(w, h, "#000000")
    bw, sh = w // bays, h // storeys
    for s in range(storeys):
        for b in range(bays):
            x0, y0 = b * bw + 10, s * sh + 22
            ww, wh = bw - 20, sh - 40
            c.rect(x0 - 2, y0 - 2, ww + 4, wh + 4, frame)
            c.rect(x0, y0, ww, wh, "#0b0d14")
            c.rect(x0, y0 + wh // 2, ww, 1, frame)
            c.rect(x0 + ww // 2, y0, 1, wh, frame)
            c.rect(x0 - 3, y0 + wh + 2, ww + 6, 2, "#4a4c54")  # sill
            if rng.random() < lit:
                if rng.random() < warm:
                    room = ("#ffb36b", "#ffcf8a", "#e8955a")[int(rng.integers(3))]
                else:
                    room = ("#7ad8ff", "#b48aff", "#ff7ad0", "#8affc8")[int(rng.integers(4))]
                e.rect(x0, y0, ww, wh, room)
                e.noise(0.25, seed=int(rng.integers(10000)), region=(x0, y0, ww, wh))
                kind = int(rng.integers(4))
                if kind == 0:  # a blind half down
                    e.rect(x0, y0, ww, int(rng.integers(4, wh // 2)), "#3a2a1a")
                    for yy in range(y0, y0 + wh // 2, 3):
                        e.rect(x0, yy, ww, 1, "#20160c")
                elif kind == 1:  # a figure
                    fx = x0 + int(rng.integers(4, max(5, ww - 10)))
                    e.rect(fx, y0 + wh - 22, 7, 22, "#120c0a")
                    e.rect(fx + 1, y0 + wh - 29, 5, 6, "#120c0a")
                elif kind == 2:  # a shelf and a plant
                    e.rect(x0, y0 + wh - 10, ww, 3, "#2a1a10")
                    e.rect(x0 + 3, y0 + wh - 18, 5, 8, "#1c3a1c")
                else:  # a TV's flicker
                    e.rect(x0 + ww // 3, y0 + wh // 3, ww // 3, wh // 4, "#cfe8ff")
                c.a[y0:y0 + wh, x0:x0 + ww, :3] = e.a[y0:y0 + wh, x0:x0 + ww, :3] * 0.35
            # mullions on the emission too, so the frames stay dark
            e.rect(x0, y0 + wh // 2, ww, 1, "#000000")
            e.rect(x0 + ww // 2, y0, 1, wh, "#000000")
        c.rect(0, s * sh, w, 3, "#202128")  # floor line
    streaks(c, rng, 30, alpha=0.25)
    return c, e


def shopfront(seed, glow, items="#2a1a10", text=""):
    """128 x 96 (4 m x 3 m): a lit shop seen through glass: shelves of goods, a counter, a
    figure, a lamp's colour; optional invented text on the glass. Emissive."""
    rng = _rng(seed)
    c = Canvas(128, 96, glow)
    c.gradient(glow, "#1a1418", region=(0, 0, 128, 96))
    c.noise(0.15, seed=seed + 1)
    for row in range(3):
        y = 14 + row * 20
        c.rect(4, y + 12, 70, 3, items)
        x = 6
        while x < 70:
            w = int(rng.integers(3, 7))
            h = int(rng.integers(5, 11))
            col = ("#e04a4a", "#4ae0c0", "#e0d04a", "#d8d8d8", "#4a7ae0", "#e08a3a")[int(rng.integers(6))]
            c.rect(x, y + 12 - h, w, h, col)
            x += w + 1
    c.rect(78, 56, 46, 30, "#1a1014")  # counter
    c.rect(78, 56, 46, 2, "#3a2a2a")
    c.rect(96, 30, 10, 26, "#0c0a0c")  # clerk
    c.rect(98, 22, 7, 8, "#0c0a0c")
    c.rect(0, 0, 128, 6, "#fff4e0")  # ceiling light strip
    if text:
        tw, _ = pixel.text_size(text)
        c.text(text, 64 - tw // 2, 86, "#ffffff")
    return c


def shutter(seed):
    """64 x 64: a rolled-down steel shutter with slats, rust and tags."""
    rng = _rng(seed)
    c = Canvas(64, 64, "#4a4d55")
    for y in range(0, 64, 3):
        c.rect(0, y, 64, 1, "#2e3036")
    c.noise(0.2, seed=seed + 1)
    blotch(c, rng, 0.25, cell=4)
    c.dither("#6a3a22", 0.08, seed=seed + 2)
    tag = font.kana(3, seed)
    c.text(tag, 6 + int(rng.integers(20)), 20 + int(rng.integers(20)),
           ("#ff2ec4", "#19f6ff", "#ffe14a")[int(rng.integers(3))], scale=2)
    return c


def awning(col, stripe):
    """32 x 32: striped fabric, wet and dirty."""
    c = Canvas(32, 32, col)
    for x in range(0, 32, 8):
        c.rect(x, 0, 4, 32, stripe)
    c.noise(0.2, seed=440)
    c.rect(0, 28, 32, 4, "#101014")
    return c


# ----------------------------------------------------------------------------- vehicles


def car_paint(col, seed):
    """32 x 32: a car's paint with grime toward the bottom and rain beads."""
    c = Canvas(32, 32, col)
    c.noise(0.08, seed=seed)
    c.rect(0, 24, 32, 8, (0.0, 0.0, 0.0, 0.35))
    c.dither("#8a93a8", 0.012, seed=seed + 1)
    return c


def car_glass():
    """32 x 32: tinted glass with a streak of reflected street light."""
    c = Canvas(32, 32, "#0a0e16")
    c.noise(0.2, seed=450)
    c.line(4, 30, 20, 2, "#2a3446")
    c.line(5, 30, 21, 2, "#1e2636")
    c.dither("#5a6a8a", 0.05, seed=451)
    return c


def plate(text):
    """32 x 8: an invented number plate."""
    c = Canvas(32, 8, "#e8e4d0")
    c.rect(0, 0, 32, 8, "#202020", outline=True)
    tw, _ = pixel.text_size(text)
    c.text(text, max(1, 16 - tw // 2), 1, "#101010")
    return c


def bus_side(seed):
    """256 x 64 (11 m x 2.75 m in fit UVs): a night bus's side: a lit window band with
    passengers, an advertisement for an invented noodle brand, the line's livery."""
    rng = _rng(seed)
    c = Canvas(256, 64, "#1f6a5a")
    c.rect(0, 46, 256, 18, "#164a40")
    c.rect(0, 44, 256, 2, "#ffe14a")
    c.noise(0.08, seed=seed + 1)
    e = Canvas(256, 64, "#000000")
    for k in range(7):
        x = 6 + k * 35
        c.rect(x, 8, 31, 24, "#0a0c10")
        e.rect(x, 8, 31, 24, "#ffe8c0")
        e.gradient("#fff0d0", "#c8a070", region=(x, 8, 31, 24))
        if rng.random() < 0.7:
            px = x + int(rng.integers(3, 20))
            e.rect(px, 16, 8, 16, "#20160e")
            e.rect(px + 2, 11, 5, 6, "#20160e")
        if rng.random() < 0.4:
            px = x + int(rng.integers(3, 20))
            e.rect(px, 18, 7, 14, "#2a1a12")
            e.rect(px + 1, 13, 5, 6, "#2a1a12")
        c.a[8:32, x:x + 31, :3] = e.a[8:32, x:x + 31, :3] * 0.4
    c.rect(4, 36, 248, 1, "#0a0c10")
    # an ad panel low on the side
    c.rect(90, 47, 80, 15, "#ff2ec4")
    c.text("ZIPZIP NOODLE", 92, 51, "#ffffff")
    c.text("LINE 7", 10, 50, "#ffe14a")
    e.rect(90, 47, 80, 15, "#5a0a3a")
    e.text("ZIPZIP NOODLE", 92, 51, "#ffffff")
    return c, e


def bus_sign(text="7 HARBOR LOOP"):
    """64 x 8: the bus's orange LED destination board (emissive)."""
    c = Canvas(64, 8, "#000000")
    tw, _ = pixel.text_size(text)
    c.text(text, max(0, 32 - tw // 2), 1, "#ff9a20")
    return c


def van_side(seed, name="HOTPOT GO"):
    """128 x 64 (fit UVs): a delivery van's side: invented name and a pictogram."""
    c = Canvas(128, 64, "#c8c4b8")
    c.noise(0.1, seed=seed)
    c.rect(0, 50, 128, 14, "#2a2a30")
    c.rect(0, 46, 128, 4, "#d42a1a")
    tw, _ = pixel.text_size(name, scale=2)
    c.text(name, 64 - tw // 2, 14, "#d42a1a", scale=2)
    c.text(font.kana(6, seed), 40, 34, "#2a2a30")
    c.rect(8, 6, 4, 40, "#2a2a30")
    c.rect(0, 24, 128, 1, "#8a8680")
    c.dither("#3a3a40", 0.015, seed=seed + 2)
    return c


def taxi_sign():
    """32 x 8: a taxi's roof sign."""
    c = Canvas(32, 8, "#ffe14a")
    c.text("TAXI", 4, 1, "#101010")
    return c


# ----------------------------------------------------------------------------- the club


def club_facade():
    """128 x 128 (4 m): the club's dark cladding: riveted panels, a wet sheen of grime, posters'
    ghosts."""
    rng = _rng(470)
    c = Canvas(128, 128, "#1a1822")
    c.noise(0.15, seed=471)
    for k in range(0, 128, 32):
        c.rect(k, 0, 2, 128, "#0c0b10")
        c.rect(0, k, 128, 2, "#0c0b10")
        for j in range(4, 128, 12):
            c.pixel(k + 4, j, "#3a3846")
            c.pixel(k + 28, j, "#3a3846")
    blotch(c, rng, 0.25, cell=8)
    streaks(c, rng, 24, alpha=0.3)
    return c


def poster(seed, title, sub, col):
    """48 x 64: a gig poster for invented acts."""
    rng = _rng(seed)
    c = Canvas(48, 64, "#120a1e")
    c.gradient("#120a1e", col, region=(0, 0, 48, 64))
    # a sun with stripes, the genre's shorthand
    yy, xx = np.mgrid[0:64, 0:48]
    m = np.hypot(xx - 24, yy - 30) < 14
    c.a[m, :3] = (1.0, 0.55, 0.2)
    for y in range(32, 46, 3):
        c.rect(8, y, 32, 1, "#120a1e")
    c.rect(0, 44, 48, 20, "#0a0612")
    for x in range(0, 48, 6):
        c.line(24, 44, x * 2 - 24, 63, "#ff2ec4")
    tw, _ = pixel.text_size(title)
    c.text(title, max(0, 24 - tw // 2), 4, "#ffffff")
    tw, _ = pixel.text_size(sub)
    c.text(sub, max(0, 24 - tw // 2), 14, "#19f6ff")
    c.noise(0.1, seed=seed)
    if rng.random() < 0.5:
        c.rect(0, int(rng.integers(40, 60)), 48, 4, (0.0, 0.0, 0.0, 0.5))
    return c


def club_inside(frame=0):
    """128 x 96: the glow seen through the club's door: light and haze, not a picture. A hall
    going down, magenta haze brightest at its middle, a few beams of light slanting down
    through it, a light bar and the far wall's light grid. Emissive.

    T11: the hall held fourteen dancers' silhouettes 16 to 26 texels tall, which read from the
    alley as a flat skyline picture in the doorway; the beams and the haze read as light."""
    rng = _rng(480 + frame)
    c = Canvas(128, 96, "#2a0a3a")
    c.gradient("#ff3ad0", "#1a0628", region=(0, 0, 128, 96))
    # a brighter core of haze in the middle of the hall
    c.gradient("#ff8ae4", "#a0209a", region=(40, 18, 48, 40))
    # beams from the ceiling, slanting down, broken by the haze
    for k in range(7):
        x0 = int(rng.integers(4, 120))
        dx = int(rng.integers(-14, 15))
        col = ("#ffb0f0", "#8af0ff", "#ffb0f0", "#ffd0f8")[k % 4]
        c.line(x0, 9, x0 + dx, 58, col)
        c.line(x0 + 1, 9, x0 + dx + 1, 58, col)
    # the far wall's light grid
    for x in range(8, 128, 14):
        c.rect(x, 6, 8, 3, "#19f6ff")
    c.rect(0, 20, 128, 2, "#ffe14a")
    # steps down into the room
    for k in range(6):
        y = 60 + k * 6
        c.rect(0, y, 128, 2, "#3a0c40")
    c.dither("#7a1a70", 0.08, seed=481)
    return c


def stencil(text, col="#d8d8dc", w=64, h=16):
    """A small stencilled label (fire exit, no parking) in invented words."""
    c = Canvas(w, h, "#000000")
    c.a[..., 3] = 0.0
    tw, _ = pixel.text_size(text)
    c.text(text, max(0, w // 2 - tw // 2), max(0, h // 2 - 4), col)
    return c
