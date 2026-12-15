"""Where every part of the two buildings goes, decided from the frozen layout and seeded decks.
Pure Python (no Blender), so tests and tools can read it; `make()` builds the plan once.

Faces. Each mass has an alley face (its lower storeys on the layout's face plane, its setback
storeys on a plane `setback` metres back) and the two masses at x = 0 also a street face (the
plane x = 0, facing the cross street). A face is a frame: p(u, z, d) = origin + u U + z Z + d N,
N the outward normal (toward the alley or the street), d < 0 into the building.

Windows sit on a bay grid per mass style, one or two to a bay, a storey's sill 0.9 m above its
floor. A window whose opening touches a wall-sign or banner rectangle is left out (the wall
stays plain for the sign). Each window draws a room from a shuffled deck per side (`ROOM_DECK`:
about a third lit), a pane style from its mass, and a treatment.

Protrusions (balconies, cages, air-conditioners, laundry poles, fire escapes, pipes) are kept
out of `keepouts()`: every face sign slot's rectangle pushed 1.6 m out from the wall, the blade
signs' volumes, the "air" holograms' volumes extended back to their wall, a box round each
cable span's end, the market sign's ends at the mouth, and the stalls' band below 3.1 m.
"""
from dataclasses import dataclass, field
import math
import random
import zlib

from cpm.core import layout as L

SEED = 20261214
REVEAL = 0.24
"""The wall's thickness at an opening (the reveal's depth); panes sit 0.12 in."""
PANE_D = -0.12
ROOM_DEPTH = 1.05
"""How far a room box runs behind the wall's inner face."""
SILL_H = 0.9
GROUND_TOP = L.FIRST_STOREY_H
STALL_BAND_TOP = 3.1
"""Below this the ground storey is the stalls' (awnings top out at 3.05 m)."""
EDGE = 0.7
"""Bays start this far in from a mass's ends."""


def rng(name):
    """A random.Random seeded from the build's seed and a name (stable across runs)."""
    return random.Random((zlib.crc32(("buildings." + name).encode("utf-8")) ^ SEED) & 0xFFFFFFFF)


# ----------------------------------------------------------------------------- styles


@dataclass(frozen=True)
class Style:
    """How a mass's face looks: its wall texture, ground storey, bay width, windows (w, h, two
    to a bay or one), pane styles, belt course every `belt` storeys, and the odds of balcony
    stacks, cages, air-conditioners and laundry poles."""
    wall: str
    ground: str
    bay: float
    win_w: float
    win_h: float
    pair: bool
    panes: tuple
    belt: int
    balcony_cols: float
    cage: float
    ac: float
    pole: float
    grille: float


STYLES = {
    "s1": Style("tile", "ground_a", 2.7, 1.35, 1.55, False, ("alu", "green"), 1, 0.30, 0.10, 0.45, 0.10, 0.10),
    "s2": Style("plaster", "ground_b", 3.2, 0.95, 1.45, True, ("white", "rust"), 2, 0.25, 0.14, 0.40, 0.12, 0.12),
    "s3": Style("panel", "ground_a", 2.4, 1.5, 1.6, False, ("alu", "white"), 1, 0.35, 0.08, 0.50, 0.06, 0.06),
    "s4": Style("brick", "ground_b", 2.9, 1.25, 1.7, False, ("green", "rust"), 3, 0.20, 0.16, 0.42, 0.12, 0.14),
    "n1": Style("mosaic", "ground_b", 2.5, 1.3, 1.5, False, ("white", "alu"), 1, 0.30, 0.12, 0.48, 0.10, 0.10),
    "n2": Style("clad", "ground_a", 3.0, 1.0, 1.5, True, ("alu", "rust"), 2, 0.28, 0.08, 0.45, 0.08, 0.06),
    "n3": Style("render", "ground_b", 2.6, 1.4, 1.5, False, ("green", "white"), 1, 0.25, 0.15, 0.50, 0.12, 0.14),
    "n4": Style("tile_pink", "ground_a", 2.8, 1.45, 1.6, False, ("white", "alu"), 2, 0.32, 0.10, 0.44, 0.10, 0.08),
}

