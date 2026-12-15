"""Low-poly mesh builders. Each returns a new object already linked into the module's
collection (pass the module's `Ctx`; names get its prefix) or into a given collection.

Every mesh is flat shaded (no smooth face, no subdivision) and gets UVs:

- "box": world-scaled box projection at the texel density, so a texture of N texels
  repeats every N / density metres on any face and adjacent boxes line up. The texture's
  size is read from the material's `cpm_tex` image (or `texel_px`, default 64 x 64).
- "fit": the face spans the texture once (0..1): panels for signs, holograms, backdrops.
- None: no UVs.

Vertices are given in the object's local frame; `location` and `rotation` (radians, XYZ
Euler) place the object. Box UVs are computed from world positions after placement.

Adapted from Cyberpunk_building (MIT), src/cpb/core/geom.py, 2026-12-14.
"""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from . import materials as _materials
from . import pixel
from .scene import Ctx

DEFAULT_TEXEL_PX = (64, 64)


def _named(target, name):
    if isinstance(target, Ctx):
        return target.name(name)
    return name


def _link(target, obj):
    if isinstance(target, Ctx):
        return target.link(obj)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    target.objects.link(obj)
    return obj


def set_flat(mesh):
    """Mark every face of a mesh flat (sharp)."""
    if hasattr(mesh, "shade_flat"):
        mesh.shade_flat()
    else:
        mesh.polygons.foreach_set("use_smooth", [False] * len(mesh.polygons))
    return mesh


def face_count(obj, evaluated=False):
    """Faces of an object's mesh (its evaluated mesh when evaluated=True)."""
    if obj.type != "MESH":
        return 0
    if not evaluated:
        return len(obj.data.polygons)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        return len(me.polygons)
    finally:
        ev.to_mesh_clear()


def box_uv(obj, density=pixel.TEXEL_DENSITY, texel_px=None, matrix=None):
    """(Re)write an object's UVs as a world-scaled box projection at `density` texels a
    metre for a texture of texel_px (w, h) (default: its material's, else 64 x 64).
    matrix: the object's world matrix if it is not yet evaluated (default matrix_world)."""
    me = obj.data
    if texel_px is None:
        mat = me.materials[0] if len(me.materials) else None
        texel_px = _materials.texture_size(mat) or DEFAULT_TEXEL_PX
    tw, th = float(texel_px[0]), float(texel_px[1])
    nv, nl, npo = len(me.vertices), len(me.loops), len(me.polygons)
    if nl == 0:
        return obj
    mw = np.array(matrix if matrix is not None else obj.matrix_world, dtype=np.float64)
    co = np.empty(nv * 3)
    me.vertices.foreach_get("co", co)
    wco = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
    lv = np.empty(nl, dtype=np.int64)
    me.loops.foreach_get("vertex_index", lv)
    pn = np.empty(npo * 3)
    me.polygons.foreach_get("normal", pn)
    nm = np.linalg.inv(mw[:3, :3]).T
    wn = pn.reshape(-1, 3) @ nm.T
    tot = np.empty(npo, dtype=np.int64)
    me.polygons.foreach_get("loop_total", tot)
    n = wn[np.repeat(np.arange(npo), tot)]
    p = wco[lv]
    ax = np.argmax(np.abs(n), axis=1)
    sgn = np.sign(n[np.arange(nl), ax])
    sgn[sgn == 0] = 1.0
    u = np.where(ax == 0, sgn * p[:, 1], np.where(ax == 1, -sgn * p[:, 0], p[:, 0]))
    v = np.where(ax == 2, sgn * p[:, 1], p[:, 2])
    uv = np.stack([u * density / tw, v * density / th], axis=1).astype(np.float32)
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", uv.ravel())
    return obj


