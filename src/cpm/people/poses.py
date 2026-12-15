"""The poses of `layout.POSES`: for each, a static spec (legs, spine, head, arm targets) and an
`after` step that adds the looping motion and the props in hand.

A pose function takes (build, anchor, rng) and returns (spec, after); `after(p, rng)` runs
once the body is built. Targets are in the person's root frame (facing -Y, +X their left,
metres above the floor); poles are directions in the torso's frame. Heights the people reach
for come from the layout: counters and bars `COUNTER_Z` (0.95), standing tables 1.05; a cook
or merchant stands 0.425 m behind the counter's back edge, the cooktop 0.775 m ahead; a
browser 0.45 m from the counter's front; a seated patron 0.4 m from the bar's front.

Every motion is periodic over the loop (`body.rot_motion`, `body.arm_motion`).
"""
import math
import zlib

from mathutils import Vector

from cpm.core import layout
from . import props
from .body import arm_motion, bump, plateau, rot_motion, wave

R = math.radians
CZ = layout.COUNTER_Z
COOK_D = (layout.STALL_DEPTH - layout.COUNTER_DEPTH) - (layout.BACK_DEPTH + layout.STALL_DEPTH - layout.COUNTER_DEPTH) / 2
"""How far the counter's back edge stands in front of a cook (0.425 m)."""
TOP_D = COOK_D + layout.COUNTER_DEPTH / 2
"""How far the cooktop's centre stands in front of a cook (0.775 m)."""

TOSS_CYCLES = 18
"""Wok tosses a loop (16 frames each), as many as `food` gives the wok."""
TOSS_LIFT = 0.05
"""Metres the wok hand rises at the top of a toss, with the wok's grip (`food`'s TOSS_LIFT)."""
WOK_GRIP = (0.276, -(TOP_D - 0.239), CZ + 0.374)
"""Where the wok cook's left hand holds the wok, in the root's frame: the grip of the wok's ear
handle on the cook's left as `food` builds it (0.39 m from the bowl's axis, turned 45 degrees
from the alley toward the cook, 0.15 m over the bowl's pivot 0.17 m over the counter, the bowl
tipped 12 degrees toward the aisle: 0.276 m to the cook's left of the cooktop's centre, 0.239 m
toward the cook, 0.374 m over the counter). tests/food checks the hand meets the wok there over
a loop (review round 1, finding 5)."""

POLE_L = (0.55, 0.6, -1.0)
POLE_R = (-0.55, 0.6, -1.0)
POLE_OUT_L = (1.0, 0.5, -0.5)
POLE_OUT_R = (-1.0, 0.5, -0.5)


def pole(side, out=False):
    if out:
        return POLE_OUT_L if side > 0 else POLE_OUT_R
    return POLE_L if side > 0 else POLE_R


def glances(rng, n, amp, width=(0.08, 0.16)):
    """fn(t): a head that turns to n random sides and back over the loop (radians)."""
    spots = []
    for i in range(n):
        c = (i + rng.uniform(0.15, 0.85)) / n
        spots.append((c, rng.uniform(*width), R(amp) * rng.choice((-1, 1)) * rng.uniform(0.6, 1.0)))
    return lambda t: sum(a * plateau(t, c, w) for c, w, a in spots)


def mouth(p):
    k = p.b.head_k
    return p.world("head") @ Vector((0.0, -0.1 * k, 0.07 * k))


def chest(p, fwd=0.28, up=0.0):
    t = p.world("torso") @ Vector((0.0, -p.b.chest_d - 0.02, p.b.torso_h * 0.62 + up))
    return Vector((t.x, t.y - fwd + p.b.chest_d, t.z))


def pockets(b, legs_drop=0.0):
    z = b.stand_hip_z - 0.03 - legs_drop
    return {"arm_l": ("ik", (b.hip_w + 0.035, -0.05, z), (1.0, 0.7, 0.0)),
            "arm_r": ("ik", (-b.hip_w - 0.035, -0.05, z), (-1.0, 0.7, 0.0))}


def crossed(b, z_off=0.0):
    z = b.stand_hip_z + b.waist + b.torso_h * 0.5 + z_off
    return {"arm_l": ("ik", (-0.13, -b.chest_d - 0.09, z), (1.0, 0.2, -0.7)),
            "arm_r": ("ik", (0.13, -b.chest_d - 0.13, z + 0.04), (-1.0, 0.2, -0.7))}


