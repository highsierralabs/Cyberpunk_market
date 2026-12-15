"""alley.plan: where the alley module puts everything, in pure Python (no Blender), so the tests
read the same plan the build follows.

Every prop is an `Item`: a kind (its `cpm_prop` value), a base point (the floor point under
its middle, or the hook it hangs from), a heading, and a local size (sx, sy, sz) that its mesh
stays inside (built centred on x and y, from z = 0 up; a hanging item from z = -sz up to 0).
`Item.box()` is its world AABB. The rules every floor item keeps (`clear`):

- off every stall's footprint (`layout.Stall.footprint`, floor to awning) and off the
  standing tables' footprints (a table itself stands in its own);
- off every people anchor's 0.5 m circle and every food-bar stool's (`SEATS`) circle, for
  items whose bottom is below `LOW_Z` (people are shorter than that);
- out of the keep-outs: the alley's mouth under the market sign (x < `MOUTH_X`), the club's
  queue, rope line, entrance and speakers, and the middle of the two door gaps;
- clear of every other item already placed.

Overhead lines (cables, strings, pipes) are polylines (`Line`); every point of a line keeps
`SLOT_MARGIN` out of every sign slot's and hologram slot's bounds, densified to 0.1 m.

Positions come from a seeded random (`rng(name)`, stable across runs) and a shuffled deck of
arrangements per gap, so the mix keeps its weights along the alley.
"""
import math
import random
import zlib
from dataclasses import dataclass, field

from cpm.core import layout as L

SEED = 20261214
"""The build's seed (core.scene.SEED; core.scene itself needs Blender)."""
ANCHOR_R = 0.5
SEAT_R = 0.32
LOW_Z = 2.2
SLOT_MARGIN = 0.15
MOUTH_X = 1.4
EDGE = 0.06
"""Gap from a stall's end to the first item beside it."""
AISLE_REACH = 0.6
"""How far a gap's clutter may reach past the stall fronts into the aisle (|y| >= 1.9)."""


def rng(name):
    """A random.Random seeded from the build's seed and a name."""
    return random.Random((zlib.crc32(("alley." + name).encode("utf-8")) ^ SEED) & 0xFFFFFFFF)


# ----------------------------------------------------------------------------- items


@dataclass
class Item:
    """One prop. kind: its cpm_prop value. (x, y, z): its base point (hook for a hanging one).
    heading: degrees the model's front (-Y in its own frame) turns to (layout headings).
    size: (sx, sy, sz) in its own frame. variant / seed: picks its look. hang: built from
    -sz to 0 under its hook. extra: anything its builder needs."""
    kind: str
    name: str
    x: float
    y: float
    z: float
    heading: float
    size: tuple
    variant: int = 0
    seed: int = 0
    hang: bool = False
    tilt: tuple = (0.0, 0.0)
    extra: dict = field(default_factory=dict)

    @property
    def rot_z(self):
        """The object's Z rotation (radians): the model's front (-Y) turned to `heading`."""
        return L.yaw(self.heading, -90.0)

    def box(self, pad=0.0):
        """The world AABB of the item's local box, turned by its heading."""
        a = self.rot_z
        c, s = abs(math.cos(a)), abs(math.sin(a))
        sx, sy, sz = self.size
        hx = c * sx / 2 + s * sy / 2 + pad
        hy = s * sx / 2 + c * sy / 2 + pad
        z0 = self.z - sz if self.hang else self.z
        return L.Box(self.x - hx, self.x + hx, self.y - hy, self.y + hy, z0 - pad, z0 + sz + pad)


@dataclass
class Line:
    """An overhead polyline (a cable, a string of bulbs or lanterns, a pipe): kind, name,
    points (world), radius, and what hangs on it (`bulbs`, `lanterns`, `flags`: lists of
    world points)."""
    kind: str
    name: str
    points: list
    radius: float = 0.012
    bulbs: list = field(default_factory=list)
    lanterns: list = field(default_factory=list)
    flags: list = field(default_factory=list)
    extra: dict = field(default_factory=dict)


# ----------------------------------------------------------------------------- geometry helpers


def dist_xy_to_box(p, b):
    """XY distance from point p to box b's footprint (0 inside)."""
    dx = max(b.x0 - p[0], 0.0, p[0] - b.x1)
    dy = max(b.y0 - p[1], 0.0, p[1] - b.y1)
    return math.hypot(dx, dy)


def catenary(p0, p1, sag, segments=16):
    """Points of a line hung from p0 to p1 sagging `sag` at its middle (a parabola)."""
    out = []
    for i in range(segments + 1):
        t = i / segments
        out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
                    p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t)))
    return out


