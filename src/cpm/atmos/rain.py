"""Rain, splashes and drips, all moved by Geometry Nodes from the Scene Time frame, all
exactly periodic over the loop (`gn.loop_time`), so they fall through the film's whole timeline.

- `atmos.rain` (tagged `cpm_rain`): thin streak quads over the whole alley and the cross
  street (`params.RAIN_ALLEY`, `params.RAIN_STREET`). Each streak's centre falls
  `floored_mod(cz - Z0 - s, H) + Z0` with s = frame-in-loop * RAIN_WRAPS * H / LOOP_FRAMES,
  slanted a little along +X. Each streak turns about its fall line to face the active camera
  (so it is never seen edge-on, whichever way a still looks), and is hidden under the stalls'
  awnings (its point attribute `atmos_floor`, the awning's top over it, computed from the
  layout) and within `params.RAIN_NEAR` of the active camera.
- `atmos.splashes` (tagged `cpm_instancer`): small crowns on the open floor of the alley and
  the street that open and vanish, each on its own period and phase.
- `atmos.drips` (tagged `cpm_instancer`): drops that swell under every stall's awning edge
  (`Stall.awning_edge`), fall under gravity and stretch, and splash on the floor below
  (`atmos.drip_splashes`), timed to land.
"""
import math

import bpy
import numpy as np

from cpm.core import anim, layout, palette
from cpm.core.scene import tag

from . import gn, params

RAIN_COLOR = "#b4c4e6"
RAIN_FRONT = "#2a3040"
"""What a streak gives back to a light on the camera's side (diffuse): dark. A pale diffuse
streak (the first rain) is lit by every lamp in the street and reads as a curtain."""
RAIN_BACK = "#c8d4f0"
"""What a streak passes on from a light behind it (translucent): pale. Rain glows where it
crosses a light, which is how it is seen at night."""
RAIN_EMISSION = 0.012
RAIN_ALPHA = 0.5
RAIN_FADE_ATTR = "atmos_rfade"
"""T11: each streak's opacity factor (0..1) by its distance from the active camera, stored by
the rain's GN group (`params.RAIN_FADE_NEAR`, `RAIN_FADE_FAR`) and read by its material."""
SPLASH_EMISSION = 0.15
DRIP_EMISSION = 0.25
DRIP_LEN, DRIP_W = 0.055, 0.016
"""A hanging drop's length and width (m)."""
DRIP_STRETCH = 7.0
"""A falling drop is (1 + DRIP_STRETCH * t) times its length after t seconds of fall."""
CROWN_SPIKES = 7


# ----------------------------------------------------------------------------- materials


def _attr_node(nt, name):
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_type = "GEOMETRY"
    a.attribute_name = name
    return a


