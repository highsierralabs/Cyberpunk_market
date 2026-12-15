---
id: T08-atmosphere
title: Sky, fog, steam, rain and the grade
status: done
depends_on: [T00]
owns: [plans/T08-atmosphere.md, src/cpm/atmos/**, tests/atmos/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**]
updated: 2026-12-15
---

# T08: The atmosphere

## 1. Purpose

The dark and brooding night. A world of near-black blue with a faint city glow in the slot
of sky; a haze through the whole alley that gives depth and halos around the neon; denser
ground fog in patches; steam and smoke rising from every cooktop at the layout's `COOKTOPS`,
drifting and thinning as it rises into the awnings; a constant light rain falling through
the whole alley and the street end, visible as streaks against the lights, for the full
length of the film's timeline; drips falling from awnings and AC units; and the look: AgX,
a grade toward deep blues and violets with the neon saturated, bloom, a vignette.

## 2. Context and orientation

`atmos` builds first, so it places everything by the layout's points (`COOKTOPS`, the alley
frame, the stalls' awning edges). Rain must exist wherever a film camera goes (the whole alley
and the street end) at a cost the film's frame budget allows: Geometry Nodes on the loop
clock, culled near the camera (the neighbour's method, `AGENTS.md`). The grade lives in the
compositor node group (`AGENTS.md`, "Stale advice").

The module (`src/cpm/atmos/`):

| File | Makes |
|---|---|
| `__init__.py` | `build(ctx)`: sky, fog, rain, steam, look, in that order |
| `params.py` | every number of the atmosphere, and `scatter_mesh` (a mesh from numpy arrays with point attributes) |
| `gn.py` | a small Geometry Nodes graph builder; `loop_time` (the one clock, exact over the loop); `camera_location` (the active camera, Object Info Relative); `facing_right` (the horizontal that turns a card to the camera) |
| `sky.py` | `atmos.world` (violet city glow low, clouds, near-black zenith; it does not light the fog), `atmos.moon` (`sky`) and `atmos.fill` (`fill`): suns that light neither the fog nor `CPM_atmos` (light linking through the collection `atmos.unlit`) |
| `fog.py` | `atmos.haze` (homogeneous, 0.011) and `atmos.ground_fog` (0.05 at the floor, thinning to nothing at 1.8 m, in drifting patches) |
| `rain.py` | `atmos.rain` (points; streak quads made each frame), `atmos.splashes`, `atmos.drips` and `atmos.drip_splashes` |
| `steam.py` | `atmos.steam.<cooktop>`, one per cooktop: puff cards on Bezier paths, white steam or grey smoke by cooktop kind |
| `look.py` | AgX, `transparent_max_bounces` 48, the compositor group `atmos.look` |

## 3. Scope

Owned: `src/cpm/atmos/**`, `tests/atmos/**`. Not: flames (T02), lights of any other module,
the stills' and the film's samples and resolution (T09, T10).

## 4. Interfaces

Consumes `core.layout`: the alley frame, `STREET_END`, `COOKTOPS` (each with its
`steam_origin`), the stalls' `awning` and `awning_edge` (drips, and where no rain falls),
`band_gaps`, `FORECOURT`, `STILLS` and `MODULE_VIEWS` (the haze must hold every camera);
`core.anim` (`LOOP_FRAMES`, the `FILM_*` constants: the film runs 2,160 frames, `wave`), the
kit (`geom`, `pixel.Canvas`, `materials.image_node`, `palette`, `scene.tag`).

Provides `CPM_atmos`: fog volumes `cpm_fog` (density at least 0.005); rain `cpm_rain`, which
must move at frames 1, 1081 and 2153 (`rain-and-fog` reads at least 50 points of it) and
exist wherever a film camera goes (the whole alley and the street end); one steam object per
cooktop `cpm_steam=<cooktop>` over it (within 0.6 m across, rising at least 0.5 m) and moving
over 12 frames; drips and scattered things `cpm_instancer`; the world, the grade in the
compositor node group (bloom, colour, vignette); fills `cpm_module_light=fill|sky`, with
`visible_volume_scatter` off and light linking where a fill would light the rain. Read by
`rain-and-fog`, `food-stalls` and `dark-with-accents`. The grade is what `dark-with-accents`
measures with `signs`: keep the hero's median luminance at most 0.12 with at least 1% of
pixels bright and saturated (§5). A budget for the rain: its cost at 1080p, 32 samples, from
the `hero` and `wok` views, measured and written down (the film's frames may take 25 s at
most with everything in).

What the other modules can rely on (for the record, not a contract change):

- `scene.world` is `atmos.world`; it does not light volumes (`cycles_visibility.scatter`
  off). The fog is lit only by the scene's lamps and emitters: that is where the halos are.
- Every object in `CPM_atmos` is unlit by the moon and the fill. A module's own light lights
  the rain and steam where it is near them, which is the look (streaks against the lights).
- The rain hides under every stall's `awning` box (below its top) and within 1.4 m of the
  active camera; steam cards fade out within 0.6 to 1.8 m of it.
- `scene.cycles.transparent_max_bounces` is at least 48.

## 5. Plan of work

M1, fog and the grade on the stage with the prototype's density as a start, looked at down
the alley. M2, rain over the whole alley and the street end, with its frame cost measured at
1080p; drips. M3, steam at every cooktop, moving; looked at at two frames from the `food`
view.

How each part is built:

- **Rain.** One vertex a streak (about 36,000: 1.1 a cubic metre over the alley, 96 x 8.9 x
  24 m, and the cross street, 16 x 32 x 24 m) carrying its length (0.28 to 0.52 m), width
  (about 9 mm) and shelter height.
  The GN group `atmos.rain_fall` drops each point `floored_mod(z - Z0 - s, 24) + Z0` with `s`
  = 4 columns a loop (8 m/s), slants it 0.08 m along +X a metre fallen, stores whether it
  shows (`atmos_keep`: not below its awning's top, not within 1.4 m of the camera) and which
  way it faces (`atmos_right`) before moving the points, then instances a unit quad on each
  (length along the fall line, width across it facing the camera: Axes to Rotation), realizes
  them, sets them flat and gives them `atmos.rain`: Transparent mixed at 0.5 with a dark
  diffuse (#2a3040), a pale translucent (#c8d4f0), a faint gloss and a glow of 0.012, so a
  streak glows where a light is behind it and stays dim where a lamp is on the camera's side.
- **Splashes and drips** (the neighbour's, adapted): seven-spike crowns at 1.6 a square metre
  on open floor (the aisle, the gaps between stalls, the forecourt, the road and both
  sidewalks), each on its own period (32, 48 or 96 frames) and phase; drops every 0.22 to
  0.55 m along every stall's `awning_edge` that swell, let go, fall under gravity with a
  stretch and splash on the floor on the frame they land (`drip_fall`).
- **Steam.** For each cooktop, 6 to 14 puff cards (by kind, `steam.STYLE`), each on its own
  cubic Bezier from the steam origin: up under the awning, out past its front edge toward the
  aisle, then up 0.7 to 1.6 m into the night; eased (fast off the pan), growing 1.4 to 2.2
  times, fading in over the first 12% of its life and out from 35%; periods 72 or 96 frames.
  Each card turns about Z to the active camera (`facing_right`). The base mesh is the frame-1
  state, so a file read without evaluation already has the steam over its cooktop.
- **Fog.** The prototype's haze was 0.025 in a 30 m box; here 0.011 in one box round
  everything (x -34 to 114, y -40 to 40, z -0.5 to 52), anisotropy 0.5. The ground fog: 0.05 x
  a height falloff (smoothstep to 0 at 1.8 m) x patches (4D noise, scale 0.16, W keyed by
  `anim.wave`, one drift a loop).
- **Look.** Glare Bloom (threshold 0.8, strength 0.55, size 0.6, quality High) -> a luminance
  key from 0.01 to 0.5 mixing a shadow tint (0.86, 0.9, 1.12) into a highlight tint (1.05,
  0.96, 1.03) -> Hue/Saturation x1.2 -> a smoothstep vignette to 0.55 in the corners.

## 6. Validation and acceptance

`node scripts/check-task.mjs T08` exits 0; `rain-and-fog` passes on core plus `atmos`; the
rain moves between two frames far apart on the film's timeline (frame 1 and frame 2,000);
harness pictures at two frames, looked at. Human check: dark and brooding with depth, the
rain visible and light, not a curtain.

Unit tests (`tests/atmos/test_atmos.py`, `node scripts/test.mjs --module atmos`), each on a
fresh scene: names, collection, world, compositor and AgX; fog densities and the haze holding
every still and view camera; the rain moving at frames 1, 1081, 2153 and between 1 and 2000,
repeating at 289, falling at its speed; the rain covering the alley and the street (every 4 m
of x from -16 to 96); none under the awnings, none within 1.4 m of the camera, every streak
facing it; the light linking and `visible_volume_scatter`; steam one per cooktop, over it,
rising and moving and repeating; steam spilling past the awning's edge and facing the camera;
drips under every awning landing on the floor; no driver, every F-curve cyclic, every image
node Closest; flat faces and the rain stored as points.

## 8. Progress

- [x] 2026-12-14 Plan written by the orchestrator (design phase).
- [x] 2026-12-14 22:05 Read AGENTS.md, architecture.md, the layout, the kit, the checks, the
  neighbour's `atmos`. Probed Blender 5.2.2: light linking (`Object.light_linking`,
  `collection_children[i].light_linking.link_state`), the GN nodes (Active Camera, Object Info
  Relative, Axes to Rotation, Instance on Points, Realize Instances), the compositor nodes.
- [x] 2026-12-14 22:15 M1 to M3 written: sky, fog, rain, splashes, drips, steam, look.
  `check-task T08` passed at the first run (6 cases).
- [x] 2026-12-14 22:20 The rain was stored as quads with three vector attributes: the `.blend`
  was 22.6 MB for `atmos` alone. Rebuilt as points with the quads made by GN: 6.2 MB.
- [x] 2026-12-14 22:25 Looked with T00's toy siblings: the sky lit the haze over the open
  street into a blue veil behind the rain; the world no longer lights volumes. Steam glow
  made neutral (it read violet). Rain 2.4 -> 2.0 a cubic metre.
- [x] 2026-12-14 22:35 Unit tests written: 11; two failures were real. The rain's visibility
  and facing were evaluated on the already moved points (fields evaluate where they are used),
  so streaks showed under awnings; fixed by storing both before moving. (One of the test's own
  tolerances was below float32 at x 30.) 11 pass.
- [x] 2026-12-14 22:45 Looked at the real siblings' work in progress with `atmos` (hero, food,
  wok); sky glow lifted so the skyline's steps read.
- [x] 2026-12-14 23:00 The orchestrator: the rain reads heavy, a curtain, in T04's mouth and
  T01's hero and close renders; the haze swallows the lower storeys. First repair (fewer,
  shorter, thinner streaks with a dark Principled base, haze 0.016 -> 0.011, ground fog 0.07 ->
  0.05 under 1.8 m): the rain all but vanished in the hero at 1080p. Second (D8): the rain's own
  shader, dark to the front and translucent to the back, at 1.1 a cubic metre. Looked at the
  mouth and the hero at 1920x1080 with every sibling's module (`.tmp/T08/after3_mouth.png`,
  `after3_hero.png`): thin light streaks, sparse near the camera, visible against the signs and
  lamps; the lower storeys' windows and balconies legible down the left face.
- [x] 2026-12-14 23:05 Tests' counts moved to the lighter rain; 11 pass; `check-task T08` PASS.
- [x] 2026-12-14 23:20 Frame cost measured at 1080p on a quiet GPU; the real scene's checks run
  again with the final atmosphere; looked at frames 1 and 1081 (ghosts hero, food, wok);
  `check-task T08` PASS in 18.5 s. Outcomes written; `status: done`.
- [x] 2026-12-15 Review round 1, finding 6 (a falling awning drop faded by its distance from the
  camera at its hanging point `atmos_c`): `_pulse_graph` now measures the distance at the
  drop's centre lowered by its fall, `atmos_c + (0, 0, dz)`. Test first:
  `test_drips_fade_where_the_drop_is_not_where_it_hangs` (a drop under a 2.8 m awning; a camera
  on its line of fall 1.35 m under the floor sees it hang 4.09 m away and, on its last falling
  frame, 1.49 m away) failed on the old code ("falling within 1.49 m of the camera, the drop
  keeps fade 1.000"); after the repair 12 of 12 pass, with its second half (a camera 0.8 m
  beside the hanging drop: fade 0 while it hangs, above 0.1 once it has fallen 2.7 m away).
  `check-task T08` PASS.
- [x] 2026-12-15 Review round 1, as finding 9 for the gate's `rain-and-fog`:
  `test_rain_moves_over_the_whole_film_and_repeats` probed the rain at frames 2153-2160, past
  the film's end; the film's last frame is 9 * (FILM_SHOT - FILM_DISSOLVE) + FILM_CLOSE = 1944
  (`anim.FILM_FRAMES`, 2160, counts the dissolves twice), so it now probes 1937-1944, with a
  comment saying why.

Failed repairs to any behaviour: 1 (the rain's lightness: the first repair overshot to nearly
invisible; the second, of a different kind, is the one kept).

## 9. Surprises and discoveries

- **A Geometry Nodes field is evaluated where it is used, on that node's geometry** `[O]`.
  The rain's visibility and facing were fields of `Position` fed to Instance on Points after a
  Set Position had moved the points, so they were evaluated at the moved positions (the
  streak fell twice for those): 1,340 streaks showed under awnings in the unit test. Store a
  field (Store Named Attribute) before the geometry changes if a later node needs its value
  at the old geometry.
- **The world lights the fog unless told not to** `[O]`. Over the open cross street, a dim
  violet sky (linear about 0.01) lit the haze into a blue veil that hung behind the rain like a
  curtain, seen from the wok view looking toward the street. With the moon and the fill off it
  stayed; with the world's strength 0 it went. `world.cycles_visibility.scatter = False` keeps
  the sky off the fog; the haze is then lit by lamps and neon only.
- **Light linking by collection child works and keeps objects in one collection** `[O]`. A
  receiver collection `atmos.unlit` holding `CPM_atmos` as a child with `link_state =
  "EXCLUDE"` keeps a light off every atmos object; `rebuild-from-source` still sees each object
  in one collection. Shown by a moon at 5 W/m^2: the rain stayed dark with the link and became a
  blue curtain without it (`.tmp/T08/m_link.png`).
- **A GN mesh of points is far smaller saved than a mesh of quads with attributes** `[O]`:
  80,000 streaks as quads with three vector attributes made a 22.6 MB `.blend` for `atmos`
  alone; as points with three floats, 6.2 MB.
- **`Object.location` is float32**: a test comparing it to a layout point at x 30 within 1e-6
  failed; 1e-4 is the honest tolerance.
- **`--view wok` is refused by the harness** (`unknown view 'wok'`): `AGENTS.md` says every
  still's name is a view, but `src/harness.py` accepts only `layout.MODULE_VIEWS` (hero, mouth,
  club are there; the other seven stills are not). `--cam "7.6,-0.4,1.55;4.6,-3.2,1.2;30"`
  works. Fixed in the harness at 22:25 (the orchestrator's note); `--view wok` and `--view
  mouth` worked for me after it.
- About 4% of the puff centres' positions over a loop fall inside an awning's slab (behind its
  front edge, within 0.1 m below to 0.35 m above it): the puffs brush the awning's edge as they
  spill out. Seen as steam touching the awning, accepted.

- **A drop's centre falls at most about 2.58 m** (from a 2.8 m awning to its last falling
  frame), barely more than the fade's 4.0 - 1.6 = 2.4 m, so a drop that hangs more than 4 m
  from a camera and falls to within 1.6 m of it needs a camera within a few centimetres of its
  line of fall, under the floor (the unit test of finding 6, review round 1, puts one there).
  For cameras above the floor the repair changes the drops hanging 1.6 to 4 m away: those that
  fall toward the camera now fade out, and those that fall away from it now show.

## 10. Decision log

- **D1. Rain: one world-fixed field over the alley and the street, not a box that follows the
  camera.** A camera-following box would need a wrap at its edges and leaves the far alley
  bare in the hero; a fixed field costs about 80,000 points (2 MB saved, the quads made each
  frame) and covers every place a camera goes. Density 2.0 a cubic metre, between the
  neighbour's 1.5 and the prototype's 6.5, by eye: 2.4 was a little heavy for "light rain".
- **D2. Rain and steam cards face the active camera** (turned about the vertical). The stills
  look along the alley (hero, holograms) and across it (wok, screens): fixed cards would be
  seen edge-on in one or the other.
- **D3. Steam from puff cards on Bezier paths, not `materials.steam`.** The kit's steam is one
  card with a noise inside it; a stall's steam must spill from under the awning and rise past
  its edge, and be seen from any side. The puff atlas is a pixel texture (Closest); the
  neighbour's puffs worked on this machine. `materials.steam` stays available to others.
- **D4. The moon and the fill light nothing of `atmos`, and the world does not light the fog.**
  A broad light on the rain makes the curtain `AGENTS.md` warns of; a sky-lit haze made a veil.
  The rain is seen where the scene's own lights catch it, which is the brief's "streaks against
  the lights".
- **D5. Haze density 0.016 (the prototype's 0.025 was in a box of 30 m), ground fog 0.07.** The
  real scene's hero showed depth to the club with the neon haloed; the median luminance 0.074
  (target 0.12).
- **D6. No AC-unit drips.** The AC units are T01's and their places are not in the layout;
  `atmos` builds first and places by the layout only. Drips hang from every stall's awning edge.
- **D7. No chromatic aberration in the grade** (the neighbour had one): it smears the texels at
  the frame's edges, against the pixel look.
- **D8. A light rain (supersedes D1's density).** The orchestrator saw a curtain of streaks in
  T04's `mouth` and T01's hero and close renders. Changed: density 2.0 -> 1.1 a cubic metre
  (about 36,000 streaks); length 0.34-0.62 -> 0.28-0.52 m; width 10 -> 9 mm; the material from
  a pale Principled (alpha 0.42, base #b4c4e6, glow 0.03) to Transparent mixed at 0.5 with a
  dark diffuse #2a3040, a pale translucent #c8d4f0, a faint gloss and a glow of 0.012. Why the
  shader: a pale diffuse streak is lit by every lamp near it and the street's lamps made a
  wall; a drop is seen by the light behind it, and a flat card facing the camera gives little
  specular (2% at IOR 1.33). A first try that only thinned and darkened the Principled streaks
  made them nearly invisible at 1080p (`.tmp/T08/after2_hero.png`).
- **D9. A thinner haze (supersedes D5's numbers).** The orchestrator: the haze swallowed the
  lower storeys in the hero. Haze 0.016 -> 0.011 (about 35% of the club end's light gets
  through 96 m instead of 22%); ground fog 0.07 -> 0.05 and its top 2.4 -> 1.8 m, so it lies
  around the legs and the stall fronts. The depth to the club still shows in the hero.

## 11. Contract change requests

None.

## 12. Outcomes and retrospective

Acceptance, each from a run of mine on 2026-12-14 (siblings' Blenders were running on the GPU
throughout: render times below are upper bounds, not idle-machine figures):

- `node scripts/check-task.mjs T08`: PASS in 19.2 s. py-compile 9 files 0 errors; unit tests 11
  passed; build of core + atmos 34 objects; scene checks 6 of 6 pass (`file-reopens`,
  `rebuild-from-source`, `food-stalls`: steam over 26 cooktops, `rain-and-fog`: 2 fog volumes
  (densest 0.050, 0.011), rain moving at frames 1, 1081, 2153 (least 1.498 m in 7 frames),
  `pixel-textures`, `low-poly`); preview `.tmp/T08/check.png` looked at.
- The rain moves between frames 1 and 2,000 (unit test `test_rain_moves_...`: mean centre
  change above 0.5 m), and repeats at frame 289 (largest change below 1e-4 m).
- On the toy siblings of T00 with the real `atmos`, every one of the 12 scene checks passed,
  `dark-with-accents` at median luminance 0.036, accents 4.4% (`.tmp/T08/toychecks.json`).
  On the siblings' real work in progress (before D8 and D9), `dark-with-accents` passed at
  median 0.074, accents 2.7% (no `cpm_shot` camera yet: the layout's hero view).
- After D8 and D9, on the siblings' real work in progress (5,273 objects, every module but
  `shots`): `file-reopens`, `rebuild-from-source`, `food-stalls` (steam over 26 cooktops, 26
  cooks, 39 flames), `rain-and-fog` (densest 0.050, 0.011; least 1.498 m in 7 frames),
  `pixel-textures`, `low-poly` and `dark-with-accents` (median luminance 0.071, accents 2.9%,
  the layout's hero view) all pass (`.tmp/T08/realchecks2.json`).

**Frame cost** (`.tmp/T08/timing.py`, the siblings' real modules as of 23:10, 1920x1080, 32
samples denoised, frame 1, CUDA; GPU at 0% with no other Blender before and after the run, two
repeats of `full` within 0.12 s of each other):

| View | Everything | No atmos objects, no compositor | Without rain, splashes, drips | Without fog | Without ground fog |
|---|---|---|---|---|---|
| hero | 13.5 s | 9.8 s | 12.8 s | 10.7 s | 12.5 s |
| wok | 13.9 s | 9.3 s | 13.3 s | 10.0 s | 12.1 s |

So `atmos` costs about 3.7 s (hero) and 4.6 s (wok) a 1080p frame: the rain with its splashes
and drips about 0.7 s, the fog 2.9 to 3.9 s (the ground fog 1.0 to 1.8 s of it), the steam,
world and compositor the rest. A whole frame now is 14 s of the 25 s budget; T09's cameras and
the siblings' unfinished parts will add. If the budget tightens, the ground fog is the first
thing to thin (its volume step rate, or a lower top).

What I looked at, and saw:

- Whole alley with `--ghosts` (`--only atmos --atmos --view hero`, 960x540, 32 samples), frames
  1 and 1081 (`.tmp/T08/m_fin1.png`, top): near-black canyon, the violet sky slot at the top,
  the streaks in different places in the two frames; with nothing lit the rain is barely seen,
  as intended (D4).
- `food` view with T02's food (`m_fin1.png`, bottom; `m_food.png`): white steam rising from
  both woks, lit warm from the flames below, spilling out past the awning's front and up; the
  puffs differ between frames 1 and 1081; no rain under the awning, streaks in the aisle.
- `wok` still with every sibling (`m_fin2.png`): the steam over the woks, grey and faint behind
  the cooks; a few streaks in front of the browser; frames 1 and 1081 differ.
- `hero` and `mouth` at 1920x1080 with every sibling (`after3_hero.png`, `after3_mouth.png`):
  dark and brooding, neon saturated with bloom halos, depth to the club through the haze, the
  lower storeys legible; the rain as thin light streaks, sparse near the camera, glinting
  against the signs and lamps; not a curtain.

Not verified:

- The film's frame cost on an idle machine (the GPU was shared the whole time).
- The steam's pixel look at 4K (the denoiser softens the puff's stepped alpha at 960x540).
- `dark-with-accents` on the finished scene with T09's hero camera (run on the layout's hero
  view of the work in progress only).
- How the rain reads in motion (only single frames looked at; the motion is checked by tests).
- Shots other than hero, mouth, wok, and the food and atmos views.

Retrospective: the neighbour's atmosphere carried over almost whole; what was new here was a
canyon seen from every side (cards facing the camera), a block-long field of rain (points, the
quads made each frame), and steam that has to get out from under an awning. The renders with
T00's toy siblings found the sky-lit veil; the real siblings' renders (and the orchestrator's
eye) found the rain too heavy, which my own toy renders had not shown: the street's real lamps
were what lit the pale streaks into a curtain.
