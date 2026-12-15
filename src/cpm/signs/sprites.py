"""The hologram advertisements as pixel-art sprite sheets, drawn with numpy.

Each `*_sheet()` returns a `Sheet`: the `core.pixel.SpriteSheet`, the play order
(`sequence`, indices into the sheet), `hold` (loop frames per sprite frame; len(sequence) *
hold divides the loop, 288) and `glitch` (the sheet frames that are glitches, for the
emission's stutter). Pure numpy; only `SpriteSheet.to_image` needs Blender.

Colours are display (sRGB) values. Fills are translucent and outlines bright, white only in
thin highlights, so a hologram reads as coloured light with the night behind it, not as a
pasted picture or a pane of glass.

The koi, the dancer and the glitch are adapted from Cyberpunk_building (MIT),
src/cpb/signs/sprites.py, 2026-12-14; the other sheets are new.
"""
import math
from dataclasses import dataclass, field

import numpy as np

from cpm.core import anim, font, pixel
from . import draw as D
from .names import HOLO, kana, say

CYAN = "#5ff8ff"
CYAN_HI = "#c8ffff"
CYAN_DEEP = "#1aa6c8"
PINK = "#ff4fd8"
PINK_HI = "#ffc0ee"
MAGENTA = "#c43cff"
VIOLET = "#9b5cff"
ORANGE = "#ff7a2a"
RED = "#ff3a3a"
WHITE = "#f4f8ff"
YELLOW = "#ffe35a"
GOLD = "#ffc83a"
GREEN = "#5aff9a"


@dataclass
class Sheet:
    sheet: pixel.SpriteSheet
    sequence: list
    hold: int
    glitch: list = field(default_factory=list)

    @property
    def frames(self):
        return self.sheet.frames

    def check(self):
        n = len(self.sequence) * self.hold
        assert n and anim.LOOP_FRAMES % n == 0, "sequence * hold = %d does not divide the loop" % n
        assert all(0 <= s < self.frames for s in self.sequence)
        return self


def _c(col, a):
    return pixel.color(col, alpha=a)


def _lap_with_glitch(lap, laps, glitch_lap, at, glitch_frames):
    """laps repetitions of lap; in lap `glitch_lap` the entries from `at` are replaced by the
    glitch frames."""
    seq = []
    for k in range(laps):
        cyc = list(lap)
        if k == glitch_lap:
            for j, g in enumerate(glitch_frames):
                cyc[at + j] = g
        seq += cyc
    return seq


def _star(c, x, y, col, big=False):
    c.pixel(x, y, col)
    for k in (1, 2) if big else (1,):
        for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
            c.pixel(x + dx, y + dy, col)


