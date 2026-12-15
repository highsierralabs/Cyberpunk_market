"""The people's pixel textures and materials, and the decks their outfits are dealt from.

Every material is get-or-create by name (`people.<what>.<pattern>.<hex>`), so two people
in the same colour share one material and one image. Textures are 16 x 16 tiles (8 x 8 for
skin) drawn by numpy through `core.pixel`, sampled Closest, on the box UVs of
`mesh.DENSITY` (64 texels a metre).
"""
import random

import bpy

from cpm.core import materials, palette, pixel

TILE = 16

TOPS = ("cloth_black", "cloth_grey", "cloth_navy", "cloth_olive", "cloth_red", "cloth_denim", "#2a2230",
        "#3a2a24", "#1e3a3a", "#4a2240", "#5a5a62", "#2a3a2a", "#6a3a1a", "#20263a")
"""Tops of the crowd: mostly dark, a few warm or muted colours (sRGB hex or palette names)."""
BRIGHT_TOPS = ("cloth_yellow", "#c23a8a", "#2a8aa0", "#d8d8dc", "#8a2a2a", "#5a3a8a")
"""Brighter tops for raincoats and clubbers."""
BOTTOMS = ("cloth_black", "cloth_denim", "#23252d", "cloth_grey", "#2e2a24", "cloth_olive", "#1a1e2a")
SHOES = ("#16161a", "#2a1d18", "#d8d8dc", "#3a3a40", "#1a1412", "#5a2a2a")
HAIR = ("#141012", "#1e1410", "#2c1a12", "#3a2414", "#5a3a20", "#8a8a90", "#d63a9a", "#2ad0d8", "#e8d8a8",
        "#141012", "#1e1410", "#2c1a12")
"""Hair colours: mostly black and browns, a few dyed (pink, cyan, platinum) and grey."""
APRONS = ("#e8e2d0", "#d8d8dc", "#2a2a30", "#6a1f24", "#c8b890")
CAPS = ("#e8e8ea", "#1c1c22", "#8a1f24", "#e8e8ea", "#2a3a5a")
GLOWS = ("neon_cyan", "neon_pink", "neon_magenta", "neon_green", "neon_yellow", "neon_blue")


def _hx(c):
    return palette.hex_of(c)[1:]


def _image(name, canvas):
    im = bpy.data.images.get(name)
    if im is None:
        im = canvas.to_image(name)
    return im


def fabric_canvas(c, kind, seed, accent=None):
    """A 16 x 16 cloth tile of colour c: plain, denim, stripe, check, knit, rain."""
    cv = pixel.Canvas(TILE, TILE, c)
    base = palette.srgb(c) if isinstance(c, str) else c
    dark = tuple(v * 0.7 for v in base)
    light = tuple(min(1.0, v * 1.25 + 0.03) for v in base)
    if kind == "denim":
        for y in range(TILE):
            for x in range(TILE):
                if (x + y) % 4 == 0:
                    cv.pixel(x, y, dark)
        cv.noise(0.08, seed=seed)
    elif kind == "stripe":
        acc = accent or "#d8d8dc"
        for y in range(0, TILE, 4):
            cv.rect(0, y, TILE, 1, acc)
        cv.noise(0.05, seed=seed)
    elif kind == "check":
        acc = palette.srgb(accent) if accent else dark
        for i in range(0, TILE, 8):
            cv.rect(0, i, TILE, 3, acc + (0.6,))
            cv.rect(i, 0, 3, TILE, acc + (0.6,))
        cv.noise(0.05, seed=seed)
    elif kind == "knit":
        for x in range(0, TILE, 2):
            cv.rect(x, 0, 1, TILE, dark + (0.5,))
        cv.noise(0.06, seed=seed)
    elif kind == "rain":
        cv.rect(0, 0, TILE, 1, light)
        cv.rect(7, 0, 1, TILE, dark)
        cv.noise(0.04, seed=seed)
    else:
        cv.noise(0.07, seed=seed)
        cv.rect(0, TILE - 1, TILE, 1, dark)
    return cv


