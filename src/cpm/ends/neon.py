"""ends.neon: neon lettering from the kit's bitmap font, and the two signs this module fills:
the market's name over the alley's mouth (`SIGN_SLOTS["market_sign"]`, an arch facing the
street) and the club's name over its door (`SIGN_SLOTS["club_sign"]`, on its front).

A glyph's strokes are runs of its 5 x 7 cells joined into straight tubes: horizontal runs,
vertical runs, diagonal links between cells that touch only at a corner, and a short tube for a
lone cell. The idea follows Cyberpunk_building's signs (MIT), src/cpb/signs/strokes.py,
2026-12-14; this is a new, smaller version.

The market is NIGHTWIRE MARKET and the club VELVET OHM: both names invented here.
"""
import math

from mathutils import Vector

from cpm.core import font, layout

from . import kit
from . import mats as _mats

MARKET_NAME = "NIGHTWIRE"
MARKET_SUB = "MARKET"
CLUB_NAME = ("VELVET", "OHM")
NEON_STRENGTH = 2.5
"""Sign emission: AGENTS.md keeps sign neon at about 1.5 to 3 and gets the glow from bloom."""


def _on(rows, c, r):
    return 0 <= r < len(rows) and 0 <= c < len(rows[0]) and rows[r][c] == "#"


def glyph_segments(ch):
    """[((c0, r0), (c1, r1)), ...]: a character's strokes between cell centres (row 0 the top)."""
    rows = font.glyph(ch)
    h, w = len(rows), len(rows[0])
    segs, used = [], set()
    for r in range(h):
        c = 0
        while c < w:
            if _on(rows, c, r):
                c1 = c
                while _on(rows, c1 + 1, r):
                    c1 += 1
                if c1 > c:
                    segs.append(((c, r), (c1, r)))
                    used.update((k, r) for k in range(c, c1 + 1))
                c = c1 + 1
            else:
                c += 1
    for c in range(w):
        r = 0
        while r < h:
            if _on(rows, c, r):
                r1 = r
                while _on(rows, c, r1 + 1):
                    r1 += 1
                if r1 > r:
                    segs.append(((c, r), (c, r1)))
                    used.update((c, k) for k in range(r, r1 + 1))
                r = r1 + 1
            else:
                r += 1
    for d in (1, -1):
        for r in range(h):
            for c in range(w):
                if not _on(rows, c, r):
                    continue
                if _on(rows, c + d, r + 1) and not _on(rows, c + d, r) and not _on(rows, c, r + 1):
                    # start a diagonal run only at its top end
                    if _on(rows, c - d, r - 1) and not _on(rows, c - d, r) and not _on(rows, c, r - 1):
                        continue
                    cc, rr = c, r
                    while _on(rows, cc + d, rr + 1) and not _on(rows, cc + d, rr) and not _on(rows, cc, rr + 1):
                        cc, rr = cc + d, rr + 1
                    segs.append(((c, r), (cc, rr)))
                    used.add((c, r))
                    used.add((cc, rr))
    for r in range(h):
        for c in range(w):
            if _on(rows, c, r) and (c, r) not in used:
                segs.append(((c - 0.3, r), (c + 0.3, r)))
    return segs


def text_width(text, cell, spacing=1):
    """The width in metres of a line of text at cell metres a font cell."""
    n = len(text)
    return (n * (font.GLYPH_W + spacing) - spacing) * cell if n else 0.0


class Frame:
    """A sign's plane: centre, normal (the viewers' side), right (to a viewer's right), up +Z.
    `p(u, v, w)` is the point u metres right, v up and w out toward the viewers."""

    def __init__(self, center, normal):
        self.c = Vector(center)
        self.n = Vector(normal).normalized()
        self.r = Vector((-self.n.y, self.n.x, 0.0)).normalized()
        self.up = Vector((0.0, 0.0, 1.0))

    def p(self, u, v, w=0.0):
        return tuple(self.c + self.r * u + self.up * v + self.n * w)


