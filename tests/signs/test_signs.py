"""signs (T06): every sign slot lit with coloured neon, the holograms animated and periodic,
emission inside the range AGENTS.md gives, names, tags, budgets, sheets and words.

Run: node scripts/test.mjs --module signs
"""
import bpy

from cpm import signs
from cpm.core import anim, font, layout, materials, pixel, scene
from cpm.signs import names, sprites, strokes

SAT_MIN = 0.6
"""The saturation `neon-holo` asks of a tube's emission colour."""
NEON_RANGE = (1.5, 3.0)
"""Emission strength of neon tubes (AGENTS.md: about 1.5 to 3 keeps the colours under AgX)."""
HOLO_RANGE = (1.5, 2.2)
"""The holograms' base emission strength (AGENTS.md: about 1.8)."""
DENY = ("SONY", "NIKE", "COCA", "COKE", "PEPSI", "SANYO", "TOSHIBA", "HITACHI", "SAMSUNG", "APPLE", "INTEL", "NVIDIA",
        "AMD", "ASAHI", "KIRIN", "SAPPORO", "SUNTORY", "NISSIN", "YAMAHA", "HONDA", "TOYOTA", "CASIO", "SEGA", "NINTENDO",
        "PANASONIC", "SHARP", "CANON", "NIKON", "FUJI", "UNIQLO", "LAWSON", "FAMILYMART", "7-ELEVEN", "MCDONALD",
        "KFC", "STARBUCKS", "TSINGTAO", "ATARI", "ARASAKA", "MILITECH", "TYRELL", "WEYLAND", "NAKATOMI", "SHINRA")
"""Real brands (and well-known fictional megacorps) no sign may show."""


def _build():
    ctx = scene.make_ctx("signs")
    signs.build(ctx)
    return ctx


def _mats(o):
    return [s.material for s in getattr(o, "material_slots", []) if s.material]


def _sat(c):
    mx, mn = max(c[:3]), min(c[:3])
    return (mx - mn) / mx if mx > 1e-9 else 0.0


def _emission_colours(mat):
    out = []
    for n in mat.node_tree.nodes:
        if n.type == "EMISSION" and not n.inputs["Color"].is_linked:
            out.append(tuple(n.inputs["Color"].default_value))
    return out


def _strengths(mat):
    """The emission strength of a material's `cpm_emission` over the loop (its keys, or its value)."""
    s = materials.emission_socket(mat)
    if s is None:
        return []
    fc = anim.curve_for(s, "default_value")
    if fc is None:
        return [s.default_value]
    return [fc.evaluate(f) for f in range(anim.FRAME_START, anim.FRAME_END + 1)]


def test_every_sign_slot_has_coloured_neon():
    ctx = _build()
    want = {k for k, s in layout.slots_for("signs").items() if k in layout.SIGN_SLOTS}
    assert len(want) == 54
    lit = {}
    for o in ctx.objects():
        if not o.get("cpm_neon"):
            continue
        slot = o.get("cpm_slot")
        assert slot in layout.SIGN_SLOTS or slot in layout.HOLO_SLOTS, (o.name, slot)
        for m in _mats(o):
            if materials.is_emissive(m) and any(_sat(c) >= SAT_MIN for c in _emission_colours(m)):
                lit.setdefault(slot, []).append(o.name)
    missing = sorted(want - set(lit))
    assert not missing, "slots without coloured neon at frame 1: %s" % missing
    assert not any(layout.SIGN_SLOTS[k].module != "signs" for k in lit), "a slot of another module filled"


