"""ends.kit: a mesh accumulator (many parts, one object, a material slot per part kind, UVs
per face), small transforms, the module's material cache and the clear zones it keeps.

Parts are added in the object's own frame. `emit` turns the object by `heading` (degrees about
+Z) and places it at `location`, or (for a vehicle) leaves the vertices local so the object's
own location and rotation can be keyed. Box UVs are computed in the frame the vertices are
given in, at the texel density over the face's material's texture.

The accumulator is adapted from Cyberpunk_building (MIT), src/cpb/street/kit.py, 2026-12-14.
"""
import math

import numpy as np
from mathutils import Vector

from cpm.core import geom, layout, materials, pixel
from cpm.core import scene as cscene

DENSITY = pixel.TEXEL_DENSITY
FIT = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
_BOX_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
"""Faces of a box's 8 corners: bottom, top, -Y, +X, +Y, -X."""


# ----------------------------------------------------------------------------- transforms


def rot_z(p, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])


def rot_xyz(p, r):
    """Rotate p by Euler angles r (radians, XYZ order, as Blender's)."""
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


# ----------------------------------------------------------------------------- the accumulator


class Mesh:
    """Parts collected into one object: vertices, faces, a material per face, and per-face UVs
    (explicit, or None for a box projection at DENSITY over the material's texture)."""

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
    def box(self, size, center, mat, rot=None, uv_faces=None):
        """A box; rot (radians XYZ) turns it about its centre. uv_faces: {face index: UVs} for
        faces that take explicit UVs (index as _BOX_FACES: 2 is -Y, 3 +X, 4 +Y, 5 -X)."""
        sx, sy, sz = (s / 2.0 for s in size)
        v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
             (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
        if rot:
            v = [rot_xyz(p, rot) for p in v]
        v = [add3(p, center) for p in v]
        uvs = None
        if uv_faces:
            uvs = [None] * 6
            for k, uv in uv_faces.items():
                uvs[k] = tuple(uv)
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

    def wheel(self, center, radius, width, mat, sides=8):
        """A wheel turning about the local Y axis (a vehicle built facing +X)."""
        return self.prism(radius, width, (center[0], center[1] - width / 2, center[2]), mat, sides=sides,
                          rot=(-math.pi / 2, 0.0, 0.0), phase=0.5)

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

    def quad(self, corners, mat, uv=FIT):
        """One face from four corners (counter-clockwise seen from the front)."""
        return self.add(corners, [(0, 1, 2, 3)], mat, [tuple(uv)] if uv is not None else None)

    def panel(self, size, center, normal, mat, uv=FIT):
        """A quad of size (w, h) centred at center facing a horizontal normal (or up/down)."""
        nx, ny, nz = normal
        if abs(nz) > 0.9:
            right, up = Vector((1, 0, 0)), Vector((0, 1 if nz > 0 else -1, 0))
        else:
            right = Vector((-ny, nx, 0)).normalized()
            up = Vector((0, 0, 1))
        hw, hh = size[0] / 2, size[1] / 2
        c = Vector(center)
        pts = [tuple(c - right * hw - up * hh), tuple(c + right * hw - up * hh),
               tuple(c + right * hw + up * hh), tuple(c - right * hw + up * hh)]
        return self.quad(pts, mat, uv)

    def polygon(self, points, mat, uvs=None):
        """One n-gon face (counter-clockwise seen from its front); uvs: one (u, v) a corner."""
        return self.add(points, [tuple(range(len(points)))], mat, [uvs] if uvs is not None else None)

    def profile(self, points, y0, y1, mat, side_uv=None):
        """A side profile (points (x, z), counter-clockwise seen from -Y) extruded along Y from y0
        to y1: the two side faces and a band of faces round the outline. side_uv: explicit UVs
        for the two side faces, mapped from the profile's bounding box (u along x, v along z)
        when "fit"; None for box projection."""
        n = len(points)
        v = [(x, y0, z) for x, z in points] + [(x, y1, z) for x, z in points]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((j, i, n + i, n + j))
        uvs = None
        if side_uv == "fit":
            xs = [p[0] for p in points]
            zs = [p[1] for p in points]
            x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
            fit = [((x - x0) / (x1 - x0), (z - z0) / (z1 - z0)) for x, z in points]
            uvs = [tuple(fit), tuple((1.0 - fit[k][0], fit[k][1]) for k in range(n - 1, -1, -1))] + [None] * n
        return self.add(v, faces, mat, uvs)

    def extend(self, other, offset=(0.0, 0.0, 0.0), heading=0.0):
        """Copy another Mesh's parts in, turned by heading and moved by offset."""
        base = len(self.v)
        self.v.extend(add3(rot_z(p, heading), offset) for p in other.v)
        for f, m, uv in zip(other.f, other.fm, other.fuv):
            self.f.append(tuple(base + k for k in f))
            self.fm.append(self.slot(other.mats[m]))
            self.fuv.append(uv)
        return self

    # -- output
    def uvs(self, density=DENSITY, offset=(0.0, 0.0, 0.0)):
        """Per-loop UVs (n_loops x 2), the faces in order; box projection in the frame the
        vertices are given in, moved by offset (so parts built at the origin line up with the
        world)."""
        V = np.array(self.v, np.float64) + np.array(offset, np.float64)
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

    def emit(self, ctx, name, location=(0.0, 0.0, 0.0), heading=0.0, density=DENSITY, world_uv=True):
        """The object: its vertices turned by heading, the object placed at location, in ctx's
        collection. world_uv: box UVs from world positions (they line up across objects);
        False: from the object's own frame (a vehicle's texture follows it)."""
        if not self.f:
            raise ValueError("ends.kit.Mesh %s has no faces" % name)
        verts = [rot_z(p, heading) for p in self.v] if heading else list(self.v)
        if world_uv:
            saved, self.v = self.v, verts
            uv = self.uvs(density, offset=location)
            self.v = saved
        else:
            uv = self.uvs(density)
        obj = geom.mesh_object(ctx, name, verts, self.f, materials=self.mats, face_materials=self.fm,
                               location=location, uv=None)
        me = obj.data
        if len(me.polygons) != len(self.f) or len(me.loops) != len(uv):
            raise RuntimeError("%s: %d faces / %d loops made of %d / %d" % (obj.name, len(me.polygons),
                                                                           len(me.loops), len(self.f), len(uv)))
        if len(self.mats) > 1:
            me.polygons.foreach_set("material_index", list(self.fm))
        layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.array(uv, np.float32).ravel())
        return obj


