"""Neon shapes bent from polylines: a bowl, a fish, a chip, an arrow, a cat, a cup, a bolt, a
flame, a skewer, a dumpling, an egg, a plug, a disk, a screen.

`shape(name)` gives [(points, closed)] in a unit box: x right 0..1, y DOWN 0..1 (like a
canvas, so shapes and glyph cells share one convention). Each polyline is one run of tube;
a shape is usually two or three runs in different colours (`parts` colours them by index:
run 0 the main colour, later runs the accent). Pure Python.
"""
import math

from .strokes import arc


def _circle(cx, cy, r, n=10, a0=0.0, a1=2 * math.pi):
    return arc(cx, cy, r, r, a0, a1, n)


def bowl():
    rim = [(0.05, 0.5), (0.95, 0.5)]
    body = arc(0.5, 0.5, 0.45, 0.38, 0.0, math.pi, 8)
    foot = [(0.34, 0.92), (0.66, 0.92)]
    sticks = [(0.62, 0.42), (0.95, 0.05)]
    sticks2 = [(0.52, 0.42), (0.85, 0.02)]
    steam = [(0.2, 0.4), (0.26, 0.28), (0.2, 0.16), (0.26, 0.04)]
    steam2 = [(0.38, 0.4), (0.44, 0.28), (0.38, 0.16)]
    return [(body + [body[0]], False), (rim, False), (foot, False), (sticks, False), (sticks2, False),
            (steam, False), (steam2, False)]


def fish():
    body = arc(0.45, 0.5, 0.38, 0.26, 0.15 * math.pi, 1.85 * math.pi, 10)
    tail = [(0.8, 0.5), (1.0, 0.25), (1.0, 0.75), (0.8, 0.5)]
    eye = [(0.22, 0.42), (0.26, 0.42)]
    gill = arc(0.36, 0.5, 0.12, 0.18, -0.5 * math.pi, 0.5 * math.pi, 4)
    return [(body, False), (tail, False), (eye, False), (gill, False)]


def chip():
    sq = [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]
    out = [(sq, True)]
    pins = []
    for k in range(4):
        t = 0.3 + 0.13 * k
        pins.append(([(t, 0.2), (t, 0.04)], False))
        pins.append(([(t, 0.8), (t, 0.96)], False))
        pins.append(([(0.2, t), (0.04, t)], False))
        pins.append(([(0.8, t), (0.96, t)], False))
    dot = [(0.3, 0.3), (0.36, 0.3)]
    return out + [(dot, False)] + pins


def arrow():
    shaft = [(0.0, 0.5), (0.75, 0.5)]
    head = [(0.5, 0.15), (0.95, 0.5), (0.5, 0.85)]
    return [(shaft, False), (head, False)]


def cat():
    head = [(0.15, 0.95), (0.08, 0.55), (0.15, 0.1), (0.35, 0.35), (0.65, 0.35), (0.85, 0.1), (0.92, 0.55),
            (0.85, 0.95)]
    eyes_l = [(0.3, 0.6), (0.4, 0.6)]
    eyes_r = [(0.6, 0.6), (0.7, 0.6)]
    wh1 = [(0.0, 0.72), (0.3, 0.76)]
    wh2 = [(1.0, 0.72), (0.7, 0.76)]
    nose = [(0.45, 0.76), (0.5, 0.82), (0.55, 0.76)]
    return [(head, True), (eyes_l, False), (eyes_r, False), (wh1, False), (wh2, False), (nose, False)]


def cup():
    glass = [(0.2, 0.25), (0.3, 0.95), (0.7, 0.95), (0.8, 0.25)]
    rim = [(0.15, 0.25), (0.85, 0.25)]
    straw = [(0.55, 0.6), (0.62, 0.05), (0.85, 0.0)]
    bubbles = [(0.38, 0.55), (0.42, 0.55)]
    bubbles2 = [(0.48, 0.75), (0.52, 0.75)]
    return [(glass, False), (rim, False), (straw, False), (bubbles, False), (bubbles2, False)]


