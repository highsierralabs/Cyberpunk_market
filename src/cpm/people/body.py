"""The body kit: builds (proportions), the shared part meshes, a person's chain of parts
under one root empty, a two-bone solver for arms and legs, and periodic motion writers.

Frames. A person is built in its root's frame: origin at the anchor's floor point, facing -Y,
+X the person's left, Z up; the root turns to the anchor's heading with
`layout.yaw(heading, -90)`. Parts and their pivots:

- `lower`: the pelvis and both legs, baked into one mesh in the root's frame for its leg pose
  (standing, weight on one leg, wide, mid-step, seated on a bar stool or a low stool). Static.
- `torso`: chest, neck (and apron, coat skirt, jacket front or light-up trim), pivot at the
  waist; under the root.
- `head`: head, hair, headwear, glowing accent, pivot at the neck's top; under the torso.
- `upper_l`/`upper_r`: upper arms, pivot at the shoulder, hanging along local -Z; under the
  torso. `fore_l`/`fore_r`: forearm and hand, pivot at the elbow; an elbow bends with a
  negative X rotation (the forearm swings toward the upper arm's local -Y).

Meshes are shared between people of one build (`mesh.shared_mesh`); each object links its own
materials to its slots, so one mesh wears many outfits. No armature and no driver: motion is
keyframes with the Cycles modifier through `core.anim`.
"""
import math

import bpy
from mathutils import Euler, Matrix, Vector

from cpm.core import anim, layout, scene as cscene
from .mesh import MeshData, box_vf, lathe, matrix, object_with, octa_vf, segment, shared_mesh

ANKLE = 0.08
"""The ankle joint above the sole's underside."""
KNEE_LIMIT = -0.33
"""A seated person's knee joints stay behind this y (root frame): the bar's front is 0.4 m
ahead of a stool's centre and a knee is about 0.05 m thick."""


class Build:
    """Body proportions. s scales lengths (1.0 is about 1.76 m tall), w widths."""

    def __init__(self, key, s=1.0, w=1.0, belly=0.0, shoulders=1.0, hips=1.0, head=1.0):
        self.key = key
        self.s, self.w, self.belly = s, w, belly
        self.thigh, self.shin = 0.44 * s, 0.42 * s
        self.hip_x = 0.085 * w * hips
        self.waist = 0.10 * s
        self.torso_h = 0.44 * s
        self.sh_w = 0.185 * w * shoulders
        self.chest_d = 0.11 * w
        self.waist_w = 0.14 * w * (1 + belly)
        self.hip_w = 0.16 * w * hips
        self.hip_d = 0.105 * w
        self.neck = 0.065 * s
        self.head_k = head * (0.96 + 0.04 * s)
        self.upper, self.fore, self.hand = 0.29 * s, 0.25 * s, 0.09 * s
        self.limb = w ** 0.5

    @property
    def stand_hip_z(self):
        return ANKLE + self.thigh + self.shin - 0.015

    def shoulder(self, side):
        """The shoulder joint in the torso's frame; side +1 left, -1 right."""
        return Vector((side * (self.sh_w - 0.03), 0.0, self.torso_h * 0.86))

    @property
    def head_pivot(self):
        return Vector((0.0, 0.0, self.torso_h + self.neck * 0.6))

    @property
    def height(self):
        return self.stand_hip_z + self.waist + self.torso_h + self.neck * 0.6 + 0.236 * self.head_k


BUILDS = {b.key: b for b in (
    Build("avg", 1.0, 1.0),
    Build("slight", 0.94, 0.9, shoulders=0.92, hips=1.08),
    Build("tall", 1.06, 0.95),
    Build("heavy", 1.0, 1.16, belly=0.28, hips=1.05),
    Build("short", 0.9, 0.88, shoulders=0.9, hips=1.05, head=1.03),
    Build("broad", 1.08, 1.2, shoulders=1.14),
    Build("solid", 0.97, 1.06, belly=0.1),
)}
"""The crowd's builds; people are dealt one from a deck (bouncer: broad)."""


# ----------------------------------------------------------------------------- solver


