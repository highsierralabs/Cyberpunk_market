"""Flames and their motion: rings of low-poly tongues whose colour bands run from a hot core
at the base to a fading tip (blocky, a constant colour ramp up the object's height), each
ring scaled and turned by periodic waves so the tongues lick and sway; their emission and
the flame lights flicker by seeded per-frame patterns. All periodic over the loop
(`core.anim`), keyframed, no Python.

Every flame object and coal bed is tagged `cpm_flame` (counted by `food-stalls`).
"""
import math

import bpy

from cpm.core import anim, materials, palette, scene

from .kit import Batch

BLUE = ((0.0, "#6ab4ff", 1.0), (0.3, "#2a6aff", 0.95), (0.6, "#1a3ae0", 0.7), (0.85, "#10208a", 0.3))
"""A gas flame: white-cyan at the burner, blue, deep blue, gone at the tip."""
ORANGE = ((0.0, "#ffa526", 0.95), (0.3, "#ff6a0a", 0.85), (0.55, "#e83a08", 0.6), (0.8, "#a01a06", 0.3),
          (0.95, "#601006", 0.0))
"""A wok's flare: yellow-white, gold, orange, red, gone (T11: see-through from the middle up,
where it read as opaque cones)."""
EMBER = ((0.0, "#ffd060", 1.0), (0.4, "#ff7a1a", 0.9), (0.75, "#c02a0a", 0.5), (0.92, "#601008", 0.0))
"""Small licks over coals."""