ROOM_KINDS = ("warm", "tv", "fluoro", "neon", "grow", "blinds", "dark", "dark2")
ROOM_WEIGHTS = {"warm": 10, "tv": 6, "fluoro": 6, "neon": 3, "grow": 2, "blinds": 6, "dark": 37, "dark2": 30}
"""Room kinds by weight in each side's deck: 33 lit in 100."""
LIT = ("warm", "tv", "fluoro", "neon", "grow", "blinds")
TV_VARIANTS = 3
"""Television rooms flicker on one of three patterns."""
ATLAS_CELLS = 16


# ----------------------------------------------------------------------------- records


@dataclass(frozen=True)
class Face:
    """A face of a mass: name, mass, side, kind ("alley", "setback" or "street"), the frame
    (origin, U, N), its extent u0..u1 and z0..z1, and the storeys whose windows it holds."""
    name: str
    mass: str
    side: str
    kind: str
    origin: tuple
    U: tuple
    N: tuple
    u0: float
    u1: float
    z0: float
    z1: float
    storeys: tuple

    def p(self, u, z, d=0.0):
        """The world point at (u, z, d) of the frame."""
        o, U, N = self.origin, self.U, self.N
        return (o[0] + U[0] * u + N[0] * d, o[1] + U[1] * u + N[1] * d, z + o[2])

    def aabb(self, u0, u1, z0, z1, d0, d1):
        """The world Box round the frame's block (u0..u1, z0..z1, d0..d1)."""
        pts = [self.p(u, 0.0, d) for u in (u0, u1) for d in (d0, d1)]
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        return L.Box(min(xs), max(xs), min(ys), max(ys), min(z0, z1), max(z0, z1))


@dataclass
class Window:
    """A window opening on a face: u0..u1, z0..z1 (world z), its storey's floor z, the room
    behind it (atlas kind, cell 0..15, variant), its pane style and treatment ("plain",
    "grille", "boarded", "ac_in", "plants"), and door=True for a balcony or fire-escape door."""
    face: str
    storey: int
    u0: float
    u1: float
    z0: float
    z1: float
    floor: float
    room: str = "dark"
    cell: int = 0
    variant: int = 0
    pane: str = "alu"
    treat: str = "plain"
    door: bool = False
    stair: bool = False

    @property
    def uc(self):
        """The opening's middle along the face."""
        return (self.u0 + self.u1) / 2

    @property
    def lit(self):
        """True for a lit room."""
        return self.room in LIT


@dataclass
class Protrusion:
    """Something hung on a face: kind ("balcony", "cage", "ac", "pole", "fire", "pipe",
    "bracket", "lamp"), the face, its block in the frame (u0..u1, z0..z1, d0..d1, d > 0 out
    of the wall) and a seed for its details."""
    kind: str
    face: str
    u0: float
    u1: float
    z0: float
    z1: float
    d0: float
    d1: float
    seed: int = 0
    info: dict = field(default_factory=dict)


@dataclass
class Opening:
    """A ground-storey opening: kind ("shopfront", "door", "hatch", "shutter", "lobby", "vent",
    "transom"), its face, u0..u1, z0..z1, depth (how far it is recessed) and a seed."""
    kind: str
    face: str
    u0: float
    u1: float
    z0: float
    z1: float
    depth: float
    seed: int = 0


@dataclass
class RoofItem:
    """A thing on a roof or terrace: kind ("tank", "mast", "dish", "hut", "vent", "condenser",
    "shack", "aerial", "light"), the mass, its world centre (x, y) on the roof at z, a size and a
    seed."""
    kind: str
    mass: str
    x: float
    y: float
    z: float
    size: float
    seed: int = 0
    info: dict = field(default_factory=dict)


@dataclass
class Plan:
    """Everything the builders need: faces, windows, protrusions, openings, roof items and the
    keep-out boxes."""
    faces: dict
    windows: list
    protrusions: list
    openings: list
    roof: list
    keepouts: list


# ----------------------------------------------------------------------------- faces


MASS = {m.name: m for m in L.BUILDING_MASSES}


def ground_face(side):
    """The ground storey of a side's alley face, x 0 .. 96 and z 0 .. 4.5, one plane for all
    its masses (their setbacks start higher up)."""
    s = L.side_sign(side)
    m0 = L.masses_of(side)[0]
    return Face(side + "_ground", m0.name, side, "ground", (0.0, L.face_y(side), 0.0), (1.0, 0.0, 0.0),
                (0.0, -s, 0.0), L.ALLEY_X0, L.ALLEY_X1, 0.0, GROUND_TOP, (0,))