def emit_split(ctx, mesh, name, max_faces=2400, **kw):
    """Emit a Mesh as one or more objects of at most max_faces faces each (`<name>_<i>`),
    cutting between faces in order. Returns the objects."""
    if len(mesh.f) <= max_faces:
        return [mesh.emit(ctx, name, **kw)]
    out = []
    for i, start in enumerate(range(0, len(mesh.f), max_faces)):
        part = Mesh()
        faces = mesh.f[start:start + max_faces]
        used = sorted({k for f in faces for k in f})
        remap = {k: j for j, k in enumerate(used)}
        part.v = [mesh.v[k] for k in used]
        part.mats = list(mesh.mats)
        part.f = [tuple(remap[k] for k in f) for f in faces]
        part.fm = mesh.fm[start:start + max_faces]
        part.fuv = mesh.fuv[start:start + max_faces]
        out.append(part.emit(ctx, "%s_%d" % (name, i), **kw))
    return out


def tag(obj, key, value=True):
    return cscene.tag(obj, key, value)


# ----------------------------------------------------------------------------- lights


def light(ctx, name, kind, location, energy, color, what, rotation=(0.0, 0.0, 0.0), parent=None, size=None,
          spot=None, volume=True, shadow_soft=None):
    """A light object `ends.<name>` of kind POINT, SPOT, AREA or SUN, tagged
    cpm_module_light=<what>. parent: an object it rides on (location and rotation then in the
    parent's frame). spot: (size in degrees, blend). size: a point's radius, an area's side (or
    (w, h)). volume False: the fog does not see it (no lit box in the haze)."""
    import bpy
    data = bpy.data.lights.new(ctx.name(name), kind)
    data.energy = float(energy)
    data.color = tuple(color)[:3]
    if kind == "SPOT" and spot:
        data.spot_size = math.radians(spot[0])
        data.spot_blend = spot[1]
    if kind == "AREA" and size is not None:
        if isinstance(size, (tuple, list)):
            data.shape = "RECTANGLE"
            data.size, data.size_y = float(size[0]), float(size[1])
        else:
            data.size = float(size)
    elif kind in ("POINT", "SPOT") and size is not None:
        data.shadow_soft_size = float(size)
    obj = bpy.data.objects.new(ctx.name(name), data)
    ctx.link(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = location
    obj.rotation_euler = rotation
    if not volume and hasattr(obj, "visible_volume_scatter"):
        obj.visible_volume_scatter = False
    if hasattr(obj, "visible_transmission"):
        obj.visible_transmission = False
    tag(obj, "cpm_module_light", what)
    return obj


def aim(obj, target):
    """Turn a light or camera at its (world) location toward target."""
    from cpm.core import render
    return render.look_at(obj, target)


# ----------------------------------------------------------------------------- clear zones


def queue_clear_boxes():
    """[(name, Box)] the club's dressing keeps out of: the queue's line (0.45 m round it), the
    bouncer's spot, the entrance and the rope line's own feet."""
    out = []
    (hx, hy), (tx, ty) = layout.CLUB_END.queue_line
    out.append(("queue_line", layout.Box(min(hx, tx) - 0.45, max(hx, tx) + 0.45, hy - 0.45, hy + 0.45, 0.0, 2.2)))
    b = layout.PEOPLE_ANCHORS["bouncer"]
    out.append(("bouncer", layout.Box(b.x - 0.45, b.x + 0.45, b.y - 0.45, b.y + 0.45, 0.0, 2.2)))
    return out


def clear_of(lo, hi, boxes, margin=0.0):
    """Names of the boxes an AABB (lo, hi) overlaps."""
    a = layout.Box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
    return [n for n, b in boxes if a.overlaps(b, margin)]
