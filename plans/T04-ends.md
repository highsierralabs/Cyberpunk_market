---
id: T04-ends
title: The two ends - the street with traffic, and the nightclub
status: done
depends_on: [T00]
owns: [plans/T04-ends.md, src/cpm/ends/**, tests/ends/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**]
updated: 2026-12-14
---

# T04: The two ends

## 1. Purpose

Where the alley begins and ends. At `x = 0` it opens onto a cross street in the rain: a wet
road with markings, kerbs and sidewalks, the buildings across the street with lit windows
and signs of their own, a traffic signal, and low-poly vehicles (cars, a van, a bus, a
motorbike) passing both ways with headlights and tail lights, on a periodic schedule so a
car crosses the mouth every few seconds. Over the mouth, the market's own sign or arch
(`MARKET_SIGN`), its name invented. At `x = 96` the alley ends at the nightclub: a facade
with a glowing entrance on the alley's axis, light spilling out and pulsing to a slow beat,
a big neon sign with the club's invented name, speakers or vents by the door, a rope line
with stanchions for the queue (people: T07), a camera above the door.

## 2. Context and orientation

The layout's `STREET_END`, `CLUB_END` and `MARKET_SIGN`. The traffic is what the sound's
traffic layer stands for and the club is what its synthwave layer stands for (`architecture.md`
§3, "The film"): both ends must be visible from the `mouth`, `club` and `hero` stills. Vehicle
motion must be periodic over the loop (`AGENTS.md`, "Animation").

Facts from the frozen layout this module builds to (`src/cpm/core/layout.py`): the road is
x -12 .. -3.4, top z -0.15, y -60 .. 60; the near sidewalk x -3.2 .. 0 and the far one
x -16 .. -12, tops z 0; the lanes run along Y at x -5.5 (`toward_north`, +Y) and x -9.9
(`toward_south`, -Y), so traffic keeps right; the signal's foot is (-2.7, -5.4); the far
buildings' face is the plane x = -16. The club's front is the plane x = 96 wall to wall
(y -4.5 .. 4.5), its building to x 112 and z 22.5; the doorway box x 95.6 .. 96, y +-1.3,
z 0 .. 2.9; the door light at (95.5, 0, 3.1); the rope line's five feet at y -2.45 from x 89
to 95.4; the queue's line at y -3.2 from x 95 to 89.2; the bouncer at (94.9, 1.75); speaker
spots (95.6, +-2.0). `market_sign` is centred (0.6, 0, 5.6), 8.4 x 1.4, facing -X (the
street); `club_sign` (95.9, 0, 5.0), 7.0 x 2.2, facing -X (down the alley).

The module's files: `src/cpm/ends/__init__.py` (`build`), `street.py`, `traffic.py`,
`club.py`, `neon.py` (lettering and both signs), `kit.py` (mesh accumulator, lights, clear
zones), `tex.py` (pixel textures), `mats.py` (the material cache); tests in
`tests/ends/test_ends.py`.

## 3. Scope

Owned: `src/cpm/ends/**`, `tests/ends/**`. Not: the alley's buildings (T01), the queue's
people (T07), the market sign's neon tubes if the sign is in `SIGN_SLOTS` (T06): the layout
says which module fills `MARKET_SIGN` (it says `ends`: both `market_sign` and `club_sign` are
this module's). The forecourt's floor is T05's; the cooktops' steam is T08's.

## 4. Interfaces

Consumes `core.layout`: `STREET_END` (road and sidewalk boxes, the lanes with their
directions, the far buildings' face at `x = -16`), `CLUB_END` (front plane, entrance, door
light, rope line, queue line), `SIGN_SLOTS["market_sign"]` and `SIGN_SLOTS["club_sign"]`
(this module fills both; the other sign slots are T06's), `BUILDING_MASSES` (where the alley's
buildings meet the ends). Keep the club's queue line and the bouncer's anchor clear (T07). The
kit.

Provides objects in `CPM_ends` (102 at the last build, 64 meshes, 38 lights, 85 images, 9,174
faces, the largest object 1,174 faces): the road `cpm_road`; ten vehicles
`cpm_vehicle=<lane>` (five a lane), moving over the loop; the club's front, entrance and sign
`cpm_club=front|entrance|sign` (the sign emissive); the two signs' lettering also `cpm_neon` and
`cpm_slot=market_sign|club_sign`; the module's other neon (far shops' names, the portal, the
LED strips) `cpm_neon` without a slot; props `cpm_prop=<kind>`; lights
`cpm_module_light=vehicle|door|window|street|sign_spill`. The street passers' anchors
(`support="ends"`) stand on its near sidewalk at z 0. Read by `alley-frame` and `neon-holo`.

## 5. Plan of work

M1, the street end with its road, far buildings and vehicles in motion, looked at from the
`mouth` view at two frames. M2, the club front, its entrance light and sign, looked at from
the `club` view. M3, tuning under `--atmos`, both seen down the alley from the `hero` view.

As built:

- **Street** (`street.py`): the road box (wet asphalt with a puddle mask), markings as flush
  quads (a double yellow centre line by the mouth, dashed white beyond, edge lines, a zebra
  south of the mouth with stop lines, SLOW painted in each lane facing its drivers), drains and
  a manhole; both sidewalks of wet paving and the kerbs; seven buildings across the street
  (heights 19 to 30 m, lit windows from a 256 x 192 facade tile with a matching emission
  image, a shop storey with one lit shop and shutters, a canopy with the shop's neon name, a
  vertical sign of invented glyphs, air-conditioners, two fire escapes, a rooftop tank and a
  lit billboard); a traffic signal with a mast arm and heads over both lanes flashing amber
  (night mode, 12 frames on, 12 off) and a pedestrian head showing red; four sodium street
  lamps with spot lights; bollards across the mouth; a hydrant, a bin, a lit vending machine,
  a parcel locker, a parked scooter, bin bags; a bus shelter with a lit advert and the stop's
  pole (line 7); cables over the road; steam from a manhole in front of the mouth.
- **Traffic** (`traffic.py`): sedans, hatchbacks, two taxis, a van, a bus and a motorbike with
  a rider, each one object built facing +X from a side profile extruded across, a narrower
  glass cabin, octagonal wheels, emissive head and tail lamps, plates, and per vehicle a spot
  light ahead and a red point behind riding on it. Each drives its lane at 10.5 to 16.1 m/s
  (`FLEET`: share of the loop driving 0.62 to 0.95), LINEAR, then waits off-screen at the far
  end (y +-60) until its next pass; crossings of the mouth are spread every 29 frames on
  average, the lanes interleaved.
- **Club** (`club.py`): the front wall 2 m thick round the doorway and the building behind; a
  steel portal with pulsing pink and cyan neon; a velvet-lined hall with both door leaves open
  and the club's glow at its end (an emissive picture of a hall with dancers, pulsing); the
  spill (an area light out of the door, 180 to 900 W on the beat, magenta then violet every
  144 frames); the door light (a fixture and a spot onto the threshold); the lounge band of lit
  blinds above the sign swelling with the beat; cyan LED strips up the front's edges on the
  beat; two speaker stacks with magenta rings on the beat; a camera over the door with a
  blinking red light; four gig posters; a fire exit with a green sign; vents, an AC unit,
  pipes; a carpet; brass stanchions with velvet ropes on `rope_line`; a roof mast with a red
  light, a tank and a unit.
- **Signs** (`neon.py`): lettering from the kit's 5 x 7 font as square neon tubes along each
  glyph's runs. NIGHTWIRE (pink, its W buzzing) over MARKET and invented glyphs (cyan), a cyan
  border and arch, on a dark board hung from a steel truss spanning wall to wall; its back
  (the alley side) in yellow glyphs over THANK YOU; a pink spill light down onto the mouth.
  VELVET (pink) and OHM (cyan) beside an omega of two magenta tubes on a black board, a border
  of bulbs chasing in three phases (4 frames a step), a violet spill under it.

## 6. Validation and acceptance

`node scripts/check-task.mjs T04` exits 0; `alley-frame`'s end parts pass on core plus
`ends`; harness pictures of both ends at two frames, looked at. Human check: the mouth reads
as a busy street at night, the far end as a club you would hear.

The module's own tests (`tests/ends/test_ends.py`, `node scripts/test.mjs --module ends`):
the path keys start and end equal for every vehicle; every object named `ends.` in
`CPM_ends` only; one road at the street end; the club's three parts, the front at least 80 m
from x 0, the sign emissive; lights tagged; vehicles in both lanes, keyed with a Cycles
modifier, at least two moving between frames 1 and 25, passing y = 0 at least once each per
loop with no gap over 3 s; every F-curve of the module equal at f, f + 288 and f + 2016 (past
the film's 2,160); the two slots lettered in coloured neon measured with
`tests/checks/checks_r5.py`'s own helpers (`_mats`, `_emission_saturation`,
`NEON_SATURATION_MIN`, `_animated_emission`), inside their slot's rectangle; no vertex of the
module inside the queue's line (0.45 m round it), the bouncer's spot, the open doorway, or
0.35 m round the street passers' anchors; the passers on the sidewalk's top; at most 3,000
faces an object, flat, no subdivision; every image node Closest, images at most 256.

`neon-holo` itself needs `signs` and so is not run by the per-task check; the unit test above
is the stand-in for the two slots this module fills.

Evidence (2026-12-14, the last runs):

```
node scripts/check-task.mjs T04
[check-task] py-compile       PASS   2.9 s  9 files, 0 errors
[check-task] unit-tests       PASS   9.1 s  7 passed, 0 failed, 0 skipped
[check-task] build            PASS   4.4 s  102 objects, 1 modules present, 0 not present, 8 skipped, 1.1 s
[check-task] scene-checks     PASS   4.3 s  5 cases: 5 pass, 0 fail, 0 skip
[check-task]   PASS file-reopens             85 images packed, 0 drivers all simple, no external path
[check-task]   PASS rebuild-from-source      built from factory settings by the build; 102 objects in their modules' collections; source clean
[check-task]   PASS alley-frame              road to club 99.2 m, 10 moving vehicles; density: 49 props (target 400), 11 neon objects, 0 holograms, 0 people
[check-task]   PASS pixel-textures           85 image nodes Closest, 85 images within size
[check-task]   PASS low-poly                 64 meshes flat, 9174 faces in all
[check-task] preview          PASS   5.2 s  .tmp/T04/check.png (view ends)
[check-task] T04 PASS in 25.8 s
```

Pictures looked at (`.tmp/T04/`, 960 x 540, 32 samples; `--atmos` used T08's module as it
stood):

- `mouth_f1.png` (no atmos): NIGHTWIRE MARKET reads, the arch, bollards, the red sedan
  passing in the far lane, the signal's red pedestrian head, the KOLD vending machine, the
  club's door and sign small at the alley's end, wet reflections on the road.
- `atmos_mouth_f1.png` and `atmos_mouth_f30.png`: in rain, frame 1 the red sedan crossing,
  frame 30 the road empty in the far lane and the van entering at the frame's lower left with
  its headlight; the sign's pink spill on the sidewalk. `atmos_mouth_f60.png`: the taxi
  crossing (its lane passes y = 0 at frame 64) and the manhole's blocky steam on the left.
- `club_f1.png`, `atmos_club_f1.png`, `atmos_club_f30.png`: the VELVET OHM sign with its omega
  and bulb border, the open door with the magenta hall and dancers, the carpet lit pink, the
  rope line with brass posts, posters, the speakers' rings, the camera, the green exit sign,
  the lounge band and the cyan strips; at frame 30 (between kicks) the spill on the floor and
  the strips are visibly dimmer than at frame 1 (a kick).
- `ends_f1.png`, `atmos_ends_f60.png`: out of the mouth: the far buildings' lit windows, the
  shops (PHONE FIX, NOODLE 24, BAR KITE) with their neon names and lit interiors, the market
  sign's back (glyphs over THANK YOU), the van (HOTPOT GO) and the taxi passing, the bus
  shelter in front of the shops; reads as a busy street at night.
- `atmos_hero_f1.png`, `atmos_hero_f30.png`: the arch and truss at the frame's foot, the club's
  sign and door glow small at the vanishing point, the floor under the door brighter on
  frame 1 than on frame 30.
- Close views: `close_bus.png` (frame 123: the bus's lit windows with passengers, the noodle
  advert reflected in the wet road, octagonal wheels), `close_van.png` (frame 36: the van's
  livery, windscreen, headlights; the shops behind).

## 7. Idempotence and recovery

`build(ctx)` makes everything from nothing into `CPM_ends`; images and materials are made once
per build through `mats.get(ctx)` (a second image of one name would leave an earlier material
pink). Rebuilding is the only way to change the scene. Scratch renders are in `.tmp/T04/`.

## 8. Progress

- [x] 2026-12-14 Plan written by the orchestrator (design phase).
- [x] 2026-12-14 Read AGENTS.md, architecture.md §1, 3, 4, 5, 8, the layout and the kit; a
  baseline render of the stage from the `mouth` view.
- [x] 2026-12-14 M1: road, sidewalks, markings, far buildings, signal, lamps, furniture,
  cables; the ten vehicles keyed; the market sign. Looked at from `mouth` (frames 1, 30, 60)
  and `ends`.
- [x] 2026-12-14 M2: the club's front, entrance, spill and door light, the sign with its
  chasing bulbs, dressing, rope line, roof. Looked at from `club` (frames 1, 30).
- [x] 2026-12-14 Tests written (7); `check-task T04` first run failed only on
  `rebuild-from-source` for a sibling's file (Surprises 1); later runs pass.
- [x] 2026-12-14 M3 under `--atmos`: the car paint's speckle and the van's livery fixed, the
  far windows' emission lowered (1.1 to 0.8), poster titles shortened to fit, a bus shelter,
  bin bags and manhole steam added; mouth, club and hero rendered at two frames each.
- [x] 2026-12-14 Acceptance run; `status: done`.

Failed repairs to any behaviour: 0 (the manhole steam was first placed out of the mouth's
frame and moved once: a placement, not a failed repair).

## 9. Surprises and discoveries

1. `rebuild-from-source`'s network pattern flags any quoted word `socket` (the regex
   `["'](requests|socket|...)["']`): on the first `check-task T04` it failed on
   `src/cpm/alley/overhead.py:48`, a material named `"socket"` in T05's code. It passed on the
   next run, that line having changed. For AGENTS.md: never put the word socket (or requests,
   urllib, http.client...) alone in quotes in `src/`, even as a name.
2. `neon-holo` needs `signs`, so the per-task check never runs it for `ends`; a test can load
   `tests/checks/checks_r5.py` by path (after putting `tests/checks` on `sys.path`) and measure
   with its helpers. Its import registers checks in `cpm_checks.CHECKS`; drop them first or a
   second load raises "registered twice".
3. A vehicle that wraps exactly over the loop: LINEAR keys for the drive, a CONSTANT key at
   the drive's end, the next drive's start key after it, a key at frame 1 and its copy at 289,
   and a Cycles modifier (`traffic.path_keys`). Every value then repeats at f + 288 and
   f + 2016 (tested). The jump happens at y +-60, out of every view.
4. The layout's rough `hero` still frames the market sign's arch and truss at its foot but not
   its lettering, and the street is below the frame: no vehicle shows in the hero. The `mouth`
   camera stands 3.5 m from the south-bound lane: a vehicle there fills the lower part of the
   frame as it passes (frame 30: the van's headlight at the left edge). Both are T09's to frame
   (frame 1 has the red sedan in the far lane, frame 60 the taxi).
5. A light parented from Python keeps its location and rotation in the vehicle's frame (as
   AGENTS.md says); a spot pointing ahead and a little down is rotation (0, -82 deg, 0).
6. The `mouth` camera's half field is 37 deg: a prop more than about 4 m to the left of its
   axis at the road is out of frame (the first manhole place, 47 deg off, did not show).
7. Harness renders of `atmos` plus `ends` took 4 to 14 s at 960 x 540 and 32 samples while
   siblings rendered.

## 10. Decision log

- D1 Names, all invented: the market NIGHTWIRE MARKET, the club VELVET OHM; shops LAUNDRY,
  DUMPLINGS, PHONE FIX, NOODLE 24, BAR KITE, ARCADE, TOFU HOUSE; KOLD (vending), ZIPZIP NOODLE
  (bus advert and shelter), HOTPOT GO (van), SIP GRAPE / VOLT SODA (billboard), bus line
  7 HARBOR LOOP; posters DJ HALO, CHROMA, OHM ALL, NITE RUN; glyph strings from `font.kana`.
- D2 Ten vehicles, five a lane, each one object with its own lights parented, speeds 10.5 to
  16.1 m/s; waiting off-screen gives speed variety while every period stays 288 frames. A pass
  of the mouth every 29 frames on average; the test bounds the longest gap at 72 frames (3 s).
- D3 The beat: a kick every 24 frames (1 s) decaying, a softer off-beat at 12, so 12 beats a
  loop; the spill's colour magenta then violet, 144 frames each. The sign stays steady (its
  bulbs chase) so `is_emissive` reads it lit.
- D4 Sign neon at strength 2.5 (AGENTS.md: about 1.5 to 3, glow from bloom); lamps higher
  (headlights 10, sodium heads 5, the mast's red 8).
- D5 The club's front wall is 2 m thick so the doorway is a hall whose end glows; the
  building's mass starts behind it.
- D6 Lights the fog sees: the vehicles' beams, the street lamps, the door light and the spill
  (beams in the rain); the fog does not see the area lights of shops, signs' spills, the
  vending machine, the shelter and the tail glows (no lit boxes in the haze).
- D7 The far windows' emission lowered from 1.1 to 0.8 after the `ends` view showed them
  dominating (dark with accents).
- D8 The manhole's steam is this module's street steam (`materials.steam` under an `ends.`
  name), tagged `cpm_prop=street_steam`, not `cpm_steam` (that tag is the cooktops', T08).
- D9 No distant skyline behind the club: the club stays lower than the alley so the slot of
  sky stays open at the end (`CLUB_END` docstring).
- D10 No contributed scene check in `tests/ends/checks_*.py`: R5 already has three cases and
  architecture §6 allows at most three a commitment; the signs' measure lives in the unit test.

## 11. Contract change requests

None.

## 12. Outcomes and retrospective

Delivered: both ends as described in §5, 102 objects, 9,174 faces, 38 lights, 85 images;
`check-task T04` passes and the module's 7 tests pass. The mouth reads as a busy street at
night (a vehicle crosses about every 1.2 s, both ways, lamps, wet reflections, lit shops); the
far end reads as a club: a big sign, an open door glowing and pulsing, a rope line, speakers.

Not verified:

- The ends among the whole scene: T01's buildings round the mouth, T05's floor and forecourt,
  T07's queue and bouncer at their anchors, T06's signs, with T08's final grade. Only `ends`
  alone (and with `atmos` as it stood) was rendered.
- `neon-holo` and `dark-with-accents` on the full scene; this module's share of the hero's
  bright pixels.
- The film's motion: no motion blur was tried; the wheels do not turn.
- 4K stills and the stills' framing (T09); whether the hero should show traffic (Surprises 4).
- The sound (T10) and whether the club "is heard": nobody here can listen.
