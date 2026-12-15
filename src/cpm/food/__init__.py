"""The food stalls (T02): every food slot of the layout built as a cook's workplace.

A frame of pipe or timber, a counter (a food bar's with stools at the layout's SEATS), an
awning with the stall's invented name, shelves, a lit menu board, a lamp and its light, and
the cooktop the stall is named for at each COOKTOPS place: a wok in flame, noodle pots, a
skewer grill on coals, steamer baskets, a griddle, a fryer, a drinks kettle. Flames move over
the loop. Steam is atmos's (T08) and the cooks are people's (T07): each stall's `work` box is
left empty for them.

Tags (core.scene.TAGS): cpm_stall=<slot> on frame, counter, awning and back; cpm_cooktop=
<COOKTOPS name>; cpm_flame; cpm_seat=<SEATS name>; cpm_prop=<kind>; cpm_module_light=stall.
`plans/T02-food.md` is the plan.
"""
from . import stalls


def build(ctx):
    """Build every food stall into CPM_food. Returns the objects made."""
    return stalls.build_all(ctx)