def water_material(name, color=RAIN_COLOR, emission=0.1, alpha=0.45, fade_attr=None):
    """Water streaks and splashes: a glossy, half-transparent pale surface with a faint glow of
    its own, so a drop reads against the dark and flashes where a light catches it. fade_attr:
    a point attribute (0..1) that scales its opacity (splashes, drips)."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    L = nt.links
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.name = "cpm_bsdf"
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    b.inputs["Base Color"].default_value = palette.rgba(color)
    b.inputs["Roughness"].default_value = 0.18
    b.inputs["IOR"].default_value = 1.33
    b.inputs["Emission Color"].default_value = palette.rgba(color)
    b.inputs["Emission Strength"].default_value = emission
    if fade_attr is None:
        b.inputs["Alpha"].default_value = alpha
    else:
        a = _attr_node(nt, fade_attr)
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.use_clamp = True
        mul.inputs[1].default_value = alpha
        L.new(a.outputs["Fac"], mul.inputs[0])
        L.new(mul.outputs[0], b.inputs["Alpha"])
    L.new(b.outputs[0], out.inputs["Surface"])
    m.diffuse_color = palette.rgba(color, 0.4)
    return m


def rain_material(name):
    """The streaks: Transparent mixed by RAIN_ALPHA with (a dark diffuse + a pale translucent +
    a faint gloss + a faint glow). Backlit, a streak glows; front-lit, it stays dim."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    L = nt.links
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dif.inputs["Color"].default_value = palette.rgba(RAIN_FRONT)
    trl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    trl.inputs["Color"].default_value = palette.rgba(RAIN_BACK)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.2
    gl.inputs["Color"].default_value = (0.08, 0.08, 0.09, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = palette.rgba(RAIN_COLOR)
    em.inputs["Strength"].default_value = RAIN_EMISSION
    a1 = nt.nodes.new("ShaderNodeAddShader")
    L.new(dif.outputs[0], a1.inputs[0])
    L.new(trl.outputs[0], a1.inputs[1])
    a2 = nt.nodes.new("ShaderNodeAddShader")
    L.new(a1.outputs[0], a2.inputs[0])
    L.new(gl.outputs[0], a2.inputs[1])
    a3 = nt.nodes.new("ShaderNodeAddShader")
    L.new(a2.outputs[0], a3.inputs[0])
    L.new(em.outputs[0], a3.inputs[1])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = RAIN_ALPHA
    # T11: the opacity scaled by the streak's distance fade (RAIN_FADE_ATTR, from the GN group)
    fa = _attr_node(nt, RAIN_FADE_ATTR)
    op = nt.nodes.new("ShaderNodeMath")
    op.operation = "MULTIPLY"
    op.use_clamp = True
    op.inputs[1].default_value = RAIN_ALPHA
    L.new(fa.outputs["Fac"], op.inputs[0])
    L.new(op.outputs[0], mix.inputs[0])
    L.new(tr.outputs[0], mix.inputs[1])
    L.new(a3.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])
    m.diffuse_color = palette.rgba(RAIN_COLOR, 0.4)
    return m


# ----------------------------------------------------------------------------- rain


def rain_centres(rng):
    """(n, 3) streak centres: uniform in the alley's and the street's columns at RAIN_DENSITY."""
    out = []
    for b in (params.RAIN_ALLEY, params.RAIN_STREET):
        sx, sy, sz = b.size
        n = int(round(params.RAIN_DENSITY * sx * sy * sz))
        out.append(np.stack([rng.uniform(b.x0, b.x1, n), rng.uniform(b.y0, b.y1, n), rng.uniform(b.z0, b.z1, n)], 1))
    return np.concatenate(out)


def shelter_floor(c):
    """(n,) the height below which each streak is hidden: the top of the awning over it (where
    it falls past awning height), else below the column's foot."""
    awz = 2.6
    x = c[:, 0] + params.RAIN_WIND * (c[:, 2] - awz)
    y = c[:, 1]
    floor = np.full(len(c), params.RAIN_Z0 - 1.0)
    for s in layout.STALL_SLOTS.values():
        a = s.awning
        inside = (x >= a.x0) & (x <= a.x1) & (y >= a.y0) & (y <= a.y1)
        floor = np.where(inside, np.maximum(floor, a.z1), floor)
    return floor


def _streak_points(rng):
    """(points (n, 3), attrs): one vertex per streak at its centre, carrying its length
    `atmos_len`, width `atmos_wid` and shelter height `atmos_floor`. The quads are made by the
    GN group every frame, so the saved file holds only the points (about 1 MB, not 20)."""
    c = rain_centres(rng)
    n = len(c)
    attrs = {"atmos_len": rng.uniform(*params.RAIN_LEN, n),
             "atmos_wid": params.RAIN_WIDTH * rng.uniform(0.75, 1.3, n),
             "atmos_floor": shelter_floor(c)}
    return c, attrs


