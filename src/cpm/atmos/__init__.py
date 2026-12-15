"""atmos (T08): the night that holds the market together.

`build(ctx)` makes, into `CPM_atmos`, every name prefixed `atmos.`:

- the world `atmos.world` (near-black blue, a faint violet city glow and clouds low in the
  sky), the moon `atmos.moon` and a faint fill from the sky's slot `atmos.fill` (sun lamps,
  `cpm_module_light = "sky"` and `"fill"`, neither lighting the fog nor the atmosphere's own
  objects): `sky`;
- the fog `atmos.haze` and `atmos.ground_fog` (volume boxes, `cpm_fog`): `fog`;
- rain `atmos.rain` (`cpm_rain`) over the whole alley and the cross street, splashes, and drips
  from every stall's awning edge, all Geometry Nodes on the loop clock: `rain`;
- steam and smoke over every cooktop, one object each (`cpm_steam=<cooktop>`): `steam`;
- the look: AgX and the compositor group `atmos.look` (bloom, grade, saturation, vignette) as
  `scene.compositing_node_group`: `look`.

Everything is placed by the layout's points (`atmos` builds first: no other module's objects
exist yet). Everything animated is exactly periodic over `core.anim.LOOP_FRAMES` and carries on
through the film's frames; there is no driver.
"""
from . import fog, look, rain, sky, steam


def build(ctx):
    sky.build(ctx)
    fog.build(ctx)
    rain.build(ctx)
    steam.build(ctx)
    look.build(ctx)
