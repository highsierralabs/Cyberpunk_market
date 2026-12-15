"""R5, neon, holograms and a brooding rainy night: `neon-holo`, `rain-and-fog`,
`dark-with-accents`.

Adapted from Cyberpunk_building (MIT), tests/checks/checks_r3.py, 2026-12-14 (its neon,
hologram, atmosphere and darkness cases, merged and moved to this build's targets).
"""
import bpy
import numpy as np

from cpm.core import anim, layout, materials
from cpm_checks import check, failed, luminance, module_objects, passed, points_at, seen_part

HOLO_SEEN = 0.0033
"""The holograms (cpm_hologram) hidden from the holograms camera at check size move its mean
luma by at least this: a third of the 0.0098 they moved at 8f130ba, over five times SEEN_NOISE
(plans/T00-foundation.md D15). Holograms at 5 to 15% opacity moved it by 0.0005 (F06)."""
RAIN_SEEN = 0.0028
"""The rain (cpm_rain) hidden from the hero camera at check size moves its mean luma by at least
this: five times SEEN_NOISE, over a third (0.0025) of the 0.0075 it moved at 8f130ba
(plans/T00-foundation.md D15). Fully transparent streaks moved it by 0.0001 (F07)."""
NEON_SLOTS_MIN = 40
"""Sign slots filled with coloured neon (architecture.md §5: at least 40 neon signs)."""
NEON_SATURATION_MIN = 0.6
"""A neon tube counts when its emission colour's saturation ((max - min) / max of the linear
RGB) is at least this; a white tube does not (the neighbour's planted-fault run: every tube
white passed a looser case)."""
HOLO_MIN = 6
FOG_DENSITY_MIN = 0.005
UNARY_MATH = {"SQRT", "INVERSE_SQRT", "ABSOLUTE", "EXPONENT", "SIGN", "ROUND", "FLOOR", "CEIL", "TRUNC", "FRACT",
              "SINE", "COSINE", "TANGENT", "ARCSINE", "ARCCOSINE", "ARCTANGENT", "SINH", "COSH", "TANH",
              "RADIANS", "DEGREES"}
TERNARY_MATH = {"MULTIPLY_ADD", "COMPARE", "SMOOTH_MIN", "SMOOTH_MAX", "WRAP"}
RAIN_POINTS_MIN = 50
RAIN_MOVES_MIN = 1e-3
FILM_END = 9 * (anim.FILM_SHOT - anim.FILM_DISSOLVE) + anim.FILM_CLOSE
"""The film's last frame, 1944: ten shots overlapping by nine dissolves. `anim.FILM_FRAMES`
(2160) counts the rendered clip frames, the overlaps twice, and is not the film's length."""
RAIN_PROBES = ((1, 8), (1081, 1088), (FILM_END - 7, FILM_END))
"""The rain is compared 7 frames apart at the film's start, middle and end, frames 1-8,
1081-1088 and 1937-1944 (the film's last frames): it must fall through the whole timeline, not
only the loop. Until review round 1 (finding 9) the end probe read 2153-2160, after the film."""
MEDIAN_LUM_MAX = 0.12
ACCENT_SHARE_MIN = 0.01
ACCENT_VALUE = 0.5
ACCENT_SATURATION = 0.5


def _mats(o):
    return [s.material for s in getattr(o, "material_slots", []) if s.material]


def _animated_emission(mat):
    s = materials.emission_socket(mat)
    if s is None:
        return False
    fc = anim.curve_for(s, "default_value")
    if fc is None:
        return False
    return len({round(fc.evaluate(f), 4) for f in range(anim.FRAME_START, anim.FRAME_END + 1)}) > 1


def _saturation(c):
    mx, mn = max(c[:3]), min(c[:3])
    return (mx - mn) / mx if mx > 1e-9 else 0.0


def _emission_saturation(mat):
    """The highest saturation of the material's emission colours (Emission nodes, and
    Principled BSDFs with an emission strength), unlinked colours only; 0.0 when none."""
    best = 0.0
    if mat is None or mat.node_tree is None:
        return best
    for n in mat.node_tree.nodes:
        if n.type == "EMISSION":
            c = n.inputs["Color"]
        elif n.type == "BSDF_PRINCIPLED" and (n.inputs["Emission Strength"].is_linked
                                               or n.inputs["Emission Strength"].default_value > 0.5):
            c = n.inputs["Emission Color"]
        else:
            continue
        if not c.is_linked:
            best = max(best, _saturation(c.default_value))
    return best


