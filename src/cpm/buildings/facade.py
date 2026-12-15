"""The faces: walls with their window openings (reveals, sills, panes, room boxes), belt
courses and cornices, the ground storey's shopfronts, doors, hatches, shutters and lobbies, the
masses' end walls, and the brackets the overhead cables start from.

Every object is tagged `cpm_building=<side>`; panes `cpm_glass`; brackets `cpm_prop=bracket`;
door lamps' lights `cpm_module_light=door`, lobby lights `cpm_module_light=window`.
"""
import bpy

from cpm.core import layout as L, palette, scene

from . import plan as P
from . import tex
from .mesh import MB, Frame, clip_segments

LIMIT = 2800
"""Faces an object at most (the budget is 3,000)."""


def frame_of(face):
    """The mesh Frame of a plan Face."""
    return Frame(face.origin, face.U, face.N)


def tag(obj, side, prop=None):
    """Tag a buildings object with its side (and a prop kind)."""
    if obj is None:
        return None
    scene.tag(obj, "cpm_building", side)
    if prop:
        scene.tag(obj, "cpm_prop", prop)
    return obj


class Sink:
    """Collects an MB per (name, material list) and emits it in pieces under LIMIT faces."""

    def __init__(self, ctx, side, mats, name, z_ref=1.5, glass=False):
        self.ctx, self.side, self.mats, self.name = ctx, side, mats, name
        self.z_ref, self.glass = z_ref, glass
        self.mb = MB()
        self.n = 0
        self.objects = []

    def flush(self):
        """Emit what is collected so far as one object."""
        if not len(self.mb):
            return
        o = self.mb.emit(self.ctx, "%s_%02d" % (self.name, self.n), self.mats, z_ref=self.z_ref)
        tag(o, self.side)
        if self.glass:
            scene.tag(o, "cpm_glass")
        self.objects.append(o)
        self.n += 1
        self.mb = MB()

    def room(self, need):
        """Flush first when `need` more faces would pass the limit."""
        if len(self.mb) + need > LIMIT:
            self.flush()
        return self.mb


# ----------------------------------------------------------------------------- pieces


def wall_band(fr, mb, u0, u1, z0, z1, holes, mi, d=0.0):
    """The wall plane u0..u1, z0..z1 as a grid of cells, leaving out the holes (u0, u1, z0, z1)."""
    hs = [h for h in holes if h[0] < u1 and h[1] > u0 and h[2] < z1 and h[3] > z0]
    xs, zs = {u0, u1}, {z0, z1}
    for a, b, c, e in hs:
        xs.update(v for v in (a, b) if u0 < v < u1)
        zs.update(v for v in (c, e) if z0 < v < z1)
    xs, zs = sorted(xs), sorted(zs)
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            xa, xb, za, zb = xs[i], xs[i + 1], zs[j], zs[j + 1]
            if xb - xa < 1e-4 or zb - za < 1e-4:
                continue
            cx, cz = (xa + xb) / 2, (za + zb) / 2
            if any(h[0] < cx < h[1] and h[2] < cz < h[3] for h in hs):
                continue
            fr.rect(mb, xa, xb, za, zb, d, mi)


def reveals(fr, mb, u0, u1, z0, z1, depth, mi, bottom=True):
    """The four sides of an opening from the wall plane back by depth, facing into it."""
    r = -depth
    U, Z = fr.U, fr.Z
    fr.poly(mb, [(u0, z0, 0), (u0, z0, r), (u0, z1, r), (u0, z1, 0)], mi, facing=U)
    fr.poly(mb, [(u1, z0, 0), (u1, z1, 0), (u1, z1, r), (u1, z0, r)], mi, facing=-U)
    if bottom:
        fr.poly(mb, [(u0, z0, 0), (u1, z0, 0), (u1, z0, r), (u0, z0, r)], mi, facing=Z)
    fr.poly(mb, [(u0, z1, 0), (u0, z1, r), (u1, z1, r), (u1, z1, 0)], mi, facing=-Z)