def breathe(p, rng, amp=1.2, cycles=4):
    ph = rng.random()
    rot_motion(p.objs["torso"], 0, lambda t: R(amp) * wave(t, cycles, ph), 4 * cycles if 4 * cycles <= 48 else 48)


def look_around(p, rng, n=3, amp=28.0, nod=0.0):
    f = glances(rng, n, amp)
    rot_motion(p.objs["head"], 2, f, 48)
    if nod:
        ph = rng.random()
        rot_motion(p.objs["head"], 0, lambda t: R(nod) * wave(t, 3, ph), 24)


# ----------------------------------------------------------------------------- cooks


def toss_phase(name):
    """A wok cook's toss phase in [0, 1) from the cooktop's name: crc32 of the name over 2**32,
    the one formula `food` uses for the wok (each module's test pins it on one name), so the
    hand and the wok agree without either module reading the other's objects."""
    return zlib.crc32(name.encode()) / 2 ** 32


def toss(t, phase):
    """How far into a toss the wok is at loop phase t: 0 at rest, 1 at the top, TOSS_CYCLES a
    loop; the same curve as `food`'s wok."""
    return max(0.0, wave(t, TOSS_CYCLES, phase))


def wok_toss(b, a, rng):
    grip = Vector(WOK_GRIP)
    spec = {"legs": "wide", "spine": (14, 0, 0), "head": (24, 0, 0),
            "arm_l": ("ik", grip, POLE_L), "arm_r": ("ik", (-0.12, -0.55, CZ + 0.3), POLE_R)}

    def after(p, rng):
        ph = rng.random()
        top = a.name[len("cook_"):]
        # the toss's phase from the cooktop's name, as the wok's (review round 1, finding 5);
        # a wok_toss with no cooktop has no wok to keep step with
        tp = toss_phase(top) if a.name.startswith("cook_") and top in layout.COOKTOPS else ph
        base_r = Vector((-0.12, -0.55, CZ + 0.3))
        lean = lambda t: R(2.0) * wave(t, TOSS_CYCLES, tp + 0.5)  # noqa: E731  (back as the wok rises)
        # the wok hand holds the wok's left ear handle and lifts it with the toss, TOSS_CYCLES
        # times a loop; solved through the torso's rock so it stays on the handle; the ladle
        # hand scoops
        arm_motion(p, 1, lambda t: (grip + Vector((0.0, 0.0, TOSS_LIFT * toss(t, tp))), POLE_L), 144,
                   torso=(0, lean))
        arm_motion(p, -1, lambda t: (base_r + Vector((0.05 * wave(t, 9, ph), -0.06 * wave(t, 9, ph + 0.25),
                                                     -0.05 * max(0.0, wave(t, 9, ph + 0.5)))), POLE_R), 72)
        rot_motion(p.objs["torso"], 0, lean, 144)
        look_around(p, rng, 2, 20.0)
        props.in_hand(p, -1, "ladle", (0.0, -0.55, -0.6), up=(0, -1, 0))
    return spec, after


def stir_pot(b, a, rng):
    spec = {"legs": "weight", "spine": (10, 0, 0), "head": (26, 0, 0),
            "arm_l": ("ik", (0.24, -0.43, CZ + 0.05), POLE_L), "arm_r": ("ik", (-0.06, -0.5, CZ + 0.34), POLE_R)}

    def after(p, rng):
        ph = rng.random()
        c = Vector((-0.06, -0.5, CZ + 0.34))
        arm_motion(p, -1, lambda t: (c + Vector((0.06 * math.cos(2 * math.pi * (6 * t + ph)),
                                                 0.06 * math.sin(2 * math.pi * (6 * t + ph)), 0.0)), POLE_R), 48)
        breathe(p, rng)
        look_around(p, rng, 2, 25.0)
        props.in_hand(p, -1, "ladle", (0.0, -0.35, -1.0), up=(0, -1, 0))
        props.in_hand(p, 1, "bowl", (0, 0, 1), offset=(-0.05, -0.02, 0.0))
    return spec, after


