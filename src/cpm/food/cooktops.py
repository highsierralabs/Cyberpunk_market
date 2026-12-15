"""The seven cooktops, one builder per `COOKTOP_KIND`: a wok over a ring of blue gas and an
orange flare; a noodle stockpot with baskets and a soup pot; a charcoal skewer grill with
glowing coals and licks of flame; stacked bamboo steamer baskets; a griddle with crepes, eggs
and spatulas; a two-well fryer with baskets; a kettle with lit drink dispensers and cups.

Each builder makes the cooktop object (tagged `cpm_cooktop=<name>`, its origin at the layout
place on the counter top), its flames (`cpm_flame`), the props that belong to the cooktop
(`cpm_prop`) and a flame light where there is fire (`cpm_module_light=stall`). Nothing goes
behind the counter's back edge (d < 1.3): the cook's floor stays clear. A wok is a prop of its
own (`cpm_prop=wok`) over the burner, tossed in step with its cook's hand (`toss_phase`,
`toss`; review round 1, finding 5).
"""
import math
import zlib

from cpm.core import anim, layout as L, scene

from . import flames
from .kit import PROP_DENSITY, Batch, light, tilted
from .textures import mat

COUNTER_BACK = L.STALL_DEPTH - L.COUNTER_DEPTH + 0.02
"""The counter's back edge (d), with a margin: nothing of a cooktop reaches behind it."""

TOSS_CYCLES = 18
"""Tosses of a wok a loop (16 frames each), as many as its cook's hand makes (`people`)."""
TOSS_LIFT = 0.05
"""Metres a wok's grip rises at the top of a toss; the cook's hand rises as much."""
TOSS_TILT = 6.0
"""Degrees a wok pitches its far lip up about its grip at the top of a toss."""
TOSS_KEYS = 144
"""Keys a loop on a wok's toss: one every 2 frames, as on the cook's arm."""
WOK_GRIP_TURN = 45.0
"""Degrees a wok's ear handles turn from the alley's axis toward the cook (review round 1,
finding 5: along the axis the cook's hand could not reach them)."""
WOK_GRIP_R = 0.39
"""Metres from the bowl's axis to the middle of an ear handle's wooden grip."""


class Out:
    """What a cooktop builder made."""

    def __init__(self):
        self.cooktop = []
        self.flames = []
        self.props = []
        self.lights = []


def _prop(ctx, b, name, kind, density=PROP_DENSITY):
    o = b.obj(ctx, name, density=density)
    scene.tag(o, "cpm_prop", kind)
    return o


def _burner(b, t, x, y, z, w=0.42, h=0.1, ring_r=0.15):
    """A gas burner stand on the counter: a dark box, a ring and three pot supports. Returns
    the top z."""
    b.box((w, w, h), (x, y, z + h / 2), t("burner"))
    b.prism(ring_r, 0.025, (x, y, z + h), t("steel_dark"), sides=10, top=False)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        b.box((0.03, 0.03, 0.05), (x + math.cos(a) * (ring_r + 0.04), y + math.sin(a) * (ring_r + 0.04),
                                   z + h + 0.025), t("steel_dark"), rz=a)
    # the knob on the aisle side
    return z + h


def _hose(b, t, F, x_from, x_end, d_top):
    """The gas hose from the back strip's bottle along the stall's end to the counter (it keeps
    to the end strip, outside the cook's floor)."""
    xe = x_end
    pts = [(xe, F.y(0.3), 0.15), (xe, F.y(0.3), 0.03), (xe, F.y(1.45), 0.03), (xe, F.y(1.45), 0.85),
           (x_from, F.y(1.45), 0.9)]
    b.path(pts, 0.012, t("hose"), sides=4)


def toss_phase(name):
    """A wok's toss phase in [0, 1) from its cooktop's name: crc32 of the name over 2**32.
    `people` derives its cook's hand phase by the same formula (each module's test pins it on
    one name), so the wok and the hand agree without either reading the other's objects."""
    return zlib.crc32(name.encode()) / 2 ** 32