def two_bone(S, T, L1, L2, pole):
    """Joint positions of a two-bone limb from S reaching for T: (E, T') with E the middle
    joint offset toward `pole` (a direction) and T' the reached point (T, or as near as the
    limb allows)."""
    S, T, pole = Vector(S), Vector(T), Vector(pole)
    a = T - S
    d = min(max(a.length, abs(L1 - L2) + 1e-4), L1 + L2 - 1e-4)
    a = a.normalized() if a.length > 1e-9 else Vector((0.0, 0.0, -1.0))
    c1 = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)
    a1 = math.acos(max(-1.0, min(1.0, c1)))
    q = pole - a * pole.dot(a)
    if q.length < 1e-6:
        q = a.orthogonal()
    q.normalize()
    u = a * math.cos(a1) + q * math.sin(a1)
    E = S + u * L1
    return E, S + a * d


def arm_rotation(S, E, T):
    """(upper arm rotation Matrix in the parent's frame, elbow bend >= 0) that puts the upper
    arm's local -Z along S->E and bends the forearm (local -Y side) toward T."""
    u = (E - S).normalized()
    f = T - E
    w = f - u * f.dot(u)
    if w.length < 1e-6:
        w = u.orthogonal()
    w.normalize()
    cosb = max(-1.0, min(1.0, u.dot(f.normalized()))) if f.length > 1e-9 else 1.0
    bend = math.acos(cosb)
    Z = -u
    Y = -w
    X = Y.cross(Z)
    return Matrix((X, Y, Z)).transposed(), bend


# ----------------------------------------------------------------------------- part meshes


def torso_md(b, kind):
    """The torso in its own frame (pivot at the waist): slot 0 top, 1 skin, 2 accent."""
    w, d, ww, h, bl = b.sh_w, b.chest_d, b.waist_w, b.torso_h, b.belly
    md = MeshData()
    rings = [(-0.03, ww * 0.98, d * 0.9), (h * 0.3, ww * 1.02, d * (0.95 + bl), 0.0, -0.006 - bl * 0.05),
             (h * 0.62, w * 0.93, d, 0.0, -0.01), (h * 0.86, w, d * 0.9), (h, w * 0.55, d * 0.66, 0.0, 0.008)]
    md.add(lathe(rings, 8, 0.5), 0)
    md.add(lathe([(h - 0.02, 0.048 * b.w, 0.046 * b.w), (h + b.neck * 0.75, 0.042 * b.w, 0.044 * b.w)], 6, 0.5,
                 bottom=False), 1)
    front = lambda c, n: n.y < -0.55  # noqa: E731
    if kind == "apron":
        md.add(lathe([(-0.02, ww * 1.06, d * (0.98 + bl), 0.0, -0.004), (h * 0.3, ww * 1.08, d * (1.02 + bl), 0.0, -0.01 - bl * 0.05),
                      (h * 0.66, w * 0.96, d * 1.07, 0.0, -0.012)], 8, 0.5, bottom=False, top=False, keep=front), 2)
        md.add(lathe([(-b.waist - b.thigh * 0.85, b.hip_w * 1.15, b.hip_d * 1.25, 0.0, -0.03),
                      (-b.waist - 0.02, b.hip_w * 1.08, b.hip_d * 1.12, 0.0, -0.006),
                      (-0.02, ww * 1.06, d * (0.98 + bl), 0.0, -0.004)], 8, 0.5, bottom=False, top=False,
                     keep=lambda c, n: n.y < -0.3), 2)
    elif kind == "coat":
        md.add(lathe([(-b.waist - b.thigh * 0.8, b.hip_w * 1.3, b.hip_d * 1.45, 0.0, 0.01),
                      (-b.waist - 0.03, b.hip_w * 1.1, b.hip_d * 1.15),
                      (0.0, ww * 1.05, d * (0.96 + bl))], 8, 0.5, bottom=False, top=False), 0)
        md.add(box_vf(-0.012, 0.012, -d * 1.02 - 0.012, -d * 0.9, -0.02, h * 0.8), 2)
    elif kind == "jacket":
        md.add(lathe([(-0.02, 0.05, d * (0.96 + bl), 0.0, -0.006), (h * 0.62, 0.06, d * 1.04, 0.0, -0.012),
                      (h * 0.9, 0.05, d * 0.92, 0.0, -0.004)], 6, 0.5, bottom=False, top=False,
                     keep=lambda c, n: n.y < -0.85), 2)
        md.add(lathe([(h * 0.9, w * 0.62, d * 0.75, 0.0, 0.006), (h + 0.035, w * 0.5, d * 0.62, 0.0, 0.01)], 8, 0.5,
                     bottom=False, top=False), 0)
    elif kind == "trim":
        for sx in (1, -1):
            md.add(box_vf(sx * w * 0.42 - 0.01, sx * w * 0.42 + 0.01, -d * 1.03, -d * 0.85, h * 0.05, h * 0.82,
                          top=(1.0, 1.0)), 2)
        md.add(box_vf(-w * 0.9, w * 0.9, -d * 0.6, d * 0.6, h * 0.86, h * 0.88, top=(1.0, 1.0)), 2)
    return md


