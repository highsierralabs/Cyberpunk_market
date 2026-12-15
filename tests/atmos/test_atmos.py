"""atmos (T08): the world, the fog, the rain, the steam and the look, built into a fresh scene.

Each test builds the module with `cpm.atmos.build` into the emptied scene (the runner wipes it
before every test) and reads the result as the scene checks would, plus what the checks do not
read: the rain hidden under the awnings and near the camera, the cards facing the camera, the
lights kept off the rain and the fog, periodicity over the loop.
"""
import math

import bpy
import numpy as np

from cpm import atmos
from cpm.atmos import params, rain, steam
from cpm.core import anim, layout, render, scene as cscene

MODULE_NAMES = ("atmos.",)


def _build():
    ctx = cscene.make_ctx("atmos")
    atmos.build(ctx)
    return ctx


def _obj(name):
    return bpy.data.objects["atmos." + name]


def _quads(obj, frame):
    """(centres (n, 3), extents (n,), normals (n, 3)) of an object's evaluated quads at a frame."""
    sc = bpy.context.scene
    sc.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        lv = np.empty(len(me.loops), np.int64)
        me.loops.foreach_get("vertex_index", lv)
        ls = np.empty(len(me.polygons), np.int64)
        me.polygons.foreach_get("loop_start", ls)
        tot = np.empty(len(me.polygons), np.int64)
        me.polygons.foreach_get("loop_total", tot)
    finally:
        ev.to_mesh_clear()
    assert (tot == 4).all()
    idx = lv[ls[:, None] + np.arange(4)[None, :]]
    q = co[idx]                                       # (n, 4, 3), object space
    mw = np.array(obj.matrix_world)
    q = q @ mw[:3, :3].T + mw[:3, 3]
    c = q.mean(axis=1)
    ext = np.linalg.norm(q[:, 2] - q[:, 0], axis=1)
    nrm = np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0])
    ln = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.where(ln > 1e-12, nrm / np.maximum(ln, 1e-12), 0.0)
    return c, ext, nrm


def _camera(loc, target):
    cam = render.camera_from_view("atmos.test_cam", layout.View(loc, target, 30.0))
    bpy.context.scene.camera = cam
    return cam


def test_names_collection_world_and_look():
    ctx = _build()
    sc = bpy.context.scene
    objs = ctx.objects()
    assert objs, "atmos built nothing"
    for o in objs:
        assert o.name.startswith("atmos."), o.name
        assert [c.name for c in o.users_collection] == ["CPM_atmos"], (o.name, [c.name for c in o.users_collection])
    for pool in ("materials", "images", "node_groups", "worlds"):
        for d in getattr(bpy.data, pool):
            if pool == "images" and d.type in {"RENDER_RESULT", "COMPOSITING"}:
                continue
            assert cscene.prefix_of(d.name) in ("atmos", "core"), (pool, d.name)
    assert sc.world.name == "atmos.world"
    assert sc.world.cycles_visibility.scatter is False, "the sky must not light the fog"
    assert sc.compositing_node_group is not None and sc.compositing_node_group.name == "atmos.look"
    assert sc.render.use_compositing
    types = {n.bl_idname for n in sc.compositing_node_group.nodes}
    for t in ("CompositorNodeRLayers", "CompositorNodeGlare", "CompositorNodeHueSat", "CompositorNodeImageCoordinates",
              "NodeGroupOutput"):
        assert t in types, t
    glare = sc.compositing_node_group.nodes["atmos_bloom"]
    assert glare.inputs["Type"].default_value == "Bloom"
    assert sc.view_settings.view_transform == "AgX"
    assert sc.cycles.transparent_max_bounces >= 32


