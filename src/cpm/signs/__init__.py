"""T06: neon signs, blade signs and hologram advertisements in the layout's sign and
hologram slots (`core.layout.slots_for("signs")`).

`build(ctx)` fills every slot by its kind:

- `wall_<s|n>_aNN`, over a stall above its awning: the stall's word in tubes with a neon
  shape of what it sells, or a lit box with a neon rim, or a line of invented glyphs; a
  painted-metal backing whose texture carries the tubes' stepped glow.
- `blade_<s|n>_NN`, projecting over the alley: a two-faced blade of stacked glyphs with a
  rim, some with a shape stacked under the glyphs; brackets to the face.
- `wall_<s|n>_bNN`, on the second and third storeys: a big shape (bowl, fish, chip, cat,
  arrow...) with a word, or a lit box.
- `banner_<s|n>_N`, high on the faces: a column of big invented glyphs and a column of
  small Latin letters.
- `holo_*`: a sprite-sheet hologram (`sprites`) with a projector, a ray-textured beam, a spot
  up the beam and a coloured light down onto the ground.

Colours and flicker kinds come from shuffled decks (`deck`). Neon objects carry `cpm_neon`
and `cpm_slot`; holograms `cpm_hologram` and `cpm_slot`; lights `cpm_module_light=sign_spill`.
Every word is invented (`names`).
"""
import math

from mathutils import Vector

from cpm.core import layout, materials, pixel
from . import deck, names, parts, sprites, strokes
from .deck import Deck
from .parts import Frame

LIT_DEPTH = 0.62
"""A lit box's field is its colour scaled so its brightest channel is this (sRGB): a deep
colour that stays saturated under AgX (a full-bright field read pastel, 2026-12-14)."""


class _State:
    """The decks and counters of one build."""

    def __init__(self, ctx):
        self.colours = Deck(deck.NEON_COLOURS, ctx.child_rng("colours"))
        self.flicker = Deck(deck.SIGN_FLICKER, ctx.child_rng("flicker"))
        self.letters = Deck(deck.LETTER_FLICKER, ctx.child_rng("letters"))
        self.styles_a = Deck((("tubes", 5), ("lightbox", 3), ("kana", 2)), ctx.child_rng("styles_a"))
        self.styles_b = Deck((("shape", 4), ("lightbox", 2), ("arrow", 2)), ctx.child_rng("styles_b"))
        self.styles_blade = Deck((("stack", 3), ("stack_shape", 3), ("latin", 2)), ctx.child_rng("styles_blade"))
        self.upper = Deck([(w, 1) for w in names.UPPER_WORDS], ctx.child_rng("upper"))
        self.invented = Deck([(w, 1) for w in names.INVENTED], ctx.child_rng("invented"))
        self.blade_words = Deck([(w, 1) for w in names.BLADE_WORDS], ctx.child_rng("blade_words"))
        self.rng = ctx.child_rng("signs")
        self.seed = 1000
        self.last_colour = None

    def next_seed(self):
        self.seed += 7
        return self.seed

    def colour(self):
        c = self.colours.draw(avoid=(self.last_colour,))
        self.last_colour = c
        return c

    def sign_flicker(self):
        k = self.flicker.draw()
        return (k, self.next_seed())

    def letter_flicker(self, text):
        k = self.letters.draw()
        idx = [i for i, ch in enumerate(text) if ch != " "]
        if k == "none" or len(idx) < 3:
            return {}
        return {self.rng.choice(idx[1:]): (k, self.next_seed())}


def _stall_of(slot):
    """The stall a wall_*_a sign stands over (named in its note; else the nearest)."""
    note = slot.note
    if "over " in note:
        name = note.split("over ", 1)[1].split(",", 1)[0].strip()
        if name in layout.STALL_SLOTS:
            return layout.STALL_SLOTS[name]
    side = "south" if slot.center[1] < 0 else "north"
    return min((s for s in layout.STALL_SLOTS.values() if s.side == side), key=lambda s: abs(s.cx - slot.center[0]))


def _fit_cell(text, width, height, vertical=False, gap=1.5, most=0.08):
    """The largest cell (metres) that fits a text block in width x height."""
    w, h = strokes.text_extent(text, vertical, gap)
    return min(most, width / max(w, 1.0), height / max(h, 1.0))