def room_box(fr, mb, w, mi, cell, grow):
    """The room behind a window: a frustum from the opening (at the reveal's depth) to a back
    wall grown by `grow` to each side, floor to 2.85 m; the back wall shows the atlas cell, the
    sides, ceiling and floor the cell's edge texels."""
    cu0, cv0, cu1, cv1 = tex.cell_uv(cell)
    dF, dB = -P.REVEAL, -P.REVEAL - P.ROOM_DEPTH
    bu0, bu1 = w.u0 - grow, w.u1 + grow
    bz0, bz1 = w.floor + 0.01, w.floor + 2.85
    u0, u1, z0, z1 = w.u0, w.u1, w.z0, w.z1

    def U_(u):
        return cu0 + (u - bu0) / (bu1 - bu0) * (cu1 - cu0)

    def V_(z):
        return cv0 + (z - bz0) / (bz1 - bz0) * (cv1 - cv0)

    e = 0.3 / 256.0
    fr.poly(mb, [(bu0, bz0, dB), (bu1, bz0, dB), (bu1, bz1, dB), (bu0, bz1, dB)], mi,
            uv=[(cu0, cv0), (cu1, cv0), (cu1, cv1), (cu0, cv1)], facing=fr.N)
    fr.poly(mb, [(u0, z0, dF), (bu0, bz0, dB), (bu0, bz1, dB), (u0, z1, dF)], mi,
            uv=[(cu0 + e, V_(z0)), (cu0 + e, cv0), (cu0 + e, cv1), (cu0 + e, V_(z1))], facing=fr.U)
    fr.poly(mb, [(u1, z0, dF), (u1, z1, dF), (bu1, bz1, dB), (bu1, bz0, dB)], mi,
            uv=[(cu1 - e, V_(z0)), (cu1 - e, V_(z1)), (cu1 - e, cv1), (cu1 - e, cv0)], facing=-fr.U)
    fr.poly(mb, [(u0, z1, dF), (u1, z1, dF), (bu1, bz1, dB), (bu0, bz1, dB)], mi,
            uv=[(U_(u0), cv1 - e), (U_(u1), cv1 - e), (cu1, cv1 - e), (cu0, cv1 - e)], facing=-fr.Z)
    fr.poly(mb, [(u0, z0, dF), (bu0, bz0, dB), (bu1, bz0, dB), (u1, z0, dF)], mi,
            uv=[(U_(u0), cv0 + e), (cu0, cv0 + e), (cu1, cv0 + e), (U_(u1), cv0 + e)], facing=fr.Z)


FIT = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]


def _grow_for(ws):
    """Per window, how far its room may grow sideways without meeting its neighbours'."""
    out = {}
    by = {}
    for w in ws:
        by.setdefault((w.face, w.storey), []).append(w)
    for row in by.values():
        row.sort(key=lambda w: w.u0)
        for i, w in enumerate(row):
            gl = (w.u0 - row[i - 1].u1) / 2 - 0.05 if i > 0 else 0.45
            gr = (row[i + 1].u0 - w.u1) / 2 - 0.05 if i + 1 < len(row) else 0.45
            out[id(w)] = max(0.05, min(0.45, gl, gr))
    return out


# ----------------------------------------------------------------------------- faces


