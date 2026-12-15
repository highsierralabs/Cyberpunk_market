"""Loop timing, periodic keyframe writers, seeded flicker patterns, and the F-curve reader.

Every animation in the scene is periodic over LOOP_FRAMES, so frame FRAME_START + LOOP_FRAMES
renders as FRAME_START. The writers below put one loop's keys on [FRAME_START,
FRAME_START + LOOP_FRAMES] (the last key equal to the first) and add a Cycles F-modifier,
so the curve repeats forever with no Python (architecture.md §3, D-03).

A target is anything with `keyframe_insert`: an ID (object, light), or a struct inside one
(a node socket, a light's data). The F-curve lives on the struct's owning ID
(`target.id_data`); for a material's node socket that is the material's node tree.

Blender 5 keeps F-curves in layered actions: `act.layers[0].strips[0].channelbag(
id.animation_data.action_slot).fcurves` (observed at 5.2.2); `fcurves(id)` hides it.

Adapted from Cyberpunk_building (MIT), src/cpb/core/anim.py, 2026-12-14.
"""
import math

FPS = 24
LOOP_FRAMES = 288
FRAME_START = 1
FRAME_END = FRAME_START + LOOP_FRAMES - 1
"""The loop is frames 1 .. 288; frame 289 is frame 1 again."""

FILM_SHOT = 192
FILM_DISSOLVE = 24
FILM_CLOSE = 432
FILM_FRAMES = 9 * FILM_SHOT + FILM_CLOSE
"""The film's timeline (architecture.md §3, "The film"): ten shots of 192 frames overlapping by
24, the closing shot 432, so frames 1 .. 2160 (T10 owns it). Periodic animation carries on
through it; the rain must move over all of it (`rain-and-fog`)."""


def phase(frame):
    """Where a frame is in the loop, in [0, 1): frame 1 -> 0.0, frame 145 -> 0.5."""
    return ((frame - FRAME_START) % LOOP_FRAMES) / LOOP_FRAMES


def loop_frame(frame):
    """The frame in 1 .. 288 that a frame repeats."""
    return FRAME_START + (frame - FRAME_START) % LOOP_FRAMES


def divides(n):
    """True when a period of n frames repeats a whole number of times in the loop."""
    return n > 0 and LOOP_FRAMES % n == 0


def periods():
    """Every period (in frames) that divides the loop."""
    return [n for n in range(1, LOOP_FRAMES + 1) if LOOP_FRAMES % n == 0]


# ----------------------------------------------------------------------------- F-curves


def _channelbag(idb):
    ad = getattr(idb, "animation_data", None)
    if ad is None or ad.action is None:
        return None
    act = ad.action
    if hasattr(act, "fcurves"):  # older API, kept for safety
        return act
    slot = ad.action_slot
    for layer in act.layers:
        for strip in layer.strips:
            try:
                cb = strip.channelbag(slot)
            except (TypeError, RuntimeError):
                cb = None
            if cb is not None:
                return cb
    return None


def fcurves(idb):
    """Every F-curve of an ID's assigned action (Blender 5 layered actions), as a list."""
    cb = _channelbag(idb)
    return list(cb.fcurves) if cb is not None else []


def fcurve(idb, data_path, index=-1):
    """The F-curve of an ID for data_path (and array index, -1 for any), or None."""
    for fc in fcurves(idb):
        if fc.data_path == data_path and (index < 0 or fc.array_index == index):
            return fc
    return None


def drivers(idb):
    """Every driver F-curve of an ID, as a list."""
    ad = getattr(idb, "animation_data", None)
    return list(ad.drivers) if ad is not None else []


def _resolve(target, prop, index):
    idb = target.id_data
    path = target.path_from_id(prop) if target != idb else prop
    return idb, path, index


def curve_for(target, prop, index=-1):
    """The F-curve animating target.prop (index -1 for a scalar), or None."""
    idb, path, idx = _resolve(target, prop, index)
    return fcurve(idb, path, max(idx, 0) if idx >= 0 else -1)


def evaluate(target, prop, frame, index=-1):
    """The animated value of target.prop at a frame (modifiers included), or None if it is
    not animated."""
    fc = curve_for(target, prop, index)
    return None if fc is None else fc.evaluate(frame)