def point_on(p0, p1, sag, t):
    """The point at parameter t (0..1) of the catenary p0 -> p1 with sag."""
    return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
            p0[2] + (p1[2] - p0[2]) * t - sag * 4 * t * (1 - t))


def t_at_y(p0, p1, y):
    """The parameter t where a line from p0 to p1 reaches y."""
    return (y - p0[1]) / (p1[1] - p0[1])


def densify(points, step=0.1):
    """The polyline's points with extra points every `step` metres along each segment."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        d = math.dist(a, b)
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))
    return out


def length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def along(points, s):
    """The point at arc length s along a polyline (clamped)."""
    for a, b in zip(points, points[1:]):
        d = math.dist(a, b)
        if s <= d or b is points[-1]:
            t = 0.0 if d < 1e-12 else min(1.0, s / d)
            return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
        s -= d
    return points[-1]


# ----------------------------------------------------------------------------- keep-outs


def _stall_boxes():
    return {k: s.footprint for k, s in L.STALL_SLOTS.items()}


STALL_BOXES = _stall_boxes()
TABLE_BOXES = {k: t.footprint for k, t in L.STANDING_TABLES.items()}
ANCHOR_POINTS = {k: (a.x, a.y) for k, a in L.PEOPLE_ANCHORS.items()}
SEAT_POINTS = {k: (s.x, s.y) for k, s in L.SEATS.items()}


def _zones():
    z = {}
    z["mouth"] = L.Box(-0.5, MOUTH_X, -L.ALLEY_Y, L.ALLEY_Y, -1.0, 7.0)
    ce = L.CLUB_END
    z["queue and rope line"] = L.Box(L.FORECOURT.x0 - 0.5, L.ALLEY_X1, -L.ALLEY_Y, -2.0, -1.0, 3.5)
    z["club entrance"] = L.Box(ce.entrance.x0 - 1.6, L.ALLEY_X1, -1.9, 1.9, -1.0, 4.0)
    for i, (x, y, _) in enumerate(ce.speakers):
        z["speaker %d" % i] = L.Box(x - 0.9, L.ALLEY_X1, y - 0.6, y + 0.6, -1.0, 3.0)
    for side, (a, b) in (("south", (51.6, 54.0)), ("north", (50.4, 52.0))):
        c = (a + b) / 2
        y0, y1 = L.band_y(side, 0.0, 1.6)
        z["door %s" % side] = L.Box(c - 0.65, c + 0.65, y0, y1, -1.0, 3.0)
    return z


ZONES = _zones()


def floor_conflicts(b, is_table=False, stall_pad=0.0):
    """Names of what a floor item's AABB b runs into (stalls, tables, people's circles, stools'
    circles, zones). A table may stand in its own footprint. stall_pad grows the stalls'
    footprints toward the aisle (counters and bar tops overhang their slot)."""
    out = []
    for k, s in STALL_BOXES.items():
        if stall_pad:
            g = -stall_pad if s.y0 > 0 else stall_pad
            s = L.Box(s.x0 - stall_pad, s.x1 + stall_pad, s.y0 + min(g, 0.0), s.y1 + max(g, 0.0), s.z0, s.z1)
        if b.overlaps(s):
            out.append("stall " + k)
    if not is_table:
        for k, t in TABLE_BOXES.items():
            if b.overlaps(t):
                out.append("table " + k)
    if b.z0 < LOW_Z:
        if not is_table:
            for k, p in ANCHOR_POINTS.items():
                if dist_xy_to_box(p, b) < ANCHOR_R:
                    out.append("anchor " + k)
        for k, p in SEAT_POINTS.items():
            if dist_xy_to_box(p, b) < SEAT_R:
                out.append("seat " + k)
    for k, z in ZONES.items():
        if b.overlaps(z):
            out.append("zone " + k)
    if not (L.ALLEY_FLOOR.x0 - 1e-6 <= b.x0 and b.x1 <= L.ALLEY_X1 + 1e-6 and -L.ALLEY_Y - 1e-6 <= b.y0
            and b.y1 <= L.ALLEY_Y + 1e-6):
        out.append("outside the alley")
    return out


def slot_boxes(margin=SLOT_MARGIN):
    """{name: Box} of every sign slot's and hologram slot's bounds, grown by margin."""
    out = {}
    for k, s in list(L.SIGN_SLOTS.items()) + list(L.HOLO_SLOTS.items()):
        b = s.bounds(0.3)
        out[k] = L.Box(b.x0 - margin, b.x1 + margin, b.y0 - margin, b.y1 + margin, b.z0 - margin, b.z1 + margin)
    return out


SLOT_BOXES = slot_boxes()


def line_conflicts(points, margin_boxes=None):
    """Names of the slots a polyline (densified to 0.1 m) enters."""
    boxes = margin_boxes or SLOT_BOXES
    hits = set()
    for p in densify(points, 0.1):
        for k, b in boxes.items():
            if b.contains(p):
                hits.add(k)
    return sorted(hits)


def box_slot_conflicts(b):
    return sorted(k for k, s in SLOT_BOXES.items() if b.overlaps(s))


PAD = {"litter": 0.2}
"""Kinds that keep further off the stalls' fronts: counters and bar tops overhang the slot."""


