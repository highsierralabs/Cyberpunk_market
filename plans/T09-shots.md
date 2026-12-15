---
id: T09-shots
title: The stills - cameras, render settings, render and release tools
status: done
depends_on: [T00, T01, T02, T03, T04, T05, T06, T07, T08]
owns: [plans/T09-shots.md, src/cpm/shots/**, tests/shots/**, tools/**]
reads: [architecture.md, AGENTS.md, src/cpm/**]
updated: 2026-12-15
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
  As built: `cpm.shots.poses` is pure Python (`python -c "from cpm.shots.poses import
  STILL_POSES"` from `src/` works without Blender); each `Pose` has `location`, `target`,
  `lens` (mm, 36 mm sensor width, fit AUTO), `clip_start` (0.1 for all ten), `rotation` (Euler
  XYZ radians, no roll, from location and target), `subject`, `note`, `as_dict()`. Cameras are
  objects `shots.<name>` with camera data of the same name in `CPM_shots`; no lens shift, no
  depth of field. Settings: `STILL_RES` (3840, 2160), `STILL_SAMPLES` 128 denoised,
  `STILL_FRAME` 1, `JPEG_QUALITY` 95; `scene.cycles.device = "GPU"`.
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

### Planted faults (2026-12-15, the gaps pass)

From the fault pass on 8f130ba (its copies `rel_base`, `rel01`, `rel10`). "Now" was run with
this plan's `tools/release-check.mjs` and `tools/release_file_check.py` as changed, on copies
of the stills with their header metadata segments removed (the decoded pixels identical:
the same MD5): those stills were rendered before T00's stamp fix, and the `release-stills`
stamp part, which fails on every one of them, would hide the new messages. On the stills as
they are, the new part's figures are the same and the case fails on the stamp alone.

| Fault | Requirement and its path | The fault | Case expected to catch it | Before | Now | Still unshown |
|---|---|---|---|---|---|---|
| F01 | R1, the file as opened | The released `.blend` saved with `scene.render.use_compositing = False` (compressed, file browsers reset, as `release_save.py` does) | release-file, release-stills | Nothing failed: both PASS | release-stills FAIL: "club.jpg's mean luma 0.180 is 8.9% off its camera's render (0.197; at most 8%); grill_smoke.jpg's mean luma 0.115 is 20.8% off its camera's render (0.146; at most 8%); ..." (all ten stills, 8.9 to 23.7% off) | A change of the grade that moves the mean luma less than 8% (a hue shift, the bloom alone); that a still is the file's render at 4K and 128 samples (the renders compared are 320x180 at 8); club is only 0.9 points over the limit |
| F10 | R7, stills | `stills/noodle_bar.jpg` replaced by `wok.jpg` cropped to 94% and scaled back to 3840x2160 | release-stills | Nothing failed: PASS, least different pair noodle_bar/wok 0.050 against 0.01 | release-stills FAIL: "noodle_bar.jpg is nearer camera wok's render (0.053) than its own camera's (0.134); noodle_bar.jpg's mean luma 0.109 is 32.4% off its camera's render (0.162; at most 8%)" | Two cameras of the file that frame the same thing (each still then matches its own render); distinctness in the user's sense (the inspection) |

On the unchanged copy (`rel_base`, header segments removed) release-file and release-stills
PASS: own-camera differences 0.020 to 0.040, the nearest other camera at least 3.31x as far
(parts_bins: 0.040 against groups 0.133), luma at most 4.7% off (club).

## 7. Idempotence and recovery

Renders write only `renders/` and the release directory given; re-running replaces them.

## 8. Progress

- [x] 2026-12-14 Plan written by the orchestrator, before the task starts.
- [x] 2026-12-14 22:51 Started. Built the scene (5,273 objects, 91.1 MB, 15.8 s); rendered the
  ten rough `STILLS` at 960x540, 32 samples (`.tmp/T09/rough/`), looked at each.
- [x] 2026-12-14 23:00 M1 composing: 37 candidate cameras rendered at 640x360 or 960x540, 24
  samples, in batches from the built file (scratch `.tmp/T09/look.py`, contact sheets
  `.tmp/T09/sheet_v1a.png` .. `sheet_v5.png`), each batch looked at. Chosen poses in
  `src/cpm/shots/poses.py` (Decision log D1 to D4).
- [x] 2026-12-14 23:08 `src/cpm/shots/` (`build`, `poses.STILL_POSES`), `tests/shots/test_shots.py`
  (7 tests: order, rotation equals Blender's look-at, ten tagged cameras, settings, each still
  frames its subject, distinct places or directions, cameras inside the scene and clear of the
  walls). `node scripts/test.mjs --module shots`: 7 passed.
- [x] 2026-12-14 23:10 `node scripts/check-task.mjs T09`: PASS in 80.6 s; 12 scene cases pass;
  `cameras-render` "10 cameras rendered, none black, all different"; `dark-with-accents`
  "median luminance 0.076, accents 3.7%" (hero then at its first pose; rerun at the end below).
- [x] 2026-12-14 23:12 `tools/render-stills.mjs` + `render_stills.py`: the ten at 1920x1080, 32
  samples (`renders/t1080/`), looked at as two contact sheets; hero and club recomposed (D4).
- [x] 2026-12-14 23:20 `tools/release-build.mjs` + `release_save.py`, `tools/release-check.mjs`
  + `release_file_check.py`. Quick trial (`--res 640x360 --samples 8`) into `.tmp/T09/trial`:
  the released file saves compressed at 14.1 MB (91.2 MB uncompressed); `release-check` passes
  `release-file` and fails `release-stills` on the size, as it must.
- [x] 2026-12-14 23:21 First full `release-build renders/release` (4K, 128 samples): PASS in
  1,565.8 s; each still 124.5 to 181.9 s (one other Blender, T10's, at the start; three small
  renders of mine during two of the stills). All ten looked at full size; grill_smoke
  recomposed (its grill and smoke were below the frame) and screens tilted down 5 degrees (D7).
- [x] 2026-12-14 23:47 `node scripts/check-task.mjs T09` on the final poses: PASS in 79.8 s, 12
  scene cases pass; `cameras-render` "10 cameras rendered, none black, all different";
  `dark-with-accents` "median luminance 0.070, accents 3.2%".
- [x] 2026-12-14 23:50 **Frame budget for the film**, 1920x1080, 32 samples denoised, frame 1,
  from the built file, no other Blender process running before or after (tasklist: 0), GPU at
  0% before: mouth 15.8 s, wok 13.9, noodle_bar 14.8, grill_smoke 15.4, holograms 14.9,
  parts_bins 14.7, screens 12.9, groups 14.9, club 14.0, hero 13.4 (`renders/t1080c/`). Each
  is one `render.render` call, so the scene's sync is in it. Mean 14.5 s, most 15.8 s: inside
  the 25 s budget (§5); 2,160 frames at 15 s is about 9 h. Earlier, with T10's tiny film
  rendering beside: 15.2 to 18.9 s (S3).
- [x] 2026-12-14 23:52 Final full `node tools/release-build.mjs renders/release` from source:
  PASS in 1,536.6 s. Build 16.0 s (91.2 MB); released file saved compressed, **14.1 MB**
  (14,119,913 bytes); stills at 3840x2160, 128 samples denoised, frame 1, CUDA, **no other
  Blender process at the start and none of mine during it**: mouth 162.4 s, wok 142.3,
  noodle_bar 157.8, grill_smoke 167.9, holograms 160.9, parts_bins 155.7, screens 127.8, groups
  160.0, club 142.5, hero 135.9 (each inside the 6-minute target); JPEGs 1.16 to 1.93 MB (at
  most 12). grill_smoke and screens looked at full size again; the other eight are the poses
  already looked at.
- [x] 2026-12-15 00:20 `node tools/release-check.mjs renders/release`: PASS in 28.5 s.
  `release-file` "14.1 MB compressed, no identifying string; opened without scripts: 682 images
  packed, 0 drivers all simple, no external path; 10 still cameras (hero present), each renders,
  none black"; `release-stills` "10 stills, each 3840x2160, largest 1.9 MB, hero present, one
  per camera, none black; least different pair hero/mouth (mean difference 0.077)".
- [x] 2026-12-15 00:25 **Each release-check case failing on a doctored copy** of that release
  (scratch `.tmp/T09/doctor.mjs`, `.tmp/T09/doctor_blend.py`; output
  `.tmp/T09/doctored_run.txt`); every run exits 1, and the other case passes each time:
  - still missing (`wok.jpg` deleted): `release-stills` FAIL "no still for camera wok";
  - hero missing: FAIL "no hero still (hero.jpg); no still for camera hero";
  - wrong size (`noodle_bar.jpg` at 1920x1080): FAIL "noodle_bar.jpg is 1920x1080, not 3840x2160";
  - two identical (`wok.jpg` copied over `noodle_bar.jpg`): FAIL "noodle_bar and wok are the
    same picture (mean difference 0.0000)";
  - black (`screens.jpg` black): FAIL "screens.jpg is black (mean 0.0000, p99 0.000)";
  - unpacked image (`alley.aisle` unpacked to a file): `release-file` FAIL "image alley.aisle is
    not packed (source FILE); 1 external file paths, e.g. one named alley.aisle.png";
  - missing camera (the club's deleted): `release-file` FAIL "still camera missing: club" and
    `release-stills` FAIL "still without a camera in the file: club";
  - home-folder path in a scene property, saved compressed: `release-file` FAIL "a home-folder
    path of this machine at byte 308539 of the decompressed file; an account name of this
    machine at byte 308548 of the decompressed file" (the copy deleted afterwards).
- [x] 2026-12-15 00:28 `node scripts/gate.mjs --allow-missing`: **GATE PASS in 121.4 s**; 12
  scene cases pass, `cameras-render` "10 cameras rendered, none black, all different",
  `dark-with-accents` "median luminance 0.070, accents 3.2%"; 135 unit tests pass; T10's
  `moves-through-stills` present and PASS ("10 shots pass through their stills (worst 6e-08 m,
  0 deg ...)"), with its note that `showcase/timeline.json` was written for earlier poses
  (mouth, wok, noodle_bar, grill_smoke) and must be rendered again: T10's.
- [x] 2026-12-15 00:30 Done. No Blender or Node process of this task left running.

- [x] 2026-12-15 03:02 (orchestrator, from the stranger's pass) `release-stills` now reads each still's header (the bytes before the first start-of-scan marker) for Blender's stamp keys, a drive path or a home-folder path, and names the kind, never the text. It fails on the ten stills of 00:28 (each carries the stamp) and passes on two stills rendered at 480x270 from a build with T00's fix (`.tmp/orch/meta/`). The release build in T12 renders the stills again.

- [x] 2026-12-15 04:00 (the gaps pass, for the orchestrator) `release-stills` compares each still with release-file's small renders (D9; `release_file_check.py` now writes each render's PNG path). Failed on F01 (all ten stills 8.9 to 23.7% off in luma) and on F10 (noodle_bar nearer wok's render, 32.4% off), passed on the unchanged `rel_base` (Planted faults, section 6). Run in scratch copies of 8f130ba only; the release check was not run on the tree's `renders/release/`.

- [x] 2026-12-15 04:21 (orchestrator, review round 1, finding 12) The stamp pattern in release-stills held a literal backspace where a word boundary was meant (written through a shell heredoc that turned the escape into the character), so a header with `Blender:Date 2026-12-15` or a camera stamp passed. The boundary is dropped. Synthetic headers in `.tmp/orch/meta/`: the Date and Camera stamps passed before and fail now; Cycles statistics alone, and a still rendered after the stamp fix, pass; a still of 00:28 still fails.

- [x] 2026-12-15 04:45 (review round 1, finding 7) `release-file` reads the file's saved resolution and percentage before `release_file_check.py` changes them (`saved_render`) and requires 3840x2160 at 100%: a user renders at the file's own percentage, though `render_stills.py` forces 100%. A release-style file saved by `release_save.py` from a scratch build of HEAD, and a copy saved at 50% (a scratch script before `release_save.py`): HEAD's release-file passed the 50% copy; now FAIL "the file is saved to render at 3840x2160 at 50% (1920x1080), not 3840x2160 at 100%"; the 100% file PASS ("saved to render at 3840x2160 at 100%"). release-stills failed on both copies for want of a stills folder (none made). Run in scratch copies only; `docs/release/` not read.

Failed repairs to any behaviour: 0.

## 9. Surprises and discoveries

- S1 (23:25) **Node's Zstandard decompressor stops after the first frame.** Blender 5.2.2 saves a
  compressed `.blend` as 46 Zstandard frames and a seek table; `zlib.zstdDecompressSync` and
  `createZstdDecompress` (Node 24.14.1) both returned 67,137 bytes of a 91 MB file. A byte scan
  of a compressed `.blend` that decompresses it that way, or does not decompress it at all,
  sees nothing past the header: a home-folder path stored in a scene property was missed until
  `release-check` walked the frames itself (`zstdFrameEnd`). **The `pre-push` hook's binary scan
  (kit 1.1) reads a compressed `.blend` as bytes and so cannot see a path inside it**: the
  released file is checked by `release-check`'s `release-file`, which decompresses every frame.
  For the orchestrator (T12, the push of `docs/release/`).
- S2 (23:05) The overhead is dense enough that no camera outside the alley sees the club's
  entrance down its whole length: the bowl, dancer, chip and text holograms (z 7 to 17) and the
  lantern spans cross the line of sight from every height between about 5 and 30 m, and below 5
  m the market sign (z 4.9 to 7.8 at x 0.6) does. The hero's "club's glow" is the far end's glow
  and the `holo_club` hologram above the approach, seen at the top of the frame.
- S3 (23:12) The 1080p frame times were taken while T10's tiny film render ran in another
  Blender (`renders/film_tiny`, 320x180, on since 23:05, about 6,400 s of CPU time by 23:17,
  GPU at 1%): the scene's sync is CPU work, so they are upper figures (Progress, frame budget).

## 10. Decision log

- D1 (23:05) **Ten stills, all kept.** Each rough camera gave a picture worth keeping; ten
  distinct ones were composed. Two were turned round for variety: `noodle_bar` looks along the
  bar toward the club (the rough one looked back toward the street, like `wok`), and `groups`
  looks back down the alley toward the street (the rough one had the club's sign and entrance
  in its background, the same subject as `club`).
- D2 (23:05) **Frame 1 for every still.** The saved file's current frame is 1, so choosing any
  still camera in the file and rendering gives that still (R1). A per-still frame (a car placed
  just so) would break that. The film's shots pass through the poses at their own frames.
- D3 (23:05) **No lens shift, no roll, no depth of field.** The film (T10) reads location,
  rotation, lens and clip start; a shift it did not copy would put its middle frame off the
  still. Rotations are Euler XYZ with no roll, computed in pure Python
  (`poses.look_rotation`), tested equal to Blender's `to_track_quat('-Z', 'Y')`.
- D4 (23:15) **Hero from above the far sidewalk, 13 m up, 26 mm; mouth from the far sidewalk, low.**
  The rough hero (x -7, z 10.5, 22 mm) had the sign's truss across its foot and the lettering
  out of frame; from x -13, z 13, pitched down 16 degrees, the NIGHTWIRE MARKET board reads in
  the lower third and the alley runs to the far end's glow at the top (tried: z 11 at 22 to 32
  mm, z 13.5 to 19 at 24 to 26 mm; 32 mm loses the floor, z 19 makes the sign small). The mouth
  camera stands on the far sidewalk (x -12.6), not in the road: a vehicle in the far lane
  (x -9.9) would pass within 0.6 m of a camera at x -11.5 during the film's move.
- D5 (23:15) **`release-build` saves the released file compressed** (`compress=True`): 14.1 MB
  instead of 91.2 MB. `release-file` allows at most 95 MB.
- D6 (23:20) **`release-stills` reads the JPEGs with ffmpeg** (in the stack) for its picture
  measures (160x90 thumbnails: not black by the gate's `cameras-render` thresholds, mean 0.004
  and 99th percentile 0.05; every pair at least 0.01 apart in mean absolute difference, the
  gate's threshold) and parses the JPEG's start-of-frame marker for its size; Node has no image
  decoder and a second Blender would add half a minute.
- D7 (23:40) **grill_smoke recomposed from the 4K look; screens tilted down.** At 4K the first
  grill pose (x 14.6, 24 mm, pitched up 22 degrees) showed the lanterns and the stall's awning
  but cut the grill, its cook and the smoke at the frame's foot. From x 15.4, y -0.9, 20 mm,
  pitched up 13 degrees, the cook over the glowing grill, the smoke and the lantern span are
  all in. The hooded passer-by `passer_02` (x 17.8) stands in front of the grill stall in every
  framing tried from the aisle (east and west); he is kept as a foreground figure. Screens:
  target lowered from z 1.4 to 1.2, less of the dark back wall. Tried and not taken: the wok
  stall head-on between its two browsers (flat, the browsers' backs fill a third of the frame).
- D8 (23:55) **The release check also scans the released file for this machine's name, the
  account name and the home-folder path, after decompressing it** (S1): the build clears the
  file browser's folder, but a compressed file hides anything else from the `pre-push` hook.
  Reported by kind and byte offset only.
- D9 (2026-12-15, the gaps pass; the orchestrator chose the part) **Each still is compared
  with release-file's small render of every camera of the file.** `release_file_check.py`
  writes each render's PNG path into its result; `release-stills` reads each at 160x90 like
  the stills and fails a still that is not nearer its own camera's render than any other's, or
  whose mean luma is more than 8% (`STILL_LUMA_TOL`) off its own render's. At 8f130ba: own
  0.020 to 0.040, the nearest other 0.081 or more, luma within 4.7%; F01 8.9 to 23.7% off, F10
  nearer wok (0.053) than its own (0.134). The 8% was the brief's figure; the base's worst is
  4.7% and F01's least 8.9%, so the limit sits closer to the fault than to the base.

## 11. Contract change requests

None.

## 12. Outcomes and retrospective

### The ten stills

Looked at full size (3840x2160 downscaled by the viewer, and 1:1 crops of mouth, noodle_bar
and hero in `.tmp/T09/crop_*.png`) from `renders/release/stills/`. Median luminance and the
bright-saturated share are the gate's measure on 480x270 copies of the 1080p renders
(`.tmp/T09/stats.mjs renders/t1080c`); the 0.12 cap is the hero's target only.

| # | Still | What it shows | Weak | Median, accents |
|---|---|---|---|---|
| 1 | mouth | Low from the far sidewalk across the wet cross street: the NIGHTWIRE MARKET board and arch over the alley's mouth, the market's lights and steam inside, bollards, a red car's headlights in the near lane, a hooded walker | The road's wet mask reads as scattered black pixel blotches; rain streaks heavy against the dark facades (P5); the car is cut by the right edge | 0.081, 1.3% |
| 2 | wok | The FIRE WOK stall from the aisle: two cooks over two woks in flame, steam, the menu board, plates and bottles, two browsers at the counter, the parts stall beyond | Flames read as regular spiky cones, a crown (P2); the tiled back wall reads as a QR code at 4K; a browser's back hides the second cook; the counter's lower left is very dark; a white rain needle top right | 0.058, 2.4% |
| 3 | noodle_bar | Along the noodle bar's lit yellow counter strip and four seated patrons, lanterns and neon receding down the alley to VELVET OHM, wet floor with reflections, walkers | The nearest seated patron is a large dark faceless mass; puddles read as black holes with hard pixel edges (left); white rain needles near the camera (bottom right, top centre) | 0.124, 2.8% |
| 4 | grill_smoke | Low across the aisle at the YAKI 3 grill stall: the cook over the glowing skewers, its menu, grey smoke rising toward a span of red lanterns, the BAR blade sign, the DUMPLING and CRISP stalls beyond, the hooded passer-by in front | The smoke is faint wisps; the stall's YAKI neon is mostly hidden behind its own awning board; `passer_02` takes the right-centre foreground; the n04 wok flames show as spiky cones at the left edge | 0.082, 3.2% |
| 5 | holograms | Looking up between the two walls through the rain: the DANCE hologram, blade signs (DATA, BAR, katakana), string lights and lanterns, the far end's NEURO-9 hologram | The dancer reads pink-white, near pastel (P4); rain streaks heavy | 0.090, 4.4% |
| 6 | parts_bins | Over a chips merchant's counter: bins and trays of chips and parts receding along the stall, shelves of drawers, the merchant and a browser with a glowing jacket, the wet aisle and walkers beyond | Cable bundles read as white starbursts; a dark stall pole splits the left third | 0.145, 1.6% |
| 7 | screens | The wall of stacked old monitors (NO SIGNAL, colour bars, scopes, sunset grids, static), the merchant's green visor between two browsers, bins of handhelds, the SCREENS sign | The upper quarter is the shop's dark back wall (after D7); the browsers' backs fill the lower corners; two white rain needles at the foot | 0.056, 4.0% |
| 8 | groups | A group of five round a standing table near the food bars, looking back down the alley toward the street: food bars with seated patrons on both sides, menus, lanterns, holograms and neon receding | Most of the group shows its back; the striped figure hides the table | 0.084, 2.8% |
| 9 | club | VELVET OHM: the Omega and the sign in full, the glowing entrance, the bouncer at the door, posters, the queue along its red rope, string lights | The most saturated still (magenta over most of the frame, 9.4% accents); the bouncer is dark against the wall; thin white octagonal ring outlines stand at floor level near the camera (lower left, centre right; `.tmp/T09/crop_club.png`), not identified | 0.109, 9.4% |
| 10 | hero | From above the far sidewalk, 13 m up: the NIGHTWIRE MARKET board in the lower third with stalls under it, then the alley's length of awnings, lanterns, blade signs (HOTEL, BAO), the bowl and dancer holograms, to the far end's HOT FOOD / TIL DAWN hologram and glow | Dark facades with heavy rain streaks take about 40% of the frame; the club's entrance itself is not visible (S2) | 0.070, 2.5% |

Two close stills are brighter than the hero's 0.12 median cap (noodle_bar 0.124, parts_bins
0.145); the cap is set for the hero only (§5), and both are lit stall interiors.

### Seen in other modules (for the orchestrator and polish; not changed here)

1. atmos (T08): rain drops just beyond the near-camera cull render as long white needles in the
   close stills: noodle_bar (bottom right, top centre), wok (top right), screens (at the foot).
   Rain streaks read heavy against the dark facades in hero, mouth and holograms (P5 again).
2. atmos or ends (not identified): thin white octagonal ring outlines stand at floor level by
   the club's door in club (`.tmp/T09/crop_club.png`); no object's origin is there besides
   litter and people, so probably scattered instances (splashes?) `[I]`.
3. food (T02): wok flames read as regular spiky cones, a crown, at 4K (wok; n04's at the left of
   grill_smoke) (P2); the FIRE WOK stall's tiled back wall reads as a QR code at 4K (wok).
4. ends (T04) and alley (T05): the wet masks read as scattered black pixel blotches on the
   cross street's road (mouth) and as black holes with hard pixel edges on the alley floor
   (noodle_bar, left).
5. parts (T03): cable bundles read as white starbursts (parts_bins, centre).
6. signs (T06): the dancer hologram reads pink-white, near pastel (holograms) (P4).
7. people (T07): the nearest seated patron of the noodle bar is a large dark faceless mass
   (noodle_bar); the bouncer is hard to see against the club's wall (club).
8. signs or food: the YAKI neon over the grill stall is mostly hidden behind the stall's own
   awning board (grill_smoke).

### Not verified

- The stills on any GPU but this RTX 4070 SUPER with CUDA, or on the CPU path.
- The released file opened in Blender's window (only headless, `-Y`): the check reads the data
  a user's Blender would read and renders every camera from it, but no window was opened.
- That the stills read as distinct to a person: the measure (least pair 0.077, threshold 0.01)
  and my look say so; the orchestrator's and operator's inspections are the check.
- The film's 0.5 m clearance round each pose over a whole move: the near-object probe found
  nothing within 0.8 m of any final pose's bounding boxes except the bus shelter at 0.55 m
  (mouth) and a stall pole at 0.55 m (parts_bins); T10's `--check` decides for the moves.
- Rain needles and splashes at other frames: every still is frame 1 (D2).

### Retrospective

Rough cameras from the layout were already good pictures; the work was turning two round for
variety, keeping the hero's sign and far end both in a 26 mm frame, and finding the grill and
its smoke at 4K, where the first grill pose had lost them below the frame. Rendering batches of
candidates from the built file in one Blender session (about 4 s a picture at 640x360) made
37 tries cheap. The one real surprise was outside the pictures: a compressed `.blend` hides its
strings from a byte scan, and Node's Zstandard decompressor stops after the first frame.