def text_tubes(m, fr, text, u0, v_top, cell, radius, mat, w=0.0, spacing=1, alt=None):
    """Neon tubes spelling text on frame fr, its top-left cell centre at (u0, v_top), out w
    from the plane. alt: {character index: material} for letters of their own (a buzzing one).
    Returns the number of tubes."""
    n = 0
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        cm = (alt or {}).get(i, mat)
        ox = u0 + i * (font.GLYPH_W + spacing) * cell
        for (c0, r0), (c1, r1) in glyph_segments(ch):
            a = Vector((ox + c0 * cell, v_top - r0 * cell))
            b = Vector((ox + c1 * cell, v_top - r1 * cell))
            d = (b - a)
            ext = d.normalized() * radius if d.length > 1e-9 else Vector((0, 0))
            a, b = a - ext, b + ext
            m.tube([fr.p(a.x, a.y, w), fr.p(b.x, b.y, w)], radius, cm, sides=4)
            n += 1
    return n


def rect_tube(m, fr, u0, v0, u1, v1, radius, mat, w=0.0):
    """A neon outline of a rectangle on frame fr."""
    pts = [fr.p(u0, v0, w), fr.p(u1, v0, w), fr.p(u1, v1, w), fr.p(u0, v1, w)]
    return m.tube(pts, radius, mat, sides=4, closed=True)


# ----------------------------------------------------------------------------- the market sign


