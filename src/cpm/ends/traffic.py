"""ends.traffic: low-poly vehicles passing both ways on the cross street's two lanes
(`STREET_END.lanes`), with headlights, tail lights and a spot light each that lights the wet
road ahead.

Each vehicle is one object (tagged cpm_vehicle=<lane>) built facing +X and turned to its lane's
direction. Its y is keyed over the loop (`core.anim.LOOP_FRAMES`) with a Cycles modifier: it
drives the lane from one end (y -60 or 60, out of every view) to the other in `travel` of the
loop, LINEAR, then waits at the far end until its next pass; so it repeats exactly every 288
frames and carries on through the film's 2,160. Passes are spread so a vehicle crosses the
mouth (y = 0) at least every 2.5 s, the two lanes interleaved.

Invented: the bus line (7 HARBOR LOOP), its noodle advertisement, the van's HOTPOT GO, the
number plates. TAXI is the ordinary word.
"""
import math

from cpm.core import anim, layout

from . import kit, tex
from . import mats as _mats

SE = layout.STREET_END
LOOP = anim.LOOP_FRAMES

FLEET = (
    # lane index, kind, colour, crossing frame (at y = 0), share of the loop spent driving
    (0, "sedan", "#7a1f2a", 6, 0.82),
    (0, "taxi", "#d8b020", 64, 0.80),
    (0, "bus", "#1f6a5a", 122, 0.95),
    (0, "van", "#c8c4b8", 151, 0.90),
    (0, "hatch", "#2d4a6e", 180, 0.86),
    (0, "sedan", "#18181e", 238, 0.78),
    (1, "bike", "#141418", 93, 0.62),
    (1, "hatch", "#3a6a3a", 151, 0.84),
)
"""Eight vehicles: cars, a taxi, a bus and a van on the lane by the alley's mouth
(`toward_north`, x -5.5), a motorbike and a small car on the far lane (`toward_south`, x -9.9).

T11: the far lane runs 2.7 m in front of the `mouth` still's camera on the far sidewalk, and
each of its five vehicles (a van, three cars, a taxi) filled the frame as it passed. It now
carries only the motorbike and the hatchback, which cross the camera's line at scene frames
about 85 and 140, outside the mouth shot's frames (scene 180 to 287 and 0 to 83 with its
SCENE_OFFSET of 179). The van and the bus, the two big ones, pass the mouth at scene frames
about 129 and 157, also outside them; the cars and the taxi of the near lane, 7 m from that
camera, pass inside them. A vehicle crosses the mouth (y = 0) at least every 58 frames, both
lanes together. No two vehicles of a lane come within 10 m of each other while in view."""

HEADLIGHT = "#fff0d8"
TAIL = "#ff1a20"


def build(ctx):
    """Every vehicle of FLEET, keyed. Returns the vehicle objects."""
    out = []
    for i, (lane_i, kind, col, cross, travel) in enumerate(FLEET):
        lane = SE.lanes[lane_i]
        obj, length = _BUILDERS[kind](ctx, "vehicle_%02d_%s" % (i + 1, kind), col, i)
        kit.tag(obj, "cpm_vehicle", lane.name)
        kit.tag(obj, "cpm_prop", "vehicle")
        obj.rotation_euler = (0.0, 0.0, layout.yaw(90.0 if lane.direction > 0 else -90.0, 0.0))
        obj.location = (lane.x, 0.0, lane.z)
        drive(obj, lane, cross, travel)
        _lights(ctx, obj, kind, length, i)
        out.append(obj)
    return out


# ----------------------------------------------------------------------------- motion


