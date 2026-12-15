"""ends.street: the cross street at the alley's mouth (`layout.STREET_END`): the wet road with
its markings, drains and a manhole, the kerbs and both sidewalks, the buildings across the
street with lit windows, shops and signs of their own, a traffic signal flashing amber, street
lamps, bollards across the mouth, cables over the road and a few props. The vehicles are
`traffic`'s.

Every shop name and word here is invented.
"""
import math

from cpm.core import anim, font, layout

from . import kit, neon, tex
from . import mats as _mats

SE = layout.STREET_END

FAR = (
    # (y0, y1, height, facade seed, shop text, shop glow, lit share)
    (-60.0, -36.0, 22.0, 501, "LAUNDRY", "#7ad8ff", 0.30),
    (-36.0, -20.0, 28.5, 502, "DUMPLINGS", "#ffb36b", 0.35),
    (-20.0, -6.0, 19.0, 503, "PHONE FIX", "#8affc8", 0.42),
    (-6.0, 8.0, 26.5, 504, "NOODLE 24", "#ffcf8a", 0.40),
    (8.0, 22.0, 21.5, 505, "BAR KITE", "#ff7ad0", 0.40),
    (22.0, 40.0, 30.0, 506, "ARCADE", "#b48aff", 0.36),
    (40.0, 60.0, 24.0, 507, "TOFU HOUSE", "#ffb36b", 0.30),
)
"""The buildings across the street, along their face x = -16: each a run of y with its height,
its facade's seed, its shop's invented name and light colour, and the share of lit windows.
The mouth looks out on the ones from y -12 to 9 (the `ends` view)."""

MANHOLE = (-8.4, -0.6)
"""The steaming manhole's centre, in the far lane in front of the mouth."""
GROUND_H = 4.2
"""The far buildings' shop storey."""
NEON_COLOURS = ("neon_pink", "neon_cyan", "neon_yellow", "neon_green", "neon_orange", "neon_magenta")


def build(ctx):
    road(ctx)
    sidewalks(ctx)
    far_buildings(ctx)
    signal(ctx)
    lamps(ctx)
    furniture(ctx)
    shelter(ctx)
    cables(ctx)


# ----------------------------------------------------------------------------- ground


def road(ctx):
    """The road (cpm_road), its markings, drains and a manhole."""
    M = _mats.get(ctx)
    # T11: puddles a little less mirror-smooth and dark (0.02, 0.45): they mirrored the dark sky
    # and read as black pixel blotches on the road in the mouth still (P8)
    wet = M.wet("asphalt", tex.asphalt, mask_seed=405, cover=0.3, rough_dry=0.5, rough_wet=0.06, darken=0.62)
    m = kit.Mesh()
    r = SE.road
    m.box_minmax((r.x0, r.y0, r.z0), (r.x1, r.y1, r.z1), wet)
    ro = m.emit(ctx, "road")
    kit.tag(ro, "cpm_road", True)

    white = M.surf("marking_white", lambda: tex.marking("#d8d8d0"), roughness=0.35)
    yellow = M.surf("marking_yellow", lambda: tex.marking("#d8b030"), roughness=0.35)
    z = SE.road_z + 0.004
    mk = kit.Mesh()
    mid = (SE.lanes[0].x + SE.lanes[1].x) / 2
    # the centre line: a double yellow by the mouth, dashed white beyond
    y = r.y0
    while y < r.y1:
        if -16.0 < y < 14.0:
            for dx in (-0.1, 0.1):
                mk.panel((0.1, 2.0), (mid + dx, y + 1.0, z), (0, 0, 1), yellow, uv=None)
            y += 2.0
        else:
            mk.panel((0.14, 3.0), (mid, y + 1.5, z), (0, 0, 1), white, uv=None)
            y += 6.0
    for x in (r.x1 - 0.25, r.x0 + 0.25):
        mk.panel((0.12, r.y1 - r.y0), (x, 0.0, z), (0, 0, 1), white, uv=None)
    # a zebra crossing south of the mouth, by the signal, and the stop lines before it
    for k in range(8):
        x = r.x0 + 0.55 + k * 1.0
        mk.panel((0.5, 3.0), (x + 0.25, -8.0, z + 0.001), (0, 0, 1), white, uv=None)
    mk.panel((r.x1 - mid - 0.1, 0.35), ((mid + r.x1) / 2, -10.4, z), (0, 0, 1), white, uv=None)
    mk.panel((mid - r.x0 - 0.1, 0.35), ((mid + r.x0) / 2, -5.6, z), (0, 0, 1), white, uv=None)
    # SLOW painted in each lane, readable to its drivers
    for lane, yy in ((SE.lanes[0], -22.0), (SE.lanes[1], 20.0)):
        _painted_word(mk, "SLOW", lane.x, yy, z, lane.direction, white)
    mko = mk.emit(ctx, "road_markings")
    kit.tag(mko, "cpm_prop", "road_markings")

    g = M.surf("grate", tex.grate, roughness=0.4, metallic=0.6)
    mh = M.surf("manhole", tex.manhole, roughness=0.35, metallic=0.7)
    dm = kit.Mesh()
    for y in (-27.0, -12.5, 2.5, 17.0, 31.0):
        dm.panel((0.6, 0.3), (r.x1 - 0.32, y, SE.road_z + 0.003), (0, 0, 1), g)
        dm.panel((0.6, 0.3), (r.x0 + 0.32, y + 6.0, SE.road_z + 0.003), (0, 0, 1), g)
    mx, my = MANHOLE
    pts = [(mx + 0.36 * math.cos(2 * math.pi * (i + 0.5) / 8), my + 0.36 * math.sin(2 * math.pi * (i + 0.5) / 8),
            SE.road_z + 0.004) for i in range(8)]
    uvs = [(0.5 + 0.5 * math.cos(2 * math.pi * (i + 0.5) / 8), 0.5 + 0.5 * math.sin(2 * math.pi * (i + 0.5) / 8))
           for i in range(8)]
    dm.polygon(pts, mh, uvs=tuple(uvs))
    do = dm.emit(ctx, "road_drains")
    kit.tag(do, "cpm_prop", "drain")