def mass_faces(m):
    """The faces of a mass (alley face, setback face if any, street face if at x = 0)."""
    s = L.side_sign(m.side)
    n = m.storeys
    low = tuple(range(0, n - m.setback_storeys))
    out = [Face(m.name + "_alley", m.name, m.side, "alley", (0.0, L.face_y(m.side), 0.0), (1.0, 0.0, 0.0),
                (0.0, -s, 0.0), m.x0, m.x1, GROUND_TOP, m.setback_z, low)]
    if m.setback_storeys:
        top = tuple(range(n - m.setback_storeys, n))
        out.append(Face(m.name + "_setback", m.name, m.side, "setback",
                        (0.0, L.face_y(m.side) + s * m.setback, 0.0), (1.0, 0.0, 0.0), (0.0, -s, 0.0),
                        m.x0, m.x1, m.setback_z, m.height, top))
    if m.street_face:
        # the plane x = 0 facing the street, u from the alley face back into the block
        out.append(Face(m.name + "_street", m.name, m.side, "street", (L.ALLEY_X0, L.face_y(m.side), 0.0),
                        (0.0, s, 0.0), (-1.0, 0.0, 0.0), 0.0, m.depth, 0.0, m.height, tuple(range(0, n))))
    return out


# ----------------------------------------------------------------------------- keep-outs


def keepouts():
    """[(name, Box)]: volumes no protrusion may enter (see the module docstring)."""
    out = []
    for k, s in L.SIGN_SLOTS.items():
        if s.mount == "wall":
            side = "south" if s.center[1] < 0 else "north"
            fy = L.face_y(side)
            out_y = fy - L.side_sign(side) * 1.6
            hw, hh = s.size[0] / 2, s.size[1] / 2
            out.append((k, L.Box(s.center[0] - hw - 0.3, s.center[0] + hw + 0.3, min(fy, out_y), max(fy, out_y),
                                 s.center[2] - hh - 0.3, s.center[2] + hh + 0.3)))
        elif s.mount == "blade":
            b = s.bounds(0.3)
            side = "south" if s.center[1] < 0 else "north"
            fy = L.face_y(side)
            out.append((k, L.Box(b.x0 - 0.3, b.x1 + 0.3, min(b.y0, fy), max(b.y1, fy), b.z0 - 0.3, b.z1 + 0.3)))
        elif s.mount == "arch":
            b = s.bounds(0.3)
            out.append((k, L.Box(b.x0 - 0.6, b.x1 + 1.0, -L.ALLEY_Y - 0.1, L.ALLEY_Y + 0.1, b.z0 - 0.5, b.z1 + 0.5)))
    for k, h in L.HOLO_SLOTS.items():
        b = h.bounds(0.3)
        if h.mount == "air":
            side = "south" if h.center[1] < 0 else "north"
            fy = L.face_y(side)
            out.append((k, L.Box(b.x0 - 0.5, b.x1 + 0.5, min(b.y0, fy), max(b.y1, fy), b.z0 - 0.5, b.z1 + 0.5)))
        else:
            out.append((k, b))
    for k, c in L.CABLE_SPANS.items():
        for tag, p in (("p0", c.p0), ("p1", c.p1)):
            s = -1.0 if p[1] < 0 else 1.0
            out.append(("%s_%s" % (k, tag), L.Box(p[0] - 0.7, p[0] + 0.7, min(p[1], p[1] - s * 1.5),
                                                  max(p[1], p[1] - s * 1.5), p[2] - 1.0, p[2] + 0.8)))
    for side in L.SIDES:
        y0, y1 = L.band_y(side, -0.1, L.STALL_DEPTH + L.AWNING_OVERHANG + 0.1)
        out.append(("stall_band_" + side, L.Box(L.ALLEY_X0 - 0.1, L.ALLEY_X1 + 0.1, y0, y1, -0.1, STALL_BAND_TOP)))
    return out


def plain_rects(face):
    """[(u0, u1, z0, z1)] on a face where windows are left out: the wall signs' and banners'
    rectangles (grown by 0.2 m) that lie on its plane."""
    out = []
    if face.kind == "street":
        return out
    fy = face.origin[1]
    for s in L.SIGN_SLOTS.values():
        if s.mount != "wall" or abs(s.center[1] - fy) > 0.3:
            continue
        hw, hh = s.size[0] / 2, s.size[1] / 2
        out.append((s.center[0] - hw - 0.2, s.center[0] + hw + 0.2, s.center[2] - hh - 0.2, s.center[2] + hh + 0.2))
    return out


