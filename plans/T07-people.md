---
id: T07-people
title: The people
status: ready
depends_on: [T00]
owns: [plans/T07-people.md, src/cpm/people/**, tests/people/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**]
updated: 2026-12-14
---

# T07: The people

## 1. Purpose

The crowd that makes it a market: low-poly people at every `PEOPLE_ANCHORS` place. Cooks in
aprons and caps behind the cooktops, one tossing a wok, one stirring a pot, one turning
skewers; merchants behind the parts tables, one bent over the repair bench; patrons standing
at stall fronts looking over the food and the bins; patrons seated on the food bars' stools
eating with chopsticks; groups of three to six gathered at standing tables or under
awnings, talking; the club's queue along the rope line and its bouncer; a few passers-by
with umbrellas or hoods up, some with a glowing visor or a light-up jacket. A consistent
faceted, faceless style with varied builds, clothes and colours; many with a small looping
motion (a head turning, an arm lifting, a body shifting weight).

## 2. Context and orientation

`PEOPLE_ANCHORS` gives position, heading, pose, role and group; `SEATS` gives the seated
anchors' stools (built by T02). Motion is periodic over the loop (`AGENTS.md`). The
neighbour's `figures` module may be read for technique; this build writes its own.

## 3. Scope

Owned: `src/cpm/people/**`, `tests/people/**`. Not: stools, stalls, umbrellas' rain.

## 4. Interfaces

Consumes `core.layout`: `PEOPLE_ANCHORS` (135: cook 26, merchant 17, browser 25, seated 20,
group 25 in six groups `g1` to `g6`, queue 9, bouncer 1, passer 12), each `Anchor`'s position,
heading (degrees from +X, counter-clockwise), pose (`POSES`, `COOK_POSE` by cooktop kind),
role, group, `support` and `seat_height`; `layout.yaw(heading, model_front)`. The kit.

Provides objects in `CPM_people`: one root object per anchor at its floor point (also when
seated), tagged `cpm_person=<anchor>`, `cpm_role=<role>`, `cpm_group=<group>`, with the body
parented under it; at least 40 faces a person; held props (bowls, chopsticks, umbrellas,
phones) `cpm_prop=<kind>`. Read by `people-placed` (within 0.3 m across, 0.5 m up; the counts
by role).

## 5. Plan of work

M1, the body kit and the poses (standing, leaning on a counter, seated, cooking, browsing,
talking, queueing), looked at close on the stage. M2, every anchor filled, clothes and
builds from a deck. M3, the looping motions and props in hands (bowls, chopsticks, wok,
umbrella, phone with a lit screen); the `groups` and `noodle_bar` views looked at.

## 6. Validation and acceptance

`node scripts/check-task.mjs T07` exits 0; `people-placed` passes on core plus `people`;
harness pictures close on a cook, a seated patron and a group, and wide over the crowd,
looked at. Human check: the people read as people doing what their role says.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the wave starts.

Failed repairs to any behaviour: 0.
