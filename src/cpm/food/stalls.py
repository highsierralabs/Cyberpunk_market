"""A food stall in its slot: the frame (pipe or timber posts and beams), the counter (its front
in one of several finishes, a top of steel, timber or tile; on a food bar a deeper top with
a lit strip under its lip, place settings and stools), the awning (striped canvas,
corrugated sheet or tarp) sloping from the wall to its front edge with the stall's name on
its valance, the back (a tiled splash-back, shelves of jars, bottles and bowls, a lit menu
board, gas bottles and crates on the floor), the lamp (a bare bulb, a fluorescent tube or
paper lanterns) and the cooktop (`cooktops`).

The variation is drawn from shuffled decks (frame, awning, counter front, top, lamp), so
neighbours differ and every finish is used. The cook's floor (`Stall.work`) stays empty.
"""
import math

from cpm.core import layout as L, materials, scene

from . import cooktops, textures
from .kit import PROP_DENSITY, Batch, Frame, light
from .textures import mat

AWNING_FRONT = L.STALL_DEPTH + L.AWNING_OVERHANG
"""The awning's front edge, d = 2.35 (|y| = 2.15)."""
SHELF_Z = (1.02, 1.42)
SPLASH = (0.0, 0.015)
"""The splash-back's distance from the wall (d)."""
FRAMES = ("pipe", "timber", "pipe_red")
AWNINGS = ("awn_red", "awn_green", "awn_blue", "awn_yellow", "awn_pink", "corr_rust", "corr_teal", "tarp_blue",
           "tarp_orange", "tarp_green")
FRONTS = ("stainless", "plywood", "tiles_teal", "tiles_white", "tiles_red", "painted_green", "painted_red",
          "painted_blue", "painted_yellow")
TOPS = ("stainless", "timber", "tiles_white", "stainless")
LAMPS = ("bulb", "tube", "lantern", "bulb", "tube")
STOOLS = ("vinyl_red", "vinyl_teal", "vinyl_yellow")
SPLASHES = ("shelf_back", "splash_teal", "splash_red", "timber", "corr_rust", "side_blue")


class Deck:
    """Draws from a list in shuffled rounds, never the same item twice running."""

    def __init__(self, items, rng):
        self.items, self.rng, self.pile, self.last = list(items), rng, [], None

    def draw(self):
        if not self.pile:
            self.pile = list(self.items)
            self.rng.shuffle(self.pile)
            if len(self.pile) > 1 and self.pile[-1] == self.last:
                self.pile[0], self.pile[-1] = self.pile[-1], self.pile[0]
        self.last = self.pile.pop()
        return self.last


def awning_z_at(s, d):
    """The awning's underside at distance d: from awning_z + 0.25 at the wall down to awning_z
    at its front edge."""
    zw, ze = s.awning_z + 0.25, s.awning_z
    return zw - (zw - ze) * d / AWNING_FRONT


def _post_mat(t, style):
    return t("timber") if style == "timber" else t(style)


