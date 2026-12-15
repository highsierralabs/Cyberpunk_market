---
id: T04-ends
title: The two ends - the street with traffic, and the nightclub
status: ready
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

## 3. Scope

Owned: `src/cpm/ends/**`, `tests/ends/**`. Not: the alley's buildings (T01), the queue's
people (T07), the market sign's neon tubes if the sign is in `SIGN_SLOTS` (T06): the layout
says which module fills `MARKET_SIGN`.

## 4. Interfaces

Consumes `core.layout`: `STREET_END` (road and sidewalk boxes, the lanes with their
directions, the far buildings' face at `x = -16`), `CLUB_END` (front plane, entrance, door
light, rope line, queue line), `SIGN_SLOTS["market_sign"]` and `SIGN_SLOTS["club_sign"]`
(this module fills both; the other sign slots are T06's), `BUILDING_MASSES` (where the alley's
buildings meet the ends). Keep the club's queue line and the bouncer's anchor clear (T07). The
kit.

Provides objects in `CPM_ends`: the road `cpm_road`; vehicles `cpm_vehicle=<lane>`, moving
over the loop (at least 2 move within one second); the club's facade, entrance and sign
`cpm_club=front|entrance|sign` (the sign emissive); the two signs also `cpm_neon` and
`cpm_slot=market_sign|club_sign`; props `cpm_prop=<kind>`; lights
`cpm_module_light=vehicle|door|window`. Read by `alley-frame` and `neon-holo`.

## 5. Plan of work

M1, the street end with its road, far buildings and vehicles in motion, looked at from the
`mouth` view at two frames. M2, the club front, its entrance light and sign, looked at from
the `club` view. M3, tuning under `--atmos`, both seen down the alley from the `hero` view.

## 6. Validation and acceptance

`node scripts/check-task.mjs T04` exits 0; `alley-frame`'s end parts pass on core plus
`ends`; harness pictures of both ends at two frames, looked at. Human check: the mouth reads
as a busy street at night, the far end as a club you would hear.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the wave starts.

Failed repairs to any behaviour: 0.