QUEUE_TURN = 0.7
"""How far (0..1) a queue member turns from the anchor's heading toward the club's door (T11)."""

HEADING_OVERRIDES = {"group_g5_1": 75.0, "group_g5_2": -45.0}
"""Anchors turned from the layout's heading (T11): two of the `groups` still's group turned
toward the alley's club end mid-conversation, three-quarter to the camera, where they stood
with their backs to it."""


def heading_of(a):
    """The heading (degrees) a person's root turns to: the anchor's, except a queue member,
    turned QUEUE_TURN of the way toward the club's door (it read as facing the shutter beside
    the queue), and the HEADING_OVERRIDES (T11)."""
    if a.name in HEADING_OVERRIDES:
        return HEADING_OVERRIDES[a.name]
    if a.role == "queue":
        door = layout.CLUB_END.entrance.center
        to_door = layout.heading_to((a.x, a.y), door)
        return a.heading + QUEUE_TURN * (((to_door - a.heading) + 180.0) % 360.0 - 180.0)
    return a.heading

HAIR_STYLES = ("short", "buzz", "long", "bun", "ponytail", "mohawk", "bald")
HEADWEAR = ("", "cook_cap", "cap", "bandana", "beanie", "hood")
ACCENTS = ("", "visor", "earpiece", "loupe")