def _reads(sock):
    """False when sock is an input its node ignores: a muted node, or a Math node input past
    the ones its operation uses (FLOOR reads input 0 only)."""
    n = sock.node
    if n.mute:
        return False
    if n.type == "MATH":
        idx = list(n.inputs).index(sock)
        used = 1 if n.operation in UNARY_MATH else 3 if n.operation in TERNARY_MATH else 2
        return idx < used
    return sock.enabled


def _index_reaches_texture(out_sock, limit=40):
    """True when a chain of links from the frame index's output, through inputs their nodes
    read, ends at an image texture node's Vector input (so the index moves the sprite)."""
    seen, todo = set(), [out_sock]
    while todo and len(seen) < limit:
        s = todo.pop()
        for ln in s.links:
            if ln.is_muted or not _reads(ln.to_socket):
                continue
            n = ln.to_node
            if n.type == "TEX_IMAGE" and ln.to_socket.name == "Vector":
                return True
            if n.name in seen:
                continue
            seen.add(n.name)
            todo.extend(o for o in n.outputs if o.is_linked)
    return False


@check("neon-holo", req="R5", needs=("signs",), partial=("ends",))
def neon_holo(env):
    """Coloured neon (cpm_neon objects with an emissive material whose emission colour has a
    saturation of at least NEON_SATURATION_MIN) fills at least NEON_SLOTS_MIN of the layout's
    sign slots (their cpm_slot), and at least one neon flickers (its emission keyed, changing
    over the loop). At least HOLO_MIN holograms (cpm_hologram), each with a material whose
    frame index (`cpm_frame`) takes two values or more over the loop, repeats after it, and
    reaches the sprite sheet through inputs its nodes read. The holograms are seen: hidden, they
    move the holograms camera's mean luma by at least HOLO_SEEN (`seen_part`; not run, and said,
    without that camera)."""
    issues = []
    neon = [o for o in bpy.data.objects if o.get("cpm_neon") and any(materials.is_emissive(m) for m in _mats(o))]
    coloured = [o for o in neon if any(materials.is_emissive(m) and _emission_saturation(m) >= NEON_SATURATION_MIN
                                       for m in _mats(o))]
    slots = {o.get("cpm_slot") for o in coloured if o.get("cpm_slot") in layout.SIGN_SLOTS}
    flick = [o for o in neon if any(_animated_emission(m) for m in _mats(o))]
    if len(slots) < NEON_SLOTS_MIN:
        issues.append("coloured neon (saturation >= %.1f) in %d sign slots < %d; %d of %d emissive tubes coloured"
                      % (NEON_SATURATION_MIN, len(slots), NEON_SLOTS_MIN, len(coloured), len(neon)))
    if not flick:
        issues.append("no neon flickers")
    holos = [o for o in bpy.data.objects if o.get("cpm_hologram")]
    good = 0
    for o in holos:
        socks = [s for s in (materials.frame_socket(m) for m in _mats(o)) if s is not None]
        if not socks:
            issues.append("%s has no frame index" % o.name)
            continue
        if not _index_reaches_texture(socks[0]):
            issues.append("%s: frame index does not reach the sprite sheet's Vector" % o.name)
            continue
        fc = anim.curve_for(socks[0], "default_value")
        if fc is None:
            issues.append("%s: frame index not animated" % o.name)
            continue
        if len({fc.evaluate(f) for f in range(anim.FRAME_START, anim.FRAME_END + 1)}) < 2:
            issues.append("%s: frame index constant" % o.name)
            continue
        if not all(abs(fc.evaluate(f) - fc.evaluate(f + anim.LOOP_FRAMES)) < 1e-6 for f in (1, 50, 144, 200, 288)):
            issues.append("%s: frame index does not repeat after the loop" % o.name)
            continue
        good += 1
    if good < HOLO_MIN:
        issues.insert(0, "%d animated holograms < %d" % (good, HOLO_MIN))
    issue, note, quals = seen_part(env, "holograms", "holograms", holos, HOLO_SEEN)
    if issue:
        issues.insert(0, issue)
    if issues:
        return failed("; ".join(issues[:6]))
    return passed("%d neon objects (%d coloured) in %d sign slots, %d flickering; %d holograms animated%s"
                  % (len(neon), len(coloured), len(slots), len(flick), good, "; " + note if note else ""), quals)


def _has_volume(o):
    for m in _mats(o):
        out = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None) if m.node_tree else None
        if out is not None and out.inputs["Volume"].is_linked:
            return True
    return False