def flame_material(ctx, key, ramp, strength, seed):
    """`food.<key>`: emission coloured by a constant ramp up the object's height (Generated
    Z), see-through where the ramp's alpha falls; its strength flickers (seeded)."""
    name = ctx.name(key)
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    Lk = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    Lk.new(tc.outputs["Generated"], sep.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "CONSTANT"
    els = cr.color_ramp.elements
    while len(els) > 1:
        els.remove(els[-1])
    for i, (pos, col, a) in enumerate(ramp):
        e = els[0] if i == 0 else els.new(pos)
        e.position = pos
        e.color = palette.rgba(col, a)
    Lk.new(sep.outputs["Z"], cr.inputs["Fac"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = materials.NODE_EMISSION
    em.inputs["Strength"].default_value = strength
    Lk.new(cr.outputs["Color"], em.inputs["Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    Lk.new(cr.outputs["Alpha"], mix.inputs[0])
    Lk.new(tr.outputs[0], mix.inputs[1])
    Lk.new(em.outputs[0], mix.inputs[2])
    Lk.new(mix.outputs[0], out.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    m.diffuse_color = palette.rgba(ramp[1][1])
    flicker_pattern_on(em.inputs["Strength"], "default_value", seed, strength, 0.7, 1.2, hold=2)
    return m


def flicker_values(seed, base, lo, hi, hold=2):
    """A per-frame pattern over the loop: a seeded random level in [lo, hi] x base, held
    `hold` frames each (hold divides the loop)."""
    import random
    r = random.Random(seed)
    out = []
    lvl = base
    for i in range(anim.LOOP_FRAMES):
        if i % hold == 0:
            lvl = base * (lo + (hi - lo) * r.random())
        out.append(round(lvl, 4))
    return out


def flicker_pattern_on(target, prop, seed, base, lo=0.7, hi=1.2, hold=2):
    """Write `flicker_values` as stepped keys on target.prop (periodic)."""
    return anim.write_pattern(target, prop, flicker_values(seed, base, lo, hi, hold))


def tongue(b, base, radius, height, width, lean, angle, m):
    """One tongue: a four-sided spike from a small square at base (x, y, z), pushed out
    `radius` from the centre at `angle`, leaning out by `lean` at its tip."""
    bx, by, bz = base
    ca, sa = math.cos(angle), math.sin(angle)
    cx, cy = bx + radius * ca, by + radius * sa
    tx, ty = -sa, ca
    w = width / 2
    v = [(cx + ca * w + tx * w, cy + sa * w + ty * w, bz), (cx - ca * w + tx * w, cy - sa * w + ty * w, bz),
         (cx - ca * w - tx * w, cy - sa * w - ty * w, bz), (cx + ca * w - tx * w, cy + sa * w - ty * w, bz),
         (cx + ca * lean, cy + sa * lean, bz + height)]
    b.poly(v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], m)


def ring(ctx, name, base, radius, n, height, width, lean, m, rng, jitter=0.35, uneven=False, cap=None):
    """A ring of n tongues around base: a flame object, origin at base, tagged cpm_flame.
    uneven (T11): the tongues at random angles (bunched and gapped), radii and leans, so a
    flare licks up rather than standing as an even crown. cap (T11): (ux, uy, reach): a tongue
    turned toward (ux, uy) (the cook) reaches no further than `reach` from the centre, so the
    flare stays out of the cook's work box."""
    b = Batch()
    for i in range(n):
        if uneven:
            a = 2 * math.pi * rng.random()
            r = radius * (0.95 + 0.15 * rng.random())
            ln = lean * (0.85 + 0.45 * rng.random())
            if cap is not None:
                ux, uy, reach = cap
                toward = math.cos(a) * ux + math.sin(a) * uy
                if toward > 0.0:
                    # the tip and the base's corner along the cook's direction stay inside reach
                    r = min(r, (reach - width) / max(toward, 1e-6))
                    ln = max(0.0, min(ln, (reach - width) / max(toward, 1e-6) - r))
        else:
            a = 2 * math.pi * (i + rng.random() * 0.3) / n
            r, ln = radius, lean
        h = height * (1.0 - jitter / 2 + jitter * rng.random())
        tongue(b, base, r, h, width, ln, a, m)
    o = b.obj(ctx, name, origin=base)
    return finish(o, rng)


def strip(ctx, name, p0, p1, n, height, width, m, rng, lean=0.0):
    """A row of n tongues from p0 to p1 (under a griddle, over coals): a flame object, origin
    at the row's middle, tagged cpm_flame."""
    b = Batch()
    for i in range(n):
        t = (i + 0.5) / n
        p = (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, p0[2] + (p1[2] - p0[2]) * t)
        h = height * (0.7 + 0.6 * rng.random())
        tongue(b, p, 0.0, h, width, lean, rng.random() * math.pi, m)
    mid = tuple((a + c) / 2 for a, c in zip(p0, p1))
    o = b.obj(ctx, name, origin=mid)
    return finish(o, rng, sway=0.02)


def finish(o, rng, sway=0.22):
    """Tag a flame object and make it lick: its height pulses three times a second, its width
    breathes, and it sways `sway` radians about the vertical; every wave periodic over the
    loop."""
    scene.tag(o, "cpm_flame", True)
    o.visible_shadow = False
    p = rng.random
    anim.wave(o, "scale", 1.0, 0.28, cycles=36, index=2, phase_offset=p())
    anim.wave(o, "scale", 1.0, 0.10, cycles=18, index=0, phase_offset=p())
    anim.wave(o, "scale", 1.0, 0.10, cycles=12, index=1, phase_offset=p())
    anim.wave(o, "rotation_euler", 0.0, sway, cycles=9, index=2, phase_offset=p())
    return o


def flame_light(ctx, name, loc, energy, color, seed, light_fn):
    """A flickering point light at a fire (its energy keyed per frame)."""
    lo = light_fn(ctx, name, "POINT", loc, energy, color, radius=0.12)
    flicker_pattern_on(lo.data, "energy", seed, energy, 0.6, 1.25, hold=2)
    return lo


def pulse(mat, seed, base, amplitude, cycles=3):
    """A slow glow on a 'glow' material's Emission Strength (coals breathing)."""
    if mat.get("food_pulsed"):
        return mat
    b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    anim.wave(b.inputs["Emission Strength"], "default_value", base, amplitude, cycles=cycles,
              phase_offset=(seed % 8) / 8.0)
    mat["food_pulsed"] = True
    return mat
