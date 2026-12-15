---
id: T12-release
title: Release - the release files, the README and the build page
status: in-progress
depends_on: [T11]
owns: [plans/T12-release.md, README.md, docs/BUILD.md, docs/screenshots/**, docs/release/**]
reads: [architecture.md, AGENTS.md, tools/**, showcase/**, src/cpm/shots/**]
updated: 2026-12-15
---

# T12: Release

## 1. Purpose

The deliverables in their place and the pages that show them. `docs/release/` holds the
packed `cyberpunk_market.blend`, the stills as 4K JPEGs, and the full-quality showcase film
with its sound, all made from the product as it stands after the review's last repair. The
README is a showcase of the market for someone who has never seen it; `docs/BUILD.md` holds
how it was built, what was checked and what was not, every known limit and the build cost.
The third-party notices are the sound credits (`showcase/audio/CREDITS.md`), linked from both.

## 2. Context and orientation

- Runs after the review's last repair and its confirmation: from here the product does not
  change (the skill's `references/limits.md`, "The review count"). A change found here is a
  finding for the orchestrator, not an edit.
- The release files are made by the build's own tools:
  `node tools/release-build.mjs docs/release` (the compressed `.blend` and the ten stills at
  3840x2160, JPEG 95: about 25 minutes) and the film by `node showcase/showcase.mjs render
  --full`, `audio`, `assemble --out docs/release/cyberpunk_market_showcase.mp4` (2,160 frames
  at 1920x1080, 32 samples: about 9 hours at the measured 14.5 s a frame). The orchestrator
  runs these two, in the background, and records them under Progress here; the executor
  writes the pages meanwhile.
- The release checks (`architecture.md` §6): `node tools/release-check.mjs docs/release`
  (`release-file`, `release-stills`) and `node showcase/showcase.mjs check
  docs/release/cyberpunk_market_showcase.mp4` (`release-film`, `release-sound`,
  `sound-credits`).
- The README follows the operator's model (`../Platonic_solids_viewer/README.md` and its
  `docs/BUILD.md`; the nearest in kind is `../Cyberpunk_building/README.md`) through the
  skill's `assets/readme-template.md` and `assets/build-doc-template.md`, and the rules in
  the skill's `references/plans.md`, "The README and the build page". No licence file: none
  has been chosen ("No licence has been chosen for this repository yet."). The two "Build
  cost" sections hold the line "Filled in at the closeout."; the orchestrator writes them.
- Nothing about this machine goes in: no home path, machine name or account name, in text or
  in a picture. The pictures are the release stills and frames of the release film only.

## 3. Scope

Owned: `README.md`, `docs/BUILD.md`, `docs/screenshots/**`, `docs/release/**`. Not: any
product file (`src/`, `showcase/`, `tools/`), RUN's files.

## 5. Plan of work

**M1 (orchestrator).** `node tools/release-build.mjs docs/release`: the `.blend` and the
stills; `release-check` passes; the stills looked at full size.

**M2 (orchestrator, in the background).** The full film rendered, mixed and assembled into
`docs/release/cyberpunk_market_showcase.mp4` (at most 95 MB); the film check passes; the
film watched through and every dissolve read frame by frame.

**M3 (executor, while M2 renders).** `docs/screenshots/`: the hero as the lead and five or
six others that show the range (from `docs/release/stills/`, reduced to about 1920 wide,
JPEG, each looked at); the README from the template (the way in: open the `.blend` in
Blender 5.2, render a camera, or play the film); what is in the market, by what a viewer
sees; how to use it (open, pick a camera, render; the film; the scripts that rebuild it);
the sound and its credits; good to know; under the hood). `docs/BUILD.md` from the
template: the stack and commands, "What was checked, and what was not" (from the run log,
the plans' Outcomes and `docs/verification/` once the orchestrator has kept the evidence),
every known limit (from the plans, the polish list's items left, the review's limits).

**M4 (executor, after M2).** The moving picture: a short excerpt of the release film (at most
30 s, at most 10 MB, an animated WebP about 960 wide, no sound), read back (length, size, a
frame or two looked at); its line in the README. Every link and picture path in both pages
resolves; no line states what no check or look showed. Status `done` before the closeout.

## 6. Validation and acceptance

- `node tools/release-check.mjs docs/release` and the film check pass over the files in
  `docs/release/` (run by the orchestrator, recorded here).
- Every picture in `docs/screenshots/` looked at, with alt text that says what it shows.
- Every relative link in `README.md` and `docs/BUILD.md` resolves (a script that lists them
  and checks each path exists).
- No tracked file in the release task's paths holds a home path, the machine's name or the
  account name (described, never quoted; file and line of a hit only).

## 7. Idempotence and recovery

The release build and the film render rewrite their outputs; the film render resumes from the
frames written (`--skip-existing`). Pages are rewritten in place.

## 8. Progress

- [x] 2026-12-15 Plan written by the orchestrator, before the task starts.
- [ ] 2026-12-15 04:12 M1 started by the orchestrator (`node tools/release-build.mjs docs/release`, log `.tmp/orch/release_build.log`), at the same time as review round 1 was sent; M2 follows it. See the Decision log.

Failed repairs to any behaviour: 0.

## 9. Surprises and discoveries

## 10. Decision log

| When | Decision | Why |
|---|---|---|
| 2026-12-15 04:12 (orchestrator) | M1 and M2 start while review round 1 runs, not after the last repair (section 2 said after). After the repairs: if no repair touches `src/**`, `showcase/moves.py`, `showcase/render_showcase.py` or the mix, the files stand; a repair that changes what a still or a shot shows means building the release again and rendering again the shots it changes, before the release checks run on the final files | The film is about 9 hours of rendering, the run's longest step; the review reads code and needs no GPU. Started now, the film is ready about when the confirmation is, instead of 9 hours after it. A wasted render costs only machine time |

## 12. Outcomes and retrospective