def path_keys(lane, cross, travel):
    """The keys of a vehicle's y over one loop: [(frame, y, interpolation)] from frame 1 to
    frame 1 + LOOP, the last equal to the first. It crosses y = 0 at loop frame 1 + cross and
    drives the lane's length in round(travel * LOOP) frames, then waits at the far end."""
    T = int(round(travel * LOOP))
    if not 0 < T < LOOP:
        raise ValueError("travel must leave at least one frame of waiting")
    if lane.direction > 0:
        y_start, y_end = lane.y0, lane.y1
    else:
        y_start, y_end = lane.y1, lane.y0
    t0 = (cross - T / 2.0) % LOOP   # loop offset (frames after frame 1) at which a pass starts

    def pos(f):
        s = ((f - 1) - t0) % LOOP
        if s < T:
            return y_start + (y_end - y_start) * s / T, True
        return y_end, False

    keys = {}
    for k in (-1, 0, 1):
        s0 = 1 + t0 + k * LOOP
        e0 = s0 + T
        if 1 <= s0 <= 1 + LOOP:
            keys[round(s0, 4)] = (y_start, "LINEAR")
        if 1 <= e0 <= 1 + LOOP:
            keys[round(e0, 4)] = (y_end, "CONSTANT")
    y1, moving = pos(1)
    keys[1.0] = (y1, "LINEAR" if moving else "CONSTANT")
    keys[float(1 + LOOP)] = (y1, "LINEAR" if moving else "CONSTANT")
    return sorted((f, v, ip) for f, (v, ip) in keys.items())


def drive(obj, lane, cross, travel):
    """Key obj.location.y along its lane (see `path_keys`), with a Cycles modifier."""
    keys = path_keys(lane, cross, travel)
    f0, v0, ip0 = keys[0]
    obj.location[1] = v0
    obj.keyframe_insert("location", index=1, frame=f0)
    fc = anim.fcurve(obj, "location", 1)
    for f, v, ip in keys[1:]:
        fc.keyframe_points.insert(f, v, options={"FAST"})
    for kp, (f, v, ip) in zip(fc.keyframe_points, keys):
        kp.interpolation = ip
    if not any(m.type == "CYCLES" for m in fc.modifiers):
        fc.modifiers.new("CYCLES")
    fc.update()
    act = obj.animation_data.action
    if act is not None:
        act.name = obj.name + ".anim"
    obj.location[1] = v0
    return fc


# ----------------------------------------------------------------------------- vehicles


def _common(M):
    return {
        "glass": M.surf("car_glass", tex.car_glass, roughness=0.08, metallic=0.2),
        "tyre": M.flat("tyre", "#0a0a0c", 0.8),
        "rim": M.metal("rim", "#6a6c72", 0.3),
        "trim": M.flat("car_trim", "#101012", 0.5),
        "chrome": M.metal("chrome", "#a8aab0", 0.15),
        "head": M.lamp("headlight", HEADLIGHT, 10.0),
        "tail": M.lamp("taillight", TAIL, 5.0),
        "amber": M.keyed_lamp("indicator", "#ffa020", [1.0, 0.0], hold=8, strength=3.0),
    }


def _plate(M, seed):
    text = "%s%02d" % ("KXRTNW"[seed % 6] + "LMPVZ"[seed % 5], (seed * 37) % 100)
    return M.surf("plate_%d" % seed, lambda: tex.plate(text), roughness=0.4)


def _wheels(m, C, xs, half_w, r, w=0.22):
    for x in xs:
        for s in (-1, 1):
            m.wheel((x, s * (half_w - w / 2 + 0.02), r), r, w, C["tyre"])
            m.wheel((x, s * (half_w + 0.01), r), r * 0.55, 0.02, C["rim"], sides=6)