def cloth(c, kind="plain", accent=None):
    """A cloth material (shared by colour and pattern)."""
    name = "people.cloth.%s.%s%s" % (kind, _hx(c), ("." + _hx(accent)) if accent else "")
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    seed = sum(ord(ch) for ch in name)
    im = _image(name, fabric_canvas(c, kind, seed, accent))
    rough = 0.3 if kind == "rain" else 0.88
    return materials.pixel_surface(name, im, roughness=rough)


def skin(tone):
    """Skin, 8 x 8 texels with a little noise."""
    name = "people.skin.%s" % _hx(tone)
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    cv = pixel.Canvas(8, 8, tone).noise(0.05, seed=sum(map(ord, name)))
    return materials.pixel_surface(name, _image(name, cv), roughness=0.6)


def hair(c):
    """Hair: streaks along the tile's height."""
    name = "people.hair.%s" % _hx(c)
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    base = palette.srgb(c)
    cv = pixel.Canvas(TILE, TILE, c)
    rng = random.Random(name)
    for x in range(TILE):
        if rng.random() < 0.45:
            k = 0.7 if rng.random() < 0.6 else 1.3
            cv.rect(x, rng.randrange(4), 1, TILE, tuple(min(1.0, v * k) for v in base))
    return materials.pixel_surface(name, _image(name, cv), roughness=0.5)


def apron(c):
    """An apron: cloth with a few stains."""
    name = "people.apron.%s" % _hx(c)
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    cv = pixel.Canvas(TILE, TILE, c).noise(0.05, seed=7)
    base = palette.srgb(c)
    stain = tuple(v * 0.72 for v in base)
    cv.dither(stain, 0.08, seed=sum(map(ord, name)))
    cv.rect(0, 0, TILE, 1, tuple(v * 0.8 for v in base))
    return materials.pixel_surface(name, _image(name, cv), roughness=0.9)


def plain(c, rough=0.6, metallic=0.0, tag="plain"):
    """A plain tile with a little noise (shoes, props)."""
    name = "people.%s.%s" % (tag, _hx(c))
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    cv = pixel.Canvas(8, 8, c).noise(0.06, seed=sum(map(ord, name)))
    return materials.pixel_surface(name, _image(name, cv), roughness=rough, metallic=metallic)


def glow(c, strength=3.0):
    """An emissive accent (visor, jacket trim, LED rim): the kit's neon at a low strength."""
    return materials.neon(c, strength, name="people.glow.%s.%g" % (_hx(c), strength))


def screen(c="neon_cyan", strength=2.0, seed=0):
    """A phone's lit screen: a pixel UI on an 8 x 14 tile that glows."""
    name = "people.screen.%s.%d" % (_hx(c), seed)
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    cv = pixel.Canvas(8, 14, "#0a0c14")
    acc = palette.srgb(c)
    rng = random.Random(seed)
    cv.rect(1, 1, 6, 3, tuple(v * 0.8 for v in acc))
    for y in range(5, 13, 2):
        cv.rect(1, y, rng.randint(3, 6), 1, (0.85, 0.9, 0.95))
    cv.rect(5, 12, 2, 1, "neon_pink")
    im = _image(name, cv)
    return materials.pixel_surface(name, im, roughness=0.2, emission_image=im, emission_strength=strength)


def clear_plastic(name="people.umbrella_clear", tint=(0.85, 0.92, 1.0, 1.0), clarity=0.62):
    """See-through plastic for an umbrella: Transparent mixed with a Glossy (AGENTS.md)."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = tint
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.08
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = 1.0 - clarity
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    m.diffuse_color = (0.8, 0.9, 1.0, 0.3)
    return m


def placeholder():
    """The material a shared mesh's slots hold (objects link their own over it)."""
    return materials.plain("people.slot", "#808080")


class Deck:
    """A shuffled deck of options dealt in turn and reshuffled when spent: a mix stays near
    its weights where a seeded draw would clump (AGENTS.md)."""

    def __init__(self, rng, options):
        self.rng = rng
        self.options = list(options)
        self.pile = []

    def deal(self):
        if not self.pile:
            self.pile = list(self.options)
            self.rng.shuffle(self.pile)
        return self.pile.pop()