def blocked(box, kos):
    """The name of the first keep-out a world Box overlaps, or None."""
    for name, k in kos:
        if box.overlaps(k):
            return name
    return None


# ----------------------------------------------------------------------------- the plan


def _deck(name, weights, n):
    r = rng("deck_" + name)
    out = []
    while len(out) < n:
        d = [k for k, w in weights.items() for _ in range(w)]
        r.shuffle(d)
        out.extend(d)
    return out[:n]


def _bays(u0, u1, bay):
    n = max(1, int(round((u1 - u0 - 2 * EDGE) / bay)))
    w = (u1 - u0 - 2 * EDGE) / n
    return [(u0 + EDGE + w * k, u0 + EDGE + w * (k + 1)) for k in range(n)]


def _rect_hit(r, rects):
    return any(r[0] < q[1] and q[0] < r[1] and r[2] < q[3] and q[2] < r[3] for q in rects)


def _windows(face, style, r):
    """The window openings of a face (room kinds are dealt later)."""
    out = []
    bays = _bays(face.u0, face.u1, style.bay if face.kind != "street" else 2.6)
    plain = plain_rects(face)
    sr = rng("stair_" + (face.mass if face.kind != "street" else face.name))
    stair_b = sr.randrange(1, len(bays) - 1) if len(bays) >= 4 else None
    for i in face.storeys:
        if i == 0:
            continue
        floor = L.storey_z(i)
        for b, (a0, a1) in enumerate(bays):
            c = (a0 + a1) / 2
            if b == stair_b:
                rect = (c - 0.35, c + 0.35, floor + 1.55, floor + 2.7)
                if not _rect_hit(rect, plain):
                    out.append(Window(face.name, i, rect[0], rect[1], rect[2], rect[3], floor, room="fluoro",
                                      cell=sr.randrange(ATLAS_CELLS), pane="white", stair=True))
                continue
            ww = style.win_w if face.kind != "street" else 1.3
            if style.pair and face.kind != "street":
                q = (a1 - a0) / 4
                centres = (c - q, c + q)
            else:
                centres = (c,)
            for k, cu in enumerate(centres):
                w = ww * (0.9 + 0.2 * r.random()) if r.random() < 0.15 else ww
                h = style.win_h
                rect = (cu - w / 2, cu + w / 2, floor + SILL_H, floor + SILL_H + h)
                if _rect_hit(rect, plain):
                    continue
                out.append(Window(face.name, i, rect[0], rect[1], rect[2], rect[3], floor,
                                  pane=style.panes[(b + i) % 2 if r.random() < 0.85 else 0]))
    return out, bays


BALCONY_EXTRA = 0.2
"""Added to every style's odds of a balcony stack (decision D3 in the plan)."""
BALCONY_TOP = 2.62
"""A balcony's things reach this far above its floor (a cage's roof, washing under the slab)."""


def _balcony_box(face, u0, u1, floor, depth):
    return face.aabb(u0, u1, floor - 0.3, floor + BALCONY_TOP, 0.0, depth)


def make():
    """The plan (built once, then cached)."""
    global _PLAN
    if _PLAN is not None:
        return _PLAN
    faces, windows, prots, opens, roof = {}, [], [], [], []
    kos = keepouts()
    for m in L.BUILDING_MASSES:
        for f in mass_faces(m):
            faces[f.name] = f
    for side in L.SIDES:
        faces[side + "_ground"] = ground_face(side)
    # windows and what hangs on them, face by face
    bays_of = {}
    for f in faces.values():
        if f.kind == "ground":
            continue
        st = STYLES[f.mass]
        r = rng("face_" + f.name)
        ws, bays = _windows(f, st, r)
        bays_of[f.name] = bays
        windows.extend(ws)
    _deal_rooms(windows, faces)
    _fire_escapes(faces, windows, prots, kos)
    _balconies(faces, windows, prots, kos, bays_of)
    _small_protrusions(faces, windows, prots, kos)
    _pipes(faces, windows, prots, kos, bays_of)
    _ground(faces, opens)
    _roofs(roof)
    _PLAN = Plan(faces, windows, prots, opens, roof, kos)
    return _PLAN


