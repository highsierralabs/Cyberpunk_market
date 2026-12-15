"""R4, a crowd: `people-placed`."""
import math

import bpy

from cpm.core import layout as L
from cpm_checks import check, failed, passed, roots

ANCHOR_XY_MAX = 0.3
ANCHOR_Z_MAX = 0.5
PERSON_FACES_MIN = 40
"""Faces in a person's root and its children: a box is not a person."""
PEOPLE_MIN = 90
BROWSERS_MIN = 15
SEATED_MIN = 12
GROUPS_MIN = 4
GROUP_SIZE = (3, 6)
SEAT_TOL = 0.3


def _faces(o):
    n = len(o.data.polygons) if o.type == "MESH" else 0
    return n + sum(_faces(c) for c in o.children)


@check("people-placed", req="R4", needs=("people",), partial=("food",))
def people_placed(env):
    """A person (root tagged cpm_person=<anchor>, cpm_role=<its role>, cpm_group=<its group>)
    at every PEOPLE_ANCHORS anchor, within ANCHOR_XY_MAX m across and ANCHOR_Z_MAX m up, with at
    least PERSON_FACES_MIN faces, every mesh under it rendered and seen by the camera. From the
    placed people: at least PEOPLE_MIN in all, a cook at every food stall, BROWSERS_MIN standing
    at stalls, SEATED_MIN seated, GROUPS_MIN groups of 3 to 6. With food: a stool (cpm_seat)
    under every seated patron."""
    persons = roots("cpm_person")
    issues = []
    placed = {}
    n_mesh = 0
    for name, a in L.PEOPLE_ANCHORS.items():
        cands = persons.get(name, [])
        if not cands:
            issues.append("no person at %s" % name)
            continue
        o = cands[0]
        p = o.matrix_world.translation
        dxy, dz = math.hypot(p.x - a.x, p.y - a.y), abs(p.z - a.z)
        if dxy > ANCHOR_XY_MAX or dz > ANCHOR_Z_MAX:
            issues.append("%s is %.2f m across, %.2f m up from its anchor" % (name, dxy, dz))
            continue
        if o.get("cpm_role") != a.role:
            issues.append("%s: role %r, the anchor's is %r" % (name, o.get("cpm_role"), a.role))
            continue
        if a.group and o.get("cpm_group") != a.group:
            issues.append("%s: group %r, the anchor's is %r" % (name, o.get("cpm_group"), a.group))
            continue
        meshes = [c for c in [o] + list(o.children_recursive) if c.type == "MESH"]
        n_mesh += len(meshes)
        hidden = [c.name for c in meshes if c.hide_render or not c.visible_camera]
        if hidden:
            issues.append("%s: %d of %d meshes hidden from render or camera" % (name, len(hidden), len(meshes)))
            continue
        if _faces(o) < PERSON_FACES_MIN:
            issues.append("%s has %d faces < %d" % (name, _faces(o), PERSON_FACES_MIN))
            continue
        placed[name] = a
    extra = sorted(k for k in persons if k not in L.PEOPLE_ANCHORS)
    if extra:
        issues.append("people at unknown anchors: %s" % ", ".join(extra[:5]))
    by = {}
    for a in placed.values():
        by.setdefault(a.role, []).append(a)
    gsize = {}
    for a in by.get("group", []):
        gsize[a.group] = gsize.get(a.group, 0) + 1
    groups = [g for g, n in gsize.items() if GROUP_SIZE[0] <= n <= GROUP_SIZE[1]]
    no_cook = sorted(set(L.stalls_of("food")) - {a.stall for a in by.get("cook", [])})
    if len(placed) < PEOPLE_MIN:
        issues.append("%d people placed < %d" % (len(placed), PEOPLE_MIN))
    if no_cook:
        issues.append("%d food stalls without a cook, e.g. %s" % (len(no_cook), no_cook[0]))
    if len(by.get("browser", [])) < BROWSERS_MIN:
        issues.append("%d standing at stalls < %d" % (len(by.get("browser", [])), BROWSERS_MIN))
    if len(by.get("seated", [])) < SEATED_MIN:
        issues.append("%d seated < %d" % (len(by.get("seated", [])), SEATED_MIN))
    if len(groups) < GROUPS_MIN:
        issues.append("%d groups of %d to %d < %d" % (len(groups), GROUP_SIZE[0], GROUP_SIZE[1], GROUPS_MIN))
    if "food" in env.present:
        stools = roots("cpm_seat")
        for a in by.get("seated", []):
            if not any(math.hypot(s.matrix_world.translation.x - a.x, s.matrix_world.translation.y - a.y) <= SEAT_TOL
                       for s in stools.get(a.seat, [])):
                issues.append("%s: no stool (cpm_seat=%s) under the patron" % (a.name, a.seat))
    if issues:
        return failed("; ".join(issues[:6]) + (" (+%d more)" % (len(issues) - 6) if len(issues) > 6 else ""))
    return passed("%d people at their anchors (%s); %d groups; %d meshes, all rendered"
                  % (len(placed), ", ".join("%s %d" % (r, len(by.get(r, []))) for r in L.ROLES), len(groups), n_mesh))