def head_md(b, hair, wear, accent):
    """The head in its own frame (pivot at the neck's top): slot 0 skin, 1 hair, 2 headwear,
    3 glowing accent. Faceless by design: a faceted skull, an ear block each side."""
    k = b.head_k
    md = MeshData()
    md.add(lathe([(-0.004 * k, 0.04 * k, 0.045 * k, 0.0, -0.025 * k), (0.04 * k, 0.074 * k, 0.083 * k, 0.0, -0.012 * k),
                  (0.1 * k, 0.089 * k, 0.1 * k), (0.17 * k, 0.087 * k, 0.098 * k, 0.0, 0.006 * k),
                  (0.215 * k, 0.065 * k, 0.075 * k, 0.0, 0.012 * k), (0.236 * k, 0.03 * k, 0.034 * k, 0.0, 0.012 * k)],
               8, 0.5), 0)
    if wear != "hood":
        for sx in (1, -1):
            md.add(box_vf(-0.01, 0.01, -0.02, 0.016, 0.08 * k, 0.13 * k, top=(0.8, 0.8)), 0,
                   xform=Matrix.Translation((sx * 0.09 * k, 0.012 * k, 0.0)))
    cap = [(0.085 * k, 0.097 * k, 0.1 * k, 0.0, 0.024 * k), (0.165 * k, 0.099 * k, 0.111 * k, 0.0, 0.004 * k),
           (0.222 * k, 0.077 * k, 0.087 * k, 0.0, 0.01 * k), (0.25 * k, 0.04 * k, 0.044 * k, 0.0, 0.012 * k)]
    covered = wear in ("cook_cap", "beanie", "hood", "cap")
    if hair == "buzz":
        md.add(lathe([(0.12 * k, 0.092 * k, 0.102 * k, 0.0, 0.012 * k), (0.2 * k, 0.078 * k, 0.088 * k, 0.0, 0.012 * k),
                      (0.243 * k, 0.034 * k, 0.038 * k, 0.0, 0.012 * k)], 8, 0.5, bottom=False), 1)
    elif hair == "mohawk" and not covered:
        md.add(lathe([(0.14 * k, 0.088 * k, 0.098 * k, 0.0, 0.01 * k), (0.21 * k, 0.07 * k, 0.08 * k, 0.0, 0.012 * k),
                      (0.24 * k, 0.034 * k, 0.038 * k, 0.0, 0.012 * k)], 8, 0.5, bottom=False), 1)
        md.add(box_vf(-0.018, 0.018, -0.07 * k, 0.1 * k, 0.2 * k, 0.33 * k, top=(0.6, 0.8), shift=(0.0, 0.01)), 1)
    elif hair != "bald":
        md.add(lathe(cap, 8, 0.5, bottom=False), 1)
        if hair == "long":
            md.add(lathe([(-0.12 * k, 0.07 * k, 0.05 * k, 0.0, 0.06 * k), (0.02 * k, 0.1 * k, 0.08 * k, 0.0, 0.05 * k),
                          (0.14 * k, 0.104 * k, 0.1 * k, 0.0, 0.03 * k)], 8, 0.5, bottom=True, top=False,
                         keep=lambda c, n: c.y > 0.0 or n.z < -0.5), 1)
        elif hair == "bun":
            md.add(lathe([(0.0, 0.03, 0.03), (0.03, 0.048, 0.048), (0.07, 0.042, 0.042), (0.085, 0.02, 0.02)], 6, 0.5), 1,
                   xform=Matrix.Translation((0.0, 0.08 * k, 0.21 * k)) @ Matrix.Rotation(math.radians(-55), 4, "X"))
        elif hair == "ponytail":
            md.add(lathe([(-0.17, 0.012, 0.014), (-0.08, 0.03, 0.03), (0.0, 0.025, 0.025)], 6, 0.5), 1,
                   xform=Matrix.Translation((0.0, 0.11 * k, 0.16 * k)) @ Matrix.Rotation(math.radians(18), 4, "X"))
    if wear == "cook_cap":
        md.add(lathe([(0.16 * k, 0.1 * k, 0.108 * k, 0.0, 0.006 * k), (0.25 * k, 0.098 * k, 0.106 * k, 0.0, 0.01 * k),
                      (0.29 * k, 0.094 * k, 0.1 * k, 0.0, 0.012 * k)], 8, 0.5, bottom=False), 2)
    elif wear == "cap":
        md.add(lathe([(0.15 * k, 0.1 * k, 0.11 * k, 0.0, 0.004 * k), (0.23 * k, 0.082 * k, 0.092 * k, 0.0, 0.01 * k),
                      (0.262 * k, 0.04 * k, 0.045 * k, 0.0, 0.012 * k)], 8, 0.5, bottom=False), 2)
        md.add(box_vf(-0.075 * k, 0.075 * k, -0.19 * k, -0.07 * k, 0.15 * k, 0.163 * k, top=(0.85, 1.0)), 2)
    elif wear == "bandana":
        md.add(lathe([(0.15 * k, 0.096 * k, 0.106 * k, 0.0, 0.002 * k), (0.19 * k, 0.094 * k, 0.104 * k, 0.0, 0.006 * k)],
                     8, 0.5, bottom=False, top=False), 2)
    elif wear == "beanie":
        # T11: snugger and higher on the skull (it came down to 0.13 and read as swallowing the head)
        md.add(lathe([(0.155 * k, 0.096 * k, 0.106 * k, 0.0, 0.006 * k), (0.222 * k, 0.085 * k, 0.095 * k, 0.0, 0.01 * k),
                      (0.266 * k, 0.048 * k, 0.053 * k, 0.0, 0.014 * k)], 8, 0.5, bottom=False), 2)
    elif wear == "hood":
        md.add(lathe([(-0.06 * k, 0.12 * k, 0.12 * k, 0.0, 0.03 * k), (0.06 * k, 0.112 * k, 0.122 * k, 0.0, 0.005 * k),
                      (0.18 * k, 0.106 * k, 0.118 * k, 0.0, 0.0), (0.26 * k, 0.07 * k, 0.08 * k, 0.0, 0.01 * k),
                      (0.285 * k, 0.03 * k, 0.034 * k, 0.0, 0.012 * k)], 8, 0.5, bottom=False,
                     keep=lambda c, n: not (n.y < -0.55 and c.z < 0.22 * k)), 2)
    if accent == "visor":
        md.add(lathe([(0.105 * k, 0.094 * k, 0.106 * k, 0.0, -0.004 * k), (0.145 * k, 0.093 * k, 0.105 * k, 0.0, -0.002 * k)],
                     8, 0.5, bottom=False, top=False, keep=lambda c, n: n.y < 0.2), 3)
    elif accent == "earpiece":
        md.add(octa_vf((-0.1 * k, 0.01 * k, 0.11 * k), 0.016), 3)
    elif accent == "loupe":
        md.add(box_vf(-0.05 * k, -0.01 * k, -0.13 * k, -0.095 * k, 0.11 * k, 0.15 * k, top=(0.8, 0.8)), 3)
        md.add(lathe([(0.17 * k, 0.096 * k, 0.106 * k), (0.19 * k, 0.095 * k, 0.105 * k)], 8, 0.5,
                     bottom=False, top=False), 2)
    return md