def turn_skewers(b, a, rng):
    spec = {"legs": "stand", "spine": (16, 0, 0), "head": (28, 0, 0),
            "arm_l": ("ik", (0.24, -0.42, CZ + 0.22), POLE_L), "arm_r": ("ik", (-0.1, -0.56, CZ + 0.18), POLE_R)}

    def after(p, rng):
        ph = rng.random()
        base_l = Vector((0.24, -0.42, CZ + 0.22))
        base_r = Vector((-0.1, -0.56, CZ + 0.18))
        # tongs move along the grill and flip; the fan in the other hand waves fast
        arm_motion(p, -1, lambda t: (base_r + Vector((0.12 * wave(t, 2, ph), 0.0,
                                                     0.06 * max(0.0, wave(t, 8, ph)))), POLE_R), 72)
        arm_motion(p, 1, lambda t: (base_l + Vector((0.05 * wave(t, 18, ph), 0.0, 0.02 * wave(t, 18, ph + 0.25))),
                                    POLE_L), 144)
        look_around(p, rng, 2, 18.0)
        props.in_hand(p, -1, "tongs", (0.0, -1.0, -0.5), up=(0, 0, 1))
        props.in_hand(p, 1, "fan", (0.2, -0.3, 1.0), up=(0, -1, 0))
    return spec, after


def lift_steamer(b, a, rng):
    lid = Vector((0.3, -0.4, CZ + 0.42))
    reach = Vector((-0.1, -0.56, CZ + 0.52))
    spec = {"legs": "stand", "spine": (6, 0, 0), "head": (16, 0, 0),
            "arm_l": ("ik", lid, POLE_OUT_L), "arm_r": ("ik", reach, POLE_R)}

    def after(p, rng):
        # the lid held aside lifts higher while the other hand reaches into the top basket
        ph = rng.random()
        f = lambda t: plateau(t, ph, 0.3) + plateau(t, ph + 0.5, 0.22)  # noqa: E731
        arm_motion(p, 1, lambda t: (lid + Vector((0.03 * f(t), 0.0, 0.1 * f(t))), POLE_OUT_L), 48)
        arm_motion(p, -1, lambda t: (reach + Vector((0.0, -0.08 * f(t), -0.06 * f(t))), POLE_R), 48)
        rot_motion(p.objs["head"], 0, lambda t: R(8) * f(t), 48)
        props.in_hand(p, 1, "lid", (-0.45, -0.65, 0.6), up=(0, 0, 1), offset=(0.03, -0.05, 0.02))
        props.in_hand(p, -1, "tongs", (0.0, -0.8, -0.6), up=(0, 0, 1))
    return spec, after


def flip_griddle(b, a, rng):
    spec = {"legs": "weight", "spine": (14, 0, 0), "head": (30, 0, 0),
            "arm_l": ("ik", (0.22, -0.45, CZ + 0.2), POLE_L), "arm_r": ("ik", (-0.1, -0.58, CZ + 0.14), POLE_R)}

    def after(p, rng):
        ph = rng.random()
        base = Vector((-0.1, -0.58, CZ + 0.14))
        arm_motion(p, -1, lambda t: (base + Vector((0.04 * wave(t, 3, ph), -0.06 * bump(t % (1 / 6) * 6, 0.5, 0.5),
                                                    0.1 * bump(t % (1 / 6) * 6, 0.55, 0.4))), POLE_R), 72)
        look_around(p, rng, 2, 22.0)
        breathe(p, rng)
        props.in_hand(p, -1, "spatula", (0.0, -1.0, -0.35), up=(0, 0, 1))
        props.in_hand(p, 1, "bottle", (0.0, -0.3, 1.0))
    return spec, after


def fry_basket(b, a, rng):
    spec = {"legs": "stand", "spine": (10, 0, 0), "head": (26, 0, 0),
            "arm_l": ("ik", (0.26, -0.44, CZ + 0.04), POLE_L), "arm_r": ("ik", (-0.08, -0.4, CZ + 0.3), POLE_R)}

    def after(p, rng):
        ph = rng.random()
        base = Vector((-0.08, -0.4, CZ + 0.3))
        shake = lambda t: plateau(t, ph, 0.35)  # noqa: E731
        arm_motion(p, -1, lambda t: (base + Vector((0.0, 0.0, 0.03 * shake(t) * wave(t, 36, 0.0) + 0.08 * shake(t))),
                                     POLE_R), 144)
        look_around(p, rng, 3, 25.0)
        props.in_hand(p, -1, "basket", (0.0, 0.0, 1.0), up=(0, -1, 0))
    return spec, after