def _painted_word(mk, word, x, y, z, direction, mat):
    """A word painted on a lane, letters stretched along the lane, readable to drivers going
    `direction` (+1 toward +Y)."""
    cell_x, cell_y = 0.16, 0.42
    n = len(word)
    for i, ch in enumerate(word):
        rows = font.glyph(ch)
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit != "#":
                    continue
                # to a driver heading +Y, the word's left is -X and its top is +Y (far end)
                u = (i * 6 + c - (n * 6 - 1) / 2) * cell_x
                v = ((len(rows) - 1) / 2 - r) * cell_y
                if direction < 0:
                    u, v = -u, -v
                mk.panel((cell_x, cell_y), (x + u, y + v, z + 0.001), (0, 0, 1), mat, uv=None)


def sidewalks(ctx):
    """Both sidewalks of wet paving, the kerbs, and the far kerb."""
    M = _mats.get(ctx)
    pv = M.wet("paving", tex.paving, mask_seed=406, cover=0.22, rough_dry=0.55, rough_wet=0.04, darken=0.55)
    kb = M.surf("kerb", tex.kerb, roughness=0.6)
    m = kit.Mesh()
    for b in (SE.near_sidewalk, layout.Box(SE.far_sidewalk.x0, SE.far_sidewalk.x1 - 0.2, SE.far_sidewalk.y0,
                                           SE.far_sidewalk.y1, SE.far_sidewalk.z0, SE.far_sidewalk.z1)):
        m.box_minmax((b.x0, b.y0, b.z0), (b.x1, b.y1, b.z1), pv)
    k = SE.kerb
    m.box_minmax((k.x0, k.y0, k.z0), (k.x1, k.y1, k.z1), kb)
    m.box_minmax((SE.far_sidewalk.x1 - 0.2, k.y0, k.z0), (SE.far_sidewalk.x1, k.y1, k.z1), kb)
    so = m.emit(ctx, "sidewalks")
    kit.tag(so, "cpm_prop", "sidewalk")


# ----------------------------------------------------------------------------- across the street


