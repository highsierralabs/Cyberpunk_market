---
id: T09-shots
title: The stills - cameras, render settings, render and release tools
status: draft
depends_on: [T00, T01, T02, T03, T04, T05, T06, T07, T08]
owns: [plans/T09-shots.md, src/cpm/shots/**, tests/shots/**, tools/**]
reads: [architecture.md, AGENTS.md, src/cpm/**]
updated: 2026-12-14
---

# T09: The stills

## 1. Purpose

Ten distinct stills of the finished market, each from a camera of its own in the `.blend`:
the hero (the whole market from above the street end, down the full length of the alley to
the club's glow), and nine closer views in the layout's `STILLS` order: the street mouth with
traffic, a cook at a wok in flame and steam, the noodle bar's seated patrons, the grill
smoke under lanterns, the holograms overhead seen up through the rain, the parts merchants'
bins, the stacked screens, a group gathered in the crowd, the club's entrance and queue. The
tools that render them at 4K and build the release files.

## 2. Context and orientation

`STILLS` in the layout gives each a rough place; this task composes each one properly in
the built scene (lens, height, framing, depth), keeps them distinct (no two from nearly the
same place looking at the same thing), and sets the render settings (4K, samples, the
denoiser). It also times sample frames of the real scene at 1080p and 32 samples, which
sets the film's samples (§5 of the design: at most 25 s a frame). The film (T10) uses these
cameras' framings as its shots' middles.

## 3. Scope

Owned: `src/cpm/shots/**`, `tests/shots/**`, `tools/**` (stills render, release build,
release check). Not: the film (`showcase/`, T10); any change to the scene's modules (found
problems go to their owners).

## 4. Interfaces

Consumes every module through the built `.blend`. Provides the cameras tagged `cpm_shot`,
`tools/render-stills.mjs`, `tools/release-build.mjs`, `tools/release-check.mjs`
(`release-file`, `release-stills`), and a measured frame time for the film.

## 5. Plan of work

M1, the ten cameras composed and looked at at 960x540. M2, the stills at 4K, timed, looked
at full size; the frame-time sample for the film. M3, the release tools and the release
check, each case shown failing once.

## 6. Validation and acceptance

`node scripts/check-task.mjs T09` exits 0; `cameras-render` and `dark-with-accents` pass in
the gate; the ten stills at 4K looked at, with what each shows written down. Human check:
ten distinct pictures, each worth a still.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the task starts.

Failed repairs to any behaviour: 0.