def pour_tea(b, a, rng):
    spec = {"legs": "weight", "spine": (4, 0, 0), "head": (24, 0, 0),
            "arm_l": ("ik", (0.08, -0.5, CZ + 0.12), POLE_L), "arm_r": ("ik", (-0.1, -0.46, CZ + 0.42), POLE_R)}

    def after(p, rng):
        ph = rng.random()
        base = Vector((-0.1, -0.46, CZ + 0.28))
        arm_motion(p, -1, lambda t: (base + Vector((0.0, 0.0, 0.16 * (0.5 + 0.5 * wave(t, 4, ph)))), POLE_R), 72)
        rot_motion(p.objs["head"], 0, lambda t: R(6) * wave(t, 4, ph + 0.5), 32)
        props.in_hand(p, -1, "pitcher", (0.0, 0.0, 1.0), up=(0, -1, 0), offset=(0.0, -0.02, -0.05))
        props.in_hand(p, 1, "cup", (0.0, 0.0, 1.0), offset=(-0.04, -0.02, -0.03))
    return spec, after


def _flat(c, yaw=0.0):
    from mathutils import Matrix
    return Matrix.Translation(c) @ Matrix.Rotation(R(yaw), 4, "Z")


# ----------------------------------------------------------------------------- merchants


def merchant_stand(b, a, rng):
    hz = CZ + 0.03
    spec = {"legs": "lean", "spine": (16, 0, 0), "head": (8, 0, 0),
            "arm_l": ("ik", (0.2, -COOK_D - 0.06, hz), POLE_L), "arm_r": ("ik", (-0.2, -COOK_D - 0.06, hz), POLE_R)}

    def after(p, rng):
        look_around(p, rng, 3, 30.0, nod=4.0)
        breathe(p, rng)
    return spec, after


def merchant_arms(b, a, rng):
    spec = {"legs": "weight", "spine": (-2, 0, 0), "head": (6, 0, 0)}
    spec.update(crossed(b))

    def after(p, rng):
        look_around(p, rng, 4, 35.0, nod=5.0)
        breathe(p, rng, 1.5, 3)
    return spec, after


def repair_sit(b, a, rng):
    spec = {"legs": "seat_low", "spine": (26, 0, 0), "head": (32, 0, 0),
            "arm_l": ("ik", (0.12, -0.52, CZ + 0.06), POLE_L), "arm_r": ("ik", (-0.07, -0.55, CZ + 0.1), POLE_R)}

    def after(p, rng):
        ph = rng.random()
        base = Vector((-0.07, -0.55, CZ + 0.1))
        arm_motion(p, -1, lambda t: (base + Vector((0.015 * wave(t, 12, ph), 0.01 * wave(t, 9, ph), 0.02 * bump(t, ph, 0.2))),
                                     POLE_R), 96)
        rot_motion(p.objs["head"], 2, lambda t: R(8) * wave(t, 2, ph), 24)
        props.in_hand(p, -1, "soldering_iron", (0.15, -0.5, -0.6), up=(0, -1, 0))
    return spec, after


# ----------------------------------------------------------------------------- browsers


def browse_look(b, a, rng):
    spec = {"legs": rng.choice(("weight", "stand")), "spine": (8, 0, 0), "head": (28, 0, 0)}
    spec.update(pockets(b))
    hand = rng.random() < 0.5
    if hand:
        spec["arm_r"] = ("ik", (-0.16, -0.18, b.stand_hip_z - 0.05), (-1.0, 0.4, -0.3))

    def after(p, rng):
        look_around(p, rng, 3, 22.0)
        breathe(p, rng)
        if hand:
            props.in_hand(p, -1, "bag", (0.0, 0.0, 1.0), offset=(0.0, 0.0, 0.05))
    return spec, after


