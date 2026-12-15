"""R3, food stalls and parts merchants: `food-stalls`, `parts-stalls`."""
import math

import bpy

from cpm.core import layout as L
from cpm.core.geom import world_bounds
from cpm_checks import check, failed, instance_points, moving, passed, roots, seen_part

STEAM_SEEN = 0.0028
"""The steam and smoke cards (cpm_steam) hidden from the grill_smoke camera at check size move
its mean luma by at least this: five times SEEN_NOISE, over a third (0.0024) of the 0.0072 they
moved at 8f130ba (plans/T00-foundation.md D15). Fully transparent steam moved it by 0.0009 (F03)."""
PARTS_SEEN = 0.0094
"""The parts (cpm_part objects, the instancers that scatter them among them) hidden from the
parts_bins camera at check size move its mean luma by at least this: half the 0.0188 they moved at
8f130ba. Half, not a third: parts sunk under the heaps' mounds still moved it by 0.0063, a third
of the real figure (F04; plans/T00-foundation.md D15)."""
SLOT_TOL = 0.3
"""A stall's tagged body stands inside its slot's footprint grown by this (its origin)."""
COOKTOP_TOL = 0.3
"""A cooktop's origin within this of its COOKTOPS place (x, y and z)."""
COOK_TOL = 0.3
"""A cook's root within this (x, y) of its anchor."""
STEAM_TOL = 0.6
"""Steam over a cooktop: its bounds come within this (x, y) of the cooktop and rise at least
STEAM_RISE above the cooktop's base."""
STEAM_RISE = 0.5
MOVE_PROBE = 12
"""Steam is compared half a second apart."""
BINS_MIN = 2
"""Bins or trays holding parts in each parts stall."""
PARTS_PER_BIN_MIN = 6
"""Parts (props' origins or instances) inside a bin's bounds for it to count as holding parts."""


def _near_xy(lo, hi, p, tol):
    return lo.x - tol <= p[0] <= hi.x + tol and lo.y - tol <= p[1] <= hi.y + tol


@check("food-stalls", req="R3", partial=("food", "people", "atmos"))
def food_stalls(env):
    """With food: a stall body (cpm_stall=<slot>) in every food slot, inside its footprint, and
    a cooktop (cpm_cooktop=<name>) at every COOKTOPS place. With people: a cook (cpm_person
    at the cook anchor, cpm_role=cook) behind every cooktop. With atmos: steam (cpm_steam=
    <cooktop>) over every cooktop that moves over half a second, and seen: hidden, the steam
    moves the grill_smoke camera's mean luma by at least STEAM_SEEN (`seen_part`; not run, and
    said, without that camera). Flames (cpm_flame) are counted in the note."""
    issues, notes, quals = [], [], []
    food = L.stalls_of("food")
    if "food" in env.present:
        bodies = roots("cpm_stall")
        for name, s in food.items():
            objs = bodies.get(name, [])
            if not objs:
                issues.append("%s: no stall body (cpm_stall=%s)" % (name, name))
            elif not any(s.footprint.contains_xy(tuple(o.matrix_world.translation), SLOT_TOL) for o in objs):
                issues.append("%s: its body stands outside its slot" % name)
        tops = roots("cpm_cooktop")
        for name, c in L.COOKTOPS.items():
            objs = tops.get(name, [])
            if not objs:
                issues.append("%s: no cooktop" % name)
            elif not any(max(abs(a - b) for a, b in zip(o.matrix_world.translation, c.pos)) <= COOKTOP_TOL for o in objs):
                issues.append("%s: the cooktop is not at its place" % name)
        flames = sum(1 for o in bpy.data.objects if o.get("cpm_flame"))
        notes.append("%d food stalls, %d cooktops, %d flames" % (len(food), len(L.COOKTOPS), flames))
    if "people" in env.present:
        persons = roots("cpm_person")
        n = 0
        for name, a in L.anchors_of(role="cook").items():
            objs = [o for o in persons.get(name, []) if o.get("cpm_role") == "cook"]
            ok = [o for o in objs if math.hypot(o.matrix_world.translation.x - a.x,
                                                o.matrix_world.translation.y - a.y) <= COOK_TOL]
            if not ok:
                issues.append("%s: no cook at the anchor" % name)
            else:
                n += 1
        notes.append("%d cooks at their cooktops" % n)
    if "atmos" in env.present:
        steam = roots("cpm_steam")
        cand = {}
        for name, c in L.COOKTOPS.items():
            objs = steam.get(name, [])
            over = []
            for o in objs:
                lo, hi = world_bounds(o)
                if _near_xy(lo, hi, c.pos, STEAM_TOL) and hi.z >= c.z + STEAM_RISE:
                    over.append(o)
            if not objs:
                issues.append("%s: no steam (cpm_steam=%s)" % (name, name))
            elif not over:
                issues.append("%s: its steam is not over the cooktop" % name)
            cand[name] = over
        flat = [o for objs in cand.values() for o in objs]
        moved = moving(flat, 1, 1 + MOVE_PROBE) if flat else {}
        still = [k for k, objs in cand.items() if objs and not any(moved.get(o.name) for o in objs)]
        if still:
            issues.append("steam does not move over %d cooktops, e.g. %s" % (len(still), still[0]))
        notes.append("steam over %d cooktops" % sum(1 for v in cand.values() if v))
        issue, note, q = seen_part(env, "steam", "grill_smoke", [o for objs in steam.values() for o in objs], STEAM_SEEN)
        if issue:
            issues.append(issue)
        if note:
            notes.append(note)
        quals += q
    if issues:
        return failed("; ".join(issues[:6]) + (" (+%d more)" % (len(issues) - 6) if len(issues) > 6 else ""))
    return passed("; ".join(notes), quals)