class Placer:
    """Collects floor items, refusing any that conflicts with the rules or an item placed."""

    def __init__(self):
        self.items = []
        self.boxes = []
        self.refused = []

    def free(self, item, is_table=False):
        b = item.box()
        if floor_conflicts(b, is_table, PAD.get(item.kind, 0.0)):
            return False
        for o in self.boxes:
            if b.overlaps_xy(o, 0.0) and b.z0 < o.z1 and o.z0 < b.z1:
                return False
        return True

    def put(self, item, is_table=False):
        if self.free(item, is_table):
            self.items.append(item)
            self.boxes.append(item.box(0.02))
            return True
        self.refused.append(item)
        return False


# ----------------------------------------------------------------------------- the floor


DRAIN_STEP = 6.0
MANHOLES = ((10.8, -1.25), (38.9, 1.35), (59.4, -1.3), (90.6, 2.4))
"""Manhole covers in the aisle and the forecourt (moved by the placer if they meet people)."""


def floor_items():
    """Drains along the middle channel, manholes, floor cables across the aisle with their
    ramps, the A-frame menu boards at food stalls' corners and the litter, as a Placer. They
    keep clear of the clutter (`clutter_items`), which is placed first."""
    pl = Placer()
    pl.boxes = list(clutter_items().boxes)
    r = rng("floor")
    x = 3.0
    i = 0
    while x < L.FORECOURT.x0 - 0.5:
        for dx in (0.0, 0.7, -0.7, 1.4, -1.4, 2.1):
            it = Item("drain", "drain_%02d" % i, x + dx, 0.0, 0.0, -90.0, (0.62, 0.3, 0.012), seed=i)
            if pl.put(it):
                break
        x += DRAIN_STEP + r.uniform(-0.6, 0.6)
        i += 1
    for k, (mx, my) in enumerate(MANHOLES):
        for dx in (0.0, 0.6, -0.6, 1.2, -1.2, 1.8, -1.8):
            it = Item("manhole", "manhole_%d" % k, mx + dx, my, 0.0, -90.0, (0.74, 0.74, 0.012), seed=k)
            if pl.put(it):
                break
    # floor cables across the aisle, from a stall's counter foot to the one opposite
    n = 0
    for x in (5.2, 14.6, 24.9, 34.0, 44.0, 52.9, 61.0, 68.3, 76.0, 81.8):
        if n >= 5:
            break
        for dx in (0.0, 0.35, -0.35, 0.7, -0.7, 1.05, -1.05):
            cx = x + dx
            it = Item("floor_cable", "floor_cable_%d" % n, cx, 0.0, 0.0, -90.0, (0.5, 4.96, 0.06), seed=n,
                      extra={"skew": (0.18 if n % 2 else -0.18)})
            if pl.put(it):
                n += 1
                break
    # A-frame menu boards in the aisle at food stalls' ends, where nobody stands
    boards = 0
    for k, s in L.STALL_SLOTS.items():
        if s.kind != "food" or s.bar or boards >= 12:
            continue
        for x in (s.x0 + 0.32, s.x1 - 0.32):
            y = s.sign * (L.AISLE_Y - 0.36)
            it = Item("a_board", "a_board_%s" % k, x, y, 0.0, s.heading + r.uniform(-12, 12), (0.52, 0.5, 0.86),
                      seed=boards, extra={"stall": k})
            if pl.put(it):
                boards += 1
                break
    # litter: cans, cups, bottles, paper and flattened cartons, off people's circles like the rest
    lit = 0
    for k in range(600):
        if lit >= LITTER_N:
            break
        x = r.uniform(MOUTH_X + 0.2, L.ALLEY_X1 - 0.5)
        y = r.choice((-1.0, 1.0)) * (r.uniform(1.7, 2.45) if r.random() < 0.6 else r.uniform(0.2, 4.4))
        t = r.choice(LITTER_KINDS)
        it = Item("litter", "litter_%02d" % lit, x, y, 0.0, r.uniform(-180.0, 180.0), LITTER_SIZES[t], seed=k,
                  extra={"type": t})
        if pl.put(it):
            lit += 1
    return pl