_PLAN = None


def _deal_rooms(windows, faces):
    for side in L.SIDES:
        ws = [w for w in windows if faces[w.face].side == side and not w.stair]
        deck = _deck(side, ROOM_WEIGHTS, len(ws))
        r = rng("rooms_" + side)
        cells = {k: list(range(ATLAS_CELLS)) for k in ROOM_KINDS}
        for k in cells:
            r.shuffle(cells[k])
        used = {k: 0 for k in ROOM_KINDS}
        for w, kind in zip(ws, deck):
            w.room = kind
            w.cell = cells[kind][used[kind] % ATLAS_CELLS]
            used[kind] += 1
            w.variant = r.randrange(TV_VARIANTS) if kind == "tv" else 0
            t = r.random()
            st = STYLES[faces[w.face].mass]
            if t < st.grille:
                w.treat = "grille"
            elif t < st.grille + 0.04:
                w.treat = "boarded"
                w.room = "dark2"
            elif t < st.grille + 0.12:
                w.treat = "plants"
            elif t < st.grille + 0.17 and not w.lit:
                w.treat = "ac_in"


def _fire_escapes(faces, windows, prots, kos):
    """Up to two fire escapes a side: two bays wide, from the lowest storey whose run is clear of
    every keep-out up to the face's top storey, on alley faces only."""
    want = {"south": ("s1", "s3", "s4"), "north": ("n2", "n3", "n4")}
    for side, masses in want.items():
        made = 0
        for mn in masses:
            if made >= 2:
                break
            f = faces[mn + "_alley"]
            bays = _bays(f.u0, f.u1, STYLES[mn].bay)
            r = rng("fire_" + mn)
            order = list(range(len(bays) - 1))
            r.shuffle(order)
            for b in order:
                u0, u1 = bays[b][0] + 0.15, bays[b + 1][1] - 0.15
                if u1 - u0 > 6.0:
                    continue
                run = []
                for i in f.storeys:
                    if i == 0:
                        continue
                    floor = L.storey_z(i)
                    box = f.aabb(u0 - 0.2, u1 + 0.2, floor - 0.3, floor + 3.0, 0.0, 1.35)
                    if blocked(box, kos):
                        if len(run) >= 5:
                            break
                        run = []
                        continue
                    run.append(i)
                # the drop ladder hangs 2.7 m under the lowest landing
                while len(run) >= 5 and blocked(f.aabb(u0 - 0.2, u1 + 0.2, L.storey_z(run[0]) - 2.75,
                                                        L.storey_z(run[0]), 0.0, 1.35), kos):
                    run = run[1:]
                if len(run) >= 5 and _occupied(prots, f.name, (u0, u1, L.storey_z(run[0]) - 2.75,
                                                               L.storey_z(run[-1]) + 3.0)):
                    run = []
                if len(run) >= 5:
                    prots.append(Protrusion("fire", f.name, u0, u1, L.storey_z(run[0]) - 2.75,
                                            L.storey_z(run[-1]) + 1.1, 0.0, 1.25, r.randrange(1 << 30),
                                            {"storeys": tuple(run)}))
                    # the windows behind the landings: one a storey becomes a door onto it
                    for w in windows:
                        if w.face == f.name and w.storey in run and u0 - 0.1 < w.uc < u1 + 0.1:
                            w.treat = "plain"
                    made += 1
                    break


def _occupied(prots, face, box_uv):
    u0, u1, z0, z1 = box_uv
    for p in prots:
        if p.face == face and p.u0 < u1 + 0.1 and u0 - 0.1 < p.u1 and p.z0 < z1 and z0 < p.z1:
            return True
    return False