def is_periodic(target, prop, index=-1, tol=1e-6, samples=(1, 37, 100, 145, 211, 288)):
    """True when target.prop evaluates the same at f and f + LOOP_FRAMES for each sample."""
    fc = curve_for(target, prop, index)
    if fc is None:
        return False
    return all(abs(fc.evaluate(f) - fc.evaluate(f + LOOP_FRAMES)) <= tol for f in samples)


# ----------------------------------------------------------------------------- writers


def _set(target, prop, index, value):
    if index >= 0:
        getattr(target, prop)[index] = value
    else:
        setattr(target, prop, value)


def _begin(target, prop, index, first_value, frame):
    """Insert the first key the ordinary way (creates action and slot); return the F-curve."""
    _set(target, prop, index, first_value)
    if index >= 0:
        target.keyframe_insert(prop, index=index, frame=frame)
    else:
        target.keyframe_insert(prop, frame=frame)
    idb, path, _ = _resolve(target, prop, index)
    fc = fcurve(idb, path, index)
    if fc is None:
        raise RuntimeError("no F-curve after keyframe_insert on %s" % path)
    ad = idb.animation_data
    owner = getattr(idb, "name", "anim")
    if ad and ad.action and not ad.action.get("cpm_named"):
        # actions get the owner's name: a material's node tree is named after the material
        for m in _materials_owning(idb):
            owner = m.name
        ad.action.name = owner + ".anim"
        ad.action["cpm_named"] = True
    return fc


def _materials_owning(node_tree):
    try:
        import bpy
    except ImportError:
        return []
    out = []
    for m in bpy.data.materials:
        if getattr(m, "node_tree", None) == node_tree:
            out.append(m)
    for w in bpy.data.worlds:
        if getattr(w, "node_tree", None) == node_tree:
            out.append(w)
    return out


def _finish(fc, interpolation, cyclic=True):
    for k in fc.keyframe_points:
        k.interpolation = interpolation
        if interpolation == "BEZIER":
            k.handle_left_type = "AUTO_CLAMPED"
            k.handle_right_type = "AUTO_CLAMPED"
    if cyclic and not any(m.type == "CYCLES" for m in fc.modifiers):
        fc.modifiers.new("CYCLES")
    fc.update()
    return fc