def frame_body(ctx, F, style, t):
    """Posts at the four corners, beams along the top, the side rails; tagged cpm_stall."""
    s = F.s
    b = Batch()
    pm = _post_mat(t, style)
    r = 0.035 if style == "timber" else 0.025
    corners = [(F.x0 + 0.04, 0.04), (F.x1 - 0.04, 0.04), (F.x0 + 0.04, 1.97), (F.x1 - 0.04, 1.97)]
    for x, d in corners:
        top = awning_z_at(s, d)
        if style == "timber":
            F.box(b, 2 * r, 2 * r, top, x, d, top / 2, pm)
        else:
            b.tube((x, F.y(d), 0.0), (x, F.y(d), top), r, pm, sides=6, caps=True)
            b.prism(r * 1.8, 0.02, (x, F.y(d), 0.0), pm, sides=6)
    for x in (F.x0 + 0.04, F.x1 - 0.04):  # side beams from the wall to the front post, and a rail
        p0 = (x, F.y(0.04), awning_z_at(s, 0.04) - 0.04)
        p1 = (x, F.y(1.97), awning_z_at(s, 1.97) - 0.04)
        if style == "timber":
            b.tube(p0, p1, 0.035, pm, sides=4)
        else:
            b.tube(p0, p1, 0.02, pm, sides=6)
        b.tube((x, F.y(0.04), 1.1), (x, F.y(1.97), 1.1), 0.015, pm, sides=4)
    z = awning_z_at(s, 1.97) - 0.04
    b.tube((F.x0 + 0.04, F.y(1.97), z), (F.x1 - 0.04, F.y(1.97), z), 0.03 if style == "timber" else 0.02, pm,
           sides=4 if style == "timber" else 6)
    # low side panels over the cook's end strips, and full ones over the back strip
    side = t("corr_rust") if style == "timber" else t("side_green" if style == "pipe" else "side_red")
    for x0, x1 in ((F.x0 + 0.02, F.x0 + 0.04), (F.x1 - 0.04, F.x1 - 0.02)):
        F.span(b, x0, x1, 0.06, 1.3, 0.0, 0.95, side)
        F.span(b, x0, x1, 0.06, 0.45, 0.95, awning_z_at(s, 0.45) - 0.02, side)
    o = b.obj(ctx, s.name + "_frame")
    scene.tag(o, "cpm_stall", s.name)
    return o


def awning(ctx, F, key, name_canvas, lit, t):
    """The awning slab from the wall to its front edge and the valance with the stall's name;
    tagged cpm_stall."""
    s = F.s
    b = Batch()
    m = t(key)
    ax0, ax1 = F.x0 - 0.1, F.x1 + 0.1
    th = 0.03
    pts = [(ax0, 0.0), (ax1, 0.0), (ax1, AWNING_FRONT), (ax0, AWNING_FRONT)]
    bot = [(x, F.y(d), awning_z_at(s, d)) for x, d in pts]
    top = [(x, y, z + th) for x, y, z in bot]
    b.poly(bot + top, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)
    ze = s.awning_z
    # the valance: a backing strip and the name board in front of it
    F.span(b, ax0 + 0.02, ax1 - 0.02, AWNING_FRONT - 0.05, AWNING_FRONT - 0.03, ze - 0.24, ze + 0.01, m)
    nb = textures.picture(ctx, "name_" + s.name, name_canvas, kind="emit" if lit else "surface",
                          strength=1.3)
    F.quad(b, ax0 + 0.06, ax1 - 0.06, AWNING_FRONT - 0.025, ze - 0.22, ze - 0.01, nb)
    o = b.obj(ctx, s.name + "_awning")
    scene.tag(o, "cpm_stall", s.name)
    return o


def counter(ctx, F, front, top, t, strip_color):
    """The counter at the aisle: a body in its front finish, a kick plate, the top; a food
    bar's top runs out over the aisle with a lit strip under its lip. Tagged cpm_stall."""
    s = F.s
    b = Batch()
    d1 = 2.0
    F.span(b, F.x0 + 0.03, F.x1 - 0.03, 1.3, d1, 0.06, 0.91, t(front))
    F.span(b, F.x0 + 0.05, F.x1 - 0.05, 1.32, d1 - 0.02, 0.0, 0.06, t("black"))
    over = 0.25 if s.bar else 0.04
    F.span(b, F.x0, F.x1, 1.28, d1 + over, 0.91, L.COUNTER_Z, t(top))
    if s.bar:
        strip = materials.neon(strip_color, 2.2, name=ctx.name("strip_" + strip_color))
        F.span(b, F.x0 + 0.06, F.x1 - 0.06, d1 + over - 0.03, d1 + over - 0.01, 0.885, 0.905, strip)
        for k in range(int((s.width - 0.2) / 0.6)):  # brackets under the overhang
            x = F.x0 + 0.4 + k * 0.6
            F.span(b, x - 0.015, x + 0.015, d1, d1 + over - 0.04, 0.84, 0.91, t("steel_dark"))
        # the foot rail along the bar front
        b.tube((F.x0 + 0.1, F.y(d1 + 0.12), 0.22), (F.x1 - 0.1, F.y(d1 + 0.12), 0.22), 0.015, t("aluminium"), sides=6)
        for x in (F.x0 + 0.1, F.x1 - 0.1):
            b.tube((x, F.y(d1 + 0.12), 0.22), (x, F.y(d1), 0.22), 0.012, t("aluminium"), sides=4)
    o = b.obj(ctx, s.name + "_counter")
    scene.tag(o, "cpm_stall", s.name)
    return o