def _balconies(faces, windows, prots, kos, bays_of):
    for f in faces.values():
        if f.kind in ("street", "ground"):
            continue
        st = STYLES[f.mass]
        r = rng("balc_" + f.name)
        bays = bays_of[f.name]
        for b, (a0, a1) in enumerate(bays):
            if r.random() > st.balcony_cols + BALCONY_EXTRA:
                continue
            if any(w.stair and w.face == f.name and a0 < w.uc < a1 for w in windows):
                continue
            first = r.choice((1, 1, 2, 3))
            last = max(f.storeys) - r.choice((0, 0, 1, 2))
            depth = r.choice((0.85, 1.0, 1.15))
            for i in f.storeys:
                if i < first or i > last or r.random() < 0.18:
                    continue
                floor = L.storey_z(i)
                u0, u1 = a0 + 0.12, a1 - 0.12
                if _occupied(prots, f.name, (u0, u1, floor - 0.3, floor + BALCONY_TOP)):
                    continue
                if blocked(_balcony_box(f, u0, u1, floor, depth), kos):
                    continue
                kind = r.choice(("open", "open", "open", "enclosed", "caged"))
                prots.append(Protrusion("balcony", f.name, u0, u1, floor - 0.3, floor + BALCONY_TOP, 0.0, depth,
                                        r.randrange(1 << 30), {"style": kind, "floor": floor}))
                for w in windows:
                    if w.face == f.name and w.storey == i and a0 < w.uc < a1:
                        w.door = True
                        w.z0 = floor + 0.08
                        if w.treat in ("ac_in", "plants", "grille"):
                            w.treat = "plain"


def _small_protrusions(faces, windows, prots, kos):
    for w in windows:
        f = faces[w.face]
        st = STYLES[f.mass]
        r = rng("small_%s_%d_%.2f" % (w.face, w.storey, w.u0))
        if w.door or w.stair:
            continue
        t = r.random()
        if t < st.cage and w.storey <= 7 and f.kind != "setback":
            box = (w.u0 - 0.15, w.u1 + 0.15, w.z0 - 0.15, w.z1 + 0.15)
            if not _occupied(prots, w.face, box) and not blocked(f.aabb(*box, 0.0, 0.62), kos):
                prots.append(Protrusion("cage", w.face, *box, 0.0, 0.6, r.randrange(1 << 30)))
                if w.treat == "grille":
                    w.treat = "plain"
                continue
        t = r.random()
        if t < st.ac and w.treat != "ac_in":
            aw = r.choice((0.75, 0.8, 0.9))
            ah = r.choice((0.5, 0.55, 0.6))
            ad = r.choice((0.42, 0.48))
            if r.random() < 0.6:
                u0 = w.uc - aw / 2 + r.uniform(-0.2, 0.2)
                z1 = w.z0 - 0.12
            else:
                u0 = w.u1 + 0.12 if r.random() < 0.5 else w.u0 - 0.12 - aw
                z1 = w.z0 + 0.3 + ah
            box = (u0, u0 + aw, z1 - ah, z1)
            if (box[2] > w.floor + 0.05 and not _occupied(prots, w.face, box)
                    and not blocked(f.aabb(box[0], box[1], box[2] - 0.4, box[3], 0.0, ad + 0.1), kos)):
                prots.append(Protrusion("ac", w.face, *box, 0.0, ad, r.randrange(1 << 30)))
        if r.random() < st.pole and w.storey >= 2:
            ln = r.uniform(1.2, 1.9)
            box = (w.u0 - 0.3, w.u1 + 0.3, w.z1 - 1.3, w.z1 + 0.2)
            if not _occupied(prots, w.face, box) and not blocked(f.aabb(*box, 0.0, ln + 0.1), kos):
                prots.append(Protrusion("pole", w.face, *box, 0.0, ln, r.randrange(1 << 30)))