def upper_md(b):
    """An upper arm along local -Z from the shoulder: slot 0 sleeve."""
    t = b.limb
    return MeshData().add(segment((0, 0, 0.035), (0, 0, -b.upper - 0.01), [0.05 * t, 0.046 * t, 0.039 * t], 6), 0)


def fore_md(b):
    """A forearm along local -Z from the elbow and its mitten hand: slot 0 cuff, 1 skin."""
    t = b.limb
    md = MeshData()
    md.add(segment((0, 0, 0.025), (0, 0, -b.fore), [0.037 * t, 0.033 * t, 0.026 * t], 6), 0)
    L = b.hand
    md.add(box_vf(-0.013, 0.013, -0.024, 0.026, -b.fore - L, -b.fore + 0.01, top=(1.0, 0.85)), 1)
    md.add(box_vf(-0.01, 0.01, -0.04, -0.018, -b.fore - L * 0.55, -b.fore - 0.01, top=(0.8, 0.8)), 1)
    return md


# ----------------------------------------------------------------------------- legs


def leg_joints(b, legs, seat_height=0.0):
    """The pelvis centre and each leg's (hip, knee, ankle, toe heading) in the root's frame for
    a leg pose: stand, weight, wide, step, lean, seat_bar, seat_low."""
    hz = b.stand_hip_z
    hx = b.hip_x
    out = {"pelvis": Vector((0.0, 0.0, hz))}
    fw = Vector((0.0, -1.0, 0.0))

    def leg(side, H, A, pole=fw, toe=8.0):
        E, A2 = two_bone(H, A, b.thigh, b.shin, pole)
        return (H, E, A2, toe * side)

    if legs in ("seat_bar", "seat_low"):
        sz = seat_height + 0.09
        P = Vector((0.0, 0.07, sz))
        out["pelvis"] = P
        foot_z = (0.3 if legs == "seat_bar" else 0.0) + ANKLE
        reach = -0.24 if legs == "seat_bar" else -0.3
        for _ in range(3):
            for side in (1, -1):
                H = P + Vector((side * hx, 0.0, 0.0))
                A = Vector((side * (hx + 0.06), reach, foot_z))
                out[side] = leg(side, H, A, Vector((side * 0.35, -1.0, 0.9)), 12.0)
            # keep the knees KNEE_CLEAR behind the bar's front (0.4 m ahead): slide back
            over = KNEE_LIMIT - min(out[1][1].y, out[-1][1].y)
            if over <= 1e-4:
                break
            P = P + Vector((0.0, over, 0.0))
            reach += over
        out["pelvis"] = P
        return out
    dx, drop = 0.0, 0.0
    feet = {1: Vector((hx + 0.01, -0.01, ANKLE)), -1: Vector((-hx - 0.01, -0.01, ANKLE))}
    if legs == "weight":
        dx, drop = 0.035, 0.012
        feet[-1] = Vector((-hx - 0.04, -0.09, ANKLE))
    elif legs == "wide":
        drop = 0.02
        feet = {1: Vector((hx + 0.11, -0.02, ANKLE)), -1: Vector((-hx - 0.11, 0.0, ANKLE))}
    elif legs == "step":
        drop = 0.035
        feet = {1: Vector((hx, -0.24, ANKLE)), -1: Vector((-hx, 0.2, ANKLE + 0.02))}
    elif legs == "lean":
        drop = 0.01
        feet = {1: Vector((hx + 0.02, 0.1, ANKLE)), -1: Vector((-hx - 0.02, 0.06, ANKLE))}
    P = Vector((dx, 0.0, hz - drop))
    out["pelvis"] = P
    for side in (1, -1):
        out[side] = leg(side, P + Vector((side * hx, 0.0, 0.0)), feet[side])
    return out