LITTER_N = 70
LITTER_KINDS = ("can", "can", "cup", "paper", "paper", "carton", "bottle", "food_box")
LITTER_SIZES = {"can": (0.07, 0.125, 0.07), "cup": (0.09, 0.09, 0.11), "paper": (0.22, 0.3, 0.006),
                "carton": (0.42, 0.32, 0.014), "bottle": (0.075, 0.26, 0.075), "food_box": (0.13, 0.13, 0.065)}


# ----------------------------------------------------------------------------- clutter


ARRANGEMENTS = {
    # name: (weight, width (x), depth (d), where: back / mid / front / full)
    "crates": (5, 0.56, 0.46, "back mid"),
    "crates_tall": (3, 0.52, 0.42, "back"),
    "gas_bottles": (3, 0.62, 0.36, "back mid front"),
    "wheelie_bin": (2, 0.62, 0.74, "back"),
    "round_bin": (3, 0.52, 0.52, "back mid front"),
    "bags": (4, 0.64, 0.56, "back mid front"),
    "stools": (2, 0.4, 0.4, "back mid"),
    "chairs": (2, 0.5, 0.52, "back mid"),
    "boxes": (4, 0.6, 0.5, "back mid"),
    "drum": (3, 0.6, 0.6, "back mid"),
    "jugs": (2, 0.6, 0.32, "back mid front"),
    "bucket": (2, 0.5, 0.36, "front mid"),
    "cooler": (2, 0.62, 0.42, "mid front"),
    "generator": (1, 0.72, 0.52, "back mid"),
    "pallet": (1, 0.84, 0.18, "back"),
    "bicycle": (2, 0.56, 1.74, "full"),
    "scooter": (3, 0.7, 1.8, "full"),
}
"""The arrangement deck: weight in the deck, footprint (width along the alley, depth from the
face) and the depth cells it may fill."""

CELLS = {"back": (0.04, 0.78), "mid": (0.78, 1.42), "front": (1.42, 2.0 + AISLE_REACH), "full": (0.04, 1.95)}
"""Depth cells (distance from the face) of a gap's strip."""


def _deck(r):
    cards = []
    for k, (w, *_rest) in ARRANGEMENTS.items():
        cards += [k] * w
    r.shuffle(cards)
    return cards


def _draw(deck, r, fits):
    """The first card in the deck that fits, moved to the back (a fresh deck when used up)."""
    for i, c in enumerate(deck):
        if fits(c):
            deck.append(deck.pop(i))
            return c
    return None


