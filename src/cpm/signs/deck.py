"""Colour and flicker decks: a mix dealt from a shuffled deck keeps its weights (a seeded
random draw can clump: AGENTS.md). Pure Python.
"""
VIOLET = "#7a22ff"
AMBER = "#ffa11e"
LIME = "#9dff2a"
HOT_PINK = "#ff3a7a"
TEAL = "#1affc8"

NEON_COLOURS = (("neon_pink", 3), ("neon_cyan", 3), (VIOLET, 2), ("neon_magenta", 2), (AMBER, 2), ("neon_green", 2),
                ("neon_yellow", 1), ("neon_orange", 1), ("neon_red", 1), ("neon_blue", 1), (HOT_PINK, 1), (LIME, 1),
                (TEAL, 1))
"""The signs' tube colours and their weights: pinks, cyans, violets, ambers and greens first."""

ACCENT = {
    "neon_pink": "neon_cyan", "neon_cyan": "neon_pink", VIOLET: AMBER, "neon_magenta": "neon_yellow",
    AMBER: VIOLET, "neon_green": "neon_magenta", "neon_yellow": "neon_magenta", "neon_orange": "neon_cyan",
    "neon_red": "neon_cyan", "neon_blue": "neon_orange", HOT_PINK: TEAL, LIME: VIOLET, TEAL: HOT_PINK,
}
"""The colour that goes with each, for rims, shapes and second lines."""

SIGN_FLICKER = (("steady", 9), ("buzz", 4), ("surge", 3), ("stutter", 2))
"""How a whole sign behaves: most burn steady."""

LETTER_FLICKER = (("none", 6), ("dead", 3), ("stutter", 2), ("buzz", 1))
"""What one letter of a sign does besides: a dead letter, a stuttering one."""


class Deck:
    """Items dealt from a shuffled deck of `(item, weight)` pairs, reshuffled when empty."""

    def __init__(self, weighted, rng):
        self.weighted = list(weighted)
        self.rng = rng
        self.cards = []

    def _fill(self):
        cards = []
        for item, w in self.weighted:
            cards += [item] * int(w)
        self.rng.shuffle(cards)
        self.cards = cards

    def draw(self, avoid=()):
        """The next card; one that is not in `avoid` when the deck holds such a card."""
        if not self.cards:
            self._fill()
        for i in range(len(self.cards) - 1, -1, -1):
            if self.cards[i] not in avoid:
                return self.cards.pop(i)
        return self.cards.pop()


def accent(colour):
    """The accent colour that goes with a tube colour."""
    return ACCENT.get(colour, "neon_cyan")