def _radius(cell):
    return max(0.011, min(0.03, cell * 0.27))


def _printed(text, w_m, h_m, bg, fg, sub=None, sub_col=None, texel=1.0 / 48):
    """A lit box's printed face: a colour field with a dark border, the text in big pixel
    letters, an optional second line. Returns the canvas."""
    tw, th = max(16, min(256, int(round(w_m / texel)))), max(8, min(256, int(round(h_m / texel))))
    r, g, b, _ = pixel.color(bg)
    k = LIT_DEPTH / max(r, g, b, 1e-6)
    c = pixel.Canvas(tw, th, (r * k, g * k, b * k, 1.0)).noise(0.06, seed=len(text) * 7 + tw)
    c.rect(0, 0, tw, th, "#0a0a10", outline=True)
    c.rect(1, 1, tw - 2, th - 2, "#2a0a1a", outline=True)
    lines = [text] + ([sub] if sub else [])
    room_h = th - 6
    scale = 1
    for s in range(6, 0, -1):
        wmax = pixel.text_size(text, s)[0]
        hsum = 7 * s + (7 * max(1, s // 2) + 2 if sub else 0)
        if wmax <= tw - 6 and hsum <= room_h:
            scale = s
            break
    ww, hh = pixel.text_size(text, scale)
    sub_scale = max(1, scale // 2)
    total = hh + ((7 * sub_scale + 2) if sub else 0)
    y = (th - total) // 2
    c.text(names.say(text), (tw - ww) // 2 + 1, y + 1, (0.0, 0.0, 0.0, 0.5), scale=scale)
    c.text(text, (tw - ww) // 2, y, fg, scale=scale)
    if sub:
        sw, _ = pixel.text_size(sub, sub_scale)
        c.text(names.say(sub), (tw - sw) // 2, y + hh + 2, sub_col or fg, scale=sub_scale)
    return c


# ----------------------------------------------------------------------------- wall signs over the stalls


def wall_a(ctx, st, slot):
    fr = Frame.of(slot)
    W, H = slot.size
    stall = _stall_of(slot)
    sub = stall.sub
    col = st.colour()
    acc = deck.accent(col)
    style = st.styles_a.draw()
    key = slot.name
    depth = 0.12
    front = parts.wall_box(ctx, fr, key + "_box", (W, depth, H), (0.0, 0.0), "black")
    tw = front + 0.035
    flick = st.sign_flicker()
    runs = []
    word = st.rng.choice(names.STALL_WORDS.get(sub, ("OPEN",)))
    if style == "lightbox":
        bg = col
        name = st.invented.draw()
        face = _printed(name, W - 0.1, H - 0.1, bg, "#120814", sub=word, sub_col=acc)
        parts.lit_face(ctx, fr, key, (W - 0.1, H - 0.1), (0.0, 0.0), front + 0.002, face)
        o, segs = parts.neon_loop(ctx, fr, slot.name, key + "_rim", -W / 2 + 0.03, -H / 2 + 0.03, W / 2 - 0.03,
                                  H / 2 - 0.03, front + 0.03, 0.016, acc, flicker=flick)
    elif style == "kana":
        text = names.kana(st.next_seed(), 3 if W < 2.1 else 4)
        cell = _fit_cell(text, W - 0.3, H - 0.2, most=0.075)
        w_t, h_t = strokes.text_extent(text)
        objs, segs = parts.neon_text(ctx, fr, slot.name, key, text, (-w_t * cell / 2, h_t * cell / 2), cell, tw,
                                     _radius(cell), col, flicker=flick, letters=st.letter_flicker(text))
        runs.append((segs, col))
        o, rs = parts.neon_loop(ctx, fr, slot.name, key + "_rim", -W / 2 + 0.05, -H / 2 + 0.05, W / 2 - 0.05,
                                H / 2 - 0.05, tw - 0.01, 0.012, acc, chamfer=0.08)
        runs.append((rs, acc))
    else:
        icon = names.STALL_ICON.get(sub, "arrow")
        s = H - 0.18
        cell = _fit_cell(word, W - 0.24 - s - 0.08, H - 0.2, most=0.07)
        if cell < 0.035:
            word = word.split(" ")[-1]
            cell = _fit_cell(word, W - 0.24 - s - 0.08, H - 0.2, most=0.07)
        w_t, h_t = strokes.text_extent(word)
        u_icon = -W / 2 + 0.1
        u_text0 = u_icon + s + 0.08
        u_text = u_text0 + ((W / 2 - 0.1) - u_text0 - w_t * cell) / 2
        objs, segs = parts.neon_text(ctx, fr, slot.name, key, word, (u_text, h_t * cell / 2), cell, tw, _radius(cell),
                                     col, flicker=flick, letters=st.letter_flicker(word))
        runs.append((segs, col))
        so, sruns = parts.neon_shape(ctx, fr, slot.name, key + "_icon", icon, (u_icon, s / 2, s, s), tw, 0.016, acc,
                                     col)
        runs += sruns
    if runs:
        parts.halo_panel(ctx, fr, key, (W, H), (0.0, 0.0), front + 0.002, runs, texel=0.025, kind="black")
        parts.clips(ctx, fr, key + "_clips", parts.clip_points(runs[0][0], 0.16), front, tw - 0.012, 0.022)
    side = 1 if st.rng.random() < 0.5 else -1
    parts.transformer(ctx, fr, key, (side * (W / 2 + 0.2), 0.05, -0.05 + 0.1), size=(0.22, 0.16, 0.26),
                      conduit_to=-H / 2 - 0.5)
    parts.spill_light(ctx, key, fr.p(0.0, -0.15, 0.55), col, 14.0 * W / 2.6,
                      radius=0.4, flicker=flick)


# ----------------------------------------------------------------------------- blades


def _blade_face(ctx, st, slot, fr, key, W, H, text, col, acc, flick, letters, style, icon, w_front):
    """One face of a blade: the stacked glyphs (and a shape under them), the rim, the halo."""
    runs = []
    margin = 0.14
    tw = w_front + 0.035
    top = H / 2 - margin
    bottom = -H / 2 + margin
    shape_h = 0.0
    if style == "stack_shape":
        shape_h = min(W - 2 * margin, 0.8)
    room = (top - bottom) - (shape_h + 0.12 if shape_h else 0.0)
    cell = _fit_cell(text, W - 2 * margin - 0.1, room, vertical=True, most=0.11)
    _, h_t = strokes.text_extent(text, vertical=True)
    v_top = top - (room - h_t * cell) / 2
    objs, segs = parts.neon_text(ctx, fr, slot.name, key, text, (0.0, v_top), cell, tw, _radius(cell), col,
                                 flicker=flick, letters=letters, vertical=True)
    runs.append((segs, col))
    if shape_h:
        s = shape_h
        so, sruns = parts.neon_shape(ctx, fr, slot.name, key + "_icon", icon, (-s / 2, bottom + s, s, s), tw, 0.018,
                                     acc, col)
        runs += sruns
        o, ds = parts.neon_line(ctx, fr, slot.name, key + "_div", [(-W / 2 + 0.1, bottom + s + 0.07),
                                                                   (W / 2 - 0.1, bottom + s + 0.07)], tw - 0.01, 0.01,
                                acc)
        runs.append((ds, acc))
    o, rs = parts.neon_loop(ctx, fr, slot.name, key + "_rim", -W / 2 + 0.05, -H / 2 + 0.05, W / 2 - 0.05, H / 2 - 0.05,
                            tw - 0.01, 0.014, acc, chamfer=0.1)
    runs.append((rs, acc))
    parts.halo_panel(ctx, fr, key, (W, H), (0.0, 0.0), w_front + 0.002, runs, texel=max(0.025, cell / 2),
                     kind="navy" if st.rng.random() < 0.4 else "black")


def blade(ctx, st, slot):
    fr = Frame.of(slot)
    W, H = slot.size
    D = 0.24
    key = slot.name
    col = st.colour()
    acc = deck.accent(col)
    style = st.styles_blade.draw()
    if style == "latin":
        text = st.blade_words.draw()
    else:
        text = names.kana(st.next_seed(), st.rng.choice((3, 4, 4, 5)) if style == "stack" else st.rng.choice((3, 3, 4)))
    icon = st.rng.choice(("bowl", "fish", "cup", "chip", "cat", "flame", "dumpling", "bolt", "skewer"))
    flick = st.sign_flicker()
    letters = st.letter_flicker(text)
    fr.box(ctx, key + "_body", (W, D, H), (0.0, 0.0, -D / 2), parts.backing_material(ctx, "black"))
    for s, v in (("top", H / 2 + 0.04), ("bottom", -H / 2 - 0.04)):
        fr.box(ctx, key + "_cap_" + s, (W + 0.06, D + 0.06, 0.08), (0.0, v, -D / 2), parts.steel(ctx))
    _blade_face(ctx, st, slot, fr, key + "_f", W, H, text, col, acc, flick, letters, style, icon, 0.0)
    back = fr.flipped(D)
    _blade_face(ctx, st, slot, back, key + "_b", W, H, text, col, acc, flick, letters, style, icon, 0.0)
    # brackets from the blade's wall-side edge to the face, and a feed cable
    s = 1.0 if slot.center[1] < 0 else -1.0
    edge_u = s * W / 2
    gap = layout.ALLEY_Y - (abs(slot.center[1]) + W / 2)
    for k, v in enumerate((H / 2 - 0.3, 0.0, -H / 2 + 0.3)):
        a = fr.p(edge_u, v, -D / 2)
        b = fr.p(edge_u + s * (gap + 0.02), v, -D / 2)
        parts.bracket_arm(ctx, "%s_arm_%d" % (key, k), a, b, 0.035)
        if k < 2:
            parts.bracket_arm(ctx, "%s_brace_%d" % (key, k), fr.p(edge_u + s * (gap + 0.02), v - 0.3, -D / 2),
                              fr.p(edge_u, v - 0.02, -D / 2), 0.02)
    parts.cable(ctx, key + "_cable", fr.p(edge_u - s * 0.1, H / 2 + 0.08, -D / 2),
                fr.p(edge_u + s * (gap + 0.02), H / 2 + 0.6, -D / 2), 0.12)
    parts.spill_light(ctx, key + "_f", fr.p(0.0, 0.0, 0.7), col, 18.0, radius=0.5, flicker=flick)
    parts.spill_light(ctx, key + "_b", fr.p(0.0, 0.0, -D - 0.7), col, 10.0, radius=0.5, flicker=flick)


# ----------------------------------------------------------------------------- upper wall signs


def wall_b(ctx, st, slot):
    fr = Frame.of(slot)
    W, H = slot.size
    key = slot.name
    col = st.colour()
    acc = deck.accent(col)
    style = st.styles_b.draw()
    word = st.upper.draw()
    flick = st.sign_flicker()
    front = parts.wall_box(ctx, fr, key + "_box", (W, 0.16, H), (0.0, 0.0), "steel" if st.rng.random() < 0.5 else "black")
    tw = front + 0.04
    runs = []
    if style == "lightbox":
        kn = names.kana(st.next_seed(), 4)
        face = _printed(word, W - 0.12, H - 0.12, col, "#100612", sub=kn, sub_col="#1a0820")
        parts.lit_face(ctx, fr, key, (W - 0.12, H - 0.12), (0.0, 0.0), front + 0.002, face)
        parts.neon_loop(ctx, fr, slot.name, key + "_rim", -W / 2 + 0.03, -H / 2 + 0.03, W / 2 - 0.03, H / 2 - 0.03,
                        front + 0.035, 0.02, acc, flicker=flick)
        light_col = col
    else:
        if style == "arrow":
            icon = "arrow"
        elif word == "NEKO":
            icon = "cat"
        else:
            icon = st.rng.choice(("bowl", "fish", "chip", "cat", "cup", "bolt", "disk", "screen", "flame"))
        s = H - 0.2
        u_icon = -W / 2 + 0.12
        kn = names.kana(st.next_seed(), 3)
        top_h = (H - 0.2) * 0.64
        cell = _fit_cell(word, W - 0.36 - s - 0.1, top_h, most=0.085)
        w_t, h_t = strokes.text_extent(word)
        u0 = u_icon + s + 0.1
        u_text = u0 + ((W / 2 - 0.12) - u0 - w_t * cell) / 2
        v_top = H / 2 - 0.1
        objs, segs = parts.neon_text(ctx, fr, slot.name, key, word, (u_text, v_top), cell, tw, _radius(cell), col,
                                     flicker=flick, letters=st.letter_flicker(word))
        runs.append((segs, col))
        parts.clips(ctx, fr, key + "_clips", parts.clip_points(segs, 0.2), front, tw - 0.015, 0.026)
        c2 = _fit_cell(kn, W - 0.36 - s - 0.1, (H - 0.2) * 0.3, most=0.05)
        w2, h2 = strokes.text_extent(kn)
        objs, segs2 = parts.neon_text(ctx, fr, slot.name, key + "_kana", kn,
                                      (u0 + ((W / 2 - 0.12) - u0 - w2 * c2) / 2, -H / 2 + 0.1 + h2 * c2), c2, tw,
                                      _radius(c2), acc)
        runs.append((segs2, acc))
        so, sruns = parts.neon_shape(ctx, fr, slot.name, key + "_icon", icon, (u_icon, s / 2, s, s), tw, 0.022, col if
                                     style != "arrow" else acc, acc if style != "arrow" else col,
                                     flicker=("blink", st.next_seed()) if style == "arrow" else None)
        runs += sruns
        parts.halo_panel(ctx, fr, key, (W, H), (0.0, 0.0), front + 0.002, runs, texel=0.03, kind="black")
        light_col = col
    parts.transformer(ctx, fr, key, (0.0, H / 2 + 0.2, -0.05 + 0.1), size=(0.4, 0.2, 0.25))
    parts.cable(ctx, key + "_cable", fr.p(0.25, H / 2 + 0.15, 0.05), fr.p(0.8, H / 2 - 0.02, front - 0.02), 0.12)
    parts.spill_light(ctx, key, fr.p(0.0, -0.2, 0.8), light_col, 26.0, radius=0.6, flicker=flick)


# ----------------------------------------------------------------------------- banners


def banner(ctx, st, slot):
    fr = Frame.of(slot)
    W, H = slot.size
    key = slot.name
    col = st.colour()
    acc = deck.accent(col)
    flick = ("surge", st.next_seed())
    front = parts.wall_box(ctx, fr, key + "_box", (W, 0.2, H), (0.0, 0.0), "navy")
    tw = front + 0.05
    big = names.kana(st.next_seed(), 5)
    cell = _fit_cell(big, 1.1, H - 0.6, vertical=True, gap=1.2, most=0.24)
    _, h_t = strokes.text_extent(big, True, 1.2)
    u_big = -W / 2 + 0.15 + 2.5 * cell
    objs, segs = parts.neon_text(ctx, fr, slot.name, key, big, (u_big, h_t * cell / 2), cell, tw, _radius(cell) * 1.1,
                                 col, flicker=flick, letters=st.letter_flicker(big), vertical=True, gap=1.2)
    runs = [(segs, col)]
    small = st.rng.choice(("HOTEL", "ROOMS", "OPEN", "MAHJONG", "ARCADE", "LIVE"))
    c2 = _fit_cell(small, 0.5, H - 1.0, vertical=True, gap=2.0, most=0.1)
    _, h2 = strokes.text_extent(small, True, 2.0)
    u_small = W / 2 - 0.15 - 2.5 * c2
    objs, segs2 = parts.neon_text(ctx, fr, slot.name, key + "_latin", small, (u_small, h2 * c2 / 2), c2, tw,
                                  _radius(c2), acc, vertical=True, gap=2.0)
    runs.append((segs2, acc))
    o, rs = parts.neon_loop(ctx, fr, slot.name, key + "_rim", -W / 2 + 0.06, -H / 2 + 0.06, W / 2 - 0.06, H / 2 - 0.06,
                            tw - 0.01, 0.022, acc, chamfer=0.15)
    runs.append((rs, acc))
    parts.halo_panel(ctx, fr, key, (W, H), (0.0, 0.0), front + 0.002, runs, texel=max(0.05, cell / 2), kind="navy")
    for k, v in enumerate((H / 2 - 0.4, -H / 2 + 0.4)):
        for u in (-W / 2 + 0.2, W / 2 - 0.2):
            fr.box(ctx, "%s_bolt_%d_%+.0f" % (key, k, u * 10), (0.08, 0.06, 0.08), (u, v, -0.05 + 0.2 + 0.03),
                   parts.steel(ctx))
    for k, v in enumerate((H / 4, -H / 4)):
        parts.spill_light(ctx, "%s_%d" % (key, k), fr.p(0.0, v, 1.0), col, 45.0, radius=0.8, flicker=flick)


# ----------------------------------------------------------------------------- holograms

HOLO_LOOK = {
    "holo_bowl": (sprites.ORANGE, 1.8, 0.9, 101),
    "holo_koi": (sprites.CYAN, 1.8, 0.85, 102),
    "holo_dancer": (sprites.PINK, 1.5, 0.9, 103),   # T11: 1.8 -> 1.5, it read near pastel (P4)
    "holo_face": (sprites.CYAN, 1.7, 0.85, 104),
    "holo_chip": (sprites.VIOLET, 1.8, 0.9, 105),
    "holo_text": (sprites.PINK, 2.0, 0.95, 106),
    "holo_club": (sprites.MAGENTA, 1.8, 0.9, 107),
    "holo_scroll": (sprites.YELLOW, 1.9, 0.95, 108),
}
"""Each hologram's light colour, emission strength, opacity and shimmer seed."""


def holo(ctx, st, slot):
    kind = slot.name[len("holo_"):]
    sheet = sprites.SHEETS[kind]()
    colour, strength, opacity, seed = HOLO_LOOK[slot.name]
    fr = Frame.of(slot)
    W, H = slot.size
    aspect = sheet.sheet.fw / sheet.sheet.fh
    pw, ph = (W, W / aspect) if W / aspect <= H else (H * aspect, H)
    parts.hologram(ctx, fr, slot.name, kind, sheet, (pw, ph), (0.0, 0.0, 0.0), strength=strength, opacity=opacity,
                   seed=seed)
    pv = -ph / 2 - 0.5
    box, lens = parts.projector(ctx, fr, kind, (0.0, pv, 0.0), colour)
    cone, far = parts.light_cone(ctx, fr, kind, lens, (0.0, 0.0, 0.0), (pw, ph), colour)
    if slot.mount == "span":
        for k, sy in enumerate((-1.0, 1.0)):
            a = fr.p(0.0, pv + 0.13, 0.0)
            wall = (a.x, sy * (layout.ALLEY_Y - 0.05), a.z + 1.6)
            parts.cable(ctx, "%s_hang_%d" % (kind, k), a, wall, 0.35, 0.014)
    else:
        wall_w = -(layout.ALLEY_Y - abs(slot.center[1])) + 0.02
        for k, du in enumerate((-0.18, 0.18)):
            parts.bracket_arm(ctx, "%s_arm_%d" % (kind, k), fr.p(du, pv - 0.1, wall_w), fr.p(du, pv - 0.1, -0.1), 0.035)
        parts.bracket_arm(ctx, "%s_strut" % kind, fr.p(0.0, pv - 1.2, wall_w), fr.p(0.0, pv - 0.14, -0.15), 0.03)
    # a spot up the beam (it lights the rain in it) and a coloured light down to the ground
    centre = fr.p(0.0, 0.0, 0.0)
    half = max((Vector(c) - lens).angle(centre - lens) for c in far)
    parts.spill_light(ctx, kind + "_beam", lens + Vector((0.0, 0.0, 0.05)), colour, 120.0, radius=0.1,
                      kind="SPOT", target=tuple(centre), spot=min(math.radians(160), 2 * half * 1.05))
    down = fr.p(0.0, -ph / 2, 0.4)
    parts.spill_light(ctx, kind + "_down", down, colour, 700.0 if slot.center[2] < 14 else 1100.0, radius=1.0,
                      kind="SPOT", target=(down.x, down.y * 0.5, 0.0), spot=math.radians(110))


def _builder(name):
    """The builder of a slot by its name: wall_<s|n>_aNN, wall_<s|n>_bNN, blade_.., banner_.., holo_.."""
    parts_ = name.split("_")
    if parts_[0] == "wall" and len(parts_) == 3 and parts_[2][:1] in ("a", "b"):
        return wall_a if parts_[2][0] == "a" else wall_b
    for pre, fn in (("blade", blade), ("banner", banner), ("holo", holo)):
        if parts_[0] == pre:
            return fn
    raise KeyError("no builder for sign slot %r" % name)


def build(ctx):
    """Fill every sign and hologram slot of this module."""
    names.SHOWN.clear()
    parts.reset()
    st = _State(ctx)
    for name, slot in layout.slots_for("signs").items():
        _builder(name)(ctx, st, slot)
    return ctx
