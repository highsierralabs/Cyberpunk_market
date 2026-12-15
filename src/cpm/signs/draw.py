"""Pixel-art helpers over `core.pixel.Canvas` (numpy, row 0 the top): filled discs,
ellipses and polygons, thick lines, outlines, the stepped neon glow halo, and the hologram
glitch. Pure numpy.

Adapted from Cyberpunk_building (MIT), src/cpb/signs/draw.py, 2026-12-14 (the halo is new).
"""
import math

import numpy as np

from cpm.core import pixel


def grid(c):
    """(x, y) texel-centre coordinates of a canvas, each an (h, w) array."""
    yy, xx = np.mgrid[0:c.h, 0:c.w]
    return xx + 0.5, yy + 0.5


def _over(dst, src):
    """Straight-alpha 'over': src (n, 4) composited onto dst (n, 4)."""
    sa, da = src[:, 3:4], dst[:, 3:4]
    oa = sa + da * (1 - sa)
    rgb = (src[:, :3] * sa + dst[:, :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    return np.concatenate([np.where(oa > 1e-6, rgb, src[:, :3]), oa], axis=1)


def put(c, mask, col):
    """Set the texels under a boolean mask to a colour (alpha < 1 composites over)."""
    rgba = np.array(pixel.color(col), np.float32)
    if not mask.any():
        return c
    if rgba[3] >= 1.0:
        c.a[mask] = rgba
    else:
        reg = c.a[mask]
        c.a[mask] = _over(reg, np.broadcast_to(rgba, reg.shape))
    return c


def layer_over(c, layer):
    """Composite a same-sized layer canvas over c (straight alpha)."""
    d = c.a.reshape(-1, 4)
    s = layer.a.reshape(-1, 4)
    c.a[...] = _over(d, s).reshape(c.a.shape)
    return c


def disc_mask(c, cx, cy, r):
    x, y = grid(c)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def ellipse_mask(c, cx, cy, rx, ry, angle=0.0):
    x, y = grid(c)
    ca, sa = math.cos(angle), math.sin(angle)
    dx, dy = x - cx, y - cy
    u = dx * ca + dy * sa
    v = -dx * sa + dy * ca
    return (u / max(rx, 1e-6)) ** 2 + (v / max(ry, 1e-6)) ** 2 <= 1.0


def ring_mask(c, cx, cy, rx, ry, width=1.0):
    outer = ellipse_mask(c, cx, cy, rx, ry)
    inner = ellipse_mask(c, cx, cy, max(rx - width, 0.01), max(ry - width, 0.01))
    return outer & ~inner


def poly_mask(c, pts):
    """Texels whose centres are inside the polygon pts [(x, y), ...] (even-odd rule)."""
    x, y = grid(c)
    inside = np.zeros(x.shape, bool)
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        cond = (y0 > y) != (y1 > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0 + 1e-12)
        inside ^= cond & (x < xi)
    return inside


def line_mask(c, x0, y0, x1, y1, w=1.0):
    """Texels within w/2 of the segment (a thick line with round ends)."""
    x, y = grid(c)
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    if L2 < 1e-9:
        return (x - x0) ** 2 + (y - y0) ** 2 <= (w / 2) ** 2
    t = np.clip(((x - x0) * dx + (y - y0) * dy) / L2, 0.0, 1.0)
    px, py = x0 + t * dx, y0 + t * dy
    return (x - px) ** 2 + (y - py) ** 2 <= (w / 2) ** 2


def segments_mask(c, segs, w=1.0):
    """The union of thick lines along segments [((x0, y0), (x1, y1)), ...] in texels."""
    m = np.zeros((c.h, c.w), bool)
    for (x0, y0), (x1, y1) in segs:
        m |= line_mask(c, x0, y0, x1, y1, w)
    return m


def grow(mask, n=1):
    """A boolean mask grown by n texels (4-neighbour steps, so the edge stays blocky)."""
    g = mask.copy()
    for _ in range(n):
        h = g.copy()
        h[1:, :] |= g[:-1, :]
        h[:-1, :] |= g[1:, :]
        h[:, 1:] |= g[:, :-1]
        h[:, :-1] |= g[:, 1:]
        g = h
    return g


def halo(c, segs, col, core_w=1.6, rings=(0.55, 0.32, 0.16), base=None):
    """The stepped glow of a neon tube on its backing: the tube's line (core_w texels wide) at
    full colour, then rings one texel wider each at the alphas in `rings`, composited over the
    canvas. Returns the core mask (where the tube itself is)."""
    core = segments_mask(c, segs, core_w)
    prev = core
    masks = []
    for k, a in enumerate(rings):
        g = grow(prev, 1)
        masks.append((g & ~prev, a))
        prev = g
    for m, a in reversed(masks):
        put(c, m, pixel.color(col, alpha=a))
    put(c, core, pixel.color(col, alpha=0.85))
    return core


def outline(c, col, src_alpha=0.05):
    """A 1-texel outline outside every texel whose alpha exceeds src_alpha."""
    a = c.a[..., 3] > src_alpha
    return put(c, grow(a, 1) & ~a, col)


def edge(c, col, src_alpha=0.05):
    """Recolour the outermost texels of the opaque shape (an inner outline)."""
    a = c.a[..., 3] > src_alpha
    inner = a.copy()
    inner[1:, :] &= a[:-1, :]
    inner[:-1, :] &= a[1:, :]
    inner[:, 1:] &= a[:, :-1]
    inner[:, :-1] &= a[:, 1:]
    return put(c, a & ~inner, col)


def corners(c, col, length=4, inset=0):
    """Bracket marks in the four corners of a frame (the hologram's projection frame)."""
    w, h, i, L = c.w, c.h, inset, length
    for (x, y, sx, sy) in ((i, i, 1, 1), (w - 1 - i, i, -1, 1), (i, h - 1 - i, 1, -1), (w - 1 - i, h - 1 - i, -1, -1)):
        for k in range(L):
            c.pixel(x + sx * k, y, col)
            c.pixel(x, y + sy * k, col)
    return c


def glitch(src, seed, strength=1.0):
    """A glitched copy of a frame canvas: bands of rows shifted sideways, the red and blue
    channels pulled apart, a couple of noise rows. Returns a new Canvas."""
    rng = np.random.default_rng(seed)
    a = src.a.copy()
    h, w = a.shape[:2]
    out = a.copy()
    y = 0
    while y < h:
        band = int(rng.integers(1, max(2, h // 6)))
        if rng.random() < 0.55:
            s = max(2, int(w * 0.12 * strength))
            out[y:y + band] = np.roll(a[y:y + band], int(rng.integers(-s, s + 1)), axis=1)
        y += band
    split = max(1, int(round(w * 0.03 * strength)))
    res = out.copy()
    res[:, :, 0] = np.roll(out[:, :, 0], -split, axis=1)
    res[:, :, 2] = np.roll(out[:, :, 2], split, axis=1)
    res[:, :, 3] = np.maximum(np.roll(out[:, :, 3], -split, axis=1), np.roll(out[:, :, 3], split, axis=1))
    for _ in range(2):
        r = int(rng.integers(0, h))
        noise = rng.random(w) < 0.5
        res[r, noise] = (0.6, 1.0, 1.0, 0.8)
    return pixel.Canvas(0, 0, data=res.astype(np.float32))