def lower_md(b, legs, seat_height=0.0):
    """The pelvis and both legs baked in the root's frame: slot 0 trousers, 1 shoes."""
    j = leg_joints(b, legs, seat_height)
    P = j["pelvis"]
    t = b.limb
    md = MeshData()
    md.add(lathe([(P.z - 0.1 * b.s, b.hip_w * 0.62, b.hip_d * 0.75), (P.z - 0.04 * b.s, b.hip_w * 0.96, b.hip_d),
                  (P.z + 0.05 * b.s, b.hip_w, b.hip_d), (P.z + b.waist + 0.01, b.waist_w * 0.99, b.chest_d * 0.88)],
                 8, 0.5), 0, xform=Matrix.Translation((P.x, P.y, 0.0)))
    for side in (1, -1):
        H, K, A, toe = j[side]
        md.add(segment(H + Vector((0, 0, 0.04)), K, [0.08 * t, 0.068 * t, 0.053 * t], 6), 0)
        md.add(segment(K, A + Vector((0, 0, -0.01)), [0.053 * t, 0.055 * t, 0.038 * t], 6), 0)
        foot = box_vf(-0.045, 0.045, -0.2 * b.s, 0.055, -ANKLE, -ANKLE + 0.085, top=(0.9, 0.55), shift=(0.0, 0.035))
        md.add(foot, 1, xform=Matrix.Translation(A) @ Matrix.Rotation(math.radians(toe), 4, "Z"))
    return md


# ----------------------------------------------------------------------------- the person