def _rain_graph(ctx, material):
    """Each streak's centre c (its point) falls to zn = floored_mod(cz - Z0 - s, H) + Z0 and
    drifts RAIN_WIND x (cz - zn) along X. A unit quad is instanced on it, its length along the
    fall line and its width along the horizontal that faces the active camera, then realized.
    Below its `atmos_floor` or within RAIN_NEAR of the camera a streak is scaled to nothing
    (invisible; the point count never changes).

    Fields are evaluated where they are used: what the instancing needs (the visibility, the
    facing) is stored on the points before they move (`atmos_keep`, `atmos_right`), or the
    instancer would read the moved positions and make the streak fall twice."""
    g = gn.Graph(ctx.name("rain_fall"))
    geo, out = g.io()
    shift = params.RAIN_WRAPS * params.RAIN_H / anim.LOOP_FRAMES
    p = gn.loop_time(g)                                   # 0 .. 287, whole frames
    s = g.math("MULTIPLY", p, shift)
    cx, cy, cz = g.sep(g.position())
    u = g.math("SUBTRACT", g.math("SUBTRACT", cz, params.RAIN_Z0), s)
    zn = g.math("ADD", g.math("FLOORED_MODULO", u, params.RAIN_H), params.RAIN_Z0)
    xn = g.math("ADD", cx, g.math("MULTIPLY", g.math("SUBTRACT", cz, zn), params.RAIN_WIND))
    cn = g.xyz(xn, cy, zn)
    cam = g.camera_location()
    sheltered = g.math("LESS_THAN", zn, g.attr("atmos_floor"))
    dist = g.vmath("DISTANCE", cn, cam)
    near = g.math("LESS_THAN", dist, params.RAIN_NEAR)
    keep = g.math("SUBTRACT", 1.0, g.math("MAXIMUM", sheltered, near))
    geo = g.store(geo, "atmos_keep", keep)
    # T11: the streak's opacity by its distance from the camera (the material reads it)
    n0, n1 = params.RAIN_FADE_NEAR
    f0, f1 = params.RAIN_FADE_FAR
    fade = g.math("MULTIPLY", g.map_range(dist, n0, n1, 0.0, 1.0, interp="SMOOTHSTEP"),
                  g.map_range(dist, f0, f1, 1.0, params.RAIN_FAR_KEEP, interp="SMOOTHSTEP"))
    geo = g.store(geo, RAIN_FADE_ATTR, fade)
    geo = g.store(geo, "atmos_right", g.facing_right(cn, cam), dtype="FLOAT_VECTOR")
    pts = g.set_position(geo, position=cn)
    w = params.RAIN_WIND
    d = (w / math.hypot(w, 1.0), 0.0, -1.0 / math.hypot(w, 1.0))
    rot = g.new("FunctionNodeAxesToRotation", primary_axis="Y", secondary_axis="X")
    g.feed(rot.inputs["Primary Axis"], d)
    g.feed(rot.inputs["Secondary Axis"], g.attr("atmos_right", "FLOAT_VECTOR"))
    k = g.attr("atmos_keep")
    scale = g.xyz(g.math("MULTIPLY", g.attr("atmos_wid"), k), g.math("MULTIPLY", g.attr("atmos_len"), k), 1.0)
    quad = g.new("GeometryNodeMeshGrid")
    quad.inputs["Size X"].default_value = 1.0
    quad.inputs["Size Y"].default_value = 1.0
    quad.inputs["Vertices X"].default_value = 2
    quad.inputs["Vertices Y"].default_value = 2
    inst = g.new("GeometryNodeInstanceOnPoints")
    g.links.new(pts, inst.inputs["Points"])
    g.links.new(quad.outputs["Mesh"], inst.inputs["Instance"])
    g.links.new(rot.outputs["Rotation"], inst.inputs["Rotation"])
    g.links.new(scale, inst.inputs["Scale"])
    real = g.new("GeometryNodeRealizeInstances")
    g.links.new(inst.outputs["Instances"], real.inputs["Geometry"])
    flat = g.new("GeometryNodeSetShadeSmooth")
    flat.inputs["Shade Smooth"].default_value = False
    g.links.new(real.outputs["Geometry"], flat.inputs["Mesh"])
    setm = g.new("GeometryNodeSetMaterial")
    setm.inputs["Material"].default_value = material
    g.links.new(flat.outputs["Mesh"], setm.inputs["Geometry"])
    g.links.new(setm.outputs["Geometry"], out.inputs[0])
    return g.ng


