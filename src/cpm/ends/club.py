"""ends.club: the nightclub VELVET OHM closing the alley (`layout.CLUB_END`): its front wall to
wall across the alley at x = 96 with the building behind it, the doorway on the alley's axis
with a glowing hall seen through it, light spilling out and pulsing to a slow beat, the door
light, a lounge window band above the sign, LED strips up the front's edges, two speaker
stacks by the door, a rope line with brass stanchions for the queue (the people are T07's), a
camera over the door, posters, a fire exit, and the roof's mast with a red light.

The beat: 1 s (24 frames, a kick) with a softer off-beat, 12 beats a loop; the spill's colour
turns from magenta to violet every 6 beats. Everything keyed over the loop (`core.anim`).
The sign itself is `neon.club_sign`. The acts on the posters are invented.
"""
import math

from cpm.core import anim, geom, layout, materials, palette

from . import kit, neon, tex
from . import mats as _mats

CE = layout.CLUB_END
FX = CE.front_x
WALL = 2.0
"""The front wall's thickness: the hall behind the door is that deep."""
BEAT = 24


def pulse(i):
    """The beat's brightness (0.25 .. 1) at loop frame offset i: a kick every BEAT frames that
    decays, a softer one halfway."""
    a = i % BEAT
    k = math.exp(-a / 4.5)
    h = 0.35 * math.exp(-(a - BEAT // 2) / 3.0) if a >= BEAT // 2 else 0.0
    return round(0.25 + 0.75 * min(1.0, k + h), 3)


def pulse_pattern(low=0.0, high=1.0):
    """The beat as a per-frame pattern over the loop, scaled to low .. high."""
    return [round(low + (high - low) * (pulse(i) - 0.25) / 0.75, 3) for i in range(anim.LOOP_FRAMES)]


def build(ctx):
    front(ctx)
    entrance(ctx)
    chase = chase_mats(ctx)
    neon.club_sign(ctx, chase)
    dressing(ctx)
    queue_line(ctx)
    roof(ctx)


def chase_mats(ctx):
    """The three materials of the sign's chasing bulbs: each lit one step in three, 4 frames a
    step."""
    M = _mats.get(ctx)
    out = []
    for k in range(3):
        vals = [0.06, 0.06, 0.06]
        vals[k] = 1.0
        out.append(M.keyed_lamp("chase_%d" % k, "#ffe2b8", vals, hold=4, strength=3.0))
    return out


# ----------------------------------------------------------------------------- the front


def front(ctx):
    """The front wall (cpm_club=front) round the doorway, the building behind, a parapet."""
    M = _mats.get(ctx)
    fac = M.surf("club_facade", tex.club_facade, roughness=0.45, metallic=0.2)
    trim = M.metal("club_trim", "#2a2a34", 0.3)
    b, e = CE.building, CE.entrance
    m = kit.Mesh()
    m.box_minmax((FX, b.y0, 0.0), (FX + WALL, e.y0, b.z1), fac)
    m.box_minmax((FX, e.y1, 0.0), (FX + WALL, b.y1, b.z1), fac)
    m.box_minmax((FX, e.y0, e.z1), (FX + WALL, e.y1, b.z1), fac)
    m.box_minmax((FX + WALL, b.y0, 0.0), (b.x1, b.y1, b.z1), fac)
    m.box_minmax((FX - 0.15, b.y0, b.z1), (FX + 0.4, b.y1, b.z1 + 0.8), trim)
    # floor bands
    for z in (7.4, 12.0, 17.0):
        m.box_minmax((FX - 0.12, b.y0, z), (FX, b.y1, z + 0.25), trim)
    o = m.emit(ctx, "club_front")
    kit.tag(o, "cpm_club", "front")
    return o


def entrance(ctx):
    """The doorway (cpm_club=entrance): a steel portal proud of the front with pulsing neon on
    its jambs and lintel, a short hall lined in dark velvet, both door leaves swung open, the
    glow of the club at the hall's end; the spill light pulsing out of it and the door light
    over it."""
    M = _mats.get(ctx)
    e = CE.entrance
    steel = M.metal("portal_steel", "#5c6470", 0.25)
    velvet = M.flat("velvet", "#3a0a2a", 0.85)
    floor = M.flat("hall_floor", "#0c0a10", 0.12)
    door = M.metal("door_leaf", "#1a1a22", 0.4)
    inside = M.glow("club_inside", lambda: tex.club_inside(0), strength=1.6)
    anim.write_pattern(materials.emission_socket(inside), "default_value", pulse_pattern(0.9, 2.2))
    m = kit.Mesh()
    x0 = e.x0
    for s in (-1, 1):
        yj = s * (e.y1 + 0.125)
        m.box_minmax((x0, yj - 0.125, 0.0), (FX, yj + 0.125, e.z1 + 0.25), steel)
        m.box_minmax((FX + 0.02, s * e.y1 - 0.02 if s > 0 else s * e.y1, 0.0),
                     (FX + WALL - 0.05, s * e.y1 + 0.02 if s < 0 else s * e.y1, e.z1), velvet)
        # a door leaf swung open against the hall's side
        m.box_minmax((FX + 0.1, s * (e.y1 - 0.08) - 0.03, 0.02), (FX + 1.35, s * (e.y1 - 0.08) + 0.03, e.z1 - 0.1), door)
    m.box_minmax((x0, e.y0 - 0.25, e.z1), (FX, e.y1 + 0.25, e.z1 + 0.25), steel)
    m.box_minmax((FX - 0.02, e.y0, 0.0), (FX + WALL, e.y1, 0.03), floor)
    m.box_minmax((FX - 0.02, e.y0, -0.01), (FX + 0.08, e.y1, 0.06), steel)  # threshold
    m.panel((e.y1 - e.y0, e.z1), (FX + WALL - 0.05, 0.0, e.z1 / 2), (-1, 0, 0), inside)
    o = m.emit(ctx, "club_entrance")
    kit.tag(o, "cpm_club", "entrance")
    # pulsing neon round the portal
    pink = M.pattern_lamp("portal_pink", "neon_pink", [v * 3.0 for v in pulse_pattern(0.35, 1.0)])
    cyan = M.pattern_lamp("portal_cyan", "neon_cyan", [v * 3.0 for v in pulse_pattern(0.35, 1.0)])
    n = kit.Mesh()
    for s in (-1, 1):
        yy = s * (e.y1 + 0.27)
        n.tube([(x0 - 0.03, yy, 0.05), (x0 - 0.03, yy, e.z1 + 0.2)], 0.025, pink, sides=4)
    n.tube([(x0 - 0.03, e.y0 - 0.27, e.z1 + 0.32), (x0 - 0.03, e.y1 + 0.27, e.z1 + 0.32)], 0.025, cyan, sides=4)
    no = n.emit(ctx, "club_portal_neon")
    kit.tag(no, "cpm_neon", True)
    # the spill out of the door, on the beat, magenta then violet
    spill = kit.light(ctx, "club_spill", "AREA", (FX + 0.7, 0.0, 1.5), 400.0, palette.linear("#ff2ec4"), "door",
                      size=(2.3, 2.6))
    spill.rotation_euler = (0.0, math.radians(90.0), 0.0)  # its -Z out of the door, toward -X
    # T11: 900 -> 600 W at the beat's peak: the club still read as one wash of magenta
    anim.write_pattern(spill.data, "energy", [round(v * 600.0, 1) for v in pulse_pattern(0.2, 1.0)])
    magenta, violet = palette.linear("#ff2ec4"), palette.linear("#8a4aff")
    for k in range(3):
        anim.stepped(spill.data, "color", [magenta[k], violet[k]], hold=144, index=k)
    # the door light: a fixture on a bracket over the door and its spot on the threshold
    lamp = M.lamp("door_lamp", "#ffd8f0", 6.0)
    dx, dy, dz = CE.door_light
    f = kit.Mesh()
    f.box((0.3, 0.7, 0.14), (dx, dy, dz), steel)
    f.panel((0.24, 0.62), (dx, dy, dz - 0.072), (0, 0, -1), lamp)
    f.box((FX - dx, 0.06, 0.06), ((FX + dx) / 2, dy, dz + 0.04), steel)
    fo = f.emit(ctx, "door_light_fixture")
    kit.tag(fo, "cpm_prop", "door_light")
    dl = kit.light(ctx, "door_light", "SPOT", (dx, dy, dz - 0.1), 450.0, (1.0, 0.82, 0.92), "door",
                   spot=(110.0, 0.6), size=0.15)
    kit.aim(dl, (dx - 1.6, dy, 0.0))
    return o


# ----------------------------------------------------------------------------- dressing


def dressing(ctx):
    """The lounge window band over the sign, LED strips up the front's edges, the speakers,
    the camera over the door, posters, the fire exit, vents and pipes."""
    M = _mats.get(ctx)
    b = CE.building
    steel = M.metal("portal_steel", "#5c6470", 0.25)
    dark = M.flat("speaker_black", "#0e0e12", 0.6)
    # the lounge: a band of blinds lit from inside, swelling with the beat
    lounge = M.glow("lounge", lambda: _lounge_canvas(), strength=1.0)
    anim.write_pattern(materials.emission_socket(lounge), "default_value", pulse_pattern(0.6, 1.3))
    m = kit.Mesh()
    m.panel((7.6, 2.6), (FX - 0.02, 0.0, 9.6), (-1, 0, 0), lounge)
    for z in (8.25, 10.95):
        m.box_minmax((FX - 0.18, -3.9, z - 0.06), (FX, 3.9, z + 0.06), steel)
    for y in (-3.85, -1.9, 0.0, 1.9, 3.85):
        m.box_minmax((FX - 0.12, y - 0.05, 8.25), (FX, y + 0.05, 10.95), steel)
    # vents and an AC unit higher up, pipes down the corners
    vent = M.surf("vent", lambda: _vent_canvas(), roughness=0.5, metallic=0.5)
    for y in (-2.9, 2.9):
        m.box((0.2, 1.4, 1.0), (FX - 0.1, y, 14.5), vent, uv_faces={5: kit.FIT})
    m.box((0.6, 0.9, 0.6), (FX - 0.3, 1.2, 15.6), M.flat("ac_unit", "#8a8c92", 0.5))
    for y in (b.y0 + 0.18, b.y1 - 0.18):
        m.tube([(FX - 0.1, y, 0.0), (FX - 0.1, y, b.z1)], 0.07, steel, sides=4)
    # a fire exit to the north, its green sign
    m.box_minmax((FX - 0.06, 3.05, 0.0), (FX, 4.05, 2.3), M.metal("exit_door", "#2f4a3a", 0.4))
    exit_lamp = M.lamp("exit_green", "#39ff7a", 2.5)
    m.panel((0.5, 0.18), (FX - 0.03, 3.55, 2.5), (-1, 0, 0), exit_lamp)
    # posters pasted on the front, by the queue and by the bouncer
    for k, (y, z, title, sub, col) in enumerate(((-3.6, 1.55, "DJ HALO", "FRI 23", "#ff2ec4"),
                                                 (-2.9, 1.7, "CHROMA", "LIVE", "#2a6bff"),
                                                 (-2.3, 2.15, "OHM ALL", "NO FOTO", "#d61aff"),
                                                 (2.6, 1.6, "NITE RUN", "SAT", "#ff7a1a"))):
        pm = M.surf("poster_%d" % k, lambda s=4700 + k, t=title, u=sub, c=col: tex.poster(s, t, u, c), roughness=0.6)
        m.panel((0.6, 0.8), (FX - 0.01 - 0.002 * k, y, z), (-1, 0, 0), pm)
    o = m.emit(ctx, "club_dressing")
    kit.tag(o, "cpm_prop", "club_dressing")
    # LED strips up the front's edges, pulsing cyan
    strip = M.pattern_lamp("led_strip", "neon_cyan", [v * 2.5 for v in pulse_pattern(0.3, 1.0)])
    s = kit.Mesh()
    for y in (b.y0 + 0.4, b.y1 - 0.4):
        s.box((0.05, 0.06, 12.0), (FX - 0.04, y, 6.3), strip)
    s.box((0.05, 8.0, 0.06), (FX - 0.04, 0.0, 12.35), strip)
    so = s.emit(ctx, "club_led_strips")
    kit.tag(so, "cpm_neon", True)
    # the speakers by the door
    # T11: the ring dimmer (at 2.0 it read as a white octagon outline floating by the door, the
    # dark box unseen) and the box a shade lighter, so a speaker reads as a speaker
    ring = M.pattern_lamp("speaker_ring", "neon_magenta", [v * 0.8 for v in pulse_pattern(0.2, 1.0)])
    cone = M.flat("speaker_cone", "#2a2a32", 0.4)
    dark = M.flat("speaker_box", "#24242c", 0.55)
    for k, (x, y, _) in enumerate(CE.speakers):
        sp = kit.Mesh()
        cx = x + 0.1
        sp.box((0.5, 0.5, 0.6), (cx, y, 0.3), dark)
        sp.box((0.45, 0.46, 0.8), (cx, y, 1.0), dark)
        sp.prism(0.18, 0.04, (cx - 0.25, y, 0.3), cone, sides=8, rot=(0.0, math.radians(-90), 0.0))
        for zz, r in ((0.85, 0.11), (1.2, 0.09)):
            sp.prism(r, 0.03, (cx - 0.225, y, zz), cone, sides=8, rot=(0.0, math.radians(-90), 0.0))
        sp.prism(0.2, 0.01, (cx - 0.255, y, 0.3), ring, sides=8, rot=(0.0, math.radians(-90), 0.0), caps=False)
        spo = sp.emit(ctx, "speaker_%d" % k)
        kit.tag(spo, "cpm_prop", "speaker")
    # the camera over the door, its red light blinking
    led = M.keyed_lamp("cam_led", "#ff2a1a", [1.0, 0.0], hold=24, strength=4.0)
    c = kit.Mesh()
    c.box((0.25, 0.06, 0.06), (FX - 0.125, 1.95, 3.75), steel)
    c.box((0.34, 0.14, 0.14), (FX - 0.3, 1.95, 3.68), M.flat("cam_body", "#d8d8dc", 0.4),
          rot=(0.0, math.radians(18), math.radians(-12)))
    c.box((0.03, 0.03, 0.03), (FX - 0.2, 1.95, 3.79), led)
    co = c.emit(ctx, "security_camera")
    kit.tag(co, "cpm_prop", "security_camera")
    # a carpet from the door
    cp = kit.Mesh()
    cp.box_minmax((92.6, -0.9, 0.0), (CE.entrance.x0, 0.9, 0.012), M.flat("carpet", "#5a0a3a", 0.9))
    cpo = cp.emit(ctx, "carpet")
    kit.tag(cpo, "cpm_prop", "carpet")


def queue_line(ctx):
    """Brass stanchions at `CLUB_END.rope_line` with velvet ropes sagging between neighbours:
    the queue stands between them and the south wall."""
    M = _mats.get(ctx)
    brass = M.metal("brass", "#b8925a", 0.25)
    rope = M.flat("rope_velvet", "#7a1030", 0.7)
    m = kit.Mesh()
    pts = list(CE.rope_line)
    for x, y in pts:
        m.prism(0.15, 0.04, (x, y, 0.0), brass, sides=8)
        m.prism(0.03, 0.95, (x, y, 0.04), brass, sides=6)
        m.prism(0.05, 0.08, (x, y, 0.97), brass, sides=6, radius_top=0.02)
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        m.tube(geom.catenary((xa, ya, 0.9), (xb, yb, 0.9), 0.14, segments=8), 0.02, rope, sides=4)
    o = m.emit(ctx, "rope_line")
    kit.tag(o, "cpm_prop", "stanchion")


def roof(ctx):
    """The club's roof: a mast with a red light blinking, a water tank, units."""
    M = _mats.get(ctx)
    b = CE.building
    steel = M.metal("steel_dark", "steel_dark", 0.45)
    red = M.keyed_lamp("mast_red", "#ff2a1a", [1.0, 0.02, 0.02, 0.02], hold=12, strength=8.0)
    m = kit.Mesh()
    mx, my = FX + 6.0, 2.6
    m.tube([(mx, my, b.z1), (mx, my, b.z1 + 9.0)], 0.08, steel, sides=4)
    for k in range(3):
        z = b.z1 + 2.0 + k * 2.5
        m.box((0.9, 0.04, 0.04), (mx, my, z), steel)
    m.box((0.14, 0.14, 0.14), (mx, my, b.z1 + 9.1), red)
    m.prism(1.3, 2.6, (FX + 10.0, -2.0, b.z1), M.flat("tank_wood", "#3a2a1e", 0.8), sides=8)
    m.box((1.6, 1.2, 1.0), (FX + 4.0, -2.6, b.z1 + 0.5), M.flat("ac_unit", "#8a8c92", 0.5))
    o = m.emit(ctx, "club_roof")
    kit.tag(o, "cpm_prop", "roof_clutter")


def _lounge_canvas():
    from cpm.core.pixel import Canvas
    c = Canvas(128, 48, "#5a0a4a")
    c.gradient("#d61aff", "#3a0630")
    for y in range(0, 48, 3):
        c.rect(0, y, 128, 1, "#1a0218")
    for x, w in ((14, 8), (40, 6), (77, 9), (101, 7)):
        c.rect(x, 18, w, 26, "#12020e")
        c.rect(x + 1, 11, w - 2, 7, "#12020e")
    c.noise(0.12, seed=4801)
    return c


def _vent_canvas():
    from cpm.core.pixel import Canvas
    c = Canvas(32, 24, "#3a3c42")
    for y in range(2, 24, 3):
        c.rect(1, y, 30, 1, "#0a0a0c")
    c.rect(0, 0, 32, 24, "#2a2b30", outline=True)
    return c