def test_fog_volumes_dense_enough():
    _build()
    fogs = [o for o in bpy.data.objects if o.get("cpm_fog")]
    assert {o.name for o in fogs} == {"atmos.haze", "atmos.ground_fog"}
    for o in fogs:
        m = o.material_slots[0].material
        out = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
        assert out.inputs["Volume"].is_linked and not out.inputs["Surface"].is_linked
        pv = next(n for n in m.node_tree.nodes if n.type == "PRINCIPLED_VOLUME")
        d = pv.inputs["Density"]
        if d.is_linked:
            src = d.links[0].from_node
            assert src.type == "MATH" and src.operation == "MULTIPLY"
            v = [float(i.default_value) for i in list(src.inputs)[:2] if not i.is_linked][0]
        else:
            v = float(d.default_value)
        assert v >= 0.005, (o.name, v)
    # the haze holds every place a camera goes: the street end, the alley, the club's front
    hb = params.HAZE_BOX
    for p in [s.location for s in layout.STILLS.values()] + [v.location for v in layout.MODULE_VIEWS.values()
                                                             if not v.ortho]:
        assert hb.contains(p), p
    # the ground fog drifts, periodically
    m = _obj("ground_fog").material_slots[0].material
    drift = m.node_tree.nodes["atmos_drift"].outputs[0]
    assert anim.is_periodic(drift, "default_value")


def test_rain_moves_over_the_whole_film_and_repeats():
    _build()
    r = _obj("rain")
    assert r.get("cpm_rain") and not r.visible_shadow
    # the film's last frame is 1944: ten shots overlapping by nine dissolves, 9 * (192 - 24) + 432
    # (`anim.FILM_FRAMES`, 2160, counts the dissolves twice; review round 1, as finding 9 for the
    # gate's `rain-and-fog`): the rain must still fall over its last frames, 1937-1944
    end = 9 * (anim.FILM_SHOT - anim.FILM_DISSOLVE) + anim.FILM_CLOSE
    probes = {}
    for f in (1, 8, 289, 1081, 1088, 2000, end - 7, end):
        c, ext, _ = _quads(r, f)
        probes[f] = c
    n = len(probes[1])
    assert n > 20000, n
    assert all(len(v) == n for v in probes.values())
    for f0, f1 in ((1, 8), (1081, 1088), (end - 7, end), (1, 2000)):
        assert float(np.abs(probes[f0] - probes[f1]).mean()) > 0.5, (f0, f1)
    assert float(np.abs(probes[1] - probes[289]).max()) < 1e-4, "the rain does not repeat after the loop"
    # it falls at RAIN_SPEED: a streak's centre drops 7 frames' worth unless it wrapped
    dz = probes[1][:, 2] - probes[8][:, 2]
    fall = params.RAIN_SPEED * 7 / anim.FPS
    assert abs(float(np.median(dz)) - fall) < 0.05, (float(np.median(dz)), fall)


def test_rain_covers_the_alley_and_the_street():
    _build()
    me = _obj("rain").data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    for b in (params.RAIN_ALLEY, params.RAIN_STREET):
        inside = (co[:, 0] >= b.x0) & (co[:, 0] <= b.x1) & (co[:, 1] >= b.y0) & (co[:, 1] <= b.y1)
        vol = b.size[0] * b.size[1] * b.size[2]
        assert inside.sum() >= 0.95 * params.RAIN_DENSITY * vol, (b, inside.sum())
    # no empty stretch along the alley: every 4 m of it holds rain below 3 m
    low = co[(co[:, 2] < 3.0) & (np.abs(co[:, 1]) < layout.ALLEY_Y)]
    for x in range(-16, 96, 4):
        assert ((low[:, 0] >= x) & (low[:, 0] < x + 4)).sum() > 60, x
    assert co[:, 0].min() < layout.STREET_END.far_face_x + 0.5 and co[:, 0].max() > layout.ALLEY_X1 - 0.5


