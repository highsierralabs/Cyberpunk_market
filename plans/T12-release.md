---
id: T12-release
title: Release - the release files, the README and the build page
status: draft
depends_on: [T11]
owns: [plans/T12-release.md, README.md, docs/BUILD.md, docs/screenshots/**, docs/release/**]
reads: [architecture.md, AGENTS.md, tools/**, showcase/**]
updated: 2026-12-14
---

# T12: Release

## 1. Purpose

The deliverables in their place and the pages that show them: `docs/release/` holds the
packed `cyberpunk_market.blend`, the stills as 4K JPEGs, and the full-quality showcase film
(rendered here once, after the review's last repair: about 10 to 15 hours of GPU time); the
README is a showcase of the market from the skill's template, with the build cost written by
the orchestrator; `docs/BUILD.md` holds how it was built, what was checked and what was not,
every known limit and the build cost; the third-party notices are the sound credits.

## 2. Context and orientation

The release checks (`architecture.md` §6) run on `docs/release/`. The README follows the
operator's model (`C:\highsierralabs\Platonic_solids_viewer\README.md` and its
`docs/BUILD.md`) through the skill's `assets/readme-template.md` and
`assets/build-doc-template.md`. No licence file: none has been chosen.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the task starts.

Failed repairs to any behaviour: 0.
