"""alley, built: the module alone in a fresh scene. What the scene checks would read, and the
rules the plan promises, read back from the built objects themselves (their world bounds and
vertices), not from the plan.

- The floor carries the wet ground material (`materials.wet_ground`, cpm_wet): the
  wet-ground part of `rain-and-fog`, by the same rule, and covers the alley wall to wall.
- No prop (`cpm_prop`) whose bottom is below `plan.LOW_Z` comes within 0.5 m of a people
  anchor; no prop overlaps a stall's footprint (floor to awning); a table stays inside its
  own footprint's radius.
- Nothing overhead enters a sign or hologram slot (vertices against the slots' bounds).
- Names carry the prefix, everything is in CPM_alley, faces are flat and within 3,000 an
  object, image nodes sample Closest; the lanterns sway periodically over the loop.
"""
import bpy
import numpy as np

from cpm.alley import plan
from cpm.core import anim, layout as L, materials, pixel
from cpm.core import scene as cscene

_BUILT = {}


def _build():
    import cpm.alley
    ctx = cscene.make_ctx("alley")
    cpm.alley.build(ctx)
    bpy.context.view_layer.update()
    return ctx


def _world_verts(o):
    me = o.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    mw = np.array(o.matrix_world)
    return co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]


def _box(o):
    v = _world_verts(o)
    lo, hi = v.min(axis=0), v.max(axis=0)
    return L.Box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])


def _mats(o):
    return [s.material for s in o.material_slots if s.material]


def test_floor_is_wet_and_covers_the_alley():
    ctx = _build()
    objs = ctx.objects()
    wet = [o for o in objs if any(m.get("cpm_wet") for m in _mats(o))]
    assert wet, "no wet ground material in the alley (rain-and-fog's wet-ground part)"
    floor = bpy.data.objects.get("alley.floor")
    assert floor is not None and floor in wet
    b = _box(floor)
    assert b.x0 <= L.ALLEY_X0 + 1e-6 and b.x1 >= L.ALLEY_X1 - 1e-6, (b.x0, b.x1)
    assert b.y0 <= -L.ALLEY_Y + 1e-6 and b.y1 >= L.ALLEY_Y - 1e-6, (b.y0, b.y1)
    assert abs(b.z1 - L.FLOOR_Z) < 1e-6
    for m in _mats(floor):
        assert m.get("cpm_wet"), m.name
        nt = m.node_tree
        pn = nt.nodes.get("cpm_puddles")
        assert pn is not None and pn.inputs["Vector"].is_linked, "the puddle mask is read by world position"
        val = nt.nodes.get("alley_ripple_frame")
        assert val is not None and anim.is_periodic(val.outputs[0], "default_value"), "rain rings loop"


def test_props_clear_of_stalls_and_people():
    ctx = _build()
    props = [o for o in ctx.objects() if "cpm_prop" in o.keys()]
    assert len(props) >= 300, len(props)
    bad = []
    tables = 0
    for o in props:
        b = _box(o)
        if o["cpm_prop"] == "table":
            tables += 1
            t = min(L.STANDING_TABLES.values(), key=lambda t: (t.x - b.center[0]) ** 2 + (t.y - b.center[1]) ** 2)
            v = _world_verts(o)
            r = np.hypot(v[:, 0] - t.x, v[:, 1] - t.y).max()
            if r > t.radius + 1e-6:
                bad.append("%s reaches %.3f m from its table's centre > %.2f" % (o.name, r, t.radius))
            continue
        for k, s in L.STALL_SLOTS.items():
            if b.overlaps(s.footprint):
                bad.append("%s in stall %s" % (o.name, k))
        if b.z0 < plan.LOW_Z:
            for k, a in L.PEOPLE_ANCHORS.items():
                d = plan.dist_xy_to_box((a.x, a.y), b)
                if d < plan.ANCHOR_R:
                    bad.append("%s %.2f m from %s" % (o.name, d, k))
    assert tables == 5, tables
    assert not bad, "%d: %s" % (len(bad), "; ".join(bad[:8]))


def test_overhead_clear_of_slots():
    ctx = _build()
    boxes = plan.slot_boxes(0.05)
    bad = []
    n = 0
    for o in ctx.objects():
        if o.type != "MESH" or "cpm_prop" not in o.keys():
            continue
        b = _box(o)
        if b.z0 < plan.LOW_Z:
            continue
        n += 1
        v = _world_verts(o)
        for k, sb in boxes.items():
            inside = ((v[:, 0] >= sb.x0) & (v[:, 0] <= sb.x1) & (v[:, 1] >= sb.y0) & (v[:, 1] <= sb.y1)
                      & (v[:, 2] >= sb.z0) & (v[:, 2] <= sb.z1))
            if inside.any():
                bad.append("%s in %s" % (o.name, k))
    assert n >= 100, n
    assert not bad, "; ".join(bad[:8])


def test_conventions():
    ctx = _build()
    objs = ctx.objects()
    issues = []
    for o in objs:
        if not o.name.startswith("alley."):
            issues.append("name " + o.name)
        if o.users_collection[0] != ctx.collection or len(o.users_collection) != 1:
            issues.append("collection " + o.name)
        if o.type == "MESH":
            if any(p.use_smooth for p in o.data.polygons):
                issues.append("smooth " + o.name)
            if len(o.data.polygons) > 3000:
                issues.append("faces %s %d" % (o.name, len(o.data.polygons)))
            for m in _mats(o):
                if not m.name.startswith("alley."):
                    issues.append("material %s on %s" % (m.name, o.name))
        if o.type == "LIGHT" and "cpm_module_light" not in o.keys():
            issues.append("untagged light " + o.name)
    for m in bpy.data.materials:
        if m.node_tree is None:
            continue
        for nd in m.node_tree.nodes:
            if nd.type == "TEX_IMAGE":
                if nd.interpolation != pixel.INTERPOLATION:
                    issues.append("%s %s samples %s" % (m.name, nd.name, nd.interpolation))
                w, h = nd.image.size
                lim = pixel.SHEET_MAX if nd.image.get("cpm_sprite_sheet") else (pixel.MAX_SIZE, pixel.MAX_SIZE)
                if w > lim[0] or h > lim[1]:
                    issues.append("image %s %dx%d" % (nd.image.name, w, h))
    for im in bpy.data.images:
        if im.type == "IMAGE" and not im.name.startswith("alley."):
            issues.append("image name " + im.name)
    lights = [o for o in objs if o.type == "LIGHT"]
    assert 4 <= len(lights) <= 30, len(lights)
    assert not issues, "; ".join(issues[:10])


def test_lanterns_sway_on_the_loop():
    ctx = _build()
    lanterns = [o for o in ctx.objects() if o.get("cpm_prop") == "lantern"]
    assert len(lanterns) >= 40, len(lanterns)
    moving = 0
    for o in lanterns:
        assert anim.is_periodic(o, "rotation_euler", 0), o.name
        fc = anim.curve_for(o, "rotation_euler", 0)
        vals = [fc.evaluate(f) for f in (1, 37, 73, 109)]
        if max(vals) - min(vals) > 1e-3:
            moving += 1
    assert moving >= 0.9 * len(lanterns), (moving, len(lanterns))
    flick = bpy.data.materials.get("alley.bulb_flicker")
    assert flick is not None and anim.is_periodic(materials.emission_socket(flick), "default_value")
