"""Named colours of the scene, as sRGB hex, with conversions.

Pixel canvases (`core.pixel`) hold display (sRGB-encoded) values, as a paint program
would; shader inputs in Blender take linear values. So:

- `srgb(name)` gives an (r, g, b) tuple in 0..1, sRGB-encoded: for `Canvas` drawing.
- `linear(name)` gives an (r, g, b) tuple in 0..1, linear: for node sockets and lights.
- `rgba(name, alpha=1.0)` is `linear` with alpha: for colour sockets.

A name may be a key of `COLORS` or a hex string ("#ff2ec4" or "ff2ec4").

Adapted from Cyberpunk_building (MIT), src/cpb/core/palette.py, 2026-12-14.
"""

COLORS = {
    # the night base
    "night_black": "#05060c",
    "night_blue": "#0b0f1f",
    "night_violet": "#161227",
    "sky_glow": "#2a2340",
    "fog_grey": "#6a6f8a",
    # neon set
    "neon_pink": "#ff2ec4",
    "neon_magenta": "#d61aff",
    "neon_cyan": "#19f6ff",
    "neon_blue": "#2a6bff",
    "neon_green": "#39ff7a",
    "neon_yellow": "#ffe14a",
    "neon_orange": "#ff7a1a",
    "neon_red": "#ff2a3a",
    "neon_white": "#e8f4ff",
    # warm interior
    "warm_lamp": "#ffb36b",
    "warm_amber": "#ff9a3c",
    "warm_cream": "#ffe2b8",
    "warm_wood": "#7a4a2a",
    "warm_wood_dark": "#4a2c1a",
    "warm_tile": "#c8a07a",
    # concrete and masonry
    "concrete": "#3a3d46",
    "concrete_dark": "#2a2d36",
    "concrete_light": "#5a5e68",
    "brick": "#5a2a2a",
    "mortar": "#1b1a1f",
    "tile_teal": "#2f5a5a",
    "stain": "#1a1c20",
    # metal
    "steel": "#5c6470",
    "steel_dark": "#30353d",
    "rust": "#6a3a22",
    "paint_green": "#2f4a3a",
    "paint_red": "#6a1f24",
    "asphalt": "#15161b",
    "asphalt_wet": "#0d0e12",
    # skin range (light to dark)
    "skin_1": "#f1c7a3",
    "skin_2": "#d9a37c",
    "skin_3": "#b57a55",
    "skin_4": "#8a5236",
    "skin_5": "#5a3322",
    # cloth range
    "cloth_black": "#1c1c22",
    "cloth_grey": "#4a4c55",
    "cloth_navy": "#1f2a4a",
    "cloth_olive": "#4a4a2a",
    "cloth_red": "#7a1f2a",
    "cloth_yellow": "#c9a227",
    "cloth_white": "#d8d8dc",
    "cloth_denim": "#2d4a6e",
    # food and fire
    "broth": "#c98a3a",
    "noodle": "#e8d28a",
    "chili": "#d42a1a",
    "greens": "#4a8a2a",
    "meat": "#8a3a22",
    "egg": "#f0c040",
    "rice": "#ece6d6",
    "tofu": "#e4dcc0",
    "soy": "#3a1e10",
    "bamboo": "#b8925a",
    "flame_blue": "#3a6aff",
    "flame_orange": "#ff8a1a",
    "coal": "#ff4a10",
    "steam": "#c8ccd8",
    # electronics
    "pcb_green": "#1f5a32",
    "chip_black": "#18181c",
    "copper": "#b87333",
    "solder": "#a8aab0",
    "plastic_beige": "#c8bfa6",
    "screen_green": "#33ff66",
    "screen_amber": "#ffb000",
}

NEON_SET = ("neon_pink", "neon_magenta", "neon_cyan", "neon_blue", "neon_green",
            "neon_yellow", "neon_orange", "neon_red", "neon_white")
SKIN_RANGE = ("skin_1", "skin_2", "skin_3", "skin_4", "skin_5")
CLOTH_RANGE = ("cloth_black", "cloth_grey", "cloth_navy", "cloth_olive", "cloth_red",
               "cloth_yellow", "cloth_white", "cloth_denim")
FOOD_SET = ("broth", "noodle", "chili", "greens", "meat", "egg", "rice", "tofu", "soy", "bamboo")
FIRE_SET = ("flame_blue", "flame_orange", "coal")
PARTS_SET = ("pcb_green", "chip_black", "copper", "solder", "plastic_beige", "screen_green", "screen_amber")


def hex_of(name):
    """The hex string ('#rrggbb', lower case) of a palette name or a hex string."""
    h = COLORS.get(name, name)
    h = h.strip().lower()
    if not h.startswith("#"):
        h = "#" + h
    if len(h) != 7 or any(c not in "0123456789abcdef" for c in h[1:]):
        raise ValueError("not a palette name or a #rrggbb colour: %r" % (name,))
    return h


def srgb(name):
    """(r, g, b) in 0..1, sRGB-encoded (display values): what a `Canvas` stores."""
    h = hex_of(name)
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5))


def to_linear(v):
    """One sRGB-encoded channel value in 0..1 to linear."""
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def to_srgb(v):
    """One linear channel value in 0..1 to sRGB-encoded."""
    v = max(0.0, min(1.0, v))
    return v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def linear(name):
    """(r, g, b) in 0..1, linear: for shader sockets and light colours."""
    return tuple(to_linear(c) for c in srgb(name))


def rgba(name, alpha=1.0):
    """(r, g, b, a), linear, for a colour socket's default_value."""
    return linear(name) + (float(alpha),)


def mix(a, b, t):
    """sRGB-encoded mix of two colours (names or hex), t in 0..1: an (r, g, b) tuple."""
    ca, cb = srgb(a), srgb(b)
    return tuple(x + (y - x) * t for x, y in zip(ca, cb))


def is_warm(rgb):
    """True when an (r, g, b) colour (either encoding) reads warm: red over blue by 0.15."""
    r, g, b = rgb[:3]
    return r >= b + 0.15 and r >= g * 0.9