def browse_point(b, a, rng):
    spec = {"legs": "weight", "spine": (8, 0, 0), "head": (22, 0, 0),
            "arm_r": ("ik", (-0.06, -0.52, CZ + 0.28), POLE_R),
            "arm_l": ("ik", (b.hip_w + 0.035, -0.05, b.stand_hip_z - 0.03), (1.0, 0.7, 0.0))}

    def after(p, rng):
        ph = rng.random()
        pt = Vector((-0.06, -0.52, CZ + 0.28))
        down = Vector((-b.hip_w - 0.03, -0.08, b.stand_hip_z - 0.03))
        f = lambda t: plateau(t, ph, 0.55) + plateau(t, ph + 0.5, 0.25)  # noqa: E731
        arm_motion(p, -1, lambda t: (down.lerp(pt, min(1.0, f(t))) + Vector((0.07 * wave(t, 6, ph) * f(t), 0, 0)), POLE_R), 48)
        look_around(p, rng, 2, 18.0)
    return spec, after


def browse_lean(b, a, rng):
    spec = {"legs": "lean", "spine": (24, 0, 0), "head": (20, 0, 0),
            "arm_l": ("ik", (0.19, -0.5, CZ + 0.03), POLE_L), "arm_r": ("ik", (-0.19, -0.5, CZ + 0.03), POLE_R)}

    def after(p, rng):
        look_around(p, rng, 3, 25.0, nod=5.0)
        breathe(p, rng)
    return spec, after


# ----------------------------------------------------------------------------- seated


def _bowl_spot():
    return Vector((0.03, -0.52, CZ))


def sit_eat(b, a, rng):
    bowl = _bowl_spot()
    spec = {"legs": "seat_bar", "spine": (14, 0, 0), "head": (24, 0, 0),
            "arm_l": ("ik", bowl + Vector((0.09, 0.02, 0.06)), POLE_L),
            "arm_r": ("ik", bowl + Vector((-0.06, 0.06, 0.14)), POLE_R)}

    def after(p, rng):
        ph = rng.random()
        rest = bowl + Vector((-0.06, 0.06, 0.14))
        m = mouth(p) + Vector((-0.03, -0.06, -0.06))
        bites = [ph + i / 5 + rng.uniform(-0.03, 0.03) for i in range(5)]
        f = lambda t: min(1.0, sum(plateau(t, c, 0.11, 0.45) for c in bites))  # noqa: E731
        arm_motion(p, -1, lambda t: (rest.lerp(m, f(t)), POLE_R), 96)
        rot_motion(p.objs["head"], 0, lambda t: R(-10) * f(t), 96)
        props.set_down(p, "bowl", bowl)
        props.in_hand(p, -1, "chopsticks", (0.25, -1.0, -0.35), up=(0, 0, 1))
    return spec, after


def sit_drink(b, a, rng):
    spec = {"legs": "seat_bar", "spine": (8, 0, 0), "head": (10, 0, 0),
            "arm_l": ("ik", (0.2, -0.5, CZ + 0.03), POLE_L), "arm_r": ("ik", (-0.06, -0.46, CZ + 0.08), POLE_R)}

    def after(p, rng):
        ph = rng.random()
        rest = Vector((-0.06, -0.46, CZ + 0.08))
        m = mouth(p) + Vector((-0.02, -0.07, -0.05))
        f = lambda t: plateau(t, ph, 0.12, 0.4) + plateau(t, ph + 0.5, 0.1, 0.4)  # noqa: E731
        arm_motion(p, -1, lambda t: (rest.lerp(m, f(t)), POLE_R), 96)
        rot_motion(p.objs["head"], 0, lambda t: R(-14) * f(t), 96)
        look_around(p, rng, 2, 20.0)
        props.in_hand(p, -1, rng.choice(("cup", "can")), (0.0, 0.0, 1.0), offset=(0.03, -0.02, -0.04))
        props.set_down(p, "bowl", _bowl_spot() + Vector((0.12, 0.0, 0.0)))
    return spec, after


