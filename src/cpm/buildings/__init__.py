"""T01, the buildings: the two tall buildings whose faces make the alley's canyon, and their tops.

`build(ctx)` makes, into `CPM_buildings` with every name prefixed `buildings.`:

- each mass's faces (`plan.mass_faces`): walls with window openings, reveals, sills, panes
  (`cpm_glass`) and room boxes behind them showing rooms from eight atlases (a third lit, three
  television rooms flickering), belt courses and cornices; the two street faces at x = 0;
- the ground storeys, x 0 .. 96 on both sides: shopfronts behind every stall with their
  shutter housings, doors with lamps, hatches, closed shutters and lit lobbies in the gaps,
  lit transom strips over the stalls that carry no wall sign;
- the masses' end walls, the setback terraces, brackets where the overhead cables start;
- balconies, cages, air-conditioners with stains, laundry poles, fire escapes, pipes, cable
  runs and dishes (`clutter`), every one out of the sign, hologram and cable keep-outs;
- roofs, parapets, terrace railings, water tanks, masts with blinking aircraft lights,
  aerials, dishes, huts, vents, condensers, shacks, planters (`roof`).

Everything is tagged `cpm_building=<side>` (lights aside); props `cpm_prop=<kind>`.
"""
from . import clutter, facade, roof
from .mats import Mats, standard


def build(ctx):
    """Build the buildings into ctx's collection; returns the objects made."""
    S = standard(Mats(ctx))
    made = facade.build_faces(ctx, S)
    made += clutter.build_clutter(ctx, S)
    made += roof.build_roofs(ctx, S)
    return [o for o in made if o is not None]