def test_rain_hidden_under_awnings_and_near_the_camera():
    _build()
    cam = _camera((20.0, 0.3, 1.6), (30.0, -1.0, 1.6))
    bpy.context.scene.frame_set(37)
    c, ext, nrm = _quads(_obj("rain"), 37)
    live = ext > 1e-6
    assert live.mean() > 0.8, live.mean()
    # under an awning (shrunk by 0.3 m along X for the wind's slant), below its top: nothing
    under = np.zeros(len(c), bool)
    for s in layout.STALL_SLOTS.values():
        a = s.awning
        under |= ((c[:, 0] > a.x0 + 0.3) & (c[:, 0] < a.x1 - 0.3) & (c[:, 1] > a.y0) & (c[:, 1] < a.y1)
                  & (c[:, 2] < a.z1 - 0.05))
    assert under.sum() > 200, under.sum()
    assert not live[under].any(), "%d streaks fall under awnings" % live[under].sum()
    # outside the awnings, in the aisle low down: rain
    aisle = (np.abs(c[:, 1]) < 2.0) & (c[:, 2] < 2.0) & (c[:, 0] > 0) & (c[:, 0] < 89)
    assert live[aisle].mean() > 0.95
    # near the camera: nothing; a little further: rain, each streak facing the camera
    cp = np.array(cam.location)
    d = np.linalg.norm(c - cp, axis=1)
    assert not live[d < params.RAIN_NEAR - 0.05].any()
    ring = live & (d > 2.0) & (d < 6.0)
    assert ring.sum() > 20, ring.sum()
    to = cp[None, :] - c[ring]
    to[:, 2] = 0.0
    to /= np.linalg.norm(to, axis=1, keepdims=True)
    face = np.abs((nrm[ring] * to).sum(axis=1))
    assert float(np.median(face)) > 0.98, float(np.median(face))


def test_rain_lit_by_neither_moon_nor_fill():
    _build()
    unlit = bpy.data.collections[atmos.sky.UNLIT]
    assert [ch.name for ch in unlit.children] == ["CPM_atmos"] and len(unlit.objects) == 0
    assert unlit.collection_children[0].light_linking.link_state == "EXCLUDE"
    lights = [o for o in bpy.data.objects if o.type == "LIGHT"]
    assert {o.get("cpm_module_light") for o in lights} == {"sky", "fill"}
    for o in lights:
        assert o.light_linking.receiver_collection == unlit, o.name
        assert o.visible_volume_scatter is False, o.name


def test_steam_one_per_cooktop_over_it_rising_and_moving():
    _build()
    found = {}
    for o in bpy.data.objects:
        if "cpm_steam" in o.keys():
            found.setdefault(o["cpm_steam"], []).append(o)
    assert set(found) == set(layout.COOKTOPS), set(layout.COOKTOPS) ^ set(found)
    from cpm.core.geom import world_bounds
    for name, c in layout.COOKTOPS.items():
        objs = found[name]
        assert len(objs) == 1, name
        o = objs[0]
        assert max(abs(a - b) for a, b in zip(o.location, c.steam_origin)) < 1e-4, name
        bpy.context.view_layer.update()
        lo, hi = world_bounds(o)                          # the base mesh, as a fresh file reads it
        assert lo.x - 0.6 <= c.x <= hi.x + 0.6 and lo.y - 0.6 <= c.y <= hi.y + 0.6, name
        assert hi.z >= c.z + 0.5, (name, hi.z)
    sample = [found[k][0] for k in list(layout.COOKTOPS)[::5]]
    for o in sample:
        c = layout.COOKTOPS[o["cpm_steam"]]
        a, _, _ = _quads(o, 1)
        b, _, _ = _quads(o, 13)
        z, _, _ = _quads(o, 289)
        assert float(np.abs(a - b).mean()) > 0.02, o.name
        assert float(np.abs(a - z).max()) < 1e-4, o.name
        # over a loop the puffs pass near the cooktop and rise well above it
        cs = np.concatenate([_quads(o, f)[0] for f in range(1, 97, 8)])
        assert np.hypot(cs[:, 0] - c.x, cs[:, 1] - c.y).min() < 0.6
        assert cs[:, 2].max() > c.z + 1.5, (o.name, cs[:, 2].max())