def _pipes(faces, windows, prots, kos, bays_of):
    """Downpipes and conduits near bay edges: each from the roof (or the setback's terrace) down
    to 3.1 m, or to the ground in a gap between stalls; a run that would meet a keep-out stops
    above it (the pipe turns into the wall there) when at least 8 m are left."""
    gaps = {s: L.band_gaps(s, 0.6) for s in L.SIDES}
    for f in faces.values():
        if f.kind == "ground":
            continue
        r = rng("pipes_" + f.name)
        bays = bays_of[f.name]
        edges = [bays[0][0]] + [b[1] for b in bays]
        r.shuffle(edges)
        made = 0
        limit = {"alley": 5, "street": 2, "setback": 2}[f.kind]
        for u in edges:
            if made >= limit:
                break
            for du in (0.32, -0.32, 0.45, -0.45, 0.0):
                uu = u + du
                if not f.u0 + 0.3 < uu < f.u1 - 0.3:
                    continue
                if f.kind == "street":
                    z0 = 0.1
                elif f.kind == "setback":
                    z0 = f.z0 + 0.1
                else:
                    x = f.p(uu, 0.0)[0]
                    in_gap = any(a + 0.2 < x < b - 0.2 for a, b in gaps[f.side])
                    z0 = 0.1 if in_gap else STALL_BAND_TOP + 0.05
                z1 = f.z1 + (0.6 if abs(f.z1 - MASS[f.mass].height) < 1e-6 else 0.3)
                rad = r.choice((0.06, 0.075, 0.09, 0.05))
                zlo = max(z0, STALL_BAND_TOP + 0.01)
                hits = [k for _, k in kos if f.aabb(uu - 0.12, uu + 0.12, zlo, z1, 0.0, 0.25).overlaps(k)]
                if hits:
                    z0 = max(k.z1 for k in hits) + 0.15
                    if z1 - z0 < 8.0 or blocked(f.aabb(uu - 0.12, uu + 0.12, z0, z1, 0.0, 0.25), kos):
                        continue
                if _occupied(prots, f.name, (uu - 0.06, uu + 0.06, z0, z1)):
                    continue
                if any(w.face == f.name and w.u0 - 0.15 < uu < w.u1 + 0.15 and w.z1 > z0 for w in windows):
                    continue
                prots.append(Protrusion("pipe", f.name, uu - rad, uu + rad, z0, z1, 0.0, 0.12 + rad,
                                        r.randrange(1 << 30),
                                        {"r": rad, "kind": r.choice(("drain", "drain", "gas", "conduit")),
                                         "elbow": bool(hits)}))
                made += 1
                break


def _ground(faces, opens):
    """The ground storey's openings on the alley faces (behind each stall a shopfront, in each
    gap a door, hatch, shutter or lobby) and on the street faces."""
    for side in L.SIDES:
        stalls = sorted((s for s in L.STALL_SLOTS.values() if s.side == side), key=lambda s: s.x0)
        gaps = L.band_gaps(side, 0.0) + [(L.FORECOURT.x0, L.ALLEY_X1)]
        r = rng("ground_" + side)
        f = faces[side + "_ground"]
        for s in stalls:
            opens.append(Opening("shopfront", f.name, s.x0 + 0.15, s.x1 - 0.15, 0.0, 2.95, 0.5, r.randrange(1 << 30)))
        for a, b in gaps:
            pieces = _split_gap(a, b)
            for a2, b2 in pieces:
                w = b2 - a2
                if w < 0.55:
                    continue
                if w < 0.95:
                    kind = "hatch"
                elif w < 1.6:
                    kind = r.choice(("door", "door", "hatch"))
                else:
                    kind = r.choice(("shutter", "lobby", "shutter", "door"))
                if kind == "door":
                    dw = min(1.0, w - 0.3)
                    c = (a2 + b2) / 2
                    opens.append(Opening("door", f.name, c - dw / 2, c + dw / 2, 0.0, 2.2, 0.18, r.randrange(1 << 30)))
                elif kind == "hatch":
                    hw = min(0.7, w - 0.2)
                    c = (a2 + b2) / 2
                    z0 = r.choice((0.6, 1.0, 1.2))
                    opens.append(Opening("hatch", f.name, c - hw / 2, c + hw / 2, z0, z0 + hw * 0.9, 0.06,
                                         r.randrange(1 << 30)))
                elif kind == "lobby":
                    opens.append(Opening("lobby", f.name, a2 + 0.25, b2 - 0.25, 0.0, 2.6, 0.9, r.randrange(1 << 30)))
                else:
                    opens.append(Opening("shutter", f.name, a2 + 0.2, b2 - 0.2, 0.0, 2.8, 0.08, r.randrange(1 << 30)))
    # the street faces of the masses at x = 0
    for f in faces.values():
        if f.kind != "street":
            continue
        r = rng("street_" + f.name)
        opens.append(Opening("shutter", f.name, 0.6, 4.4, 0.0, 2.9, 0.08, r.randrange(1 << 30)))
        opens.append(Opening("door", f.name, 5.0, 6.0, 0.0, 2.2, 0.18, r.randrange(1 << 30)))
        opens.append(Opening("lobby", f.name, 6.8, 9.8, 0.0, 2.7, 0.9, r.randrange(1 << 30)))
        opens.append(Opening("shutter", f.name, 10.4, 15.2, 0.0, 2.9, 0.08, r.randrange(1 << 30)))


