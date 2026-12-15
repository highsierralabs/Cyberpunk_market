"""cpm.parts: the parts stalls build into CPM_parts with bins full of instanced parts, every
stall's work box clear for the merchant, pixel textures, low-poly meshes, animated screens.
"""
import bpy
from mathutils import Vector

from cpm.core import anim, layout, materials, pixel, scene as cscene
from cpm.core.geom import world_bounds
from cpm.core.scene import make_ctx

import cpm.parts as parts
from cpm.parts import kinds, screens, tex

BINS_MIN = 2
PARTS_PER_BIN_MIN = 6


def _build():
    out = parts.build(make_ctx("parts"))
    bpy.context.view_layer.update()
    return out


def _instance_points():
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for i in dg.object_instances:
        if i.is_instance and i.parent is not None and "cpm_part" in i.parent.original.keys():
            pts.append(tuple(i.matrix_world.translation))
    return pts


def test_textures_small_and_sheets_divide_the_loop():
    for name in ("chip", "qfp", "cpu", "cap", "ram", "gpu", "coil", "plug", "drive", "fan", "psu", "lcd", "ictube",
                 "handheld", "crate", "tray", "junk", "drawers", "steel", "plywood", "mat_top", "corrugated",
                 "pegboard", "metal_case", "tags"):
        c = getattr(tex, name)()
        assert c.w <= pixel.MAX_SIZE and c.h <= pixel.MAX_SIZE, name
    for name, fn in screens.SHEETS:
        sheet, hold = fn()
        assert anim.LOOP_FRAMES % (sheet.frames * hold) == 0, name
        assert sheet.canvas.w <= pixel.SHEET_MAX[0] and sheet.canvas.h <= pixel.SHEET_MAX[1], name
    assert len(kinds.KINDS) >= 12


def test_build_bins_hold_parts_and_work_boxes_stay_clear():
    out = _build()
    col = bpy.data.collections["CPM_parts"]
    objs = list(col.all_objects)
    assert out["stalls"] == 17 and out["parts"] > 5000, out
    # every object in CPM_parts only, named parts.
    for o in objs:
        assert o.name.startswith("parts."), o.name
        assert [c.name for c in o.users_collection] == ["CPM_parts"], o.name
    for pool in (bpy.data.materials, bpy.data.images, bpy.data.node_groups):
        for d in pool:
            if getattr(d, "type", "") in {"RENDER_RESULT", "COMPOSITING"}:
                continue
            assert d.name.startswith(("parts.", "core.")), d.name
    pts = _instance_points()
    assert len(pts) == out["parts"], (len(pts), out["parts"])
    bodies, bins = {}, {}
    for o in objs:
        if "cpm_stall" in o.keys():
            bodies.setdefault(o["cpm_stall"], []).append(o)
        if "cpm_bin" in o.keys():
            bins.setdefault(o["cpm_bin"], []).append(o)
    for name, s in layout.stalls_of("parts").items():
        assert any(s.footprint.contains_xy(tuple(o.matrix_world.translation), 0.3) for o in bodies.get(name, [])), name
        full = 0
        for b in bins.get(name, []):
            lo, hi = world_bounds(b)
            assert s.footprint.contains_xy(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2), 0.3), b.name
            n = sum(1 for p in pts if lo.x - 0.02 <= p[0] <= hi.x + 0.02 and lo.y - 0.02 <= p[1] <= hi.y + 0.02
                    and lo.z - 0.02 <= p[2] <= hi.z + 0.3)
            full += n >= PARTS_PER_BIN_MIN
        assert full >= BINS_MIN, "%s: %d full bins" % (name, full)
        # the work box: no part, no mesh of ours (but the repair merchant's stool)
        w = s.work
        inner = layout.Box(w.x0 + 0.01, w.x1 - 0.01, w.y0 + 0.01, w.y1 - 0.01, w.z0 + 0.01, w.z1 - 0.01)
        bad = [p for p in pts if inner.contains(p)]
        assert not bad, "%s: %d parts in the work box, e.g. %s" % (name, len(bad), bad[0])
        for o in objs:
            if o.type != "MESH" or o.hide_render or "cpm_instancer" in o.keys() or "stool" in o.name:
                continue
            lo, hi = world_bounds(o)
            ob = layout.Box(lo.x, hi.x, lo.y, hi.y, lo.z, hi.z)
            assert not ob.overlaps(inner, 0.0), "%s intrudes on %s's work box" % (o.name, name)


def test_build_low_poly_pixels_screens_lights():
    _build()
    objs = list(bpy.data.collections["CPM_parts"].all_objects)
    dg = bpy.context.evaluated_depsgraph_get()
    total = 0
    for o in objs:
        if o.type != "MESH":
            continue
        assert not any(p.use_smooth for p in o.data.polygons), o.name
        assert not any(m.type in {"SUBSURF", "MULTIRES"} for m in o.modifiers), o.name
        if "cpm_instancer" in o.keys():
            assert o.get("cpm_part") in kinds.KINDS and len(o.data.polygons) == 0, o.name
            continue
        n = len(o.evaluated_get(dg).data.polygons)
        assert n <= 3000, (o.name, n)
        total += n
    assert total < 200000, total
    for m in bpy.data.materials:
        for nd in m.node_tree.nodes if m.node_tree else []:
            if nd.type == "TEX_IMAGE":
                assert nd.interpolation == "Closest", m.name
                w, h = nd.image.size
                lim = pixel.SHEET_MAX if nd.image.get("cpm_sprite_sheet") else (pixel.MAX_SIZE, pixel.MAX_SIZE)
                assert w <= lim[0] and h <= lim[1], nd.image.name
    scr = [o for o in objs if o.get("cpm_screen")]
    assert len(scr) >= 60, len(scr)
    seen = set()
    for o in scr:
        m = o.data.materials[1]
        assert materials.is_emissive(m), m.name
        if m.name in seen:
            continue
        seen.add(m.name)
        sock = materials.frame_socket(m)
        vals = {round(anim.evaluate(sock, "default_value", f), 3) for f in range(1, 289, 6)}
        assert len(vals) > 1, m.name
        assert anim.is_periodic(sock, "default_value"), m.name
    lights = [o for o in objs if o.type == "LIGHT"]
    assert len(lights) >= 17 and all(o.get("cpm_module_light") == "stall" for o in lights)
    for a in layout.anchors_supported_by("parts").values():
        near = [o for o in objs if o.get("cpm_prop") == "stool"
                and (Vector(o.matrix_world.translation.xy) - Vector((a.x, a.y))).length < 0.05]
        assert near, "no stool under %s" % a.name
    assert all(o.hide_render for o in objs if o.name.startswith("parts.src."))
    assert not [o for o in objs if o.name.startswith("parts.src.") and any(k.startswith("cpm_") for k in o.keys())]
    _ = cscene
