"""people (T07): the low-poly people at every `layout.PEOPLE_ANCHORS` place.

Cooks in aprons behind the cooktops, each cooking the way their cooktop asks (tossing a wok,
stirring a pot, turning skewers, lifting a steamer lid, flipping on a griddle, shaking a fry
basket, pulling tea); merchants behind the parts tables, one bent over the repair bench;
patrons looking over the stalls, eating and drinking on the food bars' stools; groups talking,
laughing, drinking and on their phones; the club's queue and its bouncer; passers-by under
umbrellas or hoods. Faceted and faceless, in a consistent style, with varied builds and
clothes; each with a small looping motion.

One root empty per anchor at the anchor's floor point (also when seated), tagged
`cpm_person=<anchor>`, `cpm_role`, `cpm_group` ("none" outside a group); the body's parts
parented under it; held props tagged `cpm_prop=<kind>`. Read by `people-placed` and
`food-stalls`. See `body.py` for the frames and parts, `poses.py` for the poses and their
motion, `crowd.py` for who wears what.
"""
from . import crowd


def build(ctx):
    """Build every person into `CPM_people`."""
    return crowd.build_people(ctx)
