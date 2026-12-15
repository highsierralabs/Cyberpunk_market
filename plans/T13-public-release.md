---
id: T13-public-release
title: Public release - the MIT licence, and the repository made public
status: in-progress
depends_on: [T12]
owns: [plans/T13-public-release.md, LICENSE]
reads: [architecture.md, AGENTS.md, README.md, docs/BUILD.md, docs/GOVERNANCE.md, .githooks/**]
updated: 2026-12-15
---

# T13: Public release

## 1. Purpose

The operator, 2026-12-15, after v1.0.1: "It sounds much better. We'll keep it. Go ahead and
delete the temporary files. We'll do a MIT license and make it public, and add the row to the
Claude.md."

## 3. Scope

Owned: `LICENSE` (the MIT text, byte for byte the one in Cyberpunk_building and
Platonic_solids_viewer, copyright 2026 Kris E. Granholm) and this plan. Changed under their
owners' plans: the README's licence section and BUILD.md's "private" (T12's), and the
profile, `AGENTS.md`, `architecture.md` A8 and D-14, the run log and the plan index (RUN's).

Not done: a new release tag (the release stays v1.0.1; the licence is a later commit on
`main`), GitHub Pages (nothing here is a web page), branch protection, a description and
topics (not asked for).

## 5. Plan of work

- M1. Before anything is published: every blob, commit message, tag message and identity in
  the history scanned for this machine's name, the account name, home-folder paths, tailnet
  names, credentials and email addresses (`.tmp/T13/scan_history.mjs`, not tracked, reading
  the names at run time; the `.blend` decompressed frame by frame, since the `pre-push` scan
  cannot see inside it).
- M2. `LICENSE`; the licence in the README; the documents that say "private" brought up to
  date.
- M3. The gate through the runner; the commits by path; the push (the `pre-push` hook, kit
  1.1, scans text and binary files).
- M4. The repository made public (`gh repo edit --visibility public`), then read back:
  visibility, the licence GitHub detects, what a visitor without a token gets.

## 6. Validation and acceptance

- The history scan finds nothing of this machine or account (section 9 lists what it found).
- `node scripts/gate.mjs` passes; `plans-check --unowned` OK.
- The `pre-push` hook passes on the push.
- After M4: `gh repo view` reports PUBLIC and the MIT licence; anonymous requests reach the
  README and the licence.

## 8. Progress

- [x] 2026-12-15, between 14:47 and 15:20 (no clock read at the run), M1: 389 blobs (324.1 MB as scanned, the `.blend`'s 46 frames
  decompressed), 97 commits and 4 tags: no machine name, account name, home-folder path,
  tailnet name or credential; one identity in the history, the repository's noreply address.
  Section 9 lists the one address found.
- [x] 15:20 M2: `LICENSE` copied from Cyberpunk_building (`cmp` identical, the same text as
  Platonic_solids_viewer's).

Failed repairs to any behaviour: 0.

## 9. Surprises and discoveries

- The history scan's "email" hits in the `.blend`, the film, a still, the WebP and the club
  recording are compressed bytes that happen to read as `x@y.zz` (domains such as `33.bff`).
  One is real: the stir-fry recording (`showcase/audio/stir-frying-ch412.mp3`) carries an
  address in its ID3 artist field (TPE1, byte 118): the recordist's own credit as radio
  aporee and archive.org distribute it. The file is byte for byte the original (its SHA-1
  matches CREDITS.md), and it has been in the history since T10 M1; removing it would mean
  rewriting pushed history. Published as is: it is the public file, unchanged, and nothing of
  the operator's.

## 10. Decision log

| When | Decision | Why |
|---|---|---|
| 2026-12-15 | No new tag: v1.0.1 stays the release, the licence is a later commit on `main` | As Cyberpunk_building did; the released files do not change |
| 2026-12-15 | The stir-fry recording's ID3 address published as is | Section 9 |

## 12. Outcomes and retrospective