def sit_talk(b, a, rng):
    turn = rng.choice((-1, 1))
    spec = {"legs": "seat_bar", "spine": (6, 0, 18 * turn), "head": (4, 0, 22 * turn),
            "arm_l": ("ik", (0.15, -0.48, CZ + 0.03), POLE_L), "arm_r": ("ik", (-0.15, -0.46, CZ + 0.05), POLE_R)}

    def after(p, rng):
        ph = rng.random()
        side = -turn
        k = 1 if side > 0 else -1
        base = Vector((side * 0.12, -0.4, CZ + 0.08))
        up = Vector((side * 0.18, -0.36, CZ + 0.28))
        f = lambda t: plateau(t, ph, 0.4)  # noqa: E731
        arm_motion(p, k, lambda t: (base.lerp(up, f(t)) + Vector((0.04 * wave(t, 12, ph) * f(t), 0, 0)), pole(k)), 96)
        rot_motion(p.objs["head"], 0, lambda t: R(5) * wave(t, 6, ph), 48)
        props.set_down(p, "bowl", _bowl_spot())
    return spec, after


# ----------------------------------------------------------------------------- groups and the queue


def talk(b, a, rng):
    spec = {"legs": "weight", "spine": (3, 0, 0), "head": (4, 0, 0),
            "arm_l": ("ik", (b.hip_w + 0.035, -0.05, b.stand_hip_z - 0.03), (1.0, 0.7, 0.0)),
            "arm_r": ("ik", (-0.16, -0.3, b.stand_hip_z + 0.25), POLE_R)}

    def after(p, rng):
        ph = rng.random()
        c = Vector((-0.16, -0.3, b.stand_hip_z + 0.25))
        g = lambda t: 0.6 + 0.4 * plateau(t, ph, 0.5)  # noqa: E731
        arm_motion(p, -1, lambda t: (c + Vector((0.06 * wave(t, 12, ph) * g(t), -0.05 * wave(t, 6, ph + 0.3),
                                                0.07 * wave(t, 9, ph + 0.1) * g(t))), POLE_R), 144)
        rot_motion(p.objs["head"], 0, lambda t: R(6) * wave(t, 6, ph + 0.2), 48)
        rot_motion(p.objs["head"], 2, lambda t: R(14) * wave(t, 2, ph), 24)
    return spec, after


def listen(b, a, rng):
    spec = {"legs": "weight", "spine": (-1, 0, 0), "head": (6, 6, 0)}
    spec.update(crossed(b) if rng.random() < 0.6 else pockets(b))

    def after(p, rng):
        ph = rng.random()
        rot_motion(p.objs["head"], 0, lambda t: R(7) * bump(t % 0.25 * 4, 0.5, 0.4), 48)
        rot_motion(p.objs["head"], 1, lambda t: R(5) * wave(t, 2, ph), 24)
        breathe(p, rng)
    return spec, after


def laugh(b, a, rng):
    spec = {"legs": "stand", "spine": (-5, 0, 0), "head": (-10, 0, 0),
            "arm_l": ("ik", (b.hip_w + 0.04, -0.12, b.stand_hip_z + 0.05), (1.0, 0.5, -0.2)),
            "arm_r": ("ik", (-0.06, -b.chest_d - 0.12, b.stand_hip_z + b.waist + 0.12), POLE_R)}

    def after(p, rng):
        ph = rng.random()
        burst = lambda t: plateau(t, ph, 0.25) + plateau(t, ph + 0.55, 0.18)  # noqa: E731
        rot_motion(p.objs["torso"], 0, lambda t: R(-5) * burst(t) + R(2.5) * burst(t) * wave(t, 36, 0.0), 144)
        rot_motion(p.objs["head"], 0, lambda t: R(-14) * burst(t), 48)
        look_around(p, rng, 2, 15.0)
    return spec, after


def drink(b, a, rng):
    rz = b.stand_hip_z + b.waist + 0.12
    spec = {"legs": "weight", "spine": (2, 0, 0), "head": (6, 0, 0),
            "arm_r": ("ik", (-0.1, -0.3, rz), POLE_R),
            "arm_l": ("ik", (b.hip_w + 0.035, -0.05, b.stand_hip_z - 0.03), (1.0, 0.7, 0.0))}

    def after(p, rng):
        ph = rng.random()
        rest = Vector((-0.1, -0.3, rz))
        m = mouth(p) + Vector((-0.02, -0.07, -0.05))
        f = lambda t: plateau(t, ph, 0.12, 0.4) + plateau(t, ph + 0.45, 0.1, 0.4)  # noqa: E731
        arm_motion(p, -1, lambda t: (rest.lerp(m, f(t)), POLE_R), 96)
        rot_motion(p.objs["head"], 0, lambda t: R(-16) * f(t), 96)
        look_around(p, rng, 2, 15.0)
        props.in_hand(p, -1, rng.choice(("can", "cup", "can")), (0.0, 0.0, 1.0), offset=(0.03, -0.02, -0.04))
    return spec, after