def build_rain(ctx):
    rng = np.random.default_rng(ctx.child_rng("rain").randrange(1 << 30))
    pts, attrs = _streak_points(rng)
    mat = rain_material(ctx.name("rain"))
    o = params.scatter_mesh(ctx, "rain", pts, np.zeros((0, 4), np.int32), attrs, mat)
    gn.modifier(o, _rain_graph(ctx, mat), "rain_fall")
    o.visible_shadow = False
    tag(o, "cpm_rain", True)
    return o


# ----------------------------------------------------------------------------- splashes


def _crowns(rng, centres, size):
    """A crown of CROWN_SPIKES thin spikes (triangles) at each centre, splayed outward:
    (verts, faces, centre per vert). Seven low spikes read as a splash's crown (the
    neighbour's lesson: four tall ones read as V marks)."""
    n = len(centres)
    k = CROWN_SPIKES
    step = 2 * math.pi / k
    ang = rng.uniform(0, step, n)[:, None] + np.arange(k)[None, :] * step
    r = size * rng.uniform(0.7, 1.3, (n, 1)) * np.ones((1, k))
    h = size * 0.85 * rng.uniform(0.7, 1.3, (n, 1)) * np.ones((1, k))
    w = size * 0.18
    c = np.repeat(centres[:, None, :], k, axis=1)
    cs, sn = np.cos(ang), np.sin(ang)
    tip = c + np.stack([cs * r, sn * r, h], axis=2)
    b0 = c + np.stack([-sn * w, cs * w, np.zeros_like(r)], axis=2)
    b1 = c + np.stack([sn * w, -cs * w, np.zeros_like(r)], axis=2)
    v = np.stack([b0, b1, tip], axis=2).reshape(-1, 3)
    faces = np.arange(len(v)).reshape(-1, 3)
    cv = np.repeat(centres, k * 3, axis=0)
    return v, faces, cv


def open_floor_points(rng):
    """(n, 3) splash centres on open floor (not under an awning): the alley's aisle, the gaps
    between stalls, the club's forecourt, and the cross street (road and sidewalks)."""
    se = layout.STREET_END
    rects = [(layout.ALLEY_X0, layout.FORECOURT.x0, -(layout.AISLE_Y - layout.AWNING_OVERHANG) + 0.05,
              (layout.AISLE_Y - layout.AWNING_OVERHANG) - 0.05, 0.0),
             (layout.FORECOURT.x0, layout.ALLEY_X1 - 0.3, -layout.ALLEY_Y + 0.1, layout.ALLEY_Y - 0.1, 0.0),
             (se.road.x0, se.road.x1, -16.0, 16.0, se.road_z),
             (se.near_sidewalk.x0, se.near_sidewalk.x1, -16.0, 16.0, se.sidewalk_z),
             (se.far_sidewalk.x0, se.far_sidewalk.x1, -16.0, 16.0, se.sidewalk_z)]
    for side in layout.SIDES:
        y0, y1 = layout.band_y(side, 0.1, layout.STALL_DEPTH)
        for a, b in layout.band_gaps(side, 0.6):
            rects.append((a + 0.15, b - 0.15, y0, y1, 0.0))
    pts = []
    for x0, x1, y0, y1, z in rects:
        n = int(round(params.SPLASH_DENSITY * (x1 - x0) * (y1 - y0)))
        if n <= 0:
            continue
        pts.append(np.stack([rng.uniform(x0, x1, n), rng.uniform(y0, y1, n), np.full(n, z + 0.004)], 1))
    return np.concatenate(pts)


