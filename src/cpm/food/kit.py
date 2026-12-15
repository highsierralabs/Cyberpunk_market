"""The food stalls' own building blocks: a mesh batch (many small parts, several materials,
one object) with world-scaled box UVs that respect each face's own texture size, a stall's
frame of reference (distance from the building face), and the light helper.

Every object a batch makes has its origin at the centre of its parts unless an origin is
given (a cooktop's origin is its layout place; a flame's its base), so the checks that read
an object's position see where it really is.

Adapted in part (Batch, box_uv_multi) from Cyberpunk_building (MIT), src/cpb/cafe/kit.py,
2026-12-14.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from cpm.core import geom, layout as L, materials, palette, pixel, render, scene

DENSITY = pixel.TEXEL_DENSITY
PROP_DENSITY = 64
"""Props are small: their textures run at twice the architecture's density."""
_BOX_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def _rz(p, c, a):
    """Point p turned by angle a (radians) about the vertical through c."""
    if not a:
        return p
    ca, sa = math.cos(a), math.sin(a)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * ca - y * sa, c[1] + x * sa + y * ca, p[2])


def tilted(pts, tilt):
    """Points turned by tilt (axis, angle in radians, pivot)."""
    axis, ang, pivot = tilt
    R = Matrix.Rotation(ang, 3, axis)
    P = Vector(pivot)
    return [tuple(R @ (Vector(p) - P) + P) for p in pts]