def _fog_density(o):
    """The densest density of the object's Principled Volume: its Density value, or, when a
    Multiply feeds it, the product of the Multiply's constant inputs (the linked factor is a
    0..1 mask). None when it cannot be read."""
    best = None
    for m in _mats(o):
        for n in (m.node_tree.nodes if m.node_tree else []):
            if n.type != "PRINCIPLED_VOLUME":
                continue
            d = n.inputs["Density"]
            if not d.is_linked:
                v = float(d.default_value)
            else:
                src = d.links[0].from_node
                if src.type != "MATH" or src.operation != "MULTIPLY":
                    continue
                consts = [float(i.default_value) for i in list(src.inputs)[:2] if not i.is_linked]
                if not consts:
                    continue
                v = 1.0
                for c in consts:
                    v *= c
            best = v if best is None else max(best, v)
    return best


@check("rain-and-fog", req="R5", needs=("atmos",), partial=("alley",))
def rain_and_fog(env):
    """A fog volume (cpm_fog with a volume material) at least FOG_DENSITY_MIN dense at its
    densest; rain (cpm_rain) of at least RAIN_POINTS_MIN points that moves over 7 frames at the
    film's start, middle and end (RAIN_PROBES: frames 1-8, 1081-1088 and the film's last,
    1937-1944) and is seen: hidden, it moves the hero camera's
    mean luma by at least RAIN_SEEN (`seen_part`; not run, and said, without that camera); with
    alley, a wet ground material (`materials.wet_ground`, marked cpm_wet) on the alley's floor."""
    issues = []
    fog = [o for o in bpy.data.objects if o.get("cpm_fog") and _has_volume(o)]
    if not fog:
        issues.append("no fog volume (cpm_fog with a volume material)")
    dens = {}
    for o in fog:
        d = dens[o.name] = _fog_density(o)
        if d is None:
            issues.append("%s: density not readable" % o.name)
        elif d < FOG_DENSITY_MIN:
            issues.append("%s: density %.5f < %.3f" % (o.name, d, FOG_DENSITY_MIN))
    rain = [o for o in bpy.data.objects if o.get("cpm_rain")]
    if not rain:
        issues.append("no rain (cpm_rain)")
    moved = []
    for f0, f1 in RAIN_PROBES if rain else ():
        a, b = points_at(rain, f0), points_at(rain, f1)
        for r in rain:
            pa, pb = a[r.name], b[r.name]
            if len(pa) < RAIN_POINTS_MIN or pa.shape != pb.shape:
                issues.append("%s at frame %d: %d points, or a count that changes" % (r.name, f0, len(pa)))
                continue
            m = float(np.abs(pa - pb).mean())
            moved.append(m)
            if m < RAIN_MOVES_MIN:
                issues.append("%s does not move at frame %d (%.5f m in 7 frames)" % (r.name, f0, m))
    bpy.context.scene.frame_set(anim.FRAME_START)
    issue, note, quals = seen_part(env, "rain", "hero", rain, RAIN_SEEN)
    if issue:
        issues.insert(0, issue)
    if "alley" in env.present:
        wet = [o for o in module_objects("alley") if any(m.get("cpm_wet") for m in _mats(o))]
        if not wet:
            issues.append("no wet ground material in the alley")
    if issues:
        return failed("; ".join(issues[:6]))
    return passed("%d fog volumes (densest %s), %d rain objects moving over frames %s (the film ends at %d; least %.3f m "
                  "in 7 frames)%s"
                  % (len(fog), ", ".join("%.3f" % v for v in dens.values() if v is not None), len(rain),
                     ", ".join("%d-%d" % p for p in RAIN_PROBES), FILM_END, min(moved), "; " + note if note else ""), quals)


@check("dark-with-accents", req="R5", needs=("atmos", "signs"), kind="picture", scope="scene")
def dark_with_accents(env):
    """The hero picture (cpm_shot=hero, else the layout's hero view) at check size: median
    luminance at most MEDIAN_LUM_MAX and at least ACCENT_SHARE_MIN of its pixels bright and
    saturated (max channel >= ACCENT_VALUE, saturation >= ACCENT_SATURATION), display values."""
    cam, q = env.shot_camera("hero", "hero")
    a = env.render("shot_hero" if q is None else "shot_hero_view", cam)[..., :3]
    lum = luminance(a)
    med = float(np.median(lum))
    mx, mn = a.max(axis=2), a.min(axis=2)
    sat = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
    share = float(((mx >= ACCENT_VALUE) & (sat >= ACCENT_SATURATION)).mean())
    issues = []
    if med > MEDIAN_LUM_MAX:
        issues.append("median luminance %.3f > %.2f" % (med, MEDIAN_LUM_MAX))
    if share < ACCENT_SHARE_MIN:
        issues.append("bright saturated share %.4f < %.2f" % (share, ACCENT_SHARE_MIN))
    if issues:
        return failed("; ".join(issues))
    return passed("median luminance %.3f, accents %.1f%%" % (med, share * 100), [q] if q else [])