def _pulse_graph(ctx, name, kind):
    """Splashes ('splash': grow fast, fade, vanish) and drips ('drip': hang and swell, then
    fall, stretching). Reads point attributes atmos_c (centre), atmos_ph (phase, frames),
    atmos_per (period, frames), and for drips atmos_tf (fall frames: the drop lets go at
    per - tf) and atmos_g (its acceleration, m/s^2, from `drip_fall`). Stores atmos_fade."""
    g = gn.Graph(ctx.name(name))
    geo, out = g.io()
    c = g.attr("atmos_c", "FLOAT_VECTOR")
    tau = gn.loop_time(g, g.attr("atmos_ph"), g.attr("atmos_per"))   # whole frames
    rel = g.vmath("SUBTRACT", g.position(), c)
    if kind == "splash":
        t = g.math("DIVIDE", tau, g.attr("atmos_per"))
        grow = g.map_range(t, 0.0, 0.18, 0.25, 1.0)
        alive = g.math("LESS_THAN", t, 0.42)
        scale = g.math("MULTIPLY", grow, alive)
        fade = g.math("MULTIPLY", alive, g.map_range(t, 0.08, 0.42, 1.0, 0.0))
        off = g.vmath("SCALE", rel, scale=g.math("SUBTRACT", scale, 1.0))
    else:
        per, tf = g.attr("atmos_per"), g.attr("atmos_tf")
        start = g.math("SUBTRACT", per, tf)                 # the frame it lets go
        fall = g.math("MAXIMUM", g.math("SUBTRACT", tau, start), 0.0)
        ts = g.math("DIVIDE", fall, float(anim.FPS))         # seconds falling
        dz = g.math("MULTIPLY", g.math("MULTIPLY", ts, ts), g.math("MULTIPLY", g.attr("atmos_g"), -0.5))
        swell = g.map_range(tau, 0.0, start, 0.35, 1.0)      # hangs and grows
        stretch = g.math("MULTIPLY_ADD", ts, DRIP_STRETCH, 1.0)
        rx, ry, rz = g.sep(rel)
        loc = g.xyz(g.math("MULTIPLY", rx, swell), g.math("MULTIPLY", ry, swell),
                    g.math("MULTIPLY", g.math("MULTIPLY", rz, swell), stretch))
        off = g.vmath("ADD", g.vmath("SUBTRACT", loc, rel), g.xyz(0.0, 0.0, dz))
        fade = g.map_range(tau, 0.0, 6.0, 0.3, 1.0)
        # T11: a drop near the active camera fades out (a camera under an awning's edge saw
        # the falling, stretched drops as solid white blades: noodle_bar, screens, grill_smoke).
        # Review round 1, finding 6: measured at the drop, its hanging centre lowered by its
        # fall dz (where the centre is moved to), not at the hanging centre atmos_c
        d0, d1 = params.DRIP_FADE_NEAR
        cam_d = g.vmath("DISTANCE", g.vmath("ADD", c, g.xyz(0.0, 0.0, dz)), g.camera_location())
        fade = g.math("MULTIPLY", fade, g.map_range(cam_d, d0, d1, 0.0, 1.0, interp="SMOOTHSTEP"))
    geo = g.set_position(geo, offset=off)
    geo = g.store(geo, "atmos_fade", fade)
    g.links.new(geo, out.inputs[0])
    return g.ng


def build_splashes(ctx):
    rng = np.random.default_rng(ctx.child_rng("splashes").randrange(1 << 30))
    centres = open_floor_points(rng)
    n = len(centres)
    v, f, cv = _crowns(rng, centres, 0.036)
    per, ph = params.periods(rng, n, params.SPLASH_PERIODS)
    k = len(v) // n
    mat = water_material(ctx.name("splash"), emission=SPLASH_EMISSION, alpha=0.8, fade_attr="atmos_fade")
    o = params.scatter_mesh(ctx, "splashes", v, f, {"atmos_c": cv, "atmos_ph": np.repeat(ph, k),
                                                     "atmos_per": np.repeat(per, k)}, mat)
    gn.modifier(o, _pulse_graph(ctx, "splash_pulse", "splash"), "splash_pulse")
    o.visible_shadow = False
    tag(o, "cpm_instancer", True)
    return o


# ----------------------------------------------------------------------------- drips


def drip_points(rng):
    """Where the awnings drip: along every stall's `awning_edge` at irregular spacing; returns
    (n, 3) hanging points, just under the edge."""
    pts = []
    for s in layout.STALL_SLOTS.values():
        (x0, y, z), (x1, _, _) = s.awning_edge
        x = x0 + rng.uniform(0.05, 0.2)
        while x < x1 - 0.05:
            pts.append((x, y - s.sign * 0.012, z - 0.03))
            x += rng.uniform(*params.DRIP_SPACING)
    return np.array(pts)


