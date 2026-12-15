"""Mesh accumulation for the buildings: many boxes, quads, prisms and tubes gathered into one
object with several materials. Faces get either world-scaled box UVs (each material's own
texture size, v measured from a z reference so storey textures line up with the slabs) or
explicit UVs given with the face (room backdrops, panes, decals, shutters).

Vertices are in world coordinates; `emit` puts the object's origin at its bounds' centre and
keeps the geometry where it was.

Adapted from Cyberpunk_building (MIT), src/cpb/building/mesh.py, 2026-12-14 (explicit UVs and
the face frames are new).
"""
import math

import numpy as np
from mathutils import Vector

from cpm.core import geom, materials, pixel

FRONT, BACK, LEFT, RIGHT, BOTTOM, TOP = "front", "back", "left", "right", "bottom", "top"

Z_REF = 1.5
"""Box UVs measure v from this z: a 96-texel storey texture (3 m at 32 texels a metre) then has
its bottom row on every upper storey's floor (4.5, 7.5, ...)."""


class MB:
    """A mesh being built: verts, faces, a material slot per face and optional UVs per face."""

    def __init__(self):
        self.v = []
        self.f = []
        self.m = []
        self.uv = []

    def __len__(self):
        return len(self.f)

    def quad(self, pts, mi=0, uv=None):
        """A face from 3 or more world points (counter-clockwise seen from its front); uv: a
        (u, v) per point, or None for the box projection."""
        base = len(self.v)
        self.v.extend(tuple(float(c) for c in p) for p in pts)
        self.f.append(tuple(range(base, base + len(pts))))
        self.m.append(mi)
        self.uv.append(None if uv is None else [tuple(map(float, t)) for t in uv])
        return self

    def box(self, x0, x1, y0, y1, z0, z1, mi=0, skip=()):
        """An axis-aligned box; skip names faces to leave out (front = -Y, back = +Y, left = -X,
        right = +X, bottom, top)."""
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        if z1 < z0:
            z0, z1 = z1, z0
        P = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        faces = {BOTTOM: (0, 3, 2, 1), TOP: (4, 5, 6, 7), FRONT: (0, 1, 5, 4), RIGHT: (1, 2, 6, 5),
                 BACK: (2, 3, 7, 6), LEFT: (3, 0, 4, 7)}
        base = len(self.v)
        self.v.extend(P)
        for k, f in faces.items():
            if k in skip:
                continue
            self.f.append(tuple(base + i for i in f))
            self.m.append(mi)
            self.uv.append(None)
        return self

    def cbox(self, c, s, mi=0, skip=()):
        """A box from centre (x, y, z) and size (sx, sy, sz)."""
        return self.box(c[0] - s[0] / 2, c[0] + s[0] / 2, c[1] - s[1] / 2, c[1] + s[1] / 2,
                        c[2] - s[2] / 2, c[2] + s[2] / 2, mi, skip)

    def obox(self, center, axes, half, mi=0):
        """An oriented box: centre, three unit axes (a, b, c) and half sizes (ha, hb, hc)."""
        C = Vector(center)
        A, B, Cc = (Vector(a) for a in axes)
        ha, hb, hc = half
        P = []
        for sc in (-1, 1):
            for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                P.append(tuple(C + A * (sa * ha) + B * (sb * hb) + Cc * (sc * hc)))
        right_handed = A.cross(B).dot(Cc) > 0
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        base = len(self.v)
        self.v.extend(P)
        for f in faces:
            f = f if right_handed else tuple(reversed(f))
            self.f.append(tuple(base + i for i in f))
            self.m.append(mi)
            self.uv.append(None)
        return self

    def prism(self, cx, cy, z0, r, h, sides=8, mi=0, r_top=None, caps=True, rot=0.0):
        """An upright n-sided prism (r_top tapers it; 0 makes a cone)."""
        rt = r if r_top is None else r_top
        base = len(self.v)
        for k in range(sides):
            a = rot + 2 * math.pi * k / sides
            self.v.append((cx + r * math.cos(a), cy + r * math.sin(a), z0))
        for k in range(sides):
            a = rot + 2 * math.pi * k / sides
            self.v.append((cx + rt * math.cos(a), cy + rt * math.sin(a), z0 + h))
        for k in range(sides):
            j = (k + 1) % sides
            self.f.append((base + k, base + j, base + sides + j, base + sides + k))
            self.m.append(mi)
            self.uv.append(None)
        if caps:
            self.f.append(tuple(base + k for k in reversed(range(sides))))
            self.m.append(mi)
            self.uv.append(None)
            if rt > 1e-6:
                self.f.append(tuple(base + sides + k for k in range(sides)))
                self.m.append(mi)
                self.uv.append(None)
        return self

    def tube(self, pts, r, sides=4, mi=0, caps=True):
        """A tube along a polyline of world points (parallel-transported rings)."""
        P = [Vector(p) for p in pts]
        tang = []
        for i in range(len(P)):
            if i == 0:
                t = P[1] - P[0]
            elif i == len(P) - 1:
                t = P[-1] - P[-2]
            else:
                t = (P[i + 1] - P[i]).normalized() + (P[i] - P[i - 1]).normalized()
                if t.length < 1e-9:
                    t = P[i + 1] - P[i]
            tang.append(t.normalized())
        ref = Vector((0, 0, 1)) if abs(tang[0].dot(Vector((0, 0, 1)))) < 0.9 else Vector((0, 1, 0))
        n1 = (ref - tang[0] * ref.dot(tang[0])).normalized()
        base = len(self.v)
        for i, (p, t) in enumerate(zip(P, tang)):
            if i > 0:
                n1 = n1 - t * n1.dot(t)
                if n1.length < 1e-9:
                    n1 = t.orthogonal()
                n1.normalize()
            n2 = t.cross(n1).normalized()
            for k in range(sides):
                a = 2 * math.pi * (k + 0.5) / sides
                self.v.append(tuple(p + (n1 * math.cos(a) + n2 * math.sin(a)) * r))
        for i in range(len(P) - 1):
            for k in range(sides):
                a, b = base + i * sides + k, base + i * sides + (k + 1) % sides
                self.f.append((a, b, b + sides, a + sides))
                self.m.append(mi)
                self.uv.append(None)
        if caps:
            self.f.append(tuple(base + k for k in reversed(range(sides))))
            self.m.append(mi)
            self.uv.append(None)
            last = base + (len(P) - 1) * sides
            self.f.append(tuple(range(last, last + sides)))
            self.m.append(mi)
            self.uv.append(None)
        return self

    def merge(self, other, mi_map=None):
        """Append another MB (material indices remapped through mi_map)."""
        base = len(self.v)
        self.v.extend(other.v)
        for f, m, uv in zip(other.f, other.m, other.uv):
            self.f.append(tuple(base + i for i in f))
            self.m.append(mi_map[m] if mi_map else m)
            self.uv.append(uv)
        return self

    def emit(self, ctx, name, mats, z_ref=Z_REF, density=pixel.TEXEL_DENSITY):
        """The object (in the module's collection), origin at its bounds' centre, flat shaded,
        box UVs on every face without explicit UVs. None when empty."""
        if not self.f:
            return None
        V = np.array(self.v, dtype=np.float64)
        c = (V.min(axis=0) + V.max(axis=0)) / 2
        local = [tuple(p - c) for p in V]
        obj = geom.mesh_object(ctx, name, local, self.f, materials=list(mats), face_materials=self.m,
                               location=tuple(c), uv=None)
        _write_uvs(obj, tuple(c), self.uv, z_ref, density)
        return obj