class Person:
    """One person: a root empty at the anchor, tagged, and its parts by key.

    `local[key]` is a part's matrix in its parent's frame and `world(key)` its matrix in the
    root's frame, computed here (matrix_world is stale until the depsgraph updates)."""

    def __init__(self, ctx, anchor, build, slot):
        a = anchor
        self.ctx, self.anchor, self.b = ctx, a, build
        self.key = a.name
        self.slot = slot
        root = bpy.data.objects.new(ctx.name(a.name), None)
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 0.25
        ctx.link(root)
        root.location = a.pos
        root.rotation_euler = (0.0, 0.0, layout.yaw(heading_of(a), -90.0))
        cscene.tag(root, "cpm_person", a.name)
        cscene.tag(root, "cpm_role", a.role)
        cscene.tag(root, "cpm_group", a.group or "none")
        self.root = root
        self.objs, self.local, self.parent = {}, {}, {}

    def part(self, key, me, mats, parent=None, loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0)):
        """A part object of shared mesh me wearing mats, under parent (a key or the root)."""
        pobj = self.root if parent is None else self.objs[parent]
        obj = object_with(self.ctx, "%s.%s" % (self.key, key), me, mats, pobj, loc, rot)
        self.objs[key] = obj
        self.parent[key] = parent
        self.local[key] = matrix(loc, rot)
        return obj

    def set_rot(self, key, rot):
        obj = self.objs[key]
        obj.rotation_euler = tuple(rot)
        self.local[key] = matrix(tuple(obj.location), tuple(rot))

    def world(self, key):
        m = Matrix.Identity(4)
        k = key
        chain = []
        while k is not None:
            chain.append(self.local[k])
            k = self.parent[k]
        for lm in reversed(chain):
            m = m @ lm
        return m

    def hand_point(self, side, along=0.5):
        """The hand's centre (along its length) in the root's frame."""
        k = "fore_" + ("l" if side > 0 else "r")
        return self.world(k) @ Vector((0.0, 0.0, -(self.b.fore + self.b.hand * along)))

    def solve_arm(self, side, target, pole):
        """(upper Euler, bend) putting this arm's hand at target (root frame), the elbow toward
        pole (a direction in the torso's frame)."""
        b = self.b
        S = b.shoulder(side)
        T = self.world("torso").inverted() @ Vector(target)
        # the wrist reaches for a point short of the hand's centre
        E, Tn = two_bone(S, T, b.upper, b.fore + b.hand * 0.5, Vector(pole))
        R, bend = arm_rotation(S, E, Tn)
        return R, bend

    def pose_arm(self, side, target, pole, compat=None):
        R, bend = self.solve_arm(side, target, pole)
        k = "l" if side > 0 else "r"
        eu = R.to_euler("XYZ", compat) if compat is not None else R.to_euler("XYZ")
        self.set_rot("upper_" + k, tuple(eu))
        self.set_rot("fore_" + k, (-bend, 0.0, 0.0))
        return eu, bend

    def faces(self):
        return sum(len(o.data.polygons) for o in self.objs.values() if o.type == "MESH")


def build_body(p, look, pose):
    """Make the parts of person p in look (a dict of materials) for pose (see poses.py)."""
    ctx, b = p.ctx, p.b
    slot = p.slot
    legs = pose.get("legs", "stand")
    sh = p.anchor.seat_height
    j = leg_joints(b, legs, sh)
    P = j["pelvis"]
    lkey = "lower.%s.%s.%.2f" % (b.key, legs, sh)
    me = shared_mesh(ctx, lkey, lambda: lower_md(b, legs, sh), [slot, slot])
    p.part("lower", me, [look["bottom"], look["shoe"]])
    tkind = look.get("torso", "plain")
    me = shared_mesh(ctx, "torso.%s.%s" % (b.key, tkind), lambda: torso_md(b, tkind), [slot, slot, slot])
    p.part("torso", me, [look["top"], look["skin"], look.get("accent", look["top"])], None,
           (P.x, P.y, P.z + b.waist), tuple(math.radians(v) for v in pose.get("spine", (0, 0, 0))))
    hk = (look.get("hair_style", "short"), look.get("wear", ""), look.get("head_accent", ""))
    me = shared_mesh(ctx, "head.%s.%s.%s.%s" % ((b.key,) + hk), lambda: head_md(b, *hk), [slot] * 4)
    p.part("head", me, [look["skin"], look["hair"], look.get("wear_mat", look["hair"]), look.get("glow", look["hair"])],
           "torso", tuple(b.head_pivot), tuple(math.radians(v) for v in pose.get("head", (0, 0, 0))))
    me_u = shared_mesh(ctx, "upper.%s" % b.key, lambda: upper_md(b), [slot])
    me_f = shared_mesh(ctx, "fore.%s" % b.key, lambda: fore_md(b), [slot, slot])
    for side, k in ((1, "l"), (-1, "r")):
        p.part("upper_" + k, me_u, [look["sleeve"]], "torso", tuple(b.shoulder(side)), (0.0, side * 0.1, 0.0))
        p.part("fore_" + k, me_f, [look["cuff"], look["skin"]], "upper_" + k, (0.0, 0.0, -b.upper),
               (-math.radians(12), 0.0, 0.0))
        spec = pose.get("arm_" + k)
        if spec is None:
            continue
        if spec[0] == "ik":
            p.pose_arm(side, spec[1], spec[2])
        else:
            p.set_rot("upper_" + k, tuple(math.radians(v) for v in spec[1]))
            p.set_rot("fore_" + k, (-math.radians(spec[2]), 0.0, 0.0))
    return p