def test_steam_spills_toward_the_aisle_and_faces_the_camera():
    _build()
    name, c = next((k, v) for k, v in layout.COOKTOPS.items() if v.kind == "steamer")
    st = layout.STALL_SLOTS[c.stall]
    cam = _camera((c.x + 3.0, -st.sign * 0.5, 1.6), (c.x, c.y, 1.8))
    o = _obj("steam." + name)
    cs, ext, nrm = _quads(o, 50)
    hi = cs[:, 2] > st.awning_z + 0.3
    assert hi.any()
    # above the awning the puffs stand out over the aisle, past the awning's front edge
    assert (np.abs(cs[hi, 1]) < layout.AISLE_Y - layout.AWNING_OVERHANG + 0.15).all(), cs[hi, 1]
    to = np.array(cam.location)[None, :] - cs
    to[:, 2] = 0.0
    to /= np.linalg.norm(to, axis=1, keepdims=True)
    assert float(np.median(np.abs((nrm * to).sum(axis=1)))) > 0.98


def test_drips_under_every_awning_land_on_the_floor():
    _build()
    me = _obj("drips").data
    attr = me.attributes["atmos_c"]
    c = np.empty(len(me.vertices) * 3)
    attr.data.foreach_get("vector", c)
    c = c.reshape(-1, 3)
    for s in layout.STALL_SLOTS.values():
        (x0, y, z), (x1, _, _) = s.awning_edge
        n = ((c[:, 0] >= x0) & (c[:, 0] <= x1) & (np.abs(c[:, 1] - y) < 0.05)).sum()
        assert n >= 8 * 2, (s.name, n)                   # 8 vertices a drop, two drops at least
    # a drop's stretched tip reaches the floor on its last falling frame, not through it
    tf, acc = rain.drip_fall(2.6 - 0.03)
    assert 15 <= tf <= 22 and abs(acc - params.G) / params.G < 0.1, (tf, acc)
    half = rain.DRIP_LEN / 2
    ts = (tf - 1) / float(anim.FPS)
    tip = 2.6 - 0.03 - half - half * (1 + rain.DRIP_STRETCH * ts) - 0.5 * acc * ts * ts
    assert abs(tip - layout.FLOOR_Z) < 1e-6, tip
    assert max(params.DRIP_PERIODS) <= anim.LOOP_FRAMES and all(anim.divides(p) for p in params.DRIP_PERIODS)


def _drops():
    """Per awning drop of `atmos.drips` (8 vertices each), from the base mesh: (hanging centre
    atmos_c (n, 3), phase, period, fall frames)."""
    me = _obj("drips").data
    nv = len(me.vertices)
    c = np.empty(nv * 3)
    me.attributes["atmos_c"].data.foreach_get("vector", c)
    out = [c.reshape(-1, 8, 3)[:, 0]]
    for name in ("atmos_ph", "atmos_per", "atmos_tf"):
        a = np.empty(nv)
        me.attributes[name].data.foreach_get("value", a)
        out.append(a.reshape(-1, 8)[:, 0])
    return tuple(out)


def _drops_at(frame):
    """(centres (n, 3), fades (n, 8)) of the evaluated drops at a frame: each drop's 8 vertices
    averaged, and their stored atmos_fade."""
    bpy.context.view_layer.update()
    bpy.context.scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = _obj("drips").evaluated_get(dg)
    me = ev.to_mesh()
    try:
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        fa = np.empty(len(me.vertices))
        me.attributes["atmos_fade"].data.foreach_get("value", fa)
    finally:
        ev.to_mesh_clear()
    return co.reshape(-1, 8, 3).mean(axis=1), fa.reshape(-1, 8)


def _frame_at(tau, ph, per):
    """The loop frame at which a drop of phase ph and period per is tau frames into its period
    (`gn.loop_time`: tau = floored_mod(frame - 1 + ph, per))."""
    return int(round(anim.FRAME_START + (tau - ph) % per))