def back(ctx, F, rng, t, menu_canvas, splash="shelf_back"):
    """The splash-back, two shelves of goods, the lit menu board; the gas bottles and crates on
    the floor. Returns the objects (the back tagged cpm_stall, the rest cpm_prop)."""
    s = F.s
    out = []
    b = Batch()
    F.span(b, F.x0 + 0.05, F.x1 - 0.05, SPLASH[0], SPLASH[1], 0.85, 2.3, t(splash))
    for z in SHELF_Z:
        F.span(b, F.x0 + 0.08, F.x1 - 0.08, 0.03, 0.4, z - 0.025, z, t("timber"))
        for x in (F.x0 + 0.2, F.x1 - 0.2):
            F.span(b, x - 0.01, x + 0.01, 0.02, 0.36, z - 0.12, z - 0.025, t("steel_dark"))
    o = b.obj(ctx, s.name + "_back")
    scene.tag(o, "cpm_stall", s.name)
    out.append(o)
    # the menu board on the splash-back, off-centre
    w = min(0.9, s.width - 0.6)
    mx = F.x0 + 0.3 + w / 2 + rng.random() * max(0.0, s.width - 0.6 - w)
    mb = Batch()
    F.span(mb, mx - w / 2 - 0.02, mx + w / 2 + 0.02, SPLASH[1], SPLASH[1] + 0.02, 1.7, 2.32, t("black"))
    F.quad(mb, mx - w / 2, mx + w / 2, SPLASH[1] + 0.022, 1.72, 2.3,
           textures.picture(ctx, "menu_" + s.name, menu_canvas, strength=1.4))
    o = mb.obj(ctx, s.name + "_menu", density=PROP_DENSITY)
    scene.tag(o, "cpm_prop", "menu")
    out.append(o)
    # the goods on the shelves
    g = Batch()
    for z in SHELF_Z:
        x = F.x0 + 0.16
        while x < F.x1 - 0.16:
            k = rng.randrange(6)
            d = 0.12 + rng.random() * 0.15
            if k == 0:
                g.prism(0.05, 0.13, F.p(x, d, z), t("jars_a" if rng.random() < 0.5 else "jars_b"), sides=6)
                g.prism(0.052, 0.02, F.p(x, d, z + 0.13), t("plastic_red"), sides=6)
                x += 0.13
            elif k == 1:
                key = ("soy_bottle", "chili_bottle", "oil_bottle", "green_bottle")[rng.randrange(4)]
                for j in range(2 + rng.randrange(3)):
                    g.prism(0.03, 0.17, F.p(x, d, z), t(key), sides=6)
                    g.prism(0.012, 0.07, F.p(x, d, z + 0.17), t(key), sides=4)
                    x += 0.07
                x += 0.04
            elif k == 2:
                for j in range(4 + rng.randrange(4)):
                    g.prism(0.075, 0.025, F.p(x, d, z + j * 0.027), t("bowls"), sides=8, r_top=0.085)
                x += 0.2
            elif k == 3:
                F.box(g, 0.18, 0.2, 0.13, x + 0.05, 0.2, z + 0.065, t(("crate_red", "crate_blue", "crate_yellow")[rng.randrange(3)]))
                x += 0.24
            elif k == 4:
                g.prism(0.06, 0.16, F.p(x, d, z), t("aluminium"), sides=8)
                x += 0.15
            else:
                x += 0.1
    o = g.obj(ctx, s.name + "_goods", density=PROP_DENSITY)
    scene.tag(o, "cpm_prop", "shelf_goods")
    out.append(o)
    # gas bottles and crates on the floor of the back strip
    end = F.x0 + 0.22 if rng.random() < 0.5 else F.x1 - 0.22
    for k in range(1 + (s.width > 2.7)):
        gb = Batch()
        gx = end + (k * 0.32 if end < F.cx else -k * 0.32)
        gm = t(("gas_red", "gas_blue", "gas_yellow")[rng.randrange(3)])
        gb.prism(0.14, 0.5, F.p(gx, 0.22, 0.0), gm, sides=8)
        gb.prism(0.14, 0.08, F.p(gx, 0.22, 0.5), gm, sides=8, r_top=0.05)
        gb.prism(0.03, 0.06, F.p(gx, 0.22, 0.58), t("aluminium"), sides=6)
        o = gb.obj(ctx, "%s_gas_%d" % (s.name, k), density=PROP_DENSITY)
        scene.tag(o, "cpm_prop", "gas_bottle")
        out.append(o)
    cb = Batch()
    cx = F.x1 - 0.35 if end < F.cx else F.x0 + 0.35
    cm = t(("crate_red", "crate_blue", "crate_yellow")[rng.randrange(3)])
    for k in range(1 + rng.randrange(3)):
        F.box(cb, 0.42, 0.34, 0.28, cx, 0.22, 0.14 + k * 0.285, cm, rz=(rng.random() - 0.5) * 0.15)
    if rng.random() < 0.6:
        F.box(cb, 0.3, 0.3, 0.02, cx, 0.22, 0.15 + (k + 1) * 0.285 - 0.13, t("cloth_towel"))
    o = cb.obj(ctx, s.name + "_crates", density=PROP_DENSITY)
    scene.tag(o, "cpm_prop", "crate")
    out.append(o)
    return out