def bolt():
    b = [(0.62, 0.0), (0.25, 0.55), (0.52, 0.55), (0.35, 1.0), (0.78, 0.4), (0.5, 0.4), (0.62, 0.0)]
    return [(b, False)]


def flame():
    outer = [(0.5, 1.0), (0.18, 0.75), (0.2, 0.45), (0.38, 0.2), (0.45, 0.0), (0.62, 0.3), (0.72, 0.18),
             (0.84, 0.5), (0.82, 0.78), (0.5, 1.0)]
    inner = [(0.5, 0.9), (0.38, 0.75), (0.45, 0.5), (0.55, 0.62), (0.62, 0.78), (0.5, 0.9)]
    return [(outer, False), (inner, False)]


def skewer():
    stick = [(0.05, 0.95), (0.95, 0.05)]
    out = [(stick, False)]
    for k, t in enumerate((0.3, 0.5, 0.7)):
        cx, cy = 1 - t, t
        out.append((_circle(cx, cy, 0.1, 6), False))
    return out


def dumpling():
    body = arc(0.5, 0.65, 0.45, 0.32, 0.0, math.pi, 8)
    top = [(0.05, 0.65), (0.2, 0.4), (0.35, 0.5), (0.5, 0.32), (0.65, 0.5), (0.8, 0.4), (0.95, 0.65)]
    steam = [(0.5, 0.25), (0.56, 0.12), (0.5, 0.0)]
    return [(body, False), (top, False), (steam, False)]


def egg():
    white = [(0.1, 0.5), (0.2, 0.2), (0.5, 0.12), (0.8, 0.2), (0.92, 0.45), (0.85, 0.8), (0.55, 0.9),
             (0.2, 0.85), (0.1, 0.5)]
    yolk = _circle(0.5, 0.5, 0.17, 8)
    return [(white, False), (yolk, False)]


def plug():
    body = [(0.3, 0.3), (0.7, 0.3), (0.7, 0.7), (0.3, 0.7)]
    prong1 = [(0.4, 0.3), (0.4, 0.05)]
    prong2 = [(0.6, 0.3), (0.6, 0.05)]
    cord = [(0.5, 0.7), (0.5, 0.85), (0.3, 0.95), (0.05, 0.9)]
    return [(body, True), (prong1, False), (prong2, False), (cord, False)]


def disk():
    outer = _circle(0.5, 0.5, 0.45, 12)
    hub = _circle(0.5, 0.5, 0.12, 6)
    arm = [(0.5, 0.5), (0.85, 0.2)]
    return [(outer, False), (hub, False), (arm, False)]


def screen():
    frame = [(0.05, 0.1), (0.95, 0.1), (0.95, 0.75), (0.05, 0.75)]
    stand = [(0.5, 0.75), (0.5, 0.9)]
    base = [(0.3, 0.92), (0.7, 0.92)]
    wave = [(0.15, 0.45), (0.3, 0.45), (0.38, 0.25), (0.48, 0.6), (0.58, 0.35), (0.66, 0.45), (0.85, 0.45)]
    return [(frame, True), (stand, False), (base, False), (wave, False)]


SHAPES = {f.__name__: f for f in (bowl, fish, chip, arrow, cat, cup, bolt, flame, skewer, dumpling, egg, plug,
                                  disk, screen)}
"""Every shape maker, by name."""


MAIN_RUNS = {"bowl": 2, "fish": 2, "chip": 2, "arrow": 2, "cat": 1, "cup": 2, "bolt": 1, "flame": 1, "skewer": 1,
             "dumpling": 2, "egg": 1, "plug": 3, "disk": 1, "screen": 3}
"""How many of a shape's first runs take the main colour; the rest take the accent."""


def shape(name):
    """The shape's polylines [(points, closed)] in the unit box (x right, y down)."""
    return SHAPES[name]()


def runs(name):
    """[(points, closed, accent)] of a shape: accent is True for runs in the accent colour."""
    k = MAIN_RUNS.get(name, 1)
    return [(p, c, i >= k) for i, (p, c) in enumerate(shape(name))]
