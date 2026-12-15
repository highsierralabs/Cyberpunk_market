# Cyberpunk Market: architecture

A rainy cyberpunk night food market in an alley a city block long, squeezed between two tall
buildings, built in Blender. Small food stalls where cooks stand over steaming woks, grills
and pots sit alongside merchants selling bins of spare parts for electronics and computers;
patrons stand looking over the stalls, sit at food bars and gather in groups. Neon signs and
animated hologram advertisements throw saturated colour into a dark, brooding canyon of
wet concrete, fog and constant light rain. Traffic passes the open end of the alley on a
cross street; a synthwave nightclub glows at the other end. Every surface wears
low-resolution pixel textures on low-poly forms. The scene is generated entirely by Python
scripts in this repository and delivered as a `.blend` file, a set of 4K stills, and a
showcase film made from those stills, with a sound bed of publicly available recordings.

Status: approved by the operator, 2026-12-14, tag cyberpunk-market-design-1; amended by DC-01
(R10 names Node 24), approved 2026-12-15, tag cyberpunk-market-design-2.

Evidence tags: `[O]` observed in this build on this machine; `[N]` observed in the
neighbouring build `Cyberpunk_building` (Blender 5.2.2, Cycles, the same machine) and not
yet re-run here; `[W]` from a web source listed in `AGENTS.md`; `[I]` inferred, not tested;
`[M]` from memory.

## 1. Overview

### What the user gets

- **A Blender scene file** (`cyberpunk_market.blend`) that opens in Blender 5.2 and holds the
  whole market: the alley, its buildings, its stalls and people, its signs, the weather, the
  still cameras and the render settings. Rendering a still's camera gives that still.
- **The alley.** About 96 m long, the length of a city block, and 9 m wide, between two tall
  buildings (12 to 15 storeys, their faces crowded with windows, balconies, air-conditioners,
  pipes, fire escapes, laundry and cables). One end opens onto a cross street where traffic
  passes in the rain; the other end is closed by a nightclub's front: a glowing entrance, a
  big neon sign, a bouncer and a queue.
- **The market.** Rows of small stalls down both sides. Food stalls, each with a cook
  standing over a steaming cooktop (woks with flame, noodle pots, skewer grills, steamer
  baskets, griddles), some with a counter and stools as a food bar. Alongside them,
  electronics merchants with bins and trays of spare parts (chips, boards, cables, drives,
  keyboards, old monitors), a repair bench, stacked screens. Awnings, tarps, crates, gas
  bottles, scooters, string lights and lanterns fill the gaps.
- **The crowd.** Low-poly people: cooks, merchants, patrons standing at stalls looking over
  the goods, patrons seated at food bars, a few groups gathered here and there, the club's
  queue. Posed, many with a small looping motion (a cook tossing a wok, a head turning).
- **The cyberpunk night.** Neon signs on the walls and blade signs over the alley, some
  flickering; animated hologram advertisements in the air above the stalls; saturated
  colours against a dark, brooding atmosphere of fog, steam and a wet ground that mirrors
  the light; a constant light rain falling through every shot.
- **The look.** Pixel textures (each surface's texture is a small image drawn without
  smoothing, so its texels show as pixels) on low-poly, faceted geometry.
- **Stills.** At least seven distinct 4K renders, ten if they stay distinct: a hero shot of
  the whole market, and views such as the street mouth, a wok stall, a noodle bar, the parts
  merchants, the holograms overhead, a group in the crowd and the club's entrance.
- **The showcase film.** A 1080p film made from the stills: each still becomes one 8 s shot
  with a slow camera move passing through its framing, the shots joined by dissolves; the
  closing shot pulls back for about 6 s to land on the hero, which then holds for 10 s.
- **Its sound.** One continuous bed of publicly available recordings under the whole film:
  light rain, the murmur of people, food cooking, traffic noise from the street end of the
  alley and the muffled drone of a synthwave nightclub from the other end, each layer louder
  or softer by where the camera is along the alley. Every recording is credited.
- **The means to make it again.** The scripts that build the scene, render the stills and
  the film and mix the sound, in this repository, needing only Blender 5.2, ffmpeg and Node 24.

### Requirements

