---
id: T05-alley
title: The alley floor and what fills the space between and over the stalls
status: ready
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

## 5. Plan of work

M1, the floor with puddles, looked at low and wide with `--atmos`. M2, the clutter and the
standing tables, drawn from a shuffled deck along the free floor. M3, the overhead layer of
cables, string lights, lanterns and tarps, looked at from the `holograms` and `hero` views.

## 6. Validation and acceptance

`node scripts/check-task.mjs T05` exits 0; no prop inside a stall slot or on an anchor's
0.5 m circle (a unit test); harness pictures low on the floor and wide down the alley,
looked at. Human check: the floor reads wet, the air above the aisle reads crowded.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the wave starts.

Failed repairs to any behaviour: 0.