def utensils(ctx, F, rng, t):
    """A rail of hanging ladles, spiders and cleavers along one side beam (outside the cook's
    floor, in the end strip); a towel over the other side rail. cpm_prop=utensils."""
    s = F.s
    b = Batch()
    x = F.x0 + 0.08 if rng.random() < 0.5 else F.x1 - 0.08
    zr = awning_z_at(s, 1.2) - 0.18
    b.tube((x, F.y(0.5), zr), (x, F.y(1.25), zr), 0.008, t("aluminium"), sides=4)
    for k in range(5):
        d = 0.56 + k * 0.16
        kind = k % 3
        b.tube((x, F.y(d), zr), (x, F.y(d), zr - 0.32), 0.006, t("aluminium"), sides=4)
        if kind == 0:
            b.lathe([(0.0, 0.0), (0.045, 0.02), (0.05, 0.035)], (x, F.y(d), zr - 0.36), t("aluminium"), sides=6)
        elif kind == 1:
            b.prism(0.06, 0.012, (x, F.y(d), zr - 0.34), t("grate"), sides=8)
        else:
            F.box(b, 0.012, 0.1, 0.07, x, d, zr - 0.36, t("stainless"))
    tx = F.x1 - 0.04 if x < F.cx else F.x0 + 0.04
    F.span(b, tx - 0.025, tx + 0.025, 0.7, 0.95, 0.85, 1.12, t("cloth_towel"))
    o = b.obj(ctx, s.name + "_utensils", density=PROP_DENSITY)
    scene.tag(o, "cpm_prop", "utensils")
    return o


def hanging_roast(ctx, F, rng, t, avoid):
    """Lacquered roast birds hung from the front beam at the counter's free end (wok and grill
    stalls). cpm_prop=roast; None when there is no free end."""
    s = F.s
    for x in (F.x1 - 0.32, F.x0 + 0.32):
        if all(abs(x - a) > 0.55 for a in avoid):
            break
    else:
        return None
    b = Batch()
    zb = awning_z_at(s, 1.97) - 0.06
    b.tube((x - 0.25, F.y(1.9), zb), (x + 0.25, F.y(1.9), zb), 0.01, t("steel_dark"), sides=4)
    for k in range(3):
        hx = x - 0.18 + k * 0.18
        b.tube((hx, F.y(1.9), zb), (hx, F.y(1.9), zb - 0.18), 0.004, t("steel_dark"), sides=3)
        b.lathe([(0.0, 0.0), (0.06, 0.05), (0.085, 0.14), (0.07, 0.24), (0.025, 0.3), (0.0, 0.31)],
                (hx, F.y(1.9), zb - 0.5), t("roast"), sides=6, rz=rng.random())
    o = b.obj(ctx, s.name + "_roast", density=PROP_DENSITY)
    scene.tag(o, "cpm_prop", "roast")
    return o