def toss(t, phase):
    """How far into a toss the wok is at loop phase t: 0 at rest, 1 at the top, TOSS_CYCLES a
    loop: max(0, sin(2 pi (TOSS_CYCLES t + phase))). The cook's hand follows the same curve."""
    return max(0.0, math.sin(2 * math.pi * (TOSS_CYCLES * t + phase)))


def _toss_keys(o, phase, sign):
    """The wok object's toss, keyed periodically over the loop (`core.anim.smooth`, Cycles
    modifier): its origin, the cook's grip, rises TOSS_LIFT and the wok pitches its far lip up
    TOSS_TILT degrees about the grip, both at `toss(t, phase)`; sign is the stall's side."""
    step = anim.LOOP_FRAMES // TOSS_KEYS
    z0 = o.location[2]
    up = [(i * step, z0 + TOSS_LIFT * toss(i * step / anim.LOOP_FRAMES, phase)) for i in range(TOSS_KEYS)]
    pitch = [(i * step, -sign * math.radians(TOSS_TILT) * toss(i * step / anim.LOOP_FRAMES, phase))
             for i in range(TOSS_KEYS)]
    anim.smooth(o, "location", up, index=2)
    anim.smooth(o, "rotation_euler", pitch, index=0)


def wok(ctx, F, c, rng, tag):
    """A wok tilted toward the aisle over a blue ring and an orange flare, a ladle in it, greens,
    chili and meat; the burner fed by a hose. The wok (bowl, lip, ear handles, food, ladle) is an
    object of its own, `<tag>_wok` (cpm_prop=wok), its origin at the grip of its ear handle on
    the cook's left, tossed TOSS_CYCLES times a loop in step with the cook's wok hand (review
    round 1, finding 5); the burner, flames and hose stay in place."""
    t = lambda k: mat(ctx, k)  # noqa: E731
    out = Out()
    b = Batch()
    wb = Batch()
    x, y, z = c.x, c.y, c.z
    top = _burner(b, t, x, y, z, w=0.46, h=0.12, ring_r=0.15)
    wz = top + 0.05
    # T11: tipped 12 degrees toward the aisle (it was 9 toward the cook): from the aisle the bowl,
    # its lip and the food in it show, where its dark underside read as a slab
    tilt = ((1.0, 0.0, 0.0), math.radians(12.0) * F.sign, (x, y, wz))
    prof = [(0.05, 0.0), (0.15, 0.035), (0.23, 0.085), (0.285, 0.15), (0.3, 0.165)]
    wb.lathe(prof, (x, y, wz), t("wok_steel"), sides=12, tilt=tilt)
    # T11: a bright rolled lip round the rim, so the bowl's round shape reads from the aisle
    wb.lathe([(0.28, 0.152), (0.305, 0.166), (0.312, 0.176)], (x, y, wz), t("aluminium"), sides=12, tilt=tilt)
    # the two ear handles under the rim, tipped with the bowl, turned WOK_GRIP_TURN from the
    # alley's axis toward the cook (the cook faces the aisle, their left is +x times the side's
    # sign): the left one comes to the cook's left hand, and its grip is the wok's origin
    gb = math.radians(WOK_GRIP_TURN)
    ux, uy = F.sign * math.cos(gb), F.sign * math.sin(gb)
    grip = None
    for k in (1, -1):  # 1: the cook's left
        rx, ry = k * ux, k * uy
        a = math.atan2(ry, rx)
        wb.box((0.07, 0.04, 0.03), (x + rx * 0.33, y + ry * 0.33, wz + 0.15), t("wok_steel"), rz=a, tilt=tilt)
        gc = (x + rx * WOK_GRIP_R, y + ry * WOK_GRIP_R, wz + 0.15)
        wb.box((0.06, 0.05, 0.035), gc, t("wood_handle"), rz=a, tilt=tilt)
        if k == 1:
            grip = tilted([gc], tilt)[0]
    # what is in it, tossed up a little
    for k in range(9):
        a = rng.random() * 2 * math.pi
        r = 0.04 + rng.random() * 0.13
        key = ("greens", "chili", "meat", "egg", "greens")[k % 5]
        wb.box((0.05, 0.05, 0.03), (x + r * math.cos(a), y + r * math.sin(a), wz + 0.06 + rng.random() * 0.06),
               t(key), rz=rng.random() * 3)
    # the ladle, its handle rising toward the aisle
    lx = x + 0.1
    wb.lathe([(0.0, 0.0), (0.05, 0.02), (0.06, 0.035)], (lx, y, wz + 0.05), t("aluminium"), sides=6)
    wb.tube((lx, y, wz + 0.08), (lx + 0.12, F.y(1.95), wz + 0.42), 0.01, t("aluminium"))
    wb.tube((lx + 0.12, F.y(1.95), wz + 0.42), (lx + 0.15, F.y(2.0), wz + 0.5), 0.016, t("wood_handle"))
    _hose(b, t, F, x, F.x0 + 0.08 if x - F.x0 < F.x1 - x else F.x1 - 0.08, 0.9)
    o = b.obj(ctx, tag + "_cooktop", origin=c.pos)
    scene.tag(o, "cpm_cooktop", c.name)
    out.cooktop.append(o)
    wo = wb.obj(ctx, tag + "_wok", origin=grip)
    scene.tag(wo, "cpm_prop", "wok")
    _toss_keys(wo, toss_phase(c.name), F.sign)
    out.props.append(wo)
    blue = flames.flame_material(ctx, "flame_blue_%d" % (rng.randrange(3)), flames.BLUE, 2.0, rng.randrange(1000))
    orange = flames.flame_material(ctx, "flame_wok_%d" % (rng.randrange(3)), flames.ORANGE, 1.6, rng.randrange(1000))
    out.flames.append(flames.ring(ctx, tag + "_flame_ring", (x, y, top + 0.02), 0.13, 14, 0.07, 0.035, 0.02, blue, rng))
    # T11: the flare starts under the wok and leans out along its wall to lick over the rim, at
    # uneven angles and heights (it stood at 0.22 m as an even ring of spikes through the wall:
    # a crown)
    to_cook = math.copysign(1.0, F.y(0.0) - F.y(1.0))
    # to the counter's back edge, less a margin and the flame's 10 % breathing in width (finish)
    reach = (abs(y - F.y(L.STALL_DEPTH - L.COUNTER_DEPTH)) - 0.015) / 1.12
    out.flames.append(flames.ring(ctx, tag + "_flame_flare", (x, y, top + 0.02), 0.2, 17, 0.24, 0.04, 0.18, orange, rng,
                                  jitter=1.0, uneven=True, cap=(0.0, to_cook, reach)))
    out.lights.append(flames.flame_light(ctx, tag + "_fire", (x, y, wz + 0.3), 30.0, "flame_orange",
                                         rng.randrange(1000), light))
    return out


