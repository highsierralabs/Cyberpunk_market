---
id: T00-foundation
title: Foundation - the kit, the layout, the contracts, the build, the checks and the gate
status: draft
depends_on: []
owns: [plans/T00-foundation.md, scripts/**, stack.json, src/build.py, src/harness.py, src/cpm/__init__.py, src/cpm/core/**, tests/run_tests.py, tests/core/**, tests/checks/**]
reads: [architecture.md, AGENTS.md, ../Cyberpunk_building/src/cpb/core/**, ../Cyberpunk_building/scripts/**, ../Cyberpunk_building/src/build.py, ../Cyberpunk_building/src/harness.py, ../Cyberpunk_building/tests/**]
updated: 2026-12-14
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

- The operator allowed copying the neighbour `C:\highsierralabs\Cyberpunk_building`'s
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

## 7. Idempotence and recovery

Every script is safe to re-run; builds write only `build/` and `.tmp/`. Delete `build/` and
`.tmp/T00/` to start clean.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase).

Failed repairs to any behaviour: 0.

## 9. Surprises and discoveries

## 10. Decision log

## 11. Contract change requests

## 12. Outcomes and retrospective