def test_holograms_play_their_sheets_and_repeat():
    ctx = _build()
    holos = [o for o in ctx.objects() if o.get("cpm_hologram")]
    assert {o["cpm_slot"] for o in holos} == set(layout.HOLO_SLOTS), sorted(o["cpm_slot"] for o in holos)
    for o in holos:
        m = _mats(o)[0]
        sock = materials.frame_socket(m)
        assert sock is not None, o.name
        fc = anim.curve_for(sock, "default_value")
        assert fc is not None, o.name
        vals = {fc.evaluate(f) for f in range(anim.FRAME_START, anim.FRAME_END + 1)}
        assert len(vals) >= 8, (o.name, len(vals))
        assert max(vals) < m["cpm_hologram_frames"], o.name
        assert anim.is_periodic(sock, "default_value"), o.name
        tex = m.node_tree.nodes.get(materials.NODE_TEX)
        assert tex.inputs["Vector"].is_linked and tex.interpolation == "Closest", o.name
        assert o.visible_shadow is False
        st = sorted(_strengths(m))
        med = st[len(st) // 2]
        # glitch frames dip and surge (0.3x, 1.35x) on purpose; the shimmer stays near the base
        assert HOLO_RANGE[0] * 0.85 <= med <= HOLO_RANGE[1] and st[-1] <= 3.0, (o.name, med, st[-1])
        assert anim.is_periodic(materials.emission_socket(m), "default_value"), o.name


def test_emission_names_lights_and_budgets():
    ctx = _build()
    objs = ctx.objects()
    assert len(objs) > 500
    assert all(o.name.startswith("signs.") for o in objs), [o.name for o in objs if not o.name.startswith("signs.")][:5]
    assert all(c.name == "CPM_signs" for o in objs for c in o.users_collection)
    flick, dead = 0, 0
    for o in objs:
        if o.type == "MESH":
            assert len(o.data.polygons) <= 3000, (o.name, len(o.data.polygons))
            assert not any(p.use_smooth for p in o.data.polygons), o.name
            assert not o.modifiers, o.name
        for m in _mats(o):
            assert m.name.startswith(("signs.", "core.")), m.name
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE":
                    assert n.interpolation == "Closest", (m.name, n.name)
                    im = n.image
                    lim = pixel.SHEET_MAX if im.get("cpm_sprite_sheet") else (pixel.MAX_SIZE, pixel.MAX_SIZE)
                    assert im.size[0] <= lim[0] and im.size[1] <= lim[1], (im.name, tuple(im.size))
                    assert im.name.startswith(("signs.", "core.")), im.name
        if o.get("cpm_neon"):
            for m in _mats(o):
                st = _strengths(m)
                if not st:
                    continue
                on = max(st)
                assert NEON_RANGE[0] <= on <= NEON_RANGE[1], (o.name, m.name, on)
                if len({round(v, 3) for v in st}) > 1:
                    flick += 1
                    assert anim.is_periodic(materials.emission_socket(m), "default_value"), m.name
                    if sum(1 for v in st if v < on * 0.5) > len(st) // 2:
                        dead += 1
    assert flick >= 15, flick
    assert dead >= 3, dead
    lights = [o for o in objs if o.type == "LIGHT"]
    assert len(lights) >= len(layout.slots_for("signs")), len(lights)
    assert all(o.get("cpm_module_light") == "sign_spill" for o in lights)
    for o in lights:
        fc = anim.curve_for(o.data, "energy")
        if fc is not None:
            assert anim.is_periodic(o.data, "energy"), o.name


def test_sheets_are_valid_and_move():
    import numpy as np
    for name, make in sprites.SHEETS.items():
        sh = make()
        s = sh.sheet
        assert s.fw * s.frames <= pixel.SHEET_MAX[0] and s.fh <= pixel.SHEET_MAX[1], name
        assert anim.LOOP_FRAMES % (len(sh.sequence) * sh.hold) == 0, name
        assert sh.glitch and all(g in sh.sequence for g in sh.glitch), name
        a = s.canvas.a
        frames = [a[:, i * s.fw:(i + 1) * s.fw] for i in range(s.frames)]
        seq = sh.sequence
        changes = sum(1 for i in range(len(seq)) if not np.array_equal(frames[seq[i]], frames[seq[(i + 1) % len(seq)]]))
        assert changes >= len(seq) // 3, (name, changes)
        alpha = float(a[..., 3].mean())
        assert 0.05 < alpha < 0.6, (name, alpha)


def test_words_are_invented_and_drawable():
    names.SHOWN.clear()
    _build()
    shown = list(names.SHOWN)
    assert len(shown) > 100
    for w in names.latin_words() + shown:
        up = w.upper()
        for bad in DENY:
            assert bad not in up.replace(" ", ""), (w, bad)
        assert all(font.has_glyph(ch) for ch in w), w
    assert all(strokes.glyph_segments(ch) for ch in font.KANA_CHARS)