class Batch:
    """Parts gathered into one mesh: boxes, prisms, quads and tubes, each with a material.

    Coordinates are world coordinates. `obj(ctx, name)` makes the object (origin at the
    parts' centre, or `origin`), flat shaded, with box UVs at `density` texels a metre.
    """

    def __init__(self):
        self.v, self.f, self.fm, self.mats = [], [], [], []

    def _mi(self, m):
        for i, x in enumerate(self.mats):
            if x == m:
                return i
        self.mats.append(m)
        return len(self.mats) - 1

    def poly(self, verts, faces, m):
        """Raw vertices (world) and faces (indices into verts)."""
        base, mi = len(self.v), self._mi(m)
        self.v.extend(tuple(float(c) for c in p) for p in verts)
        for f in faces:
            self.f.append(tuple(base + i for i in f))
            self.fm.append(mi)
        return self

    def box(self, size, center, m, rz=0.0, pivot=None, tilt=None):
        """A box of size (sx, sy, sz) centred at center, turned rz about pivot (default its centre);
        tilt (axis, angle, pivot), as `lathe`'s, then turns the result (a tilted wok's handles)."""
        sx, sy, sz = (s / 2.0 for s in size)
        cx, cy, cz = center
        v = [(cx - sx, cy - sy, cz - sz), (cx + sx, cy - sy, cz - sz), (cx + sx, cy + sy, cz - sz),
             (cx - sx, cy + sy, cz - sz), (cx - sx, cy - sy, cz + sz), (cx + sx, cy - sy, cz + sz),
             (cx + sx, cy + sy, cz + sz), (cx - sx, cy + sy, cz + sz)]
        pv = pivot or center
        v = [_rz(p, pv, rz) for p in v]
        if tilt is not None:
            v = tilted(v, tilt)
        return self.poly(v, _BOX_FACES, m)

    def span(self, x0, x1, y0, y1, z0, z1, m):
        """A box between two corners (either order on each axis)."""
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        return self.box((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m)

    def prism(self, r, h, base, m, sides=6, r_top=None, rz=0.0, caps=True, top=True):
        """An n-sided prism standing on base (x, y, z); r_top tapers it; top=False leaves it
        open at the top (a pot, a cup)."""
        rt = r if r_top is None else r_top
        bx, by, bz = base
        v, f = [], []
        for rr, zz in ((r, bz), (rt, bz + h)):
            for i in range(sides):
                a = 2 * math.pi * i / sides + rz
                v.append((bx + rr * math.cos(a), by + rr * math.sin(a), zz))
        for i in range(sides):
            j = (i + 1) % sides
            f.append((i, j, sides + j, sides + i))
        if caps:
            f.append(tuple(reversed(range(sides))))
            if top:
                f.append(tuple(range(sides, 2 * sides)))
        return self.poly(v, f, m)

    def lathe(self, profile, base, m, sides=8, rz=0.0, close_bottom=True, close_top=False, tilt=None):
        """A turned shape: profile is [(radius, height)] from the bottom up, around the vertical
        through base. tilt (axis, angle, pivot) turns the result (e.g. a tilted wok)."""
        bx, by, bz = base
        v, f = [], []
        for r, h in profile:
            for i in range(sides):
                a = 2 * math.pi * i / sides + rz
                v.append((bx + r * math.cos(a), by + r * math.sin(a), bz + h))
        n = len(profile)
        for k in range(n - 1):
            for i in range(sides):
                j = (i + 1) % sides
                f.append((k * sides + i, k * sides + j, (k + 1) * sides + j, (k + 1) * sides + i))
        if close_bottom and profile[0][0] > 0:
            f.append(tuple(reversed(range(sides))))
        if close_top and profile[-1][0] > 0:
            f.append(tuple(range((n - 1) * sides, n * sides)))
        if tilt is not None:
            v = tilted(v, tilt)
        return self.poly(v, f, m)

    def tube(self, p0, p1, r, m, sides=4, caps=False, extend=0.0):
        """A straight tube of `sides` sides from p0 to p1, grown by `extend` at both ends."""
        a, b = Vector(p0), Vector(p1)
        d = b - a
        if d.length < 1e-9:
            return self
        t = d.normalized()
        a, b = a - t * extend, b + t * extend
        n1 = t.orthogonal().normalized()
        n2 = t.cross(n1).normalized()
        v = []
        for c in (a, b):
            for k in range(sides):
                ang = 2 * math.pi * (k + 0.5) / sides
                v.append(tuple(c + (n1 * math.cos(ang) + n2 * math.sin(ang)) * r))
        f = [(k, (k + 1) % sides, sides + (k + 1) % sides, sides + k) for k in range(sides)]
        if caps:
            f.append(tuple(reversed(range(sides))))
            f.append(tuple(range(sides, 2 * sides)))
        return self.poly(v, f, m)

    def path(self, pts, r, m, sides=4):
        """Straight tubes along a polyline."""
        for p, q in zip(pts, pts[1:]):
            self.tube(p, q, r, m, sides)
        return self

    def quad(self, corners, m):
        """One four-sided face (counter-clockwise seen from its front)."""
        return self.poly(corners, [(0, 1, 2, 3)], m)

    @property
    def faces(self):
        return len(self.f)

    def empty(self):
        return not self.v

    def obj(self, ctx, name, density=DENSITY, origin=None):
        """The batch as one object named ctx.name(name), origin at the parts' centre (or
        `origin`), box UVs per material."""
        if not self.v:
            raise ValueError("empty batch %s" % name)
        arr = np.array(self.v)
        c = (arr.min(axis=0) + arr.max(axis=0)) / 2 if origin is None else np.array(origin, dtype=np.float64)
        local = [tuple(p) for p in (arr - c)]
        o = geom.mesh_object(ctx, name, local, self.f, location=tuple(c), uv=None,
                             materials=self.mats, face_materials=self.fm)
        box_uv_multi(o, tuple(c), density)
        return o


def tex_size(mat, default=(32, 32)):
    """(w, h) of a material's pixel texture, or default for a plain material."""
    return materials.texture_size(mat) or default


def box_uv_multi(obj, location, density=DENSITY):
    """World-scaled box UVs (as `core.geom.box_uv`), each face scaled by the texture size of
    its own material, for an object placed at location with no rotation. A material marked
    `food_fit` gets UVs fitted to each face's own extent instead (labels, menu cards)."""
    me = obj.data
    nl, npo = len(me.loops), len(me.polygons)
    if nl == 0:
        return obj
    sizes = np.array([tex_size(m) for m in me.materials] or [(32, 32)], dtype=np.float64)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    wco = co.reshape(-1, 3) + np.array(location)
    lv = np.empty(nl, dtype=np.int64)
    me.loops.foreach_get("vertex_index", lv)
    pn = np.empty(npo * 3)
    me.polygons.foreach_get("normal", pn)
    tot = np.empty(npo, dtype=np.int64)
    me.polygons.foreach_get("loop_total", tot)
    mi = np.empty(npo, dtype=np.int64)
    me.polygons.foreach_get("material_index", mi)
    rep = np.repeat(np.arange(npo), tot)
    n = pn.reshape(-1, 3)[rep]
    sz = sizes[np.clip(mi, 0, len(sizes) - 1)][rep]
    p = wco[lv]
    ax = np.argmax(np.abs(n), axis=1)
    sgn = np.sign(n[np.arange(nl), ax])
    sgn[sgn == 0] = 1.0
    u = np.where(ax == 0, sgn * p[:, 1], np.where(ax == 1, -sgn * p[:, 0], p[:, 0]))
    v = np.where(ax == 2, sgn * p[:, 1], p[:, 2])
    uv = np.stack([u * density / sz[:, 0], v * density / sz[:, 1]], axis=1)
    fit = [bool(m is not None and m.get("food_fit")) for m in me.materials]
    if any(fit):
        starts = np.concatenate([[0], np.cumsum(tot)[:-1]])
        for k in range(npo):
            if not fit[min(mi[k], len(fit) - 1)]:
                continue
            s, e = starts[k], starts[k] + tot[k]
            fu, fv = u[s:e], v[s:e]
            du, dv = fu.max() - fu.min(), fv.max() - fv.min()
            uv[s:e, 0] = (fu - fu.min()) / (du if du > 1e-9 else 1.0)
            uv[s:e, 1] = (fv - fv.min()) / (dv if dv > 1e-9 else 1.0)
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", uv.astype(np.float32).ravel())
    return obj


class Frame:
    """A stall's frame of reference: x along the alley (world x), d the distance from the
    building face (0 at the wall, 2.0 at the aisle edge, 2.35 the awning's front edge), z up.
    `y(d)` is the world y; `span` and `box` place parts by distance."""

    def __init__(self, stall):
        self.s = stall
        self.sign = stall.sign
        self.x0, self.x1 = stall.x0, stall.x1
        self.cx = stall.cx
        self.w = stall.width

    def y(self, d):
        return self.sign * (L.ALLEY_Y - d)

    def p(self, x, d, z):
        """A world point."""
        return (x, self.y(d), z)

    def span(self, b, x0, x1, d0, d1, z0, z1, m):
        return b.span(x0, x1, self.y(d0), self.y(d1), z0, z1, m)

    def box(self, b, size_x, size_d, size_z, x, d, z, m, rz=0.0):
        """A box of (size along x, size along d, size up) centred at (x, d, z)."""
        return b.box((size_x, size_d, size_z), (x, self.y(d), z), m, rz=rz)

    def quad(self, b, x0, x1, d, z0, z1, m):
        """An upright quad at distance d facing the aisle, from x0 to x1, z0 to z1."""
        y = self.y(d)
        if self.sign < 0:  # south side: the aisle is +Y; seen from +Y, +x runs to the left
            corners = [(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)]
        else:
            corners = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
        return b.quad(corners, m)


def light(ctx, name, kind, loc, energy, color, radius=0.05, size=(0.1, 0.1), target=None, what="stall"):
    """A light named food.<name>, tagged cpm_module_light=what. Area and spot lights point at
    target (default straight down). Hidden from rays through glass and from the fog's scatter
    as a shape (AGENTS.md: a light the fog sees draws a lit box)."""
    ld = bpy.data.lights.new(ctx.name(name), kind)
    ld.energy = float(energy)
    ld.color = palette.linear(color) if isinstance(color, str) else tuple(color)
    if kind == "AREA":
        ld.shape = "RECTANGLE"
        ld.size, ld.size_y = size
    else:
        ld.shadow_soft_size = radius
    o = bpy.data.objects.new(ctx.name(name), ld)
    ctx.link(o)
    o.location = loc
    if kind in ("AREA", "SPOT"):
        render.look_at(o, target or (loc[0], loc[1], loc[2] - 1.0))
    o.visible_transmission = False
    scene.tag(o, "cpm_module_light", what)
    return o
