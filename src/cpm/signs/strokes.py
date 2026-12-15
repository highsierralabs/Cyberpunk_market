"""Glyph strokes for neon: the 5 x 7 bitmap glyphs of `core.font` turned into line segments
between cell centres, and segments into low-poly tube meshes.

A glyph's strokes: horizontal runs of on-cells, vertical runs, diagonal links between
on-cells that touch only at a corner (so a '/' reads as one slanted tube), and a short dot
for a cell with no neighbour. Cell (col, row), row 0 the top. Pure Python except
`tube_mesh`, which uses mathutils.

Adapted from Cyberpunk_building (MIT), src/cpb/signs/strokes.py, 2026-12-14.
"""
import math

from cpm.core import font

ADVANCE = font.GLYPH_W + 1
"""Cells from one glyph's left edge to the next's."""


def _on(rows, c, r):
    return 0 <= r < len(rows) and 0 <= c < len(rows[0]) and rows[r][c] == "#"


def glyph_segments(ch):
    """[((c0, r0), (c1, r1)), ...] stroke segments of a character in cell coordinates."""
    if ch == " ":
        return []
    rows = font.glyph(ch)
    h, w = len(rows), len(rows[0])
    segs = []
    linked = set()
    for r in range(h):
        c = 0
        while c < w:
            if _on(rows, c, r):
                c1 = c
                while _on(rows, c1 + 1, r):
                    c1 += 1
                if c1 > c:
                    segs.append(((c, r), (c1, r)))
                    linked.update((k, r) for k in range(c, c1 + 1))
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
                    linked.update((c, k) for k in range(r, r1 + 1))
                r = r1 + 1
            else:
                r += 1
    for d in (1, -1):
        done = set()
        for r in range(h):
            for c in range(w):
                if (c, r) in done or not _on(rows, c, r):
                    continue
                run = [(c, r)]
                cc, rr = c, r
                while _on(rows, cc + d, rr + 1) and not _on(rows, cc + d, rr) and not _on(rows, cc, rr + 1):
                    cc, rr = cc + d, rr + 1
                    run.append((cc, rr))
                if len(run) > 1:
                    segs.append((run[0], run[-1]))
                    done.update(run)
                    linked.update(run)
    for r in range(h):
        for c in range(w):
            if _on(rows, c, r) and (c, r) not in linked:
                segs.append(((c - 0.3, r), (c + 0.3, r)))
    return segs


def text_cells(text, vertical=False, gap=1.5):
    """[(index, char, (col0, row0))]: where each glyph's top-left cell sits in a text block
    whose top-left (horizontal) or top-centre (vertical) is (0, 0); rows grow downward."""
    out = []
    for k, ch in enumerate(text):
        if vertical:
            out.append((k, ch, (-2.0, k * (font.GLYPH_H + gap))))
        else:
            out.append((k, ch, (k * ADVANCE, 0.0)))
    return out


def text_extent(text, vertical=False, gap=1.5):
    """(width, height) of a text block in cells."""
    n = len(text)
    if vertical:
        return float(font.GLYPH_W), n * font.GLYPH_H + (n - 1) * gap
    return n * ADVANCE - 1.0, float(font.GLYPH_H)


def polyline_segments(points, closed=False):
    """Segments joining consecutive points (and the last to the first when closed)."""
    segs = [(points[i], points[i + 1]) for i in range(len(points) - 1)]
    if closed and len(points) > 2:
        segs.append((points[-1], points[0]))
    return segs


def arc(cx, cy, rx, ry, a0, a1, n=8):
    """Points along an elliptical arc from angle a0 to a1 (radians), n segments."""
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + 1)]


def tube_mesh(segments, radius, normal, sides=6, extend=None):
    """Vertices and faces of a tube along every segment (3D points, as pairs), its
    cross-section square to the segment and oriented by the sign's normal so the facets line
    up across a sign. Each tube is extended by `extend` (default radius) at both ends so
    joints close. Returns (verts, faces)."""
    from mathutils import Vector
    N = Vector(normal).normalized()
    ext = radius if extend is None else extend
    verts, faces = [], []
    for a, b in segments:
        A, B = Vector(a), Vector(b)
        t = B - A
        if t.length < 1e-9:
            continue
        t.normalize()
        A, B = A - t * ext, B + t * ext
        n1 = N - t * N.dot(t)
        if n1.length < 1e-6:
            n1 = t.orthogonal()
        n1.normalize()
        n2 = t.cross(n1).normalized()
        base = len(verts)
        for P in (A, B):
            for k in range(sides):
                ang = 2 * math.pi * (k + 0.5) / sides
                verts.append(tuple(P + (n1 * math.cos(ang) + n2 * math.sin(ang)) * radius))
        for k in range(sides):
            i0, i1 = base + k, base + (k + 1) % sides
            faces.append((i0, i1, i1 + sides, i0 + sides))
        faces.append(tuple(base + k for k in reversed(range(sides))))
        faces.append(tuple(base + sides + k for k in range(sides)))
    return verts, faces


def faces_per_segment(sides=6):
    """Faces one tube segment makes."""
    return sides + 2