def stepped(target, prop, values, hold=1, index=-1, start=FRAME_START):
    """Hold each of values for `hold` frames, in order, repeated to fill the loop.

    len(values) * hold must divide LOOP_FRAMES. Keys are CONSTANT and written only where
    the value changes; a closing key at start + LOOP_FRAMES repeats the first. Adds the
    Cycles modifier. Returns the F-curve.
    """
    n = len(values) * hold
    if n == 0 or LOOP_FRAMES % n:
        raise ValueError("len(values) * hold = %d does not divide the loop (%d)" % (n, LOOP_FRAMES))
    seq = [values[(i // hold) % len(values)] for i in range(LOOP_FRAMES)]
    return write_pattern(target, prop, seq, index=index, start=start)


def write_pattern(target, prop, pattern, index=-1, start=FRAME_START):
    """Write a per-frame pattern (a list of LOOP_FRAMES values) as CONSTANT keys where the
    value changes, plus the closing key; adds the Cycles modifier. Returns the F-curve."""
    if len(pattern) != LOOP_FRAMES:
        raise ValueError("a pattern has %d values, not LOOP_FRAMES (%d)" % (len(pattern), LOOP_FRAMES))
    fc = _begin(target, prop, index, float(pattern[0]), start)
    prev = pattern[0]
    for i in range(1, LOOP_FRAMES):
        if pattern[i] != prev:
            fc.keyframe_points.insert(start + i, float(pattern[i]), options={"FAST"})
            prev = pattern[i]
    fc.keyframe_points.insert(start + LOOP_FRAMES, float(pattern[0]), options={"FAST"})
    _set(target, prop, index, float(pattern[0]))
    return _finish(fc, "CONSTANT")


def smooth(target, prop, keys, index=-1, interpolation="BEZIER", start=FRAME_START):
    """Smooth periodic motion through keys: a list of (offset, value), offsets in frames
    from the loop's start in [0, LOOP_FRAMES). A closing key at LOOP_FRAMES repeats the
    first offset's value; handles are auto-clamped and the Cycles modifier makes them
    cyclic, so the seam has no kink. Returns the F-curve."""
    keys = sorted(keys)
    if not keys or keys[0][0] != 0:
        raise ValueError("smooth keys start at offset 0")
    if keys[-1][0] >= LOOP_FRAMES:
        raise ValueError("smooth keys lie in [0, LOOP_FRAMES)")
    fc = _begin(target, prop, index, float(keys[0][1]), start)
    for off, val in keys[1:]:
        fc.keyframe_points.insert(start + off, float(val), options={"FAST"})
    fc.keyframe_points.insert(start + LOOP_FRAMES, float(keys[0][1]), options={"FAST"})
    _set(target, prop, index, float(keys[0][1]))
    return _finish(fc, interpolation)


def wave(target, prop, base, amplitude, cycles=1, index=-1, phase_offset=0.0, keys_per_cycle=8):
    """A sine-like periodic wobble: base + amplitude * sin(2 pi (cycles * t + phase_offset)),
    t the loop phase. `cycles` is a whole number of periods per loop. Returns the F-curve."""
    if cycles < 1 or int(cycles) != cycles:
        raise ValueError("cycles is a whole number >= 1")
    n = int(cycles) * keys_per_cycle
    if LOOP_FRAMES % n:
        raise ValueError("cycles * keys_per_cycle = %d does not divide the loop" % n)
    step = LOOP_FRAMES // n
    keys = [(i * step, base + amplitude * math.sin(2 * math.pi * (cycles * i * step / LOOP_FRAMES + phase_offset)))
            for i in range(n)]
    return smooth(target, prop, keys, index=index)


# ----------------------------------------------------------------------------- flicker

FLICKER_KINDS = ("steady", "buzz", "stutter", "dead", "blink", "surge")


def flicker_pattern(seed, kind="buzz", on=1.0, off=0.05, length=LOOP_FRAMES, rate=None):
    """A seeded per-frame brightness pattern of `length` values (default the loop).

    kinds: "steady" (always on), "buzz" (on, with rare one-to-three-frame dips), "stutter"
    (bursts of fast on/off a few times a loop), "dead" (mostly off, a brief struggle to
    light now and then), "blink" (on and off with period `rate` frames, default 48, which
    must divide the length), "surge" (on with slow brightness steps between 0.7 and 1).
    Values are multiples of `on` (or `off`). The same seed gives the same pattern.
    """
    import random as _r
    rnd = _r.Random(seed)
    p = [on] * length
    if kind == "steady":
        return p
    if kind == "buzz":
        for _ in range(max(1, length // 70)):
            s = rnd.randrange(length)
            for k in range(rnd.randint(1, 3)):
                p[(s + k) % length] = off
        return p
    if kind == "stutter":
        for _ in range(max(1, length // 120)):
            s = rnd.randrange(length)
            for k in range(rnd.randint(6, 16)):
                p[(s + k) % length] = on if rnd.random() < 0.45 else off
        return p
    if kind == "dead":
        p = [off] * length
        for _ in range(max(1, length // 144)):
            s = rnd.randrange(length)
            for k in range(rnd.randint(3, 9)):
                p[(s + k) % length] = on if rnd.random() < 0.5 else off
        return p
    if kind == "blink":
        r = rate or 48
        if length % r:
            raise ValueError("blink rate %d does not divide %d" % (r, length))
        return [on if (i % r) < r // 2 else off for i in range(length)]
    if kind == "surge":
        levels = [0.7, 0.8, 0.9, 1.0]
        cur = 1.0
        for i in range(length):
            if i % 12 == 0:
                cur = rnd.choice(levels)
            p[i] = on * cur
        return p
    raise ValueError("unknown flicker kind %r (one of %s)" % (kind, ", ".join(FLICKER_KINDS)))


def flicker(target, prop, seed, kind="buzz", on=1.0, off=0.05, index=-1):
    """Animate target.prop with `flicker_pattern(seed, kind, on, off)`: stepped keys, periodic.
    Returns the F-curve."""
    return write_pattern(target, prop, flicker_pattern(seed, kind, on, off), index=index)
