---
id: T02-food
title: The food stalls
status: done
depends_on: [T00]
owns: [plans/T02-food.md, src/cpm/food/**, tests/food/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**]
updated: 2026-12-15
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

Inside a slot (distance `d` from the building face; `y = sign * (4.5 - d)`): `back` d 0 to
0.45 (shelves, gas bottles, menu board on the wall), `work` d 0.45 to 1.3 inset 0.2 m from
each end, floor to 2.2 m (kept empty: the cook stands there), `counter` d 1.3 to 2.0, top
0.95 m. The awning runs from the wall (z `awning_z + 0.25`) to its front edge at d 2.35
(|y| 2.15), z `awning_z`. 24 food stalls (7 bars), 26 cooktops (two each on s01 and n04),
28 stools (four on each bar).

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

Files: `food/__init__.py` (`build(ctx)`), `food/kit.py` (a mesh batch: many parts, several
materials, one object, with per-material box UVs; the light helper; a stall's frame of
reference), `food/textures.py` (every pixel texture and material, `mat(ctx, key)`),
`food/flames.py` (flame tongues and their animation), `food/cooktops.py` (the seven
cooktops), `food/stalls.py` (frame, counter, awning, shelves, menus, lamps, stools, props,
the variation deck).

## 5. Plan of work

- M1: the kit, the textures, one stall of each type at the `food` view and at close custom
  views, looked at.
- M2: all food slots filled, variation (frame, awning, counter front, lamp) drawn from a
  shuffled deck, menus with invented names in the kit's font.
- M3: the food bars and stools; the flames' animation (scale waves on the tongues, flickering
  emission and flame light); the lights tuned under `--atmos`.
- M4: tests in `tests/food/`, `check-task T02`, the looks written down.

## 6. Validation and acceptance

- `node scripts/test.mjs --module food` passes: every food slot has a body inside its
  footprint, every cooktop is at its place (within 0.05 m), a stool under every seat, every
  flame animated and periodic, no food mesh vertex inside any `work` box, nothing inside a
  `SIGN_SLOTS` rectangle, names prefixed `food.`, at most 3,000 faces an object.
- `node scripts/check-task.mjs T02` exits 0; `food-stalls` passes for the stall and cooktop
  parts (cooks and steam reported missing until T07 and T08 land).
- Harness pictures of each stall type close and of the food zone wide (with `--atmos`, and
  from the `wok`, `noodle_bar` and `grill_smoke` still views), looked at and described below.
- Human check: each stall reads as a place where food is cooked; each of the seven types as
  its own kind of kitchen; the flames move (two frames compared).

## 7. Idempotence and recovery

The module builds from nothing into `CPM_food` on every run; materials are get-or-create by
name and every image is made once per build. Re-running a harness or the check overwrites
`.tmp/T02/` only.

## 8. Progress

- [x] 2026-12-14 Plan written by the orchestrator (design phase).
- [x] 2026-12-14 Executor: read AGENTS.md, architecture.md, the layout and the kit; plan
  body completed; status in-progress.
- [x] 2026-12-14 M1/M2/M3: `food/kit.py`, `textures.py`, `flames.py`, `cooktops.py`,
  `stalls.py`, `__init__.py` written; every food slot built in one pass (443 objects in
  `CPM_food`, 1.0 to 1.8 s a build). First harness render at the `food` view.
- [x] 2026-12-14 Looked at all seven types close, two bars and the zone wide (scratch
  multi-view script `.tmp/T02/multi.py`, one build, many cameras, 800x450, 24 samples).
  Repairs from the looks: wok flare read as pale "petals" (three passes on colour, strength
  and tongue shape, each a different change; the third reads as fire); tile splash-backs read
  as a QR code (grout now a shade of the glaze, five splash-back finishes by deck); stencil
  numbers repeated on every side panel (side panels now plain); the fryer did not read
  (burner window, glowing oil, food in raised baskets, heat lamp over a draining rack);
  roast birds read as red gems (darker lacquer).
- [x] 2026-12-14 M4: `tests/food/test_food.py`, 5 tests, all pass (7.6 s). Planted faults
  (scratch `.tmp/T02/plant.py`): a box in s01's work floor, a flame with its animation
  cleared, a cooktop moved 0.2 m: each caught by its test.
- [x] 2026-12-14 Looked with `--atmos` (T08's atmos as it stood mid-wave: rain, steam,
  fog) from the `wok`, `noodle_bar` and `grill_smoke` still cameras (taken from
  `layout.STILLS`, see Surprises) and every type close.
- [x] 2026-12-14 Acceptance run (evidence below); status done.
- [x] 2026-12-15 Review round 1, finding 5 (the wok stood fixed to the burner through the cook's
  toss): each wok (bowl, lip, ear handles, food, ladle) is now its own object
  `food.<cooktop>_wok` (`cpm_prop=wok`), its origin at the grip of the ear handle on the cook's
  left; the burner, flames, fire light and hose stay in `<cooktop>_cooktop`. The ear handles
  turned 45 degrees from the alley's axis toward the cook and tipped with the bowl (along the
  axis they were about 0.73 m from the cook's shoulder, out of an arm's reach). The toss:
  `anim.smooth` keys (144 a loop, Cycles modifier) lift the grip 5 cm and pitch the far lip up
  6 degrees about it at `toss(t, phase)` = max(0, sin(2 pi (18 t + phase))), phase =
  crc32(cooktop name) / 2**32 (`cooktops.toss_phase`), the formula `people` uses;
  `kit.Batch.box` gained `tilt`. Test first: `test_wok_tosses_with_the_cooks_hand` (builds food
  and people) failed on the old code ("s01_wok_a: the wok moves 0.000 m over a loop") and
  `test_toss_phase_pinned` failed (no `toss_phase`); after the repair 7 of 7 pass. Scratch
  probe over the loop at the 6 woks: grip rise 4.7 to 5.0 cm, bowl centre 9.0 to 9.5 cm, 18
  peaks, the hand's peak on the same frame each time, the hand 0.4 to 4.6 mm from the grip,
  the wok's nearest point to the wall d 1.370 (the work box ends at 1.30). `check-task T02`
  PASS (459 objects).

Failed repairs to any behaviour: 0 (the wok flare took three passes, each a different kind
of change, each an improvement; no repair failed and was repeated).

### Acceptance evidence (2026-12-14)

- `node scripts/test.mjs --module food`: 5 passed, 0 failed (bodies, cooktops within 0.05 m,
  stools within 0.05 m with their tops at SEAT_Z within 0.02; 39 flame objects, every one
  keyed with a Cycles modifier, changing over frames 1 to 10 and equal at f and f + 288; 9
  of 51 lights flickering, the wok fires and grill glows; no vertex or light inside any
  `work` box; nothing in a sign or hologram slot's bounds; names `food.`, one collection, at most 3,000 faces, flat; every
  image `food.`, at most 256 px, packed, sampled Closest; all seven cooktop kinds; a menu,
  gas bottle, shelf goods, utensils and crates at every stall; a light at every stall).
- `node scripts/check-task.mjs T02` in the shared tree: exit 1. py-compile PASS (7 files),
  unit-tests PASS (5), build PASS (443 objects), scene-checks 4 pass 1 fail: `file-reopens`
  PASS (111 images packed), `food-stalls` PASS ("24 food stalls, 26 cooktops, 39 flames"),
  `pixel-textures` PASS (119 image nodes Closest), `low-poly` PASS (392 meshes flat, 38,813
  faces), `rebuild-from-source` FAIL on `src/cpm/alley/overhead.py:48`, T05's file, not
  this module's (see Surprises 2). preview PASS.
- The same check in an isolated scratch copy holding only `core` and `food` (scripts,
  tests, plans copied; removed after): exit 0, every case PASS, `rebuild-from-source` "source
  clean". So the one failure in the shared tree comes from outside `src/cpm/food`.
- Counted in the build: 179 props (`cpm_prop`: 36 gas bottles, 24 menus, 24 shelf goods, 24
  utensil rails, 24 crate stacks, 17 counter trays, 7 roast rails, 7 bar place settings, and
  cooktop props), 28 stools, 51 lights (`cpm_module_light=stall`), 146 `food.` materials.
- Flames move: frames 1 and 7 of the same close view compared by PSNR on crops. Flame crops
  16.8 dB (from above) and 17.9 dB (the `wok`-like close view); static crops of shelves and
  counter 37.8 and 38.1 dB (they differ only by the flickering fire light).

### What was looked at, and seen

- Wok (s01, two burners): black woks over a blue gas ring with orange tongues licking up
  their sides, greens, chili and meat inside, a ladle; hanging roast birds at the free end;
  menu "FIRE WOK" in red over shelves of jars, bottles and bowls. With atmos, steam rises
  from both woks. Reads as a wok kitchen.
- Noodles (s04 bar, n02): a tall steel stockpot of broth with basket handles over the rim and
  a smaller soup pot; trays of noodles and greens; the bar with a yellow strip under its lip,
  bowls, chopsticks and cups before four stools. The stockpot is the least striking cooktop
  from a distance; it reads by its steam with atmos.
- Grill (s06, n05, s18 bar): a dark trough of glowing red coals under a grate, skewers
  across, small ember licks; smoke (atmos) over it; lanterns or bulbs. Reads as a skewer grill.
- Steamer (s02, n07): stacked bamboo baskets with woven lids on a pot over blue flame, a lower
  stack beside, trays of buns. Reads at once.
- Griddle (s09, n01, n16): a wide dark plate with crepes, eggs and greens, spatulas, squeeze
  bottles, a row of small blue flames under its front lip.
- Fryer (s07, n06): a stainless two-well fryer with baskets of golden pieces (one lifted), a
  draining rack under an orange heat lamp, paper cones. Reads after the repair; it is the
  dimmest stall of the seven in the close views.
- Drinks (s03, n10, s19 and n21 bars): a copper kettle over blue flame, three tall lit jars
  of pink, green, amber or violet drink, cups and a blender; on the bars a cyan strip and stools.
- Wide (from the mouth and along the bars): rows of lit stalls both sides, each with its
  valance name ("WOK 77", "RED IRON", "YAKI 3"...), varied awnings and counter fronts, warm
  pools of light, fire at the woks and grills; with atmos, steam over every cooktop and rain.
- Not yet seen: the stalls with T07's cooks in the `work` boxes and with T01's walls behind
  them (the stage has only grey ghost masses).

## 9. Surprises and discoveries

1. **`harness --view <still>` is refused.** AGENTS.md ("Commands") says `--view` takes every
   still's name; `src/harness.py` accepts only `layout.MODULE_VIEWS` keys, which hold
   `hero`, `mouth` and `club` but not `wok`, `noodle_bar`, `grill_smoke` and the others
   (observed: "unknown view 'wok'"). Work round: `--cam "x,y,z;tx,ty,tz;lens"` with the
   still's numbers from `layout.STILLS`. For the orchestrator: fix the doc or the harness
   (T00's paths).
2. **`rebuild-from-source` matches a string literal.** Its network pattern includes
   `["']socket["']`, so `mats.flat(ctx, "socket", ...)` (a bulb socket material in T05's
   `src/cpm/alley/overhead.py:48`) fails the case for every task's per-task check while that
   line exists. A false positive in T00's regex, or a name T05 can change; not this task's.
3. **Flame emission goes pastel under AgX** above about 2: orange tongues at 4 and blue at 6
   rendered as pale "petals"; orange at 1.6 and blue at 2.0 keep their colour, as the neon
   note in AGENTS.md says for signs.
4. **Tiles with black grout at a 4-texel pitch read as a QR code** at a close still's
   distance; grout a shade darker than the glaze (x 0.62) reads as tiles.
5. **AgX and the stalls' bulbs**: a 40 W point light 0.4 m under the awning lights a stall
   well on the stage and with atmos; no stall needed more.

## 10. Decision log

- D1 2026-12-14. Flames are rings or rows of four-sided tongues, coloured by a constant
  colour ramp over Generated Z (bands, no image: an image per tongue would need per-face
  UVs), see-through where the ramp's alpha falls; they move by keyframed waves on scale
  (height 36 cycles a loop, width 18 and 12) and a sway on Z rotation (9 cycles), and their
  emission and the fire lights flicker by stepped seeded keys every 2 frames. All periodic,
  no Python. Coals glow by a 3-cycle wave on their Emission Strength.
- D2 2026-12-14. Nothing of the stall enters `work`: gas hoses, utensil rails, towels and
  side panels keep to the 0.2 m end strips and the back strip; the wok has two ear handles
  along x instead of a long handle toward the cook. Tested.
- D3 2026-12-14. The valance name board stands at d 2.325, just behind the drip edge (d 2.35,
  z `awning_z`), so atmos's drips fall in front of it.
- D4 2026-12-14. The splash-back covers the wall only from 0.85 to 2.3 m, so T01's wall
  shows above and below it.
- D5 2026-12-14. A bar's top overhangs 0.25 m into the aisle (to |y| 2.25) over its stools
  at |y| 2.1, outside the slot's footprint by design; its lit strip sits under the lip.
- D6 2026-12-14. Emission levels: menus 1.4, lit name boards 1.3, bar strips 2.2, bulbs 10
  (small meshes), lit drinks 0.8, coals 3 +/- 1.2, flames 1.6 (orange), 2.0 (blue), 2.5
  (ember). Lights: bulbs 40 W, tubes 45 W, lanterns 6 W each plus a 35 W warm light, wok
  fire 30 W and grill glow 22 W flickering, the fryer's heat lamp 8 W.
- D7 2026-12-14. Variation by shuffled decks drawn in x order per side, never the same item
  twice running: 3 frames, 10 awnings, 9 counter fronts, 4 tops, 5 lamps, 6 splash-backs, 3
  stool colours; names from four invented names per type.
- D8 2026-12-14. Props carry `cpm_prop` by object (menu, gas_bottle, shelf_goods, utensils,
  crate, ingredients, roast, bowls, bottles, dispenser, cups, fried_rack, grate): 179 in all;
  parts of one prop are joined into one object, so the density count is by group, not by
  jar.

## 11. Contract change requests

None.

## 12. Outcomes and retrospective

Delivered: `src/cpm/food/` (6 files) and `tests/food/test_food.py`. All 24 food slots built
(7 bars with 28 stools), 26 cooktops of seven kinds at their places, 39 moving flame objects,
179 props, 51 lights, 146 materials, 38,813 faces; a build of the module takes 1 to 2 s.

Not verified: the stalls with the cooks (T07) and the buildings' faces (T01) beside them; the
full scene's darkness check with the food zone lit (gate's `dark-with-accents`); the 4K look
of the pixel textures; the steam over every cooktop with the final atmos (seen only with
atmos as it stood mid-wave). `check-task T02` exits 0 only without T05's current
`overhead.py` (Surprises 2). The fryer is the dimmest of the seven types and the noodle
stockpot the least striking from afar: candidates for polish (T11).
