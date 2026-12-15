---
id: T02-food
title: The food stalls
status: ready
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

Consumes `core.layout`: `stalls_of("food")` (24 stalls, 7 of them bars; sub-kinds `wok`,
`noodles`, `grill`, `steamer`, `griddle`, `fryer`, `drinks`), each `Stall`'s boxes (`back`,
`work`, `counter`, `awning`, `awning_edge`), `COOKTOPS` and `cooktops_of(stall)` (26: a
cooktop's `kind` and its place on the counter's middle line, within 0.3 m), `SEATS` and
`seats_of(stall)` (28 stools on the bars' aisle side), `SIGN_SLOTS` (keep the stalls' own
menu boards out of them). Keep each stall's `work` box clear for the cook (T07 stands one at
every cooktop's anchor). The kit (`materials`, `pixel`, `font`, `anim`).

Provides objects in `CPM_food`: each stall's bodies (frame, counter, awning) tagged
`cpm_stall=<slot name>` inside the slot's footprint; every cooktop tagged
`cpm_cooktop=<COOKTOPS name>` at its place; flames and coals `cpm_flame`; every stool
`cpm_seat=<SEATS name>`; utensils, bottles, gas bottles, menus `cpm_prop=<kind>`; lights
`cpm_module_light=stall`. Read by `food-stalls` (with T07's cooks and T08's steam) and
`people-placed` (stools under seated patrons).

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
