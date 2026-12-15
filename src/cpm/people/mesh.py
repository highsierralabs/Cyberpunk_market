"""Mesh data for the people: faceted solids accumulated into one vertex/face list with a
material slot per face, then made into a (shared) Blender mesh with box UVs in the mesh's
own frame.

Technique after Cyberpunk_building's figure kit (MIT, src/cpb/figures/kit.py, read
2026-12-14): rings lathed into faceted solids, limbs as tapered segments between joints.
Written anew for this build; nothing is imported from there.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from cpm.core import geom

DENSITY = 64
"""Texels a metre on people (cloth, skin): a 16 px tile repeats every 0.25 m, a texel is
about 1.6 cm, so a shirt shows a dozen or two texels across."""


class MeshData:
    """Vertices, faces and a material slot per face, accumulated from primitives."""

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def add(self, vf, mat=0, xform=None):
        """Append (verts, faces) with material slot mat; xform: a 4x4 Matrix for the verts."""
        verts, faces = vf
        base = len(self.v)
        if xform is not None:
            verts = [tuple(xform @ Vector(p)) for p in verts]
        self.v += [tuple(float(c) for c in p) for p in verts]
        self.f += [tuple(base + i for i in f) for f in faces]
        self.m += [mat] * len(faces)
        return self

    def extend(self, other, xform=None):
        """Append another MeshData, keeping its slots."""
        base = len(self.v)
        verts = other.v if xform is None else [tuple(xform @ Vector(p)) for p in other.v]
        self.v += [tuple(float(c) for c in p) for p in verts]
        self.f += [tuple(base + i for i in f) for f in other.f]
        self.m += list(other.m)
        return self

    @property
    def faces(self):
        return len(self.f)


def _compact(verts, faces):
    used = sorted({i for f in faces for i in f})
    remap = {o: n for n, o in enumerate(used)}
    return [verts[i] for i in used], [tuple(remap[i] for i in f) for f in faces]


def face_normal(verts, face):
    """Newell normal of a face."""
    n = Vector((0.0, 0.0, 0.0))
    for i in range(len(face)):
        a, b = Vector(verts[face[i]]), Vector(verts[face[(i + 1) % len(face)]])
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n.normalized() if n.length > 1e-12 else n


def face_center(verts, face):
    c = Vector((0.0, 0.0, 0.0))
    for i in face:
        c += Vector(verts[i])
    return c / len(face)


def lathe(rings, sides=8, phase=0.5, bottom=True, top=True, keep=None):
    """A faceted solid through rings in ascending z: (z, rx, ry) or (z, rx, ry, cx, cy), an
    ellipse of half-axes rx (X), ry (Y) centred at (cx, cy). phase 0.5 puts a flat face at the
    front (-Y). keep(center, normal): a filter on faces (open shells). Returns (verts, faces)."""
    verts, faces = [], []
    for r in rings:
        z, rx, ry = r[0], r[1], r[2]
        cx, cy = (r[3], r[4]) if len(r) > 3 else (0.0, 0.0)
        for k in range(sides):
            a = 2 * math.pi * (k + phase) / sides - math.pi / 2
            verts.append((cx + rx * math.cos(a), cy + ry * math.sin(a), z))
    n = len(rings)
    for i in range(n - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    if bottom:
        faces.append(tuple(reversed(range(sides))))
    if top:
        last = (n - 1) * sides
        faces.append(tuple(range(last, last + sides)))
    if keep is not None:
        faces = [f for f in faces if keep(face_center(verts, f), face_normal(verts, f))]
    return _compact(verts, faces)


def box_vf(x0, x1, y0, y1, z0, z1, top=(1.0, 1.0), shift=(0.0, 0.0)):
    """A box, or a frustum: `top` scales the top face about its centre, `shift` moves it."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hx, hy = (x1 - x0) / 2, (y1 - y0) / 2
    tx, ty = hx * top[0], hy * top[1]
    sx, sy = cx + shift[0], cy + shift[1]
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (sx - tx, sy - ty, z1), (sx + tx, sy - ty, z1), (sx + tx, sy + ty, z1), (sx - tx, sy + ty, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return v, f


def segment(a, b, radii, sides=6, front=(0.0, -1.0, 0.0), squash=1.0, caps=(True, True)):
    """A tapered faceted limb from point a to point b: rings at evenly spaced stations with
    the given radii (at least two), oriented so a flat face looks toward `front`. squash
    scales the ring across the front direction (depth). Returns (verts, faces)."""
    A, B = Vector(a), Vector(b)
    t = B - A
    L = t.length
    t = t.normalized() if L > 1e-9 else Vector((0.0, 0.0, -1.0))
    f = Vector(front)
    n1 = f - t * f.dot(t)
    if n1.length < 1e-6:
        n1 = t.orthogonal()
    n1.normalize()
    n2 = t.cross(n1).normalized()
    verts, faces = [], []
    m = len(radii)
    for i, r in enumerate(radii):
        p = A + t * (L * i / (m - 1))
        for k in range(sides):
            ang = 2 * math.pi * (k + 0.5) / sides
            verts.append(tuple(p + n1 * (math.cos(ang) * r * squash) + n2 * (math.sin(ang) * r)))
    for i in range(m - 1):
        for k in range(sides):
            p0, p1 = i * sides + k, i * sides + (k + 1) % sides
            faces.append((p0, p1, p1 + sides, p0 + sides))
    if caps[0]:
        faces.append(tuple(reversed(range(sides))))
    if caps[1]:
        last = (m - 1) * sides
        faces.append(tuple(range(last, last + sides)))
    return verts, faces


def octa_vf(c, r):
    """A small octahedron (8 faces)."""
    x, y, z = c
    v = [(x + r, y, z), (x - r, y, z), (x, y + r, z), (x, y - r, z), (x, y, z + r), (x, y, z - r)]
    f = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    return v, f


# ----------------------------------------------------------------------------- Blender meshes

_CACHE = {}


def reset_cache():
    """Forget the mesh cache (a new build in the same process)."""
    _CACHE.clear()


def shared_mesh(ctx, key, make, slots):
    """The Blender mesh for `key`, made once by make() -> MeshData; `slots` placeholder
    materials give it its slots (objects then link their own materials per slot)."""
    me = _CACHE.get(key)
    if me is not None and me.name in bpy.data.meshes:
        return me
    md = make()
    me = bpy.data.meshes.new(ctx.name("mesh." + key))
    me.from_pydata([tuple(map(float, v)) for v in md.v], [], [tuple(f) for f in md.f])
    me.validate(clean_customdata=False)
    me.update()
    geom.set_flat(me)
    for s in slots:
        me.materials.append(s)
    if md.m:
        me.polygons.foreach_set("material_index", [min(i, len(slots) - 1) for i in md.m])
    _box_uv_local(me)
    _CACHE[key] = me
    return me


def _box_uv_local(me, density=DENSITY, texel=16):
    """Box-projected UVs in the mesh's own frame: density texels a metre on a texel-px tile."""
    nv, nl, npo = len(me.vertices), len(me.loops), len(me.polygons)
    if nl == 0:
        return
    co = np.empty(nv * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lv = np.empty(nl, dtype=np.int64)
    me.loops.foreach_get("vertex_index", lv)
    pn = np.empty(npo * 3)
    me.polygons.foreach_get("normal", pn)
    pn = pn.reshape(-1, 3)
    tot = np.empty(npo, dtype=np.int64)
    me.polygons.foreach_get("loop_total", tot)
    n = pn[np.repeat(np.arange(npo), tot)]
    p = co[lv]
    ax = np.argmax(np.abs(n), axis=1)
    sgn = np.sign(n[np.arange(nl), ax])
    sgn[sgn == 0] = 1.0
    u = np.where(ax == 0, sgn * p[:, 1], np.where(ax == 1, -sgn * p[:, 0], p[:, 0]))
    v = np.where(ax == 2, sgn * p[:, 1], p[:, 2])
    uv = np.stack([u * density / texel, v * density / texel], axis=1).astype(np.float32)
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", uv.ravel())


def fit_uv_slot(me, slot, axes=(0, 2)):
    """UVs spanning 0..1 over the faces of one slot, along two local axes (a phone's screen)."""
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    polys = [p for p in me.polygons if p.material_index == slot]
    if not polys:
        return
    vs = {me.loops[li].vertex_index for p in polys for li in p.loop_indices}
    a0 = [me.vertices[i].co[axes[0]] for i in vs]
    a1 = [me.vertices[i].co[axes[1]] for i in vs]
    lo0, hi0, lo1, hi1 = min(a0), max(a0), min(a1), max(a1)
    for p in polys:
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            layer.data[li].uv = ((c[axes[0]] - lo0) / max(hi0 - lo0, 1e-9), (c[axes[1]] - lo1) / max(hi1 - lo1, 1e-9))


def object_with(ctx, name, me, mats, parent=None, loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0)):
    """An object of shared mesh me in the module's collection, its slots linked to the
    object and set to mats (one per slot), parented (no inverse: loc/rot in the parent's
    frame)."""
    obj = bpy.data.objects.new(ctx.name(name), me)
    ctx.link(obj)
    for i, m in enumerate(mats[:len(obj.material_slots)]):
        sl = obj.material_slots[i]
        sl.link = "OBJECT"
        sl.material = m
    if parent is not None:
        obj.parent = parent
    obj.location = tuple(loc)
    obj.rotation_euler = tuple(rot)
    return obj


def matrix(loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0)):
    """A 4x4 from a location and XYZ Euler (radians)."""
    from mathutils import Euler
    return Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
