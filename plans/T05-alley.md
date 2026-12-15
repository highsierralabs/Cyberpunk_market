---
id: T05-alley
title: The alley floor and what fills the space between and over the stalls
status: done
depends_on: [T00]
owns: [plans/T05-alley.md, src/cpm/alley/**, tests/alley/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**]
updated: 2026-12-14
---

# T05: The alley floor and its clutter

## 1. Purpose

The ground and the air of the market. A wet floor of worn paving with puddles that mirror
the neon, drains, a manhole, painted markings, cables taped across it. Between the stalls
and in front of the facades: crates, plastic bins, gas bottles, scooters and bicycles,
trash bags, stacked chairs, a few standing tables and upturned crates where groups gather.
Overhead, the alley's ceiling of clutter: sagging power and data cables crossing from wall
to wall, strings of bulbs and paper lanterns, tarps stretched between awnings, pipes. Dense
enough that every still has a foreground and a middle ground.

## 2. Context and orientation

The layout gives the free floor (outside stalls and anchors), the standing tables' places
(groups gather at them: T07), the stall fronts, and the keep-out zones of `SIGN_SLOTS` and
`HOLO_SLOTS`. The wet ground uses `core.materials.wet_ground` with a puddle mask by world
position. String lights are this module's lights.

The module, `src/cpm/alley/`:

| File | What it holds |
|---|---|
| `__init__.py` | `build(ctx)`: floor, clutter, overhead; imports its Blender parts inside `build`, so `plan` and `tex` import in a plain Python |
| `plan.py` | Pure Python: where everything goes. `Item` (a prop: kind, base point, heading, local size, `box()` its world AABB), `Line` (an overhead polyline with its bulbs, lanterns or flags), the keep-out rules (`floor_conflicts`, `line_conflicts`), `Placer`, `floor_items()`, `clutter_items()`, `standing_tables()`, `overhead_lines()`, `tarps()`, `sneaker_hooks()`, `summary()` |
| `tex.py` | Numpy pixel canvases: the aisle's slabs with the drainage channel and worn lane lines, the stall bands' older concrete, the club's polished forecourt, the puddle mask by world position (`PUDDLE`), rain-ring normals, and every prop's picture |
| `mats.py` | Materials, get-or-create by name: `wet` (`core.materials.wet_ground` with the mask read at the world position through math nodes, and rain rings in the puddles), `surf`, `flat`, `glow`, `flicker_glow`, `sheet` (clear plastic) |
| `kit.py` | A mesh accumulator (parts, a material slot per part, per-face UVs) emitting one object through its transform |
| `props.py` | One low-poly builder per prop kind (front -Y, standing on z 0, inside the item's size) and `build(ctx, item)` |
| `floor.py` | The floor object `alley.floor` (one object, three wet materials, its own UVs) and the floor's props |
| `clutter.py` | The gaps' clutter and the five standing tables |
| `overhead.py` | Cables, strings of bulbs and their lights, swaying lanterns, bunting, power drops, pipes, tarps, plastic sheets, sneakers on a wire |

## 3. Scope

Owned: `src/cpm/alley/**`, `tests/alley/**`. Not: stalls, signs, holograms, people, rain.

## 4. Interfaces

Consumes `core.layout`: `ALLEY_FLOOR`, `AISLE`, `FORECOURT`, `STALL_SLOTS` (fronts and
awning edges), `STANDING_TABLES` (5: this module builds them; groups gather there, T07),
`CABLE_SPANS` (17 spans clear of every slot: cables, strings of bulbs and lanterns),
`band_gaps(side)` (floor between stalls for clutter), `obstacles()` and `walkable()` (no prop on
an anchor's 0.5 m circle or in a stall), `SIGN_SLOTS` and `HOLO_SLOTS` (keep-out overhead).
The kit (`materials.wet_ground` with a puddle mask by world position).

Provides objects in `CPM_alley`: the floor with the wet ground material (read by
`rain-and-fog`'s wet-ground part); props `cpm_prop=<kind>` (crate, bin, gas_bottle, scooter,
bicycle, trash_bag, chair, table, lantern, pipe, ...), scattered ones may be instancers tagged
`cpm_instancer`; string lights `cpm_module_light=string`. Counted against the density targets
(`alley-frame`'s note).

As built (no instancers; every prop is its own object): 535 objects, 512 tagged `cpm_prop`
(crate 89, cable 78, litter 70, lantern 56, chair 30, box 21, tarp 18, drain 14, bin 14,
string_lights 14, trash_bag 13, a_board 12, gas_bottle 11, jug 10, cooler 9, bicycle 7,
scooter 5, bucket 5, table 5, bunting 5, manhole 4, floor_cable 4, vending 3, drum 3, pipe 3,
plastic_sheet 3, dumpster 2, generator 2, sneakers 2); 22 point lights
(`cpm_module_light=string` 12, `lantern` 10); 25,477 faces, the largest object far under
3,000. The five tables are `cpm_prop=table`, named `alley.table_<group>`, at their layout
points, inside the layout's radius.

## 5. Plan of work

M1, the floor with puddles, looked at low and wide with `--atmos`. M2, the clutter and the
standing tables, drawn from a shuffled deck along the free floor. M3, the overhead layer of
cables, string lights, lanterns and tarps, looked at from the `holograms` and `hero` views.

How each was done:

- **M1 floor.** One object `alley.floor`, top at z 0, x 0 to 96, y -4.5 to 4.5, with three
  wet materials: the aisle (|y| < 2.5, x < 89: 1 m x 0.625 m slabs, the drainage channel
  0.25 m wide down the middle, worn yellow dashes at |y| 2.3, a stencilled glyph mark), the two
  stall bands (older square slabs, a kerb line at the stall fronts, grime toward the wall) and
  the club's forecourt (x 89 to 96, polished black tiles). One puddle mask, 256 x 216, holds
  the whole alley in three 32 m segments at 8 texels a metre, read by world position, so the
  puddles never repeat: damp aisle, drier under the stalls, wet drip lines at |y| ~2.12, wet
  gaps between stalls, the channel running wet, 70 pixel-edged puddles. Rain rings ripple in
  the wettest parts (an 8-frame normal sprite sheet, a stepped index held 4 frames, periodic).
  Floor props: 14 drains along the channel, 4 manholes, 4 power cables across the aisle under
  yellow-and-black ramps, 12 A-frame menu boards at food stalls (not bars), 70 pieces of
  litter.
- **M2 clutter.** Each band gap (x 1.4 to 89, both sides) is cut into columns about 0.72 m
  wide and depth cells (back, mid, front reaching 0.6 m past the stall fronts, or one
  full-depth cell for a bicycle or a scooter); each cell draws an arrangement from a shuffled
  deck (crates, tall crate stacks, gas bottles, wheelie and round bins, bags, stacked stools,
  stacked chairs, cartons, drums, jugs, buckets, ice boxes, generators, pallets, bicycles,
  scooters). Big pieces are placed first: two dumpsters, three vending machines (invented
  names AQUA+, MENGO, GACHA, lit fronts), two scooters by the forecourt, a row of crates, drums
  and bins along the forecourt's north wall. An arrangement is placed whole or not at all.
  Tables: a drum with a plank top (g1, g4, g6) or a cable spool (g3, g5).
- **M3 overhead.** On every `CABLE_SPANS` line: power spans carry four bare cables, light
  spans a string of warm bulbs, lantern spans paper lanterns (each its own object, its hook
  its origin, swaying on X and Y over the loop), and every string a bare support cable. Between
  neighbouring spans: zigzag strings over the aisle (bulbs in warm, amber and party colours,
  lanterns, bunting) hung from the span cables at |y| 1.9, and a web of cables along the alley
  at |y| 2.85. Power drops from span feet down the faces to awnings, where no sign is within
  1 m. Three pipes across at z 4.7 to 5.3. Tarps between neighbouring awnings over gaps of 0.7
  to 1.2 m, starting 0.3 m off the face; three clear plastic sheets hung under span pairs over
  the aisle. Two pairs of sneakers hung on power spans. One bulb on `span_07` and its point
  light stutter together (`core.anim.flicker`, seed 5077).

## 6. Validation and acceptance

`node scripts/check-task.mjs T05` exits 0; no prop inside a stall slot or on an anchor's
0.5 m circle (a unit test); harness pictures low on the floor and wide down the alley,
looked at. Human check: the floor reads wet, the air above the aisle reads crowded.

Tests (`tests/alley/`, 14 cases):

- `test_plan.py` (pure Python): every floor item clear of stalls, tables, people's circles,
  stools' circles and the zones; no two arrangements overlap; the anchor rule restated
  directly; tables inside their footprints; every line, bulb, lantern, flag and tarp clear of
  every sign and hologram slot (bounds grown 0.15 m, lines densified to 0.1 m); density floors;
  a stable plan; the puddle mask's world mapping (channel wet, under stalls dry, every puddle
  wet, the three segments differ); lines hang below their ends and above 2.7 m.
- `test_build.py` (Blender, the module built alone): the floor carries `cpm_wet` materials and
  covers the alley wall to wall (the same predicate as `rain-and-fog`'s wet-ground part), its
  mask is linked by position and the ripple index is periodic; every `cpm_prop` read from its
  built world vertices is off every stall footprint and, when its bottom is under 2.2 m, at
  least 0.5 m from every anchor; tables stay inside their radius; overhead objects' vertices
  stay out of every slot (grown 0.05 m); names, collection, flat faces, face budget, Closest
  sampling, image sizes, tagged lights (4 to 30); lanterns sway periodically and the
  flickering bulb's emission is periodic.

Evidence (2026-12-14):

- `node scripts/check-task.mjs T05`: PASS in 29.9 s. py-compile 11 files; unit tests 14 pass;
  build 535 objects in 1.9 s; scene checks `file-reopens`, `rebuild-from-source`,
  `pixel-textures` (73 image nodes Closest, 69 images within size), `low-poly` (513 meshes
  flat, 25,477 faces) pass; preview `.tmp/T05/check.png` looked at.
- `rain-and-fog` (not selected by the per-task check: it needs `atmos`), run on a build of
  `atmos,alley`: PASS, "2 fog volumes (densest 0.070, 0.016), 1 rain objects moving", with
  alley present, so its wet-ground part ran and passed.
- Planted faults (scratch `.tmp/T05/fault.py`, each on a fresh build): a crate moved 0.3 m
  from `passer_03`, a bin moved into `s10_boards`, a lantern moved into `blade_s_03`, and the
  floor's `cpm_wet` removed: all four caught by their tests.
- Integration probe: every module on disk built together (atmos, buildings, ends, alley, food,
  parts, signs, people: 5,283 objects); world AABBs of the alley's 512 low and overhead objects
  against every sibling object under 12 m: the only overlaps left are the 4 floor cables
  running into food counters' bases (intended, D5). The first probe found 24; see Surprises.
- Frame time, hero view, 1920 x 1080, 32 samples, frame 1, CUDA, 6 to 8 sibling Blender
  processes running (not an idle machine): alley alone on the stage 5.2, 5.3 and 5.6 s;
  `atmos` alone 8.9 s, `atmos` and alley 9.7 s (11.5 s in an earlier run).

Looked at (PNG opened and viewed):

- Low and wide down the alley (`alley` view, with and without `--atmos`; a custom camera at
  0.5 m over the floor at x 20): the floor reads wet; the puddles mirror the lanterns and
  bulbs with pixel-stepped edges; slabs, joints, the channel and the yellow dashes read as
  pixels; litter (cups, cartons) and the A-boards make a foreground.
- `hero` (960 and 1920 wide, with and without `--atmos`, and with every module): strings and
  lanterns step down the whole alley; under the atmosphere they are the main warm accents in
  the module-alone picture; among the signs in the full scene they read as a layer of small
  warm lights under the neon.
- `holograms` still framing (custom camera): bulbs, zigzags and the cable web cross the sky
  slot as a foreground; nothing covers the hologram volumes.
- `groups` still framing: the spool table at g5, the GACHA vending machine, crates and a
  string overhead; in the full scene the group stands around the table.
- Every still framing at 640 x 360 (module alone, ghosts) and four with every module
  (`alley`, `groups`, `grill_smoke`, `noodle_bar`): each has alley clutter in its foreground or
  middle ground (a bicycle beside the wok stall, a cooler at the noodle bar, lanterns over the
  grill).
- Close views under the stage light: crates, chairs, stools, bags, bicycles, scooter,
  dumpsters, vending machine (its name panel was clipped at first: fixed, D9).

Human check (the operator's, at the release): the floor reads wet, the air above the aisle
reads crowded.

## 7. Idempotence and recovery

The module builds the same objects every time (the plan is seeded and pure; a test checks two
plans are equal). It writes nothing but its own collection, materials and images; rerun the
build or the harness. Scratch scripts and renders are in `.tmp/T05/`.

## 8. Progress

- [x] 2026-12-14 Plan written by the orchestrator (design phase).
- [x] 2026-12-14 M1: floor, three wet materials, world-position puddle mask, ripples, drains,
  manholes, floor cables, A-boards.
- [x] 2026-12-14 M2: clutter deck over every band gap, specials, standing tables.
- [x] 2026-12-14 M3: overhead lines, strings, lanterns, bunting, drops, pipes, tarps, sheets.
- [x] 2026-12-14 Tests (14) and planted faults (4 of 4 caught).
- [x] 2026-12-14 Integration probe with every sibling on disk; four fixes (Surprises 3).
- [x] 2026-12-14 Litter, the cable web along the alley, support cables, sneakers.
- [x] 2026-12-14 Acceptance run; status done.

Failed repairs to any behaviour: 0.

## 9. Surprises and discoveries

1. `rebuild-from-source` flags a string literal `"socket"` anywhere in `src/` (its network
   pattern matches a quoted module name): a material key `"socket"` failed the check at
   `src/cpm/alley/overhead.py:48`. Renamed `bulb_holder`. Worth a line in AGENTS.md: avoid the
   quoted words `socket`, `requests`, `urllib`, `httpx` and the like in scene code.
2. AGENTS.md §1 says `--view` takes every still's name; `src/harness.py` accepts only
   `MODULE_VIEWS` (`hero`, `mouth`, `club` and the module views): `--view holograms` exits with
   "unknown view". Use `--cam "x,y,z;tx,ty,tz;lens"` with the still's place (from
   `layout.STILLS`).
3. Siblings build outside the layout's boxes, so the layout's keep-outs alone are not enough
   near them (found by building every module together, 2026-12-14):
   - food's bar counters overhang their footprint toward the aisle: A-boards at bars
     overlapped s04, s18 and s19's counters; litter by s01's counter. Boards now skip bars;
     litter keeps 0.2 m off the stall fronts.
   - signs hangs arms, transformers and conduits around its wall and blade slots on the faces,
     outside the slots' bounds: power drops ran into `xfmr_wall_s_a15`, `xfmr_wall_s_a19` and
     `blade_n_07`'s arm, tarps into three conduits. Drops now skip any face within 1 m of a sign
     slot; tarps start 0.3 m off the face.
   - buildings puts balconies and ACs on the faces wherever no slot or span is: 13 extra
     wall-to-wall cables away from `CABLE_SPANS` ran through balconies, ACs and blade signs.
     Removed: the alley's lines now touch the faces only at the layout's span anchors.
4. A package whose `__init__` imports `mathutils` cannot be imported by a pure-Python test:
   `cpm.alley` imports its Blender parts inside `build`.
5. The per-task check does not select `rain-and-fog` for `alley` (the check needs `atmos`), so
   its wet-ground part runs only in the gate; a unit test repeats its predicate, and the check
   itself was run by hand on an `atmos,alley` build.

## 10. Decision log

- D1 The floor is one object with its own UVs and three wet materials; the puddle mask is one
  256 x 216 image holding three 32 m segments at 8 texels a metre, mapped by world position in
  nodes (`mats.world_mask_vector`). Why: puddles that do not repeat along 96 m within the
  256 px image limit; one 96 m strip at 256 px would be 2.7 texels a metre. Rejected: a
  repeating 32 m tile (not tried; the same puddles every 32 m down the hero's long view).
- D2 The rules live in a pure-Python plan read by the build and the tests; the anchor rule is
  tested on the prop's AABB (conservative). The tables are exempt from the anchor rule and
  tested inside their layout radius instead: the layout puts group members 0.45 to 0.55 m from
  a table's edge by design.
- D3 Light: 22 point lights (two under each string-light span, 70 W warm; two under each
  lantern span, 45 W orange), everything else emissive geometry (bulbs strength 6, lantern
  paper 2.2, vending fronts 1.4). Why: the brief's render budget; 45/30 W read too weak on the
  floor in the first `--atmos` look.
- D4 No line touches a face away from the `CABLE_SPANS` anchors (Surprises 3). Density
  overhead comes from bundles on the spans, a support cable on every string, the cable web
  along the alley at |y| 2.85 hung from the spans, zigzags and bunting.
- D5 Floor cables run from counter to counter and end at |y| 2.48, under the counters' bases:
  their AABBs overlap food's counters on purpose (a cable feeding the stall).
- D6 Litter is tagged `cpm_prop=litter` (counted as props) and keeps every rule a prop keeps.
- D7 Tarps only over gaps of 0.7 to 1.2 m between neighbouring stalls on one side, above both
  awnings' tops (so off every footprint), skipping one in three.
- D8 The clear sheets' gloss lowered (colour 0.45, blend 0.2) after the first `hero` render
  showed the nearest sheet as a light grey panel.
- D9 Vending names are at most five glyphs (29 texels) so they fit the 32-texel front:
  `MEN-GO` was clipped.
- D10 Lantern sway 3 to 5 degrees on X and 0.6 of it on Y, 1 to 3 cycles a loop, random phase
  (`core.anim.wave`, periodic).

## 11. Contract change requests

None.

## 12. Outcomes and retrospective

Delivered: the wet floor (rain-and-fog's wet-ground part passes), 512 props in the gaps, the
aisle and overhead, the five standing tables, 22 lights, swaying lanterns and a stuttering
bulb, all off the stalls, people and slots by test. The module alone builds in about 2 s.

Not verified:

- The moving parts in pictures: the lanterns' sway, the rain rings and the stuttering bulb
  were tested as periodic keyframes, not looked at across frames.
- 4K, 128 samples, the real still cameras (T09 refines them; the framings here are the
  layout's rough ones), the film's moving cameras.
- Siblings change after the integration probe (2026-12-14): a new balcony, conduit or
  overhang near a drop, tarp or gap clutter would not be caught by this module's tests; the
  probe script is `.tmp/T05/overlaps.py` (scratch).
- The frame time on an idle machine.
- The human check (the floor reads wet, the air reads crowded) is the orchestrator's and the
  operator's; my reading of the pictures is above.