def pot(ctx, F, c, rng, tag):
    """A noodle stockpot of broth with three noodle baskets hooked on its rim, a soup pot with
    a ladle beside it, low blue flame under both."""
    t = lambda k: mat(ctx, k)  # noqa: E731
    out = Out()
    b = Batch()
    x, y, z = c.x, c.y, c.z
    top = _burner(b, t, x, y, z, w=0.44, h=0.08, ring_r=0.15)
    b.prism(0.22, 0.36, (x, y, top + 0.02), t("stainless"), sides=12, top=False)
    b.prism(0.205, 0.005, (x, y, top + 0.32), t("broth"), sides=12)
    for k in range(3):
        a = math.radians(-60 + k * 60) + (math.pi / 2 if F.sign > 0 else -math.pi / 2)
        px, py = x + 0.11 * math.cos(a), y + 0.11 * math.sin(a)
        b.prism(0.065, 0.12, (px, py, top + 0.22), t("aluminium"), sides=6, top=False)
        hx, hy = x + 0.3 * math.cos(a), y + 0.3 * math.sin(a)
        b.tube((px, py, top + 0.34), (hx, hy, top + 0.46), 0.008, t("aluminium"))
        b.tube((hx, hy, top + 0.46), (hx + 0.02 * math.cos(a), hy + 0.02 * math.sin(a), top + 0.5), 0.014,
               t("wood_handle"))
    for sx in (-1, 1):
        b.box((0.06, 0.03, 0.03), (x + sx * 0.235, y, top + 0.33), t("steel_dark"))
    # the soup pot
    sx = x + (0.45 if c.x + 0.7 < F.x1 else -0.45)
    b.box((0.3, 0.3, 0.06), (sx, y, z + 0.03), t("burner"))
    b.prism(0.14, 0.22, (sx, y, z + 0.06), t("aluminium"), sides=10, top=False)
    b.prism(0.13, 0.005, (sx, y, z + 0.24), t("broth"), sides=10)
    b.tube((sx + 0.04, y, z + 0.22), (sx + 0.1, F.y(1.92), z + 0.48), 0.01, t("aluminium"))
    o = b.obj(ctx, tag + "_cooktop", origin=c.pos)
    scene.tag(o, "cpm_cooktop", c.name)
    out.cooktop.append(o)
    blue = flames.flame_material(ctx, "flame_blue_%d" % (rng.randrange(3)), flames.BLUE, 2.0, rng.randrange(1000))
    out.flames.append(flames.ring(ctx, tag + "_flame_ring", (x, y, top + 0.005), 0.15, 14, 0.06, 0.035, 0.03, blue, rng))
    out.flames.append(flames.ring(ctx, tag + "_flame_soup", (sx, y, z + 0.06), 0.1, 8, 0.04, 0.03, 0.02, blue, rng))
    # T11 (P1): the gas's blue glow on the pot's steel, and a warm light in the steam over the
    # broth: the noodle stall was the least striking from far away
    out.lights.append(light(ctx, tag + "_gas", "POINT", (x, y, top + 0.03), 12.0, "#3a7aff", radius=0.1))
    out.lights.append(light(ctx, tag + "_steam", "POINT", (x, F.y(1.75), top + 0.75), 22.0, "warm_lamp", radius=0.15))
    return out