def _write_uvs(obj, location, explicit, z_ref, density):
    me = obj.data
    sizes = [materials.texture_size(m) or geom.DEFAULT_TEXEL_PX for m in me.materials] or [geom.DEFAULT_TEXEL_PX]
    sizes = np.array(sizes, dtype=np.float64)
    nv, nl, npo = len(me.vertices), len(me.loops), len(me.polygons)
    if nl == 0:
        return
    co = np.empty(nv * 3)
    me.vertices.foreach_get("co", co)
    wco = co.reshape(-1, 3) + np.array(location)
    lv = np.empty(nl, dtype=np.int64)
    me.loops.foreach_get("vertex_index", lv)
    pn = np.empty(npo * 3)
    me.polygons.foreach_get("normal", pn)
    tot = np.empty(npo, dtype=np.int64)
    me.polygons.foreach_get("loop_total", tot)
    start = np.empty(npo, dtype=np.int64)
    me.polygons.foreach_get("loop_start", start)
    mi = np.empty(npo, dtype=np.int64)
    me.polygons.foreach_get("material_index", mi)
    rep = np.repeat(np.arange(npo), tot)
    n = pn.reshape(-1, 3)[rep]
    k = np.clip(mi, 0, len(sizes) - 1)[rep]
    tw, th = sizes[k, 0], sizes[k, 1]
    p = wco[lv]
    ax = np.argmax(np.abs(n), axis=1)
    sgn = np.sign(n[np.arange(nl), ax])
    sgn[sgn == 0] = 1.0
    u = np.where(ax == 0, sgn * p[:, 1], np.where(ax == 1, -sgn * p[:, 0], p[:, 0]))
    v = np.where(ax == 2, sgn * p[:, 1], p[:, 2] - z_ref)
    uv = np.stack([u * density / tw, v * density / th], axis=1)
    # explicit UVs (validate() keeps polygon order and loop order for valid input)
    if len(explicit) == npo:
        for i, e in enumerate(explicit):
            if e is not None and len(e) == tot[i]:
                uv[start[i]:start[i] + tot[i]] = e
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", uv.astype(np.float32).ravel())