def _part_points():
    inst = instance_points()
    pts = []
    for o in bpy.data.objects:
        if "cpm_part" not in o.keys():
            continue
        if inst.get(o.name):
            pts += inst[o.name]
        else:
            pts.append(tuple(o.matrix_world.translation))
    return pts


@check("parts-stalls", req="R3", needs=("parts",))
def parts_stalls(env):
    """A stall body (cpm_stall=<slot>) in every parts slot, inside its footprint, and in each at
    least BINS_MIN bins or trays (cpm_bin=<slot>) that each hold at least PARTS_PER_BIN_MIN
    parts: part props (cpm_part) whose origins, or an instancer's (cpm_part) instances, lie
    within the bin's bounds (up to 0.3 m above its rim). The parts are seen: hidden, they move
    the parts_bins camera's mean luma by at least PARTS_SEEN (`seen_part`; not run, and said,
    without that camera). Screens (cpm_screen) are counted in the note."""
    issues = []
    bodies, bins = roots("cpm_stall"), roots("cpm_bin")
    pts = _part_points()
    total_bins = 0
    for name, s in L.stalls_of("parts").items():
        objs = bodies.get(name, [])
        if not objs:
            issues.append("%s: no stall body (cpm_stall=%s)" % (name, name))
        elif not any(s.footprint.contains_xy(tuple(o.matrix_world.translation), SLOT_TOL) for o in objs):
            issues.append("%s: its body stands outside its slot" % name)
        full = 0
        for b in bins.get(name, []):
            lo, hi = world_bounds(b)
            if not s.footprint.contains_xy(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2), SLOT_TOL):
                continue
            n = sum(1 for p in pts if lo.x - 0.02 <= p[0] <= hi.x + 0.02 and lo.y - 0.02 <= p[1] <= hi.y + 0.02
                    and lo.z - 0.02 <= p[2] <= hi.z + 0.3)
            full += n >= PARTS_PER_BIN_MIN
        total_bins += full
        if full < BINS_MIN:
            issues.append("%s: %d bins holding at least %d parts < %d" % (name, full, PARTS_PER_BIN_MIN, BINS_MIN))
    screens = sum(1 for o in bpy.data.objects if o.get("cpm_screen"))
    issue, note, quals = seen_part(env, "parts", "parts_bins", [o for o in bpy.data.objects if "cpm_part" in o.keys()],
                                   PARTS_SEEN)
    if issue:
        issues.insert(0, issue)
    if issues:
        return failed("; ".join(issues[:6]) + (" (+%d more)" % (len(issues) - 6) if len(issues) > 6 else ""))
    return passed("%d parts stalls, %d bins full of parts, %d parts, %d screens%s"
                  % (len(L.stalls_of("parts")), total_bins, len(pts), screens, "; " + note if note else ""), quals)
