---
id: T06-signs
title: Neon signs, blade signs and hologram advertisements
status: done
depends_on: [T00]
owns: [plans/T06-signs.md, src/cpm/signs/**, tests/signs/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**]
updated: 2026-12-14
---

# T06: Neon and holograms

## 1. Purpose

The colour of the market. Neon on the walls in the `SIGN_SLOTS`: tube lettering in the
kit's Latin and kana-like glyphs, shapes (a bowl, a fish, a chip, an arrow, a cat),
vertical blade signs sticking out over the alley stacked one above another, lit box signs,
some flickering or with a dead letter, in saturated pinks, cyans, violets, ambers and
greens. In the `HOLO_SLOTS` over the aisle, large animated hologram advertisements: a koi
fish swimming in a loop, a steaming noodle bowl, a face that turns and smiles, a spinning
chip, scrolling text in an invented script, a dancing figure; translucent, with scanlines
and a glitch now and then, their light falling on the wet ground and the rain. Every name
and advertisement is invented.

## 2. Context and orientation

The layout's `SIGN_SLOTS` and `HOLO_SLOTS` (each slot names the module that fills it). The
kit's `materials.hologram` plays a sprite sheet; `neon_flicker` gives periodic flicker.
Notes carried from the neighbour: hologram emission about 1.8 keeps colours under AgX; a
uniform light cone reads as a glass box (`AGENTS.md`). Spill lights belong to this module and
are linked to what they light when a fill would light the rain.

The slots, read from `core.layout` on 2026-12-14 (`.tmp/T06/dump_slots.py`):

- 21 `wall_<s|n>_aNN`: 1.8 to 2.6 m x 0.7 m flat on a face at z 3.8, over every other stall,
  above its awning (the note names the stall; the slot's x is the stall's centre).
- 18 `blade_<s|n>_NN`: 1.0 m (out from the face, along Y) x 3.6 m, centre 0.75 m off the face,
  at z 7.8 or 9.6 alternately; the face looks to the street end (-X).
- 11 `wall_<s|n>_bNN`: 2.6 x 1.2 m on the second and third storeys (z 7.0 or 8.4).
- 4 `banner_<s|n>_N`: 2 x 10 m high on the faces (centres z 20 to 26).
- 8 `HOLO_SLOTS`: `span` (bowl, dancer, chip, text, club: over the aisle, facing -X) and `air`
  (koi, face, scroll: 1.2 m off a face, facing across the alley), 3.5 to 8 m wide, 9 to 20 m up.

The neighbour's `src/cpb/signs/` (MIT, the operator's) is the technique: glyph cells to tube
segments, one tube mesh per glyph group, sprite sheets drawn with numpy masks, a projector
with a ray-textured light cone. Rewritten here for `cpm` (no import from it).

## 3. Scope

Owned: `src/cpm/signs/**`, `tests/signs/**`. Not: the market's sign over the mouth or the
club's sign if the layout gives them to `ends`; the stalls' own menu boards (T02, T03).

## 4. Interfaces

Consumes `core.layout`: `SIGN_SLOTS` whose module is `signs` (54: wall signs, blade signs
over the alley, banners; each with a rectangle, anchor, facing normal and size) and
`HOLO_SLOTS` (8, over the aisle, 6 to 22 m up; one is `holo_dancer`, the `holograms` still's
subject). Not `market_sign` and `club_sign` (T04). The kit (`materials.neon`,
`neon_flicker`, `hologram`, `pixel`, `font` with Latin and kana-like glyphs).

Provides objects in `CPM_signs`: every neon object tagged `cpm_neon` and `cpm_slot=<slot>`
with a coloured (saturated) emissive material; at least 40 slots lit (white neon does not
count); every hologram `cpm_hologram` and `cpm_slot=<holo slot>`, its frame index changing
over the loop and reaching the sprite sheet; spill lights `cpm_module_light=sign_spill`,
light-linked when a spill would light the rain. Emission about 1.5 to 3 (T00's measurement in
`AGENTS.md`). Read by `neon-holo` and `dark-with-accents`.

## 5. Plan of work

Files in `src/cpm/signs/`: `__init__.py` (`build(ctx)`: one builder per slot kind),
`names.py` (every word shown, invented; `say` records them for the deny-list test),
`strokes.py` (glyph cells to tube segments, tube meshes), `draw.py` (numpy masks, glow
halos, the glitch), `parts.py` (a slot's frame, backing boxes and their textures, neon
text, loops, lines and shapes, brackets, cables, spill lights, hologram panels, projectors,
light cones), `sprites.py` (the hologram sheets), `deck.py` (colour and flicker decks).

- M1, the sign kinds on the stage, looked at close: tube lettering on a backing box whose
  face carries a pixel glow halo; a lit box sign (printed emissive face, neon rim); shapes
  bent from polylines (bowl, fish, chip, arrow, cat, cup, bolt); the blade (two faces of
  stacked glyphs, a rim, a lit box stacked under it on some, brackets to the face).
- M2, every sign slot filled from the stall it stands over (its sub-kind picks the word and
  shape); colours and flicker kinds dealt from shuffled decks (steady, buzz, stutter, surge,
  blink, a dead letter); a spill light per sign.
- M3, the holograms: eight sheets drawn by numpy (bowl, koi, dancer, face, chip, scrolling
  script, club sun, scrolling price list), glitch frames, a shimmer on the emission,
  projectors (hung on cables for `span`, on an arm for `air`), ray-textured beams, a spot up
  the beam and a coloured light down onto the ground.

## 6. Validation and acceptance

- `node scripts/test.mjs --module signs` passes (build, tags, emission range, sheets, names).
- `node scripts/check-task.mjs T06` exits 0; `neon-holo` passes on core plus `signs`.
- Harness pictures, looked at and described here: the signs close (custom cameras on a wall
  sign, a blade, a banner), the `signs` view, and the holograms at two frames with `--atmos`
  and `--ghosts` from the `holograms` and `hero` still views.
- A rough darkness reading of the hero view with `--atmos` (median luminance, accent share),
  not the gate's `dark-with-accents` (which needs the whole scene).
- Human check: saturated colour, readable shapes, holograms that read as light, not glass.

## 7. Idempotence and recovery

`build(ctx)` makes everything under `signs.` names in a fresh scene; the module caches only
per build (cleared at the start of `build`). Re-running the harness rebuilds from nothing.

### Evidence (2026-12-14, each from a run by the executor)

- `node scripts/test.mjs --module signs`: 5 passed, 0 failed (10.4 s): every one of the 54
  sign slots carries a cpm_neon object with an emissive colour of saturation >= 0.6 at frame
  1; the 8 holograms' frame index takes >= 8 values, stays under the sheet's frame count,
  repeats after the loop, feeds the Closest image's Vector, and their emission's median is
  inside 1.5 x 0.85 .. 2.2 (peak <= 3.0); every tube's on-strength is inside 1.5 .. 3.0;
  >= 15 flickering tubes, >= 3 dead letters; every object `signs.` in CPM_signs only, flat,
  no modifier, <= 3,000 faces; images Closest and within size; every light tagged
  sign_spill and periodic when keyed; sheets valid and moving; no denied brand in any word.
- `node scripts/check-task.mjs T06`: `T06 PASS in 31.5 s` (py-compile 9 files; unit tests 5
  pass; build 764 objects in 1.8 s; scene checks 5 of 5 pass: `neon-holo` "215 neon objects
  (215 coloured) in 54 sign slots, 57 flickering; 8 holograms animated", `pixel-textures`
  161 image nodes Closest, 156 images within size, `low-poly` 672 meshes flat, 24,664 faces,
  `file-reopens`, `rebuild-from-source`; preview `.tmp/T06/check.png`, looked at).
- Darkness, rough (signs + atmos + ghost buildings only, 960x540, `.tmp/T06/dark.py`, the
  gate's measure): hero frame 1 median luminance 0.050, accents 2.46%; frame 200 0.047,
  2.46%; holograms still camera 0.074, 4.26%; the `atmos` eye-level view 0.065, 3.21%.
  Not the gate's `dark-with-accents` (it needs the whole scene and T09's hero camera).

### What was looked at (harness PNGs in `.tmp/T06/`, each opened and viewed)

- `signs_v1.png`, `check.png` (the `signs` view, stage light): blades of stacked kana and
  Latin words down both sides, rims in a second colour, shapes under some; wall signs
  seen edge-on across the alley; the dancer, the bowl and the text hologram far off.
- Close (`close_wall_a*.png`, `close_blade.png`, `close_wall_b*.png`, `close_banner.png`,
  `close_wall_n.png`): tube letters on a backing whose pixel texture glows in blocky steps
  round the tubes (the halo), a lit box ("ZUZU / WOK" on a deep teal field, pink rim; "NEKO"
  with invented glyphs on an amber field, violet rim), a skewer shape beside "YAKI", a
  transformer and its conduit beside each wall sign. First pass: lit box fields at full
  colour read pastel (pale cyan, cream); fixed (Decision D2) and seen saturated after.
- `holo_f1.png`, `holo_f100.png`, `final_holo_f1.png`, `final_holo_f200.png` (the `holograms`
  still's camera, `--atmos --ghosts`): the dancer over the aisle changes pose between frames
  (arms out at 1, arms up at 100, one knee raised at 200), scanlined, its edges bright and
  its fill translucent with the rain and the far signs seen through it: it reads as light,
  not glass. The rain is lit pink-cyan round it; the cable-hung projector and its faint ray
  wedge show under it. Blade letters (PARTS/DATA, kana) saturated pink, cyan, orange, violet.
- `hero_f1.png`, `hero_f150.png`, `final_hero_f1.png`, `final_hero_f200.png` (hero view,
  `--atmos --ghosts`): the bowl hologram dominates the near aisle (chopsticks lifting
  noodles), blades HOTEL/BAO and kana columns frame it, the club sun and scrolling text far
  off; at frame 150 a blade is caught dimmed by its flicker; a faint orange pool on the
  ground under the bowl.
- `close_koi.png`, `close_face.png` (air holograms from across the alley): the koi circling
  over lily pads off the north face, its projector on an arm and the cone's rays; the face
  (purple hair, teal skin) with MIRA / SYNC beside it, banner_s_2 seen through its left side.
- `final_eye.png` (`atmos` view at eye level): wall signs over the stalls (TEPPAN with an
  egg, ZUZU WOK lit box, NEKO, BAR), blades receding, the bowl overhead.

## 8. Progress

- [x] 2026-12-14 Plan written by the orchestrator (design phase).
- [x] 2026-12-14 Executor: read AGENTS.md, architecture.md, the layout, the kit and the
  neighbour's signs module; slots dumped; plan body completed; status in-progress.
- [x] 2026-12-14 M1: strokes, shapes, draw, deck, names, parts written; wall, blade, banner
  and lit box kinds seen close on the harness.
- [x] 2026-12-14 M2: all 54 sign slots filled from decks; flicker kinds and dead letters;
  a spill light per sign (two per blade and banner).
- [x] 2026-12-14 M3: eight sheets (bowl, koi, dancer, face, chip, text, club, scroll) drawn
  and checked as PNG grids (`.tmp/T06/sheets.py`), then in Blender at two frames.
- [x] 2026-12-14 Tests (`tests/signs/test_signs.py`) and `check-task T06` pass; plan done.

Failed repairs to any behaviour: 0.

## 9. Surprises and discoveries

1. `AGENTS.md` (§1, Commands) says the harness's `--view` takes every still's name; at
   2026-12-14 `MODULE_VIEWS` holds only `hero`, `mouth` and `club` of the stills, so
   `--view holograms` exits with "unknown view". Worked round with `--cam` from
   `layout.STILLS["holograms"]` (`33.0,-0.8,1.6;48.0,0.8,13.0;18`). For the orchestrator:
   correct AGENTS.md or add the stills to `MODULE_VIEWS` (T00's file).
2. A lit box face whose field is the full neon colour read pastel (pale cyan, cream) even at
   emission 1.3 on the stage and 0.75 under `atmos`; a field scaled so its brightest channel
   is 0.62 (sRGB) at 0.75 reads saturated. Violet `#9b3cff` tubes read lavender at 1.8 to
   2.0; `#7a22ff` stays violet. (Under the current `atmos` grade, 2026-12-14.)
3. On the first `check-task T06` run `rebuild-from-source` failed on
   `src/cpm/alley/overhead.py:48` (T05's file): the check's network pattern matches any
   string literal `"socket"`, there a lamp socket's material name. The same scan over
   `src/cpm/signs` found nothing (`.tmp/T06/scan_src.py`). On the second run the case
   passed (the sibling's file had changed). A false-positive risk in T00's check worth a
   line in AGENTS.md: do not name anything `"socket"` in a string.
4. `holo_scroll`'s volume (x 19 to 25, z 18.25 to 21.75, 1.2 m off the south face) stands in
   front of the lower third of `banner_s_1` (x 19 to 21, z 19 to 29): the menu hologram
   floats over the banner's bottom glyphs (`close_banner.png`). Both are this module's;
   left as the layout places them.
5. The sprite sheet's 2,048-texel limit caps a scroller at about 33 frames of 60 texels, so
   the text and menu holograms step like an LED ticker (6 and 3 texels, or 2 for the menu,
   every 9 loop frames) rather than scroll smoothly.

## 10. Decision log

- D1 (2026-12-14) Emission: letter tubes 2.0, rims and accents 1.8, the backing's halo 0.9,
  lit box faces 0.75, holograms 1.7 to 2.0 with a shimmer (glitch frames dip to 0.3x and
  surge to 1.35x). Inside AGENTS.md's 1.5 to 3 for neon; started at 2.6 and lowered after
  the close renders (violet read lavender).
- D2 (2026-12-14) Lit box fields scaled to a brightest channel of 0.62 and drawn at 48
  texels a metre (signs may use their own density, §5), the base colour dimmed to 0.2 so the
  spill light does not wash the face. Seen saturated in `close_wall_a4.png`, `close_wall_b4.png`.
- D3 (2026-12-14) One neon object per sign group of one colour and one flicker (the steady
  letters together; a dead or stuttering letter its own object), not one per glyph: 215
  neon objects for 54 signs.
- D4 (2026-12-14) Spill lights: a point light per wall sign and banner half, one each side of
  a blade, with `visible_volume_scatter` off; each hologram a spot up its beam and a spot down
  to the ground, both seen by the fog and the rain on purpose ("their light falling on the wet
  ground and the rain"). No light linking: no rain curtain appeared in the holograms and hero
  renders with `--atmos`. 92 lights in all.
- D5 (2026-12-14) Blades carry the same glyphs on both faces (seen from the club end too);
  three styles dealt from a deck: kana stack, kana stack over a neon shape, a Latin word.
- D6 (2026-12-14) Mounts: `span` holograms have a projector hung by two cables to the faces;
  `air` ones a projector on arms and a strut from the face. The panel keeps the slot's
  normal and is fitted to the sheet's aspect inside the slot's rectangle.
- D7 (2026-12-14) Decks (`deck.py`): colours weighted to pinks, cyans, violets, ambers and
  greens; a whole sign steady 9, buzz 4, surge 3, stutter 2; a letter none 6, dead 3,
  stutter 2, buzz 1; banners surge; arrows blink. A sign's spill light is keyed with its
  tubes' flicker.

## 11. Contract change requests

None.

## 12. Outcomes and retrospective

Done. `src/cpm/signs/` (8 files) fills all 54 sign slots and all 8 hologram slots: 764
objects, 215 neon objects (57 flickering), 8 animated holograms, 92 spill lights, 156 packed
images, 24,664 faces, built in about 2 s. Tests and `check-task T06` pass.

Not verified:

- `dark-with-accents` on the real hero still: it needs the whole scene and T09's camera.
  The rough reading above (accents 2.46% against 1%) had no buildings, stalls or people.
- The signs against T01's real faces and T05's wet floor (only ghost boxes and the stage's
  ground here): whether a backing box or a blade bracket clashes with a balcony or a pipe,
  and how the holograms' down lights read in real puddles.
- Flicker and playback were seen at two or three frames each, not as a moving sequence.
- Render times: the GPU was shared with sibling tasks.
