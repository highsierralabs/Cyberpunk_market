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
- [x] 2026-12-15 05:21 M3 started (one executor), the film rendering beside it; no Blender run by M3.
- [x] 05:24 M3 `docs/screenshots/`: seven of the ten released stills, `hero` (the lead), `mouth`, `wok`, `noodle_bar`, `holograms`, `parts_bins`, `club` (both ends, cooking, a food bar, the overhead, the parts merchants), reduced by ffmpeg to 1920x1080 (Lanczos, `-q:v 2`, `-map_metadata -1`, bitexact flags), 227 to 441 KB each. Header check (`tools/release-check.mjs` `stampIn`'s patterns over each header, and the machine's name, the account name and the home folder over each whole file, a scratch script): no hit; each header holds only the JFIF, quantisation, Huffman and frame segments. The ten released stills looked at at 1280 wide and the seven pictures at 1920 wide; alt text written from what was seen.
- [x] 05:32 M3 `README.md` and `docs/BUILD.md` written from the skill's two templates. Figures from: the gate receipt `20261215T125049703Z-gate-9c4f81` (counts and measures), `docs/release/release-build.json` (times, sizes), release-file's result of 05:20 (681 images, saved resolution, cameras), the run log, the plans' Outcomes, Surprises and Decision logs (T00 to T11), `showcase/audio/CREDITS.md`, `src/cpm/core/anim.py`, `src/cpm/shots/poses.py`, and the two review triages. DC-01 was settled before the pages were finished (R10 names Node 24): the rebuild line states it plainly, with no marker. The film's figures are written from the design and T10 and marked `<!-- confirm from the film -->` (4 in the README, 4 in BUILD.md); the moving picture's place is marked for M4; the receipts' folder `docs/verification/` is named as text, not linked, with a note for the orchestrator. Build cost sections hold "Filled in at the closeout."
- [x] 05:33 M3 checks: every relative link and picture path in both pages resolves (scratch script: 22 checked, 0 bad, one `#known-limits` fragment matched to its heading; 6 external source pages not fetched). Private strings over `README.md`, `docs/BUILD.md` and this plan: no hit (the only pattern hits were the six public source-page URLs of the recordings, from `CREDITS.md`).

Failed repairs to any behaviour: 0.

## 9. Surprises and discoveries

- (M3) `docs/release/` holds `cyberpunk_market.blend1` (14.2 MB, 04:12), Blender's backup of the previous release `.blend`. `.gitignore` excludes `*.blend1`, so it will not be committed; it is not in either page. Left as it is (M3 does not touch `docs/release/`).
- (M3) The club still keeps faint octagonal outlines of the speakers' rings at floor level by the door (dimmed in T11, not removed): written as a limit in `docs/BUILD.md`.

## 10. Decision log

| When | Decision | Why |
|---|---|---|
| 2026-12-15 04:12 (orchestrator) | M1 and M2 start while review round 1 runs, not after the last repair (section 2 said after). After the repairs: if no repair touches `src/**`, `showcase/moves.py`, `showcase/render_showcase.py` or the mix, the files stand; a repair that changes what a still or a shot shows means building the release again and rendering again the shots it changes, before the release checks run on the final files | The film is about 9 hours of rendering, the run's longest step; the review reads code and needs no GPU. Started now, the film is ready about when the confirmation is, instead of 9 hours after it. A wasted render costs only machine time |

## 12. Outcomes and retrospective
