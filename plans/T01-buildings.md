---
id: T01-buildings
title: The two tall buildings
status: draft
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

## 3. Scope

Owned: `src/cpm/buildings/**`, `tests/buildings/**`. Not: signs, holograms, string lights,
cables between the buildings (T05), the ends (T04).

## 4. Interfaces

Consumes `core.layout` (`BUILDING_MASSES`, `SIGN_SLOTS` as keep-out rectangles), the kit.
Provides objects in `CPM_buildings` tagged `cpm_building` (and `cpm_prop` with a kind for
ACs, fire escapes, laundry) for `alley-frame` and `low-poly`.

## 5. Plan of work

M1, the massing and the window grid on both faces with pixel textures and lit/dark windows
(room backdrops, a shuffled deck of room kinds). M2, balconies, ACs, pipes, fire escapes,
laundry, shutters and doors at street level. M3, the tops: cornices, water tanks, antennas,
aircraft lights (a slow periodic blink). Each milestone looked at from the `buildings` view
and from the `hero` view with `--atmos`.

## 6. Validation and acceptance

`node scripts/check-task.mjs T01` exits 0; `alley-frame` passes on a build of core plus
`buildings`; face counts inside §5's targets; harness pictures at a wide and a close view
looked at. Human check: the faces read as tall, dense and lived-in at night, not as flat
walls.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the wave starts.

Failed repairs to any behaviour: 0.