def car(ctx, name, col, seed, kind="sedan"):
    """A sedan, a hatchback or a taxi: a body profile at full width, a glass cabin a little
    narrower with a painted roof and pillars, wheels, lamps, plates and mirrors."""
    M = _mats.get(ctx)
    C = _common(M)
    paint = M.paint("paint_%s" % col[1:], col, seed=600 + seed)
    m = kit.Mesh()
    W = 1.78
    if kind == "hatch":
        L = 3.9
        body = [(-1.95, 0.3), (1.95, 0.3), (2.0, 0.6), (1.35, 0.82), (0.45, 0.9), (-1.9, 0.94), (-2.0, 0.6)]
        cab = [(-1.88, 0.9), (0.55, 0.88), (-0.2, 1.45), (-1.6, 1.42)]
        roof = (-1.62, -0.18)
    else:
        L = 4.5
        body = [(-2.25, 0.3), (2.2, 0.3), (2.27, 0.6), (1.5, 0.82), (0.55, 0.88), (-1.7, 0.92), (-2.22, 0.88),
                (-2.3, 0.6)]
        cab = [(-1.72, 0.9), (0.65, 0.88), (-0.1, 1.4), (-1.1, 1.4)]
        roof = (-1.12, -0.08)
    m.profile(body, -W / 2, W / 2, paint)
    cw = W - 0.2
    m.profile(cab, -cw / 2, cw / 2, C["glass"])
    m.box((roof[1] - roof[0] + 0.06, cw + 0.02, 0.05), ((roof[0] + roof[1]) / 2, 0.0, 1.43 if kind != "hatch" else 1.47),
          paint)
    # pillars between the windows
    bx = (cab[1][0] + cab[0][0]) / 2
    for s in (-1, 1):
        m.box((0.08, 0.02, 0.5), (bx, s * (cw / 2 + 0.005), 1.12), paint)
        m.box((0.6, 0.04, 0.05), ((cab[0][0] + cab[1][0]) / 2, s * (W / 2 + 0.005), 0.62), C["trim"])  # rub strip
        m.box((0.1, 0.16, 0.08), (cab[1][0] - 0.1, s * (W / 2 + 0.07), 0.98), paint)  # mirror
    fx = body[2][0] + 0.005
    rx = body[-1][0] - 0.005
    for s in (-1, 1):
        m.panel((0.34, 0.11), (fx, s * 0.6, 0.53), (1, 0, 0), C["head"])
        m.panel((0.08, 0.06), (fx, s * 0.82, 0.45), (1, 0, 0), C["amber"])
        m.panel((0.3, 0.12), (rx, s * 0.62, 0.7), (-1, 0, 0), C["tail"])
    m.panel((0.7, 0.14), (fx, 0.0, 0.46), (1, 0, 0), C["trim"])  # grille
    m.panel((0.34, 0.09), (fx + 0.002, 0.0, 0.34), (1, 0, 0), _plate(M, seed))
    m.panel((0.34, 0.09), (rx - 0.002, 0.0, 0.42), (-1, 0, 0), _plate(M, seed + 50))
    m.panel((0.9, 0.04), (rx, 0.0, 0.84), (-1, 0, 0), C["tail"])  # light bar across the boot
    _wheels(m, C, (1.3 if L > 4 else 1.2, -1.35 if L > 4 else -1.2), W / 2, 0.32)
    if kind == "taxi":
        sign = M.surf("taxi_sign", tex.taxi_sign, roughness=0.4, emit=tex.taxi_sign, strength=2.0)
        m.box((0.18, 0.5, 0.16), ((roof[0] + roof[1]) / 2, 0.0, 1.53), sign,
              uv_faces={3: kit.FIT, 5: kit.FIT, 2: kit.FIT, 4: kit.FIT})
    obj = m.emit(ctx, name, world_uv=False)
    return obj, L


def sedan(ctx, name, col, seed):
    return car(ctx, name, col, seed, "sedan")


def hatch(ctx, name, col, seed):
    return car(ctx, name, col, seed, "hatch")


def taxi(ctx, name, col, seed):
    return car(ctx, name, col, seed, "taxi")