def _split_gap(a, b):
    """A long gap split into pieces of at most 4 m."""
    n = max(1, int(math.ceil((b - a) / 4.0)))
    w = (b - a) / n
    return [(a + w * k, a + w * (k + 1)) for k in range(n)]


def _alley_face_at(faces, side, x):
    for f in faces.values():
        if f.side == side and f.kind == "alley" and f.u0 <= x <= f.u1:
            return f
    return None


def _roofs(roof):
    """Roof items per mass: tanks, a mast or two (the tallest masses carry aircraft lights),
    dishes, a stair hut, vents, condensers, a shack, aerials; setback terraces get a few."""
    for m in L.BUILDING_MASSES:
        r = rng("roof_" + m.name)
        s = L.side_sign(m.side)
        b = m.box
        z = m.height
        y_front = m.face_y + s * (m.setback + 1.2)
        y_back = m.face_y + s * (m.depth - 1.2)

        def ry(t):
            return y_front + (y_back - y_front) * t

        n_tanks = r.choice((1, 2, 2, 3))
        for k in range(n_tanks):
            roof.append(RoofItem("tank", m.name, r.uniform(b.x0 + 2.5, b.x1 - 2.5), ry(r.uniform(0.25, 0.7)), z,
                                 r.uniform(0.9, 1.4), r.randrange(1 << 30),
                                 {"legs": r.uniform(1.2, 2.8), "h": r.uniform(1.6, 2.6),
                                  "mat": r.choice(("tank_wood", "tank_steel", "tank_blue"))}))
        masts = 2 if m.storeys >= 14 else 1
        for k in range(masts):
            roof.append(RoofItem("mast", m.name, r.uniform(b.x0 + 1.5, b.x1 - 1.5), ry(r.uniform(0.05, 0.5)), z,
                                 r.uniform(5.0, 9.0) if m.storeys >= 14 else r.uniform(3.0, 5.0), r.randrange(1 << 30),
                                 {"light": m.storeys >= 13 or k == 0}))
        for k in range(r.randint(2, 4)):
            roof.append(RoofItem("aerial", m.name, r.uniform(b.x0 + 1, b.x1 - 1), ry(r.uniform(0.0, 0.9)), z,
                                 r.uniform(1.5, 3.0), r.randrange(1 << 30)))
        for k in range(r.randint(1, 3)):
            roof.append(RoofItem("dish", m.name, r.uniform(b.x0 + 1, b.x1 - 1), ry(r.uniform(0.0, 0.3)), z,
                                 r.uniform(0.45, 0.9), r.randrange(1 << 30)))
        roof.append(RoofItem("hut", m.name, r.uniform(b.x0 + 3, b.x1 - 3), ry(0.75), z, r.uniform(2.4, 3.2),
                             r.randrange(1 << 30)))
        for k in range(r.randint(3, 6)):
            roof.append(RoofItem(r.choice(("vent", "condenser", "condenser")), m.name, r.uniform(b.x0 + 1, b.x1 - 1),
                                 ry(r.uniform(0.0, 0.95)), z, r.uniform(0.6, 1.1), r.randrange(1 << 30)))
        if r.random() < 0.6:
            roof.append(RoofItem("shack", m.name, r.uniform(b.x0 + 3, b.x1 - 3), ry(r.uniform(0.1, 0.4)), z,
                                 r.uniform(2.2, 3.0), r.randrange(1 << 30)))
        if m.setback:
            zt = m.setback_z
            yt = m.face_y + s * (m.setback * 0.5)
            for k in range(r.randint(3, 5)):
                roof.append(RoofItem(r.choice(("planter", "condenser", "junk", "planter")), m.name,
                                     r.uniform(b.x0 + 0.8, b.x1 - 0.8), yt, zt, 0.45, r.randrange(1 << 30)))


def counts():
    """{kind: count} of windows (lit and dark), protrusions by kind, openings and roof items."""
    p = make()
    out = {"windows": len(p.windows), "lit": sum(w.lit for w in p.windows)}
    for x in p.protrusions:
        out[x.kind] = out.get(x.kind, 0) + 1
    for o in p.openings:
        out["open_" + o.kind] = out.get("open_" + o.kind, 0) + 1
    for i in p.roof:
        out["roof_" + i.kind] = out.get("roof_" + i.kind, 0) + 1
    return out
