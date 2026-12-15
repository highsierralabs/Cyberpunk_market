"""The frozen layout of the market: where every part of the alley is. The authority for positions.

Frame (metres, architecture.md §3). X runs along the alley from the street end (x = 0) to the
club's front (x = 96). Y runs across it: the alley floor is y from -4.5 to 4.5; the south
building's face is the plane y = -4.5 (facing +Y), the north building's face y = 4.5 (facing
-Y). Z is up; the alley floor is z = 0. A side's sign `side_sign(side)` is -1 for "south" and
+1 for "north", so a point at distance d from a face is at y = sign * (ALLEY_Y - d).

Headings (degrees) turn counter-clockwise about +Z from +X: 0 faces the club (+X), 90 faces
north (+Y), 180 faces the street end (-X), -90 faces south (-Y). `facing(heading)` gives the
unit vector; `yaw(heading, model_front)` the Z rotation (radians) that turns a model built
facing `model_front` (a heading; -90 for a model facing -Y, Blender's front view) to face it.

What is here, and who fills it (each item names its module):

- The frame: `ALLEY_*`, `AISLE_Y`, `FLOOR_Z`, `ALLEY_FLOOR` (alley), `FORECOURT` (alley floor,
  ends' rope line and entrance).
- `BUILDING_MASSES` (buildings): per side, masses 12 to 15 storeys with setbacks.
- `STREET_END` (ends): the cross street, its sidewalks, lanes, the far buildings at x = -16.
- `CLUB_END` (ends): the club's front at x = 96, its entrance on the axis, door light, the
  queue line and rope line.
- `STALL_SLOTS` (food, parts): 41 stalls, each with its body boxes (`counter`, `work`,
  `back`), its awning and the awning's front edge (where `atmos` hangs drips).
- `COOKTOPS` (food builds them; atmos raises steam over `steam_origin`), `SEATS` (food builds
  the stools; people seats patrons), `STANDING_TABLES` (alley builds them; groups gather).
- `SIGN_SLOTS` (signs, and ends for the market sign and the club sign; buildings keep the
  rectangles plain), `HOLO_SLOTS` (signs), `CABLE_SPANS` (alley).
- `PEOPLE_ANCHORS` (people; the anchor's `support` module builds the floor or seat).
- `STILLS` (shots, refined by T09; the film's shot order, T10), `MODULE_VIEWS` (the harness).

A module reads this file and never writes it; a change goes through a contract change
request to T00's owner. Pure Python, no Blender: importable by tools and tests alike.
`describe()` prints the stalls, the anchors' counts and the stills.

Adapted in part (Box, SignSlot, View) from Cyberpunk_building (MIT), src/cpb/core/layout.py,
2026-12-14; the market itself is new.
"""
from dataclasses import dataclass
import math

# ----------------------------------------------------------------------------- primitives


