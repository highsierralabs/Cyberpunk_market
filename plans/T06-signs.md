---
id: T06-signs
title: Neon signs, blade signs and hologram advertisements
status: ready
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

M1, the sign kinds (tube lettering, blade, box, shape) on the test wall, looked at close.
M2, every sign slot filled, flicker patterns from a deck. M3, the holograms: sprite sheets
drawn by numpy, animation, glitch; looked at from the `holograms` view at several frames.

## 6. Validation and acceptance

`node scripts/check-task.mjs T06` exits 0; `neon-holo` passes on core plus `signs`;
harness pictures of the signs close and of the holograms at two frames, looked at. Human
check: saturated colour, readable shapes, holograms that read as light, not glass.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the wave starts.

Failed repairs to any behaviour: 0.
