"""Who is who: an outfit and a build dealt to each anchor by role, then the body, the pose,
its motion and its props.

Outfits come from shuffled decks (`looks.Deck`) seeded from the module's name, so the same
source gives the same crowd. Cooks wear aprons and caps or bandanas; merchants dark jackets,
one with a loupe at the repair bench; the crowd mixes jackets, coats, raincoats, hoodies,
light-up trims and glowing visors; the bouncer is broad and in black with an earpiece.
"""
from cpm.core import layout
from . import body, looks, poses
from .body import BUILDS, Person
from .looks import Deck

BUILD_MIX = ("avg", "avg", "slight", "slight", "tall", "heavy", "short", "solid", "solid", "broad")
SKINS = ("skin_1", "skin_2", "skin_3", "skin_4", "skin_5", "skin_2", "skin_3")
CROWD_TORSO = ("plain", "plain", "jacket", "jacket", "coat", "trim", "plain", "jacket")
CROWD_WEAR = ("", "", "", "", "hood", "beanie", "cap", "", "hood")
CROWD_ACCENT = ("", "", "", "", "", "", "visor", "", "earpiece", "", "visor", "")
HAIRS = ("short", "short", "buzz", "long", "bun", "ponytail", "mohawk", "short", "long", "bald")


class Dealer:
    """The decks the outfits are dealt from."""

    def __init__(self, rng):
        self.rng = rng
        d = lambda opts: Deck(rng, opts)  # noqa: E731
        self.build = d(BUILD_MIX)
        self.skin = d(SKINS)
        self.hair_col = d(looks.HAIR)
        self.hair = d(HAIRS)
        self.top = d(looks.TOPS)
        self.bright = d(looks.BRIGHT_TOPS)
        self.bottom = d(looks.BOTTOMS)
        self.shoe = d(looks.SHOES)
        self.torso = d(CROWD_TORSO)
        self.wear = d(CROWD_WEAR)
        self.accent = d(CROWD_ACCENT)
        self.glow = d(looks.GLOWS)
        self.pattern = d(("plain", "plain", "denim", "knit", "stripe", "check", "plain", "rain"))
        self.apron = d(looks.APRONS)
        self.cap = d(looks.CAPS)
        self.cook_wear = d(("cook_cap", "cook_cap", "bandana", "bandana", "cap", ""))
        self.sleeve = d((True, False, False, True, False))


