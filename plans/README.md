---
owns: [architecture.md, AGENTS.md, CLAUDE.md, docs/GOVERNANCE.md, docs/RUN_LOG.md,
       .gitattributes, .gitignore, .githooks/**, plans/README.md,
       .gcg/contract.json, .gcg/open-items.json, docs/verification/**]
---

# Plans

One plan per task of `architecture.md` §8. The files listed as `owns` above belong to the
run (RUN): only the orchestrator edits them, and their commits open with `RUN: `.

| Plan | Delivers | Needs |
|---|---|---|
| [T00-foundation](T00-foundation.md) | The kit (adapted from Cyberpunk_building), the frozen layout and contracts, the build, the harness, the test runner, the scene checks, the gate and the per-task check | none |
| [T01-buildings](T01-buildings.md) | The two tall buildings' faces on the alley and their tops | T00 |
| [T02-food](T02-food.md) | The food stalls, cooktops, flames, food bars and stools | T00 |
| [T03-parts](T03-parts.md) | The electronics parts merchants: bins, trays, shelves, screens, repair bench | T00 |
| [T04-ends](T04-ends.md) | The street end with passing traffic, and the nightclub's front at the other end | T00 |
| [T05-alley](T05-alley.md) | The wet alley floor and the clutter, cables, lights and tarps between and over the stalls | T00 |
| [T06-signs](T06-signs.md) | Neon signs, blade signs and animated hologram advertisements | T00 |
| [T07-people](T07-people.md) | Cooks, merchants, patrons standing and seated, groups, the club's queue | T00 |
| [T08-atmosphere](T08-atmosphere.md) | Sky, fog, steam over the cooktops, rain, drips, the grade | T00 |
| [T09-shots](T09-shots.md) | The ten still cameras, the stills' settings and render tools, the release build | T01 to T08 |
| [T10-film](T10-film.md) | The sound bed (M1, beside the wave), then the film's moves, render driver, assembly and check, proved on a preview film | T00; T09 |
| [T11-polish](T11-polish.md) | Polish from the stills and the preview film, after the stranger's pass | T09, T10 |
| [T12-release](T12-release.md) | The release renders (the `.blend`, the stills, the full film), README, BUILD.md, screenshots | T11, the review |
| [T13-public-release](T13-public-release.md) | After the release: the MIT licence and the repository made public | T12 |

Order: `T00 -> T01 .. T08 and T10 M1 (in parallel) -> T09 -> T10 M2.. (the preview film) ->
stranger's pass -> T11 -> review round -> repairs -> confirmation -> T12`.

## The working loop of a scene module (T01 to T08)

1. Read `AGENTS.md`, `architecture.md` §1, §3, §4 and your row of §8, the layout
   (`src/cpm/core/layout.py`) and the kit's docstrings.
2. Build your module alone on the stage: `node scripts/harness.mjs --only <module> --view
   <view> --out .tmp/<id>/x.png`, look at the PNG, change, repeat. `--atmos` adds the
   atmosphere for a look closer to the final one.
3. Write your module's tests in `tests/<module>/`; run `node scripts/test.mjs --module
   <module>`.
4. `node scripts/check-task.mjs <id>` exits 0; look at `.tmp/<id>/check.png`.
5. Keep your plan's Progress, Surprises and Decision log current as you go.