@dataclass(frozen=True)
class Box:
    """An axis-aligned box: x0 <= x <= x1, y0 <= y <= y1, z0 <= z <= z1."""
    x0: float
    x1: float
    y0: float
    y1: float
    z0: float
    z1: float

    @property
    def center(self):
        """(x, y, z) of the box's centre."""
        return ((self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2, (self.z0 + self.z1) / 2)

    @property
    def size(self):
        """(sx, sy, sz)."""
        return (self.x1 - self.x0, self.y1 - self.y0, self.z1 - self.z0)

    def contains(self, p, margin=0.0):
        """True when point p = (x, y, z) is inside, grown by margin on every side."""
        x, y, z = p
        m = margin
        return (self.x0 - m <= x <= self.x1 + m and self.y0 - m <= y <= self.y1 + m
                and self.z0 - m <= z <= self.z1 + m)

    def contains_xy(self, p, margin=0.0):
        """True when (x, y) of p is inside the box's footprint, grown by margin."""
        x, y = p[0], p[1]
        m = margin
        return self.x0 - m <= x <= self.x1 + m and self.y0 - m <= y <= self.y1 + m

    def overlaps(self, other, margin=0.0):
        """True when two boxes overlap by more than margin on every axis."""
        return (min(self.x1, other.x1) - max(self.x0, other.x0) > margin
                and min(self.y1, other.y1) - max(self.y0, other.y0) > margin
                and min(self.z1, other.z1) - max(self.z0, other.z0) > margin)

    def overlaps_xy(self, other, margin=0.0):
        """True when two boxes' footprints overlap by more than margin on X and Y."""
        return (min(self.x1, other.x1) - max(self.x0, other.x0) > margin
                and min(self.y1, other.y1) - max(self.y0, other.y0) > margin)


def facing(heading):
    """Unit (x, y, 0) of a heading in degrees (0 = +X, 90 = +Y)."""
    h = math.radians(heading)
    return (math.cos(h), math.sin(h), 0.0)


def heading_to(p, q):
    """The heading (degrees) from point p to point q, in the XY plane."""
    return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def yaw(heading, model_front=0.0):
    """The Z rotation (radians) that turns a model built facing `model_front` (a heading in
    degrees: 0 for a model facing +X, -90 for one facing -Y) to face `heading`."""
    return math.radians(heading - model_front)


# ----------------------------------------------------------------------------- the frame

ALLEY_X0 = 0.0
ALLEY_X1 = 96.0
ALLEY_Y = 4.5
"""The building faces are the planes y = -ALLEY_Y (south) and y = +ALLEY_Y (north)."""
AISLE_Y = 2.5
"""The stall fronts: the aisle is |y| < AISLE_Y, 5 m wide."""
FLOOR_Z = 0.0
ALLEY_LENGTH = ALLEY_X1 - ALLEY_X0
ALLEY_WIDTH = 2 * ALLEY_Y
SIDES = ("south", "north")


def side_sign(side):
    """-1.0 for "south", +1.0 for "north"."""
    if side not in SIDES:
        raise ValueError("a side is 'south' or 'north', not %r" % (side,))
    return -1.0 if side == "south" else 1.0


def face_y(side):
    """The y of a side's building face (-4.5 or 4.5)."""
    return side_sign(side) * ALLEY_Y


def band_y(side, d0, d1):
    """(y_lo, y_hi) of the strip between distances d0 and d1 (d0 < d1) from a side's face."""
    s = side_sign(side)
    a, b = s * (ALLEY_Y - d0), s * (ALLEY_Y - d1)
    return (min(a, b), max(a, b))


ALLEY_FLOOR = Box(ALLEY_X0, ALLEY_X1, -ALLEY_Y, ALLEY_Y, FLOOR_Z - 0.1, FLOOR_Z)
"""The alley's floor, wall to wall and end to end (alley builds it: wet paving, puddles)."""
AISLE = Box(ALLEY_X0, ALLEY_X1, -AISLE_Y, AISLE_Y, FLOOR_Z, FLOOR_Z + 3.0)
"""The walking aisle between the stall fronts."""
FORECOURT = Box(89.0, ALLEY_X1, -ALLEY_Y, ALLEY_Y, FLOOR_Z - 0.1, FLOOR_Z)
"""The club's forecourt, the alley's last 7 m: no stall; the queue, the rope line (ends) and
the entrance. Its floor is part of ALLEY_FLOOR (alley)."""

# ----------------------------------------------------------------------------- buildings

FIRST_STOREY_H = 4.5
STOREY_H = 3.0
PARAPET_H = 1.0


def storey_z(i):
    """The z of the floor of storey i (0 the ground storey): 0, 4.5, 7.5, ... ; storey_z(n) is
    the roof of an n-storey mass."""
    if i <= 0:
        return 0.0
    return FIRST_STOREY_H + STOREY_H * (i - 1)


@dataclass(frozen=True)
class Mass:
    """One building mass on a side of the alley (buildings builds it).

    x0..x1 along the alley; `storeys` (12 to 15) set its height; its face on the alley is the
    side's face plane; its top `setback_storeys` storeys stand `setback` metres back from
    that face. `depth` is how far the mass runs back from the face (only a shell a few metres
    deep needs building). A mass with x0 == 0 also shows its end face to the cross street
    (the plane x = 0, facing -X), seen from the `mouth` still.
    """
    name: str
    side: str
    x0: float
    x1: float
    storeys: int
    setback: float = 0.0
    setback_storeys: int = 0
    depth: float = 16.0

    @property
    def height(self):
        """The roof's z (the parapet stands PARAPET_H above it)."""
        return storey_z(self.storeys)

    @property
    def setback_z(self):
        """The z where the setback starts (the roof's z when there is none)."""
        return storey_z(self.storeys - self.setback_storeys)

    @property
    def face_y(self):
        """The y of the mass's face on the alley."""
        return face_y(self.side)

    @property
    def box(self):
        """The mass's envelope: from its face back by depth, floor to roof."""
        s = side_sign(self.side)
        a, b = self.face_y, self.face_y + s * self.depth
        return Box(self.x0, self.x1, min(a, b), max(a, b), 0.0, self.height)

    @property
    def street_face(self):
        """True when the mass's end face looks onto the cross street (x0 == 0)."""
        return self.x0 == ALLEY_X0


BUILDING_MASSES = (
    Mass("s1", "south", 0.0, 22.0, 14),
    Mass("s2", "south", 22.0, 47.0, 12, setback=1.5, setback_storeys=3),
    Mass("s3", "south", 47.0, 71.0, 15),
    Mass("s4", "south", 71.0, 96.0, 13, setback=2.0, setback_storeys=2),
    Mass("n1", "north", 0.0, 18.0, 13),
    Mass("n2", "north", 18.0, 40.0, 15, setback=1.5, setback_storeys=2),
    Mass("n3", "north", 40.0, 66.0, 12),
    Mass("n4", "north", 66.0, 96.0, 14, setback=2.0, setback_storeys=3),
)
"""The two buildings, four masses a side, 12 to 15 storeys (37.5 to 46.5 m), so the slot of
sky above the alley steps. Their faces run the whole alley, x 0 to 96."""


def masses_of(side):
    """The masses on a side, in x order."""
    return tuple(m for m in BUILDING_MASSES if m.side == side)


# ----------------------------------------------------------------------------- the two ends


@dataclass(frozen=True)
class Lane:
    """A traffic lane on the cross street: vehicles run along Y at x, in `direction` (+1 toward
    +Y, -1 toward -Y), on the road's top z, from y0 to y1 and round again (periodic)."""
    name: str
    x: float
    direction: float
    z: float
    y0: float
    y1: float


@dataclass(frozen=True)
class StreetEnd:
    """The cross street at the alley's mouth (ends builds it all).

    near_sidewalk (x -3.2 .. 0, its top z 0, the alley floor's level), kerb, road (x -12 ..
    -3.2, top z -0.15), far_sidewalk (x -16 .. -12), far_buildings (their face the plane
    far_face_x = -16, facing +X: lit windows and signs of their own). lanes: two lanes, one
    each way. signal: the foot of a traffic signal on the near sidewalk's corner. Everything
    runs from y -60 to 60 so vehicles enter and leave the mouth still's frame.
    """
    near_sidewalk: Box
    kerb: Box
    road: Box
    far_sidewalk: Box
    far_buildings: Box
    lanes: tuple
    signal: tuple
    far_face_x: float
    road_z: float
    sidewalk_z: float


_ROAD_Z = -0.15
STREET_END = StreetEnd(
    near_sidewalk=Box(-3.2, 0.0, -60.0, 60.0, -0.15, 0.0),
    kerb=Box(-3.4, -3.2, -60.0, 60.0, -0.17, 0.0),
    road=Box(-12.0, -3.4, -60.0, 60.0, -0.4, _ROAD_Z),
    far_sidewalk=Box(-16.0, -12.0, -60.0, 60.0, -0.15, 0.0),
    far_buildings=Box(-30.0, -16.0, -60.0, 60.0, 0.0, 30.0),
    lanes=(Lane("toward_north", -5.5, 1.0, _ROAD_Z, -60.0, 60.0),
           Lane("toward_south", -9.9, -1.0, _ROAD_Z, -60.0, 60.0)),
    signal=(-2.7, -5.4, 0.0),
    far_face_x=-16.0,
    road_z=_ROAD_Z,
    sidewalk_z=0.0,
)


@dataclass(frozen=True)
class ClubEnd:
    """The nightclub closing the alley (ends builds it).

    front_x: its front, the plane x = 96 facing -X, wall to wall across the alley. building:
    the club's building behind it (lower than the alley's, so the sky's slot stays open at the
    end). entrance: the doorway box on the alley's axis, glowing from inside. door_light: where
    the light over the door hangs. sign_slot: the SIGN_SLOTS name of its big neon sign.
    rope_line: the stanchions' feet (x, y), a rope between neighbours, keeping the queue along
    the south wall. queue_line: the queue's path from its head at the door back along the
    wall (the queue anchors stand on it). speakers: two spots by the door for speakers or
    vents.
    """
    front_x: float
    building: Box
    entrance: Box
    door_light: tuple
    sign_slot: str
    rope_line: tuple
    queue_line: tuple
    speakers: tuple


CLUB_END = ClubEnd(
    front_x=ALLEY_X1,
    building=Box(ALLEY_X1, 112.0, -ALLEY_Y, ALLEY_Y, 0.0, 22.5),
    entrance=Box(95.6, ALLEY_X1, -1.3, 1.3, 0.0, 2.9),
    door_light=(95.5, 0.0, 3.1),
    sign_slot="club_sign",
    rope_line=tuple((x, -2.45) for x in (89.0, 90.6, 92.2, 93.8, 95.4)),
    queue_line=((95.0, -3.2), (89.2, -3.2)),
    speakers=((95.6, -2.0, 0.0), (95.6, 2.0, 0.0)),
)

# ----------------------------------------------------------------------------- stalls

STALL_DEPTH = 2.0
"""A stall runs from its building's face to the aisle: |y| from 2.5 to 4.5."""
COUNTER_DEPTH = 0.7
"""The front counter's strip: |y| from 2.5 to 3.2 (food and parts tables alike)."""
BACK_DEPTH = 0.45
"""The back strip against the wall: shelves, gas bottles, stacked screens."""
COUNTER_Z = 0.95
"""The top of a stall's counter: cooktops stand on it."""
SEAT_Z = 0.68
"""The top of a food bar's stool."""
AWNING_OVERHANG = 0.35
"""An awning's front edge stands this far out over the aisle (|y| = 2.15)."""

FOOD_SUBS = ("wok", "noodles", "grill", "steamer", "griddle", "fryer", "drinks")
PARTS_SUBS = ("chips", "boards", "cables", "screens", "repair", "drives")
COOKTOP_KIND = {"wok": "wok", "noodles": "pot", "grill": "grill", "steamer": "steamer",
                "griddle": "griddle", "fryer": "fryer", "drinks": "kettle"}
"""The cooktop each food sub-kind cooks on."""


@dataclass(frozen=True)
class Stall:
    """A stall slot (food or parts builds it, by `kind`).

    side: "south" or "north". x0..x1: its extent along the alley. kind: "food" or "parts".
    sub: the stall type (FOOD_SUBS or PARTS_SUBS). bar: a food bar (its counter's aisle side is
    a bar top, with stools in SEATS). awning_z: the height of its awning's front edge.

    Inside the slot (distances from the building face): `back` 0 .. 0.45 (shelves against the
    wall), `work` 0.45 .. 1.3 (the floor where the cook or merchant stands, 0.2 m in from each
    end), `counter` 1.3 .. 2.0 (the counter or table at the aisle, top COUNTER_Z). `footprint`
    is the whole slot up to the awning; `awning` overhangs the aisle by AWNING_OVERHANG.
    """
    name: str
    side: str
    x0: float
    x1: float
    kind: str
    sub: str
    bar: bool = False
    awning_z: float = 2.6
    note: str = ""

    @property
    def sign(self):
        """-1 south, +1 north."""
        return side_sign(self.side)

    @property
    def width(self):
        """Its length along the alley."""
        return self.x1 - self.x0

    @property
    def cx(self):
        """The x of its middle."""
        return (self.x0 + self.x1) / 2

    @property
    def front_y(self):
        """The y of its aisle edge (+-2.5)."""
        return self.sign * AISLE_Y

    @property
    def heading(self):
        """The heading from the stall toward the aisle (90 on the south side, -90 north)."""
        return 90.0 if self.side == "south" else -90.0

    def _box(self, d0, d1, z1, inset=0.0):
        y0, y1 = band_y(self.side, d0, d1)
        return Box(self.x0 + inset, self.x1 - inset, y0, y1, FLOOR_Z, z1)

    @property
    def footprint(self):
        """The whole slot, floor to awning."""
        return self._box(0.0, STALL_DEPTH, self.awning_z)

    @property
    def counter(self):
        """The counter or table at the aisle (|y| 2.5 .. 3.2), floor to COUNTER_Z."""
        return self._box(STALL_DEPTH - COUNTER_DEPTH, STALL_DEPTH, COUNTER_Z)

    @property
    def work(self):
        """The floor behind the counter where the cook or merchant stands."""
        return self._box(BACK_DEPTH, STALL_DEPTH - COUNTER_DEPTH, 2.2, inset=0.2)

    @property
    def back(self):
        """The strip against the wall: shelves, gas bottles, stacked screens."""
        return self._box(0.0, BACK_DEPTH, 2.2)

    @property
    def awning(self):
        """The awning or tarp: over the slot and AWNING_OVERHANG over the aisle, 0.25 thick."""
        y0, y1 = band_y(self.side, 0.0, STALL_DEPTH + AWNING_OVERHANG)
        return Box(self.x0 - 0.1, self.x1 + 0.1, y0, y1, self.awning_z, self.awning_z + 0.25)

    @property
    def awning_edge(self):
        """The awning's front edge, two points (x0 - 0.1 .. x1 + 0.1) where rain drips off
        (atmos hangs drips from it; food and parts build the awning to it)."""
        y = self.sign * (AISLE_Y - AWNING_OVERHANG)
        return ((self.x0 - 0.1, y, self.awning_z), (self.x1 + 0.1, y, self.awning_z))

    def front_point(self, x, d=0.45):
        """The aisle point d metres out from the stall's front at x (where a browser stands)."""
        return (x, self.sign * (AISLE_Y - d), FLOOR_Z)


# Each side's stalls in x order: (sub, width, gap before, options). Positions are computed
# from these at import, starting at the side's first x; nothing else moves them.
_FIRST_X = {"south": 3.0, "north": 3.4}
_AWNINGS = (2.55, 2.7, 2.45, 2.8, 2.6)
_SEQUENCE = {
    "south": (
        ("wok", 3.2, 0.0, {"cooktops": 2}),
        ("steamer", 2.4, 0.8, {}),
        ("drinks", 2.2, 0.7, {}),
        ("noodles", 3.6, 0.7, {"bar": True}),
        ("chips", 2.4, 0.8, {}),
        ("grill", 3.2, 0.8, {}),
        ("fryer", 2.2, 0.8, {}),
        ("cables", 2.4, 0.8, {}),
        ("griddle", 2.6, 0.8, {}),
        ("boards", 3.0, 1.0, {}),
        ("drives", 2.6, 0.8, {}),
        ("steamer", 2.4, 0.8, {}),
        ("chips", 3.0, 0.8, {}),
        ("repair", 3.0, 0.8, {}),
        ("screens", 3.4, 2.4, {}),
        ("cables", 2.4, 0.8, {}),
        ("wok", 3.0, 0.8, {}),
        ("grill", 3.6, 1.6, {"bar": True}),
        ("drinks", 3.5, 3.9, {"bar": True}),
        ("noodles", 3.6, 4.0, {"bar": True}),
    ),
    "north": (
        ("griddle", 2.4, 0.0, {}),
        ("noodles", 2.6, 0.8, {}),
        ("boards", 2.4, 0.8, {}),
        ("wok", 2.8, 0.8, {"cooktops": 2}),
        ("grill", 2.8, 0.8, {}),
        ("fryer", 2.4, 3.8, {}),
        ("steamer", 2.4, 0.8, {}),
        ("chips", 2.8, 0.8, {}),
        ("screens", 3.2, 0.8, {}),
        ("drinks", 2.0, 0.8, {}),
        ("drives", 2.8, 0.8, {}),
        ("cables", 2.6, 0.8, {}),
        ("boards", 3.2, 0.8, {}),
        ("screens", 3.2, 1.6, {}),
        ("repair", 3.2, 0.8, {}),
        ("griddle", 2.6, 0.8, {}),
        ("chips", 2.4, 0.8, {}),
        ("wok", 3.6, 0.8, {"bar": True}),
        ("noodles", 3.6, 4.2, {"bar": True}),
        ("steamer", 2.4, 0.8, {}),
        ("drinks", 3.5, 0.8, {"bar": True}),
    ),
}
"""Food nearest the street end, parts in the middle, food bars near the club, interleaved at
the seams (architecture.md §3, "Zones"). The wider gaps are a nook for a group's standing
table (north 19.6 .. 23.4 and 70.2 .. 74.4, south 69.6 .. 73.5) or a door (south 51.6 .. 54.0,
north 50.4 .. 52.0); the forecourt starts at 89."""

_COOKTOP_COUNT = {}


def _make_stalls():
    out = []
    for side in SIDES:
        x = _FIRST_X[side]
        for i, (sub, width, gap, opt) in enumerate(_SEQUENCE[side]):
            x0 = round(x + gap, 3)
            x1 = round(x0 + width, 3)
            kind = "food" if sub in FOOD_SUBS else "parts"
            name = "%s%02d_%s" % (side[0], i + 1, sub)
            out.append(Stall(name, side, x0, x1, kind, sub, bool(opt.get("bar", False)),
                             _AWNINGS[(i * 3 + (side == "north")) % len(_AWNINGS)]))
            _COOKTOP_COUNT[name] = int(opt.get("cooktops", 1)) if kind == "food" else 0
            x = x1
    return out


STALL_SLOTS = {s.name: s for s in _make_stalls()}
"""Name to Stall: 41 stalls (24 food, 7 of them bars; 17 parts), named `<s|n><nn>_<sub>`."""


def stalls_of(kind=None, side=None):
    """The stalls of a kind ("food", "parts" or None for all) on a side (or both), by name."""
    return {k: s for k, s in STALL_SLOTS.items()
            if (kind is None or s.kind == kind) and (side is None or s.side == side)}


def band_gaps(side, min_width=0.0):
    """The stretches of a side's stall band (|y| 2.5 .. 4.5) between stalls, x 0 .. 89 (the
    forecourt's start), as (x0, x1) pairs at least min_width long. Doors (buildings), clutter
    (alley) and the nooks' tables go here."""
    xs = sorted((s.x0, s.x1) for s in STALL_SLOTS.values() if s.side == side)
    out, x = [], ALLEY_X0
    for a, b in xs:
        if a - x >= min_width and a > x:
            out.append((round(x, 3), round(a, 3)))
        x = max(x, b)
    if FORECOURT.x0 - x >= min_width and FORECOURT.x0 > x:
        out.append((round(x, 3), FORECOURT.x0))
    return out


# ----------------------------------------------------------------------------- cooktops, seats, tables


@dataclass(frozen=True)
class Cooktop:
    """A cooktop on a food stall's counter (food builds it; atmos raises steam or smoke from
    `steam_origin`; a cook anchor stands behind it).

    (x, y, z): the centre of its base on the counter top (z = COUNTER_Z). kind: wok, pot,
    grill, steamer, griddle, fryer or kettle (COOKTOP_KIND).
    """
    name: str
    stall: str
    x: float
    y: float
    z: float
    kind: str

    @property
    def pos(self):
        """(x, y, z)."""
        return (self.x, self.y, self.z)

    @property
    def steam_origin(self):
        """Where the steam or smoke starts: 0.35 m above the cooktop's base."""
        return (self.x, self.y, self.z + 0.35)


def _make_cooktops():
    out = []
    for s in STALL_SLOTS.values():
        n = _COOKTOP_COUNT.get(s.name, 0)
        if s.kind != "food" or n == 0:
            continue
        y = s.sign * (AISLE_Y + COUNTER_DEPTH / 2)
        if s.bar:
            xs = [s.x0 + 0.7]
        elif n == 1:
            xs = [s.cx]
        else:
            xs = [s.x0 + 0.9 + i * (s.width - 1.8) / (n - 1) for i in range(n)]
        for i, x in enumerate(xs):
            name = "%s_%s" % (s.name, "abc"[i])
            out.append(Cooktop(name, s.name, round(x, 3), round(y, 3), COUNTER_Z, COOKTOP_KIND[s.sub]))
    return out


COOKTOPS = {c.name: c for c in _make_cooktops()}
"""Name (`<stall>_a`, `_b`) to Cooktop: one on every food stall, two on the two big wok stalls;
on a food bar at the bar's end nearest the street (x0 + 0.7)."""


def cooktops_of(stall):
    """The cooktops of a stall, by name."""
    return {k: c for k, c in COOKTOPS.items() if c.stall == stall}


@dataclass(frozen=True)
class Seat:
    """A food bar's stool on the aisle side of its counter (food builds the stool; people seats
    a patron on it). (x, y): the stool's centre; z: its top (SEAT_Z); heading: the way a
    patron on it faces (toward the counter)."""
    name: str
    stall: str
    x: float
    y: float
    z: float
    heading: float


def _make_seats():
    out = []
    for s in STALL_SLOTS.values():
        if not s.bar:
            continue
        y = s.sign * (AISLE_Y - 0.4)
        x, i = s.x0 + 1.35, 0
        while x <= s.x1 - 0.3 + 1e-9:
            out.append(Seat("%s_seat%d" % (s.name, i + 1), s.name, round(x, 3), round(y, 3), SEAT_Z,
                            -s.heading))
            x += 0.6
            i += 1
    return out


SEATS = {s.name: s for s in _make_seats()}
"""Name to Seat: four stools in front of each food bar's counter, 0.6 m apart, beyond its
cooktop."""


def seats_of(stall):
    """The seats of a stall, by name."""
    return {k: s for k, s in SEATS.items() if s.stall == stall}


@dataclass(frozen=True)
class Table:
    """A standing table where a group gathers (alley builds it; a crate or a barrel will do).
    (x, y): its centre; z: its top; radius: its top's radius; group: the group around it."""
    name: str
    x: float
    y: float
    z: float
    radius: float
    group: str

    @property
    def footprint(self):
        """Its square footprint, floor to top."""
        r = self.radius
        return Box(self.x - r, self.x + r, self.y - r, self.y + r, FLOOR_Z, self.z)


STANDING_TABLES = {t.name: t for t in (
    Table("table_g1", 21.5, 3.45, 1.05, 0.3, "g1"),
    Table("table_g3", 71.55, -3.45, 1.05, 0.3, "g3"),
    Table("table_g4", 72.3, 3.45, 1.05, 0.3, "g4"),
    Table("table_g5", 79.0, 0.3, 1.05, 0.35, "g5"),
    Table("table_g6", 86.6, 0.6, 1.05, 0.35, "g6"),
)}
"""Two in nooks between stalls on the north side, one in the south nook, two in the aisle near
the club. Group g2 has no table: it stands under the awning of n13_boards."""

# ----------------------------------------------------------------------------- signs and holograms


@dataclass(frozen=True)
class SignSlot:
    """A rectangle for a sign or hologram, filled by `module`.

    center: the rectangle's centre (x, y, z). normal: the unit direction the face looks toward
    (its viewers are on that side). size: (width, height) in metres, width along `right`
    (horizontal, to a viewer's right as they face the sign), height along +Z. mount: "wall" (flat
    on a building face), "blade" (projecting from a face on brackets, its faces looking along
    the alley), "arch" (spanning the alley's mouth), "front" (flat on the club's front), "air"
    (a hologram floating in front of a face, its projector on the wall), "span" (a hologram hung
    over the aisle from cables).
    """
    name: str
    module: str
    center: tuple
    normal: tuple
    size: tuple
    mount: str
    note: str = ""

    @property
    def right(self):
        """Unit vector along the sign's width, to a viewer's right as they face it."""
        nx, ny, _ = self.normal
        return (-ny, nx, 0.0) if (nx or ny) else (1.0, 0.0, 0.0)

    def corners(self):
        """The four corners, counter-clockwise seen from the front (viewer side)."""
        cx, cy, cz = self.center
        rx, ry, _ = self.right
        hw, hh = self.size[0] / 2, self.size[1] / 2
        return [(cx - rx * hw, cy - ry * hw, cz - hh), (cx + rx * hw, cy + ry * hw, cz - hh),
                (cx + rx * hw, cy + ry * hw, cz + hh), (cx - rx * hw, cy - ry * hw, cz + hh)]

    def bounds(self, depth=0.3):
        """An axis-aligned Box around the rectangle, grown by depth along the normal both ways."""
        pts = self.corners()
        nx, ny, nz = self.normal
        pts += [(x + nx * depth, y + ny * depth, z + nz * depth) for x, y, z in pts]
        pts += [(x - nx * depth, y - ny * depth, z - nz * depth) for x, y, z in pts[:4]]
        xs, ys, zs = zip(*pts)
        return Box(min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def _wall(name, side, x, z, w, h, note=""):
    s = side_sign(side)
    return SignSlot(name, "signs", (x, s * (ALLEY_Y - 0.05), z), (0.0, -s, 0.0), (w, h), "wall", note)


def _blade(name, side, x, z, w, h, note=""):
    s = side_sign(side)
    # its face looks toward the street end (-X), where the hero and the film start
    return SignSlot(name, "signs", (x, s * (ALLEY_Y - 0.25 - w / 2), z), (-1.0, 0.0, 0.0), (w, h), "blade", note)


_BLADES = {"south": (5.0, 15.0, 25.5, 35.5, 45.0, 56.0, 65.5, 75.0, 86.0),
           "north": (10.0, 20.0, 30.5, 40.5, 50.5, 60.5, 70.0, 80.5, 90.5)}
_ROW_B = {"south": (10.0, 30.5, 50.5, 61.0, 80.5), "north": (15.0, 25.5, 35.5, 45.5, 55.5, 75.0)}
_BANNERS = {"south": ((20.0, 24.0), (60.0, 20.0)), "north": ((33.0, 22.0), (78.0, 26.0))}


def _make_sign_slots():
    out = []
    for side in SIDES:
        k = side[0]
        stalls = [s for s in STALL_SLOTS.values() if s.side == side]
        for i, s in enumerate(stalls):
            if i % 2 == 0:
                out.append(_wall("wall_%s_a%02d" % (k, i + 1), side, round(s.cx, 3), 3.8,
                                 round(min(2.6, s.width - 0.4), 3), 0.7,
                                 "over %s, above its awning: the stall's name or what it sells" % s.name))
        for i, x in enumerate(_BLADES[side]):
            out.append(_blade("blade_%s_%02d" % (k, i + 1), side, x, 7.8 if i % 2 == 0 else 9.6, 1.0, 3.6,
                              "a vertical blade sign over the alley, stacked glyphs"))
        for i, x in enumerate(_ROW_B[side]):
            out.append(_wall("wall_%s_b%02d" % (k, i + 1), side, x, 7.0 if i % 2 == 0 else 8.4, 2.6, 1.2,
                             "a wall sign on the second and third storeys"))
        for i, (x, z) in enumerate(_BANNERS[side]):
            out.append(_wall("banner_%s_%d" % (k, i + 1), side, x, z, 2.0, 10.0,
                             "a tall vertical banner high on the face, seen from the hero and holograms stills"))
    out.append(SignSlot("market_sign", "ends", (0.6, 0.0, 5.6), (-1.0, 0.0, 0.0), (8.4, 1.4), "arch",
                        "the market's own name on an arch or banner over the mouth (MARKET_SIGN), facing the street"))
    out.append(SignSlot("club_sign", "ends", (ALLEY_X1 - 0.1, 0.0, 5.0), (-1.0, 0.0, 0.0), (7.0, 2.2), "front",
                        "the club's big neon sign over its entrance, facing down the alley"))
    return out


SIGN_SLOTS = {s.name: s for s in _make_sign_slots()}
"""Name to SignSlot: 56 slots. 21 wall signs over every other stall (`wall_<s|n>_aNN`), 18
blade signs (`blade_<s|n>_NN`), 11 wall signs higher up (`wall_<s|n>_bNN`), 4 tall banners
(`banner_<s|n>_N`): signs fills them. The market sign and the club sign: ends fills them.
buildings keeps each rectangle's wall area plain (no balcony, pipe or AC in front)."""

MARKET_SIGN = SIGN_SLOTS["market_sign"]
"""The market's name over the mouth (ends)."""


def _holo(name, center, normal, size, mount, note):
    return SignSlot(name, "signs", center, normal, size, mount, note)


HOLO_SLOTS = {h.name: h for h in (
    _holo("holo_bowl", (12.0, 0.0, 9.0), (-1.0, 0.0, 0.0), (4.0, 4.0), "span",
          "over the aisle near the noodle bar, facing the street end"),
    _holo("holo_koi", (30.0, 3.3, 15.0), (0.0, -1.0, 0.0), (7.0, 4.0), "air",
          "floating 1.2 m off the north face, a long one for something that swims"),
    _holo("holo_dancer", (42.5, -0.8, 9.5), (-1.0, 0.0, 0.0), (3.6, 5.0), "span",
          "a tall one over the aisle at the parts zone's start"),
    _holo("holo_face", (55.0, -3.3, 18.0), (0.0, 1.0, 0.0), (8.0, 5.0), "air",
          "high off the south face, the biggest"),
    _holo("holo_chip", (64.0, 1.0, 10.5), (-1.0, 0.0, 0.0), (4.0, 4.0), "span",
          "over the aisle where parts give way to food bars"),
    _holo("holo_text", (76.5, 0.0, 15.0), (-1.0, 0.0, 0.0), (6.0, 3.5), "span",
          "scrolling text across the alley near the club"),
    _holo("holo_club", (88.0, 0.0, 19.5), (-1.0, 0.0, 0.0), (6.0, 5.0), "span",
          "above the club's approach, seen from the hero still"),
    _holo("holo_scroll", (22.0, -3.3, 20.0), (0.0, 1.0, 0.0), (6.0, 3.5), "air",
          "high off the south face near the street end"),
)}
"""Name to hologram slot (signs fills them): 8 volumes over the aisle or off the faces,
centres 9 to 20 m up. `bounds()` is the volume to keep clear: buildings keeps balconies, fire
escapes and ACs out of the "air" ones off its faces, alley keeps its cables out of all."""


@dataclass(frozen=True)
class CableSpan:
    """An overhead line across the alley (alley builds it): from p0 on the south face to p1 on
    the north face, sagging `sag` metres at its middle. kind: "power" (bare cables),
    "lights" (a string of bulbs), "lanterns" (paper lanterns)."""
    name: str
    p0: tuple
    p1: tuple
    sag: float
    kind: str


_SPAN_X = (7.5, 13.0, 17.6, 22.8, 28.0, 33.0, 38.0, 43.6, 47.8, 53.2, 58.2, 63.0, 67.8, 72.5, 77.8, 83.3, 92.8)
"""Where the overhead lines cross: between the blade signs, the hologram spans and the wall
signs of the second storey."""


def _make_spans():
    kinds = ("lights", "power", "lanterns", "power", "lights", "lanterns")
    out = []
    for i, x in enumerate(_SPAN_X):
        dx = 0.3 if i % 2 == 0 else -0.3
        z0 = 5.4 + (i * 1.3) % 2.6
        out.append(CableSpan("span_%02d" % (i + 1), (x, -ALLEY_Y, round(z0, 3)), (round(x + dx, 3), ALLEY_Y, round(z0 + 0.4, 3)),
                             round(0.5 + (i % 3) * 0.3, 3), kinds[i % len(kinds)]))
    return out


CABLE_SPANS = {c.name: c for c in _make_spans()}
"""Name to CableSpan: 17 lines across the alley, 5.4 to 8.8 m up at the faces, string lights
and lanterns among bare cables, clear of every sign and hologram. alley may add more where
nothing else is."""

# ----------------------------------------------------------------------------- people

ROLES = ("cook", "merchant", "browser", "seated", "group", "queue", "bouncer", "passer")
POSES = {
    "cook": ("wok_toss", "stir_pot", "turn_skewers", "lift_steamer", "flip_griddle", "fry_basket", "pour_tea"),
    "merchant": ("merchant_stand", "merchant_arms", "repair_sit"),
    "browser": ("browse_look", "browse_point", "browse_lean"),
    "seated": ("sit_eat", "sit_drink", "sit_talk"),
    "group": ("talk", "listen", "laugh", "drink", "phone"),
    "queue": ("queue_wait", "queue_phone"),
    "bouncer": ("bouncer_arms",),
    "passer": ("walk_umbrella", "walk_hood"),
}
"""The pose names each role uses (people builds them)."""
COOK_POSE = {"wok": "wok_toss", "pot": "stir_pot", "grill": "turn_skewers", "steamer": "lift_steamer",
             "griddle": "flip_griddle", "fryer": "fry_basket", "kettle": "pour_tea"}


@dataclass(frozen=True)
class Anchor:
    """Where a person stands or sits (people builds the person).

    (x, y, z): the point on the floor under the person (their feet when standing, under the
    pelvis when sitting); the person's root object goes here. heading: the way they face
    (degrees, see the module docstring). pose: a name from POSES[role]. role: one of ROLES.
    group: "" or the group's name ("g1".."g6"; the queue is "queue"). support: the module that
    builds what is under them (alley: the floor; ends: the street's sidewalk; food: a bar
    stool; parts: a merchant's stool). seat_height: the seat's top above z for a sitting pose,
    0 standing. stall: the stall a cook, merchant or browser belongs to; seat: the SEATS name a
    seated patron sits on.
    """
    name: str
    x: float
    y: float
    z: float
    heading: float
    pose: str
    role: str
    group: str = ""
    support: str = "alley"
    seat_height: float = 0.0
    stall: str = ""
    seat: str = ""
    note: str = ""

    @property
    def pos(self):
        """(x, y, z)."""
        return (self.x, self.y, self.z)


_BROWSE = {"s01_wok": (-0.8, 0.7), "s05_chips": (0.0,), "s06_grill": (0.3,), "s08_cables": (-0.4,),
           "s09_griddle": (0.2,), "s10_boards": (-0.6, 0.6), "s11_drives": (0.1,), "s13_chips": (-0.5, 0.6),
           "s15_screens": (0.4,), "s16_cables": (0.0,), "n03_boards": (0.2,), "n04_wok": (-0.5,),
           "n05_grill": (0.4,), "n08_chips": (-0.3, 0.6), "n09_screens": (0.0,), "n11_drives": (-0.2,),
           "n12_cables": (0.3,), "n14_screens": (-0.6, 0.7), "n16_griddle": (0.0,), "n17_chips": (0.1,)}
"""Browsers in front of stalls: stall to offsets from the stall's middle along x."""
_EMPTY_SEATS = {"s04_noodles_seat2", "s18_grill_seat4", "s19_drinks_seat1", "s20_noodles_seat3",
                "n18_wok_seat1", "n19_noodles_seat4", "n21_drinks_seat2", "n21_drinks_seat4"}
"""Stools left empty, so the bars do not look like rows of clones."""
_GROUPS = (
    # name, centre, radius, angles (degrees) of the members around it, table or ""
    ("g1", (21.5, 3.45), 0.8, (180.0, 250.0, 320.0), "table_g1"),
    ("g2", (48.8, 1.35), 0.55, (90.0, 210.0, 330.0), ""),
    ("g3", (71.55, -3.45), 0.85, (165.0, 120.0, 65.0, 20.0), "table_g3"),
    ("g4", (72.3, 3.45), 0.85, (195.0, 240.0, 295.0, 340.0), "table_g4"),
    ("g5", (79.0, 0.3), 0.85, (0.0, 72.0, 144.0, 216.0, 288.0), "table_g5"),
    ("g6", (86.6, 0.6), 0.9, (15.0, 75.0, 135.0, 195.0, 255.0, 315.0), "table_g6"),
)
_PASSERS = ((8.4, -0.6, 0.0), (17.8, 0.7, 180.0), (26.2, -0.4, 0.0), (33.4, 0.8, 180.0),
            (41.2, -0.5, 0.0), (46.0, -0.9, 180.0), (55.6, 0.6, 0.0), (62.2, -0.7, 180.0),
            (67.8, 0.5, 0.0), (83.0, -1.0, 180.0))
_STREET_PASSERS = ((-1.6, 6.5, -90.0), (-2.1, -7.6, 90.0))


def _make_anchors():
    out = []
    rr = [0]

    def pick(role, i):
        p = POSES[role]
        return p[i % len(p)]

    # cooks: one behind every cooktop, facing the aisle
    for c in COOKTOPS.values():
        s = STALL_SLOTS[c.stall]
        w = s.work
        out.append(Anchor("cook_" + c.name, c.x, round((w.y0 + w.y1) / 2, 3), FLOOR_Z, s.heading,
                          COOK_POSE[c.kind], "cook", stall=s.name, note="behind cooktop %s" % c.name))
    # merchants: one at every parts stall
    for i, s in enumerate(stalls_of("parts").values()):
        w = s.work
        if s.sub == "repair":
            pose, sh, sup = "repair_sit", 0.6, "parts"
        else:
            pose, sh, sup = ("merchant_stand", "merchant_arms")[i % 2], 0.0, "alley"
        out.append(Anchor("merchant_" + s.name, round(s.cx + (0.3 if i % 2 else -0.3), 3),
                          round((w.y0 + w.y1) / 2, 3), FLOOR_Z, s.heading, pose, "merchant", support=sup,
                          seat_height=sh, stall=s.name, note="behind the table" if sh == 0 else "on a stool at the bench"))
    # browsers: in front of stalls, facing them
    n = 0
    for st, offs in _BROWSE.items():
        s = STALL_SLOTS[st]
        for k, off in enumerate(offs):
            x, y, z = s.front_point(s.cx + off)
            turn = (-15.0, 10.0, 0.0, 20.0)[n % 4]
            out.append(Anchor("browser_%02d" % (n + 1), round(x, 3), round(y, 3), z, -s.heading + turn,
                              pick("browser", n), "browser", stall=st, note="looking over %s" % st))
            n += 1
    # seated patrons on the bars' stools
    for i, seat in enumerate(SEATS.values()):
        if seat.name in _EMPTY_SEATS:
            continue
        out.append(Anchor("seated_" + seat.name, seat.x, seat.y, FLOOR_Z, seat.heading, pick("seated", i),
                          "seated", support="food", seat_height=seat.z, stall=seat.stall, seat=seat.name))
    # groups
    for g, (cx, cy), r, angles, table in _GROUPS:
        for k, a in enumerate(angles):
            x = round(cx + r * math.cos(math.radians(a)), 3)
            y = round(cy + r * math.sin(math.radians(a)), 3)
            out.append(Anchor("group_%s_%d" % (g, k + 1), x, y, FLOOR_Z,
                              heading_to((x, y), (cx, cy)), pick("group", k + len(g)), "group", group=g,
                              note=("around %s" % table) if table else "standing together under an awning"))
    # the queue, along the south wall to the door, and the bouncer
    (hx, hy), (tx, ty) = CLUB_END.queue_line
    for k in range(9):
        x = hx - k * (hx - tx) / 8
        out.append(Anchor("queue_%d" % (k + 1), round(x, 3), hy, FLOOR_Z, 25.0 if k == 0 else (0.0, 8.0, -6.0)[k % 3],
                          pick("queue", k), "queue", group="queue", note="in line for the club"))
    out.append(Anchor("bouncer", 94.9, 1.75, FLOOR_Z, -160.0, "bouncer_arms", "bouncer",
                      note="by the door, watching the alley and the queue"))
    for k, (x, y, h) in enumerate(_PASSERS):
        out.append(Anchor("passer_%02d" % (k + 1), x, y, FLOOR_Z, h, pick("passer", k), "passer",
                          note="walking down the aisle"))
    for k, (x, y, h) in enumerate(_STREET_PASSERS):
        out.append(Anchor("passer_street_%d" % (k + 1), x, y, STREET_END.sidewalk_z, h, pick("passer", k + 1),
                          "passer", support="ends", note="on the cross street's near sidewalk"))
    return out


PEOPLE_ANCHORS = {a.name: a for a in _make_anchors()}
"""Name to Anchor: 135 people. A cook behind every cooktop (26), a merchant at every parts
stall (17), 25 browsers at stall fronts, 20 seated patrons on 20 of the bars' 28 stools, six
groups of 3 to 6 (25), nine in the club's queue and its bouncer, 12 passers-by (two of them on
the cross street's sidewalk)."""


def anchors_of(role=None, group=None):
    """Anchors by role and/or group, by name."""
    return {k: a for k, a in PEOPLE_ANCHORS.items()
            if (role is None or a.role == role) and (group is None or a.group == group)}


def groups():
    """Group name ("g1".."g6") to the names of its members; the queue is not a group."""
    out = {}
    for k, a in PEOPLE_ANCHORS.items():
        if a.role == "group":
            out.setdefault(a.group, []).append(k)
    return out


def obstacles():
    """Name to Box of what a person may not stand in: every stall's footprint, every standing
    table, the club's entrance. A cook or merchant stands in their own stall's `work` box."""
    out = {("stall " + k): s.footprint for k, s in STALL_SLOTS.items()}
    out.update({("table " + k): t.footprint for k, t in STANDING_TABLES.items()})
    out["club entrance"] = CLUB_END.entrance
    return out


def walkable(p):
    """True when (x, y) of p is on a floor people stand on: the alley floor or the cross
    street's near sidewalk."""
    return ALLEY_FLOOR.contains_xy(p) or STREET_END.near_sidewalk.contains_xy(p)

# ----------------------------------------------------------------------------- views and stills


@dataclass(frozen=True)
class View:
    """A camera: location, target point, focal length (mm, 36 mm sensor width), lens shift
    (fractions of the frame), what it frames, and an orthographic scale (metres across the
    frame; 0 for a perspective camera)."""
    location: tuple
    target: tuple
    lens: float
    shift: tuple = (0.0, 0.0)
    note: str = ""
    ortho: float = 0.0


@dataclass(frozen=True)
class Still:
    """A still's rough camera (shots refines it in the scene; the film's shot passes through
    it). subject: the layout name it frames (a stall, a group, a slot, "club", "market")."""
    name: str
    location: tuple
    target: tuple
    lens: float
    subject: str
    note: str = ""

    @property
    def view(self):
        """The still as a harness View."""
        return View(self.location, self.target, self.lens, (0.0, 0.0), self.note)


STILLS = {s.name: s for s in (
    Still("mouth", (-13.4, -3.0, 1.7), (14.0, 0.6, 4.0), 24.0, "market",
          "from the far sidewalk across the traffic into the alley's mouth under the market sign"),
    Still("wok", (7.6, -0.4, 1.55), (4.6, -3.2, 1.2), 30.0, "s01_wok",
          "a cook at a wok in flame and steam, close"),
    Still("noodle_bar", (18.6, 0.5, 1.45), (14.4, -2.3, 1.05), 30.0, "s04_noodles",
          "the noodle bar's seated patrons along its counter"),
    Still("grill_smoke", (15.2, -1.2, 1.35), (18.2, 3.1, 1.9), 26.0, "n05_grill",
          "the grill's smoke rising under the lanterns"),
    Still("holograms", (33.0, -0.8, 1.6), (48.0, 0.8, 13.0), 18.0, "holo_dancer",
          "looking up through the rain at the holograms over the aisle"),
    Still("parts_bins", (47.8, -0.6, 1.65), (46.3, -2.95, 0.95), 30.0, "s13_chips",
          "close over the bins and trays of a parts merchant"),
    Still("screens", (55.9, -1.2, 1.5), (53.6, 3.9, 1.6), 26.0, "n14_screens",
          "the stacked old monitors of a screens stall"),
    Still("groups", (74.4, -1.7, 1.6), (79.0, 0.35, 1.3), 30.0, "g5",
          "a group gathered at a standing table near the food bars"),
    Still("club", (83.5, 2.0, 1.8), (96.0, -0.6, 3.6), 24.0, "club",
          "the club's entrance, its sign, the queue and the bouncer"),
    Still("hero", (-7.0, -1.2, 10.5), (60.0, 0.3, 5.0), 22.0, "market",
          "the whole market from above the street end, down the alley to the club's glow"),
)}
"""The ten stills in the film's order, the hero last (architecture.md §1, §3)."""
STILL_ORDER = tuple(STILLS)

MODULE_VIEWS = {
    "hero": STILLS["hero"].view,
    "mouth": STILLS["mouth"].view,
    "club": STILLS["club"].view,
    "atmos": View((-2.0, 0.0, 1.7), (60.0, 0.0, 4.0), 24.0, (0.0, 0.0),
                  "down the alley at eye height from the mouth: fog depth, rain"),
    "buildings": View((6.0, -3.0, 2.0), (48.0, 2.8, 24.0), 18.0, (0.0, 0.0),
                      "up the north face and along the south one, the skyline's steps"),
    "ends": View((12.0, 1.0, 2.2), (-12.0, -1.0, 2.6), 24.0, (0.0, 0.0),
                 "out of the alley toward the cross street and its traffic"),
    "alley": View((4.0, 1.4, 0.6), (40.0, -0.4, 0.9), 22.0, (0.0, 0.0),
                  "low over the wet floor down the aisle"),
    "food": View((7.6, 0.2, 1.7), (4.6, -3.2, 1.1), 26.0, (0.0, 0.0),
                 "close on the first wok stall"),
    "parts": View((38.6, 0.4, 1.7), (36.0, -3.2, 0.9), 26.0, (0.0, 0.0),
                  "close on the boards stall s10"),
    "signs": View((10.0, 0.0, 1.7), (50.0, 0.0, 9.0), 20.0, (0.0, 0.0),
                  "along the alley, tilted up at the signs and holograms"),
    "people": View((63.5, -1.6, 2.6), (80.0, 0.5, 1.2), 28.0, (0.0, 0.0),
                   "over the crowd by the food bars and the groups"),
    "shots": STILLS["hero"].view,
    "test_wall": View((2.0, 0.9, 1.5), (2.0, 4.3, 1.5), 50.0, (0.0, 0.0),
                      "the harness's pixel test wall, close"),
    "top": View((47.0, 0.0, 80.0), (47.0, 0.0, 0.0), 50.0, (0.0, 0.0),
                "straight down on the whole alley (orthographic): the layout's diagram", ortho=112.0),
}
"""A harness camera for each module, the whole (`hero`), both ends (`mouth`, `club`), the
test wall and the top-down diagram (`top`; render it wide, e.g. --res 1920x360). The checks
find the stills' cameras by their `cpm_shot` tag, not here."""

# ----------------------------------------------------------------------------- lookups


def slots_for(module):
    """The sign and hologram slots a module fills, by name."""
    out = {k: s for k, s in SIGN_SLOTS.items() if s.module == module}
    out.update({k: s for k, s in HOLO_SLOTS.items() if s.module == module})
    return out


def anchors_supported_by(module):
    """The people anchors whose floor or seat a module builds, by name."""
    return {k: a for k, a in PEOPLE_ANCHORS.items() if a.support == module}


def scene_bounds():
    """A Box around everything the scene holds (the cross street to the club's back)."""
    return Box(STREET_END.far_buildings.x0, CLUB_END.building.x1, -60.0, 60.0, -1.0, 60.0)


def describe(out=print):
    """Print the stalls, cooktops, seats, anchors by role, groups, slots and stills."""
    for side in SIDES:
        out("%s side:" % side)
        for s in stalls_of(side=side).values():
            out("  %-14s x %6.2f..%6.2f  %-5s %-8s%s  cooktops %d  seats %d" % (
                s.name, s.x0, s.x1, s.kind, s.sub, " bar" if s.bar else "    ", len(cooktops_of(s.name)),
                len(seats_of(s.name))))
    roles = {}
    for a in PEOPLE_ANCHORS.values():
        roles[a.role] = roles.get(a.role, 0) + 1
    out("stalls %d (food %d, parts %d, bars %d); cooktops %d; seats %d; tables %d" % (
        len(STALL_SLOTS), len(stalls_of("food")), len(stalls_of("parts")),
        sum(s.bar for s in STALL_SLOTS.values()), len(COOKTOPS), len(SEATS), len(STANDING_TABLES)))
    out("people %d: %s" % (len(PEOPLE_ANCHORS), ", ".join("%s %d" % (r, roles.get(r, 0)) for r in ROLES)))
    out("groups: %s" % ", ".join("%s %d" % (g, len(m)) for g, m in sorted(groups().items())))
    out("sign slots %d (signs %d, ends %d); hologram slots %d; cable spans %d" % (
        len(SIGN_SLOTS), len([s for s in SIGN_SLOTS.values() if s.module == "signs"]),
        len([s for s in SIGN_SLOTS.values() if s.module == "ends"]), len(HOLO_SLOTS), len(CABLE_SPANS)))
    for s in STILLS.values():
        out("still %-11s at (%6.1f, %5.1f, %4.1f) -> %s" % (s.name, s.location[0], s.location[1], s.location[2],
                                                         s.subject))