| Id | Requirement (a commitment, in the user's terms) | Verified by (§6) |
|---|---|---|
| R1 | **Opens and renders as delivered.** `cyberpunk_market.blend` opens in Blender 5.2 with no missing files and without having to allow Python scripts; choosing any still's camera and rendering gives that still. Unacceptable: pink missing-texture surfaces, a black render, a picture that changes when scripts are allowed | gate, release check |
| R2 | **An alley market between two tall buildings, a block long.** A long, narrow alley between two tall buildings facing each other, about the length of a city block, open at one end onto a street with passing traffic and ending at the other in a nightclub's entrance | gate, inspection |
| R3 | **Food stalls and parts merchants.** Small food stalls down the alley, each with a cook standing over a steaming cooktop; alongside them, merchants selling bins of spare parts for electronics and computers | gate, inspection |
| R4 | **A crowd.** Patrons standing at stalls looking over them, patrons seated at food bars, and a few groups gathered here and there, besides the cooks and the merchants | gate, inspection |
| R5 | **Neon, holograms and a brooding rainy night.** Neon lights and animated hologram advertisements in saturated colours; the picture dark and brooding overall with those colours as its accents; fog, steam and a wet ground that reflects the light; a constant light rain falling in every shot of the film | gate, release check, inspection |
| R6 | **Pixel textures on low-poly forms.** Surfaces carry low-resolution textures drawn without smoothing, so their texels read as pixels in a close shot; geometry is faceted and simple: no subdivision, no smooth shading | gate, inspection |
| R7 | **Stills.** At least seven distinct 4K stills, one of them the hero; ten when the variety holds. Unacceptable: two stills that show the same thing from nearly the same place | release check, inspection |
| R8 | **The showcase film.** A 1080p film of the stills in order, each one 8 s shot with a slow camera move through its still's framing, joined by dissolves; the closing shot a pull-back of about 6 s that lands on the hero, then holds the hero for 10 s. Unacceptable: a jump or a double image in a dissolve, a shot that does not pass through its still, a hold shorter than 10 s | gate, release check, inspection |
| R9 | **The sound bed.** Publicly available recordings under the whole film without a gap: light rain, the murmur of people, food cooking, traffic from the street end and a muffled synthwave club from the other end, the traffic louder in shots near the street end and the club louder in shots near the club; each recording CC0 or public domain, or CC BY only where nothing CC0 fits, and credited | release check, inspection; by ear: a gap (§1, below) |
| R10 | **Rebuildable from this repository.** Its scripts rebuild the `.blend`, render the stills and the film and mix the sound with Blender 5.2, ffmpeg and Node 24 alone, from the files in this repository: no downloaded 3D models or textures, no paid generators, no outside image files | gate, release check |

"Detailed and dense" and "ambitious" are the intent behind all of these, not requirements a
check can decide. They are judged by eye, in a recorded inspection of every still and of the
film by the orchestrator, and by the operator at the release; §5 gives starting counts the
build aims at, and the gate reads them.

### Non-goals and gaps

Left out (the operator's answers, or the cautious default):

- No 4K film (answer 2 chose 1080p); no seamless loop video; no phone copy of the film.
- No rigged or walking characters: people are posed, with small looping motion at most.
- No enterable interiors: the buildings' windows show flat backdrops of rooms; the club's
  inside is a glow seen through its door, not modelled.
- No downloaded 3D models or textures, no asset libraries, no paid 3D, image, sound or video
  generators (the Blender MCP's libraries and generators stay off).
- No real brands, logos, trademarks or recognisable people: every name and advertisement is
  invented.
- No music in the film besides the club's track heard muffled from the club's end, and no
  narration.
- No web viewer, no game-engine export, no real-time version.
- Nothing from the operator's other projects but what answer 3 allowed from
  `Cyberpunk_building`: its scene kit, its tooling, and its rain and traffic recordings.
- The file is made for Cycles. How it looks in EEVEE or Workbench is not promised.

Known gaps (cannot be verified here, or known to be limited):

- **Beauty, detail and density** rest on inspection: the orchestrator's recorded look at
  every still and at the film, and the operator's at the release.
- **Sound by ear.** Nobody here can listen. The recordings are chosen by their pages'
  descriptions and by measurement; the mix is checked by measurement (levels, loudness,
  continuity, each layer's level by shot). Whether it sounds right, whether speech can be
  made out in the murmur, and whether the club reads as a club, are the operator's to hear.
- **One machine.** Rendered and timed on one RTX 4070 SUPER with CUDA; Blender 5.2.2 LTS
  only.
- **The film's pixel look** is limited by video compression at 1080p: texels smaller than a
  few screen pixels blur in the MP4.
- **The live Blender** is not used: the build runs Blender headless (D-02).

## 2. Tech stack

Language: Python 3.13 as bundled in Blender (the scene, its checks and the film's render
driver); JavaScript on Node 24 for the gate, the tooling and the film's assembly. No package
is installed into Blender's Python and no npm package is used.

| Piece | Choice | Version | Why |
|---|---|---|---|
| 3D application | Blender | 5.2.2 LTS (`blender --version` printed `Blender 5.2.2 LTS`) `[O]` | The brief names Blender; LTS and installed |
| Renderer | Cycles on the GPU, CUDA | Blender's | The prototype below; the neighbour found EEVEE slower for fog and glass and OptiX failing to compile on this driver `[N]` |
| Scene code | Python with `bpy`, `bmesh`, `numpy` | Python 3.13.13, numpy 2.3.4 (printed by Blender) `[O]` | Everything generated: reproducible, reviewable, buildable in parallel; pixel textures drawn with numpy |
| Kit and tooling | Adapted from `Cyberpunk_building` (MIT, the operator's) | its `main` as of 2026-12-14 | Answer 3: its `core` kit (pixel canvas, bitmap font with Latin and kana-like glyphs, materials, low-poly geometry, loop animation, render setup) and its tooling (gate, per-task check, dev harness, test runner, showcase pipeline) work on Blender 5.2.2 here and went through a Codex review `[N]` |
| Video and sound | ffmpeg, ffprobe | 9.0.2 `[O]` | Encodes the film, mixes and measures the sound |
| Tooling | Node | v24.14.1 `[O]` | The gate, the per-task check, the plan check, the evidence runner, the film's assembly; no dependencies |
| Version control | git with the workspace's governance hooks, kit 1.1 | 2.56.0 `[O]` | The baseline; kit 1.1 scans binary files on push |

Prototype (scratch `.tmp/proto/proto_alley.py`, 2026-12-14): crude stand-ins for the whole
market at full density: two 40 m walls 110 m long and 8 m apart with lit windows, a glossy
wet ground, 38 stalls with awnings, lit counters and steam cards, 140 low-poly figures, 320
neon bars, 10 hologram planes, 63 point lights, 30,000 rain quads near the camera, and a
haze volume over the whole alley; 84 objects, 37,098 faces.

```
blender -b --factory-startup -P proto_alley.py -- --out out --cam street
[proto] render 0 cam=street res=1920x1080 samples=32 fog=1 seconds=10.5
[proto] render 1 cam=street res=1920x1080 samples=32 fog=1 seconds=10.2
blender -b --factory-startup -P proto_alley.py -- --out out --cam high --res 3840x2160 --samples 128
[proto] render 0 cam=high res=3840x2160 samples=128 fog=1 seconds=91.3
```

The 1080p frame was looked at: the alley reads as a canyon with fog depth, wet reflections
and rain streaks `[O]`. The real scene will carry textures, more objects and more lights, so
§5 budgets twice the prototype's frame time `[I]`.

## 3. System design

### The central idea

**One layout, many builders, one scene.** A frozen layout module (`src/cpm/core/layout.py`)
fixes where everything is: the alley's frame, the two buildings' faces, the two ends, the
stall slots down both sides (each with its kind), the cooktops, the food-bar seats, the sign
and hologram slots, the people's anchors, the still cameras' rough places and the harness
views. Each part of the scene is a Python module with one entry point, `build(ctx)`, that
reads the layout and the shared kit in `core` and creates its objects in its own
collection. A build script runs the modules in a fixed order into an empty scene and saves
the `.blend`. Nothing is hand-placed in Blender: a change is a change to a script, and the
scene is rebuilt. This is the neighbour's design `[N]`, which held through seven parallel
tasks there.

**One timeline, frames shared.** Every animation in the scene repeats over 288 frames
(12 s at 24 fps). The film's timeline runs the scene's frames straight on, so two shots that
overlap in a dissolve render the same moment of the rain, the steam and the holograms. One
exception: the mouth shot runs the scene 179 frames ahead, to keep the near lane's traffic
out of its opening and its still frame (T10), so its dissolve into the wok shot blends two
moments of two different places; no frame of either shows the other's subject, and the
dissolve check matches every frame at offset 0 (review round 1, finding 2). Each
shot's camera is posed frame by frame by the film's render driver from the released file,
which it never saves; the stills' cameras are the shots' framings.

### Coordinates and massing (starting values; the layout file is the authority)

Metres. X runs along the alley from the street end (`x = 0`) to the club's front
(`x = 96`). Y runs across it: the alley floor is `y` from -4.5 to 4.5, the south building's
face is the plane `y = -4.5` (facing +Y), the north building's face `y = 4.5` (facing -Y).
Z is up; the alley floor is `z = 0`.

- Buildings: both sides, `x` from 0 to 96, 12 to 15 storeys (36 to 48 m), the first storey
  4.5 m, broken into several masses of different heights and setbacks so the skyline of the
  slot of sky above varies.
- Stalls: both sides, each about 2.0 to 3.5 m along the alley and 2.0 m deep from the
  building face (`|y|` from 2.5 to 4.5), leaving a 5 m aisle for the crowd, the food bars'
  stools and a few standing tables.
- Zones (interleaved at their seams, "alongside"): food stalls nearest the street end, parts
  merchants in the middle, food bars and gathering places near the club, the club's
  forecourt and queue in the last 6 m.
- The street end: a cross street `x` from -14 to 0 (road and two sidewalks), with low-poly
  vehicles whose lights pass along it, and the buildings across it at `x = -16` seen through
  the alley's mouth. An arch or banner sign over the mouth names the market.
- The club end: the club building's front, the plane `x = 96` facing -X, with its entrance on
  the alley's axis.

### Modules

| Module | Builds | Owner |
|---|---|---|
| `core` | The contracts and the shared kit: `layout` (the frame above, slots, anchors, views), `palette`, `pixel` and `font` (a numpy pixel canvas with drawing primitives and a bitmap glyph font, made into packed images with Closest sampling), `materials` (the shared material factory: pixel surface, neon, glass, hologram, metal, wet ground, steam, screen), `geom` (low-poly mesh helpers with world-scaled UVs and flat shading), `anim` (loop timing and periodic keyframe helpers), `scene` (module registry, collections, naming, tags, seeded random), `render` (device and colour setup), `runner`, `stage` (the harness's neutral stage) | T00 |
| `buildings` | The two tall buildings' faces on the alley and their tops: windows with room backdrops, balconies, air-conditioners, pipes, fire escapes, laundry, doors and shutters at street level behind the stalls, cornices, roof clutter against the sky | T01 |
| `food` | The food stalls in the food slots: frames, counters, awnings, cooktops (woks with flame, pots, grills, steamers, griddles), utensils, ingredients, menus, the food bars' counters and stools, their lights | T02 |
| `parts` | The parts merchants in the parts slots: tables and shelves, bins and trays of parts (chips, boards, cables, drives, keyboards, fans), stacked old monitors with animated screens, a repair bench, their lamps | T03 |
| `ends` | The street end (the cross street, its kerbs, the buildings across it, the passing vehicles and their lights, a traffic signal, the market's sign over the mouth) and the club end (the club's front, entrance, door light, sign, rope line, speakers) | T04 |
| `alley` | The alley floor (wet paving, puddles, drains, a manhole, markings) and what fills the space between and over the stalls: overhead cables, string lights and lanterns, tarps, pipes, crates, gas bottles, bins, scooters, standing tables | T05 |
| `signs` | Neon signs on the walls and blade signs over the alley in the sign slots, the hologram advertisements in the hologram slots, their animation (flicker, sprite playback, glitch) and spill lights | T06 |
| `people` | The low-poly people at the layout's anchors (cooks, merchants, standing patrons, seated patrons, groups, the club's queue and bouncer), with small looping motion | T07 |
| `atmos` | World and sky glow, fog, steam and smoke rising from the layout's cooktops, rain over the alley, drips from awnings, and the look: view transform, the compositor (bloom, grade, vignette) | T08 |
| `shots` | The still cameras, the stills' render settings, the tools that render the stills and build the release files | T09 |
| `showcase/` | The film: the shots' moves, the render driver, the sound sources and their credits, the mix, the assembly and the film's check | T10 |

### Dependency rules

- Every module may import `cpm.core`. No scene module imports another scene module.
  Checked by the gate (`tests/core/test_imports.py` reads every module's imports).
- Only `core` defines shared materials; a module's own materials are named with its prefix.
- Each module writes only into its own collection (`CPM_<module>`) and names its objects,
  materials, images and node groups `<module>.<name>`. The scene checks fail on an object
  outside its module's collection or a name without a prefix.
- Lights belong to what they light: a stall's lamps to `food` or `parts`, a sign's spill
  light to `signs`, the vehicles' lights to `ends`, the string lights to `alley`, the sky and
  fill to `atmos`.
- `showcase/` reads the released `.blend` and the layout; it changes neither.

### One cycle of a build

1. `src/build.py` starts in an empty scene (`blender -b --factory-startup -P src/build.py`).
2. `core.render` and `core.scene` set units, the frame range and the collections.
3. Each module in the registry order runs `build(ctx)`: `atmos`, `buildings`, `ends`,
   `alley`, `food`, `parts`, `signs`, `people`, `shots`. A module may be left out with
   `--only` or `--skip`, and the build still runs: the dev harness depends on that.
4. Images are packed; the file browser's remembered folder is cleared; the file is saved as
   `build/cyberpunk_market.blend`.
5. Tools in `tools/` render the stills from that file (headless); `showcase/` renders the
   film's frames from it, mixes the sound and assembles the film.

### The dev harness

`blender -b --factory-startup -P src/harness.py -- --only food --view food --out .tmp/T02/x.png`
builds `core`, a neutral stage (ground, dim light, the atmosphere if asked for) and one
module, places a preset camera from the layout's views, and renders a preview. A task is
seen on its own without any sibling's code.

### Animation without Python

Every animation repeats over `core.anim.LOOP_FRAMES` and needs no Python to play: keyframes
with a Cycles F-modifier, or Geometry Nodes reading the scene time. Drivers only as
simple expressions. The neighbour's prototype showed the method `[N]`.

### The film

The timeline (`showcase/`): the shots in a fixed order, each 192 frames (8 s), consecutive
shots overlapping by 24 frames (1 s) for the dissolve; the closing shot is 432 frames: one
second still under its dissolve, about 6 s of pull-back, 10 s held on the hero, and a 1 s
fade-out. With ten stills that is 9 x 192 + 432 = 2,160 frames rendered and a film of 81 s.
The render driver poses each shot's camera per frame around its still's framing (the still
falls at the shot's middle; the closing shot ends on it) and writes `timeline.json` with
each frame's camera position. The sound mix reads that file: each layer's level follows the
camera's place along the alley (traffic falls off with distance from `x = 0`, the club with
distance from `x = 96`, cooking with distance from the nearest cooktop, the murmur and the
rain steady but for a dip under the club near its end, since v1.0.1), so the mix moves with
the camera through every dissolve.

## 4. Contracts

Frozen when T00 is done; changed afterwards only by a contract change request (`AGENTS.md`,
"Plan files").

| File | Shape |
|---|---|
| `src/cpm/core/layout.py` | Constants and frozen dataclasses: the alley frame, the two building faces and their masses, the street end and the club end, `STALL_SLOTS` (name to side, x range, depth, kind `food` or `parts` and a sub-kind such as `wok`, `noodles`, `grill`, `steamer`, `griddle`, `chips`, `screens`, `repair`), `COOKTOPS` (name to stall and position: where `food` puts a cooktop and `atmos` raises steam), `SEATS` (food-bar stools: where `food` puts a stool and `people` seats a patron), `SIGN_SLOTS`, `HOLO_SLOTS`, `PEOPLE_ANCHORS` (name to position, heading, pose, role and group), `STILLS` (name to a rough camera place, target and lens, refined by T09), `MODULE_VIEWS` (harness cameras). Pure Python, no Blender |
| `src/cpm/core/palette.py` | Named colours: the night base, the neon set, warm stall light, concrete, metal, skin and cloth ranges, food colours |
| `src/cpm/core/pixel.py`, `font.py` | `Canvas(w, h)`: numpy RGBA drawing (fill, rect, line, noise, dither, stamp, text) and `to_image(name)`, a packed image; Closest interpolation everywhere; the texel density constant; Latin and kana-like glyphs |
| `src/cpm/core/materials.py` | Get-or-create factories: `pixel_surface`, `neon`, `neon_flicker`, `glass`, `hologram` (a sprite sheet played by a keyframed frame index), `metal`, `wet_ground`, `emissive_backdrop`, `steam`, `screen` (an animated pixel screen) |
| `src/cpm/core/geom.py` | Low-poly mesh builders that link into a given collection: boxes, prisms, extrusions, tubes along polylines, panels, catenaries; world-scaled box UVs at the texel density; flat shading |
| `src/cpm/core/anim.py` | `FPS`, `LOOP_FRAMES`, `phase(frame)`, periodic keyframe writers (stepped, smooth, wave) with the Cycles modifier, flicker patterns, a reader for an ID's F-curves under Blender 5's layered actions |
| `src/cpm/core/scene.py` | `MODULES` (the registry and its order), `Ctx`, `module_collection(name)`, `TAGS` and `tag()` (what the checks find things by) |
| `src/cpm/core/render.py` | `configure(scene, ...)`: Cycles, GPU via CUDA with a CPU fallback that says so, colour management |
| `tests/run_tests.py` | The in-Blender test runner: discovers `tests/<module>/test_*.py`, writes a JSON result |
| `tests/checks/` | Scene checks over a built `.blend`, by name, each reporting a case (§6) |
| `showcase/timeline.json` (written by the render driver) | fps, the dissolve length, the shots with their first frame and length, each frame's camera position; what the mix and the film check read |

## 5. Quality and budgets

Starting values: the build may move any of them, with a decision-log entry.

| Area | Target |
|---|---|
| Alley | 96 m long (at least 80), 9 m wide; buildings 36 to 48 m |
| Density | at least 28 stalls (at least 14 food, at least 10 parts); at least 90 people, among them a cook at every food stall, at least 12 seated, at least 15 standing at stalls, at least 4 groups of 3 to 6; at least 40 neon signs and at least 6 holograms; at least 400 props |
| Texel density | about 32 texels per metre on architecture (16 to 64 allowed); props and signs may use their own |
| Texture size | at most 256 px a side; sprite sheets at most 2048 x 256; every image node Closest |
| Low poly | no Subdivision or Multiresolution modifier; no smooth-shaded face; at most 3,000 faces an object; at most 1,200,000 evaluated faces in the scene, rain and other instancers aside |
| Stills | 10 (at least 7), 3840 x 2160, Cycles 128 samples with denoising (raised if noise shows), at most 6 minutes each; JPEG quality 95, at most 12 MB each |
| Film | 1920 x 1080, 24 fps, 2,160 frames, 32 samples denoised, at most 25 s a frame on this machine (about 15 h at most for the render); H.264 High `yuv420p` with BT.709 tags, AAC 48 kHz stereo, `+faststart`; at most 95 MB so it can live in the repository |
| Sound | -19 LUFS integrated (plus or minus 1), true peak at most -1 dBTP; no silence of 0.3 s or more between the fades; each layer's level by shot within the mix's plan |
| Darkness | hero still: median luminance at most 0.12; at least 1% of pixels bright and saturated (the neon) |
| Build | a full headless build in at most 4 minutes; the `.blend` at most 90 MB |
| Gate | at most 10 minutes on this machine |

## 6. Verification

The checks read five kinds of thing: the program's state (the scene's data in a built
`.blend`), pictures (renders of that file, and frames of the film, read back as pixels),
files (the release files' bytes, sizes, dimensions, durations, streams), the sound (the
film's audio and the mix's own stems, measured by ffmpeg), and a person's eyes (a recorded
inspection). Each row says which, and what it leaves unshown.

| Req | Check | Reads | Environment | Leaves unshown | Evidence (harness) |
|---|---|---|---|---|---|
| R1 | `file-reopens`: a fresh Blender process opens the built `.blend` without allowing scripts, finds no missing or unpacked image and no driver that needs Python; `cameras-render`: renders every still camera at 480x270, 16 samples; each picture is not black and differs from the others | state; pictures | headless Blender 5.2.2, CUDA | how it looks; Blender's window (not opened) | gate cases, receipt |
| R2 | `alley-frame`: two building masses face each other across the alley and stand at least 30 m; the alley runs at least 80 m between its ends; the street end holds a road with moving vehicles and the club end a facade with an entrance and a sign; the club sign seen from the club camera (hidden from render, the picture's mean luma moves by at least a third of its measured part) | state; pictures | headless | whether it reads as a canyon and a market: inspection of the hero and the mouth stills | gate case, receipt; the look by inspection |
| R3 | `food-stalls`: food stalls in the food slots, each with a cooktop at its `COOKTOPS` place, a cook anchor filled, and steam over the cooktop that moves, the steam seen from the grill_smoke camera; `parts-stalls`: parts stalls each with bins or trays holding part props, the parts seen from the parts_bins camera | state; pictures | headless | that a stall reads as food or parts: inspection of the close stills | gate cases, receipt |
| R4 | `people-placed`: a figure at every anchor, and the counts by role in §5 (standing at stalls, seated on food-bar stools, groups) | state | headless | whether the people look right: inspection | gate case, receipt |
| R5 | `neon-holo` (emissive neon in at least the §5 number of slots; each hologram's frame index differs between two frames; the holograms seen from the holograms camera), `rain-and-fog` (fog volume, rain geometry moving over the whole film timeline, wet ground material; the rain seen from the hero camera), `dark-with-accents` (the hero at gate size: median luminance and bright-saturated share inside §5) | state; pictures | headless | mood: inspection of the stills and the film | gate cases, receipt |
| R6 | `pixel-textures` (every image node Closest, every image within the size target, each module's median share of equal adjacent texels at least 0.6 of its own at 8f130ba), `low-poly` (no smooth face, no custom normals, no modifier or node group that changes normals, face budgets) | state | headless | that the pixels read at the shots' distance; a texture softened only a little before packing (the texel share catches a 1-2-1 blur twice over, not less): inspection of a close still | gate cases, receipt |
| R7 | `release-stills`: at least seven files, each 3840x2160, the hero present, none black, every pair different by a picture measure, each still nearer its own camera's render from the released file than any other camera's and within 8% of its mean luma, no stamp or path in its header | files; pictures | the release files | distinctness in the user's sense and beauty: the orchestrator's inspection of every still at full size, then the operator's | release check, receipt |
| R8 | `moves-through-stills` (the timeline's pose at each shot's middle, and at the closing shot's end, is its still camera's pose); `release-film` (every frame of every shot rendered, none held; ffprobe: 1920x1080, 24 fps, H.264, the timeline's frame count and length; each shot's middle lit and different from its neighbours; each dissolve's frames, and frames inside each shot, best matched by the shots' own frames at offset 0 among -3 to +3, every dissolve frame within 0.03 of its cross-fade, and a double image of one subject framed twice found by a small shift; the last 10 s before the fade differ frame to frame only by the rain's level, and the pull-back before it does change) | state; film frames | headless; the release film | smoothness of the moves and the dissolves by eye: the orchestrator watches the film and reads every dissolve frame by frame at the release | gate case and release check, receipts |
| R9 | `release-sound` (the film's audio: AAC stereo the film's length, loudness and true peak inside §5, no silence between the fades; the mix's stems: each of the five layers present under its shots, traffic louder on the street-end shots than on the club shots and the club the other way round, cooking louder on the shots by the cooktops than at the club end, measured from the stems without the mix's own level model; since v1.0.1, `club-beat`: on the club-end shots the club's beat carries a share of the film sound's swings, in a band small speakers play); `sound-credits` (every recording in `showcase/audio/` is in `CREDITS.md` with a licence from the allowed list, a source page and a checksum that matches the file) | sound; files | the release film; the stems; the credits file | how it sounds: no one here can listen (a gap); the operator listens at the release | release check, receipt |
| R10 | `rebuild-from-source` (the gate builds from an empty scene; no external file path in the `.blend`; no file read or network access in `src/`; the film's tools read only the released file, `showcase/audio/` and their own output) | state; source | headless | another machine: not tried | gate case, receipt |

Check budget (full mode, `limits.md` of the skill): at most three cases for each
commitment, a gate of at most ten minutes, one planted fault on each output path and twelve
at most. The output paths: the file as opened (R1), the alley and its ends (R2), food stalls
and steam (R3), parts bins (R3), people (R4), neon and holograms (R5), fog and rain (R5),
pixel sampling (R6), geometry (R6), stills (R7), the film's shots and dissolves (R8), the
sound bed (R9).

Requirements with no receipt: none wholly; the inspections named in the rows above (the
look, density, the dissolves by eye) have none, and the sound by ear is a gap.

**The gate:** `node scripts/gate.mjs`. It runs the plan check (`--unowned`), byte-compiles
`src/`, `tests/`, `tools/` and `showcase/` with Blender's Python, runs the unit tests,
builds the scene from nothing, runs the scene checks on the saved file in a fresh process,
renders every still camera at gate size and runs the picture checks, and checks the film's
moves against the stills' cameras from the timeline. It prints each member's result and any
line that qualifies a pass (a CPU fallback, a skipped case).

**Release checks** (outside the gate, run at the release on the files in `docs/release/`):

- `node tools/release-check.mjs docs/release`: `release-file` (the released `.blend` opens, is
  packed and has every still camera), `release-stills`.
- `node showcase/showcase.mjs check docs/release/cyberpunk_market_showcase.mp4`:
  `release-film`, `release-sound`, `sound-credits`.
- The orchestrator's recorded inspection: every still at full size; the film watched through
  and every dissolve read frame by frame.

## 7. What is agreed

Approved by the operator on 2026-12-14 (tag `cyberpunk-market-design-1`); R10 amended by DC-01,
approved on 2026-12-15 (tag `cyberpunk-market-design-2`). The rows below
change only with the operator's approval. Everything else in this file is a starting value: the build may change it and
records why in the decision log (§9).

| Id | Agreed | Where |
|---|---|---|
| A1 | The user gets what the bold headings of §1 "What the user gets" name; the detail under each is a starting value | §1 |
| A2 | Requirements R1 to R10 as worded in §1. The numbers and methods in §5 and §6 are targets, not part of this row | §1 |
| A3 | The non-goals stay non-goals: no 4K film, loop video or phone copy; no rigged or walking characters; no enterable interiors; no downloaded 3D models or textures, asset libraries or paid generators; no real brands; no music but the club's muffled track, no narration; no web viewer or game export | §1 |
| A4 | Blender 5.2 with Cycles; the whole scene generated by the Python scripts in this repository, built on the kit and tooling adapted from Cyberpunk_building | §2 |
| A5 | One frozen layout and one script module per part of the scene, each building into its own collection | §3 |
| A6 | The film at 1920x1080, 24 fps; each still one 8 s shot with a slow camera move, joined by dissolves; the close a pull-back of about 6 s landing on the hero, then the hero held 10 s | answers |
| A7 | Sound recordings CC0 or public domain first, CC BY only where nothing CC0 fits, credited; never share-alike, non-commercial, no-derivatives or login-only | answers |
| A8 | Delivery: a private GitHub repository, pushed at milestones and at the release; nothing made public. After the release the operator made it public under the MIT licence (2026-12-15, D-14) | answers |
| A9 | Full mode. Review: Codex Astra (`gpt-6.2-astra`), one round on the product and one confirmation of its repairs, with one more repair and confirmation held for a blocker; every pass counted. Ceiling: none named | answers |

## 8. Task decomposition

| Task | Plan | Owns | Needs |
|---|---|---|---|
| T00 | `plans/T00-foundation.md` | `scripts/**`, `stack.json`, `src/build.py`, `src/harness.py`, `src/cpm/__init__.py`, `src/cpm/core/**`, `tests/run_tests.py`, `tests/core/**`, `tests/checks/**` | none |
| T01 | `plans/T01-buildings.md` | `src/cpm/buildings/**`, `tests/buildings/**` | T00 |
| T02 | `plans/T02-food.md` | `src/cpm/food/**`, `tests/food/**` | T00 |
| T03 | `plans/T03-parts.md` | `src/cpm/parts/**`, `tests/parts/**` | T00 |
| T04 | `plans/T04-ends.md` | `src/cpm/ends/**`, `tests/ends/**` | T00 |
| T05 | `plans/T05-alley.md` | `src/cpm/alley/**`, `tests/alley/**` | T00 |
| T06 | `plans/T06-signs.md` | `src/cpm/signs/**`, `tests/signs/**` | T00 |
| T07 | `plans/T07-people.md` | `src/cpm/people/**`, `tests/people/**` | T00 |
| T08 | `plans/T08-atmosphere.md` | `src/cpm/atmos/**`, `tests/atmos/**` | T00 |
| T09 | `plans/T09-shots.md` | `src/cpm/shots/**`, `tests/shots/**`, `tools/**` | T01 to T08 |
| T10 | `plans/T10-film.md` | `showcase/**` | T00 (the sound, M1); T09 (the film, M2 on) |
| T11 | `plans/T11-polish.md` | its plan only | T09, T10, the stranger's pass |
| T12 | `plans/T12-release.md` | `README.md`, `docs/BUILD.md`, `docs/screenshots/**`, `docs/release/**` | T11, the review |

Each plan also owns its own plan file. RUN owns the design files, the run log, the
governance files, the plan index, the evidence contract and the kept evidence
(`plans/README.md`).

Order: `T00 -> T01 .. T08 and T10 M1 (in parallel) -> T09 -> T10 (the preview film) ->
stranger's pass -> T11 -> review round -> repairs -> confirmation -> T12 (the release
renders, about 10 to 15 h, then the README)`.

T01 to T08 can run at the same time because each writes only its own folder and its own
collection, all read the frozen layout, and each is seen through the dev harness with no
sibling's code. T10's first milestone (finding, licensing and mixing the sound) needs only
the layout's shot plan and runs beside them. The full-quality film is rendered once, in
T12, after the last product change; T10 proves the whole pipeline on a preview film first.

## 9. Decision log

| Id | Decision | Why |
|---|---|---|
| D-01 | Cycles on CUDA, 32 samples denoised for the film, 128 for the stills (starting values) | The prototype's 10.2 s a 1080p frame and 91 s a 4K still `[O]`; the neighbour's comparison of 32 against 64 samples at 1080p (no difference seen at 1:1, 4% more temporal noise, mostly rain) `[N]` |
| D-02 | The scene is generated by scripts and rendered headless; the live Blender and the MCP are not used | The brief asks for Blender, not the MCP; the operator's Blender was not running at the start; a scripted scene can be rebuilt, reviewed, checked and built in parallel. Rejected: modelling by hand in a live session |
| D-03 | Animation by keyframes with Cycles modifiers and Geometry Nodes scene time, periodic over 288 frames; no Python drivers | A Python driver needs the user to allow scripts (R1); the neighbour showed the method `[N]` |
| D-04 | Pixel textures drawn by numpy at build time and packed into the file | No outside image files (R10); the `.blend` self-contained (R1) |
| D-05 | Stills as JPEG quality 95; the film H.264 at a bit rate that keeps it under 95 MB | 4K PNGs of this kind run to tens of MB each; GitHub refuses files over 100 MB, and an 81 s film at the neighbour's CRF 17 would be about 135 MB `[I]` from its 45.75 s at 75.6 MB |
| D-06 | Tooling in Node with no dependencies; the scene and its tests in Blender's own Python | Nothing to install; carried over from the neighbour (answer 3) |
| D-07 | "Each shot should be 8 seconds with dissolves" read as each shot's clip 8 s long, consecutive clips overlapping 1 s; the closing shot's 10 s hold counted in full, before a 1 s fade-out | An editor's reading of a shot length on a timeline; the neighbour's film counted its shots the same way. The other reading (8 s between dissolve midpoints) would add about 10% to the render. The hold counts in full because the operator asked the neighbour's hold to be counted so (its T11, 18:15) |
| D-08 | The closing shot opens on its own close framing of something at the hero's centre, still under its dissolve, then pulls back | The neighbour's film showed a double image when a dissolve joined two framings of one subject from moving cameras; a dissolve between different subjects, with the incoming camera still, cannot ghost that way `[N]` |
| D-09 | The sound levels follow each frame's camera position along the alley, read from the film's timeline | The brief puts traffic at one end and the club at the other; tying the levels to the camera makes the mix move with the film without a hand-made envelope per shot |
| D-10 | Steam and smoke over the cooktops belong to `atmos`, at the layout's `COOKTOPS`; flames belong to `food` | One steam look across the market; the neighbour placed steam the same way, from layout points `[N]` |
| D-11 | (2026-12-15, after the planted-fault pass) The gate's scene cases also read pictures where the promise is what is seen: the club sign, steam, parts, holograms and rain are each rendered hidden and shown, from one still camera, and must move the picture's mean luma; textures' equal-texel share, normal-changing modifiers, each still against its own camera's render, dissolves by frame offset and cooking by shot are parts of existing cases. No new case, gate about 160 s | Ten of twelve faults planted one on each output path, each leaving the state right and the picture or sound wrong, passed every case; the parts each failed on their fault and passed on 8f130ba. The thresholds are starting values (plans T00 D15 to D17, T09 D9, T10 6e) |
| D-12 | (2026-12-15, DC-01, the operator's approval) R10 and section 1 name Node 24 beside Blender 5.2 and ffmpeg | The sound mix and the film's assembly run on Node 24, the tooling runtime this design chose (section 2, D-06), so "Blender 5.2 and ffmpeg alone" could not be met as worded; review round 1, finding 1 |
| D-13 | (2026-12-15, v1.0.1, after the operator listened) The club is its recording's kick-forward opening under the club-end shots, with harmonics a small speaker plays, and the rain and murmur dip under it; `release-sound` reads the beat as heard (`club-beat`) | The operator could not hear the club's beat under the rain in v1.0.0, whose club layer was a sub-bass drone that passed every level check; approved by ear on a clip. Not a DC: R9 is unchanged (plans/T10-film.md, Decision log) |
| D-14 | (2026-12-15, after v1.0.1, the operator's decision) The repository public under the MIT licence, its whole history included; the sound recordings keep their own status | The operator: "We'll do a MIT license and make it public". The history was scanned first (plans/T13-public-release.md) |

## 10. Open risks

| Risk | Mitigation |
|---|---|
| The film takes too long to render (2,160 frames) | Render it once, in T12, after the last product change; T09 times sample frames from the real scene and sets samples to fit §5; T10 proves the pipeline on a preview film at 960x540 first; the render resumes from the frames already written |
| Dense but unreadable: clutter or neon drowning the forms and the people | Polish from the stills at a wide and a close view; the darkness target keeps neon as accents; the stranger's pass and polish judge it |
| Figures look crude in close shots | A consistent faceted, faceless style; close shots frame cooks against steam and warm light, mostly in silhouette; a stated limit if they stay weak |
| Nine headless Blenders at once crowd the GPU | Previews at low resolution and samples; the orchestrator staggers the wave if a task reports GPU memory errors |
| No usable CC0 or CC BY synthwave track, or a recording that turns out unusable | T10's sound search runs during the design (a subagent, 2026-12-14); the fallback is a CC0 instrumental of another electronic style, low-passed; a change to the club's sound beyond that is a design change |
| Blender 5 API changes catch agents out | `AGENTS.md` "Stale advice" table carried from the neighbour, and the kit's helpers that hide them |
| A dissolve shows a double image or a jump (the neighbour's lesson) | D-08, and `release-film` reads every dissolve frame against the two shots' own frames |