def grill(ctx, F, c, rng, tag):
    """A long charcoal trough of glowing coals under a wire grate, skewers across it, licks of
    flame between them."""
    t = lambda k: mat(ctx, k)  # noqa: E731
    out = Out()
    b = Batch()
    x, y, z = c.x, c.y, c.z
    hw = min(0.5, (F.w - 0.5) / 2)
    d0, d1 = 1.48, 1.84
    y0, y1 = F.y(d0), F.y(d1)
    wall = t("steel_dark")
    b.span(x - hw, x + hw, y0, y1, z, z + 0.03, wall)
    b.span(x - hw, x + hw, y0, F.y(d0 + 0.025), z, z + 0.2, wall)
    b.span(x - hw, x + hw, F.y(d1 - 0.025), y1, z, z + 0.2, wall)
    b.span(x - hw, x - hw + 0.025, y0, y1, z, z + 0.2, wall)
    b.span(x + hw - 0.025, x + hw, y0, y1, z, z + 0.2, wall)
    for k in range(4):  # legs/feet and vents on the aisle face
        b.box((0.06, 0.01, 0.03), (x - hw + 0.15 + k * (2 * hw - 0.3) / 3, F.y(d1 + 0.005), z + 0.08), t("black"))
    # skewers across the trough, meat and peppers
    n = max(5, int(2 * hw / 0.09))
    for k in range(n):
        sx = x - hw + 0.08 + k * (2 * hw - 0.16) / max(1, n - 1)
        b.tube((sx, F.y(d0 - 0.06), z + 0.215), (sx, F.y(d1 + 0.05), z + 0.215), 0.004, t("bamboo_stick"))
        for j in range(4):
            dd = d0 + 0.06 + j * 0.075
            key = ("meat", "meat", "greens", "chili")[(j + k) % 4]
            b.box((0.035, 0.035, 0.03), (sx, F.y(dd), z + 0.22), t(key), rz=rng.random() * 0.5)
    o = b.obj(ctx, tag + "_cooktop", origin=c.pos)
    scene.tag(o, "cpm_cooktop", c.name)
    out.cooktop.append(o)
    # the coal bed and the grate: separate objects
    cb = Batch()
    cm = flames.pulse(t("coals"), rng.randrange(8), 3.0, 1.2, cycles=3)
    for k in range(int(2 * hw / 0.05)):
        cx = x - hw + 0.05 + k * 0.05
        for j in range(6):
            dd = d0 + 0.05 + j * 0.05
            cb.box((0.045, 0.045, 0.03 + rng.random() * 0.03), (cx, F.y(dd), z + 0.06 + rng.random() * 0.02), cm,
                   rz=rng.random())
    co = cb.obj(ctx, tag + "_coals", density=64)
    scene.tag(co, "cpm_flame", True)
    out.flames.append(co)
    gb = Batch()
    gb.span(x - hw + 0.03, x + hw - 0.03, F.y(d0 + 0.03), F.y(d1 - 0.03), z + 0.19, z + 0.195, t("grate"))
    out.props.append(_prop(ctx, gb, tag + "_grate", "grate", density=64))
    ember = flames.flame_material(ctx, "flame_ember_%d" % (rng.randrange(3)), flames.EMBER, 2.5, rng.randrange(1000))
    out.flames.append(flames.strip(ctx, tag + "_licks", (x - hw + 0.1, F.y(1.66), z + 0.09),
                                   (x + hw - 0.1, F.y(1.66), z + 0.09), int(2 * hw / 0.08), 0.16, 0.05, ember, rng))
    out.lights.append(flames.flame_light(ctx, tag + "_glow", (x, F.y(1.66), z + 0.32), 22.0, "coal",
                                         rng.randrange(1000), light))
    return out