class Frame:
    """A building face as a frame: p(u, z, d) = origin + u * U + z * Z + d * N, with N the
    face's outward normal (toward the alley or the street; d < 0 goes into the building) and
    U along the face. `quad` emits a face of the frame wound to look along +N (or -N)."""

    def __init__(self, origin, U, N):
        self.o = Vector(origin)
        self.U = Vector(U).normalized()
        self.N = Vector(N).normalized()
        self.Z = Vector((0.0, 0.0, 1.0))
        self.flip = self.U.cross(self.Z).dot(self.N) < 0

    def p(self, u, z, d=0.0):
        """The world point at (u, z, d)."""
        return tuple(self.o + self.U * u + self.Z * z + self.N * d)

    def rect(self, mb, u0, u1, z0, z1, d=0.0, mi=0, uv=None, back=False):
        """A rectangle in the plane at depth d, facing +N (or -N with back=True). uv: four
        (u, v) for its corners in the order (u0, z0), (u1, z0), (u1, z1), (u0, z1)."""
        pts = [self.p(u0, z0, d), self.p(u1, z0, d), self.p(u1, z1, d), self.p(u0, z1, d)]
        uvs = list(uv) if uv is not None else None
        if self.flip != back:
            pts = pts[::-1]
            if uvs is not None:
                uvs = uvs[::-1]
        return mb.quad(pts, mi, uvs)

    def poly(self, mb, pts_uzd, mi=0, uv=None, facing=None):
        """A face from (u, z, d) points given counter-clockwise as seen from +N (u right, z
        up); facing: a world vector the face must look along (it is flipped to match)."""
        pts = [self.p(*q) for q in pts_uzd]
        uvs = list(uv) if uv is not None else None
        if facing is not None:
            a, b, c = (Vector(pts[i]) for i in (0, 1, 2))
            nrm = (b - a).cross(c - a)
            if nrm.dot(Vector(facing)) < 0:
                pts = pts[::-1]
                uvs = uvs[::-1] if uvs is not None else None
        elif self.flip:
            pts = pts[::-1]
            uvs = uvs[::-1] if uvs is not None else None
        return mb.quad(pts, mi, uvs)

    def box(self, mb, u0, u1, z0, z1, d0, d1, mi=0):
        """A box in the frame's axes from (u0, z0, d0) to (u1, z1, d1)."""
        c = ((u0 + u1) / 2, (z0 + z1) / 2, (d0 + d1) / 2)
        return mb.obox(self.p(*c), (self.U, self.Z, self.N),
                       (abs(u1 - u0) / 2, abs(z1 - z0) / 2, abs(d1 - d0) / 2), mi)


def clip_segments(x0, x1, blocked):
    """The parts of [x0, x1] outside every blocked interval (a, b)."""
    segs = [(x0, x1)]
    for a, b in blocked:
        out = []
        for s0, s1 in segs:
            if b <= s0 or a >= s1:
                out.append((s0, s1))
                continue
            if a > s0:
                out.append((s0, a))
            if b < s1:
                out.append((b, s1))
        segs = out
    return [s for s in segs if s[1] - s[0] > 0.05]