def fit_uv(obj, axes=None):
    """UVs that span 0..1 over the mesh's extent in its own frame: u along local X (or
    axes[0]), v along local Z (or axes[1]). For flat panels."""
    me = obj.data
    a0, a1 = axes or (0, 2)
    nv, nl = len(me.vertices), len(me.loops)
    co = np.empty(nv * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lv = np.empty(nl, dtype=np.int64)
    me.loops.foreach_get("vertex_index", lv)
    lo, hi = co.min(axis=0), co.max(axis=0)
    span = np.where(hi - lo > 1e-9, hi - lo, 1.0)
    uvw = (co - lo) / span
    uv = np.stack([uvw[lv, a0], uvw[lv, a1]], axis=1).astype(np.float32)
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", uv.ravel())
    return obj


def mesh_object(target, name, verts, faces, material=None, location=(0.0, 0.0, 0.0),
                rotation=(0.0, 0.0, 0.0), uv="box", density=pixel.TEXEL_DENSITY, texel_px=None,
                materials=None, face_materials=None):
    """An object from local vertices and faces (lists of vertex indices), flat shaded.

    material: one material for every face; or materials (a list) with face_materials (a
    material index per face). uv: "box", "fit" or None.
    """
    nm = _named(target, name)
    me = bpy.data.meshes.new(nm)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(f) for f in faces])
    me.validate(clean_customdata=False)
    me.update()
    set_flat(me)
    obj = bpy.data.objects.new(nm, me)
    obj.location = location
    obj.rotation_euler = rotation
    _link(target, obj)
    mats = list(materials) if materials else ([material] if material is not None else [])
    for m in mats:
        me.materials.append(m)
    if face_materials is not None and len(face_materials) == len(me.polygons):
        me.polygons.foreach_set("material_index", list(face_materials))
    if uv:
        mw = Matrix.Translation(Vector(location)) @ Euler(rotation).to_matrix().to_4x4()
        if uv == "box":
            box_uv(obj, density, texel_px, matrix=mw)
        elif uv == "fit":
            fit_uv(obj)
    return obj