def _text_c(c, s, y, col, scale=1):
    """Text centred across the canvas at row y."""
    w, _ = pixel.text_size(s, scale)
    c.text(say(s), (c.w - w) // 2, y, col, scale=scale)


# ----------------------------------------------------------------------------- bowl


def bowl_frame(c, i, n):
    ph = i / n
    yy = D.grid(c)[1]
    # steam: three wisps rising, broken into puffs that climb
    for k, x0 in enumerate((15, 23, 31)):
        for s in range(0, 20):
            y = 26 - s
            t = (s / 20.0 - ph + k * 0.33) % 1.0
            if t > 0.5:
                continue
            x = x0 + 2.2 * math.sin(2 * math.pi * (s / 12.0 - ph) + k * 2.0)
            D.put(c, D.disc_mask(c, x, y, 0.9 + s / 16.0), _c(CYAN_HI, 0.5 * (1 - s / 22.0)))
    lift = 0.5 - 0.5 * math.cos(2 * math.pi * ph)
    # bowl body (lower half), its band and its foot
    body = D.ellipse_mask(c, 24, 31, 18, 13) & (yy > 31)
    D.put(c, body, _c(RED, 0.6))
    D.put(c, body & (yy > 35) & (yy < 38.5), _c(PINK, 0.8))
    for x in range(8, 41, 5):
        D.put(c, body & D.poly_mask(c, [(x, 35), (x + 2.5, 38.5), (x + 5, 35)]), _c(MAGENTA, 0.85))
    D.put(c, D.poly_mask(c, [(17, 43), (31, 43), (29, 46), (19, 46)]), _c(RED, 0.8))
    D.edge(c, _c(PINK_HI, 1.0))
    # broth, the noodles in it, toppings
    D.put(c, D.ellipse_mask(c, 24, 31, 16.5, 3.4), _c(ORANGE, 0.75))
    for k in range(3):
        for x in range(10, 39):
            y = 30 + k + 0.8 * math.sin(x * 0.9 + k * 1.7 + ph * 2 * math.pi)
            c.pixel(x, int(y), YELLOW)
    D.put(c, D.ellipse_mask(c, 15, 30, 3.2, 2.0), _c(WHITE, 0.9))
    D.put(c, D.disc_mask(c, 15.5, 30, 1.2), _c(GOLD, 1.0))
    D.put(c, D.poly_mask(c, [(33, 22), (39, 24), (37, 31), (32, 30)]), _c(GREEN, 0.7))
    for (x, y) in ((21, 30), (23, 32), (30, 31), (19, 32), (26, 29)):
        c.pixel(x, y, GREEN)
    D.put(c, D.ring_mask(c, 24, 31, 18, 4.0, 1.0), _c(PINK_HI, 1.0))
    # chopsticks lifting a bunch of noodles up and down
    tip = np.array([27.0, 22.0 - 9.0 * lift])
    D.put(c, D.line_mask(c, tip[0] + 15, tip[1] - 16, tip[0], tip[1], 1.4), _c(GOLD, 1.0))
    D.put(c, D.line_mask(c, tip[0] + 17, tip[1] - 13, tip[0] + 2, tip[1] + 1, 1.4), _c(ORANGE, 1.0))
    for k in range(4):
        x0 = tip[0] - 1 + k * 1.3
        for y in range(int(tip[1]) + 1, 31):
            x = x0 + 0.9 * math.sin(y * 0.8 + k * 1.9 + ph * 4 * math.pi)
            c.pixel(int(x), y, YELLOW)
    # the name, blinking on and off with the lift
    if lift > 0.25:
        c.text(say(kana(93, 3)), 2, 2, PINK)
    D.corners(c, _c(CYAN, 0.8), 5, 0)
    return c


def bowl_sheet():
    n = 16
    sh = pixel.SpriteSheet(48, 48, n + 1)
    for i in range(n):
        bowl_frame(sh.frame(i), i, n)
    sh.frame(n).stamp(D.glitch(sh.frame(5), seed=93), 0, 0, use_alpha=False)
    seq = _lap_with_glitch(list(range(n)), 6, 3, 9, [n])
    return Sheet(sh, seq, 3, [n]).check()


# ----------------------------------------------------------------------------- koi


def _fish(c, phase, cx, cy, rx, ry, direction, length, scale, body, patches, patch_col, fin_col, eye_col,
          wiggles=3):
    """A koi seen from above swimming round an ellipse; drawn on its own layer, edged."""
    layer = pixel.Canvas(c.w, c.h, (0, 0, 0, 0))
    K = 14
    a0 = direction * 2 * math.pi * phase
    pts, nrm = [], []
    for k in range(K + 1):
        a = a0 - direction * k * length
        p = np.array([cx + rx * math.cos(a), cy + ry * math.sin(a)])
        d = np.array([-rx * math.sin(a), ry * math.cos(a)]) * direction
        d /= np.linalg.norm(d) + 1e-9
        nv = np.array([-d[1], d[0]])
        sway = 2.2 * scale * math.sin(2 * math.pi * wiggles * phase - k * 0.55) * (k / K) ** 1.3
        pts.append(p + nv * sway)
        nrm.append(nv)
    radii = [scale * r for r in (3.0, 3.8, 4.1, 4.1, 3.9, 3.6, 3.2, 2.9, 2.5, 2.1, 1.7, 1.4, 1.1, 0.9, 0.8)]
    for s in (1, -1):
        p = pts[3] + nrm[3] * s * (radii[3] + 1.4 * scale)
        d = pts[2] - pts[4]
        ang = math.atan2(d[1], d[0]) + s * 0.9
        D.put(layer, D.ellipse_mask(layer, p[0], p[1], 2.4 * scale, 1.1 * scale, ang), _c(fin_col, 0.55))
    d = pts[K] - pts[K - 1]
    d /= np.linalg.norm(d) + 1e-9
    nv = np.array([-d[1], d[0]])
    flap = math.sin(2 * math.pi * wiggles * phase - K * 0.55) * 1.1 * scale
    t = pts[K]
    tail = [tuple(t), tuple(t + d * 5.0 * scale + nv * (3.2 * scale + flap)), tuple(t + d * 2.9 * scale),
            tuple(t + d * 5.0 * scale - nv * (3.2 * scale - flap))]
    D.put(layer, D.poly_mask(layer, tail), _c(fin_col, 0.6))
    for k in range(K, -1, -1):
        p = pts[k]
        D.put(layer, D.disc_mask(layer, p[0], p[1], radii[k]), _c(body, 0.7))
    for k in patches:
        p = pts[k] + nrm[k] * 0.6 * scale * (1 if k % 2 else -1)
        D.put(layer, D.disc_mask(layer, p[0], p[1], radii[k] * 0.75), _c(patch_col, 0.9))
    D.edge(layer, _c(CYAN_HI, 1.0))
    for s in (1, -1):
        e = pts[0] + nrm[0] * s * 1.7 * scale
        layer.pixel(int(e[0]), int(e[1]), eye_col)
    D.layer_over(c, layer)
    return c


def koi_frame(c, i, n=24):
    ph = i / n
    for (x, y, r, notch) in ((10, 33, 5, 0.6), (66, 9, 4.5, 2.4), (62, 35, 3.2, 4.0), (30, 6, 2.8, 1.2)):
        m = D.disc_mask(c, x, y, r)
        m &= ~D.poly_mask(c, [(x, y), (x + 8 * math.cos(notch - 0.35), y + 8 * math.sin(notch - 0.35)),
                              (x + 8 * math.cos(notch + 0.35), y + 8 * math.sin(notch + 0.35))])
        D.put(c, m, _c(GREEN, 0.3))
        D.put(c, D.ring_mask(c, x, y, r, r, 1.0) & m, _c(GREEN, 0.6))
    for k, (x, y) in enumerate(((20, 12), (56, 30), (40, 22), (68, 20))):
        t = (2 * ph + k / 4.0) % 1.0
        r = 2 + 14 * t
        D.put(c, D.ring_mask(c, x, y, r, r * 0.5, 1.0), _c(CYAN, 0.5 * (1 - t)))
    _fish(c, ph + 0.3, 38, 22, 16, 7.5, -1, 0.2, 0.75, GOLD, (3, 4, 8, 9), "#2a3050", CYAN, "#0a2040")
    _fish(c, ph, 38, 22, 30, 14.5, 1, 0.09, 1.15, "#ffe8f0", (1, 2, 5, 6, 7, 10, 11), ORANGE, CYAN, "#0a3a5a")
    D.corners(c, _c(CYAN, 0.8), 6, 0)
    return c


def koi_sheet():
    n = 24
    sh = pixel.SpriteSheet(76, 44, n + 2)
    for i in range(n):
        koi_frame(sh.frame(i), i, n)
    for j, src in enumerate((10, 11)):
        sh.frame(n + j).stamp(D.glitch(sh.frame(src), seed=40 + j), 0, 0, use_alpha=False)
    seq = _lap_with_glitch(list(range(n)), 3, 1, 10, [n, n + 1])
    return Sheet(sh, seq, 4, [n, n + 1]).check()


# ----------------------------------------------------------------------------- dancer


def dancer_frame(c, i, n):
    t = i / n
    beat = math.sin(2 * math.pi * 2 * t)
    sway = 2.6 * math.sin(2 * math.pi * t)
    bounce = 1.5 * abs(math.sin(2 * math.pi * 2 * t))
    hip = np.array([18 + sway, 29 + bounce])
    neck = np.array([18 + sway * 0.4, 16 + bounce])
    head = neck + np.array([0.6 * sway * 0.3, -4.6])
    sh_l, sh_r = neck + np.array([-3.4, 1]), neck + np.array([3.4, 1])

    def limb(base, a1, l1, a2, l2):
        j = base + l1 * np.array([math.cos(a1), math.sin(a1)])
        e = j + l2 * np.array([math.cos(a1 + a2), math.sin(a1 + a2)])
        return j, e

    up = -math.pi / 2
    el_l, ha_l = limb(sh_l, up - 0.9 + 0.9 * math.sin(2 * math.pi * t), 5.5, -0.9 + 0.6 * beat, 5.5)
    el_r, ha_r = limb(sh_r, up + 0.9 + 1.4 * math.sin(2 * math.pi * t + math.pi), 5.5, 0.8 - 0.5 * beat, 5.5)
    kn_l, ft_l = limb(hip + np.array([-1.6, 0]), math.pi / 2 + 0.35 + 0.25 * beat, 7.5, -0.3 - 0.35 * beat, 7.5)
    kn_r, ft_r = limb(hip + np.array([1.6, 0]), math.pi / 2 - 0.35 + 0.25 * beat, 7.5, 0.3 + 0.35 * beat, 7.5)
    # floor: a spotlight and a ring that pulses on the beat
    D.put(c, D.ellipse_mask(c, 18, 45.5, 13, 2.4), _c(CYAN, 0.3))
    pr = 6 + 9 * ((2 * t) % 1.0)
    D.put(c, D.ring_mask(c, 18, 45.5, pr, pr * 0.22, 1.0), _c(CYAN, 0.7 * (1 - (2 * t) % 1.0)))
    body = pixel.Canvas(c.w, c.h, (0, 0, 0, 0))
    # T11: a deeper pink body with a pink (not pale pink-white) edge: the dancer read near
    # pastel, pink-white, against the saturated signs (P4)
    col = _c("#ff1ec4", 0.85)
    for a, b, w in ((hip, neck, 4.4), (sh_l, el_l, 2.4), (el_l, ha_l, 2.0), (sh_r, el_r, 2.4), (el_r, ha_r, 2.0),
                    (hip + (-1.6, 0), kn_l, 2.8), (kn_l, ft_l, 2.4), (hip + (1.6, 0), kn_r, 2.8), (kn_r, ft_r, 2.4),
                    (sh_l, sh_r, 2.0)):
        D.put(body, D.line_mask(body, a[0], a[1], b[0], b[1], w), col)
    D.put(body, D.disc_mask(body, head[0], head[1], 3.3), col)
    tail = head + np.array([-3.8 - 1.6 * beat, 1.2])
    D.put(body, D.line_mask(body, head[0] - 2, head[1] - 1, tail[0], tail[1], 2.0), _c(MAGENTA, 0.85))
    D.put(body, D.poly_mask(body, [tuple(hip + (-4.4, -1)), tuple(hip + (4.4, -1)), tuple(hip + (6, 4.5)),
                                   tuple(hip + (-6, 4.5))]), _c(VIOLET, 0.8))
    D.edge(body, _c("#ff5ad8", 1.0))
    D.layer_over(c, body)
    # sparkles that pop on the beat, and the word
    for k, (x, y) in enumerate(((5, 14), (31, 10), (4, 30), (32, 26))):
        if (i + k * 2) % 8 < 3:
            _star(c, x, y, YELLOW if k % 2 else CYAN_HI, big=(i + k) % 8 == 0)
    if (i // 4) % 2 == 0:
        _text_c(c, HOLO["dancer"], 1, CYAN)
    D.corners(c, _c(CYAN, 0.8), 4, 0)
    return c


def dancer_sheet():
    n = 16
    sh = pixel.SpriteSheet(36, 50, n + 1)
    for i in range(n):
        dancer_frame(sh.frame(i), i, n)
    sh.frame(n).stamp(D.glitch(sh.frame(3), seed=64), 0, 0, use_alpha=False)
    seq = _lap_with_glitch(list(range(n)), 6, 3, 9, [n])
    return Sheet(sh, seq, 3, [n]).check()


# ----------------------------------------------------------------------------- face

FACE_STATES = (
    (0.0, "neutral"), (-0.5, "neutral"), (-1.0, "neutral"), (0.5, "neutral"), (1.0, "neutral"),
    (0.0, "smile"), (0.0, "blink"), (0.35, "wink"), (0.0, "grin"),
)
"""The face's frames: (turn, expression); turn -1 is a three-quarter view to the viewer's
left, +1 to the right. The last frame of the sheet is a glitch."""


def face_frame(c, turn, expr):
    cx, cy = 20.0, 21.0
    fx = cx + 5.0 * turn
    yy = D.grid(c)[1]
    # shoulders and neck
    D.put(c, D.poly_mask(c, [(3, 40), (7, 35), (15, 33), (25, 33), (33, 35), (37, 40)]), _c(CYAN_DEEP, 0.5))
    D.put(c, D.poly_mask(c, [(cx - 4 + turn, 30), (cx + 4 + turn, 30), (cx + 3 + turn, 35), (cx - 3 + turn, 35)]),
          _c(CYAN, 0.3))
    # the head: an oval a little narrower when turned
    rx = 11.5 - 1.2 * abs(turn)
    face = D.ellipse_mask(c, cx + 1.2 * turn, cy, rx, 13.5)
    D.put(c, face, _c(CYAN, 0.42))
    D.edge(c, _c(CYAN_HI, 1.0))
    # hair: a cap and long sides, swinging against the turn
    hair = D.ellipse_mask(c, cx - 1.5 * turn, cy - 7, rx + 3, 9.5) & (yy < cy - 3)
    hair |= D.poly_mask(c, [(cx - rx - 3 - turn, cy - 6), (cx - rx + 2 - turn, cy - 4), (cx - rx + 1 - turn, cy + 13),
                            (cx - rx - 4 - turn, cy + 11)])
    hair |= D.poly_mask(c, [(cx + rx + 3 - turn, cy - 6), (cx + rx - 2 - turn, cy - 4), (cx + rx - 1 - turn, cy + 13),
                            (cx + rx + 4 - turn, cy + 11)])
    bang = D.poly_mask(c, [(fx - 10, cy - 5), (fx - 6, cy - 1), (fx - 3, cy - 5), (fx + 1, cy), (fx + 4, cy - 5),
                           (fx + 8, cy - 1), (fx + 11, cy - 6), (fx, cy - 9)])
    D.put(c, hair | bang, _c(MAGENTA, 0.8))
    D.put(c, D.line_mask(c, cx - 7, cy - 11, cx, cy - 13, 1.2), _c(PINK_HI, 1.0))
    # eyes: the far one narrower
    sp = 5.2 * (1 - 0.25 * abs(turn))
    for k, side in enumerate((-1, 1)):
        ex = fx + side * sp
        ey = cy + 1
        narrow = 1.0 - (0.45 if side * turn < -0.4 else 0.0)
        state = "open"
        if expr == "blink" or (expr == "wink" and side > 0):
            state = "closed"
        elif expr in ("smile", "grin") or (expr == "wink" and side < 0):
            state = "happy"
        if state == "open":
            D.put(c, D.ellipse_mask(c, ex, ey, 2.3 * narrow, 2.8), _c(WHITE, 0.9))
            D.put(c, D.disc_mask(c, ex + 0.6 * turn, ey + 0.4, 1.3), _c(VIOLET, 1.0))
            c.pixel(int(ex - 1), int(ey - 2), WHITE)
        elif state == "closed":
            for dx in range(-2, 3):
                c.pixel(int(ex + dx), int(ey + (1 if abs(dx) > 1 else 0)), PINK_HI)
        else:
            for dx in range(-2, 3):
                c.pixel(int(ex + dx), int(ey - (2 - abs(dx)) * 0.8 + 1), PINK_HI)
    # nose and mouth
    D.put(c, D.line_mask(c, fx + 1.6 * turn, cy + 3, fx + 1.0 * turn + 0.6, cy + 6, 1.0), _c(CYAN_HI, 0.9))
    mx, my = fx + 0.5 * turn, cy + 9
    if expr in ("neutral", "blink"):
        for dx in range(-2, 3):
            c.pixel(int(mx + dx), int(my), PINK)
    elif expr in ("smile", "wink"):
        for dx in range(-3, 4):
            c.pixel(int(mx + dx), int(my + 1 - (abs(dx) > 2)), PINK)
    else:
        m = D.ellipse_mask(c, mx, my, 4.2, 2.8) & (yy > my)
        D.put(c, m, _c(MAGENTA, 0.9))
        for dx in range(-3, 4):
            c.pixel(int(mx + dx), int(my), WHITE)
    if expr in ("smile", "grin", "wink"):
        for x in (fx - 8, fx + 8):
            D.put(c, D.ellipse_mask(c, x, cy + 6, 2.2, 1.0), _c(PINK, 0.5))
    if expr == "wink":
        _star(c, int(fx + 12), int(cy - 2), YELLOW, big=True)
    if expr == "grin":
        _star(c, 4, 5, YELLOW)
        _star(c, 35, 3, CYAN_HI, big=True)
    # the name and its tag on the right
    c.text(say(HOLO["face"]), 40, 6, PINK)
    c.text(say(HOLO["face_tag"]), 40, 17, CYAN)
    c.text(say(kana(12, 3)), 40, 28, VIOLET)
    D.corners(c, _c(CYAN, 0.8), 5, 0)
    return c


def face_sheet():
    k = len(FACE_STATES)
    sh = pixel.SpriteSheet(64, 40, k + 1)
    for i, (turn, expr) in enumerate(FACE_STATES):
        face_frame(sh.frame(i), turn, expr)
    sh.frame(k).stamp(D.glitch(sh.frame(0), seed=7, strength=1.3), 0, 0, use_alpha=False)
    N, L1, L2, R1, R2, S, B, W, G = range(9)
    X = k
    seq = [N, N, N, N, L1, L2, L2, L2, L1, N, N, B, N, R1, R2, R2,
           R2, R1, N, N, S, S, G, G, G, S, W, W, S, N, N, N,
           B, N, N, X, N, N, L1, N, R1, N, S, S, S, N, N, N]
    return Sheet(sh, seq, 6, [X]).check()


# ----------------------------------------------------------------------------- chip


def _rot(points, ang, cx, cy, squash=0.5):
    out = []
    ca, sa = math.cos(ang), math.sin(ang)
    for x, y in points:
        out.append((cx + x * ca - y * sa, cy + squash * (x * sa + y * ca)))
    return out


def chip_frame(c, i, n):
    ang = 2 * math.pi * i / n
    cx, cy, s, h = 24.0, 29.0, 12.0, 3.0
    sq = [(-s, -s), (s, -s), (s, s), (-s, s)]
    bot = _rot(sq, ang, cx, cy)
    top = [(x, y - h) for x, y in bot]
    # pins along each edge, out from the bottom outline
    for k in range(4):
        a, b = np.array(bot[k]), np.array(bot[(k + 1) % 4])
        mid = (a + b) / 2
        out = mid - np.array([cx, cy])
        out = out / (np.linalg.norm(out) + 1e-9)
        for t in (0.2, 0.4, 0.6, 0.8):
            p = a + (b - a) * t
            q = p + out * 3.0
            D.put(c, D.line_mask(c, p[0], p[1], q[0], q[1] + 0.5, 1.1), _c(GOLD, 0.95))
    # the body: bottom, the sides, the top
    D.put(c, D.poly_mask(c, bot), _c("#3a2a7a", 0.7))
    for k in range(4):
        quad = [bot[k], bot[(k + 1) % 4], top[(k + 1) % 4], top[k]]
        D.put(c, D.poly_mask(c, quad), _c(VIOLET, 0.6))
    D.put(c, D.poly_mask(c, top), _c("#5a3ab0", 0.75))
    D.edge(c, _c(CYAN_HI, 1.0))
    # pedestal rings
    D.put(c, D.ring_mask(c, cx, 42, 17, 3.4, 1.0), _c(CYAN, 0.6))
    D.put(c, D.ring_mask(c, cx, 42, 11, 2.2, 1.0), _c(CYAN, 0.4))
    # the die and its marks on the top, the pin-1 dot
    die = _rot([(-5, -5), (5, -5), (5, 5), (-5, 5)], ang, cx, cy - h)
    D.put(c, D.poly_mask(c, die), _c(CYAN, 0.85))
    inner = _rot([(-2.5, -2.5), (2.5, -2.5), (2.5, 2.5), (-2.5, 2.5)], ang, cx, cy - h)
    D.put(c, D.poly_mask(c, inner), _c(PINK, 0.95))
    dot = _rot([(-8.5, -8.5)], ang, cx, cy - h)[0]
    D.put(c, D.disc_mask(c, dot[0], dot[1], 1.1), _c(YELLOW, 1.0))
    # sparks round it and the name
    for k in range(3):
        a = ang * 1.5 + k * 2 * math.pi / 3
        x, y = cx + 20 * math.cos(a), 26 + 7 * math.sin(a)
        _star(c, int(x), int(y), YELLOW if math.sin(a) > 0 else _c(CYAN, 0.6), big=math.sin(a) > 0.6)
    _text_c(c, HOLO["chip"], 2, PINK)
    D.corners(c, _c(CYAN, 0.8), 5, 0)
    return c


def chip_sheet():
    n = 24
    sh = pixel.SpriteSheet(48, 48, n + 1)
    for i in range(n):
        chip_frame(sh.frame(i), i, n)
    sh.frame(n).stamp(D.glitch(sh.frame(7), seed=29), 0, 0, use_alpha=False)
    seq = _lap_with_glitch(list(range(n)), 3, 2, 14, [n])
    return Sheet(sh, seq, 4, [n]).check()


# ----------------------------------------------------------------------------- scrolling script


def _strip(msg, period, extra, h, y, col_of, scale=1):
    """A text strip of the message repeated so any window of `extra` texels from offset 0 ..
    period is covered."""
    adv = (font.GLYPH_W + 1) * scale
    s = pixel.Canvas(period + extra + adv, h, (0, 0, 0, 0))
    x = 0
    k = 0
    while x < s.w:
        ch = msg[k % len(msg)]
        s.text(ch, x, y, col_of(ch), scale=scale)
        x += adv
        k += 1
    return s


def text_sheet():
    """Two rows that scroll left: big invented script over a smaller Latin line, an LED
    ticker stepping half a big glyph each sprite frame."""
    fw, fh, n = 60, 35, 32
    big = kana(211, 16)
    small = HOLO["text"]
    while len(small) < 16:
        small += " "
    small = small[:16]
    say(big)
    say(small)
    p1, p2 = 16 * 12, 16 * 6
    s1 = _strip(big, p1, fw, 16, 1, lambda ch: PINK, scale=2)
    s2 = _strip(small, p2, fw, 9, 1, lambda ch: YELLOW if ch != "*" else CYAN)
    sh = pixel.SpriteSheet(fw, fh, n + 1)
    for i in range(n):
        f = sh.frame(i)
        f.stamp(s1.a[:, i * (p1 // n):i * (p1 // n) + fw], 0, 4)
        f.stamp(s2.a[:, i * (p2 // n):i * (p2 // n) + fw], 0, 23)
        for x in range(0, fw, 2):
            f.pixel((x + i) % fw, 1, _c(CYAN, 0.6))
            f.pixel((x - i) % fw, 21, _c(VIOLET, 0.6))
            f.pixel((x + i) % fw, 33, _c(CYAN, 0.6))
        D.corners(f, _c(CYAN, 0.8), 4, 0)
    sh.frame(n).stamp(D.glitch(sh.frame(11), seed=17), 0, 0, use_alpha=False)
    seq = list(range(n))
    seq[20] = n
    return Sheet(sh, seq, anim.LOOP_FRAMES // n, [n]).check()


# ----------------------------------------------------------------------------- scrolling menu


def scroll_sheet():
    """A menu board: a fixed header and a list of invented dishes with prices scrolling up
    two texels each sprite frame."""
    fw, fh, n = 60, 35, 32
    line_h, lines = 8, 8
    period = line_h * lines
    cols = (YELLOW, CYAN, PINK, GREEN)
    lst = pixel.Canvas(fw, period * 2, (0, 0, 0, 0))
    for k in range(lines * 2):
        j = k % lines
        txt = kana(300 + j, 3)
        price = "%d.%d0" % (2 + (j * 7) % 9, (j * 3) % 10)
        say(txt)
        say(price)
        lst.text(txt, 2, k * line_h, cols[j % 4])
        lst.text(price, 30, k * line_h, cols[(j + 1) % 4])
    sh = pixel.SpriteSheet(fw, fh, n + 1)
    step = period // n
    for i in range(n):
        f = sh.frame(i)
        f.text(say(HOLO["scroll"]), 3, 1, PINK)
        f.rect(2, 9, fw - 4, 1, _c(VIOLET, 0.9))
        f.stamp(lst.a[i * step:i * step + fh - 12], 0, 12)
        if (i // 4) % 2 == 0:
            f.text(say("NEW"), fw - 21, 1, YELLOW)
        D.corners(f, _c(CYAN, 0.8), 4, 0)
    sh.frame(n).stamp(D.glitch(sh.frame(5), seed=55), 0, 0, use_alpha=False)
    seq = list(range(n))
    seq[9] = n
    return Sheet(sh, seq, anim.LOOP_FRAMES // n, [n]).check()


# ----------------------------------------------------------------------------- club sun


def club_frame(c, i, n):
    ph = i / n
    cx, hz = 30.0, 30.0
    yy = D.grid(c)[1]
    # the sun: a banded disc, its gaps sliding down
    sun = D.disc_mask(c, cx, 21, 13) & (yy < hz)
    for y in range(8, int(hz)):
        t = (y - 8) / (hz - 8)
        col = (1.0, 0.85 - 0.6 * t, 0.3 + 0.4 * t)
        row = sun & (yy.astype(int) == y)
        band = ((y - i * 5.0 / n) % 5) < 1.2 and y > 18
        if not band:
            D.put(c, row, (col[0], col[1], col[2], 0.8))
    D.put(c, D.ring_mask(c, cx, 21, 14, 14, 1.0) & (yy < hz), _c(PINK, 0.5))
    # the horizon and a grid rolling toward the viewer
    c.rect(0, int(hz), c.w, 1, _c(MAGENTA, 1.0))
    for k in range(-4, 5):
        c.line(int(cx + k * 2), int(hz), int(cx + k * 14), 41, _c(MAGENTA, 0.8))
    for k in range(4):
        t = ((k + ph) / 4.0)
        y = hz + 2 + 10 * t * t
        if y < 41:
            c.rect(0, int(y), c.w, 1, _c(VIOLET, 0.9))
    # the words: DANCE on the beat, the rest under the grid
    words = HOLO["club"].split(" ")
    if (i // 2) % 2 == 0:
        _text_c(c, words[0], 0, CYAN)
    _text_c(c, " ".join(words[1:]), 43, YELLOW)
    D.corners(c, _c(CYAN, 0.8), 4, 0)
    return c


def club_sheet():
    n = 16
    sh = pixel.SpriteSheet(60, 50, n + 1)
    for i in range(n):
        club_frame(sh.frame(i), i, n)
    sh.frame(n).stamp(D.glitch(sh.frame(6), seed=88), 0, 0, use_alpha=False)
    seq = _lap_with_glitch(list(range(n)), 6, 4, 5, [n])
    return Sheet(sh, seq, 3, [n]).check()


SHEETS = {
    "bowl": bowl_sheet,
    "koi": koi_sheet,
    "dancer": dancer_sheet,
    "face": face_sheet,
    "chip": chip_sheet,
    "text": text_sheet,
    "club": club_sheet,
    "scroll": scroll_sheet,
}
"""Every hologram sheet maker, by the hologram slot's name without `holo_`."""