def build_faces(ctx, S):
    """Every face's walls, windows, rooms, panes, belts and cornices; the ground storeys."""
    p = P.make()
    room_keys = sorted(S["rooms"])
    room_mats = [S["rooms"][k] for k in room_keys]
    room_index = {k: i for i, k in enumerate(room_keys)}
    pane_keys = sorted(tex.PANE_FRAMES)
    pane_mats = [S["pane_" + k] for k in pane_keys]
    grow = _grow_for(p.windows)
    made = []
    for f in p.faces.values():
        if f.kind == "ground":
            continue
        st = P.STYLES[f.mass]
        fr = frame_of(f)
        wall_mat = S["wall_" + st.wall]
        ground_mat = S[st.ground]
        ws = [w for w in p.windows if w.face == f.name]
        ops = [o for o in p.openings if o.face == f.name]
        walls = Sink(ctx, f.side, [wall_mat, S["coping"], ground_mat], f.name + "_wall")
        rooms = Sink(ctx, f.side, room_mats, f.name + "_rooms")
        panes = Sink(ctx, f.side, pane_mats, f.name + "_panes", glass=True)
        extra = Sink(ctx, f.side, [S["grille"], S["plywood"], S["ac_body"], S["ac_grille"], S["pot"], S["foliage"]],
                     f.name + "_sills")
        plain = P.plain_rects(f)
        storeys = [i for i in f.storeys]
        for i in storeys:
            z0, z1 = L.storey_z(i), L.storey_z(i + 1)
            z0 = max(z0, f.z0)
            z1 = min(z1, f.z1)
            if z1 - z0 < 0.05:
                continue
            row = [w for w in ws if w.storey == i]
            holes = [(w.u0, w.u1, w.z0, w.z1) for w in row]
            if i == 0:
                holes += [(o.u0, o.u1, o.z0, o.z1) for o in ops]
            mb = walls.room(40 + 30 * len(holes))
            mi = 2 if i == 0 else 0
            wall_band(fr, mb, f.u0, f.u1, z0, z1, holes, mi)
            for w in row:
                reveals(fr, mb, w.u0, w.u1, w.z0, w.z1, P.REVEAL, 0)
                if not w.door:
                    fr.box(mb, w.u0 - 0.06, w.u1 + 0.06, w.z0 - 0.08, w.z0, -0.04, 0.07, 1)
                key = (w.room, w.variant)
                rmb = rooms.room(5)
                room_box(fr, rmb, w, room_index.get(key, 0), w.cell, grow.get(id(w), 0.3))
                if w.treat == "boarded":
                    emb = extra.room(1)
                    fr.rect(emb, w.u0, w.u1, w.z0, w.z1, P.PANE_D + 0.02, 1, uv=FIT)
                else:
                    pmb = panes.room(1)
                    fr.rect(pmb, w.u0, w.u1, w.z0, w.z1, P.PANE_D, pane_keys.index(w.pane), uv=FIT)
                if w.treat == "grille":
                    emb = extra.room(1)
                    fr.rect(emb, w.u0 - 0.03, w.u1 + 0.03, w.z0 - 0.03, w.z1 + 0.03, 0.06, 0, uv=FIT)
                elif w.treat == "ac_in":
                    emb = extra.room(14)
                    h = min(0.55, (w.z1 - w.z0) * 0.4)
                    aw = min(0.8, w.u1 - w.u0 - 0.1)
                    c = (w.u0 + w.u1) / 2
                    fr.box(emb, c - aw / 2, c + aw / 2, w.z0 + 0.02, w.z0 + h, -0.3, 0.12, 2)
                    fr.rect(emb, c - aw / 2 + 0.05, c + aw / 2 - 0.05, w.z0 + 0.06, w.z0 + h - 0.06, 0.121, 3,
                            uv=FIT)
                elif w.treat == "plants":
                    emb = extra.room(40)
                    r = P.rng("plants_%s_%d_%.2f" % (w.face, w.storey, w.u0))
                    n = r.randint(2, 4)
                    for k in range(n):
                        uc = w.u0 + (w.u1 - w.u0) * (k + 0.5) / n
                        q = fr.p(uc, w.z0, 0.0)
                        mb2 = MB()
                        rr = r.uniform(0.07, 0.11)
                        mb2.prism(q[0], q[1], w.z0, rr, r.uniform(0.12, 0.2), 6, 4, r_top=rr * 1.2)
                        mb2.prism(q[0], q[1], w.z0 + 0.15, rr * 1.4, r.uniform(0.2, 0.45), 5, 5, r_top=rr * 0.5,
                                  rot=r.uniform(0, 1))
                        emb.merge(mb2)
            if i == 0:
                for o in ops:
                    reveals(fr, mb, o.u0, o.u1, o.z0, o.z1, o.depth, 2, bottom=o.z0 > 0.01)
        _belts(fr, walls, f, st, plain, ws)
        for s in (walls, rooms, panes, extra):
            s.flush()
            made += s.objects
    made += _ground_faces(ctx, S, p)
    made += spill_lights(ctx, p)
    made += end_walls(ctx, S)
    made += brackets(ctx, S)
    return made


def _belts(fr, walls, f, st, plain, ws):
    """Belt courses at the storey lines and a cornice at the face's top, clipped round sign
    rectangles."""
    mb = walls.room(400)
    for i in f.storeys:
        if i < 1 or (i % st.belt and i != 1):
            continue
        z = L.storey_z(i)
        if f.kind == "setback" and abs(z - f.z0) < 0.01:
            continue
        blocked = [(a, b) for a, b, c, e in plain if c < z + 0.08 and e > z - 0.12]
        for a, b in clip_segments(f.u0, f.u1, blocked):
            fr.box(mb, a, b, z - 0.12, z + 0.06, 0.0, 0.08, 1)
    top = f.z1
    blocked = [(a, b) for a, b, c, e in plain if c < top and e > top - 0.4]
    for a, b in clip_segments(f.u0, f.u1, blocked):
        fr.box(mb, a, b, top - 0.38, top, 0.0, 0.24, 1)
        fr.box(mb, a, b, top - 0.5, top - 0.38, 0.0, 0.12, 1)


def _fill_mats(S):
    return [S["shop"], S["shutter_a"], S["shutter_b"], S["shutter_c"], S["door_a"], S["door_b"], S["door_c"],
            S["hatch"], S["lobby"], S["coping"], S["lamp"], S["strip"], S["pane_alu"], S["steel"]]


