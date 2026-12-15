"""alley.kit: a mesh accumulator (many parts, one object, a material slot per part kind and
UVs per face) and small transform helpers.

Parts are added in the object's own frame. `emit` places the object at `location` and turns it
by `rot` (radians, XYZ Euler) through the object's transform, so its origin stays where the
prop stands (or hangs: a lantern's origin is its hook, so it can sway). Faces without explicit
UVs get a box projection in the object's own frame at `density` texels a metre over their
material's texture, so a prop's texture follows the prop.

Adapted in part from Cyberpunk_building (MIT), src/cpb/street/kit.py, 2026-12-14 (the
accumulator); the transforms through the object and the hook origin are new.
"""
import math

import numpy as np
from mathutils import Vector

from cpm.core import geom, materials, pixel
from cpm.core import scene as cscene

DENSITY = pixel.TEXEL_DENSITY
FIT = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
_BOX_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
"""Bottom, top, front (-Y), right (+X), back (+Y), left (-X)."""


def rot_z(p, deg):
    """Point p turned by deg degrees about +Z."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])


def rot_xyz(p, r):
    """Point p turned by Euler angles r (radians, XYZ order, as Blender's)."""
    x, y, z = p
    rx, ry, rz = r
    c, s = math.cos(rx), math.sin(rx)
    y, z = y * c - z * s, y * s + z * c
    c, s = math.cos(ry), math.sin(ry)
    x, z = x * c + z * s, -x * s + z * c
    c, s = math.cos(rz), math.sin(rz)
    x, y = x * c - y * s, x * s + y * c
    return (x, y, z)


def add3(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


class Mesh:
    """Parts collected into one object: vertices, faces, a material per face, and per-face
    UVs (explicit, or None for a box projection over the material's texture)."""

    def __init__(self):
        self.v = []
        self.f = []
        self.fm = []
        self.fuv = []
        self.mats = []

    def slot(self, mat):
        for i, m in enumerate(self.mats):
            if m == mat:
                return i
        self.mats.append(mat)
        return len(self.mats) - 1

    def add(self, verts, faces, mat, uvs=None):
        base = len(self.v)
        self.v.extend(tuple(float(c) for c in p) for p in verts)
        s = self.slot(mat)
        for i, f in enumerate(faces):
            self.f.append(tuple(base + k for k in f))
            self.fm.append(s)
            self.fuv.append(None if uvs is None else uvs[i])
        return self

    @property
    def faces(self):
        return len(self.f)

    # -- primitives (all in the object's frame)
    def box(self, size, center, mat, rot=None, uvs=None, taper=None):
        """A box of size centred at center; rot (radians XYZ) turns it about its centre;
        taper (tx, ty) scales its top face. uvs: six per-face UV lists or None."""
        sx, sy, sz = (s / 2.0 for s in size)
        tx, ty = taper or (1.0, 1.0)
        v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
             (-sx * tx, -sy * ty, sz), (sx * tx, -sy * ty, sz), (sx * tx, sy * ty, sz), (-sx * tx, sy * ty, sz)]
        if rot:
            v = [rot_xyz(p, rot) for p in v]
        v = [add3(p, center) for p in v]
        return self.add(v, _BOX_FACES, mat, uvs)

    def box_minmax(self, lo, hi, mat, **kw):
        size = (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])
        c = ((hi[0] + lo[0]) / 2, (hi[1] + lo[1]) / 2, (hi[2] + lo[2]) / 2)
        return self.box(size, c, mat, **kw)

    def prism(self, radius, height, base, mat, sides=6, radius_top=None, rot=None, caps=True, phase=0.0):
        """An n-sided prism standing on base (its base centre), up along +Z before rot."""
        rt = radius if radius_top is None else radius_top
        v, f = [], []
        for r, z in ((radius, 0.0), (rt, height)):
            for i in range(sides):
                a = 2 * math.pi * (i + phase) / sides
                v.append((r * math.cos(a), r * math.sin(a), z))
        for i in range(sides):
            j = (i + 1) % sides
            f.append((i, j, sides + j, sides + i))
        if caps:
            f.append(tuple(reversed(range(sides))))
            f.append(tuple(range(sides, 2 * sides)))
        if rot:
            v = [rot_xyz(p, rot) for p in v]
        v = [add3(p, base) for p in v]
        return self.add(v, f, mat)

    def lathe(self, profile, base, mat, sides=8, rot=None, phase=0.5, caps=True):
        """A body of revolution: profile is [(radius, z)] bottom to top; rings of `sides`."""
        v, f = [], []
        n = len(profile)
        for r, z in profile:
            for i in range(sides):
                a = 2 * math.pi * (i + phase) / sides
                v.append((r * math.cos(a), r * math.sin(a), z))
        for k in range(n - 1):
            for i in range(sides):
                j = (i + 1) % sides
                f.append((k * sides + i, k * sides + j, (k + 1) * sides + j, (k + 1) * sides + i))
        if caps:
            if profile[0][0] > 1e-6:
                f.append(tuple(reversed(range(sides))))
            if profile[-1][0] > 1e-6:
                f.append(tuple(range((n - 1) * sides, n * sides)))
        if rot:
            v = [rot_xyz(p, rot) for p in v]
        v = [add3(p, base) for p in v]
        return self.add(v, f, mat)

    def tube(self, points, radius, mat, sides=4, caps=True, closed=False):
        """A low-poly tube along a polyline (parallel-transported rings, no twist)."""
        P = [Vector(p) for p in points]
        if closed and (P[0] - P[-1]).length < 1e-9:
            P = P[:-1]
        n = len(P)
        tangents = []
        for i in range(n):
            if closed:
                t = (P[(i + 1) % n] - P[i]).normalized() + (P[i] - P[i - 1]).normalized()
            elif i == 0:
                t = P[1] - P[0]
            elif i == n - 1:
                t = P[-1] - P[-2]
            else:
                t = (P[i + 1] - P[i]).normalized() + (P[i] - P[i - 1]).normalized()
            if t.length < 1e-9:
                t = P[(i + 1) % n] - P[i]
            tangents.append(t.normalized())
        ref = Vector((0, 0, 1)) if abs(tangents[0].dot(Vector((0, 0, 1)))) < 0.9 else Vector((0, 1, 0))
        n1 = (ref - tangents[0] * ref.dot(tangents[0])).normalized()
        v, f = [], []
        for i, (p, t) in enumerate(zip(P, tangents)):
            if i > 0:
                n1 = n1 - t * n1.dot(t)
                if n1.length < 1e-9:
                    n1 = t.orthogonal()
                n1.normalize()
            n2 = t.cross(n1).normalized()
            for k in range(sides):
                a = 2 * math.pi * (k + 0.5) / sides
                v.append(tuple(p + (n1 * math.cos(a) + n2 * math.sin(a)) * radius))
        segs = n if closed else n - 1
        for i in range(segs):
            i2 = (i + 1) % n
            for k in range(sides):
                a, b = i * sides + k, i * sides + (k + 1) % sides
                c, d = i2 * sides + (k + 1) % sides, i2 * sides + k
                f.append((a, b, c, d))
        if caps and not closed:
            f.append(tuple(reversed(range(sides))))
            last = (n - 1) * sides
            f.append(tuple(range(last, last + sides)))
        return self.add(v, f, mat)

    def ring(self, center, radius, tube_r, mat, axis="x", segments=10, sides=4):
        """A closed ring (a wheel's tyre) around `axis` through center."""
        pts = []
        for i in range(segments):
            a = 2 * math.pi * i / segments
            c, s = radius * math.cos(a), radius * math.sin(a)
            p = (0.0, c, s) if axis == "x" else ((c, 0.0, s) if axis == "y" else (c, s, 0.0))
            pts.append(add3(p, center))
        return self.tube(pts, tube_r, mat, sides=sides, caps=False, closed=True)

    def quad(self, corners, mat, uv=FIT):
        """One face from four corners (counter-clockwise seen from the front)."""
        return self.add(corners, [(0, 1, 2, 3)], mat, [tuple(uv)] if uv is not None else None)

    def polygon(self, points, mat, uvs=None):
        """One n-gon face (counter-clockwise seen from its front)."""
        return self.add(points, [tuple(range(len(points)))], mat, [uvs] if uvs is not None else None)

    def grid(self, rows, mat, uv_rows=None):
        """A sheet from a grid of points: rows is a list of rows of points (same length);
        uv_rows the matching (u, v) per point, or None for box UVs."""
        nr, nc = len(rows), len(rows[0])
        base = len(self.v)
        pts = [p for row in rows for p in row]
        faces, uvs = [], []
        for r in range(nr - 1):
            for c in range(nc - 1):
                a, b = r * nc + c, r * nc + c + 1
                faces.append((a, b, b + nc, a + nc))
                if uv_rows is not None:
                    uvs.append((uv_rows[r][c], uv_rows[r][c + 1], uv_rows[r + 1][c + 1], uv_rows[r + 1][c]))
        self.add(pts, faces, mat, uvs if uv_rows is not None else None)
        return base

    def extend(self, other, offset=(0.0, 0.0, 0.0), heading=0.0):
        """Copy another Mesh's parts in, turned by heading (degrees) and moved by offset."""
        base = len(self.v)
        self.v.extend(add3(rot_z(p, heading), offset) for p in other.v)
        for f, m, uv in zip(other.f, other.fm, other.fuv):
            self.f.append(tuple(base + k for k in f))
            self.fm.append(self.slot(other.mats[m]))
            self.fuv.append(uv)
        return self

    # -- output
    def bounds(self):
        """(lo, hi) of the vertices, in the object's frame."""
        V = np.array(self.v, np.float64)
        return tuple(V.min(axis=0)), tuple(V.max(axis=0))

    def uvs(self, density=DENSITY):
        """Per-loop UVs (n_loops x 2), the faces in order."""
        V = np.array(self.v, np.float64)
        sizes = [materials.texture_size(m) or geom.DEFAULT_TEXEL_PX for m in self.mats]
        out = []
        for f, m, uv in zip(self.f, self.fm, self.fuv):
            if uv is not None:
                out.extend(uv)
                continue
            p = V[list(f)]
            nrm = np.zeros(3)
            for i in range(len(f)):  # Newell's normal
                a, b = p[i], p[(i + 1) % len(f)]
                nrm += np.array([(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]),
                                 (a[0] - b[0]) * (a[1] + b[1])])
            ax = int(np.argmax(np.abs(nrm)))
            sg = 1.0 if nrm[ax] >= 0 else -1.0
            tw, th = sizes[m]
            for q in p:
                if ax == 0:
                    u, v = sg * q[1], q[2]
                elif ax == 1:
                    u, v = -sg * q[0], q[2]
                else:
                    u, v = q[0], sg * q[1]
                out.append((u * density / tw, v * density / th))
        return out

    def emit(self, ctx, name, location=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), density=DENSITY):
        """The object, in ctx's collection, at location, turned by rot (radians XYZ)."""
        if not self.f:
            raise ValueError("alley.kit.Mesh %s has no faces" % name)
        uv = self.uvs(density)
        obj = geom.mesh_object(ctx, name, self.v, self.f, materials=self.mats, face_materials=self.fm,
                               location=location, rotation=rot, uv=None)
        me = obj.data
        if len(me.polygons) != len(self.f) or len(me.loops) != len(uv):
            raise RuntimeError("%s: %d faces / %d loops made of %d / %d" % (obj.name, len(me.polygons),
                                                                           len(me.loops), len(self.f), len(uv)))
        if len(self.mats) > 1:
            me.polygons.foreach_set("material_index", list(self.fm))
        layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.array(uv, np.float32).ravel())
        return obj


def tag(obj, key, value=True):
    return cscene.tag(obj, key, value)
