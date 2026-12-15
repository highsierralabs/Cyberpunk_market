"""alley.clutter: what fills the gaps between the stalls and stands against the facades
(`plan.clutter_items`: crates, plastic bins, gas bottles, trash bags, stacked stools and chairs,
cartons, drums, water jugs, buckets, ice boxes, generators, pallets, bicycles, scooters,
dumpsters, vending machines) and the five standing tables where groups gather
(`plan.standing_tables`). Each item is one object tagged `cpm_prop=<kind>`.
"""
from . import plan, props


def build(ctx):
    """The clutter and the tables. Returns (clutter objects, table objects)."""
    pl = plan.clutter_items()
    objs = [props.build(ctx, it) for it in pl.items]
    tables = [props.build(ctx, it) for it in plan.standing_tables()]
    return objs, tables