def test_drips_fade_where_the_drop_is_not_where_it_hangs():
    """Review round 1, finding 6: a drop's nearness fade (`params.DRIP_FADE_NEAR`) is measured at
    the drop, where it has fallen to, not at its hanging point. A drop falls about 2.6 m, less
    than 4.0 - 1.6 m, so only a camera on its line of fall, here under the floor, has it hanging
    more than 4 m away and falling to within 1.6 m."""
    _build()
    c, ph, per, tf = _drops()
    i = int(np.argmax(c[:, 2]))                       # under one of the highest awnings: the longest fall
    hang = _frame_at(per[i] - tf[i], ph[i], per[i])   # the frame it lets go, still hanging
    low = _frame_at(per[i] - 1, ph[i], per[i])        # its last falling frame, the tip on the floor
    # hangs far, falls near: faded out where it is near
    cam = _camera((c[i, 0], c[i, 1], -1.35), (c[i, 0], c[i, 1] + 1.0, 0.0))
    cp = np.array(cam.location)
    pos, fade = _drops_at(hang)
    assert np.linalg.norm(pos[i] - cp) > 4.0, np.linalg.norm(pos[i] - cp)
    pos, fade = _drops_at(low)
    assert np.linalg.norm(pos[i] - cp) < 1.6, np.linalg.norm(pos[i] - cp)
    assert fade[i].max() < 1e-6, "falling within %.2f m of the camera, the drop keeps fade %.3f" % (
        np.linalg.norm(pos[i] - cp), fade[i].max())
    # hangs near, falls away: faded out where it hangs, seen where it has fallen to
    cam.location = (c[i, 0] + 0.8, c[i, 1], c[i, 2])
    cp = np.array(cam.location)
    pos, fade = _drops_at(hang)
    assert np.linalg.norm(pos[i] - cp) < 1.6 and fade[i].max() < 1e-6, (np.linalg.norm(pos[i] - cp), fade[i].max())
    pos, fade = _drops_at(low)
    assert np.linalg.norm(pos[i] - cp) > 2.5, np.linalg.norm(pos[i] - cp)
    assert fade[i].min() > 0.1, "fallen %.2f m from the camera, the drop keeps fade %.3f" % (
        np.linalg.norm(pos[i] - cp), fade[i].min())


def test_no_driver_every_animation_periodic_pixels_closest():
    _build()
    for label, idb in [("node group " + g.name, g) for g in bpy.data.node_groups] + \
                      [("material " + m.name, m.node_tree) for m in bpy.data.materials if m.node_tree] + \
                      [("object " + o.name, o) for o in bpy.data.objects]:
        assert anim.drivers(idb) == [], label
        for fc in anim.fcurves(idb):
            assert any(m.type == "CYCLES" for m in fc.modifiers), (label, fc.data_path)
            assert all(abs(fc.evaluate(f) - fc.evaluate(f + anim.LOOP_FRAMES)) < 1e-6 for f in (1, 77, 200)), label
    for m in bpy.data.materials:
        for n in m.node_tree.nodes if m.node_tree else []:
            if n.type == "TEX_IMAGE":
                assert n.interpolation == "Closest", (m.name, n.name)
                assert max(n.image.size) <= 256
    for period in [p for s in steam.STYLE.values() for p in (s[1],)] + list(params.SPLASH_PERIODS):
        assert anim.divides(period), period
    assert anim.divides(anim.LOOP_FRAMES) and params.RAIN_WRAPS == int(params.RAIN_WRAPS)


def test_faces_flat_and_saved_file_small():
    _build()
    for o in bpy.data.objects:
        if o.type == "MESH":
            assert not any(p.use_smooth for p in o.data.polygons), o.name
    dg = bpy.context.evaluated_depsgraph_get()
    ev = _obj("rain").evaluated_get(dg)
    me = ev.to_mesh()
    try:
        assert not any(p.use_smooth for p in me.polygons)
    finally:
        ev.to_mesh_clear()
    # the rain is stored as points (one a streak): the quads are made each frame
    assert len(_obj("rain").data.polygons) == 0 and len(_obj("rain").data.vertices) > 20000