def phone(b, a, rng):
    z = b.stand_hip_z + b.waist + b.torso_h * 0.45
    spec = {"legs": rng.choice(("weight", "stand")), "spine": (6, 0, 0), "head": (34, 0, 0),
            "arm_r": ("ik", (-0.04, -0.3, z), POLE_R),
            "arm_l": ("ik", (b.hip_w + 0.035, -0.05, b.stand_hip_z - 0.03), (1.0, 0.7, 0.0))}

    def after(p, rng):
        ph = rng.random()
        base = Vector((-0.04, -0.3, z))
        arm_motion(p, -1, lambda t: (base + Vector((0.01 * wave(t, 18, ph), 0.0, 0.015 * wave(t, 4, ph))), POLE_R), 72)
        rot_motion(p.objs["head"], 2, lambda t: R(18) * plateau(t, ph, 0.12), 48)
        h = p.hand_point(-1, 0.6)
        eye = p.world("head") @ Vector((0.0, -0.09, 0.12))
        props.in_hand(p, -1, "phone", (0.0, 0.0, 1.0), up=tuple(eye - h), offset=(0.02, -0.015, 0.0))
    return spec, after


def queue_wait(b, a, rng):
    spec = {"legs": "weight", "spine": (0, 0, 0), "head": (2, 0, 0)}
    spec.update(pockets(b) if rng.random() < 0.6 else crossed(b))

    def after(p, rng):
        ph = rng.random()
        rot_motion(p.objs["torso"], 1, lambda t: R(2.5) * wave(t, 2, ph), 24)
        look_around(p, rng, 3, 35.0)
    return spec, after


def bouncer_arms(b, a, rng):
    spec = {"legs": "wide", "spine": (-3, 0, 0), "head": (4, 0, 0)}
    spec.update(crossed(b, 0.02))

    def after(p, rng):
        f = glances(rng, 4, 40.0, (0.12, 0.2))
        rot_motion(p.objs["head"], 2, f, 48)
        breathe(p, rng, 1.6, 3)
    return spec, after


def walk_umbrella(b, a, rng):
    z = b.stand_hip_z + b.waist + 0.2
    spec = {"legs": "step", "spine": (2, 0, 0), "head": (-6, 0, 0),
            "arm_r": ("ik", (-0.07, -0.24, z), POLE_R),
            "arm_l": ("ik", (b.hip_w + 0.03, -0.02, b.stand_hip_z - 0.06), (1.0, 0.7, 0.0))}

    def after(p, rng):
        ph = rng.random()
        base = Vector((-0.07, -0.24, z))
        arm_motion(p, -1, lambda t: (base + Vector((0.015 * wave(t, 3, ph), 0.0, 0.012 * wave(t, 6, ph))), POLE_R), 48)
        look_around(p, rng, 2, 30.0)
        head = p.world("head") @ Vector((0.0, 0.0, 0.1))
        h = p.hand_point(-1, 0.55)
        props.in_hand(p, -1, "umbrella", tuple(Vector((head.x - h.x, head.y - h.y, 1.3))), up=(0, -1, 0))
    return spec, after


def walk_hood(b, a, rng):
    spec = {"legs": "step", "spine": (6, 0, 0), "head": (8, 0, 0)}
    spec.update(pockets(b, 0.035))

    def after(p, rng):
        look_around(p, rng, 2, 30.0)
        breathe(p, rng)
    return spec, after


POSE_FUNCS = {f.__name__: f for f in (
    wok_toss, stir_pot, turn_skewers, lift_steamer, flip_griddle, fry_basket, pour_tea,
    merchant_stand, merchant_arms, repair_sit, browse_look, browse_point, browse_lean,
    sit_eat, sit_drink, sit_talk, talk, listen, laugh, drink, phone, queue_wait, bouncer_arms,
    walk_umbrella, walk_hood)}
POSE_FUNCS["queue_phone"] = phone
"""Pose name (layout.POSES) to its function (the queue's phone pose is the group's)."""
