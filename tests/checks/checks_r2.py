"""R2, an alley market between two tall buildings, a block long: `alley-frame`."""
import bpy

from cpm.core import layout as L
from cpm.core import materials
from cpm.core.geom import world_bounds
from cpm_checks import check, failed, instance_points, moving, passed, seen_part

CLUB_SIGN_SEEN = 0.0073
"""The club sign (cpm_club=sign and the neon of slot club_sign) hidden from the club camera at
check size moves its mean luma by at least this: a third of the 0.0218 it moved at 8f130ba, over
five times SEEN_NOISE (plans/T00-foundation.md D15). Its lettering built facing the wall moved it
by 0.0002 (F02)."""
HEIGHT_MIN = 30.0
"""Each side's building parts reach at least this high (architecture.md §6: "at least 30 m")."""
RUN_MIN = 80.0
"""Each side's face runs at least this far along the alley, and the alley between its ends."""
FACE_TOL = 1.0
"""A building part counts toward its side's face when its bounds come within this of the face
plane (y = +-4.5)."""
VEHICLES_MIN = 2
VEHICLE_PROBE = 24
"""Vehicles are compared one second apart."""


def _union_length(intervals):
    total, cur = 0.0, None
    for a, b in sorted(intervals):
        if cur is None or a > cur[1]:
            if cur:
                total += cur[1] - cur[0]
            cur = [a, b]
        else:
            cur[1] = max(cur[1], b)
    if cur:
        total += cur[1] - cur[0]
    return total


def _density():
    inst = instance_points()
    props = 0
    for o in bpy.data.objects:
        if "cpm_prop" in o.keys():
            props += max(1, len(inst.get(o.name, [])))
    neon = sum(1 for o in bpy.data.objects if o.get("cpm_neon"))
    holo = sum(1 for o in bpy.data.objects if o.get("cpm_hologram"))
    people = sum(1 for o in bpy.data.objects if "cpm_person" in o.keys())
    return "density: %d props (target 400), %d neon objects, %d holograms, %d people" % (props, neon, holo, people)


@check("alley-frame", req="R2", partial=("buildings", "ends"))
def alley_frame(env):
    """With buildings: on each side, parts tagged cpm_building=<side> reach at least HEIGHT_MIN
    m and, near the side's face plane, run at least RUN_MIN m along the alley. With ends: a road
    (cpm_road) at the street end, at least VEHICLES_MIN vehicles (cpm_vehicle) that move over a
    second, the club's front (cpm_club=front) at least RUN_MIN m from the road, an entrance
    (cpm_club=entrance) and a sign (cpm_club=sign) with an emissive material. The note also
    counts props, neon, holograms and people against §5's density (not required). With ends,
    the sign is seen: hidden, it moves the club camera's mean luma by at least CLUB_SIGN_SEEN
    (`seen_part`; not run, and said, without that camera)."""
    issues, notes, quals = [], [], []
    if "buildings" in env.present:
        for side in L.SIDES:
            parts = [o for o in bpy.data.objects if o.get("cpm_building") == side]
            if not parts:
                issues.append("no building part tagged cpm_building=%s" % side)
                continue
            bounds = [world_bounds(o) for o in parts]
            top = max(hi.z for lo, hi in bounds)
            fy = L.face_y(side)
            near = [(lo.x, hi.x) for lo, hi in bounds if lo.y - FACE_TOL <= fy <= hi.y + FACE_TOL]
            run = _union_length([(max(a, L.ALLEY_X0), min(b, L.ALLEY_X1)) for a, b in near if b > a])
            if top < HEIGHT_MIN:
                issues.append("the %s building stands %.1f m < %.0f" % (side, top, HEIGHT_MIN))
            if run < RUN_MIN:
                issues.append("the %s face runs %.1f m along the alley < %.0f" % (side, run, RUN_MIN))
            notes.append("%s %.1f m high, face %.1f m" % (side, top, run))
    if "ends" in env.present:
        roads = [o for o in bpy.data.objects if o.get("cpm_road")]
        street_x = max((world_bounds(o)[1].x for o in roads), default=None)
        if street_x is None or street_x > L.ALLEY_X0 + 0.5:
            issues.append("no road (cpm_road) at the street end")
        vehicles = [o for o in bpy.data.objects if "cpm_vehicle" in o.keys()]
        moved = moving(vehicles, 1, 1 + VEHICLE_PROBE) if vehicles else {}
        n_moving = sum(moved.values())
        if n_moving < VEHICLES_MIN:
            issues.append("%d moving vehicles (of %d tagged) < %d" % (n_moving, len(vehicles), VEHICLES_MIN))
        club = {}
        for o in bpy.data.objects:
            if "cpm_club" in o.keys():
                club.setdefault(o["cpm_club"], []).append(o)
        fronts = club.get("front", [])
        front_x = min((world_bounds(o)[0].x for o in fronts), default=None)
        if front_x is None:
            issues.append("no club front (cpm_club=front)")
        elif street_x is not None and front_x - max(street_x, L.ALLEY_X0) < RUN_MIN:
            issues.append("the alley runs %.1f m between the road and the club < %.0f" % (front_x - street_x, RUN_MIN))
        if not club.get("entrance"):
            issues.append("no club entrance (cpm_club=entrance)")
        signs = [o for o in club.get("sign", []) if any(materials.is_emissive(s.material) for s in o.material_slots)]
        if not signs:
            issues.append("no emissive club sign (cpm_club=sign)")
        notes.append("road to club %.1f m, %d moving vehicles" % ((front_x or 0.0) - (street_x or 0.0), n_moving))
        sign_objs = [o for o in bpy.data.objects
                     if o.get("cpm_club") == "sign" or (o.get("cpm_neon") and o.get("cpm_slot") == "club_sign")]
        issue, note, q = seen_part(env, "club sign", "club", sign_objs, CLUB_SIGN_SEEN)
        if issue:
            issues.append(issue)
        if note:
            notes.append(note)
        quals += q
    if issues:
        return failed("; ".join(issues))
    return passed("; ".join(notes + [_density()]), quals)