def _items_for(arr, side, cx, d0, d1, r, base):
    """The items of arrangement `arr` in a cell centred at x = cx between distances d0..d1
    from the face of `side`. Returns a list of Items."""
    s = L.side_sign(side)
    h = 90.0 if side == "south" else -90.0
    _, aw, ad, _where = ARRANGEMENTS[arr]
    dc = d0 + ad / 2 + r.uniform(0.0, max(0.0, (d1 - d0) - ad))
    y = s * (L.ALLEY_Y - dc)
    out = []

    def it(kind, dx, dd, z, heading, size, **kw):
        out.append(Item(kind, "%s_%02d" % (base, len(out)), cx + dx, s * (L.ALLEY_Y - dc - dd), z, heading, size,
                        seed=r.randrange(1 << 20), **kw))

    jit = lambda a: h + r.uniform(-a, a)
    if arr == "crates":
        n = r.choice((1, 2, 2, 3, 3, 4))
        z = 0.0
        wood = r.random() < 0.5
        for k in range(n):
            sz = (0.5, 0.4, 0.3) if wood else (0.46, 0.34, 0.28)
            it("crate", r.uniform(-0.02, 0.02), 0.0, z, jit(8 if k else 4), sz, variant=(0 if wood else 1 + k % 3))
            z += sz[2]
    elif arr == "crates_tall":
        n = r.choice((4, 5, 5, 6))
        for k in range(n):
            it("crate", r.uniform(-0.015, 0.015), 0.0, k * 0.24, jit(5), (0.46, 0.36, 0.24), variant=1 + (k + n) % 3)
    elif arr == "gas_bottles":
        n = r.choice((1, 2, 2))
        for k in range(n):
            tall = r.random() < 0.6
            rr = 0.15 if tall else 0.13
            it("gas_bottle", (k - (n - 1) / 2) * 0.31, r.uniform(-0.03, 0.03), 0.0, jit(180),
               (2 * rr, 2 * rr, 0.92 if tall else 0.62), variant=r.randrange(5))
    elif arr == "wheelie_bin":
        it("bin", 0.0, 0.0, 0.0, jit(6), (0.6, 0.72, 1.08), variant=r.randrange(3), extra={"type": "wheelie"})
    elif arr == "round_bin":
        it("bin", 0.0, 0.0, 0.0, jit(180), (0.5, 0.5, 0.72), variant=r.randrange(3), extra={"type": "round"})
    elif arr == "bags":
        n = r.choice((1, 2, 2, 3))
        for k in range(n):
            it("trash_bag", (k - (n - 1) / 2) * 0.2 + r.uniform(-0.03, 0.03), r.uniform(-0.06, 0.06), 0.0, jit(180),
               (0.4, 0.38, 0.42 + r.uniform(-0.08, 0.08)), variant=r.randrange(4))
    elif arr == "stools":
        n = r.choice((2, 3, 4, 5))
        col = r.randrange(4)
        for k in range(n):
            it("chair", 0.0, 0.0, k * 0.075, jit(10), (0.36, 0.36, 0.45), variant=col, extra={"type": "stool"})
    elif arr == "chairs":
        n = r.choice((2, 3, 4))
        col = r.randrange(4)
        for k in range(n):
            it("chair", 0.0, -k * 0.035, k * 0.09, jit(6), (0.46, 0.48, 0.82), variant=col, extra={"type": "chair"})
    elif arr == "boxes":
        n = r.choice((1, 2, 2, 3))
        z = 0.0
        for k in range(n):
            sz = (r.uniform(0.38, 0.56), r.uniform(0.3, 0.46), r.uniform(0.22, 0.4))
            it("box", r.uniform(-0.03, 0.03), r.uniform(-0.02, 0.02), z, jit(12), sz, variant=r.randrange(3))
            z += sz[2]
    elif arr == "drum":
        it("drum", 0.0, 0.0, 0.0, jit(180), (0.58, 0.58, 0.88), variant=r.randrange(4))
        if r.random() < 0.4:
            it("crate", 0.0, 0.0, 0.88, jit(20), (0.46, 0.34, 0.28), variant=1 + r.randrange(3))
    elif arr == "jugs":
        n = r.choice((1, 2, 2))
        for k in range(n):
            it("jug", (k - (n - 1) / 2) * 0.29, 0.0, 0.0, jit(180), (0.28, 0.28, 0.48), variant=r.randrange(2))
    elif arr == "bucket":
        it("bucket", 0.0, 0.0, 0.0, jit(180), (0.32, 0.32, 1.2), variant=r.randrange(3))
    elif arr == "cooler":
        it("cooler", 0.0, 0.0, 0.0, jit(8), (0.6, 0.4, 0.42), variant=r.randrange(3))
    elif arr == "generator":
        it("generator", 0.0, 0.0, 0.0, jit(8), (0.7, 0.5, 0.56), variant=r.randrange(2))
    elif arr == "pallet":
        it("pallet", 0.0, 0.0, 0.0, h, (0.82, 0.16, 1.0), variant=r.randrange(2))
    elif arr == "bicycle":
        it("bicycle", 0.0, 0.0, 0.0, h + 90.0 + r.uniform(-6, 6), (1.72, 0.5, 1.05), variant=r.randrange(4))
    elif arr == "scooter":
        it("scooter", 0.0, 0.0, 0.0, h + 90.0 + r.uniform(-5, 5), (1.78, 0.66, 1.12), variant=r.randrange(5))
    return out


def _try(pl, items):
    """Place a whole arrangement or none of it (a stack is not left half built)."""
    if not items or not all(pl.free(it) for it in items):
        return False
    for it in items:
        pl.items.append(it)
        pl.boxes.append(it.box(0.02))
    return True


