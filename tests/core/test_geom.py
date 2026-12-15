"""core.geom: builders link into the module's collection, flat shaded, with world UVs.

Adapted from Cyberpunk_building (MIT), tests/core/test_geom.py, 2026-12-14.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

from cpm.core import geom, layout, materials, pixel
from cpm.core.scene import make_ctx


def _flat(o):
    return not any(p.use_smooth for p in o.data.polygons)


def _uvs(o):
    me = o.data
    a = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers["UVMap"].data.foreach_get("uv", a)
    return a.reshape(-1, 2)


def test_box_linked_named_flat_and_uv_scaled():
    ctx = make_ctx("test")
    img = pixel.Canvas(64, 32).to_image("test.wall")
    mat = materials.pixel_surface("test.wall", img)
    o = geom.box(ctx, "wall", (4.0, 0.2, 2.0), (1.0, 0.0, 1.0), mat)
    assert o.name == "test.wall" and o.users_collection[0] == ctx.collection
    assert len(o.data.polygons) == 6 and _flat(o)
    uv = _uvs(o)
    front = next(p for p in o.data.polygons if p.normal.y < -0.9)
    uv = uv[list(front.loop_indices)]
    # the -Y face spans x 4 m and z 2 m: 4*32/64 = 2 repeats in u, 2*32/32 = 2 in v
    assert abs((uv[:, 0].max() - uv[:, 0].min()) - 2.0) < 1e-4
    assert abs((uv[:, 1].max() - uv[:, 1].min()) - 2.0) < 1e-4
    assert geom.face_count(o) == 6 and geom.face_count(o, evaluated=True) == 6
    lo, hi = geom.world_bounds(o)
    assert abs(lo.x + 1.0) < 1e-6 and abs(hi.z - 2.0) < 1e-6


def test_box_uv_continuous_across_boxes():
    ctx = make_ctx("test")
    a = geom.box(ctx, "a", (1.0, 1.0, 1.0), (0.5, 0.5, 0.5), texel_px=(32, 32))
    b = geom.box(ctx, "b", (1.0, 1.0, 1.0), (1.5, 0.5, 0.5), texel_px=(32, 32))
    ua, ub = _uvs(a), _uvs(b)
    # with 32 texels a metre and a 32-texel texture, the front faces' u runs 0..1 then 1..2
    assert abs(ua[:, 0].min() - 0.0) < 1e-5 or abs(ua[:, 0].min() + 1.0) < 1e-5
    assert ub[:, 0].max() >= 2.0 - 1e-5


def test_box_from_prism_extrude():
    ctx = make_ctx("test")
    b = geom.box_from(ctx, "counter", layout.STALL_SLOTS["s01_wok"].counter)
    assert abs(b.location.x - layout.STALL_SLOTS["s01_wok"].counter.center[0]) < 1e-5
    p = geom.prism(ctx, "post", 0.1, 2.0, (0.0, 0.0, 0.0), sides=6)
    assert len(p.data.polygons) == 8 and _flat(p)
    cone = geom.prism(ctx, "cone", 0.3, 0.5, (0.0, 0.0, 0.0), sides=5, radius_top=0.0)
    assert len(cone.data.polygons) == 6
    taper = geom.prism(ctx, "taper", 0.3, 0.5, (0.0, 0.0, 0.0), sides=4, radius_top=0.1, rotation=(math.pi / 2, 0, 0))
    assert len(taper.data.polygons) == 6
    e = geom.extrude(ctx, "letter", [(0, 0), (1, 0), (1, 2), (0, 2)], 0.1, origin=(2.0, -0.1, 3.0))
    assert len(e.data.polygons) == 6
    # the front face looks at -Y
    front = [p for p in e.data.polygons if p.normal.y < -0.9]
    assert front and abs(e.location.x - 2.0) < 1e-5


def test_tube_and_catenary():
    ctx = make_ctx("test")
    pts = geom.catenary((0.0, 0.0, 10.0), (10.0, 0.0, 10.0), 1.0, segments=10)
    assert len(pts) == 11 and abs(pts[5][2] - 9.0) < 1e-6 and pts[0][2] == 10.0
    t = geom.tube(ctx, "cable", pts, 0.02, sides=4)
    assert len(t.data.polygons) == 10 * 4 + 2 and _flat(t)
    v = geom.tube(ctx, "neon_L", [(0, 0, 2), (0, 0, 1), (1, 0, 1)], 0.03, sides=6)
    assert len(v.data.polygons) == 2 * 6 + 2
    try:
        geom.tube(ctx, "bad", [(0, 0, 0)], 0.1)
        raise AssertionError("a one-point tube was made")
    except ValueError:
        pass


def test_panel_and_slot_panel_fit_uv():
    ctx = make_ctx("test")
    p = geom.panel(ctx, "sign", (2.0, 1.0), (0.0, -0.1, 3.0))
    assert len(p.data.polygons) == 1 and p.data.polygons[0].normal.y < -0.99
    uv = _uvs(p)
    assert uv.min() == 0.0 and uv.max() == 1.0
    s = layout.SIGN_SLOTS["blade_n_01"]
    sp = geom.slot_panel(ctx, "banner", s, offset=0.05)
    n = sp.data.polygons[0].normal
    assert abs(n.x - s.normal[0]) < 1e-6 and abs(n.y - s.normal[1]) < 1e-6
    floor = geom.panel(ctx, "floor", (1.0, 1.0), (0.0, 0.0, 0.0), normal=(0.0, 0.0, 1.0), uv="box")
    assert floor.data.polygons[0].normal.z > 0.99


def test_mesh_object_materials_and_collection_target():
    col = bpy.data.collections.new("CPM_testcol")
    bpy.context.scene.collection.children.link(col)
    m1, m2 = materials.plain("test.m1", "steel"), materials.plain("test.m2", "rust")
    o = geom.mesh_object(col, "test.tri2", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [(0, 1, 2), (0, 2, 3)],
                         materials=[m1, m2], face_materials=[0, 1], uv=None)
    assert o.name == "test.tri2" and o.users_collection[0] == col
    assert [p.material_index for p in o.data.polygons] == [0, 1]
    o2 = geom.mesh_object(col, "test.q", [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], [(0, 1, 2, 3)], uv="fit")
    assert _uvs(o2).max() == 1.0
    geom.box_uv(o2, texel_px=(64, 64))
    geom.fit_uv(o2)
    geom.set_flat(o2.data)
    assert _flat(o2)