def outfit(dl, a, standing):
    """The look (materials and shape choices) for anchor a."""
    rng = dl.rng
    role = a.role
    skin = looks.skin(dl.skin.deal())
    hair_c = dl.hair_col.deal()
    lk = {"skin": skin, "hair": looks.hair(hair_c), "shoe": looks.plain(dl.shoe.deal(), 0.5, tag="shoe"),
          "bottom": looks.cloth(dl.bottom.deal(), rng.choice(("plain", "denim", "plain")))}
    hair = dl.hair.deal()
    if role == "cook":
        top = looks.cloth(rng.choice(("#d8d8dc", "cloth_black", "cloth_grey", "#7a1f2a", "#20263a")), "plain")
        lk.update(top=top, torso="apron", accent=looks.apron(dl.apron.deal()))
        wear = dl.cook_wear.deal()
        lk["wear"] = wear
        lk["wear_mat"] = looks.cloth(dl.cap.deal() if wear != "bandana" else rng.choice(("#8a1f24", "#1c1c22", "#2a4a6e")),
                                     "plain")
        lk["hair_style"] = "buzz" if wear in ("cook_cap", "cap") and hair in ("mohawk", "long") else hair
        short = dl.sleeve.deal()
        lk["sleeve"] = top
        lk["cuff"] = skin if short else top
        return lk
    if role == "merchant":
        top = looks.cloth(dl.top.deal(), rng.choice(("plain", "knit", "denim")))
        lk.update(top=top, sleeve=top, cuff=top, hair_style=hair)
        lk["torso"] = rng.choice(("jacket", "plain", "jacket", "trim" if rng.random() < 0.3 else "plain"))
        lk["accent"] = looks.glow(dl.glow.deal(), 3.0) if lk["torso"] == "trim" else looks.cloth(dl.top.deal(), "plain")
        wear = rng.choice(("", "", "cap", "beanie", ""))
        lk["wear"] = wear
        lk["wear_mat"] = looks.cloth(dl.top.deal(), "plain" if wear == "beanie" else "knit")
        if a.pose == "repair_sit":
            lk["head_accent"] = "loupe"
            lk["glow"] = looks.glow("neon_cyan", 4.0)
            lk["wear"] = ""
        elif rng.random() < 0.2:
            lk["head_accent"] = "visor"
            lk["glow"] = looks.glow(dl.glow.deal(), 3.0)
        return lk
    if role == "bouncer":
        # T11: a charcoal jacket with lit trim (in black he was lost against the club's dark wall)
        top = looks.cloth("#34343e", "plain")
        lk.update(top=top, sleeve=top, cuff=top, torso="trim", accent=looks.glow("neon_cyan", 3.0),
                  bottom=looks.cloth("#16161a", "plain"), hair_style="buzz", head_accent="earpiece",
                  glow=looks.glow("neon_red", 4.0), wear="")
        return lk
    # the crowd: browsers, seated, groups, queue, passers
    bright = role in ("queue", "passer") and rng.random() < 0.45
    col = dl.bright.deal() if bright else dl.top.deal()
    kind = dl.torso.deal()
    if kind == "coat" and not standing:
        kind = "jacket"
    pat = "rain" if kind == "coat" and rng.random() < 0.6 else dl.pattern.deal()
    top = looks.cloth(col, pat if pat != "rain" or kind == "coat" else "plain")
    lk.update(top=top, sleeve=top, cuff=top, torso=kind, hair_style=hair)
    if kind == "trim" or (role == "queue" and rng.random() < 0.3):
        lk["torso"] = "trim"
        lk["accent"] = looks.glow(dl.glow.deal(), 3.0)
    elif kind == "jacket":
        lk["accent"] = looks.cloth(dl.top.deal(), rng.choice(("plain", "stripe")))
    else:
        lk["accent"] = looks.cloth(dl.top.deal(), "plain")
    wear = "hood" if a.pose == "walk_hood" else dl.wear.deal()
    if a.pose == "walk_umbrella" and wear == "hood":
        wear = ""
    lk["wear"] = wear
    # T11: headwear in plain cloth: a hood in the top's colour (a hood cut from a striped top read
    # as a striped dome swallowing the head down to the neck), a beanie plain rather than ribbed
    lk["wear_mat"] = (looks.cloth(col, "plain") if wear == "hood" else
                      looks.cloth(dl.top.deal(), "plain" if wear == "beanie" else "knit"))
    acc = dl.accent.deal()
    if role in ("queue", "passer") and not acc and rng.random() < 0.25:
        acc = "visor"
    if acc:
        lk["head_accent"] = acc
        lk["glow"] = looks.glow(dl.glow.deal(), 3.5)
    if a.name in LOOK_OVERRIDES:
        # T11: after every deal, so nobody else's look changes
        col, pat, glow = LOOK_OVERRIDES[a.name]
        top = looks.cloth(col, pat)
        lk.update(top=top, sleeve=top, cuff=top)
        if lk.get("wear") == "hood":
            lk["wear_mat"] = looks.cloth(col, "plain")
        if glow:
            lk["head_accent"] = "visor"
            lk["glow"] = looks.glow(glow, 3.5)
    return lk


LOOK_OVERRIDES = {
    "seated_s04_noodles_seat1": ("#b88a3a", "plain", "neon_cyan"),
}
"""(top colour, pattern, visor glow or None) for anchors whose dealt look failed a still (T11):
the patron nearest the `noodle_bar` camera, in a dark top and seen from behind, read as a dark
faceless mass; a mustard jacket and a lit visor make a person of him."""


def build_people(ctx):
    """Every PEOPLE_ANCHORS person into ctx's collection. Returns {anchor name: Person}."""
    from .mesh import reset_cache
    reset_cache()
    dl = Dealer(ctx.child_rng("outfits"))
    slot = looks.placeholder()
    out = {}
    for name, a in layout.PEOPLE_ANCHORS.items():
        rng = ctx.child_rng("person." + name)
        bkey = "broad" if a.role == "bouncer" else dl.build.deal()
        if a.role == "seated" and bkey == "broad":
            bkey = "solid"
        b = BUILDS[bkey]
        spec, after = poses.POSE_FUNCS[a.pose](b, a, rng)
        standing = spec.get("legs", "stand") not in ("seat_bar", "seat_low")
        lk = outfit(dl, a, standing)
        p = Person(ctx, a, b, slot)
        p.spec, p.look = spec, lk
        body.build_body(p, lk, spec)
        after(p, rng)
        out[name] = p
    return out