def _specials(pl):
    """The big pieces placed first: dumpsters, vending machines, a scooter row, the forecourt's
    stack of crates against the north wall."""
    r = rng("specials")
    s, n = "south", "north"

    def at(side, x, d, kind, size, heading=None, **kw):
        sg = L.side_sign(side)
        h = (90.0 if side == "south" else -90.0) if heading is None else heading
        return Item(kind, "%s_%s_%d" % (kind, side[0], int(x * 10)), x, sg * (L.ALLEY_Y - d), 0.0, h, size,
                    seed=r.randrange(1 << 20), **kw)

    pl.put(at(s, 85.9, 0.58, "dumpster", (1.8, 1.04, 1.3), variant=0))
    pl.put(at(s, 79.9, 0.58, "dumpster", (1.8, 1.04, 1.3), variant=1))
    pl.put(at(n, 2.35, 0.46, "vending", (0.9, 0.78, 1.86), variant=0))
    pl.put(at(s, 78.0, 0.42, "vending", (0.9, 0.78, 1.86), variant=1))
    pl.put(at(n, 86.4, 0.45, "vending", (0.9, 0.78, 1.86), variant=2))
    for k, x in enumerate((87.4, 88.3)):
        pl.put(at(n, x, 1.0, "scooter", (1.78, 0.66, 1.12), heading=-90.0 + 90.0 + r.uniform(-8, 8), variant=k + 1))
    # the forecourt's north wall: stacked crates, kegs, a bin
    x = 89.4
    k = 0
    while x < 94.0:
        arr = ("crates_tall", "drum", "crates", "round_bin", "crates", "boxes")[k % 6]
        _try(pl, _items_for(arr, n, x + 0.3, 0.04, 0.8, r, "fc_%d" % k))
        x += 0.75
        k += 1


