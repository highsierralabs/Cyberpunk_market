---
id: T08-atmosphere
title: Sky, fog, steam, rain and the grade
status: ready
depends_on: [T00]
owns: [plans/T08-atmosphere.md, src/cpm/atmos/**, tests/atmos/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**]
updated: 2026-12-14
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
frame, awning edges if the layout gives them). Rain must exist wherever a film camera goes
(the whole alley and the street end) at a cost the film's frame budget allows: instancing
or Geometry Nodes, culled near the camera (neighbour's method, `AGENTS.md`). The grade lives
in the compositor node group (`AGENTS.md`, "Stale advice").

## 3. Scope

Owned: `src/cpm/atmos/**`, `tests/atmos/**`. Not: flames (T02), lights of any other module.

## 4. Interfaces

Consumes `core.layout`: the alley frame, `STREET_END`, `COOKTOPS` (each with its
`steam_origin`), the stalls' `awning_edge` boxes (drips), `HOLO_SLOTS`; `core.anim`
(`LOOP_FRAMES`, the `FILM_*` constants: the film runs 2,160 frames), the kit
(`materials.steam`).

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

## 5. Plan of work

M1, fog and the grade on the stage with the prototype's density as a start, looked at down
the alley. M2, rain over the whole alley and the street end, with its frame cost measured at
1080p; drips. M3, steam at every cooktop, moving; looked at at two frames from the `food`
view.

## 6. Validation and acceptance

`node scripts/check-task.mjs T08` exits 0; `rain-and-fog` passes on core plus `atmos`; the
rain moves between two frames far apart on the film's timeline (frame 1 and frame 2,000);
harness pictures at two frames, looked at. Human check: dark and brooding with depth, the
rain visible and light, not a curtain.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the wave starts.

Failed repairs to any behaviour: 0.
