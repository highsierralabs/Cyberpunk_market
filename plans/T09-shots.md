---
id: T09-shots
title: The stills - cameras, render settings, render and release tools
status: ready
depends_on: [T00, T01, T02, T03, T04, T05, T06, T07, T08]
owns: [plans/T09-shots.md, src/cpm/shots/**, tests/shots/**, tools/**]
reads: [architecture.md, AGENTS.md, src/cpm/**]
updated: 2026-12-14
---

# T09: The stills

## 1. Purpose

Ten distinct stills of the finished market, each from a camera of its own in the `.blend`:
the hero (the whole market from above the street end, down the full length of the alley to
the club's glow), and nine closer views in the layout's `STILLS` order: the street mouth with
traffic, a cook at a wok in flame and steam, the noodle bar's seated patrons, the grill
smoke under lanterns, the holograms overhead seen up through the rain, the parts merchants'
bins, the stacked screens, a group gathered in the crowd, the club's entrance and queue. The
tools that render them at 4K and build the release files, and the release check.

## 2. Context and orientation

- `layout.STILLS` gives each still a rough place, target and lens, in the film's order with
  the hero last. This task composes each one in the built scene: lens, height, framing,
  depth, foreground. The final poses live in `src/cpm/shots/` (cameras built into the scene,
  each tagged `cpm_shot=<still name>`), not in the layout, which stays frozen. The film (T10)
  reads the cameras from the built `.blend` and passes through each pose at its shot's
  middle (the hero at the closing shot's end).
- Distinct means distinct to a viewer: no two stills from nearly the same place looking at
  the same thing (R7). Ten is the target; fewer (at least seven) only if a still cannot be
  made worth keeping, with the reason in the Decision log. Dropping one is a change the film
  follows (T10).
- A camera behind a wall sees past it with its clip start; a tilted camera needs clip
  samples dense in height (`AGENTS.md`, carried from the neighbour).
- Render settings for the stills: 3840x2160, Cycles with denoising, samples to start at 128
  (`architecture.md` §5), raised where noise shows on a 1:1 crop; at most 6 minutes each.
- The film's frame budget: this task times sample frames of the real scene at 1920x1080 and
  32 samples from at least three cameras (the hero, a close stall shot, the holograms) and
  writes the figures here: they set the film's samples (T10) and the release's render time
  (T12). At most 25 s a frame (§5); if over, say which module costs what (render with
  `--skip`) and report to the orchestrator before changing anything outside your paths.

- Facts from wave 1 (`AGENTS.md`, the run log 22:47): the whole scene builds in about 13 s
  (5,273 objects); a 1080p frame at 32 samples took 13.5 s (hero) and 13.9 s (wok) on a quiet
  GPU (T08); the gate passes over the whole scene in 93 s with the layout's hero view standing
  in for the missing cameras. The `.blend` of the whole scene is 91 to 92 MB uncompressed:
  `release-build` saves the released file compressed (`compress=True`), which must stay under
  GitHub's 100 MB file limit with room; record its size.
- Framing notes from the executors (`plans/T11-polish.md` P6, P7): a passer-by
  (`passer_02`, x 17.8) stands 0.8 m from the `noodle_bar` rough camera and fills its right
  edge; the rough hero shows the market sign's truss and arch across its foot and no traffic.
  Compose round both. The hero is the closing shot's landing: the whole market down the alley
  to the club's glow, with the market's sign readable.
- T10 runs beside this task, writing the film's moves and render driver against the layout's
  rough stills until your cameras exist. Its renders are kept tiny; still, say in your timing
  figures whether another Blender was running.

## 3. Scope

Owned: `src/cpm/shots/**`, `tests/shots/**`, `tools/**`. Not: the film (`showcase/`, T10);
any change to the scene's modules (problems seen go to their owners through the
orchestrator, with the still that shows them).

## 4. Interfaces

- `src/cpm/shots/`: `build(ctx)` makes the ten cameras (tagged `cpm_shot`), sets the scene's
  still render settings and makes the hero the scene camera; `STILL_POSES` (name to location,
  rotation, lens, clip start) readable without Blender for T10.
- `tools/render-stills.mjs [--blend FILE] [--shot a,b] [--res WxH] [--samples N] [--out DIR]
  [--format jpg|png]`: headless renders of the stills (default: all, at their own settings,
  from `build/cyberpunk_market.blend` into `renders/stills/`).
- `tools/release-build.mjs <dir> [--skip-build]`: builds the scene, saves the packed
  `cyberpunk_market.blend` into `<dir>` (file-browser folder cleared), renders the stills at
  4K into `<dir>/stills/<name>.jpg` (JPEG quality 95). The film is T10's tool.
- `tools/release-check.mjs <dir>`: `release-file` (a fresh Blender opens the released file
  without allowing scripts; no missing or unpacked image; every still's camera present; each
  renders at small size, not black) and `release-stills` (at least seven JPEGs, each
  3840x2160, the hero present, none black, every pair different by a picture measure); a
  `gcg-result/1` file to `GCG_RESULT` when set.

## 5. Plan of work

**M1. Cameras.** The ten cameras composed in the built scene and looked at at 960x540, 32
samples, with what each shows written down; the `cameras-render` and `dark-with-accents`
cases pass in the gate.

**M2. Stills and the frame budget.** The ten stills at 4K, timed, looked at full size; the
1080p frame-time sample for the film. Findings about other modules (a dark corner, a prop
through a wall, a person floating) go to the orchestrator with the still.

**M3. Tools and the release check.** `render-stills`, `release-build`, `release-check`;
each release-check case shown failing once on a doctored copy (a still missing, a still at
the wrong size, two identical stills, an unpacked image, a missing camera).

## 6. Validation and acceptance

- `node scripts/check-task.mjs T09` exits 0; the gate's `cameras-render` and
  `dark-with-accents` pass.
- The ten stills at 4K looked at full size, each with a line on what it shows and what is
  weak (the weak list goes to the polish plan through the orchestrator).
- `node tools/release-check.mjs <dir>` passes on a release built by `release-build`, and
  fails on each doctored copy.
- The frame-time figures written in Progress.

Human checks: ten distinct pictures, each worth a still.

## 7. Idempotence and recovery

Renders write only `renders/` and the release directory given; re-running replaces them.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator, before the task starts.

Failed repairs to any behaviour: 0.

## 9. Surprises and discoveries

## 10. Decision log

## 11. Contract change requests

## 12. Outcomes and retrospective
