---
id: T00-foundation
title: Foundation - the kit, the layout, the contracts, the build, the checks and the gate
status: done
depends_on: []
owns: [plans/T00-foundation.md, scripts/**, stack.json, src/build.py, src/harness.py, src/cpm/__init__.py, src/cpm/core/**, tests/run_tests.py, tests/core/**, tests/checks/**]
reads: [architecture.md, AGENTS.md, ../Cyberpunk_building/src/cpb/core/**, ../Cyberpunk_building/scripts/**, ../Cyberpunk_building/src/build.py, ../Cyberpunk_building/src/harness.py, ../Cyberpunk_building/tests/**]
updated: 2026-12-15
---

# T00: Foundation

## 1. Purpose

Everything the eight scene tasks build against, so that they can run in parallel and each
see its own part alone: the shared kit (pixel canvas and font, materials, geometry,
animation, render setup), the frozen layout of the alley with every slot and anchor, the
build that runs the modules into one scene and saves the `.blend`, the dev harness, the
in-Blender test runner, the scene checks of `architecture.md` §6, the gate and the
per-task check. Nothing a user sees comes from this task except the frame the rest is built
in; when it is done, `node scripts/harness.mjs --only none --view hero` renders the empty
alley's stage and the gate runs green with every scene module listed as missing.

## 2. Context and orientation

- The operator allowed copying the neighbour `../Cyberpunk_building`'s
  scene kit (`src/cpb/core/`) and tooling (`scripts/`, `src/build.py`, `src/harness.py`,
  `tests/run_tests.py`, `tests/core/`, `tests/checks/`) and adapting them (opening answer 3;
  run log). It is MIT and the operator's. Copy, then adapt; do not import from it at run time.
- Each copied file keeps a one-line note in its module docstring (or a comment at the top
  for `.mjs`): `Adapted from Cyberpunk_building (MIT), <its path>, 2026-12-14.`
- Rename: package `cpb` to `cpm`; collection prefix `CPB_` to `CPM_`; tag keys `cpb_*` to
  `cpm_*`; environment variables `CPB_*` to `CPM_*`; the output file
  `build/cyberpunk_market.blend`. No `cpb` string survives in this repository's code.
- `src/cpm/core/layout.py` is new: the alley's frame (`architecture.md` §3, "Coordinates and
  massing"), pure Python, importable without Blender. It is the contract the eight scene
  tasks share; get it right, because it freezes when this task is done.
- Read the neighbour's `AGENTS.md` §3 for what Blender 5.2.2 does here; this build's
  `AGENTS.md` carries the same facts as `[N]`.

## 3. Scope

Owned: the paths in the frontmatter. Read-only: everything else, the neighbour included.
Non-goals: any scene module (`buildings`, `food`, ...): T01 to T08 write those. The
`shots` module, `tools/` and `showcase/` are T09's and T10's; the gate calls their checks
when they exist and lists them as missing until then.

## 4. Interfaces

Provides (frozen when this task is `done`):

- `src/cpm/core/layout.py`: as `architecture.md` §4 lists. In particular:
  - Frame constants: `ALLEY_X0 = 0`, `ALLEY_X1 = 96`, `ALLEY_Y = 4.5` (the faces at
    `y = +-4.5`), `AISLE_Y = 2.5` (stall fronts), `FLOOR_Z = 0`; `BUILDING_MASSES` (per side,
    boxes with heights 36 to 48 m and setbacks); `STREET_END` (the cross street: road and
    sidewalk boxes, the far buildings' face at `x = -16`, the vehicle lanes); `CLUB_END` (the
    club's front plane at `x = 96`, its entrance box on the axis, its sign slot, the queue
    line); `MARKET_SIGN` (the arch or banner over the mouth).
  - `STALL_SLOTS`: name to `Stall(side, x0, x1, depth, kind, sub)`, at least 28 slots
    (at least 14 food, at least 10 parts), interleaved as §3 says; `kind` is `food` or
    `parts`; `sub` names the stall type (`wok`, `noodles`, `grill`, `steamer`, `griddle`,
    `fryer`, `drinks` for food; `chips`, `boards`, `cables`, `screens`, `repair`, `drives`
    for parts). Some food stalls are food bars (`bar=True`): a counter on the aisle side.
  - `COOKTOPS`: name to `Cooktop(stall, x, y, z, kind)`, at least one per food stall: where
    `food` builds the cooktop and `atmos` raises steam.
  - `SEATS`: name to `Seat(stall, x, y, z, heading)`: food-bar stools on the aisle side,
    at least 14 (at least 12 filled by `people`).
  - `SIGN_SLOTS` (wall signs and blade signs, at least 48, each with a module that fills
    it), `HOLO_SLOTS` (at least 6 large hologram volumes over the aisle, 6 to 22 m up).
  - `PEOPLE_ANCHORS`: name to `Anchor(x, y, z, heading, pose, role, group, support)`, at
    least 90: a cook behind every cooktop, a merchant at every parts stall, patrons standing
    at stall fronts, seated patrons at `SEATS`, at least 4 groups of 3 to 6 at standing
    tables or under awnings, the club's queue and bouncer. Roles: `cook`, `merchant`,
    `browser`, `seated`, `group`, `queue`, `bouncer`, `passer`. Every anchor stands on free
    floor (not inside a stall body, a table or another anchor's 0.5 m circle): a unit test
    proves it.
  - `STILLS`: ten names, in the film's order, each with a rough camera place, target and lens
    (T09 refines them inside `shots`): `mouth`, `wok`, `noodle_bar`, `grill_smoke`,
    `holograms`, `parts_bins`, `screens`, `groups`, `club`, `hero`. The hero is last.
  - `MODULE_VIEWS`: one harness camera per module, plus `hero`, `mouth`, `club` and
    `test_wall`.
- `palette`, `pixel`, `font`, `materials`, `geom`, `anim`, `scene`, `render`, `runner`,
  `stage`: the neighbour's API, renamed. `materials` gains `steam` (a soft transparent card
  whose density moves with the loop) and `screen` (a pixel screen played from a sprite sheet,
  like `hologram`). `palette` gains food colours (broth, noodle, chili, greens, meat).
- `scene.MODULES = ("atmos", "buildings", "ends", "alley", "food", "parts", "signs",
  "people", "shots")`; `scene.TAGS` for everything a check finds (stalls with their kind,
  cooktops, steam, flames, seats, bins, parts, screens, people with their role and group,
  neon, holograms, fog, rain, vehicles, the club's entrance and sign, buildings, shots,
  glass, module lights, instancers). Each tag's docstring says which check reads it.
- `tests/checks/`: one function per case of `architecture.md` §6 that reads the built file:
  `file-reopens`, `cameras-render`, `alley-frame`, `food-stalls`, `parts-stalls`,
  `people-placed`, `neon-holo`, `rain-and-fog`, `dark-with-accents`, `pixel-textures`,
  `low-poly`, `rebuild-from-source`. Each case reads what its row says it reads, and fails
  with a message naming what is missing. A case whose module is not built yet is reported
  as `skip` with the reason under `--allow-missing`, and fails otherwise.
- `scripts/gate.mjs`: the gate of §6, writing a `gcg-result/1` file to `GCG_RESULT` when the
  runner starts it (see the neighbour's gate and `AGENTS.md`), with one case per member and
  per scene check, and `moves-through-stills` as a member that runs
  `showcase/check_moves.py` (T10) when it exists. Prints every line that qualifies a pass.
  Under ten minutes on this machine.
- `scripts/check-task.mjs <id>`: compile, the module's tests, a build of core plus the
  module, the scene checks that need only it, and a preview `.tmp/<id>/check.png`.

## 5. Plan of work

**M1. Copy and rename.** Copy the neighbour's kit and tooling, rename as §2 says, note the
origin in each file, drop what this build does not use (`mcp_rebuild.py`, the café-, stair-
and loop-specific checks). Proof: `node scripts/test.mjs --module core` runs the copied core
tests green (with layout tests skipped until M2), and `grep -ri cpb src scripts tests` finds
nothing.

**M2. The layout.** Write `layout.py` for the alley as §4 says, with unit tests that need no
Blender: slots inside the alley and not overlapping, every cooktop inside a food stall, every
seat on the aisle side of a food bar, every anchor on free floor, the counts of §5 of the
design, every still's target inside the scene. Proof: the tests, and a top-down plot of the
layout rendered on the stage (`--view top`, a flat diagram drawn with the kit's boxes) looked
at.

**M3. Kit additions.** `materials.steam`, `materials.screen`, the new palette entries, the
tags. Proof: unit tests, and one harness render of a test wall carrying each new material.

**M4. Build, harness, stage.** `src/build.py`, `src/harness.py`, the stage (a floor at the
alley's size, dim light, two grey ghost masses for the buildings when asked), the module
views. Proof: `node scripts/build.mjs` builds an empty scene and saves it with the file
browser's folder cleared; `node scripts/harness.mjs --only none --view hero --out
.tmp/T00/hero.png` renders the stage, looked at.

**M5. The scene checks and the gate.** Every case of §4, the gate and the per-task check.
Show each scene check failing once: for each, a scratch scene (in `.tmp/T00/`) that lacks
what the case is about, and the case failing on it (the case "can fail"). Proof: `node
scripts/gate.mjs --allow-missing` passes, listing every scene module as missing; `node
scripts/gate.mjs` fails, naming them; the planted scratch scenes fail their cases.

## 6. Validation and acceptance

- `node scripts/plans-check.mjs --unowned` passes.
- `node scripts/test.mjs --module core` passes; the count is in Progress.
- `node scripts/gate.mjs --allow-missing` exits 0 in under 10 minutes and lists each missing
  module as a qualification; `node scripts/gate.mjs` exits nonzero for the same tree.
- `node scripts/harness.mjs --only none --view hero` and `--view top` render, looked at.
- No `cpb` string in `src/`, `scripts/`, `tests/`.
- Each scene check shown failing once on a scratch scene built to lack its subject (a table
  in Outcomes: case, how it was made to fail, the message it printed).

Human checks: the layout's top-down diagram makes sense as a market (stalls down both
sides, an aisle, groups and seats where a person would put them).

### Planted faults (2026-12-15, the gaps pass)

From the fault pass on 8f130ba (one copy per fault, each built by its own strict gate). "Now"
is the scene checks with `tests/checks/` as changed (D15 to D17), run with the gate's
arguments (`--allow-missing 0`, 480x270, 16 samples) on each fault's built file, and the
strict gate on a copy of 8f130ba with the same files (Progress). F05 is listed for
completeness: nothing was changed for it.

| Fault | Requirement and its path | The fault | Case expected to catch it | Before | Now | Still unshown |
|---|---|---|---|---|---|---|
| F02 | R2, the alley and its ends | `src/cpm/ends/neon.py:239` the club sign's frame normal reversed: its lettering built on the wall side of the board | alley-frame | Nothing failed: alley-frame PASS ("emissive club sign" found), neon-holo and cameras-render PASS | alley-frame FAIL: "club sign not seen from the club camera: hidden from render, the picture's mean luma moves by 0.0002 (at least 0.0073)" | Whether any other sign faces the right way; the club sign from any camera but club, at any frame but 1; a sign seen but unreadable |
| F03 | R3, food stalls and steam | `src/cpm/atmos/steam.py:50-51` the steam and smoke opacity 0 (the cards move, fully transparent) | food-stalls | Nothing failed: food-stalls PASS "steam over 26 cooktops" | food-stalls FAIL: "steam not seen from the grill_smoke camera: hidden from render, the picture's mean luma moves by 0.0009 (at least 0.0028)" | Steam over the other 25 cooktops (only grill_smoke's camera is read: the sum over its frame); steam that is visible but static in look |
| F04 | R3, parts bins | `src/cpm/parts/kinds.py:294` a heaped part's z without the mound height: parts under the junk mound | parts-stalls | Nothing failed: parts-stalls PASS, the same 305 bins and 40947 parts | parts-stalls FAIL: "parts not seen from the parts_bins camera: hidden from render, the picture's mean luma moves by 0.0063 (at least 0.0094)" | Bins outside the parts_bins frame; a third of the parts' contribution survives the fault, so the threshold is half, not the rule's third (D15) |
| F05 | R4, people | `src/cpm/people/body.py:342` the root scaled to 0.01 | people-placed | Caught by a unit test (`people.test_people.test_root_turns_to_the_heading`); people-placed PASS | Unchanged (nothing changed for F05) | As the fault pass said: a size error in the parts' meshes or a child's scale |
| F06 | R5, neon and holograms | `src/cpm/signs/__init__.py:381` opacity read as transparency (5 to 15%) | neon-holo | Nothing failed: neon-holo PASS "8 holograms animated", dark-with-accents PASS | neon-holo FAIL: "holograms not seen from the holograms camera: hidden from render, the picture's mean luma moves by 0.0005 (at least 0.0033)" | The holograms outside the holograms camera (the hero's bowl and dancer, the far end's); faint but present holograms above the threshold |
| F07 | R5, fog and rain | `src/cpm/atmos/rain.py:35` `RAIN_ALPHA` 0 (the streaks move, fully transparent) | rain-and-fog | Nothing failed: rain-and-fog PASS (moves 1.498 m in 7 frames) | rain-and-fog FAIL: "rain not seen from the hero camera: hidden from render, the picture's mean luma moves by 0.0001 (at least 0.0028)" | Rain in the film's other shots and frames (the hero at frame 1 only); fog's look (the fog is still read only for density) |
| F08 | R6, pixel sampling | `src/cpm/buildings/mats.py` `surf` and `metal`: two 1-2-1 blur passes before `to_image`, nodes still Closest | pixel-textures | Nothing failed: pixel-textures PASS "731 image nodes Closest" | pixel-textures FAIL: "textures of buildings softened: the median share of equal adjacent texels over its 58 images is 0.215 < 0.264" | Softening of a minority of a module's images (the median moves little); a dithered texture blurred (people's median is 0.062 already); that the texels read at a shot's distance |
| F09 | R6, geometry | `src/cpm/buildings/mesh.py:185` a Weighted Normal modifier on every building mesh | low-poly | Caught by a unit test only (`buildings.test_buildings.test_build_tags_budgets_and_frame`); low-poly PASS "4631 meshes flat" | low-poly FAIL: "buildings.aircraft_light_0 has a WEIGHTED_NORMAL modifier; ... (+868 more)", and the unit test still fails (strict gate in F09's copy, Progress). Also planted in a scratch copy: a Weighted Normal modifier on every alley mesh; `check-task T05`: the alley's 14 unit tests pass, low-poly FAIL "alley.a_board_n01_griddle has a WEIGHTED_NORMAL modifier; ... (+507 more)" | Smooth shading made inside a material (a Bevel or a normal map that bends the shading), or by a Geometry Nodes node other than Set Shade Smooth (a Set Mesh Normal node, which 5.2.2 may have; not looked for) |

## 7. Idempotence and recovery

Every script is safe to re-run; builds write only `build/` and `.tmp/`. Delete `build/` and
`.tmp/T00/` to start clean.

## 8. Progress

- [x] 2026-12-14 Plan written by the orchestrator (design phase).
- [x] 2026-12-14 21:25 Started (`status: done`). Read AGENTS.md, architecture.md, this
  plan, T01 to T10's draft plans, and the neighbour's kit, tooling, tests and checks.
- [x] 2026-12-14 21:28 M1: kit and tooling copied from the neighbour, `cpb` renamed `cpm`, the
  origin note added to every copied file (35 files); `mcp_rebuild.py` and the neighbour's
  café, stair, street and loop checks not copied.
- [x] 2026-12-14 21:35 M2: `layout.py` written; `tests/core/test_layout.py` 21 tests green
  under plain Python (3.14 and 3.8.6: the layout needs no Blender) and in Blender.
- [x] 2026-12-14 21:45 M3: `materials.steam`, `materials.screen`, `materials.density_socket`,
  food, fire and parts colours, `anim.FILM_*`, the tag vocabulary; kit demo rendered and looked
  at (below).
- [x] 2026-12-14 21:40 M4: stage rewritten for the alley (ground at both levels, moonlight,
  test wall, ghost masses, the layout diagram), harness `--ghosts` and the `top` view
  (orthographic), `build.mjs` saves an empty scene with the file browser cleared.
- [x] 2026-12-14 21:50 M5: twelve scene checks, the gate (with `moves-through-stills` and a
  strict mode), the per-task check; all twelve pass on toy modules and each fails on a planted
  fault (Outcomes).
- [x] 2026-12-14 21:55 Acceptance run (evidence in Outcomes); `status: done`.

Counts at the end: core unit tests 66 passed, 0 failed, 0 skipped (`node scripts/test.mjs
--module core`, 3.6 s); py-compile 37 files, 0 errors.

- [x] 2026-12-14 22:25 (orchestrator, during wave 1, from T02's report) Two fixes in T00's paths: `rebuild-from-source`'s network pattern took any quoted `"socket"` for a network module and failed every per-task check on a material named so in `src/cpm/alley/`; a quoted module name now counts only as what `__import__` or `import_module` is given (`tests/core/test_r10_patterns.py` failed once on the old pattern, passes on the new; core 68 pass). `src/harness.py` now takes a still's name as `--view` (AGENTS.md said it did), tried with `--view wok`.

- [x] 2026-12-15 03:02 (orchestrator, from the stranger's pass) `core.render.configure` now turns off every `use_stamp*` setting: Blender's defaults wrote the .blend's own path, the date and the render time into every PNG and JPEG, and all ten release stills carried the build folder's path. `tests/core/test_render.py::test_configure_writes_no_metadata_into_pictures` failed once on the old `configure` (eight stamp settings on) and passes on the new (core 69 pass). Cycles' own statistics (`Blender:cycles.*`: samples and timings) are still written; they hold no path or name.

- [x] 2026-12-15 03:20 (the gaps pass, for the orchestrator) Measured on the fault pass's builds of 8f130ba and of each fault: render-to-render noise (same seed 0.0000 and 0.00004; seeds 0 and 1: MAD 0.013 to 0.026, mean luma at most 0.00055) and each thing's contribution to its camera (D15).
- [x] 2026-12-15 03:30 (the gaps pass) `cpm_checks.seen_part` and `Env.strict` (`run_checks` sets it from `--allow-missing 0`); five "seen" parts: `alley-frame` the club sign, `food-stalls` the steam, `parts-stalls` the parts, `neon-holo` the holograms, `rain-and-fog` the rain (D15). Each failed on its fault's built file with the gate's arguments and passed on 8f130ba's (section 6, Planted faults).
- [x] 2026-12-15 03:30 (the gaps pass) `pixel-textures` reads each module's median share of equal adjacent texels against 0.6 of its 8f130ba figure (D16): failed on F08, passed on 8f130ba.
- [x] 2026-12-15 03:30 (the gaps pass) `low-poly` bans custom split normals, Weighted Normal and Normal Edit modifiers and Geometry Nodes smoothing in every module (D17): failed on F09, and on a scratch copy of 8f130ba with a Weighted Normal modifier on every alley mesh (`check-task T05`: the alley's 14 unit tests pass, low-poly fails); passed on 8f130ba.
- [x] 2026-12-15 03:46 (the gaps pass) The strict gate in a copy of 8f130ba with these files: every member passes but `plans-check` ("--unowned needs git, and a repository at the root": the copy has no repository; environmental); 12 scene cases pass; GATE in 160.6 s against 125.9 s for the same copy without them in the fault pass. `scene-checks` 76.9 s against 42.2 s: about 33 s added (five more renders at gate size and the texel read), measured while T11 rendered stills on the same GPU, so an upper bound. `node scripts/test.mjs --module core` in that copy: 68 passed (8f130ba has 68; the tree's 69th is the stamp test).
- [x] 2026-12-15 03:49 (the gaps pass) The strict gate in a copy of F09's tree with these files: GATE FAIL on `unit-tests` (`buildings.test_buildings.test_build_tags_budgets_and_frame`) and `low-poly` ("buildings.aircraft_light_0 has a WEIGHTED_NORMAL modifier; ... (+868 more)"), the other 11 cases pass. `check-task T04` in the 8f130ba copy: PASS; `alley-frame` qualified "club sign seen from the club camera: not checked (no camera tagged cpm_shot=club)" (one module built, not strict).

- [x] 2026-12-15 03:56 (orchestrator, from the gaps pass's report) `check-task` prints each case's qualifications under it, as the gate does under its verdict: a part a case did not run (the club camera absent from T04's build) was shown as a plain PASS, its reason only in `.tmp/<task>/checks.json`. Seen before the change in the gaps pass's report, after it in `node scripts/check-task.mjs T04` ("qualified: club sign seen from the club camera: not checked (no camera tagged cpm_shot=club)").

- [x] 2026-12-15 04:55 (review round 1, finding 9) `rain-and-fog`'s end probe read frames 2153-2160, after the film: `anim.FILM_FRAMES` (2160) counts the rendered clip frames, not the film's 1944. `checks_r5.py` now probes 1937-1944 (`FILM_END = 9 * (FILM_SHOT - FILM_DISSOLVE) + FILM_CLOSE`), and its docstrings and pass note name the frames read; `src/cpm/core/` unchanged. A scratch copy of a HEAD build with every Geometry Nodes Scene Time frame held at 1930 over 1930-1950 (rain still over the film's last frames, moving after them): HEAD's case PASS ("moving at frames 1, 1081, 2153"); now FAIL "atmos.rain does not move at frame 1937 (0.00000 m in 7 frames)"; the unchanged build PASS ("moving over frames 1-8, 1081-1088, 1937-1944 (the film ends at 1944 ...)"). The strict gate in a copy of HEAD with this round's files: every member passes but `plans-check` (no repository in the copy; environmental), 12 scene cases pass, 169.8 s. `tests/atmos/test_atmos.py` (T08's) probes 2153-2160 the same way: reported, not changed.

Failed repairs to any behaviour: 0. (Two defects of my own found by looking and fixed once
each: the partial-module skip, and the still markers in the diagram; see Surprises.)

## 9. Surprises and discoveries

- **Under AgX, brighter neon lowers `dark-with-accents`' bright-and-saturated share** `[O]`.
  On the toy scene (flat neon panels in all 54 sign slots, hero view): neon strength 30 gave a
  median luminance of 0.216 (the light floods the walls); 8.0 gave a share of 0.77%; 3.0 gave
  0.90%; 1.5 with fuller hologram sprites gave 1.5% and a median of 0.027 (pass). The bright
  panels render pastel, nearly white, in the middle. T06 and T08 should keep sign emission low
  (about 1.5 to 3) and get glow from bloom, or the 1% target will be hard to meet. The neighbour's
  note (hologram emission above about 2 turns pastel) holds for neon too.
- **A case with `needs` met was skipped for a missing optional module** (people-placed without
  food, seen in a toy run of `check-task T07`). Fixed in `run_checks.py`: the partial-module
  skip applies only to cases with no `needs`. Shown passing after the fix.
- **The diagram's still markers enclosed the camera** when the harness rendered from a still's
  own view with `--massing` (a flat green frame, seen by eye). The marker now sits 0.6 m behind
  each camera and its aim line starts 1 m ahead.
- The per-task check writes into `.tmp/<id>/`: running it for a sibling id (to test the
  selection) creates that sibling's scratch folder; I removed `.tmp/T02/` and `.tmp/T07/`
  after testing with toy modules.
- The layout imports under the system `python` (3.8.6) as well as Blender's: `cd src; python
  -c "from cpm.core import layout; layout.describe()"` prints the whole market.

For the next agents (the orchestrator may carry these to AGENTS.md):

- Headings are degrees counter-clockwise from +X (0 toward the club, 90 north, 180 toward the
  street, -90 south), not the neighbour's. `layout.yaw(heading, model_front)` turns a model:
  a figure built facing -Y uses `model_front=-90`.
- A person's root object goes at the anchor's floor point, also when seated
  (`Anchor.seat_height` says how high the seat is); `people-placed` reads the root.
- `cpm_stall` is valued with the slot's name (`s01_wok`), not with "food" or "parts" (T02 and
  T03's drafts say otherwise); kind and sub-kind come from the layout. People carry three tags
  on the root: `cpm_person` (anchor), `cpm_role`, `cpm_group`.
- Steam (atmos) is one object per cooktop tagged `cpm_steam=<cooktop>`; `materials.steam`
  gives a moving card (texel-snapped; `texels=0` for smooth).
- Parts count only as origins of objects tagged `cpm_part` or as instances of an instancer
  tagged `cpm_part`: parts realized into one mesh are not counted.

## 10. Decision log

- **D1. The market's size, above §5's minimums.** 41 stalls (24 food, 7 of them bars; 17
  parts), 26 cooktops (two on the two big wok stalls), 28 bar stools of which 20 are filled,
  5 standing tables, 135 people (26 cooks, 17 merchants, 25 browsers, 20 seated, 6 groups of 3
  to 6 = 25, 9 in the queue, a bouncer, 12 passers-by), 56 sign slots (54 for signs, 2 for
  ends), 8 hologram slots, 17 cable spans. Why: "detailed and dense" is the intent; stalls
  2.0 to 3.6 m with 0.6 to 1.0 m gaps fill both sides from x 3 to 85.5, leaving nooks for
  groups (north 19.6 to 23.4 and 70.2 to 74.4, south 69.6 to 73.5), two door gaps and the
  forecourt (x 89 to 96).
- **D2. Stall positions are computed at import from a per-side sequence** of (sub-kind, width,
  gap before, options) in `layout.py`; that sequence is the frozen data. `describe()` prints
  the resulting table. Why: one place to read and no arithmetic slips between neighbours.
- **D3. Zones by share, not by walls**: food is at least 70% of the stalls whose middle is at x
  < 33, parts at least 70% for x 33 to 66, food at least 85% from 66 on with 5 of the 7 bars;
  13 food/parts seams along the two sides ("alongside"). Tested.
- **D4. Inside a stall**: `back` (0 to 0.45 m from the face), `work` (0.45 to 1.3, where the
  cook or merchant stands, 0.2 m in from the ends), `counter` (1.3 to 2.0 at the aisle, top
  0.95 m); awning overhang 0.35 m; cooktops on the counter's middle line (on a bar, at x0 +
  0.7); stools 0.4 m into the aisle, 0.6 m apart. Free floor for anchors = outside every stall
  footprint, table and the club entrance, except a cook's or merchant's own `work` box.
- **D5. The heading convention** is the standard one (0 = +X, counter-clockwise), since the
  alley runs along X; the neighbour's (0 = facing -Y) suited a street facade.
- **D6. The market sign and the club sign are SIGN_SLOTS filled by `ends`** (`market_sign`,
  `club_sign`); `MARKET_SIGN` is the first of them. T04's and T06's drafts left it to the layout.
- **D7. Checks with `partial` modules.** `alley-frame` (buildings, ends), `food-stalls` (food,
  people, atmos), and the optional parts of `people-placed` (food: stools), `neon-holo` (ends:
  its two slots) and `rain-and-fog` (alley: wet ground) check what is present and qualify a
  pass by what is not. Why: each scene task's per-task check then checks its own part of a
  shared case (T01 and T04 share `alley-frame`, T02, T07 and T08 share `food-stalls`), without
  growing the cases beyond §6.
- **D8. A strict gate.** Without `--allow-missing`, a skipped scene check fails ("skipped, and
  the gate does not allow it"), and so does a missing `showcase/check_moves.py`.
- **D9. Thresholds I set (targets, movable with an entry here):** `alley-frame` height 30 m,
  face run and road-to-club 80 m, 2 moving vehicles over one second; `food-stalls` cooktop
  within 0.3 m, steam within 0.6 m across and rising 0.5 m, moving over 12 frames;
  `parts-stalls` at least 2 bins a stall each holding at least 6 parts; `people-placed` within
  0.3 m across and 0.5 m up, at least 40 faces a person, counts from §5; `neon-holo` 40 slots
  of coloured neon (saturation 0.6), 6 animated holograms; `rain-and-fog` fog density 0.005,
  rain of 50 points moving at frames 1, 1081 and 2153 (start, middle, end of the film's 2,160
  frames); `low-poly` 3,000 faces an object, 1,200,000 in the scene.
- **D10. Density is reported, not decided**: `alley-frame`'s note counts props (objects or
  instances tagged `cpm_prop`), neon, holograms and people against §5; no case fails on them
  (§1: density is judged by eye; §6 has no density case).
- **D11. `neon-holo` merges the neighbour's `neon-present` and `holo-animated`** into the one
  case §6 names, keeping both halves' planted-fault lessons (white neon does not count; a
  frame index must reach the sprite sheet through inputs its nodes read).
- **D12. The `cpb` grep.** §2 asks each copied file to name its origin path, and those paths
  contain `cpb` (`src/cpb/core/anim.py`); the acceptance line asks for no `cpb` string. I kept
  the provenance: `grep -rni cpb src scripts tests` finds only the 14 origin-note lines that name a `src/cpb/` or `cpb_checks.py` path (and
  ignored `__pycache__` files); no identifier, tag, collection or variable says `cpb`.
- **D13. The steam card is snapped to texels** (24 cells across by default) so it matches the
  pixel look; `texels=0` gives the smooth card.
- **D14. `moves-through-stills` interface** (the gate runs T10's script):
  `blender -b <built.blend> -Y --python-exit-code 1 -P showcase/check_moves.py -- --result
  <json> --root <repo>`; exit 0 passes; `{"note": "..."}` in the result file is printed.
- **D15. "Seen" parts (2026-12-15, the planted-fault gaps pass; the orchestrator chose the
  cameras and the threshold rule).** `cpm_checks.seen_part` renders a still camera at the
  check size (480x270, 16 samples, frame 1: the picture `cameras-render` reads, from the
  cache) and again with a thing hidden from render, and requires the absolute difference of the
  two pictures' **mean luma** to reach a threshold. Not their mean absolute difference: two
  renders with the same seed in one process differ by 0.0000 (club) and 0.00004 (hero), but
  seeds 0 and 1 differ by 0.013 to 0.026 (MAD), and hiding a transparent thing reshuffles the
  samples behind it, so under the faults the MAD kept 24 to 59% of the real contribution (F03
  0.0056 against 0.0125, F06 0.0104 against 0.0177, F07 0.0049 against 0.0133) and a third of
  it would not have failed them. The mean luma averages that noise out: seed to seed it moved
  0.00055 at most over the five cameras (`SEEN_NOISE`). Contributions at 8f130ba and under each
  fault, and the thresholds (the larger of a third of the contribution and five times
  `SEEN_NOISE`, 0.0028):

  | Part (case, camera) | 8f130ba | Under its fault | Threshold | Base margin |
  |---|---|---|---|---|
  | club sign (`alley-frame`, club) | 0.0218 | 0.0002 (F02) | 0.0073 (a third) | 3.0x |
  | steam (`food-stalls`, grill_smoke) | 0.0072 | 0.0009 (F03) | 0.0028 (noise) | 2.6x |
  | parts (`parts-stalls`, parts_bins) | 0.0188 | 0.0063 (F04) | 0.0094 (half) | 2.0x |
  | holograms (`neon-holo`, holograms) | 0.0098 | 0.0005 (F06) | 0.0033 (a third) | 3.0x |
  | rain (`rain-and-fog`, hero) | 0.0075 | 0.0001 (F07) | 0.0028 (noise) | 2.7x |

  **The parts part departs from the rule:** parts sunk under the heaps' mounds (F04) still
  moved the mean luma by a third of the real figure (0.00629 against a third of 0.0188,
  0.00627), so a third would pass F04; half is used. Each part runs when its camera and its thing
  are present; absent, its reason is a qualification of the pass, or a failure in the strict
  gate (`env.strict`, from `--allow-missing 0`). The renders with the thing hidden add five
  renders at gate size to the gate (about 4 s each here, while another task rendered).
- **D16. `pixel-textures` reads the pixels** (the gaps pass): each module's median, over its
  images (`<module>.*`), of the share of adjacent texel pairs across and down with equal RGB,
  must be at least 0.6 of its figure at 8f130ba (`EQUAL_SHARE_8F130BA`: alley 0.144, atmos
  0.621, buildings 0.440, ends 0.334, food 0.725, parts 0.165, people 0.062, signs 0.285); a
  module not in the table, at least 0.15. The brief's floor (about half the lowest module
  median, not below 0.15) cannot hold here: people's dithered textures have a median of 0.062
  and alley's 0.144, under 0.15, and both are under the softened buildings' 0.215 (F08), so no
  one floor passes 8f130ba and fails F08. 0.6 catches F08 (0.215 against 0.264) with every
  module at 1.67x its floor at 8f130ba. A module whose textures change on purpose (T11) moves
  its figure in the table with an entry here.
- **D17. `low-poly` bans the causes of smooth shading, in every module** (the gaps pass): a
  mesh with custom split normals; a Subdivision, Multiresolution, Weighted Normal or Normal
  Edit modifier; a Geometry Nodes modifier whose group, or a group nested in it, holds a Set
  Shade Smooth node whose Shade Smooth input is linked or true, or is named Smooth by Angle.
  At 8f130ba no mesh has custom normals, the only modifiers are 107 Geometry Nodes ones, and the
  one Set Shade Smooth node (`atmos.rain_fall`) sets smooth to false. A Weighted Normal
  modifier gives corner normals with no face flagged smooth, which the old case missed (F09).

## 11. Contract change requests

None.

## 12. Outcomes and retrospective

**Delivered (frozen now):** `src/cpm/core/` (layout, palette, pixel, font, materials, geom,
anim, scene, render, runner, stage), `src/build.py`, `src/harness.py`, `tests/run_tests.py`,
`tests/core/` (11 files, 66 tests), `tests/checks/` (framework, runner, 12 cases in
`checks_r1/r2/r3/r4/r5/r6/r10.py`), `scripts/` (gate, check-task, build, harness, test,
py-compile, `lib/`), `stack.json` unchanged.

**Acceptance, each run by me on 2026-12-14:**

| Item | Result |
|---|---|
| `node scripts/plans-check.mjs --unowned` | OK |
| `node scripts/test.mjs --module core` | 66 passed, 0 failed, 0 skipped (3.6 s) |
| `node scripts/gate.mjs --allow-missing` | exit 0, `GATE PASS in 10.9 s`; qualifications list the 9 modules as not present, the 10 skipped cases with their reasons, and `showcase/check_moves.py not present (T10)` |
| `node scripts/gate.mjs` | exit 1, `GATE FAIL in 10.7 s: modules-present, scene-checks, moves-through-stills,` and the 10 skipped cases |
| Under the evidence runner's variables (`GCG_RUN_ID`, `GCG_RESULT`) | a `gcg-result/1` file: environment {blender 5.2.2, device, platform, node, mode}; 19 cases (7 members, 12 scene checks) |
| `node scripts/check-task.mjs T00` | PASS in 13.9 s (py-compile, 66 unit tests, build, 4 cases: 2 pass, 2 skip on an empty scene, preview) |
| Toy modules (`.tmp/T00/toys`, all nine) through the gate: `--allow-missing --extra-modules .tmp/T00/toys` | GATE PASS in 13.3 s: all 12 scene checks pass (568 objects) |
| `harness --only none --view hero` and `--view top` | rendered and looked at (below) |
| `.blend` scan | the saved `build/cyberpunk_market.blend`, the gate's and a 6 MB toy build hold neither the account name, the machine name, a `Users` folder nor `Documents` (counts 0) |
| `cpb` | see D12 |

**Each scene check failing on a scratch scene built to lack its subject** (`node
.tmp/T00/plant.mjs`: toy modules with one fault switched on, built, then the one case run on
the saved file in a fresh Blender that does not allow scripts; 15 of 15 failed):

| Case | How it was made to fail | Message it printed |
|---|---|---|
| file-reopens | a building part with a driver whose expression calls `len()` | `object buildings.mass_s1: driver on location needs Python ("len('ab') * 0")` |
| cameras-render | both still cameras at the hero camera | `shot_club and shot_hero are the same picture (mean difference 0.0000)` |
| alley-frame | every building mass 20 m high | `the south building stands 20.0 m < 30; the north building stands 20.0 m < 30` |
| alley-frame | the vehicles not animated | `0 moving vehicles (of 2 tagged) < 2` |
| food-stalls | food stalls without cooktops | `s01_wok_a: no cooktop; s01_wok_b: no cooktop; ... (+20 more)` |
| food-stalls | steam cards with a plain, unanimated material | `steam does not move over 26 cooktops, e.g. s01_wok_a` |
| parts-stalls | the bins built empty | `s05_chips: 0 bins holding at least 6 parts < 2; ... (+11 more)` |
| people-placed | nobody on the bar stools | `no person at seated_s04_noodles_seat1; ... (+15 more)` |
| neon-holo | every sign slot lit with white neon | `coloured neon (saturation >= 0.6) in 2 sign slots < 40; 2 of 56 emissive tubes coloured` |
| rain-and-fog | the rain not animated | `atmos.rain does not move at frame 1 (0.00000 m in 7 frames); ... at frame 1081 ...; ... at frame 2153 ...` |
| rain-and-fog | the alley floor dry (plain material) | `no wet ground material in the alley` |
| dark-with-accents | a bright white sky | `median luminance 0.248 > 0.12; bright saturated share 0.0097 < 0.01` |
| pixel-textures | the building texture sampled Linear | `material buildings.wall: cpm_tex samples Linear` |
| low-poly | a Subdivision modifier on a building mass | `buildings.mass_n1 has a SUBSURF modifier` |
| rebuild-from-source | a material named without a module prefix | `material Material.toy has no module prefix` |

**What I looked at and what I saw:**

- `.tmp/T00/top.png` (`--view top`, 1920x360, orthographic): stalls down both sides of the
  aisle, food orange and parts blue, interleaved; counters along the aisle edge with red
  cooktops; yellow stools on the aisle side of the bars (one near the street end, the rest near
  the club); pink groups in the three nooks and around the two aisle tables near the club; the
  magenta queue along the south wall at the club end with the red bouncer by the door; white
  passers in the aisle; green browsers in front of stalls; the still cameras' markers and aim
  lines; grey cable spans across. It reads as a market (the human check of §6).
- `.tmp/T00/hero.png` (`--only none --view hero`): the two ghost buildings as a dark canyon,
  the stepped slot of sky, the club's ghost closing the far end, the floor faintly lit.
- `.tmp/T00/hero_massing.png` (hero with the diagram): the same canyon with stalls, people
  markers, pink sign panels on both faces and blades, cyan hologram volumes over the aisle,
  cable spans and the market sign's bar at the frame's bottom edge.
- `.tmp/T00/kit_demo_f001.png` and `_f061.png` (the test wall with the new materials, wide):
  the test wall's texels crisp, its glyphs not mirrored; the screen plays its sheet (OK0 to OK2
  at frame 1, OK3 to OK5 at frame 61); the hologram's bar moved; the neon tube pink but pale;
  the steam a grey cloud of square cells over the pot, its shape different between the frames.
- `.tmp/gate/pictures/shot_hero.png` of the toy scene at neon 30 (bright walls, pastel panels),
  which led to the first Surprise.

**Not verified:**

- The gate's time on the real scene (10 minutes budget): 11 s now with nothing built and 13 s
  on the toy scene; the build, the rain probes (six frame changes) and ten still cameras at
  480x270 will cost more. Not known until the wave.
- `moves-through-stills` has never run: T10 writes `showcase/check_moves.py` (interface D14).
- The checks have read only toy modules: a real module may meet a case in a way the toys did
  not (for example parts realized into one mesh, or steam made as one instancer for all
  cooktops, which the tags in Surprises rule out).
- The stage under `--atmos` (no atmos module yet); the layout's stills from the real scene
  (T09 refines them); the `.gcg/contract.json` registration (the orchestrator's).

**Retrospective:** copying the neighbour's kit took minutes; the time went to the layout and
to checks that each scene task can run on its own part (partial modules). The toy modules
proved worth it twice over: they showed every case can pass, and they found the partial-skip
defect before any sibling met it.