def market_sign(ctx):
    """NIGHTWIRE MARKET over the mouth: a steel truss across the alley between the two building
    faces, a dark board hung from it in the slot's rectangle, the name in pink neon tubes on the
    street side with the word MARKET and invented glyphs in cyan under it, a cyan arch tube over
    the truss, and the back (the alley side) lettered in yellow glyphs. The street side's letters
    hold steady (the film opens under them and its last image is the hero; T11, P9); one glyph
    on the back buzzes. Returns the lettering objects (tagged cpm_neon, cpm_slot=market_sign)."""
    M = _mats.get(ctx)
    slot = layout.SIGN_SLOTS["market_sign"]
    fr = Frame(slot.center, slot.normal)
    back = Frame(slot.center, tuple(-v for v in slot.normal))
    W, H = slot.size
    depth = 0.22
    steel = M.metal("steel_dark", "steel_dark", 0.45)
    board = M.surf("sign_board", lambda: _board_canvas(), roughness=0.6, metallic=0.4)
    frame_m = kit.Mesh()
    cx, cy, cz = slot.center
    frame_m.box((depth, W, H), (cx, cy, cz), board)
    # the truss: two chords from wall to wall, verticals and diagonals between them
    y0, y1 = -layout.ALLEY_Y, layout.ALLEY_Y
    zt, zb = cz + H / 2 + 0.75, cz + H / 2 + 0.2
    for z in (zt, zb):
        frame_m.box((0.14, y1 - y0, 0.14), (cx, 0.0, z), steel)
    k = 12
    for i in range(k + 1):
        y = y0 + (y1 - y0) * i / k
        frame_m.box((0.08, 0.08, zt - zb), (cx, y, (zt + zb) / 2), steel)
        if i < k:
            y2 = y0 + (y1 - y0) * (i + 1) / k
            a, b = (cx, y, zb), (cx, y2, zt) if i % 2 == 0 else (cx, y2, zb)
            if i % 2:
                a, b = (cx, y, zt), (cx, y2, zb)
            frame_m.tube([a, b], 0.03, steel, sides=4)
    # hangers from the lower chord to the board, wall plates at both ends
    for y in (-W / 2 + 0.4, -1.2, 1.2, W / 2 - 0.4):
        frame_m.box((0.04, 0.04, zb - (cz + H / 2)), (cx, y, (zb + cz + H / 2) / 2), steel)
    for y in (y0 + 0.05, y1 - 0.05):
        frame_m.box((0.5, 0.1, zt - zb + 0.5), (cx, y, (zt + zb) / 2), steel)
    fo = frame_m.emit(ctx, "market_sign_frame")
    kit.tag(fo, "cpm_prop", "sign_gantry")

    pink = M.neon("neon_pink", NEON_STRENGTH)
    cyan = M.neon("neon_cyan", NEON_STRENGTH)
    yellow = M.neon("neon_yellow", NEON_STRENGTH)
    buzz = M.neon_flicker("neon_market_buzz", "neon_yellow", seed=4401, kind="buzz", strength=NEON_STRENGTH)
    letters = kit.Mesh()
    w_out = depth / 2 + 0.06
    cell = 0.105
    tw = text_width(MARKET_NAME, cell)
    text_tubes(letters, fr, MARKET_NAME, -tw / 2, H / 2 - 0.16, cell, 0.032, pink, w=w_out)
    sub = font.kana(3, 4402) + " " + MARKET_SUB + " " + font.kana(3, 4403)
    c2 = 0.048
    tw2 = text_width(sub, c2)
    text_tubes(letters, fr, sub, -tw2 / 2, -H / 2 + 0.12 + 6 * c2, c2, 0.018, cyan, w=w_out)
    rect_tube(letters, fr, -W / 2 + 0.08, -H / 2 + 0.08, W / 2 - 0.08, H / 2 - 0.08, 0.022, cyan, w=w_out)
    # the arch over the truss, both sides
    pts = []
    for i in range(17):
        t = i / 16
        u = -W / 2 + 0.1 + (W - 0.2) * t
        v = (zt - cz) + 0.12 + 0.75 * math.sin(math.pi * t)
        pts.append(fr.p(u, v, 0.0))
    letters.tube(pts, 0.035, cyan, sides=4)
    # the back, toward the alley: invented glyphs and THANK YOU
    bk = font.kana(5, 4404)
    cb = 0.11
    twb = text_width(bk, cb)
    text_tubes(letters, back, bk, -twb / 2, H / 2 - 0.17, cb, 0.03, yellow, w=w_out, alt={3: buzz})
    ty = "THANK YOU"
    twt = text_width(ty, 0.045)
    text_tubes(letters, back, ty, -twt / 2, -H / 2 + 0.12 + 6 * 0.045, 0.045, 0.016, pink, w=w_out)
    out = kit.emit_split(ctx, letters, "market_sign_neon", max_faces=2800)
    for o in out:
        kit.tag(o, "cpm_neon", True)
        kit.tag(o, "cpm_slot", "market_sign")
    # its spill: pink light down onto the mouth's floor and the sidewalk
    lo = kit.light(ctx, "market_sign_spill", "AREA", (cx - 0.6, cy, cz - H / 2 - 0.3), 260.0, (1.0, 0.25, 0.7),
                   "sign_spill", size=(1.0, 6.0), volume=False)
    kit.aim(lo, (cx - 3.0, cy, 0.0))
    return out


def _board_canvas():
    from cpm.core.pixel import Canvas
    c = Canvas(64, 64, "#141419")
    c.noise(0.2, seed=4410)
    for k in range(0, 64, 16):
        c.rect(k, 0, 1, 64, "#0a0a0d")
    for k in range(4, 64, 8):
        c.pixel(2, k, "#3a3c44")
        c.pixel(61, k, "#3a3c44")
    c.dither("#6a3a22", 0.04, seed=4411)
    return c


# ----------------------------------------------------------------------------- the club's sign