def steamer(ctx, F, c, rng, tag):
    """Stacks of round bamboo steamer baskets with woven lids on a wide pot over blue flame, a
    lower stack beside it."""
    t = lambda k: mat(ctx, k)  # noqa: E731
    out = Out()
    b = Batch()
    x, y, z = c.x, c.y, c.z
    top = _burner(b, t, x, y, z, w=0.46, h=0.08, ring_r=0.16)
    b.prism(0.24, 0.12, (x, y, top + 0.02), t("aluminium"), sides=12)
    zz = top + 0.14
    for k in range(3 + rng.randrange(2)):
        b.prism(0.23, 0.075, (x, y, zz), t("bamboo"), sides=12)
        b.prism(0.235, 0.012, (x, y, zz + 0.075), t("wood_handle"), sides=12)
        zz += 0.087
    b.prism(0.23, 0.07, (x, y, zz), t("bamboo_lid"), sides=12, r_top=0.06)
    b.prism(0.03, 0.025, (x, y, zz + 0.07), t("wood_handle"), sides=6)
    # a second, lower stack on a small pot
    sx = x + (0.5 if c.x + 0.75 < F.x1 else -0.5)
    b.prism(0.17, 0.09, (sx, y, z), t("aluminium"), sides=10)
    zz = z + 0.09
    for k in range(2):
        b.prism(0.165, 0.065, (sx, y, zz), t("bamboo"), sides=10)
        zz += 0.068
    b.prism(0.165, 0.055, (sx, y, zz), t("bamboo_lid"), sides=10, r_top=0.05)
    o = b.obj(ctx, tag + "_cooktop", origin=c.pos)
    scene.tag(o, "cpm_cooktop", c.name)
    out.cooktop.append(o)
    blue = flames.flame_material(ctx, "flame_blue_%d" % (rng.randrange(3)), flames.BLUE, 2.0, rng.randrange(1000))
    out.flames.append(flames.ring(ctx, tag + "_flame_ring", (x, y, top + 0.005), 0.16, 14, 0.06, 0.035, 0.04, blue, rng))
    return out