def clutter_items():
    """Every clutter item in the stall bands' gaps, the mouth and the forecourt, as a Placer."""
    pl = Placer()
    _specials(pl)
    for side in L.SIDES:
        r = rng("clutter." + side)
        deck = _deck(r)
        for gi, (a, b) in enumerate(L.band_gaps(side)):
            a = max(a, MOUTH_X)
            if b - a < 0.45:
                continue
            w = (b - a) - 2 * EDGE
            ncol = max(1, int(w // 0.72))
            cw = w / ncol
            for ci in range(ncol):
                cx = a + EDGE + cw * (ci + 0.5)
                base = "%s%02d_%d" % (side[0], gi, ci)
                full = cw >= 0.6 and r.random() < 0.22
                cells = ["full"] if full else ["back", "mid", "front"]
                for cell in cells:
                    d0, d1 = CELLS[cell]
                    if cell == "front" and r.random() < 0.45:
                        continue
                    if cell == "mid" and r.random() < 0.15:
                        continue

                    def fits(c, cell=cell, d0=d0, d1=d1):
                        _, aw, ad, where = ARRANGEMENTS[c]
                        return cell in where.split() and aw <= cw + 0.02 and ad <= (d1 - d0) + 0.02

                    for attempt in range(3):
                        arr = _draw(deck, r, fits)
                        if arr is None:
                            break
                        if _try(pl, _items_for(arr, side, cx, d0, d1, r, "%s_%s%d" % (base, cell[0], attempt))):
                            break
    return pl


def standing_tables():
    """The five standing tables (layout.STANDING_TABLES): a drum with a round top, or a cable
    spool, inside the table's radius."""
    out = []
    for i, (k, t) in enumerate(L.STANDING_TABLES.items()):
        kind = ("drum_table", "spool_table")[i % 2]
        out.append(Item("table", "table_" + t.group, t.x, t.y, 0.0, 0.0, (2 * t.radius - 0.04, 2 * t.radius - 0.04, t.z),
                        variant=i % 2, seed=i, extra={"type": kind, "table": k, "radius": t.radius}))
    return out


# ----------------------------------------------------------------------------- overhead


LANTERN_COLORS = ("red", "red", "orange", "red", "white", "pink")
BULB_STEP = 0.42
LANTERN_STEP = 0.95


def _on(span, t):
    return point_on(span.p0, span.p1, span.sag, t)


def _near_face_signs(points, side, reach=1.0):
    """True when a line down a face comes within `reach` metres along the alley, and within
    its height plus `reach`, of a sign slot on that face (wall or blade): the signs module
    hangs arms, transformers and conduits around its slots."""
    xs = [p[0] for p in points]
    zs = [p[2] for p in points]
    k = "_%s_" % side[0]
    for n, w in L.SIGN_SLOTS.items():
        if k not in n or w.mount not in ("wall", "blade"):
            continue
        b = w.bounds(0.3)
        if b.x0 - reach < max(xs) and min(xs) < b.x1 + reach and b.z0 - reach < max(zs) and min(zs) < b.z1 + reach:
            return True
    return False


def overhead_lines():
    """Every overhead line: the layout's CABLE_SPANS (bulbs, lanterns, bare cables), zigzag
    strings between neighbouring spans over the aisle, bunting, extra high cables, power
    drops down the faces, and pipes across. Lines that would enter a sign or hologram slot
    are left out (the plan's validator; `overhead_lines(report=True)` lists them)."""
    lines, refused = [], []
    r = rng("overhead")
    spans = list(L.CABLE_SPANS.values())

    def add(ln):
        if line_conflicts(ln.points):
            refused.append(ln.name)
            return False
        lines.append(ln)
        return True

    for i, sp in enumerate(spans):
        pts = catenary(sp.p0, sp.p1, sp.sag, 18)
        if sp.kind != "power":
            # a bare support cable beside every string
            add(Line("cable", "span_%s_support" % sp.name,
                     catenary((sp.p0[0] + 0.1, sp.p0[1], sp.p0[2] + 0.15), (sp.p1[0] + 0.1, sp.p1[1], sp.p1[2] + 0.12),
                              sp.sag * 0.8, 18), 0.009))
        if sp.kind == "lights":
            ln = Line("string_lights", "span_" + sp.name, pts, 0.01)
            L_ = length(pts)
            s = 0.3
            while s < L_ - 0.3:
                ln.bulbs.append(along(pts, s))
                s += BULB_STEP
            add(ln)
        elif sp.kind == "lanterns":
            ln = Line("lanterns", "span_" + sp.name, pts, 0.01)
            L_ = length(pts)
            s = 0.9
            while s < L_ - 0.8:
                ln.lanterns.append(along(pts, s))
                s += LANTERN_STEP + r.uniform(-0.12, 0.12)
            add(ln)
        else:
            add(Line("cable", "span_" + sp.name, pts, 0.016))
            for k, (dx, dz, ds, rad) in enumerate(((0.12, 0.18, 0.15, 0.011), (-0.1, -0.12, 0.35, 0.014),
                                                   (0.05, 0.32, -0.1, 0.009))):
                p0 = (sp.p0[0] + dx, sp.p0[1], sp.p0[2] + dz)
                p1 = (sp.p1[0] + dx * 0.6, sp.p1[1], sp.p1[2] + dz * 0.5)
                add(Line("cable", "span_%s_%d" % (sp.name, k), catenary(p0, p1, sp.sag + ds, 18), rad))
    # cables along the alley over the stall fronts, from each span to the next: a web
    for i, (a, b) in enumerate(zip(spans, spans[1:])):
        for y in (-2.85, 2.85):
            if r.random() < 0.25:
                continue
            pa = _on(a, t_at_y(a.p0, a.p1, y))
            pb = _on(b, t_at_y(b.p0, b.p1, y))
            add(Line("cable", "along_%02d_%s" % (i + 1, "s" if y < 0 else "n"),
                     catenary(pa, pb, r.uniform(0.25, 0.6), 16), r.uniform(0.008, 0.014)))
    # zigzags over the aisle between neighbouring spans: bulbs, bunting or lanterns
    kinds = ("zig_lights", "bunting", "zig_lights", "zig_lanterns", "bunting", "zig_lights")
    for i, (a, b) in enumerate(zip(spans, spans[1:])):
        if b.p0[0] - a.p0[0] > 7.0:
            continue
        k = kinds[i % len(kinds)]
        ya, yb = (-1.9, 1.9) if i % 2 == 0 else (1.9, -1.9)
        pa = _on(a, t_at_y(a.p0, a.p1, ya))
        pb = _on(b, t_at_y(b.p0, b.p1, yb))
        sag = 0.35 + 0.1 * (i % 3)
        pts = catenary(pa, pb, sag, 14)
        ln = Line(k, "zig_%02d" % (i + 1), pts, 0.008)
        L_ = length(pts)
        if k == "zig_lights":
            s = 0.25
            while s < L_ - 0.2:
                ln.bulbs.append(along(pts, s))
                s += BULB_STEP + 0.08
        elif k == "zig_lanterns":
            s = 0.6
            while s < L_ - 0.5:
                ln.lanterns.append(along(pts, s))
                s += 1.1
        else:
            s = 0.15
            while s < L_ - 0.15:
                ln.flags.append(along(pts, s))
                s += 0.3
        add(ln)
    # power drops: from a span's foot on the face down to a stall's awning by the wall
    for i, sp in enumerate(spans):
        for p, side in ((sp.p0, "south"), (sp.p1, "north")):
            st = min((s for s in L.STALL_SLOTS.values() if s.side == side), key=lambda s: abs(s.cx - p[0]))
            if abs(st.cx - p[0]) > 4.0:
                continue
            sg = L.side_sign(side)
            q = (min(max(p[0], st.x0 + 0.3), st.x1 - 0.3) + r.uniform(-0.4, 0.4), sg * (L.ALLEY_Y - 0.12),
                 st.awning_z + 0.32)
            q = (min(max(q[0], st.x0 + 0.2), st.x1 - 0.2), q[1], q[2])
            top = (p[0], sg * (L.ALLEY_Y - 0.05), p[2] - 0.05)
            pts = catenary(top, q, 0.25, 8)
            if _near_face_signs(pts, side):
                continue  # a sign's arms, transformer and conduit live beside it on the face (signs)
            add(Line("drop", "drop_%s_%s" % (sp.name, side[0]), pts, 0.011))
    # pipes across the alley, low over the awnings
    for i, (x, z) in enumerate(((25.25, 4.72), (55.55, 4.86), (79.6, 4.95))):
        pts = [(x, -L.ALLEY_Y, z), (x, -2.6, z), (x + 0.25, -2.2, z + 0.32), (x + 0.25, 2.2, z + 0.32),
               (x, 2.6, z), (x, L.ALLEY_Y, z)]
        add(Line("pipe", "pipe_%d" % i, pts, 0.075 if i != 1 else 0.06, extra={"index": i}))
    return lines, refused


SNEAKER_SPANS = ("span_04", "span_10")


def sneaker_hooks():
    """[(name, point)] where a pair of sneakers hangs by its laces: the middle of two bare
    cable spans."""
    out = []
    for k in SNEAKER_SPANS:
        sp = L.CABLE_SPANS[k]
        out.append(("sneakers_" + k, _on(sp, 0.47)))
    return out


def tarps():
    """Tarps: between two stalls' awnings on one side where the gap is 0.7 m or more (over its
    clutter, above both awnings), and three clear plastic sheets high over the aisle hung
    from neighbouring spans. Each is a grid of points (rows across, columns along x) and a
    kind; a tarp's AABB stays above the awnings it meets, so it is off every footprint."""
    out = []
    r = rng("tarps")
    for side in L.SIDES:
        st = sorted((s for s in L.STALL_SLOTS.values() if s.side == side), key=lambda s: s.x0)
        sg = L.side_sign(side)
        for i, (a, b) in enumerate(zip(st, st[1:])):
            gap = b.x0 - a.x1
            if gap < 0.7 or gap > 1.2 or (i % 3 == 2):
                continue
            ztop = max(a.awning_z, b.awning_z) + 0.25 + 0.06
            x0, x1 = a.x1 - 0.05, b.x0 + 0.05
            rows = []
            for d, dz in ((0.3, 0.26), (0.9, 0.16), (1.7, 0.03), (2.3, 0.0)):
                y = sg * (L.ALLEY_Y - d)
                row = []
                for k in range(4):
                    t = k / 3
                    sag = 0.06 * math.sin(math.pi * t) if 0 < d < 2.3 else 0.0
                    row.append((x0 + (x1 - x0) * t, y, ztop + dz - sag))
                rows.append(row)
            v = r.randrange(4)
            if line_conflicts([p for row in rows for p in row]):
                continue
            out.append({"name": "tarp_%s_%s" % (a.name, b.name), "kind": "tarp", "rows": rows,
                        "variant": v, "side": side})
    spans = list(L.CABLE_SPANS.values())
    for i, (ia, ib) in enumerate(((0, 1), (4, 5), (12, 13))):
        a, b = spans[ia], spans[ib]
        rows = []
        for y in (-1.7, -0.6, 0.6, 1.7):
            pa = _on(a, t_at_y(a.p0, a.p1, y))
            pb = _on(b, t_at_y(b.p0, b.p1, y))
            row = []
            for k in range(5):
                t = k / 4
                p = (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t,
                     pa[2] + (pb[2] - pa[2]) * t - 0.08 - 0.35 * math.sin(math.pi * t))
                row.append(p)
            rows.append(row)
        if line_conflicts([p for row in rows for p in row]):
            continue
        out.append({"name": "sheet_%d" % i, "kind": "sheet", "rows": rows, "variant": i, "side": ""})
    return out


def tarp_box(t):
    pts = [p for row in t["rows"] for p in row]
    xs, ys, zs = zip(*pts)
    return L.Box(min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def summary():
    """Counts of the plan's parts (for the plan file and the tests)."""
    f, c = floor_items(), clutter_items()
    lines, refused = overhead_lines()
    kinds = {}
    for it in f.items + c.items:
        kinds[it.kind] = kinds.get(it.kind, 0) + 1
    return {"floor": len(f.items), "clutter": len(c.items), "kinds": kinds, "lines": len(lines),
            "refused_lines": refused, "bulbs": sum(len(l.bulbs) for l in lines),
            "lanterns": sum(len(l.lanterns) for l in lines), "flags": sum(len(l.flags) for l in lines),
            "tarps": len(tarps())}