def van(ctx, name, col, seed):
    """A delivery van: a tall box body with a sloped nose, glass windscreen, its invented
    company's livery on both sides."""
    M = _mats.get(ctx)
    C = _common(M)
    paint = M.paint("paint_%s" % col[1:], col, seed=600 + seed)
    side = M.surf("van_side", lambda: tex.van_side(610), roughness=0.4)
    m = kit.Mesh()
    W, L = 1.95, 5.0
    body = [(-2.5, 0.3), (2.45, 0.3), (2.5, 0.75), (2.05, 1.1), (1.55, 2.05), (-2.5, 2.1)]
    m.profile(body, -W / 2, W / 2, paint)
    for s in (-1, 1):
        m.panel((3.6, 1.45), (-0.6, s * (W / 2 + 0.006), 1.25), (0, s, 0), side)
        m.panel((0.6, 0.55), (1.35, s * (W / 2 + 0.006), 1.45), (0, s, 0), C["glass"])
    # the windscreen on the slope from (2.05, 1.1) to (1.55, 2.05)
    a, b = (2.07, 1.12), (1.57, 2.03)
    m.quad([(a[0], -W / 2 + 0.1, a[1]), (a[0], W / 2 - 0.1, a[1]), (b[0], W / 2 - 0.1, b[1]),
            (b[0], -W / 2 + 0.1, b[1])], C["glass"])
    fx, rx = 2.505, -2.505
    for s in (-1, 1):
        m.panel((0.3, 0.16), (fx, s * 0.68, 0.62), (1, 0, 0), C["head"])
        m.panel((0.18, 0.3), (rx, s * 0.82, 0.9), (-1, 0, 0), C["tail"])
    m.panel((0.34, 0.09), (fx + 0.002, 0.0, 0.42), (1, 0, 0), _plate(M, seed))
    m.panel((0.34, 0.09), (rx - 0.002, 0.0, 0.5), (-1, 0, 0), _plate(M, seed + 50))
    m.panel((0.04, 1.6), (rx, 0.0, 1.2), (-1, 0, 0), C["trim"])  # rear doors' seam
    _wheels(m, C, (1.6, -1.6), W / 2, 0.34)
    return m.emit(ctx, name, world_uv=False), L


def bus(ctx, name, col, seed):
    """A night bus: an 11 m box with a lit window band full of passengers, a noodle advert,
    an orange LED destination board, a big windscreen."""
    M = _mats.get(ctx)
    C = _common(M)
    paint = M.paint("paint_%s" % col[1:], col, seed=600 + seed)
    side = M.surf("bus_side", lambda: tex.bus_side(620)[0], roughness=0.35,
                  emit=lambda: tex.bus_side(620)[1], strength=1.2)
    led = M.glow("bus_led", tex.bus_sign, strength=3.0)
    m = kit.Mesh()
    W, L, H = 2.5, 11.0, 3.15
    m.box((L, W, H - 0.35), (0.0, 0.0, 0.35 + (H - 0.35) / 2), paint)
    m.box((L - 0.4, W - 0.1, 0.12), (0.0, 0.0, H + 0.06), C["trim"])  # roof units
    m.box((1.4, 1.0, 0.3), (-2.5, 0.0, H + 0.2), C["trim"])
    for s in (-1, 1):
        m.panel((L - 0.4, 2.75), (0.0, s * (W / 2 + 0.006), 0.35 + 2.75 / 2), (0, s, 0), side)
    m.panel((W - 0.2, 1.5), (L / 2 + 0.006, 0.0, 1.95), (1, 0, 0), C["glass"])
    m.panel((1.6, 0.22), (L / 2 + 0.008, 0.0, 2.9), (1, 0, 0), led)
    m.panel((W - 0.3, 0.9), (-L / 2 - 0.006, 0.0, 2.2), (-1, 0, 0), C["glass"])
    for s in (-1, 1):
        m.panel((0.3, 0.16), (L / 2 + 0.006, s * 0.95, 0.65), (1, 0, 0), C["head"])
        m.panel((0.2, 0.45), (-L / 2 - 0.006, s * 1.0, 0.95), (-1, 0, 0), C["tail"])
    m.panel((0.4, 0.1), (L / 2 + 0.008, 0.0, 0.45), (1, 0, 0), _plate(M, seed))
    _wheels(m, C, (3.6, -3.4), W / 2, 0.5, w=0.3)
    return m.emit(ctx, name, world_uv=False), L