def club_sign(ctx, pulse_mats):
    """VELVET OHM over the club's door: a black board on the front, an omega logo of two magenta
    tubes on its left, VELVET in pink and OHM in cyan beside it, and a border of bulbs chasing
    round it (pulse_mats: the three chase materials, from `club`). Returns the lettering objects
    (tagged cpm_neon, cpm_slot=club_sign, cpm_club=sign)."""
    M = _mats.get(ctx)
    slot = layout.SIGN_SLOTS["club_sign"]
    fr = Frame(slot.center, slot.normal)
    W, H = slot.size
    board = M.surf("club_board", lambda: _board_canvas(), roughness=0.5, metallic=0.5)
    bm = kit.Mesh()
    cx, cy, cz = slot.center
    bm.box((0.18, W, H), (layout.CLUB_END.front_x - 0.09, cy, cz), board)
    bo = bm.emit(ctx, "club_sign_board")
    kit.tag(bo, "cpm_prop", "sign_board")

    pink = M.neon("neon_pink", NEON_STRENGTH)
    cyan = M.neon("neon_cyan", NEON_STRENGTH)
    mag = M.neon("neon_magenta", NEON_STRENGTH)
    m = kit.Mesh()
    w_out = 0.12
    # the omega: a ring open at the bottom with two feet, twice
    lu, lv, R = -W / 2 + 1.0, 0.08, 0.72
    open_deg = 40.0
    for rr in (R, R - 0.14):
        pts = []
        for i in range(19):
            # phi from the bottom, round by the right side and over the top to the left
            phi = math.radians(open_deg + (360.0 - 2 * open_deg) * i / 18)
            pts.append(fr.p(lu + rr * math.sin(phi), lv - rr * math.cos(phi), w_out))
        m.tube(pts, 0.035, mag, sides=4)
    for s in (-1, 1):
        x = lu + s * R * math.sin(math.radians(open_deg))
        z = lv - R * math.cos(math.radians(open_deg))
        m.tube([fr.p(x, z, w_out), fr.p(x + s * 0.35, z, w_out)], 0.035, mag, sides=4)
    cell = 0.125
    u0 = -W / 2 + 2.1
    text_tubes(m, fr, CLUB_NAME[0], u0, H / 2 - 0.17, cell, 0.036, pink, w=w_out)
    text_tubes(m, fr, CLUB_NAME[1], u0 + 0.9, H / 2 - 0.17 - 8 * cell - 0.12, cell, 0.036, cyan, w=w_out)
    out = kit.emit_split(ctx, m, "club_sign_neon", max_faces=2800)
    for o in out:
        kit.tag(o, "cpm_neon", True)
        kit.tag(o, "cpm_slot", "club_sign")
        kit.tag(o, "cpm_club", "sign")
    # the chasing bulbs round the board's edge
    bulbs = kit.Mesh()
    n_u, n_v = 28, 9
    pts = []
    for i in range(n_u):
        pts.append((-W / 2 + 0.1 + (W - 0.2) * i / (n_u - 1), H / 2 - 0.08))
    for i in range(1, n_v):
        pts.append((W / 2 - 0.1, H / 2 - 0.08 - (H - 0.16) * i / (n_v - 1)))
    for i in range(1, n_u):
        pts.append((W / 2 - 0.1 - (W - 0.2) * i / (n_u - 1), -H / 2 + 0.08))
    for i in range(1, n_v - 1):
        pts.append((-W / 2 + 0.1, -H / 2 + 0.08 + (H - 0.16) * i / (n_v - 1)))
    for i, (u, v) in enumerate(pts):
        bulbs.box((0.06, 0.06, 0.06), fr.p(u, v, 0.05), pulse_mats[i % len(pulse_mats)])
    bu = bulbs.emit(ctx, "club_sign_bulbs")
    kit.tag(bu, "cpm_prop", "marquee_bulbs")
    # T11: cyan, like OHM's tubes, where magenta (0.9, 0.2, 1.0) added to the doorway's wash
    lo = kit.light(ctx, "club_sign_spill", "AREA", (cx - 0.7, cy, cz - H / 2 - 0.2), 160.0, (0.3, 0.75, 1.0),
                   "sign_spill", size=(0.6, 5.0), volume=False)
    kit.aim(lo, (cx - 4.0, cy, 0.0))
    return out