_BOX_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(target, name, size, location, material=None, rotation=(0.0, 0.0, 0.0), uv="box", **kw):
    """A box of size (sx, sy, sz) centred at location: 6 faces."""
    sx, sy, sz = (s / 2.0 for s in size)
    v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
         (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    return mesh_object(target, name, v, _BOX_FACES, material, location, rotation, uv, **kw)


def box_from(target, name, b, material=None, uv="box", **kw):
    """A box filling a `layout.Box`."""
    return box(target, name, b.size, b.center, material, uv=uv, **kw)


def prism(target, name, radius, height, location, material=None, sides=6, radius_top=None,
          rotation=(0.0, 0.0, 0.0), uv="box", caps=True, **kw):
    """An n-sided prism (a low-poly cylinder) standing on location (its base centre), up
    along local +Z; radius_top tapers it (0 makes a pyramid or cone)."""
    rt = radius if radius_top is None else radius_top
    v, f = [], []
    for i in range(sides):
        a = 2 * math.pi * i / sides
        v.append((radius * math.cos(a), radius * math.sin(a), 0.0))
    for i in range(sides):
        a = 2 * math.pi * i / sides
        v.append((rt * math.cos(a), rt * math.sin(a), height))
    for i in range(sides):
        j = (i + 1) % sides
        f.append((i, j, sides + j, sides + i))
    if caps:
        f.append(tuple(reversed(range(sides))))
        if rt > 0:
            f.append(tuple(range(sides, 2 * sides)))
    if rt == 0:
        # collapse the top ring into one apex
        v = v[:sides] + [(0.0, 0.0, height)]
        f = [(i, (i + 1) % sides, sides) for i in range(sides)]
        if caps:
            f.append(tuple(reversed(range(sides))))
    return mesh_object(target, name, v, f, material, location, rotation, uv, **kw)


def extrude(target, name, points, depth, origin=(0.0, 0.0, 0.0), u_axis=(1.0, 0.0, 0.0),
            v_axis=(0.0, 0.0, 1.0), material=None, uv="box", **kw):
    """A flat polygon (2D points, counter-clockwise seen from the front) extruded by depth.

    The polygon lies in the plane through origin spanned by u_axis and v_axis; the front
    faces u_axis x v_axis (for the defaults, -Y) and the extrusion goes that
    way by depth. Object origin at `origin`.
    """
    U, V = Vector(u_axis).normalized(), Vector(v_axis).normalized()
    N = U.cross(V).normalized()
    n = len(points)
    back = [tuple(U * p[0] + V * p[1]) for p in points]
    front = [tuple(U * p[0] + V * p[1] + N * depth) for p in points]
    verts = back + front
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return mesh_object(target, name, verts, faces, material, origin, (0.0, 0.0, 0.0), uv, **kw)


def tube(target, name, points, radius, material=None, sides=4, caps=True, uv="box", **kw):
    """A low-poly tube of `sides` sides along a 3D polyline (world points; object origin
    at the first point). Rings follow the line by parallel transport, so it does not
    twist. Cables, pipes, railings, neon strokes."""
    P = [Vector(p) for p in points]
    if len(P) < 2:
        raise ValueError("a tube needs at least two points")
    tangents = []
    for i in range(len(P)):
        if i == 0:
            t = P[1] - P[0]
        elif i == len(P) - 1:
            t = P[-1] - P[-2]
        else:
            t = (P[i + 1] - P[i]).normalized() + (P[i] - P[i - 1]).normalized()
            if t.length < 1e-9:
                t = P[i + 1] - P[i]
        tangents.append(t.normalized())
    ref = Vector((0, 0, 1)) if abs(tangents[0].dot(Vector((0, 0, 1)))) < 0.9 else Vector((0, 1, 0))
    n1 = (ref - tangents[0] * ref.dot(tangents[0])).normalized()
    origin = P[0]
    verts, faces = [], []
    for i, (p, t) in enumerate(zip(P, tangents)):
        if i > 0:
            n1 = (n1 - t * n1.dot(t))
            if n1.length < 1e-9:
                n1 = t.orthogonal()
            n1.normalize()
        n2 = t.cross(n1).normalized()
        for k in range(sides):
            a = 2 * math.pi * (k + 0.5) / sides
            verts.append(tuple(p - origin + (n1 * math.cos(a) + n2 * math.sin(a)) * radius))
    for i in range(len(P) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    if caps:
        faces.append(tuple(reversed(range(sides))))
        last = (len(P) - 1) * sides
        faces.append(tuple(range(last, last + sides)))
    return mesh_object(target, name, verts, faces, material, tuple(origin), (0.0, 0.0, 0.0), uv, **kw)


def _frame_of(normal, up_hint=None):
    nrm = Vector(normal).normalized()
    up = Vector(up_hint) if up_hint is not None else (Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((0, 1, 0)))
    right = up.cross(nrm).normalized()
    up = nrm.cross(right).normalized()
    return right, up, nrm


def panel(target, name, size, center, normal=(0.0, -1.0, 0.0), material=None, uv="fit", up=None, **kw):
    """One quad of size (w, h) centred at center, facing `normal` (its front side), with
    width along the normal's right and height along up (+Z, or +Y for a floor/ceiling).
    uv="fit" maps the whole texture once, u to the right and v up, as seen from the front."""
    right, upv, nrm = _frame_of(normal, up)
    hw, hh = size[0] / 2.0, size[1] / 2.0
    corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    verts = [tuple(right * a + upv * b) for a, b in corners]
    obj = mesh_object(target, name, verts, [(0, 1, 2, 3)], material, tuple(center), (0.0, 0.0, 0.0),
                      uv=("box" if uv == "box" else None), **kw)
    if uv == "fit":
        me = obj.data
        layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", [0.0, 0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0])
    return obj


def slot_panel(target, name, slot, material=None, offset=0.0, uv="fit"):
    """A panel filling a `layout.SignSlot` rectangle, moved `offset` along its normal."""
    c = Vector(slot.center) + Vector(slot.normal) * offset
    return panel(target, name, slot.size, tuple(c), slot.normal, material, uv=uv)


def catenary(p0, p1, sag, segments=12):
    """Points of a cable hung from p0 to p1 that sags `sag` metres at its middle (a
    parabola, close enough for a low-poly cable)."""
    a, b = Vector(p0), Vector(p1)
    pts = []
    for i in range(segments + 1):
        t = i / segments
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        pts.append(tuple(p))
    return pts


def world_bounds(obj):
    """(min, max) world corners (Vectors) of an object's bounding box."""
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi
