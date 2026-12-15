"""Props the people hold or set down: bowls, chopsticks, cups, cans, phones with a lit
screen, umbrellas, ladles, spatulas, tongs, fans, steamer lids, fry baskets, pitchers,
soldering irons, bags, squeeze bottles. Each kind is one shared mesh built with its grip at
the origin and its length along +Z; each object is tagged `cpm_prop=<kind>`.
"""
import math

from mathutils import Matrix, Vector

from cpm.core import scene as cscene
from . import looks
from .mesh import MeshData, box_vf, fit_uv_slot, lathe, object_with, segment, shared_mesh


def _bowl():
    md = MeshData()
    md.add(lathe([(0.0, 0.035, 0.035), (0.02, 0.06, 0.06), (0.055, 0.075, 0.075)], 8, 0.5, top=False), 0)
    md.add(lathe([(0.045, 0.066, 0.066), (0.046, 0.066, 0.066)], 8, 0.5, bottom=False), 1)
    return md


def _sticks():
    md = MeshData()
    for dx in (-0.006, 0.006):
        md.add(segment((dx, 0, -0.04), (dx * 0.4, 0, 0.2), [0.0045, 0.0025], 4), 0)
    return md


def _cup():
    return MeshData().add(lathe([(0.0, 0.03, 0.03), (0.1, 0.037, 0.037)], 6, 0.5, top=False), 0).add(
        lathe([(0.088, 0.035, 0.035), (0.089, 0.035, 0.035)], 6, 0.5, bottom=False), 1)


def _can():
    return MeshData().add(lathe([(0.0, 0.03, 0.03), (0.11, 0.03, 0.03), (0.12, 0.024, 0.024)], 6, 0.5), 0)


def _phone():
    md = MeshData()
    md.add(box_vf(-0.035, 0.035, -0.004, 0.004, -0.02, 0.13), 0)
    md.add(box_vf(-0.031, 0.031, -0.0055, -0.004, -0.012, 0.122), 1)
    return md


def _umbrella(r=0.48):
    md = MeshData()
    md.add(segment((0, 0, -0.05), (0, 0, 0.8), [0.009, 0.008], 4), 0)
    n = 8
    verts = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), 0.6) for k in range(n)]
    verts.append((0.0, 0.0, 0.78))
    faces = [(k, (k + 1) % n, n) for k in range(n)]
    md.add((verts, faces), 1)
    rim = [(v[0] * 1.0, v[1] * 1.0, v[2]) for v in verts[:n]]
    for k in range(n):
        md.add(segment(rim[k], rim[(k + 1) % n], [0.008, 0.008], 4, front=(0, 0, 1)), 2)
    for k in range(0, n, 2):
        md.add(segment(verts[n], rim[k], [0.005, 0.005], 3, front=(0, 0, 1)), 0)
    md.add(segment((0, 0, -0.05), (0.0, 0.035, -0.11), [0.011, 0.011], 4), 0)
    return md


def _ladle():
    md = MeshData()
    md.add(segment((0, 0, -0.06), (0, 0, 0.36), [0.007, 0.006], 4), 0)
    md.add(lathe([(0.0, 0.02, 0.02), (0.025, 0.04, 0.04)], 6, 0.5, top=False), 0,
           xform=Matrix.Translation((0.0, 0.0, 0.36)) @ Matrix.Rotation(math.pi, 4, "X"))
    return md


def _spatula():
    md = MeshData()
    md.add(segment((0, 0, -0.05), (0, 0, 0.2), [0.01, 0.008], 4), 1)
    md.add(box_vf(-0.045, 0.045, -0.003, 0.003, 0.2, 0.31, top=(1.1, 1.0)), 0)
    return md


def _tongs():
    md = MeshData()
    for dx in (-0.012, 0.012):
        md.add(segment((dx * 0.4, 0, -0.03), (dx, 0, 0.27), [0.006, 0.005], 4), 0)
    return md


def _fan():
    md = MeshData()
    md.add(segment((0, 0, -0.05), (0, 0, 0.08), [0.007, 0.007], 4), 1)
    pts = [(0.0, 0.0, 0.06)] + [(0.13 * math.sin(a), 0.0, 0.06 + 0.13 * math.cos(a))
                                for a in [math.radians(x) for x in (-55, -28, 0, 28, 55)]]
    md.add((pts + [(x, 0.004, z) for x, _, z in pts],
            [(0, 1, 2, 3, 4, 5)[::-1], (6, 7, 8, 9, 10, 11)] + [(i, i + 1, i + 7, i + 6) for i in range(5)]), 0)
    return md


def _lid():
    return MeshData().add(lathe([(-0.02, 0.15, 0.15), (0.02, 0.15, 0.15), (0.05, 0.11, 0.11), (0.06, 0.02, 0.02)],
                                8, 0.5), 0)


def _basket():
    md = MeshData()
    md.add(segment((0, 0, 0.0), (0, -0.25, -0.06), [0.01, 0.01], 4), 1)
    md.add(box_vf(-0.08, 0.08, -0.42, -0.25, -0.16, -0.04, top=(1.0, 1.0)), 0)
    return md


def _pitcher():
    md = MeshData()
    md.add(lathe([(-0.06, 0.045, 0.045), (0.06, 0.05, 0.05), (0.11, 0.04, 0.04)], 6, 0.5, top=False), 0)
    md.add(segment((0.0, -0.045, 0.07), (0.0, -0.1, 0.12), [0.012, 0.007], 4), 0)
    return md


def _iron():
    md = MeshData()
    md.add(segment((0, 0, -0.06), (0, 0, 0.1), [0.012, 0.011], 6), 0)
    md.add(segment((0, 0, 0.1), (0, 0, 0.16), [0.004, 0.002], 4), 1)
    return md


def _bag():
    md = MeshData()
    md.add(box_vf(-0.13, 0.13, -0.05, 0.05, -0.34, -0.06), 0)
    md.add(segment((-0.05, 0, -0.06), (0.0, 0, 0.0), [0.006, 0.006], 4), 0)
    md.add(segment((0.0, 0, 0.0), (0.05, 0, -0.06), [0.006, 0.006], 4), 0)
    return md


def _bottle():
    return MeshData().add(lathe([(-0.05, 0.028, 0.028), (0.08, 0.028, 0.028), (0.11, 0.012, 0.012)], 6, 0.5), 0).add(
        segment((0, 0, 0.11), (0, 0, 0.15), [0.005, 0.003], 4), 1)


MAKERS = {"bowl": (_bowl, 2), "chopsticks": (_sticks, 1), "cup": (_cup, 2), "can": (_can, 1), "phone": (_phone, 2),
          "umbrella": (_umbrella, 3), "ladle": (_ladle, 1), "spatula": (_spatula, 2), "tongs": (_tongs, 1),
          "fan": (_fan, 2), "lid": (_lid, 1), "basket": (_basket, 2), "pitcher": (_pitcher, 1),
          "soldering_iron": (_iron, 2), "bag": (_bag, 1), "bottle": (_bottle, 2)}
"""Prop kind to (mesh maker, material slots)."""


def default_mats(kind, rng):
    """The materials a prop kind wears (some vary by rng)."""
    steel = looks.plain("#9aa3ad", 0.3, 0.6, tag="metal")
    dark = looks.plain("#2a2a30", 0.5, tag="plastic")
    wood = looks.plain("bamboo", 0.7, tag="wood")
    if kind == "bowl":
        return [looks.plain(rng.choice(("#e8e4dc", "#c83a2a", "#2a4a6a", "#e8e4dc")), 0.35, tag="ceramic"),
                looks.plain(rng.choice(("broth", "noodle", "rice", "chili")), 0.2, tag="food")]
    if kind == "chopsticks":
        return [wood]
    if kind == "cup":
        return [looks.plain(rng.choice(("#e8e4dc", "#c8b890", "#2a2a30")), 0.4, tag="ceramic"),
                looks.plain(rng.choice(("#3a1e10", "#8a5a2a", "#c89a5a")), 0.15, tag="drink")]
    if kind == "can":
        return [looks.plain(rng.choice(("#c83a2a", "#2a8aa0", "#e8c83a", "#3aa05a", "#d63a9a")), 0.3, 0.5, tag="can")]
    if kind == "phone":
        return [dark, looks.screen(rng.choice(looks.GLOWS), 2.0, rng.randrange(4))]
    if kind == "umbrella":
        style = rng.choice(("clear", "clear", "dark", "colour"))
        if style == "clear":
            canopy = looks.clear_plastic()
        elif style == "dark":
            canopy = looks.cloth("#1c1c22", "rain")
        else:
            canopy = looks.cloth(rng.choice(("#8a1f2a", "#2a4a6e", "#c9a227")), "rain")
        rim = looks.glow(rng.choice(looks.GLOWS), 3.0) if style == "clear" or rng.random() < 0.4 else canopy
        return [dark, canopy, rim]
    if kind in ("ladle", "tongs", "pitcher"):
        return [steel]
    if kind == "spatula":
        return [steel, dark]
    if kind == "fan":
        return [looks.plain("#c8a060", 0.8, tag="paper"), wood]
    if kind == "lid":
        return [wood]
    if kind == "basket":
        return [steel, dark]
    if kind == "soldering_iron":
        return [dark, looks.glow("neon_orange", 6.0)]
    if kind == "bag":
        return [looks.plain(rng.choice(("#e8e4dc", "#2a2a30", "#8a5a3a", "#c83a2a")), 0.8, tag="bag")]
    if kind == "bottle":
        return [looks.plain(rng.choice(("#c83a2a", "#e8c83a")), 0.3, tag="bottle"), dark]
    return [dark]


def mesh_of(ctx, kind):
    make, n = MAKERS[kind]
    me = shared_mesh(ctx, "prop." + kind, make, [looks.placeholder()] * n)
    if kind == "phone" and not me.get("cpm_fit"):
        fit_uv_slot(me, 1, axes=(0, 2))
        me["cpm_fit"] = True
    return me


def aim(direction, up=(0.0, 0.0, 1.0)):
    """A 3x3 rotation whose +Z is `direction` and whose +Y leans toward `up` x Z's normal."""
    z = Vector(direction).normalized()
    u = Vector(up)
    x = u.cross(z)
    if x.length < 1e-6:
        x = z.orthogonal()
    x.normalize()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed()


def attach(p, kind, M_root, parent=None, rng=None, mats=None, name=None):
    """A prop of kind at root-frame matrix M_root (4x4), parented to part `parent` (a key, or
    the root), tagged `cpm_prop=<kind>`. Returns the object."""
    me = mesh_of(p.ctx, kind)
    mats = mats or default_mats(kind, rng or p.ctx.child_rng(p.key + kind))
    P = p.world(parent) if parent is not None else Matrix.Identity(4)
    loc, q, _ = (P.inverted() @ M_root).decompose()
    pobj = p.objs[parent] if parent is not None else p.root
    obj = object_with(p.ctx, "%s.%s" % (p.key, name or kind), me, mats, pobj, tuple(loc), tuple(q.to_euler("XYZ")))
    cscene.tag(obj, "cpm_prop", kind)
    p.objs[name or kind] = obj
    return obj


def in_hand(p, side, kind, direction, up=(0.0, 0.0, 1.0), offset=(0.0, 0.0, 0.0), rng=None, mats=None, name=None):
    """A prop gripped in a hand (side +1 left, -1 right): its origin at the hand's centre plus
    offset (root frame), its +Z along direction (root frame); it moves with the forearm."""
    c = p.hand_point(side, 0.55) + Vector(offset)
    M = Matrix.Translation(c) @ aim(direction, up).to_4x4()
    return attach(p, kind, M, parent="fore_" + ("l" if side > 0 else "r"), rng=rng, mats=mats, name=name)


def set_down(p, kind, loc, yaw_deg=0.0, rng=None, mats=None, name=None):
    """A prop standing upright at loc (root frame), turned yaw_deg about Z, under the root."""
    M = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
    return attach(p, kind, M, None, rng=rng, mats=mats, name=name)