# ----------------------------------------------------------------------------- motion

KEYS_DEFAULT = 24
"""Keys a loop for a sampled motion (every 12 frames); faster motions ask for more."""


def _check_keys(n):
    if n < 2 or anim.LOOP_FRAMES % n:
        raise ValueError("%d keys do not divide the loop (%d)" % (n, anim.LOOP_FRAMES))
    return anim.LOOP_FRAMES // n


def rot_motion(obj, index, fn, n_keys=KEYS_DEFAULT):
    """Smooth periodic keys on obj.rotation_euler[index]: its current value plus fn(phase)
    radians, phase in [0, 1) over the loop. fn must be periodic (fn(0) == fn(1))."""
    step = _check_keys(n_keys)
    base = obj.rotation_euler[index]
    keys = [(i * step, base + fn(i * step / anim.LOOP_FRAMES)) for i in range(n_keys)]
    return anim.smooth(obj, "rotation_euler", keys, index=index)


def arm_motion(p, side, fn, n_keys=KEYS_DEFAULT, torso=None):
    """An arm that follows fn(phase) -> (target in the root's frame, pole in the torso's) over
    the loop, solved at each key: smooth keys on the upper arm's three angles and the elbow.
    Leaves the arm posed at phase 0.

    torso: (index, fn) when the torso is also keyed by `rot_motion(torso, index, fn, n_keys)`:
    each key is then solved with the torso turned to its pose at that phase, so the hand is at
    its target in the root's frame while the torso moves (review round 1, finding 5: the wok
    cook's hand stays on the tossed wok's handle). Without it the arm is solved on the torso's
    rest pose and is carried by the torso's motion."""
    step = _check_keys(n_keys)
    k = "l" if side > 0 else "r"
    up, fo = p.objs["upper_" + k], p.objs["fore_" + k]
    rows = []
    prev = None
    rest = tuple(p.objs["torso"].rotation_euler)
    try:
        for i in range(n_keys):
            t = i * step / anim.LOOP_FRAMES
            if torso is not None:
                ti, tfn = torso
                r = list(rest)
                r[ti] += tfn(t)
                p.set_rot("torso", tuple(r))
            tgt, pole = fn(t)
            R, bend = p.solve_arm(side, tgt, pole)
            eu = R.to_euler("XYZ", prev) if prev is not None else R.to_euler("XYZ")
            prev = eu
            rows.append((i * step, tuple(eu), bend))
    finally:
        if torso is not None:
            p.set_rot("torso", rest)
    # close the loop on the first key's Euler (compatible with the last)
    for idx in range(3):
        anim.smooth(up, "rotation_euler", [(o, e[idx]) for o, e, _ in rows], index=idx)
    anim.smooth(fo, "rotation_euler", [(o, -bd) for o, _, bd in rows], index=0)
    p.set_rot("upper_" + k, rows[0][1])
    p.set_rot("fore_" + k, (-rows[0][2], 0.0, 0.0))
    return rows


def bump(t, center, width):
    """A periodic smooth bump in [0, 1] at loop phase `center`, `width` wide (phases)."""
    d = abs(((t - center + 0.5) % 1.0) - 0.5)
    if d >= width / 2:
        return 0.0
    x = d / (width / 2)
    return 0.5 * (1 + math.cos(math.pi * x))


def plateau(t, center, width, ramp=0.25):
    """A periodic hold: 1 over the middle of a `width`-wide window at `center`, easing in and
    out over `ramp` of it."""
    d = abs(((t - center + 0.5) % 1.0) - 0.5)
    hw = width / 2
    if d >= hw:
        return 0.0
    inner = hw * (1 - ramp)
    if d <= inner:
        return 1.0
    x = (d - inner) / (hw - inner)
    return 0.5 * (1 + math.cos(math.pi * x))


def wave(t, cycles, phase=0.0):
    """sin(2 pi (cycles t + phase)): periodic over the loop for whole cycles."""
    return math.sin(2 * math.pi * (cycles * t + phase))