def griddle(ctx, F, c, rng, tag):
    """A wide griddle plate on a burner box with knobs, crepes, eggs and a heap of greens on
    it, two spatulas and squeeze bottles; a row of blue flame under the plate's front lip."""
    t = lambda k: mat(ctx, k)  # noqa: E731
    out = Out()
    b = Batch()
    x, y, z = c.x, c.y, c.z
    hw = min(0.42, (F.w - 0.5) / 2)
    d0, d1 = 1.4, 1.92
    b.span(x - hw, x + hw, F.y(d0), F.y(d1), z, z + 0.1, t("steel_dark"))
    for k in range(4):
        kx = x - hw + 0.12 + k * (2 * hw - 0.24) / 3
        b.prism(0.018, 0.02, (kx, F.y(d1 + 0.0), z + 0.05), t("plastic_red"), sides=6)
    b.span(x - hw - 0.01, x + hw + 0.01, F.y(d0 - 0.01), F.y(d1 + 0.01), z + 0.1, z + 0.125, t("griddle_top"))
    for sx in (-1, 1):
        b.span(x + sx * (hw + 0.01), x + sx * (hw + 0.025), F.y(d0), F.y(d1), z + 0.125, z + 0.2, t("stainless"))
    pz = z + 0.127
    for k in range(3):
        px = x - hw * 0.55 + k * hw * 0.55
        b.prism(0.1, 0.008, (px, F.y(1.62 + (k % 2) * 0.1), pz), t("pancake"), sides=10)
        b.box((0.07, 0.02, 0.012), (px, F.y(1.62 + (k % 2) * 0.1), pz + 0.012), t("greens"), rz=rng.random())
    for k in range(3):
        ex = x + hw * 0.55 + (k - 1) * 0.08
        b.prism(0.04, 0.006, (ex, F.y(1.5), pz), t("cream"), sides=8)
        b.prism(0.016, 0.01, (ex, F.y(1.5), pz + 0.006), t("egg"), sides=6)
    for k in range(6):
        b.box((0.04, 0.04, 0.02), (x - 0.05 + rng.random() * 0.1, F.y(1.82 - rng.random() * 0.06), pz + 0.01),
              t("greens" if k % 2 else "meat"), rz=rng.random())
    for k, sx in enumerate((x - 0.12, x + 0.15)):  # spatulas
        b.box((0.1, 0.09, 0.004), (sx, F.y(1.55 + k * 0.15), pz + 0.006), t("aluminium"), rz=0.3 * (k - 0.5))
        b.tube((sx, F.y(1.55 + k * 0.15), pz + 0.01), (sx + 0.05, F.y(1.42 + k * 0.15), pz + 0.12), 0.01,
               t("wood_handle"))
    o = b.obj(ctx, tag + "_cooktop", origin=c.pos)
    scene.tag(o, "cpm_cooktop", c.name)
    out.cooktop.append(o)
    pb = Batch()  # squeeze bottles at the side
    bx = x + (hw + 0.12 if x + hw + 0.2 < F.x1 else -hw - 0.12)
    for k, key in enumerate(("chili_bottle", "plastic_yellow", "soy_bottle")):
        pb.prism(0.03, 0.17, (bx, F.y(1.5 + k * 0.08), z), t(key), sides=6)
        pb.prism(0.008, 0.04, (bx, F.y(1.5 + k * 0.08), z + 0.17), t("plastic_white"), sides=4, r_top=0.002)
    out.props.append(_prop(ctx, pb, tag + "_bottles", "bottles"))
    blue = flames.flame_material(ctx, "flame_blue_%d" % (rng.randrange(3)), flames.BLUE, 2.0, rng.randrange(1000))
    out.flames.append(flames.strip(ctx, tag + "_flames", (x - hw + 0.06, F.y(d1 + 0.005), z + 0.02),
                                   (x + hw - 0.06, F.y(d1 + 0.005), z + 0.02), int(2 * hw / 0.05), 0.045, 0.025, blue, rng))
    return out


