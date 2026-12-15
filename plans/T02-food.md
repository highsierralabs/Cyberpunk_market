---
id: T02-food
title: The food stalls
status: draft
depends_on: [T00]
owns: [plans/T02-food.md, src/cpm/food/**, tests/food/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**]
updated: 2026-12-14
---

# T02: The food stalls

## 1. Purpose

The heart of the market: small food stalls down the alley, each one a cook's workplace. A
frame of pipe or timber, a counter, an awning or tarp, a lit menu board, a hanging bulb or
fluorescent tube, and the cooktop the stall is named for at its `COOKTOPS` place: a wok
over a ring of blue-and-orange flame, noodle pots, a skewer grill with glowing coals, stacked
bamboo steamer baskets, a griddle, a fryer. Around it: utensils, ladles, bowls, ingredient
trays in food colours, bottles, gas bottles under the counter. Some stalls are food bars,
with a counter on the aisle side and stools at the layout's `SEATS`. Each stall type looks
different from the others, so the close stills show variety.

## 2. Context and orientation

The layout's `STALL_SLOTS` with `kind == "food"` give each stall's place and type;
`COOKTOPS` give the exact cooktop places (a cook stands behind each: T07); `SEATS` give the
stools (seated patrons: T07). Steam over the cooktops is `atmos`'s (T08), raised from the
same points: do not add your own steam. Flames are yours: animated, periodic over the loop.

## 3. Scope

Owned: `src/cpm/food/**`, `tests/food/**`. Not: people, steam, signs above the stalls (T06),
clutter between stalls (T05).

## 4. Interfaces

Consumes `core.layout`, the kit. Provides objects in `CPM_food`: stalls tagged
`cpm_stall=food` with their sub-kind, cooktops tagged `cpm_cooktop`, flames `cpm_flame`,
stools `cpm_seat`, the stall lights `cpm_module_light`; read by `food-stalls`.

## 5. Plan of work

M1, one stall of each type at the `food` view, looked at close. M2, all food slots filled,
variation drawn from a shuffled deck, menus with invented names in the kit's font. M3, the
food bars and stools; the flames' animation; the lights tuned under `--atmos`.

## 6. Validation and acceptance

`node scripts/check-task.mjs T02` exits 0; `food-stalls` passes on core plus `food` for
the stall and cooktop parts it can see; harness pictures of each stall type close and of the
food zone wide, looked at. Human check: each stall reads as a place where food is cooked.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the wave starts.

Failed repairs to any behaviour: 0.