def bike(ctx, name, col, seed):
    """A motorbike with its rider hunched in a rain jacket and a helmet with a lit visor
    stripe."""
    M = _mats.get(ctx)
    C = _common(M)
    paint = M.paint("paint_%s" % col[1:], col, seed=600 + seed)
    jacket = M.flat("rider_jacket", "#2a2a34", 0.4)
    helmet = M.flat("rider_helmet", "#d61aff", 0.2)
    visor = M.lamp("rider_visor", "#19f6ff", 2.0)
    m = kit.Mesh()
    m.wheel((0.75, 0.0, 0.32), 0.32, 0.14, C["tyre"])
    m.wheel((-0.7, 0.0, 0.32), 0.32, 0.16, C["tyre"])
    m.profile([(-0.6, 0.45), (0.55, 0.45), (0.7, 0.85), (0.25, 0.95), (-0.35, 0.85), (-0.75, 0.75)], -0.17, 0.17,
              paint)
    m.tube([(0.75, 0.0, 0.32), (0.55, 0.0, 1.0)], 0.035, C["chrome"], sides=4)
    m.box((0.06, 0.7, 0.04), (0.52, 0.0, 1.02), C["chrome"])
    # the rider
    m.box((0.5, 0.4, 0.55), (-0.1, 0.0, 1.2), jacket, rot=(0.0, math.radians(25), 0.0))
    m.box((0.34, 0.15, 0.5), (-0.25, 0.2, 0.75), jacket)
    m.box((0.34, 0.15, 0.5), (-0.25, -0.2, 0.75), jacket)
    m.tube([(0.0, 0.2, 1.35), (0.45, 0.32, 1.05)], 0.06, jacket, sides=4)
    m.tube([(0.0, -0.2, 1.35), (0.45, -0.32, 1.05)], 0.06, jacket, sides=4)
    m.prism(0.15, 0.3, (0.12, 0.0, 1.45), helmet, sides=6)
    m.panel((0.18, 0.05), (0.27, 0.0, 1.62), (1, 0, 0), visor)
    m.panel((0.16, 0.12), (0.72, 0.0, 0.86), (1, 0, 0), C["head"])
    m.panel((0.14, 0.07), (-0.76, 0.0, 0.8), (-1, 0, 0), C["tail"])
    return m.emit(ctx, name, world_uv=False), 1.9


_BUILDERS = {"sedan": sedan, "hatch": hatch, "taxi": taxi, "van": van, "bus": bus, "bike": bike}


def _lights(ctx, veh, kind, length, i):
    """A spot light ahead of the vehicle on the road (its beam shows in the rain) and a red
    glow behind it, both riding on it (their places in its frame)."""
    power = {"bus": 700.0, "bike": 300.0, "van": 550.0}.get(kind, 500.0)
    z = 0.95 if kind == "bike" else 0.6
    lo = kit.light(ctx, "vehicle_%02d_beam" % (i + 1), "SPOT", (length / 2 + 0.15, 0.0, z), power, (1.0, 0.9, 0.75),
                   "vehicle", parent=veh, spot=(62.0, 0.65), size=0.08)
    lo.rotation_euler = (0.0, math.radians(-82.0), 0.0)
    kit.light(ctx, "vehicle_%02d_tail" % (i + 1), "POINT", (-length / 2 - 0.25, 0.0, 0.7), 12.0, (1.0, 0.08, 0.06),
              "vehicle", parent=veh, size=0.1, volume=False)