def fryer(ctx, F, c, rng, tag):
    """A stainless two-well fryer of hot oil, two wire baskets of golden pieces in it with
    handles up toward the aisle, a burner window of blue flame in its front, a draining rack
    of fried things under a glowing heat lamp."""
    t = lambda k: mat(ctx, k)  # noqa: E731
    out = Out()
    b = Batch()
    x, y, z = c.x, c.y, c.z
    hw = min(0.36, (F.w - 0.5) / 2)
    d0, d1 = 1.38, 1.92
    s = t("stainless")
    b.span(x - hw, x + hw, F.y(d0), F.y(d1), z + 0.0, z + 0.03, s)  # floor of the body
    b.span(x - hw, x + hw, F.y(d0), F.y(d0 + 0.04), z, z + 0.3, s)
    b.span(x - hw, x + hw, F.y(d1 - 0.03), F.y(d1), z + 0.11, z + 0.3, s)  # front, over the window
    b.span(x - hw, x + hw, F.y(d1 - 0.03), F.y(d1), z, z + 0.035, t("black"))
    for sx in (-hw, -0.02, hw - 0.04):
        b.span(x + sx, x + sx + 0.04, F.y(d0), F.y(d1), z, z + 0.3, s)
    b.span(x - hw + 0.04, x - 0.02, F.y(d0 + 0.04), F.y(d1 - 0.03), z + 0.035, z + 0.1, t("burner"))
    b.span(x + 0.02, x + hw - 0.04, F.y(d0 + 0.04), F.y(d1 - 0.03), z + 0.035, z + 0.1, t("burner"))
    for k in range(2):  # dials on the front
        b.prism(0.02, 0.015, (x - hw / 2 + k * hw, F.y(d1 + 0.0), z + 0.2), t("plastic_red"), sides=6)
    for k, bx in enumerate((x - hw / 2 - 0.01, x + hw / 2 + 0.01)):  # oil wells, baskets of food
        b.span(bx - hw / 2 + 0.03, bx + hw / 2 - 0.03, F.y(d0 + 0.04), F.y(d1 - 0.03), z + 0.24, z + 0.25,
               t("oil_hot"))
        lift = 0.1 if k == 0 else 0.0
        b.span(bx - 0.1, bx + 0.1, F.y(1.5), F.y(1.78), z + 0.18 + lift, z + 0.3 + lift, t("grate"))
        for j in range(6):
            b.box((0.05, 0.04, 0.03), (bx - 0.06 + (j % 3) * 0.06, F.y(1.56 + (j // 3) * 0.12), z + 0.27 + lift),
                  t("fried"), rz=rng.random())
        b.tube((bx, F.y(1.78), z + 0.3 + lift), (bx, F.y(1.98), z + 0.46 + lift), 0.008, t("steel_dark"))
        b.tube((bx, F.y(1.98), z + 0.46 + lift), (bx, F.y(2.03), z + 0.51 + lift), 0.016, t("rubber"))
    o = b.obj(ctx, tag + "_cooktop", origin=c.pos)
    scene.tag(o, "cpm_cooktop", c.name)
    out.cooktop.append(o)
    rb = Batch()  # the draining rack of fried things under a heat lamp
    rx = x + (hw + 0.22 if x + hw + 0.4 < F.x1 else -hw - 0.22)
    rb.span(rx - 0.16, rx + 0.16, F.y(1.42), F.y(1.88), z, z + 0.03, t("aluminium"))
    for k in range(14):
        rb.box((0.05, 0.04, 0.035), (rx - 0.12 + (k % 5) * 0.06, F.y(1.5 + (k // 5) * 0.13 + rng.random() * 0.04),
                                     z + 0.045 + (k // 10) * 0.03), t("fried"), rz=rng.random())
    for k in range(3):  # paper cones
        rb.prism(0.035, 0.12, (rx - 0.1 + k * 0.1, F.y(1.95), z + 0.0), t("cream"), sides=5, r_top=0.05)
    rb.tube((rx - 0.17, F.y(1.45), z), (rx - 0.17, F.y(1.45), z + 0.5), 0.012, t("steel_dark"))
    rb.tube((rx - 0.17, F.y(1.45), z + 0.5), (rx, F.y(1.62), z + 0.5), 0.012, t("steel_dark"))
    rb.span(rx - 0.14, rx + 0.14, F.y(1.5), F.y(1.78), z + 0.47, z + 0.53, t("steel_dark"))
    rb.span(rx - 0.12, rx + 0.12, F.y(1.52), F.y(1.76), z + 0.465, z + 0.47, t("heat_lamp"))
    out.props.append(_prop(ctx, rb, tag + "_rack", "fried_rack"))
    # T11 (P1): the heat lamp 8 -> 26 W, and a warm light over the oil: the fryer was the dimmest stall
    out.lights.append(light(ctx, tag + "_heat", "POINT", (rx, F.y(1.64), z + 0.4), 26.0, "#ff6a2a", radius=0.08))
    out.lights.append(light(ctx, tag + "_oil", "POINT", (x, F.y(1.75), z + 0.7), 20.0, "warm_lamp", radius=0.12))
    blue = flames.flame_material(ctx, "flame_blue_%d" % (rng.randrange(3)), flames.BLUE, 2.0, rng.randrange(1000))
    out.flames.append(flames.strip(ctx, tag + "_pilots", (x - hw + 0.06, F.y(d1 - 0.06), z + 0.035),
                                   (x + hw - 0.06, F.y(d1 - 0.06), z + 0.035), int(2 * hw / 0.045), 0.06, 0.025,
                                   blue, rng))
    return out


def kettle(ctx, F, c, rng, tag):
    """A kettle on a small burner, three tall dispensers of lit drinks, a stack of cups and a
    blender: a drinks stall."""
    t = lambda k: mat(ctx, k)  # noqa: E731
    out = Out()
    b = Batch()
    x, y, z = c.x, c.y, c.z
    top = _burner(b, t, x, y, z, w=0.32, h=0.07, ring_r=0.1)
    kz = top + 0.02
    b.lathe([(0.11, 0.0), (0.135, 0.05), (0.13, 0.14), (0.08, 0.2), (0.035, 0.22), (0.0, 0.225)], (x, y, kz),
            t("copper"), sides=10)
    b.prism(0.02, 0.03, (x, y, kz + 0.22), t("black"), sides=6)
    sdir = 1.0 if c.x - F.x0 > F.x1 - c.x else -1.0
    b.tube((x + sdir * 0.11, y, kz + 0.06), (x + sdir * 0.22, y, kz + 0.17), 0.015, t("copper"), sides=5)
    b.path([(x - sdir * 0.08, y, kz + 0.19), (x - sdir * 0.06, y, kz + 0.32), (x + sdir * 0.06, y, kz + 0.32),
            (x + sdir * 0.08, y, kz + 0.19)], 0.01, t("black"))
    o = b.obj(ctx, tag + "_cooktop", origin=c.pos)
    scene.tag(o, "cpm_cooktop", c.name)
    out.cooktop.append(o)
    # the drink dispensers: lit jars on the counter, away from the kettle
    db = Batch()
    room = [k for k in (0.45, 0.72, 0.99, 1.26, 1.53, 1.8) if F.x0 + 0.15 < c.x - k * sdir < F.x1 - 0.15]
    liqs = ["liq_pink", "liq_green", "liq_amber", "liq_violet"]
    rng.shuffle(liqs)
    for k, off in enumerate(room[:3]):
        jx = c.x - off * sdir
        db.prism(0.1, 0.34, (jx, F.y(1.6), z), t(liqs[k]), sides=8)
        db.prism(0.105, 0.03, (jx, F.y(1.6), z + 0.34), t("black"), sides=8)
        db.box((0.03, 0.05, 0.03), (jx, F.y(1.71), z + 0.06), t("plastic_white"))
    if not db.empty():
        out.props.append(_prop(ctx, db, tag + "_dispensers", "dispenser"))
    cb = Batch()  # cups and a blender
    cx = c.x - (room[3] if len(room) > 3 else 0.35) * sdir
    for k in range(6):
        cb.prism(0.04 - 0.0, 0.06, (cx, F.y(1.85), z + k * 0.02), t("cups"), sides=6, r_top=0.045, top=False)
    cb.box((0.12, 0.12, 0.1), (cx, F.y(1.5), z + 0.05), t("plastic_white"))
    cb.prism(0.05, 0.2, (cx, F.y(1.5), z + 0.1), t("liq_pink"), sides=6, r_top=0.07)
    out.props.append(_prop(ctx, cb, tag + "_cups", "cups"))
    blue = flames.flame_material(ctx, "flame_blue_%d" % (rng.randrange(3)), flames.BLUE, 2.0, rng.randrange(1000))
    out.flames.append(flames.ring(ctx, tag + "_flame_ring", (x, y, top + 0.005), 0.1, 10, 0.05, 0.03, 0.02, blue, rng))
    return out


BUILDERS = {"wok": wok, "pot": pot, "grill": grill, "steamer": steamer, "griddle": griddle, "fryer": fryer,
            "kettle": kettle}
"""COOKTOP_KIND value to its builder."""


def build(ctx, F, c, rng, tag):
    """The cooktop `c` (a `layout.Cooktop`) of the stall framed by F."""
    return BUILDERS[c.kind](ctx, F, c, rng, tag)
