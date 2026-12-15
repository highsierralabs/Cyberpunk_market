---
id: T01-buildings
title: The two tall buildings
status: done
depends_on: [T00]
owns: [plans/T01-buildings.md, src/cpm/buildings/**, tests/buildings/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**]
updated: 2026-12-14
---

# T01: The two tall buildings

## 1. Purpose

The canyon the market lives in: two tall buildings, 12 to 15 storeys, facing each other
across the 9 m alley for its whole 96 m. Their faces are crowded and lived-in: rows of
windows, some lit with glimpses of rooms (flat pixel backdrops), most dark; balconies with
clutter; air-conditioners dripping; pipes and conduits running down; fire escapes zigzagging
up; laundry lines; at street level, behind the stalls, shuttered shopfronts, doors and
service hatches. Their tops break into masses of different heights against a slot of dark
sky with water tanks, antennas and a few red aircraft lights.

## 2. Context and orientation

The layout's `BUILDING_MASSES` gives each mass (side, x range, height, setback); the faces
are the planes `y = +-4.5`. Stalls stand in front of the faces up to 2 m deep: the ground
storey (4.5 m) is mostly hidden behind awnings, so its detail is above 2.5 m and in the
gaps between stalls. Signs (T06) take the `SIGN_SLOTS` on the faces: leave those rectangles
free of balconies and pipes (the layout gives them). The cameras look up the faces in
several stills (`holograms`, `hero`), so the upper storeys matter as much as the street.

The module is `src/cpm/buildings/`: `plan.py` (pure Python: every window, balcony, cage, AC,
pipe, fire escape and roof item decided from the layout and a seeded deck, with the keep-out
volumes), `tex.py` (numpy pixel textures), `mats.py` (the module's materials), `mesh.py` (a
multi-material mesh accumulator with world-scaled box UVs and explicit UVs), `facade.py`
(walls with openings, room boxes, panes, sills, belts, the ground storey), `clutter.py`
(what hangs on the faces), `roof.py` (parapets, setback terraces, tanks, masts, aircraft
lights) and `__init__.py` (`build(ctx)`).

## 3. Scope

Owned: `src/cpm/buildings/**`, `tests/buildings/**`. Not: signs, holograms, string lights,
cables between the buildings (T05), the ends (T04).

## 4. Interfaces

Consumes `core.layout`: `BUILDING_MASSES` and `masses_of(side)`, `storey_z(i)`,
`FIRST_STOREY_H`, `STOREY_H`, `face_y(side)`, `SIGN_SLOTS` and `HOLO_SLOTS` (keep-out: no
balcony, AC or pipe in front of a slot), `CABLE_SPANS` (T05 hangs cables there: give them a
bracket or a window to start from if cheap), `band_gaps(side)` (where the ground storey shows
between stalls: doors, shutters, hatches there), `STREET_END` and `CLUB_END` (the masses meet
those ends; T04 builds the club's front and the buildings across the street). The kit.

Provides objects in `CPM_buildings`: every face and top part tagged `cpm_building=<side>`
(`south`, `north`) so `alley-frame` reads each side's height (at least 30 m) and run (at least
80 m); balconies, ACs, pipes, fire escapes, laundry, tanks, antennas tagged
`cpm_prop=<kind>`; panes `cpm_glass`; window lights `cpm_module_light=window`. Face budgets:
`low-poly` (at most 3,000 faces an object; instance or join repeated parts sensibly).

## 5. Plan of work

M1, the massing and the window grid on both faces with pixel textures and lit/dark windows
(room backdrops, a shuffled deck of room kinds). M2, balconies, ACs, pipes, fire escapes,
laundry, shutters and doors at street level. M3, the tops: cornices, water tanks, antennas,
aircraft lights (a slow periodic blink). Each milestone looked at from the `buildings` view
and from the `hero` view with `--atmos`.

How the faces are made:

- Each mass is a closed shell: its alley face (with the setback storeys on a face set back),
  both end walls, back and roof. The two masses at `x = 0` (`s1`, `n1`) also get windows and
  a shopfront on their street faces, seen from the `mouth` still.
- A window is a hole in the wall with reveals, a sill, a pane (frame bars drawn in the pane
  texture, glass as Transparent mixed with Glossy, so the rooms read through it without
  refraction) and a room box behind it: a frustum 1 m deep whose back wall shows a room from
  an atlas of 16 rooms (256 x 256, 64 px a room), its sides the room's edge colours. Room
  kinds are drawn from a shuffled deck per side: about a third lit (warm, television,
  fluorescent, neon, grow light, blinds), the rest dark with a faint shape.
- Windows that fall on a wall-sign or banner rectangle are left out (plain wall there).
  Protrusions (balconies, cages, ACs, poles, fire escapes, pipes) keep out of every sign
  slot's bounds, the blade signs' volumes, the "air" holograms' volumes (extended back to the
  face) and a small box round each cable span's end.

## 6. Validation and acceptance

`node scripts/check-task.mjs T01` exits 0; `alley-frame` passes on a build of core plus
`buildings`; face counts inside §5's targets; harness pictures at a wide and a close view
looked at. Human check: the faces read as tall, dense and lived-in at night, not as flat
walls.

Module tests (`tests/buildings/`): the plan is deterministic; no protrusion lies in a keep-out
volume; no window on a wall-sign rectangle; the build tags every object, keeps each under
3,000 faces, names every datum `buildings.`, and each side stands at least 30 m and runs at
least 80 m along its face.

## 7. Idempotence and recovery

The module builds from nothing into `CPM_buildings`; a rebuild is a fresh build (the runner
wipes the scene). `plan.py` uses its own seeded generators (by name), so the same source gives
the same facade.

## 8. Progress

- [x] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the wave starts.
- [x] 2026-12-14 Executor started; plan body fleshed out (Context, Plan of work, Validation).
- [x] 2026-12-14 M1: `plan.py`, `tex.py`, `mats.py`, `mesh.py`, `facade.py`: both faces' walls
  with 1,066 windows (room boxes on eight atlases, panes, sills, reveals), belts, cornices, the
  street faces at x = 0, the ground storeys. First build 3.1 s, 888 objects; first `buildings`
  render looked at (canyon reads; faces very dark under the stage light).
- [x] 2026-12-14 M2: `clutter.py`: 163 balconies (open, sheet-panelled, caged), 34 window
  cages, 253 ACs with stains, 36 laundry poles, 4 fire escapes, 32 pipes, 35 cable runs, 31
  wall dishes; shopfronts, doors with lamps, hatches, shutters, lobbies, lit transom strips at
  street level; cable brackets at all 34 span ends.
- [x] 2026-12-14 M3: `roof.py`: roof slabs, parapets and coping, setback terraces with
  railings, 18 water tanks, 12 masts (12 aircraft lights on four blink phases, 72-frame
  period), 20 aerials, 15 dishes, 8 huts with lamps, 39 vents and condensers, 4 shacks,
  planters and junk on the terraces.
- [x] 2026-12-14 Looked with `--atmos` (atmos present, in progress by T08): faces read only as
  lit windows. Added stairwell columns (114 lit windows), spill lights outside 40% of lit
  rooms, more balcony lamps; raised light power (D6). Structure now reads in pools of light.
- [x] 2026-12-14 Tests `tests/buildings/test_buildings.py` (7) written and passing; acceptance
  run (§13). Status done.

Failed repairs to any behaviour: 0.

## 9. Surprises and discoveries

- `[O]` Under `--atmos` (T08's module as it stood on 2026-12-14) the upper faces got almost no
  light: walls rendered black and only the lit rooms showed. Point lights of 2.5 W outside the
  windows made no visible difference; 25 to 45 W at 0.3 m from the wall lit the reveal, the
  sill and about a metre of wall round each window, and the balconies and ACs then read.
- `[O]` A point light outside a window shows as a white disc in the pane's Glossy reflection
  (the Transparent+Glossy pane is not glass, so `visible_transmission` does not help); setting
  `visible_glossy = False` on the light removed it (gone in the next `hero` render, and the
  balcony lamps' speck gone in `final_holograms3.png`).
- `[O]` In Blender 5.2.2 the Fresnel node's output is `Factor` (not `Fac`);
  `ShaderNodeBsdfGlossy` still exists (its type reads `BSDF_GLOSSY`).
- `[O]` A unit test that reads `geom.world_bounds` right after building must call
  `bpy.context.view_layer.update()` first, or `matrix_world` is identity (the AGENTS.md note
  about stale matrices bites tests too: the first run measured the south side 23.6 m high).
- `[O]` `rebuild-from-source` scans all of `src/`, so a sibling's file can fail another task's
  per-task check: one run of `check-task T01` failed on `src/cpm/alley/overhead.py:48` (T05's,
  in progress); the next run passed. For the orchestrator: a per-task failure there may not
  be the task's own.
- `[O]` Room boxes (a frustum behind each opening whose back wall is an atlas cell and whose
  sides take the cell's edge texels) give real parallax at the stills' grazing angles for 5
  faces a window; looked at close (`look/a.png`, `final_close.png`).

## 10. Decision log

- **D1. The ground storey is one plane per side** (x 0 .. 96, z 0 .. 4.5), not per mass: a
  stall and its shopfront can straddle two masses (s06 spans x = 22). Each mass's stretch
  wears its style's ground band.
- **D2. Windows on a sign's rectangle are left out**, not covered: a window whose opening
  touches a wall sign's or banner's rectangle grown by 0.2 m is not made, so the wall there is
  plain for T06.
- **D3. Balcony odds +0.2 (`BALCONY_EXTRA`).** When the balcony's keep-out box grew to its
  built height (a cage's roof and washing reach 2.62 m above the floor), the count fell from 105
  to 55; the extra odds bring it to 163.
- **D4. Panes are not Principled glass**: frame bars in the pane texture's alpha over
  Transparent mixed with Glossy by Fresnel (IOR 1.5, scaled 0.9, +0.04). No refraction, so
  the room reads straight through; at grazing angles the pane reflects.
- **D5. Room boxes instead of flat backdrops** (see Surprises). Eight 256 x 256 atlases of 16
  rooms (warm, television, fluorescent, neon, grow light, blinds, two dark); about 31% of the
  dealt rooms lit, 39% of all windows with the stairwells. Three television materials flicker
  (`surge`) over one image.
- **D6. Lights (273, all point, `cpm_module_light`)**: spill outside 40% of lit rooms
  (30 W +-30%), every second stairwell window (45 W), 40% of balconies (18 to 32 W), doors
  (30 W, `door`), lobbies (60 W), roof huts (30 W). All `visible_transmission = False`; spill and
  balcony lamps also `visible_glossy = False`. Render at 960x540, 32 samples with atmos: 4.5 to
  8 s, as before them.
- **D7. Stairwell columns** (not in the first plan): one bay a mass (and a street face) holds a
  narrow window at each half-landing, always lit fluorescent; a vertical rhythm the canyon
  lacked.
- **D8. Rain-wet walls**: roughness 0.38 for tiles, 0.42 mosaic, 0.35 cladding, 0.7 the rest,
  0.55 the ground storeys (was 0.62 / 0.88 / 0.75), so the faces can take the neon's sheen.
- **D9. No back walls**: never seen from the alley or the street; end walls, roofs and the
  setback terraces are built.
- **D10. Pipes stop above a keep-out** (an elbow into the wall) when at least 8 m remain;
  behind a stall they stop at 3.15 m (the stalls' back shelves stand against the wall).
- **D11. Texel densities**: walls and ground 32 texels a metre (storey band 256 x 96, ground
  band 256 x 144, v from z 1.5 so the slab rows sit on the floors); rooms about 28 x 22
  (64 px over about 2.25 x 2.85 m); panes, doors, shutters, lobbies and strips fitted per
  opening at about 30 to 35. All inside 16 to 64.

## 11. Contract change requests

None.

## 12. Outcomes and retrospective

Delivered `src/cpm/buildings/` (8 files) and `tests/buildings/test_buildings.py`. A build of
core plus buildings: 1,147 objects (874 meshes, 273 lights) in 3.3 to 3.8 s; 74,829 faces,
the largest object 2,412 (`buildings.n2_alley_wall_00`); 73 materials, 58 images; 714 props
(253 ACs, 163 balconies, 36 laundry, 35 cable runs, 34 cages, 32 pipes, 31 dishes, 24
condensers, 20 aerials, 18 water tanks, 15 vents, 12 antennas, 12 aircraft lights, 8 huts,
4 fire escapes, 4 shacks, 4 planters, 7 junk, 2 bracket sets).

Not verified: the look beside the siblings' modules (only `atmos` + `buildings` rendered);
render time of the full scene with these 273 lights; whether T06's projectors for the "air"
holograms meet anything of mine beyond the keep-out boxes; whether T02/T03's back shelves
meet the shopfront reveals (the housings start at 3.08 m, pipes behind stalls end at 3.15 m);
the `mouth` still only under the debug light, not with atmos.

## 13. Acceptance evidence (2026-12-14)

- `node scripts/check-task.mjs T01`: PASS in 29.4 s. py-compile 9 files; unit tests 7 passed;
  build 1,147 objects; scene checks 5 pass: `file-reopens` (58 images packed), 
  `rebuild-from-source`, `alley-frame` ("south 56.7 m high, face 96.0 m; north 55.2 m high,
  face 96.0 m"; 714 props), `pixel-textures` (60 image nodes Closest, 58 images within size),
  `low-poly` (874 meshes flat, 74,829 faces).
- `node scripts/test.mjs --module buildings`: 7 passed (deterministic plan; no protrusion in a
  keep-out, with a planted probe in front of `wall_s_b01` caught; every face slot, hologram and
  span end has a keep-out; no window on a sign rectangle; 25 to 45% of dealt rooms lit, every
  kind present; tags, prefixes, Closest images, at most 3,000 faces an object, each side at
  least 36 m high and 80 m along its face; aircraft lights periodic with two levels).
- Looked at (960x540, 16 to 32 samples), with what was seen:
  - `buildings` view, stage light (`.tmp/T01/b1.png`) and `--atmos` (`final_buildings.png`):
    the canyon reads, both faces stepping up to the slot of sky; lit rooms scattered; a big lit
    transom strip near the camera (over a stall, behind an awning in the full scene).
  - `hero` with `--atmos` (`final_hero.png`): the canyon in haze and rain; a lit stairwell
    column and lit rooms down both faces; balconies and ACs read in the spill pools on the
    left; the far upper faces sink into the haze.
  - `holograms` with `--atmos`, ghosts off (`final_holograms.png`, `final_holograms2.png`):
    dense faces looking up, AC and balcony silhouettes, lit rooms, the stairwells; no sky
    silhouette of the roofs from there (the haze hides them).
  - Close, `--atmos` (`final_close.png`, from (52, -1.5, 5.5)): a stairwell window's spill
    lights its reveal, sill and the wall round it; belts, an AC, balconies readable.
  - Debug-lit inspection (`.tmp/T01/look/`, `look4/`): rooms with parallax behind framed
    panes, cages, caged and open balconies with clutter, washing, ACs with brackets, tiles;
    the roofs from above (tanks on legs, lattice masts with red lights, huts, terraces, party
    walls); the mouth (street faces with shutters, tags, posters, doors with lamps); the ground
    storey (shop insides dimmed, hatches, transoms).
- Human check (by eye, mine): the faces read as tall, dense and lived-in at night, not flat
  walls, in the close and holograms views; in the hero, under this atmos, the upper floors are
  mostly lit windows in haze.
