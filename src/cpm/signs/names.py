"""Every word the signs and holograms show, in one place, so a test can read them all.

All names are invented for this market (architecture.md §1: no real brand, logo or
recognisable person). Latin words are generic trade words (NOODLE, REPAIR, OPEN) or made-up
names; the katakana-like glyphs come from `core.font.KANA_CHARS`, an invented script.
Pure Python.
"""
from cpm.core import font

INVENTED = ("ZUZU", "MOKKO", "RIBA", "TANKO", "OKORI", "PUKU", "HAZU", "KIMO", "NEBU", "YOZO", "BIRI",
            "GOMO", "TATSU-YA", "KORO", "MIMMO", "OBUN", "ZAKKO", "FUNU", "PIRO", "SOBA-KO")
"""Made-up shop names (none is a real business; checked against the deny list in tests)."""

STALL_WORDS = {
    "wok": ("WOK", "HOT WOK", "FIRE WOK"),
    "steamer": ("BAO", "DUMPLING", "STEAM"),
    "drinks": ("TEA", "DRINKS", "SODA", "BAR"),
    "noodles": ("NOODLE", "RAMEN", "UDON"),
    "grill": ("GRILL", "SKEWER", "YAKI"),
    "fryer": ("FRY", "TEMPURA", "CRISPY"),
    "griddle": ("GRIDDLE", "PANCAKE", "TEPPAN"),
    "chips": ("CHIPS", "IC", "LOGIC"),
    "cables": ("CABLE", "WIRE", "PLUGS"),
    "boards": ("BOARDS", "PCB", "MODS"),
    "drives": ("DRIVES", "DATA", "DISKS"),
    "repair": ("REPAIR", "FIX", "SOLDER"),
    "screens": ("SCREEN", "CRT", "DISPLAY"),
}
"""Generic words for what a stall sells, by its layout sub-kind."""

STALL_ICON = {
    "wok": "flame", "steamer": "dumpling", "drinks": "cup", "noodles": "bowl", "grill": "skewer",
    "fryer": "fish", "griddle": "egg", "chips": "chip", "cables": "plug", "boards": "chip",
    "drives": "disk", "repair": "bolt", "screens": "screen",
}
"""The neon shape that goes beside a stall's word."""

UPPER_WORDS = ("HOTEL", "KARAOKE", "MAHJONG", "OPEN 24H", "PARTS", "BAR", "MASSAGE", "ARCADE", "NEKO", "CAFE",
               "DENKI", "CLINIC", "ROOMS", "LIVE")
"""Generic words for the second-storey signs (wall_*_bNN)."""

BLADE_WORDS = ("RAMEN", "BAR", "HOTEL", "WOK", "TEA", "PARTS", "LIVE", "NEKO", "FIX", "BAO", "SOBA", "SAKE", "DATA",
               "GAMES")
"""Generic words for the blades that carry Latin letters (one each, dealt from a deck)."""

HOLO = {
    "bowl": "ZUZU NOODLE",
    "koi": "KOI GARDEN",
    "dancer": "DANCE",
    "face": "MIRA",
    "face_tag": "SYNC",
    "chip": "NEURO-9",
    "text": "HOT FOOD * OPEN ",
    "club": "DANCE TIL DAWN",
    "scroll": "MENU",
}
"""The holograms' Latin words (invented names and generic words)."""


def kana(seed, n):
    """n invented katakana-like glyphs, stable for a seed."""
    return font.kana(n, seed=seed)


SHOWN = []
"""Every string drawn or bent into tubes during a build, in order (the deny-list test reads
it). `say` appends to it."""


def say(text):
    """Record a string that a sign shows and return it."""
    SHOWN.append(text)
    return text


def latin_words():
    """Every Latin string the module can show: the tables above and whatever `say` recorded."""
    out = list(INVENTED) + list(UPPER_WORDS) + list(BLADE_WORDS) + list(HOLO.values())
    for ws in STALL_WORDS.values():
        out += list(ws)
    out += [s for s in SHOWN if any(c.isalpha() and ord(c) < 128 for c in s)]
    return out