def _fills(ctx, fr, side, ops, S, name):
    """The fills of ground openings: shop insides, shutters with housings, doors with frames,
    steps and lamps, hatches, lobbies with glass doors; and the lamps' lights."""
    mb = MB()
    objs = []
    for o in ops:
        r = P.rng("fill_%s_%.2f" % (o.face, o.u0))
        d = -o.depth
        if o.kind == "shopfront":
            fr.rect(mb, o.u0, o.u1, o.z0, o.z1, d, 0, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
            fr.box(mb, o.u0 - 0.05, o.u1 + 0.05, o.z1 + 0.13, o.z1 + 0.43, 0.0, 0.22, 13)
        elif o.kind == "shutter":
            fr.rect(mb, o.u0, o.u1, o.z0, o.z1, d, 1 + r.randrange(3), uv=FIT)
            fr.box(mb, o.u0 - 0.05, o.u1 + 0.05, o.z1, o.z1 + 0.32, 0.0, 0.2, 13)
        elif o.kind == "door":
            fr.rect(mb, o.u0, o.u1, o.z0, o.z1, d, 4 + r.randrange(3), uv=FIT)
            fr.box(mb, o.u0 - 0.08, o.u1 + 0.08, o.z1, o.z1 + 0.08, 0.0, 0.05, 9)
            fr.box(mb, o.u0 - 0.1, o.u1 + 0.1, 0.0, 0.1, 0.0, 0.28, 9)
            fr.box(mb, (o.u0 + o.u1) / 2 - 0.09, (o.u0 + o.u1) / 2 + 0.09, o.z1 + 0.18, o.z1 + 0.27, 0.0, 0.14, 10)
            objs.append(_lamp(ctx, fr.p((o.u0 + o.u1) / 2, o.z1 + 0.15, 0.3), side, "door", 30.0, "#ffb878",
                              "%s_lamp_%.1f" % (name, o.u0)))
        elif o.kind == "hatch":
            fr.rect(mb, o.u0, o.u1, o.z0, o.z1, d, 7, uv=FIT)
        elif o.kind == "lobby":
            fr.rect(mb, o.u0, o.u1, o.z0, o.z1, d, 8, uv=FIT)
            c = (o.u0 + o.u1) / 2
            fr.rect(mb, c - 0.55, c + 0.55, 0.0, min(2.3, o.z1 - 0.05), -0.12, 12, uv=FIT)
            fr.box(mb, o.u0 - 0.1, o.u1 + 0.1, 0.0, 0.12, 0.0, 0.3, 9)
            fr.box(mb, o.u0 - 0.15, o.u1 + 0.15, o.z1, o.z1 + 0.1, 0.0, 0.5, 9)
            objs.append(_lamp(ctx, fr.p(c, o.z1 - 0.3, -0.4), side, "window", 60.0, "#d8ffe8",
                              "%s_lobby_%.1f" % (name, o.u0), radius=0.3))
    if len(mb):
        o = mb.emit(ctx, name, _fill_mats(S), z_ref=0.0)
        objs.insert(0, tag(o, side))
    return objs


SPILL = {"warm": "#ffc890", "tv": "#a8d0ff", "fluoro": "#e0fff0", "neon": "#ff70d8", "grow": "#d890ff",
         "blinds": "#ffd0a0"}
"""The colour of the light a lit room spills out of its window."""
SPILL_SHARE = 0.4


def spill_lights(ctx, p):
    """Point lights just outside some lit windows (a share of the rooms, every second stairwell
    window), so the light out of a room falls on its reveals, sill and the wall round it."""
    out = []
    for k, w in enumerate(p.windows):
        if not w.lit:
            continue
        r = P.rng("spill_%s_%d_%.2f" % (w.face, w.storey, w.u0))
        if w.stair:
            if w.storey % 2:
                continue
        elif r.random() > SPILL_SHARE:
            continue
        f = p.faces[w.face]
        fr = frame_of(f)
        q = fr.p(w.uc, (w.z0 + w.z1) / 2, 0.3)
        watts = (45.0 if w.stair else 30.0) * r.uniform(0.7, 1.3)
        ob = _lamp(ctx, q, f.side, "window", watts, SPILL[w.room], "spill_%s_%d" % (w.face, k), radius=0.25)
        ob.visible_glossy = False
        out.append(ob)
    return out


def _lamp(ctx, loc, side, what, watts, color, name, radius=0.08):
    li = bpy.data.lights.new(ctx.name(name), "POINT")
    li.energy = watts
    li.color = palette.linear(color)
    li.shadow_soft_size = radius
    ob = bpy.data.objects.new(ctx.name(name), li)
    ob.location = loc
    ctx.link(ob)
    ob.visible_transmission = False
    scene.tag(ob, "cpm_module_light", what)
    return ob


def _ground_faces(ctx, S, p):
    """The two alley sides' ground storeys (x 0 .. 96, z 0 .. 4.5) with their openings and
    fills, transom strips over the stalls that carry no wall sign, and the street faces' fills."""
    made = []
    for side in L.SIDES:
        f = p.faces[side + "_ground"]
        fr = frame_of(f)
        ops = [o for o in p.openings if o.face == f.name]
        mats = [S["ground_a"], S["coping"], S["ground_b"]]
        sink = Sink(ctx, side, mats, f.name + "_wall", z_ref=0.0)
        # each mass's stretch of the ground storey wears its style's ground band
        for m in L.masses_of(side):
            mi = 0 if P.STYLES[m.name].ground == "ground_a" else 2
            holes = [(o.u0, o.u1, o.z0, o.z1) for o in ops]
            strips = _strips(side, m)
            holes += strips
            mb = sink.room(60 + 30 * len(holes))
            wall_band(fr, mb, m.x0, m.x1, 0.0, P.GROUND_TOP, holes, mi)
            for o in ops:
                if m.x0 - 0.01 <= (o.u0 + o.u1) / 2 < m.x1:
                    reveals(fr, mb, o.u0, o.u1, o.z0, o.z1, o.depth, mi, bottom=o.z0 > 0.01)
            for a, b, c, e in strips:
                reveals(fr, mb, a, b, c, e, 0.12, 1)
        sink.flush()
        made += sink.objects
        made += _fills(ctx, fr, side, ops, S, f.name + "_fills")
        smb = MB()
        for m in L.masses_of(side):
            for a, b, c, e in _strips(side, m):
                fr.rect(smb, a, b, c, e, -0.12, 0, uv=FIT)
        if len(smb):
            made.append(tag(smb.emit(ctx, f.name + "_transoms", [S["strip"]], z_ref=0.0), side))
    for f in p.faces.values():
        if f.kind == "street":
            ops = [o for o in p.openings if o.face == f.name]
            made += _fills(ctx, frame_of(f), f.side, ops, S, f.name + "_fills")
    return made


def _strips(side, m):
    """Lit transom strips (u0, u1, z0, z1) over the stalls of a mass that have no wall sign."""
    signed = [s for s in L.SIGN_SLOTS.values() if s.mount == "wall" and s.center[2] < 5
              and (s.center[1] < 0) == (side == "south")]
    out = []
    for s in L.STALL_SLOTS.values():
        if s.side != side or not (m.x0 <= s.cx < m.x1):
            continue
        if any(abs(g.center[0] - s.cx) < s.width / 2 + g.size[0] / 2 for g in signed):
            continue
        w = min(2.0, s.width * 0.6)
        a, b = s.cx - w / 2, s.cx + w / 2
        if a > m.x0 + 0.2 and b < m.x1 - 0.2:
            out.append((a, b, 3.45, 3.9))
    return out


def end_walls(ctx, S):
    """The masses' end walls (x0 and x1, where no street face is) from the face back to the
    mass's depth, with the setback's step; the setback terraces' slabs."""
    out = []
    for m in L.BUILDING_MASSES:
        s = L.side_sign(m.side)
        fy = m.face_y
        mb = MB()
        yb = fy + s * m.depth
        ys = fy + s * m.setback
        for x, nx in ((m.x0, -1.0), (m.x1, 1.0)):
            if x == L.ALLEY_X0 and m.street_face:
                continue
            fr = Frame((x, fy, 0.0), (0.0, s, 0.0), (nx, 0.0, 0.0))
            fr.rect(mb, 0.0, m.depth, 0.0, m.setback_z, 0.0, 0)
            if m.setback_storeys:
                fr.rect(mb, m.setback, m.depth, m.setback_z, m.height, 0.0, 0)
        if m.setback_storeys:
            # the terrace in front of the setback storeys
            y0, y1 = sorted((fy, ys))
            mb.box(m.x0, m.x1, y0, y1, m.setback_z - 0.15, m.setback_z, 1, skip=("bottom",))
        o = mb.emit(ctx, m.name + "_ends", [S["party"], S["roof"]])
        out.append(tag(o, m.side))
    return out


def brackets(ctx, S):
    """A steel bracket and insulator on the wall where each overhead cable starts."""
    mb = {"south": MB(), "north": MB()}
    for c in L.CABLE_SPANS.values():
        for pt in (c.p0, c.p1):
            side = "south" if pt[1] < 0 else "north"
            s = L.side_sign(side)
            x, y, z = pt
            m = mb[side]
            m.box(x - 0.05, x + 0.05, y, y - s * 0.32, z - 0.03, z + 0.03, 0)
            m.box(x - 0.12, x + 0.12, y, y - s * 0.02, z - 0.2, z + 0.12, 0)
            m.prism(x, y - s * 0.3, z - 0.1, 0.035, 0.1, 6, 1)
    out = []
    for side, m in mb.items():
        o = m.emit(ctx, side + "_cable_brackets", [S["steel"], S["plastic_w"]])
        out.append(tag(o, side, "bracket"))
    return out