def far_buildings(ctx):
    """The buildings whose face is the plane x = -16: upper storeys with lit windows, a shop
    storey (a lit shop and a shuttered one each), a canopy with the shop's neon name, vertical
    signs, air-conditioners, a fire escape, a rooftop tank and billboard."""
    M = _mats.get(ctx)
    fx = SE.far_face_x
    back = SE.far_buildings.x0 + 8.0
    col_m = M.surf("far_pier", lambda: tex.kerb(), roughness=0.7)
    steel = M.metal("steel_dark", "steel_dark", 0.45)
    canopy = M.flat("canopy", "#1c1d24", 0.5)
    ac = M.flat("ac_unit", "#8a8c92", 0.5)
    rng = ctx.child_rng("far")
    lights = 0
    for i, (y0, y1, h, seed, shop, glow, lit) in enumerate(FAR):
        fac = M.surf("facade_%d" % i, lambda s=seed, l=lit, k=i: tex.facade(s, base=("#2c2e36", "#2a2630", "#262c30")[k % 3],
                                                                           lit=l)[0],
                     roughness=0.75, emit=lambda s=seed, l=lit, k=i: tex.facade(s, base=("#2c2e36", "#2a2630",
                                                                                        "#262c30")[k % 3], lit=l)[1],
                     strength=0.8)
        m = kit.Mesh()
        m.box_minmax((back, y0, GROUND_H), (fx, y1, h), fac)
        # parapet and cornice
        m.box_minmax((fx - 0.25, y0, h), (fx + 0.15, y1, h + 0.8), col_m)
        m.box_minmax((fx, y0, GROUND_H - 0.05), (fx + 0.35, y1, GROUND_H + 0.3), col_m)
        # the shop storey: piers, a lit shop with glass, a shuttered one
        m.box_minmax((back, y0, 0.0), (fx - 0.6, y1, GROUND_H), col_m)
        width = y1 - y0
        bays = max(2, int(width // 6))
        bw = width / bays
        lit_bay = bays // 2 if y0 < 0 < y1 else int(rng.random() * bays)
        for b in range(bays):
            ya, yb = y0 + b * bw, y0 + (b + 1) * bw
            m.box_minmax((fx - 0.6, ya, 0.0), (fx, ya + 0.4, GROUND_H), col_m)
            if b == lit_bay or (b % 3 == 1 and width > 15):
                shopc = M.glow("shop_%d_%d" % (i, b), lambda s=seed * 10 + b, g=glow, t=(shop if b == lit_bay else ""):
                               tex.shopfront(s, g, text=t), strength=1.3)
                m.panel((bw - 0.6, 3.0), (fx - 0.55, (ya + yb) / 2 + 0.2, 1.65), (1, 0, 0), shopc)
                m.box_minmax((fx - 0.58, ya + 0.4, 3.15), (fx - 0.2, yb, 3.35), steel)
                if b == lit_bay:
                    lo = kit.light(ctx, "far_shop_%d" % i, "AREA", (fx - 0.3, (ya + yb) / 2 + 0.2, 1.8), 120.0,
                                   _lin(glow), "window", size=(bw - 1.0, 2.6), volume=False)
                    kit.aim(lo, (fx + 5.0, (ya + yb) / 2 + 0.2, 1.2))
                    lights += 1
            else:
                sh = M.surf("shutter_%d" % (seed % 3), lambda s=seed % 3: tex.shutter(700 + s), roughness=0.5,
                            metallic=0.5)
                m.box_minmax((fx - 0.5, ya + 0.4, 0.0), (fx - 0.3, yb, 3.3), sh)
            m.box_minmax((fx - 0.6, yb - 0.4, 0.0), (fx, yb, GROUND_H), col_m)
        # the canopy over the far sidewalk
        m.box_minmax((fx, y0 + 0.2, 3.45), (fx + 1.5, y1 - 0.2, 3.62), canopy)
        # air-conditioners under some windows, and pipes
        for k in range(int(width // 4)):
            if rng.random() < 0.45:
                zz = GROUND_H + 1.2 + 3.0 * int(rng.random() * max(1, (h - GROUND_H - 3) // 3))
                yy = y0 + 1.0 + rng.random() * (width - 2.0)
                m.box((0.5, 0.8, 0.55), (fx + 0.25, yy, zz), ac)
        m.tube([(fx + 0.12, y1 - 0.3, 0.0), (fx + 0.12, y1 - 0.3, h)], 0.06, steel, sides=4)
        if i in (2, 5):
            _fire_escape(m, fx, (y0 + y1) / 2, h, steel)
        o = kit.emit_split(ctx, m, "far_building_%d" % i, max_faces=2800)
        for ob in o:
            kit.tag(ob, "cpm_prop", "far_building")
        # the shop's neon name on the canopy's front
        nm = kit.Mesh()
        fr = neon.Frame((fx + 1.52, (y0 + y1) / 2, 3.95), (1.0, 0.0, 0.0))
        col = NEON_COLOURS[i % len(NEON_COLOURS)]
        cell = 0.07
        tw = neon.text_width(shop, cell)
        neon.text_tubes(nm, fr, shop, -tw / 2, 0.21, cell, 0.022, M.neon(col), w=0.0)
        # a vertical sign of invented glyphs on the upper storeys
        vy = y0 + 1.2 if i % 2 else y1 - 1.2
        vz = GROUND_H + 4.0
        vfr = neon.Frame((fx + 0.9, vy, vz), (1.0, 0.0, 0.0))
        glyphs = font.kana(4, seed)
        vcol = NEON_COLOURS[(i + 2) % len(NEON_COLOURS)]
        for k, ch in enumerate(glyphs):
            neon.text_tubes(nm, vfr, ch, -0.17, 1.3 - k * 0.75, 0.085, 0.022, M.neon(vcol), w=0.08)
        bm = M.flat("blade_board", "#101014", 0.5)
        nm.box((0.08, 0.95, 3.1), (fx + 0.9, vy, vz - 0.08), bm)
        nm.box((0.9, 0.06, 0.06), (fx + 0.45, vy, vz + 1.2), steel)
        nm.box((0.9, 0.06, 0.06), (fx + 0.45, vy, vz - 1.2), steel)
        no = nm.emit(ctx, "far_neon_%d" % i)
        kit.tag(no, "cpm_neon", True)
    _rooftops(ctx)
    return lights


def _lin(hexcol):
    from cpm.core import palette
    return palette.linear(hexcol)


def _fire_escape(m, fx, yc, h, mat):
    """A zigzag fire escape on the facade: landings every other storey and stairs between."""
    z = GROUND_H + 3.0
    k = 0
    while z < h - 2.0:
        m.box((1.1, 3.0, 0.06), (fx + 0.55, yc, z), mat)
        for dy in (-1.5, 1.5):
            m.tube([(fx + 1.1, yc + dy, z), (fx + 1.1, yc + dy, z + 1.0)], 0.025, mat, sides=4)
        m.tube([(fx + 1.1, yc - 1.5, z + 1.0), (fx + 1.1, yc + 1.5, z + 1.0)], 0.025, mat, sides=4)
        if z + 3.0 < h - 2.0:
            s = 1 if k % 2 == 0 else -1
            m.tube([(fx + 0.5, yc - s * 1.2, z), (fx + 0.5, yc + s * 1.2, z + 3.0)], 0.07, mat, sides=4)
        z += 3.0
        k += 1


def _rooftops(ctx):
    """A water tank and a lit billboard on the far roofs (seen past the mouth from inside)."""
    M = _mats.get(ctx)
    steel = M.metal("steel_dark", "steel_dark", 0.45)
    wood = M.flat("tank_wood", "#3a2a1e", 0.8)
    m = kit.Mesh()
    y0, y1, h = FAR[3][0], FAR[3][1], FAR[3][2]
    x = SE.far_face_x - 3.0
    for dx, dy in ((-0.8, -0.8), (0.8, -0.8), (0.8, 0.8), (-0.8, 0.8)):
        m.box((0.12, 0.12, 2.0), (x + dx, 2.0 + dy, h + 1.0), steel)
    m.prism(1.2, 2.4, (x, 2.0, h + 2.0), wood, sides=8)
    m.prism(1.25, 0.6, (x, 2.0, h + 4.4), steel, sides=8, radius_top=0.0)
    o = m.emit(ctx, "far_roof_tank")
    kit.tag(o, "cpm_prop", "water_tank")
    bill = M.glow("far_billboard", lambda: tex.poster(4501, "SIP GRAPE", "VOLT SODA", "#6a1fa0"), strength=1.4)
    b = kit.Mesh()
    h5 = FAR[5][2]
    b.panel((6.0, 8.0), (SE.far_face_x - 1.0, 31.0, h5 + 5.0), (1, 0, 0), bill)
    for dy in (-2.5, 2.5):
        b.box((0.15, 0.15, 5.0), (SE.far_face_x - 1.2, 31.0 + dy, h5 + 2.5), steel)
    bo = b.emit(ctx, "far_billboard")
    kit.tag(bo, "cpm_prop", "billboard")


# ----------------------------------------------------------------------------- street furniture


def signal(ctx):
    """The traffic signal at `STREET_END.signal`: a pole on the near corner, a mast arm over
    the road with a head over each lane, all flashing amber (night mode), and a pedestrian
    signal facing across the road showing a steady red figure."""
    M = _mats.get(ctx)
    x, y, z = SE.signal
    pole = M.metal("signal_paint", "#2a3a32", 0.5)
    head = M.flat("signal_head", "#0c0d10", 0.5)
    dark_lens = M.flat("lens_dark", "#1a1010", 0.2)
    amber = M.keyed_lamp("lamp_amber", "#ffa020", [1.0, 0.02], hold=12, strength=6.0)
    red = M.lamp("lamp_ped_red", "#ff2a1a", 4.0)
    m = kit.Mesh()
    m.prism(0.11, 6.2, (x, y, z), pole, sides=8)
    m.prism(0.2, 0.25, (x, y, z), pole, sides=8)
    arm_end = (SE.lanes[1].x - 0.8, y, 6.0)
    m.tube([(x, y, 5.9), arm_end], 0.07, pole, sides=6)
    m.tube([(x, y, 5.0), ((x + arm_end[0]) / 2, y, 5.9)], 0.04, pole, sides=4)
    heads = [(SE.lanes[0].x, -1), (SE.lanes[1].x, +1), (x - 0.25, -1)]
    for k, (hx, face) in enumerate(heads):
        hz = 5.3 if k < 2 else 3.6
        m.box((0.34, 0.3, 0.95), (hx, y, hz), head)
        for j, lz in enumerate((hz + 0.3, hz, hz - 0.3)):
            mat = amber if j == 1 else dark_lens
            m.panel((0.2, 0.2), (hx, y + face * 0.16, lz), (0, face, 0), mat)
            m.box((0.24, 0.12, 0.04), (hx, y + face * 0.2, lz + 0.13), head)  # visor
        if k < 2:
            m.box((0.04, 0.04, 0.7), (hx, y, hz + 0.75), pole)
    # the pedestrian signal, facing across the road (-X)
    m.box((0.3, 0.3, 0.4), (x - 0.25, y + 0.25, 2.7), head)
    m.panel((0.2, 0.28), (x - 0.41, y + 0.25, 2.7), (-1, 0, 0), red)
    m.box((0.12, 0.1, 0.18), (x - 0.15, y - 0.12, 1.1), head)  # the push button
    o = m.emit(ctx, "traffic_signal")
    kit.tag(o, "cpm_prop", "traffic_signal")
    lo = kit.light(ctx, "signal_amber", "POINT", (SE.lanes[0].x, y - 0.4, 5.3), 25.0, (1.0, 0.55, 0.1), "street",
                   size=0.1)
    anim.stepped(lo.data, "energy", [25.0, 0.5], hold=12)


def lamps(ctx):
    """Street lamps on both sidewalks: a pole, an arm over the road, a head with a glowing
    underside and a sodium-orange spot light down on the wet road (its cone shows in the fog)."""
    M = _mats.get(ctx)
    pole = M.metal("lamp_pole", "#3a3c42", 0.5)
    glow = M.lamp("lamp_sodium", "#ffb060", 5.0)
    spots = ((SE.near_sidewalk.x0 + 0.35, -14.0, -1), (SE.near_sidewalk.x0 + 0.35, 12.5, -1),
             (SE.far_sidewalk.x1 - 0.6, -19.0, 1), (SE.far_sidewalk.x1 - 0.6, 17.0, 1))
    for i, (x, y, s) in enumerate(spots):
        m = kit.Mesh()
        m.prism(0.09, 7.6, (x, y, 0.0), pole, sides=8)
        m.prism(0.16, 0.5, (x, y, 0.0), pole, sides=8)
        hx = x + s * 1.8
        m.tube([(x, y, 7.5), (x + s * 0.6, y, 7.85), (hx, y, 7.9)], 0.05, pole, sides=4)
        m.box((0.7, 0.32, 0.14), (hx, y, 7.85), pole)
        m.panel((0.6, 0.24), (hx, y, 7.775), (0, 0, -1), glow)
        o = m.emit(ctx, "street_lamp_%d" % i)
        kit.tag(o, "cpm_prop", "street_lamp")
        lo = kit.light(ctx, "street_lamp_%d" % i, "SPOT", (hx, y, 7.72), 900.0, (1.0, 0.62, 0.3), "street",
                       spot=(95.0, 0.5), size=0.15)
        lo.rotation_euler = (0.0, 0.0, 0.0)


def furniture(ctx):
    """Bollards across the mouth, a hydrant, a bin, a vending machine and a parcel locker by
    the buildings' street faces, a parked scooter; clear of the street passers' anchors."""
    M = _mats.get(ctx)
    yellow = M.flat("bollard_yellow", "#c9a227", 0.5)
    band = M.lamp("bollard_band", "#e8f4ff", 0.6)
    red = M.flat("hydrant_red", "#8a1f1a", 0.45)
    bin_m = M.metal("bin_steel", "#4a4d55", 0.5)
    m = kit.Mesh()
    for y in (-3.4, -1.15, 1.15, 3.4):
        m.prism(0.1, 0.9, (-0.45, y, 0.0), yellow, sides=8)
        m.prism(0.105, 0.06, (-0.45, y, 0.72), band, sides=8)
        m.prism(0.1, 0.06, (-0.45, y, 0.9), yellow, sides=8, radius_top=0.05)
    bo = m.emit(ctx, "bollards")
    kit.tag(bo, "cpm_prop", "bollard")
    h = kit.Mesh()
    hx, hy = SE.near_sidewalk.x0 + 0.45, 3.6
    h.prism(0.12, 0.55, (hx, hy, 0.0), red, sides=8)
    h.prism(0.15, 0.08, (hx, hy, 0.55), red, sides=8, radius_top=0.08)
    h.prism(0.05, 0.18, (hx, hy - 0.1, 0.35), red, sides=6, rot=(math.pi / 2, 0.0, 0.0))
    ho = h.emit(ctx, "hydrant")
    kit.tag(ho, "cpm_prop", "hydrant")
    b = kit.Mesh()
    bx, by = SE.near_sidewalk.x0 + 0.5, -3.2
    b.prism(0.3, 0.85, (bx, by, 0.0), bin_m, sides=8)
    b.prism(0.33, 0.06, (bx, by, 0.85), bin_m, sides=8)
    bo2 = b.emit(ctx, "street_bin")
    kit.tag(bo2, "cpm_prop", "bin")
    # a vending machine against the south mass's street face, lit
    vend = M.glow("vending_front", lambda: _vending_canvas(), strength=1.6)
    v = kit.Mesh()
    v.box((0.8, 1.2, 1.9), (-0.42, -9.0, 0.95), M.flat("vend_body", "#d8d8dc", 0.4))
    v.panel((1.0, 1.4), (-0.83, -9.0, 1.15), (-1, 0, 0), vend)
    vo = v.emit(ctx, "vending_machine")
    kit.tag(vo, "cpm_prop", "vending_machine")
    lo = kit.light(ctx, "vending_glow", "AREA", (-1.0, -9.0, 1.2), 30.0, (0.7, 0.85, 1.0), "window",
                   size=(1.0, 1.4), volume=False)
    kit.aim(lo, (-4.0, -9.0, 0.6))
    # a parcel locker against the north mass's street face
    lk = kit.Mesh()
    lockers = M.surf("lockers", lambda: _locker_canvas(), roughness=0.4, metallic=0.4)
    lk.box((0.6, 2.4, 2.0), (-0.32, 9.5, 1.0), lockers)
    lko = lk.emit(ctx, "parcel_locker")
    kit.tag(lko, "cpm_prop", "parcel_locker")
    # a parked scooter by the kerb
    sc = kit.Mesh()
    paint = M.flat("scooter_paint", "#2a6bff", 0.3)
    tyre = M.flat("tyre", "#0a0a0c", 0.8)
    sx, sy = SE.near_sidewalk.x0 + 0.9, -12.0
    sc.wheel((0.0, 0.0, 0.22), 0.22, 0.1, tyre)
    sc.wheel((1.15, 0.0, 0.22), 0.22, 0.1, tyre)
    sc.box((0.9, 0.3, 0.25), (0.5, 0.0, 0.45), paint)
    sc.box((0.55, 0.28, 0.12), (0.35, 0.0, 0.66), M.flat("seat_black", "#141416", 0.6))
    sc.tube([(1.1, 0.0, 0.3), (1.0, 0.0, 0.95)], 0.03, paint, sides=4)
    sc.box((0.06, 0.6, 0.04), (1.0, 0.0, 0.97), paint)
    so = sc.emit(ctx, "scooter", location=(sx, sy, 0.0), heading=95.0)
    kit.tag(so, "cpm_prop", "scooter")
    # black bin bags heaped at the south corner, glossy with rain
    bag = M.flat("bin_bag", "#0e0f12", 0.15)
    rng = ctx.child_rng("bags")
    tb = kit.Mesh()
    for k, (x, y) in enumerate(((-0.45, -6.0), (-0.75, -6.35), (-0.4, -6.7), (-0.9, -5.85), (-0.6, -6.25))):
        r = 0.26 + rng.random() * 0.08
        h = 0.42 + rng.random() * 0.2
        z = 0.32 if k == 4 else 0.0
        tb.prism(r, h * 0.55, (x, y, z), bag, sides=6, radius_top=r * 0.9, phase=rng.random())
        tb.prism(r * 0.9, h * 0.45, (x, y, z + h * 0.55), bag, sides=6, radius_top=0.05, phase=rng.random())
    tbo = tb.emit(ctx, "bin_bags")
    kit.tag(tbo, "cpm_prop", "trash_bag")
    steam(ctx)


def steam(ctx):
    """Steam rising from the manhole: two crossed cards of the kit's steam (`materials.steam`,
    drawn in blocks, breathing over the loop). Street steam only; the cooktops' steam is atmos's,
    so it carries no cpm_steam tag."""
    from cpm.core import materials
    mat = materials.steam(ctx.name("manhole_steam"), color="#c8ccd8", density=0.42, strength=0.3, seed=7,
                          breaths=2, drift=3, texels=20)
    m = kit.Mesh()
    mx, my = MANHOLE
    for nx, ny in ((-1.0, 0.25), (0.35, 1.0)):
        ln = math.hypot(nx, ny)
        m.panel((1.5, 2.6), (mx, my, SE.road_z + 1.3), (nx / ln, ny / ln, 0.0), mat)
    o = m.emit(ctx, "manhole_steam")
    kit.tag(o, "cpm_prop", "street_steam")


def shelter(ctx):
    """A bus stop on the far sidewalk, seen out of the mouth: a glass back and sides, a roof
    with a light strip, a bench, a lit advertising panel and the stop's pole with the line's
    number (the bus of `traffic` is line 7)."""
    M = _mats.get(ctx)
    steel = M.metal("shelter_steel", "#6a6c72", 0.3)
    glass = M.glass("shelter_glass", tint="#c8d8e8", roughness=0.08)
    strip = M.lamp("shelter_strip", "#d8ecff", 3.0)
    ad = M.glow("shelter_ad", lambda: tex.poster(4511, "ZIPZIP", "NOODLE", "#ff7a1a"), strength=1.5)
    x0, x1 = SE.far_face_x + 0.35, SE.far_face_x + 2.6
    y0, y1 = 3.6, 7.6
    m = kit.Mesh()
    for y in (y0, y1):
        for x in (x0, x1):
            m.box((0.08, 0.08, 2.5), (x, y, 1.25), steel)
    m.box_minmax((x0 - 0.1, y0 - 0.1, 2.5), (x1 + 0.25, y1 + 0.1, 2.62), steel)
    m.panel((0.12, y1 - y0 - 0.2), (x1 + 0.1, (y0 + y1) / 2, 2.49), (0, 0, -1), strip)
    m.box((0.5, y1 - y0 - 0.6, 0.06), (x0 + 0.35, (y0 + y1) / 2, 0.48), steel)
    for y in (y0 + 0.5, y1 - 0.5):
        m.box((0.4, 0.06, 0.45), (x0 + 0.35, y, 0.225), steel)
    m.box((1.2, 0.1, 1.75), ((x0 + x1) / 2, y1, 1.25), steel)
    m.panel((1.1, 1.65), ((x0 + x1) / 2, y1 - 0.06, 1.25), (0, -1, 0), ad)
    m.panel((1.1, 1.65), ((x0 + x1) / 2, y1 + 0.06, 1.25), (0, 1, 0), ad)
    o = m.emit(ctx, "bus_shelter")
    kit.tag(o, "cpm_prop", "bus_shelter")
    g = kit.Mesh()
    g.box((0.04, y1 - y0 - 0.1, 2.0), (x0, (y0 + y1) / 2, 1.3), glass)
    g.box((x1 - x0 - 0.1, 0.03, 1.4), ((x0 + x1) / 2, y0, 1.4), glass)
    go = g.emit(ctx, "bus_shelter_glass")
    kit.tag(go, "cpm_glass", True)
    p = kit.Mesh()
    sign = M.surf("stop_sign", lambda: _stop_canvas(), roughness=0.4, emit=lambda: _stop_canvas(), strength=0.8)
    px, py = SE.far_sidewalk.x1 - 0.45, y0 - 1.2
    p.prism(0.05, 2.9, (px, py, 0.0), steel, sides=6)
    p.box((0.06, 0.5, 0.5), (px, py, 2.75), sign, uv_faces={3: kit.FIT, 5: kit.FIT})
    po = p.emit(ctx, "bus_stop_pole")
    kit.tag(po, "cpm_prop", "bus_stop")
    lo = kit.light(ctx, "shelter_light", "AREA", (x1 - 0.2, (y0 + y1) / 2, 2.4), 40.0, (0.85, 0.92, 1.0), "street",
                   size=(0.4, 3.6), volume=False)
    lo.rotation_euler = (0.0, 0.0, 0.0)


def _stop_canvas():
    from cpm.core.pixel import Canvas
    c = Canvas(16, 16, "#1f6a5a")
    c.rect(0, 0, 16, 16, "#ffe14a", outline=True)
    c.text("7", 5, 4, "#ffffff")
    return c


def _vending_canvas():
    from cpm.core.pixel import Canvas
    c = Canvas(32, 48, "#0c1830")
    c.gradient("#1a3a6a", "#0a1020")
    for r in range(4):
        for k in range(5):
            col = ("#ff2a3a", "#ffe14a", "#39ff7a", "#19f6ff", "#ff7a1a")[(r + k) % 5]
            c.rect(2 + k * 6, 4 + r * 8, 4, 6, col)
            c.pixel(3 + k * 6, 11 + r * 8, "#ffffff")
    c.text("KOLD", 4, 37, "#ffffff")
    return c


def _locker_canvas():
    from cpm.core.pixel import Canvas
    c = Canvas(64, 64, "#3a5a6a")
    for y in range(0, 64, 16):
        for x in range(0, 64, 16):
            c.rect(x, y, 16, 16, "#2a4050", outline=True)
            c.pixel(x + 13, y + 8, "#a8aab0")
    c.noise(0.12, seed=4601)
    return c


def cables(ctx):
    """A few cables sagging over the road from the far buildings to the alley's corners."""
    M = _mats.get(ctx)
    black = M.flat("cable", "#0a0a0c", 0.5)
    from cpm.core import geom
    m = kit.Mesh()
    for (y0, z0, y1, z1, sag) in ((-7.0, 10.5, -5.5, 8.8, 0.9), (6.0, 12.0, 5.2, 9.6, 1.1), (-2.0, 8.0, 3.0, 7.4, 0.7),
                                  (-14.0, 11.0, -10.0, 10.0, 0.8)):
        pts = geom.catenary((SE.far_face_x, y0, z0), (-0.05, y1, z1), sag, segments=10)
        m.tube(pts, 0.025, black, sides=4, caps=False)
    o = m.emit(ctx, "street_cables")
    kit.tag(o, "cpm_prop", "cable")