def drip_fall(top_z, ground_z=layout.FLOOR_Z, length=DRIP_LEN):
    """(tf, acc) for a drop hanging from top_z: it falls on tf - 1 frames (the whole frames
    nearest its fall time under params.G), and acc (m/s^2, within a few per cent of G) puts its
    stretched tip exactly on ground_z on the last of them, so it reaches the floor the frame
    before its splash starts."""
    half = length / 2
    cz = top_z - half
    # tip after t seconds: cz - half * (1 + DRIP_STRETCH * t) - G t^2 / 2 = ground_z
    a, b, c = 0.5 * params.G, half * DRIP_STRETCH, half - (cz - ground_z)
    t_g = (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)
    n = max(1, int(round(t_g * anim.FPS)))
    ts = n / float(anim.FPS)
    acc = 2.0 * (cz - half * (1.0 + DRIP_STRETCH * ts) - ground_z) / (ts * ts)
    return n + 1, acc


def build_drips(ctx):
    rng = np.random.default_rng(ctx.child_rng("drips").randrange(1 << 30))
    pts = drip_points(rng)
    n = len(pts)
    tf = np.empty(n)
    acc = np.empty(n)
    for i, p in enumerate(pts):
        tf[i], acc[i] = drip_fall(p[2])
    per, ph = params.periods(rng, n, params.DRIP_PERIODS)
    # a drop: a thin diamond (one quad), hanging under its point, facing the aisle (its
    # plane across Y would be edge-on from the aisle; across X it is seen from up and down
    # the alley as well, as a sliver: both are drawn, crossed)
    Ld, W = DRIP_LEN, DRIP_W
    c = pts - np.array([0.0, 0.0, Ld / 2])
    v = np.empty((n, 8, 3))
    for j, (ax, ay) in enumerate(((1.0, 0.0), (0.0, 1.0))):
        o = j * 4
        v[:, o + 0] = c + [0, 0, Ld / 2]
        v[:, o + 1] = c + [ax * W / 2, ay * W / 2, -Ld / 6]
        v[:, o + 2] = c + [0, 0, -Ld / 2]
        v[:, o + 3] = c + [-ax * W / 2, -ay * W / 2, -Ld / 6]
    faces = np.arange(8 * n).reshape(2 * n, 4)
    mat = water_material(ctx.name("drip"), emission=DRIP_EMISSION, alpha=0.85, fade_attr="atmos_fade")
    attrs = {"atmos_c": np.repeat(c, 8, axis=0), "atmos_ph": np.repeat(ph, 8), "atmos_per": np.repeat(per, 8),
             "atmos_tf": np.repeat(tf, 8), "atmos_g": np.repeat(acc, 8)}
    o = params.scatter_mesh(ctx, "drips", v.reshape(-1, 3), faces, attrs, mat)
    gn.modifier(o, _pulse_graph(ctx, "drip_fall", "drip"), "drip_fall")
    o.visible_shadow = False
    tag(o, "cpm_instancer", True)
    # their splashes, landing when they do (t = 0 of the splash is the drop's landing)
    ground = np.stack([pts[:, 0], pts[:, 1], np.full(n, layout.FLOOR_Z + 0.004)], axis=1)
    sv, sf, scv = _crowns(rng, ground, 0.05)
    k = len(sv) // n
    smat = water_material(ctx.name("splash"), emission=SPLASH_EMISSION, alpha=0.8, fade_attr="atmos_fade")
    s = params.scatter_mesh(ctx, "drip_splashes", sv, sf, {"atmos_c": scv, "atmos_ph": np.repeat(ph, k),
                                                           "atmos_per": np.repeat(per, k)}, smat)
    gn.modifier(s, bpy.data.node_groups[ctx.name("splash_pulse")], "splash_pulse")
    s.visible_shadow = False
    tag(s, "cpm_instancer", True)
    return o, s


def build(ctx):
    rain = build_rain(ctx)
    splashes = build_splashes(ctx)
    drips, drip_splashes = build_drips(ctx)
    return rain, splashes, drips, drip_splashes
