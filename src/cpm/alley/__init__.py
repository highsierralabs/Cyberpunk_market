"""The alley (T05): the wet floor and what fills the space between and over the stalls.

`build(ctx)` builds everything into `CPM_alley`, every name `alley.<...>`:

- `floor`: the floor wall to wall and end to end (wet paving, puddles by world position with
  rain rings, the drainage channel, lane lines, the club's forecourt), drains, manholes, power
  cables across the aisle under ramps, A-frame menu boards;
- `clutter`: the gaps between stalls and the faces at the mouth and the forecourt, filled
  from a shuffled deck of arrangements, and the five standing tables;
- `overhead`: cables, strings of bulbs, swaying paper lanterns, bunting, power drops, pipes,
  tarps between awnings and clear plastic sheets over the aisle, and their few real lights.

Where everything goes is `alley.plan` (pure Python, read by the tests too): no prop in a
stall's footprint or on a person's 0.5 m circle, nothing overhead in a sign or hologram slot.
The Blender parts are imported inside `build`, so `cpm.alley.plan` and `cpm.alley.tex` import
in a plain Python.
"""


def build(ctx):
    from . import clutter, floor, overhead
    fl, fprops = floor.build(ctx)
    cobjs, tables = clutter.build(ctx)
    oobjs, lights, lanterns = overhead.build(ctx)
    print("[alley] floor props %d, clutter %d, tables %d, overhead %d, lanterns %d, lights %d; %d objects"
          % (len(fprops), len(cobjs), len(tables), len(oobjs), len(lanterns), len(lights), len(ctx.objects())))
