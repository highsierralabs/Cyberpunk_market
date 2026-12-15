---
id: T11-polish
title: Polish
status: ready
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

- [ ] 2026-12-14 Plan written by the orchestrator (design phase).

Failed repairs to any behaviour: 0.
