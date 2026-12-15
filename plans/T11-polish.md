---
id: T11-polish
title: Polish
status: done
depends_on: [T09, T10]
owns: [plans/T11-polish.md]
reads: [architecture.md, AGENTS.md, src/**, showcase/**, tools/**]
updated: 2026-12-15
---

# T11: Polish

## 1. Purpose

What a person meets, finished: the stills and the preview film looked at as a viewer would,
and every state that looks or feels unfinished improved, weakest first. It owns no path but
this plan; in any module it may change numbers, colours, lighting, placement, density,
motion, framing and wording, and how a thing is drawn where an item needs it. It changes no
commitment, no contract and no check's threshold.

## 2. Context and orientation

The list below is kept from the first picture of the build (the orchestrator adds what it
sees, the executors' Surprises, the stranger's pass). Runs after the stranger's pass and
before the review round, alone, about an hour: a floor of 45 minutes of work, a deadline of
90 (the skill's `references/plans.md`, "Polish").

## 2a. How

- **What it may change.** It owns no path but this plan. In any module (`src/cpm/<module>/`,
  `src/cpm/shots/`, `showcase/moves.py`) it may change numbers, colours, lighting,
  placement, density, motion, framing and wording, and how a thing is drawn where an item
  needs it. It changes no commitment (`architecture.md` §1), no contract (`src/cpm/core/**`,
  the layout included), no check's threshold, and no test's expectation except where the
  look was changed on purpose (then the owning module's test is brought up to date, in the
  same change, and the Progress line says so). An item that needs more comes back to the
  orchestrator.
- **From the product as a person meets it.** Build (`node scripts/build.mjs`), render the
  stills from the built file (`node tools/render-stills.mjs --res 1920x1080 --samples 64`
  for looking; 4K crops for the pixel look of a close still), and frames of the preview film
  where an item is about motion. Keep stills before and after each change in `.tmp/T11/`.
- **Order.** The weakest state first: the hero, where the film lands and holds for 10 s.
  Then what a viewer meets first: the film's opening shots (`mouth`, `wok`, `noodle_bar`).
  Then the rest of the list in the order a viewer would notice.
- **Each change a line in Progress**: what, where (file), why, and the still that shows it.
- **Time.** A floor of 60 minutes of work by the clock and a deadline of 120 (raised from 45 and 90 by the
  orchestrator on 2026-12-15, when the list had grown to ten items with the stranger's pass).
  Read the clock when you start and before you report; do not report before the floor while
  an item that is yours to do is undone.
- **What "left" means.** An item stays left only for one of three reasons, written beside it:
  it would change a commitment, a contract or a check's threshold; two tries at it failed;
  or it is a matter of taste for the operator (the closeout puts it to them with the still).
- **After it.** `node scripts/gate.mjs` passes; `node scripts/check-task.mjs <id>` for each
  module touched; the ten stills rendered again at 1920x1080 and looked at.

## 3. The list

(Kept from the first picture; each item with the still or the frame that shows it.)

- P1 (T02 report, before 22:25) The fryer is the dimmest food stall; the noodle stockpot the least
  striking from far away. `.tmp/T02/m4/s1.png`.
- P2 (orchestrator, 22:25, `.tmp/T02/m4/s1.png` bottom left) A counter front's pixel pattern
  (the drinks stall) still reads as noise at a close still's distance; the wok's flame tongues
  read spiky and regular, like a crown, rather than licking.
- P3 (orchestrator, 22:25) The stalls alone read dark under `--atmos`; judge again with the
  buildings, signs and people in (the whole scene) before changing any light.
- P4 (orchestrator, 22:27, `.tmp/T06/final_holo_f200.png`) The dancer hologram reads pinkish
  white, nearly pastel, against the saturated signs; the two scrolling holograms step like an
  LED ticker (T06 Surprises 3).
- P5 (orchestrator, 22:29, `.tmp/T04/atmos_mouth_f60.png`) The rain at the street end reads
  heavy, a curtain of streaks, not the brief's light rain (atmos as it stood mid-wave: judge
  again on the whole scene).
- P6 (T07 report; `.tmp/T07/a_noodle.png`) A passer-by (`passer_02`) stands 0.8 m from the
  `noodle_bar` still's rough camera and fills its right edge: T09 frames round it.
- P7 (T04 report) The rough hero still shows the market sign's arch but not its lettering, and
  no traffic (the street is below the frame): T09.
- P8 (orchestrator and T09, 00:28, the ten 4K stills in `renders/release/stills/`; sheet
  `.tmp/orch/stills_sheet.png`) Weak points, by still:
  - hero: about 40% of the frame is dark facade under rain; the club's glow at the far end
    is hidden behind the holograms; the closing shot lands here, so it is the weakest state
    that matters most.
  - mouth: the road's wet mask reads as black pixel blotches.
  - wok: crown-shaped flames (P2); the tiled back wall reads as a QR code; a browser hides
    the second cook.
  - noodle_bar: the nearest seated patron is a dark faceless mass; puddles read as black
    holes; rain drops just past the near-camera cull render as long white needles.
  - grill_smoke: the smoke is faint; YAKI neon hidden behind its stall's awning board; the
    hooded passer-by in the foreground.
  - holograms: the dancer near pastel (P4); rain heavy against the dark facades (P5).
  - parts_bins: cable bundles read as white starbursts.
  - screens: the upper quarter is dark wall.
  - groups: the group shows mostly its back.
  - club: very magenta; white octagon outlines at floor level by the door (not identified:
    splash instances?); the bouncer lost against the wall.
- P9 (T10 M3 report, 02:46; the preview film `.tmp/T10/films/preview.mp4`, film frame numbers;
  look sheets `.tmp/T10/m3_look/`) In motion:
  - mouth: the near-lane traffic (T04) seen from T09's far-sidewalk camera. Five vehicles in
    the 288-frame loop each cover much of the frame (scene frames about 17-41, 81-97, 105-157,
    193-209, 253-273). The shot now runs the scene 179 frames ahead
    (`showcase/render_showcase.py` `SCENE_OFFSET`), which clears its opening, still frame and
    dissolve, but a van still fills the frame at film frames 129-141. Thin the near lane, keep
    it to small cars, or move it off the camera's line, without losing traffic at the end
    (R2: moving vehicles at the street end).
  - wok: crown-shaped flames throughout the shot (169-360), as P2; a white rain needle at the
    lower centre-left of the still frame (265), as P8 noodle_bar.
  - holograms: the dancer reads pink-white (673-864), as P4.
  - noodle_bar: the nearest seated patron becomes a dark mass at the shot's end (500-528).
  - hero: the film holds it for 10 s (1680-1944); dark facades fill about 40% of the frame,
    as P8.
  - The market sign's "W" in NIGHTWIRE dims for single frames during the hold and the fade
    (1771, 1933): its designed flicker, on the film's last image. Keep the flicker elsewhere;
    the market sign's own letters may hold steady.

- P10 (the stranger's pass, 02:58; stills from T09's release build in `renders/release/stills/`,
  crops WxH+X+Y at 3840x2160; film times on the preview film):
  - hero, the weakest still: it should show the whole market, but the NIGHTWIRE gantry and
    the bowl hologram cover the alley. The stalls show only as striped tarps, the people as
    specks (1280x720+1280+1000), and the club end is hidden behind a stack of signs.
    The "BAO" blade sign reads "BFC": a balcony on the right building covers half of the A
    and the O (500x700+2250+780). This stays on screen for the whole closing hold.
  - mouth, the weakest moment of the film: the first 1.5 s are mostly dark, a near-black car
    crosses at 0.5-1.4 s, and a white "HOTPOT GO" van about 3 m from the camera fills the
    frame at 5.25-5.9 s (as P9).
  - The rain reads heavy, not light, in hero and holograms (long dense streaks against the
    dark facades); in screens only two streaks show, both right at the camera. Drops near the
    camera render as solid white blades: noodle_bar 600x500+3240+1600 and its top edge near
    x 3290; grill_smoke near (1585, 1150). (As P5 and P8; R5 promises a light rain in every shot.)
  - wok: the woks do not read as woks, each a dark slab with opaque orange cones through it
    (1100x700+1000+850). A striped beanie swallows a patron's head down to the neck
    (900x900+2500+450).
  - grill_smoke: the blue sign above "YAKI 3" sits behind its own awning, with only the tops of
    the letters showing (1200x800+1000+500), as P8.
  - parts_bins: white RAM sticks or IC tubes burst out of a bin like an explosion
    (1000x600+1200+300), as P8.
  - club: the bouncer is nearly lost against the dark wall (1100x900+600+1150). Most of the
    queue faces the shutter, not the door (1400x900+2440+1200). The doorway shows a flat
    skyline picture (no interiors is a non-goal; make it read as light and haze beyond the
    door rather than a picture, if cheap).
  - The final hold shows "NIGHT IRE" when the W flickers off (about 67.5 s and 80.5 s), as P9.
  - Laundry, promised on the facades in architecture.md section 1, was not found by the
    stranger in the file or the stills (`src/cpm/buildings/clutter.py` builds it): make sure
    some shows in at least one still.

## 8. Progress

- [x] 2026-12-14 Plan written by the orchestrator (design phase).
- [x] 2026-12-15 03:04 Started. Built; the ten stills before any change at 1920x1080, 64 samples:
  `.tmp/T11/before/`. Every later set: `.tmp/T11/r1` to `r4`, the last `.tmp/T11/after/`.
  Another agent used the GPU throughout: no render time below is a measurement.
- [x] P8, P10 hero. `src/cpm/shots/poses.py`: the hero from (-13, -0.5, 13) looking at
  (35.1, 0, -0.8) at 26 mm, high over the cross street, to (-1.0, 0.9, 3.6) looking at
  (40, -0.4, 2.0) at 17 mm, its subject `club`: from the mouth, just under the market sign's
  board and over the crowd's heads. Why: every span hologram (bowl, dancer, chip, text, club)
  hangs on the alley's axis 7 to 22 m up, so from the old place they stacked in front of the
  club, and from above the awnings the stalls are tarps. Now: the stalls and their cooks down
  both sides, people in the aisle, lanterns and blade signs, the bowl hologram whole at the
  top, the club's glow at the vanishing point. Sixteen framings tried
  (`.tmp/T11/hero_probe/`, `hero_gate/`); before `before/hero.png`, after `after/hero.png`.
- [x] Hero against `dark-with-accents` (§5), measured by `.tmp/T11/measure.py` (the check's
  formula on display values) at the gate's 480x270 and 16 samples. On the first build with
  the new hero: 24 mm median 0.123 (would fail), 20 mm 0.116, 18 mm 0.106. The later changes
  (the laundry's, fryer's and pots' lights, the lighter puddles, the denser smoke) lifted 18 mm
  to 0.115; the puddles' darkening was eased back (0.62 -> 0.52) and the lens went to 17 mm:
  median 0.110, accents 5.5 % (`.tmp/T11/seen_probe.py`, which calls the checks' own code).
  The old hero measured 0.068 (the gate reported 0.070). The eye-level alley is brighter than
  the old view: the lit haze down its length. The gate's own number: below.
- [x] The orchestrator's gaps pass added "seen" parts to five scene checks during this run
  (`tests/checks/`, T00 D15). Measured on this build with `seen_part` itself: rain from the
  hero 0.0033 (threshold 0.0028; it was 0.0030 with 0.18-0.34 m streaks and a far fade from
  16 m to 0.25, so the streaks went to 0.22-0.40 m and the far fade to 22-60 m, keeping 0.4),
  holograms 0.0078 (0.0033), steam 0.0148 (0.0028), parts 0.0197 (0.0094), club sign 0.0213
  (0.0073).
- [x] P8, P10 the closing shot. `showcase/moves.py`: it still opens on `holo_bowl` (at the top
  middle of the new hero's frame; not the club shot's subject, D-08), from 5.5 m (was 10) at
  1.35 times the hero's lens (was 1.8), and pulls back 8.61 m down over the first string of
  bulbs and under the market sign's board, turning 24.8 degrees (`render --check`). A
  `subject_point()` reads a hologram or a cable span. `render --check`: nothing within 0.5 m
  of any shot's camera. Frames of the pull-back at 480x270 looked at:
  `.tmp/T11/sheet_hero_frames.png` (opens on the bowl, descends smoothly, lands on the hero).
- [x] P9 market sign. `src/cpm/ends/neon.py`: NIGHTWIRE's letters hold steady (the W's buzz
  removed); the buzz moved to a glyph of the yellow lettering on the sign's back (alley side),
  so the module keeps a flickering neon (`tests/ends` asks for one). Other signs untouched.
- [x] P5, P8, P10 rain: the second repair of this behaviour, of a different kind from T08's
  (density, shader). `src/cpm/atmos/rain.py`, `params.py`: each streak's opacity scales with
  its distance from the camera (stored by the GN group as `atmos_rfade`, read by the
  material): rising over 0.6 to 2.5 m (`RAIN_FADE_NEAR`), falling to 0.4 over 22 to 60 m
  (`RAIN_FADE_FAR`, `RAIN_FAR_KEEP`); the hard cull 1.4 -> 0.6 m; streaks 0.28-0.52 -> 0.22-0.40 m
  long. And
  the solid white blades by the camera (noodle_bar, screens, grill_smoke) were not rain but
  the awnings' drops, which had no camera fade: `rain.py` drips now fade in over 1.6 to 4.0 m
  (`DRIP_FADE_NEAR`). Seen: holograms and mouth read as light rain (`before/` against
  `after/`), the blades gone from noodle_bar and screens (`r2`, `after`). A 1.0 to 2.6 m drip
  fade (`r4`) brought the noodle_bar blades back; reverted.
- [x] P9, P10 mouth traffic. `src/cpm/ends/traffic.py` FLEET: the far lane (x -9.9, 2.7 m in
  front of the mouth camera) carried a van, three cars and a taxi, each filling the frame; it
  now carries a motorbike and a hatchback, which cross that camera's line at scene frames
  about 85 and 140, outside the mouth shot (scene 180 to 287, 0 to 83). The van and the bus
  moved to the near lane's slots that pass outside the shot too; a hatchback, a dark sedan,
  the red sedan and the taxi pass the mouth 7 m from the camera during it. Eight vehicles, a
  pass at y = 0 at least every 58 frames. `SCENE_OFFSET` (in `showcase/moves.py`) kept at
  179, its note rewritten. Frames: `.tmp/T11/sheet_mouth_frames.png` (r4: the van at 7 m still
  half the frame's width at film frame 73, so it moved) and `sheet_mouth_final.png`.
- [x] P2, P8, P10 wok. `src/cpm/food/textures.py` the wok's steel lifted from near-black;
  `cooktops.py` a bright rolled lip on the rim, the wok tipped 12 degrees toward the aisle (was
  9 toward the cook), the flare starting under the wok at 0.2 m and leaning out 0.18 m along
  its wall; `flames.py` `ring(uneven=True, cap=...)`: tongues at random angles, radii and
  leans, those turned toward the cook held short of the counter's back edge (the first version
  reached into the cook's work box: `check-task T02` failed `test_work_boxes_clear` on six
  flares; fixed in the source, the test unchanged); the orange ramp see-through from its middle
  up. Seen (`after/wok.png`): a bowl with a lit inside, a lip and a ladle; flames licking up its
  sides.
- [x] P10 the striped head. It was a hood cut from a striped top's cloth. `people/crowd.py`: a
  hood in plain cloth of the top's colour, a beanie plain (no new deal, so no one else's look
  moved); `people/body.py`: the beanie snugger and higher. Seen in `after/wok.png`.
- [x] P8 noodle_bar. `people/crowd.py` `LOOK_OVERRIDES`: the nearest seated patron
  (`seated_s04_noodles_seat1`) in a mustard jacket with a cyan visor, applied after every
  deal. `alley/floor.py`: puddles' wet roughness 0.025 -> 0.06 and darkening 0.45 -> 0.52
  (the band 0.04 -> 0.07, 0.5 -> 0.55): they mirrored the dark facades as black holes.
- [x] P8, P10 grill_smoke smoke. `atmos/steam.py`: the grill's smoke 14 -> 20 cards, 0.40 ->
  0.46 m, rising 1.8 m; the smoke a lighter grey at opacity 0.8 (was 0.7).
- [x] P4, P8 holograms dancer. `signs/sprites.py`: a deeper pink body (#ff1ec4 at 0.85) with a
  pink edge (#ff5ad8) where the edge was pale pink-white; `signs/__init__.py` its strength
  1.8 -> 1.5. Seen pink, not pastel (`after/holograms.png`).
- [x] P8, P10 parts_bins. `parts/kinds.py` `fill_heap`: a long thin part (the IC tubes) lies
  nearly flat along its box's long side; the same random draws, so the other parts keep their
  places. The white starbursts are gone (`after/parts_bins.png`).
- [x] P8 screens. `shots/poses.py`: the camera's target 1.2 -> 0.98 m (3.3 degrees down); the
  dark shelving above the monitors is about the top 15 % of the frame (was a quarter).
- [x] P8 groups. `people/body.py` `heading_of()`: `group_g5_1` turned to 75 degrees and
  `group_g5_2` to -45 (`HEADING_OVERRIDES`), three-quarter to the camera, where they stood
  with their backs to it. `tests/people/test_people.py` brought up to date in the same change:
  it compares the root with `heading_of(anchor)`, not the anchor's heading.
- [x] P8, P10 club. `people/crowd.py`: the bouncer in a charcoal jacket with lit cyan trim;
  `people/body.py`: the queue turned 70 % of the way toward the door (`QUEUE_TURN`);
  `ends/tex.py` `club_inside`: haze and slanting beams instead of fourteen silhouettes that
  read as a skyline; the white octagons by the door were the speakers' rings at emission 2.0:
  `ends/club.py` 0.8, the speaker boxes a shade lighter; the door's spill 900 -> 600 W; the
  club sign's spill cyan, not magenta (`ends/neon.py`).
- [x] P10 laundry. `buildings/clutter.py`: two 35 W warm lights beside every laundry pole
  below 22 m (36 poles in the file, 14 lit). Seen in `after/holograms.png` (crop
  `.tmp/T11/crop_holo_laundry_r4.png`: a magenta sheet, green trousers, a white towel).
- [x] P1. `food/cooktops.py`: the fryer's heat lamp 8 -> 26 W and a 20 W light over its oil;
  the noodle stockpot a 12 W blue glow from its gas and a 22 W warm light in its steam.
  Not looked at close: no still frames those stalls.
- [x] P2 counter front, P8 wok wall. `food/textures.py`: tiles' grime and the splash-back's
  soot a shade darker than the glaze, not half. Not verified on the drinks stall.
- [x] P8 mouth road. `ends/street.py`: the asphalt's puddles 0.02 -> 0.06 wet roughness,
  darkening 0.45 -> 0.62.

Left, each with its reason:

- grill_smoke's YAKI sign behind its awning (P8, P10): contract. The wall sign slot over the
  stall is at 3.45 to 4.15 m (`layout.SIGN_SLOTS`, frozen) behind a 2.35 m awning; from the
  still's camera at 1.25 m the line over the awning's board meets the wall about 4.5 m up. It
  needs the slot higher or a camera about 2.6 m up (another still).
- The wok stall's back wall still reads as a block pattern at the top left after the grime
  change (`after/wok.png`); its source was not traced in the time. A browser still covers
  the second cook. Taste, for the operator, with `after/wok.png`.
- The club still is still mostly magenta (`after/club.png`): taste, for the operator.
- screens shows only a few faint streaks of rain: the shot looks into a stall under its
  awning, and the open air in view is a strip of aisle under 2 m deep, where streaks are near
  and faint by design. Two repairs have now touched the rain; per the brief, no third patch.
  For the operator, with `after/screens.png`.
- The hooded passer-by in grill_smoke's foreground (P8): kept, part of T09's composition.

- [x] 04:05 Acceptance on the final source. `check-task`: T01 PASS 27.2 s, T03 PASS 26.1 s,
  T04 PASS 21.5 s, T06 PASS 27.3 s, T07 PASS 27.7 s (run 03:51 to 03:54, no change to their
  modules after); T02 PASS 21.8 s, T05 PASS 28.4 s, T08 PASS 18.7 s, T09 PASS 97.1 s, T10 PASS
  10.6 s (run again 04:01 to 04:05 after the last changes). `node scripts/gcg-evidence.mjs run
  gate`: GATE PASS in 138.7 s, all 19 required cases, receipt
  `.gcg/runs/20261215T120528431Z-gate-e7d436/receipt.json`; `dark-with-accents` median 0.110,
  accents 5.5 %; rain seen from the hero 0.0033 (at least 0.0028); holograms 0.0078 (0.0033);
  steam 0.0148 (0.0028); parts 0.0197 (0.0094); club sign 0.0213 (0.0073); pixel-textures food
  0.725, ends 0.332 (floors 0.435, 0.200). `showcase.mjs render --check`: nothing within 0.5 m
  of any shot's camera; the hero's pull-back 8.61 m, lens 23 -> 17 mm. The ten stills rendered
  again at 1920x1080, 64 samples, and looked at: `.tmp/T11/after/`, side by side with the
  before in `.tmp/T11/pairs/<still>.png`, sheets `sheet_before.png`, `sheet_after.png`.

Failed repairs to any behaviour: 1 (the rain's lightness, T08's first repair). T11's repair
of it (opacity by distance, and the drips' fade) is the second; it held in the stills looked
at, with screens' sparse rain noted above.

## 9. Surprises and discoveries

- **The white blades by the camera were the awnings' drops, not rain** `[O]`. They stood at
  the same pixels before and after the rain's change (noodle_bar, screens); `atmos.drips` had
  no camera fade, and a drop falling about 1 m from a camera under an awning's edge, stretched
  as it falls, fills a tall strip of the frame. A drip fade from 1.0 m brought them back; from
  1.6 m they are gone.
- **Every span hologram hangs on the alley's axis** (bowl 7-11 m at x 12, dancer 7-12 m at
  42.5, chip, text, club higher) `[O]`, so from any camera on the axis at the street end above
  about 8 m they stack in front of the club, and from above the awnings (2.5 to 2.8 m) the
  stalls read as tarps. An eye-level hero sees under them.
- **An eye-level hero sits near `dark-with-accents`' 0.12** `[O]`: the lit haze down the
  alley's length is bright. At gate size a wider lens takes in more dark edge: 24 mm 0.123,
  18 mm 0.106 on the same build; small light additions elsewhere (each 20 to 70 W) moved it by
  0.009. The next change to lights or haze should be measured against the hero.
- **The rain's share of the hero's mean luma is close to the new seen threshold** (0.0033
  against 0.0028) `[O]`: the eye-level hero sees less rain than the old high view (0.0075).
  Less rain anywhere near the hero's camera will fail `rain-and-fog` in the strict gate.
- **`SCENE_OFFSET` is in `showcase/moves.py`**, not `render_showcase.py` (the brief named the
  latter) `[O]`.
- **The white octagons by the club's door were the speakers' rings** (an uncapped 8-sided
  band of `neon_magenta` pulsing to emission 2.0, which reads white) `[O]`.
- **The striped "beanie" was a hood** cut from its wearer's striped top (`wear_mat = top`) `[O]`.
- **A probe script with a relative output path wrote outside the tree** `[O]`: Blender resolved
  `render.filepath = ".tmp/T11/..."` against the drive's root (`C:\.tmp\T11\hero_probe`, six
  PNGs). Pass absolute paths to `render.filepath`. See the report's incidents.

## 10. Decision log

- **D1. The hero at eye level from the mouth, 17 mm** (not a higher or longer view): the only
  framings that showed stalls, cooks and the club's glow together were under the holograms and
  below the awnings' tops; 17 mm keeps `dark-with-accents` about 0.010 under its limit
  (sixteen framings measured, `.tmp/T11/hero_probe/`, `hero_gate/`, `hero_gate2/`).
- **D2. The closing shot still opens on the bowl hologram**, now from 5.5 m: it sits at the top
  middle of the new hero's frame, and the pull-back from it (8.6 m, down and back) stays clear
  of the bulbs and the sign's board by more than 0.5 m. Rejected: a lantern span (in the frame
  but a weaker subject).
- **D3. The rain's lightness by distance, not density**: opacity rising over 0.6 to 2.5 m and
  falling to 0.4 over 22 to 60 m, shorter streaks; the drips faded near the camera.
- **D4. Targeted overrides for single figures** (`LOOK_OVERRIDES`, `HEADING_OVERRIDES`,
  `QUEUE_TURN`) applied after the shuffled decks are dealt, so no other figure's look moves.
- **D5. Traffic thinned on the lane in front of the mouth's camera** rather than moving the
  camera: the mouth still keeps its framing and its red car.

## 11. Outcomes and retrospective

See the report of 2026-12-15 and the Progress above: every item of section 3 was worked or
is left with its reason. Not verified: the stills at 4K and 128 samples (looked at only at
1920x1080, 64 samples, and crops of those); the film rendered whole (only frames of the
mouth and the closing shot, at 480x270); the sound (unchanged); the fryer and the stockpot up
close (no still frames them); the drinks stall's counter front; any render time (the GPU was
shared throughout).