def counter_food(ctx, F, rng, t, avoid):
    """Trays, bowls and price cards on the counter away from the cooktops. cpm_prop=ingredients."""
    s = F.s
    sub = s.sub
    b = Batch()
    xs = [x for x in (F.x0 + 0.3, F.x0 + 0.65, F.x1 - 0.3, F.x1 - 0.65)
          if all(abs(x - a) > 0.5 for a in avoid)]
    if s.bar:  # the bar's seats take the aisle half of the top: keep trays to its cook's end
        xs = [x for x in xs if x < F.x0 + 1.2]
    trays = {"wok": ("greens", "chili", "meat"), "noodles": ("noodles", "greens", "egg"),
             "grill": ("skewers", "skewers", "chili"), "steamer": ("buns", "buns", "greens"),
             "griddle": ("egg", "greens", "batter"), "fryer": ("fried", "fried", "chili"),
             "drinks": ("cups", "liq_amber", "greens")}[sub]
    for k, x in enumerate(xs[:3]):
        key = trays[k % len(trays)]
        F.span(b, x - 0.14, x + 0.14, 1.45, 1.75, L.COUNTER_Z, L.COUNTER_Z + 0.025, t("aluminium"))
        if key in ("egg",):
            for j in range(6):
                b.prism(0.025, 0.05, F.p(x - 0.08 + (j % 3) * 0.08, 1.53 + (j // 3) * 0.12, L.COUNTER_Z + 0.025),
                        t("egg"), sides=6, r_top=0.018)
        else:
            F.span(b, x - 0.12, x + 0.12, 1.47, 1.73, L.COUNTER_Z + 0.025, L.COUNTER_Z + 0.045, t(key))
    if not s.bar:  # a stack of bowls and a chopstick pot at the front
        x = xs[-1] if xs else F.x0 + 0.25
        for j in range(5):
            b.prism(0.07, 0.025, F.p(x, 1.9, L.COUNTER_Z + j * 0.027), t("bowls"), sides=8, r_top=0.08)
        b.prism(0.04, 0.12, F.p(x + 0.15, 1.88, L.COUNTER_Z), t("bamboo"), sides=6)
        for j in range(6):
            a = j * 1.05
            b.tube(F.p(x + 0.15 + 0.015 * math.cos(a), 1.88 + 0.015 * math.sin(a), L.COUNTER_Z + 0.05),
                   F.p(x + 0.15 + 0.025 * math.cos(a), 1.88 + 0.025 * math.sin(a), L.COUNTER_Z + 0.24), 0.004,
                   t("wood_handle"), sides=3)
    if b.empty():
        return None
    o = b.obj(ctx, s.name + "_food", density=PROP_DENSITY)
    scene.tag(o, "cpm_prop", "ingredients")
    return o


def place_settings(ctx, F, t):
    """A bowl, chopsticks and a cup on the bar top in front of every stool. cpm_prop=bowls."""
    s = F.s
    b = Batch()
    for seat in L.seats_of(s.name).values():
        x = seat.x
        b.lathe([(0.03, 0.0), (0.06, 0.03), (0.075, 0.06)], F.p(x, 2.05, L.COUNTER_Z), t("bowls"), sides=8)
        b.prism(0.065, 0.005, F.p(x, 2.05, L.COUNTER_Z + 0.045), t("broth"), sides=8)
        b.tube(F.p(x + 0.1, 1.95, L.COUNTER_Z + 0.006), F.p(x + 0.11, 2.17, L.COUNTER_Z + 0.006), 0.004,
               t("wood_handle"), sides=3)
        b.tube(F.p(x + 0.12, 1.95, L.COUNTER_Z + 0.006), F.p(x + 0.13, 2.17, L.COUNTER_Z + 0.006), 0.004,
               t("wood_handle"), sides=3)
        b.prism(0.035, 0.09, F.p(x - 0.14, 2.1, L.COUNTER_Z), t("cups"), sides=6, r_top=0.04, top=False)
    o = b.obj(ctx, s.name + "_settings", density=PROP_DENSITY)
    scene.tag(o, "cpm_prop", "bowls")
    return o


def stool(ctx, seat, key, t):
    """A bar stool at a SEATS place: a vinyl seat on a steel post with a foot ring and a
    round foot; origin at the floor under it; tagged cpm_seat."""
    b = Batch()
    x, y = seat.x, seat.y
    top = L.SEAT_Z
    b.prism(0.2, 0.025, (x, y, 0.0), t("steel_dark"), sides=8, r_top=0.17)
    b.tube((x, y, 0.025), (x, y, top - 0.06), 0.025, t("aluminium"), sides=6)
    b.prism(0.15, 0.02, (x, y, 0.26), t("aluminium"), sides=8)
    b.prism(0.16, 0.025, (x, y, top - 0.065), t("steel_dark"), sides=8)
    b.prism(0.18, 0.04, (x, y, top - 0.04), t(key), sides=10)
    o = b.obj(ctx, seat.name, origin=(x, y, 0.0), density=PROP_DENSITY)
    scene.tag(o, "cpm_seat", seat.name)
    return o


def lamp(ctx, F, style, t, avoid, color):
    """The stall's lamp and its light(s): a bare bulb under a tin shade on its cord, a
    fluorescent tube under the awning, or two paper lanterns at the front corners."""
    s = F.s
    out = []
    b = Batch()
    if style == "tube":
        d = 1.82
        z = awning_z_at(s, d) - 0.05
        x0, x1 = F.x0 + 0.3, min(F.x1 - 0.3, F.x0 + 0.3 + 1.2)
        F.span(b, x0, x1, d - 0.04, d + 0.04, z, z + 0.03, t("steel_dark"))
        b.tube((x0 + 0.05, F.y(d), z - 0.02), (x1 - 0.05, F.y(d), z - 0.02), 0.016, t("tube_light"), sides=6)
        o = b.obj(ctx, s.name + "_lamp", density=PROP_DENSITY)
        out.append(o)
        out.append(light(ctx, s.name + "_light", "POINT", ((x0 + x1) / 2, F.y(d), z - 0.12), 45.0, "#d8f0ff",
                         radius=0.2))
        if s.bar:
            out.append(light(ctx, s.name + "_light_b", "POINT", (F.x1 - 0.8, F.y(1.9), z - 0.15), 30.0, "warm_lamp",
                             radius=0.08))
        return out
    if style == "lantern":
        cols = ("lantern_red", "lantern_amber")
        for k, x in enumerate((F.x0 + 0.25, F.x1 - 0.25)):
            d = 2.18
            zt = awning_z_at(s, d)
            b.tube((x, F.y(d), zt), (x, F.y(d), zt - 0.12), 0.004, t("cord"), sides=3)
            b.lathe([(0.04, 0.0), (0.13, 0.07), (0.15, 0.17), (0.13, 0.27), (0.04, 0.34)], (x, F.y(d), zt - 0.46),
                    t(cols[k % 2]), sides=8, close_top=True)
            b.prism(0.045, 0.03, (x, F.y(d), zt - 0.49), t("black"), sides=8)
            out.append(light(ctx, "%s_lantern_%d" % (s.name, k), "POINT", (x, F.y(d), zt - 0.3), 6.0, "#ff6a3a",
                             radius=0.1))
        o = b.obj(ctx, s.name + "_lamp", density=PROP_DENSITY)
        out.insert(0, o)
        x = _free_x(F, avoid)
        out.append(light(ctx, s.name + "_light", "POINT", (x, F.y(1.75), awning_z_at(s, 1.75) - 0.25), 35.0,
                         "warm_lamp", radius=0.08))
        return out
    # a bare bulb (two on a bar)
    xs = [_free_x(F, avoid)]
    if s.bar:
        xs.append(F.x1 - 0.6)
    bm = textures.bulb(ctx, "bulb", "#ffc890", 10.0)
    for k, x in enumerate(xs):
        d = 1.75
        zt = awning_z_at(s, d)
        zb = zt - 0.42
        b.tube((x, F.y(d), zt), (x, F.y(d), zb + 0.12), 0.004, t("cord"), sides=3)
        b.prism(0.16, 0.09, (x, F.y(d), zb + 0.03), t("painted_green" if k % 2 == 0 else "painted_red"), sides=8,
                r_top=0.04, caps=False)
        b.lathe([(0.0, 0.0), (0.035, 0.02), (0.04, 0.05), (0.02, 0.08)], (x, F.y(d), zb - 0.02), bm, sides=6)
        out.append(light(ctx, "%s_light_%d" % (s.name, k), "POINT", (x, F.y(d), zb - 0.04), 40.0, "warm_lamp",
                         radius=0.05))
    o = b.obj(ctx, s.name + "_lamp", density=PROP_DENSITY)
    out.insert(0, o)
    return out


def _free_x(F, avoid):
    """An x over the counter at least 0.45 m from the cooktops if the stall allows it."""
    best, bd = F.cx, -1.0
    for k in range(9):
        x = F.x0 + 0.3 + k * (F.w - 0.6) / 8
        d = min(abs(x - a) for a in avoid) if avoid else 9.0
        if d > bd:
            best, bd = x, d
    return best


def build_stall(ctx, s, rng, pick, names):
    """Everything of one food stall. Returns the objects made."""
    t = lambda k: mat(ctx, k)  # noqa: E731
    F = Frame(s)
    objs = []
    style = pick["frame"].draw()
    objs.append(frame_body(ctx, F, style, t))
    lit = rng.random() < 0.5
    name = names
    objs.append(awning(ctx, F, pick["awning"].draw(), textures.name_board(s.sub, name, rng.randrange(999), lit), lit, t))
    objs.append(counter(ctx, F, pick["front"].draw(), pick["top"].draw(), t, textures.KIND_COLOR[s.sub]))
    objs += back(ctx, F, rng, t, textures.menu_board(s.sub, name, rng.randrange(9999)), pick["splash"].draw())
    objs.append(utensils(ctx, F, rng, t))
    tops = L.cooktops_of(s.name)
    avoid = [c.x for c in tops.values()]
    for c in tops.values():
        out = cooktops.build(ctx, F, c, rng, c.name)
        objs += out.cooktop + out.flames + out.props + out.lights
    if s.sub in ("wok", "grill"):
        o = hanging_roast(ctx, F, rng, t, avoid)
        if o is not None:
            objs.append(o)
    o = counter_food(ctx, F, rng, t, avoid)
    if o is not None:
        objs.append(o)
    if s.bar:
        objs.append(place_settings(ctx, F, t))
        key = pick["stool"].draw()
        for seat in L.seats_of(s.name).values():
            objs.append(stool(ctx, seat, key, t))
    objs += lamp(ctx, F, pick["lamp"].draw(), t, avoid, textures.KIND_COLOR[s.sub])
    return objs


def build_all(ctx):
    """Every food stall of the layout, sides in turn, in x order. Returns the objects."""
    rng = ctx.child_rng("stalls")
    pick = {"frame": Deck(FRAMES, rng), "awning": Deck(AWNINGS, rng), "front": Deck(FRONTS, rng),
            "top": Deck(TOPS, rng), "lamp": Deck(LAMPS, rng), "stool": Deck(STOOLS, rng),
            "splash": Deck(SPLASHES, rng)}
    used = {}
    objs = []
    for side in L.SIDES:
        for s in sorted(L.stalls_of("food", side).values(), key=lambda q: q.x0):
            pool = textures.NAMES[s.sub]
            k = used.get(s.sub, 0)
            used[s.sub] = k + 1
            objs += build_stall(ctx, s, ctx.child_rng("stall." + s.name), pick, pool[k % len(pool)])
    return objs
