---
id: T03-parts
title: The electronics parts merchants
status: ready
depends_on: [T00]
owns: [plans/T03-parts.md, src/cpm/parts/**, tests/parts/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**]
updated: 2026-12-14
---

# T03: The electronics parts merchants

## 1. Purpose

The salvage half of the market: merchants selling spare parts for electronics and
computers. Tables and stepped shelves under awnings and tarps, covered in bins and trays
heaped with parts: chips, circuit boards, cables in coils, hard drives, fans, keyboards,
connectors, tubes of components, each a tiny low-poly piece with a pixel texture; stacked
old monitors and small screens showing animated static, boot text and test patterns; a
repair bench with a magnifier lamp, a soldering iron and an opened machine; price tags in
the kit's font; a merchant's stool. Each parts stall type differs from the others.

## 2. Context and orientation

The layout's `STALL_SLOTS` with `kind == "parts"` give each stall's place and type. Bins
are the commitment (R3): many small containers, each holding many part props, made cheap
by instancing (one mesh per part kind, many instances). A merchant stands or sits at each
(T07).

## 3. Scope

Owned: `src/cpm/parts/**`, `tests/parts/**`. Not: people, signs, alley clutter.

## 4. Interfaces

Consumes `core.layout`: `stalls_of("parts")` (17 stalls; sub-kinds `chips`, `boards`,
`cables`, `screens`, `repair`, `drives`), each `Stall`'s boxes (`back`, `work`, `counter`,
`awning`, `awning_edge`); keep each stall's `work` box clear for the merchant (T07). The kit
(`materials.screen` for the monitors).

Provides objects in `CPM_parts`: each stall's bodies tagged `cpm_stall=<slot name>`; at least
2 bins or trays a stall tagged `cpm_bin=<slot name>`, each holding at least 6 parts; parts as
objects tagged `cpm_part=<kind>` (counted by origin) or as instancers tagged `cpm_part=<kind>`
and `cpm_instancer` (counted by instance; exempt from face budgets). Parts joined into one mesh
are not counted. Screens `cpm_screen`; lamps `cpm_module_light=stall`; shelves, crates, spools
`cpm_prop=<kind>`. Read by `parts-stalls`.

## 5. Plan of work

M1, the part kinds as tiny meshes with pixel textures, and one bin full of them, looked at
close. M2, the stall types (bins, shelves, screens, repair bench), all parts slots filled.
M3, the screens animated and the lamps tuned under `--atmos`.

## 6. Validation and acceptance

`node scripts/check-task.mjs T03` exits 0; `parts-stalls` passes on core plus `parts`;
harness pictures close on bins and wide over the parts zone, looked at. Human check: a bin
reads as a heap of electronic parts from the `parts_bins` still's distance.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the wave starts.

Failed repairs to any behaviour: 0.
