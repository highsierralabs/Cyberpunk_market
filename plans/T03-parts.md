---
id: T03-parts
title: The electronics parts merchants
status: done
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

The module (`src/cpm/parts/`):

- `__init__.py`: `build(ctx)`. Makes the kinds, the screens and the shared materials, builds
  each of the 17 stalls, then the instancers. Prints `[parts] N stalls, N bins, N parts in N
  instancers`.
- `kinds.py`: 16 part kinds (`KINDS`: chip, qfp, cpu, cap, ram, board, gpu, coil, plug, drive,
  fan, keyboard, psu, lcd, ictube, handheld), each a box, prism or ring of 6 to 32 faces with
  a small pixel atlas. Each kind has one source object `parts.src.<kind>` (hidden from render,
  untagged, parked at z -5) and one Geometry Nodes group `parts.scatter.<kind>`: Instance on
  Points of Object Info (As Instance, Original space), rotated by the point attribute `rot`
  (Euler XYZ) and scaled by `scl`. `Scatter` gathers points per (stall, kind); `finish` makes
  one vertex-only instancer `parts.<stall>.heap.<kind>` per pair, tagged `cpm_part=<kind>` and
  `cpm_instancer`, with its origin at the stall's (cx, d 1.0, z 0). Fillers: `fill_heap`
  (random yaw, mostly flat, 18% steep, on the mound), `fill_grid` (rows in a tray),
  `fill_file` (on edge in rows, like records). Materials vary per instance through Object
  Info: a brightness jitter from a white noise of the instance's location, a tint from a
  constant colour ramp of Random (cables, capacitors, keyboards, handhelds, crates), or a
  hue turn (boards: green, blue, red, purple, black, olive).
- `mesh.py`: `Frame` (a stall's x, d, z frame: d is the distance from the building face;
  `rz` turns a model with its front on local +Y to the aisle); atlas UVs (each face projected
  along its main axis into a named region; per-face overrides for tags); open bins, the heap
  mound, rings, CRT bodies.
- `tex.py`: every texture, drawn by numpy through `core.pixel` (atlases 16 to 72 texels,
  furniture 32 or 64, the tag atlas 64 x 64, placards 64 x 32).
- `screens.py`: 11 animated pictures as sprite sheets of 48 x 36 frames (static, green and
  amber boot text, colour bars, an oscilloscope trace, a hex dump, an invented SALE advert,
  a disk scan, NO SIGNAL, a synthwave grid, a camera view), each with 3 materials started at
  different frames (`materials.screen`, strength 1.6); `monitor` builds a CRT (front box,
  tapered back, screen face with UVs 0..1) or a flat panel on a foot, tagged `cpm_screen`.
- `stalls.py`: `Mats` (the shared materials) and `StallBuilder`: the awning (a sagging tarp in
  one of five colours, or corrugated sheet) from the wall to the awning edge on two poles and
  a front bar; the table in the counter band (d 1.3 to 2.0, top at 0.95) with a cloth skirt
  and a 0.14 m riser along its back half; a steel rack in the back band (d 0.03 to 0.43);
  lamps; a cardboard placard on the table front; stray cables over the bar; and the six
  dressings (below).

The six stall types: chips (trays of DIP chips, CPUs and flat chips in rows, crates heaped
with chips and capacitors, a box of component tubes, drawer cabinets, monitors with hex dumps
and adverts on the rack, cool and cyan tubes); boards (boards filed on edge, heaps of boards,
RAM and display modules, trays of RAM, crates of graphics cards, boards hung on a pegboard,
green and cool tubes); cables (crates of coils and plugs, a tray of plugs, coils hung on a
hook rail, cable loops over the bar, cable drums under the table, warm bulbs); screens (a
wall of up to five rows of monitors on a pallet in the back band, monitors along the riser,
crates of keyboards and of handhelds and display modules, violet tubes); repair (a green mat
bench, parts trays, an opened machine with RAM standing in it, an oscilloscope, a small
monitor, a soldering station and iron, a magnifier lamp with a glowing ring and a spot light,
a pegboard of tools, drawers, crates of machines waiting, the merchant's stool, warm bulbs);
drives (drives filed in crates and boxes, heaps of drives and fans, stacks of power supplies
and drives on the rack, a monitor with a disk scan, a crate of keyboards, cool tubes).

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

As built: stall bodies are the table top, skirt, riser, rack, awning, poles, bar and the
screens stalls' pallet. Bins carry `cpm_bin=<slot>` and `cpm_prop=bin`. Other props:
`shelf`, `tarp`, `awning`, `lamp`, `sign` (placard), `cable`, `spool`, `drawers`,
`pegboard`, `pallet`, `machine`, `solder_station`, `stool`. Lights: area lights under the
tubes, point lights in the bulbs, one spot under each magnifier, all `cpm_module_light=stall`.
The awning's front edge is at `awning_edge` (d 2.35, z `awning_z`), where `atmos` hangs drips.
The repair merchants' stools stand at their anchors (`anchors_supported_by("parts")`), seat
top at `seat_height` 0.6.

## 5. Plan of work

M1, the part kinds as tiny meshes with pixel textures, and one bin full of them, looked at
close. M2, the stall types (bins, shelves, screens, repair bench), all parts slots filled.
M3, the screens animated and the lamps tuned under `--atmos`.

## 6. Validation and acceptance

`node scripts/check-task.mjs T03` exits 0; `parts-stalls` passes on core plus `parts`;
harness pictures close on bins and wide over the parts zone, looked at. Human check: a bin
reads as a heap of electronic parts from the `parts_bins` still's distance.

Unit tests (`tests/parts/test_parts.py`, `node scripts/test.mjs --module parts`):

- textures within 256 a side; every screen sheet's frames x hold divides the 288-frame loop
  and fits the sheet target; at least 12 kinds;
- after a build: every object in `CPM_parts` alone and named `parts.`, every material, image
  and node group prefixed; instance points counted from the depsgraph equal the gathered
  parts; every parts stall has a body inside its footprint and at least 2 bins holding at
  least 6 parts by the check's own rule; no part instance and no mesh of the module (but the
  repair stools) inside any stall's `work` box (shrunk by 1 cm);
- no smooth face, no subdivision, at most 3,000 faces a mesh, instancers faceless; every
  image node Closest and every image within its target; at least 60 screens, each emissive,
  each screen material's frame index changing and periodic over the loop; at least 17
  lights, all tagged; a stool under each `support == "parts"` anchor; the source objects
  hidden from render and untagged.

Evidence (2026-12-14, the last runs, after the last code change):

```
node scripts/test.mjs --module parts
[test] PASS parts.test_parts.test_textures_small_and_sheets_divide_the_loop (0.17 s)
[test] PASS parts.test_parts.test_build_bins_hold_parts_and_work_boxes_stay_clear (4.62 s)
[test] PASS parts.test_parts.test_build_low_poly_pixels_screens_lights (2.26 s)
[test] 3 passed, 0 failed, 0 skipped in 8.1 s

node scripts/check-task.mjs T03
[check-task] py-compile       PASS   2.5 s  7 files, 0 errors
[check-task] unit-tests       PASS  11.1 s  3 passed, 0 failed, 0 skipped
[check-task] build            PASS   5.3 s  1064 objects, 1 modules present, 0 not present, 8 skipped, 2.3 s
[check-task] scene-checks     PASS   5.3 s  5 cases: 5 pass, 0 fail, 0 skip
[check-task]   PASS file-reopens             63 images packed, 0 drivers all simple, no external path
[check-task]   PASS rebuild-from-source      built from factory settings by the build; 1064 objects in their modules' collections; source clean
[check-task]   PASS parts-stalls             17 parts stalls, 305 bins full of parts, 40947 parts, 159 screens
[check-task]   PASS pixel-textures           85 image nodes Closest, 63 images within size
[check-task]   PASS low-poly                 1035 meshes flat, 18027 faces in all
[check-task] preview          PASS   6.4 s  .tmp/T03/check.png (view parts) - open it and look
[check-task] T03 PASS in 30.6 s
```

Looked at (harness PNGs in `.tmp/T03/`, all opened and viewed):

- `check.png` (view `parts`, 480x270): the boards stall s10: the rack of crates heaped with
  boards and graphics cards, the pegboard of hung boards, the table's two rows of bins, the
  placard, two tubes lit, a stray cable loop over the bar.
- `final_parts_bins_1080.png` (the `parts_bins` still's pose, 1920x1080, 32 samples, with
  `atmos`): s13_chips. Crates heaped above their rims with chips and capacitors in blue,
  yellow, green and black, pink trays of chips and CPUs in rows, a box of component tubes
  sticking out, drawer cabinets and crates on the rack, two monitors with amber hex dumps,
  price tags readable (`50`, `20`, `1/3`, `OK`, `5CR`), the `CHIPS 1CR` placard, rain
  streaks at the right. **Human check: each bin reads as a heap of electronic parts at
  this distance (yes, by my eye; the orchestrator's inspection is the record).**
- `v4_screens_atmos.png` (the `screens` still's pose, 960x540, with `atmos`): n14_screens,
  a wall of about 30 monitors showing NO SIGNAL, colour bars, scope traces, synthwave grids,
  boot text, SCAN and SALE, under two violet tubes, in rain; the neighbouring boards and
  drives stalls dark at the sides.
- `v4_wide_atmos.png` (from x 39 at 2.3 m toward x 52, 22 mm, with `atmos`): both sides of
  the parts zone as lit pockets in a dark wet alley, tarps and tubes, steam from `atmos`
  (its own) at the right.
- `v3_crate_zoom.png`, `v4_boards_shelf.png` (close on the boards rack): board heaps with
  green, purple, red and black boards with traces; graphics cards with fans and red hubs.
- `screens_f1.png` and `screens_f50.png` (screens pose, frames 1 and 50): 788 of 25,800
  pixels of the monitor wall change by more than 0.1 (mean change 0.0097 there, 0.0022 over
  the frame), so the screens animate in a render, not only in their F-curves.

## 7. Idempotence and recovery

The module reads no file and makes everything on each build; a rebuild from an empty scene
gives the same scene (seeded from the stall names: `ctx.child_rng`, and numpy generators
from a CRC of the name). Scratch is `.tmp/T03/` (probes `probe_gn.py`, `probe_gpu.py`,
`probe_kind.py`, `dump_tex.py`, `diff.py`, patches and PNGs), safe to delete.

## 8. Progress

- [x] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the wave starts.
- [x] 2026-12-14 Executor started: read AGENTS.md, architecture.md, the layout, the kit and
  the `parts-stalls` check. Probe (`.tmp/T03/probe_gn.py`): a Geometry Nodes Instance on
  Points from an Object Info whose source object has `hide_render = True` renders the
  instances (the source itself does not), and `depsgraph.object_instances` lists 50 of 50
  instances with the instancer as `parent`, which is what `parts-stalls` counts `[O]`.
- [x] 2026-12-14 M1 and M2 together: kinds, textures, screens and the six stall types
  written; first harness render built 960 objects in 3.1 s and read as a stall at once.
- [x] 2026-12-14 Density pass after looking: rows of bins filled edge to edge, heaps fuller,
  pink trays so dark chips show, plywood calmer, file-mode crates lower than what they hold,
  stray cables on every stall.
- [x] 2026-12-14 Pale slabs in the boards stall's crates traced (probes, see Surprises) to
  1,278 graphics cards in one stall and a silver bracket glaring beside a near-black shroud;
  heaps now counted by footprint (3.5 layers, at most 420 a bin); bracket darkened. Before
  that, raising roughness and lowering specular changed nothing visible (kept: it does no
  harm). One wrong hypothesis, not a failed repair of the same kind twice.
- [x] 2026-12-14 M3: screens animate (render difference measured); lamps looked at under
  `--atmos` from both stills and wide; no change needed. Tests written and passing;
  `check-task T03` passes.

Failed repairs to any behaviour: 0 (the gloss change did not fix the pale slabs; the cause
was found by probe and fixed on the next change).

## 9. Surprises and discoveries

For the orchestrator (to carry to AGENTS.md if useful):

- **`--view` does not take still names** `[O]`. AGENTS.md says the views include "every
  still's name (`layout.STILLS`)", but `src/harness.py` accepts only `MODULE_VIEWS`, which
  holds only `hero`, `mouth` and `club` of the stills: `--view parts_bins` printed `unknown
  view 'parts_bins'` and exited 1. Workaround: `--cam "x,y,z;tx,ty,tz;lens"` with the still's
  pose (`parts_bins`: `"47.8,-0.6,1.65;46.3,-2.95,0.95;30"`; `screens`:
  `"55.9,-1.2,1.5;53.6,3.9,1.6;26"`). A defect in AGENTS.md or in the harness (T00/RUN), not
  fixed here.
- **Geometry Nodes instancing from a render-hidden source works** `[O]`: Object Info (As
  Instance, Original) of an object with `hide_render = True` renders its instances, and the
  depsgraph lists each instance with the instancer as parent (what `parts-stalls` counts).
  The source must still sit in the module's collection (`rebuild-from-source` wants every
  object in exactly one `CPM_` collection), so it is parked hidden at z -5.
- **Cycles' Object Info `Random` differs per Geometry Nodes instance** `[O]`: one source mesh
  gives coils, capacitors and boards in many colours through a constant colour ramp.
- **Counting a heap by area alone overfills with big parts** `[O]`: 3,400 parts a square
  metre put 1,278 graphics cards (0.22 m) in one stall; they rose far above the crates.
  Count by the recipe's mean footprint.
- **A near-black and a bright region in one small atlas** (a dark shroud beside a silver
  bracket) read as pale striped slabs in a heap lit from the front `[O]`: the dark tops went
  black and the bright ends caught the light. A probe with the parts flat under a sun showed
  them right, which pointed away from UVs. Keep the regions of one part within a moderate
  range of brightness.
- **`rebuild-from-source` matched a quoted `"socket"`** `[O]`: the first `check-task T03` run
  failed on `src/cpm/alley/overhead.py:48` (T05's), `mats.flat(ctx, "socket", ...)`, a
  material named socket, which the check's network pattern `["']socket["']` reads as a
  network import. The next run passed (the file had changed under T05). The pattern can
  catch a harmless name again; worth a note to modules (T00's check, T05's file; neither
  edited here).

## 10. Decision log

- **D1. Instancing:** one source mesh and one Geometry Nodes group per kind, one vertex-only
  instancer per (stall, kind) carrying `rot` and `scl`; no realised geometry. Thousands of
  parts cost 77 instancer objects and no faces in the budgets. Rejected: vertex instancing
  (no per-part rotation or scale) and collection instancing (a sub-collection would put
  objects outside `CPM_parts`).
- **D2. The heap:** each heaped bin's mesh carries a mound (a 6 x 4 grid, textured with a
  64 x 64 junk picture of part colours) under its parts, so gaps between parts read as more
  parts; parts sit on the mound's surface. Bins are axis-aligned to within 0.05 rad, so the
  check's axis-aligned bounds fit them.
- **D3. Counts:** a heap holds 3.5 layers by footprint, at most 420 (chips) and about 20 to
  60 for big parts; coils and some others are set by hand. Totals: 40,947 parts in 305 full
  bins plus loose parts (stacks on racks, hung boards and coils).
- **D4. Screens:** 11 pictures x 3 phases = 33 screen materials, strength 1.6 (under the
  kit's 2.0, after T00's note on AgX and saturation); monitors pick at random, so neighbours
  rarely play in step.
- **D5. Lamps:** area lights 0.7 x 0.1 m at 45 W under tubes (25 W violet in screens
  stalls), `visible_volume_scatter` off (AGENTS.md: area lights draw boxes in the haze);
  point lights 22 W in bulbs (14 W at the repair stalls); a 30 W spot under each magnifier.
  Kept after looking under `atmos`: the stalls are lit pockets, the alley stays dark.
- **D6. Monitors on the chips and drives stalls stand on the rack**, not on the riser, so
  the riser holds a full row of bins.
- **D7. Prices in an invented currency, `CR`**, and invented glyphs on labels; no real
  brand, name or logo anywhere (the CPU says `QX9`).
- **D8. Parts' Principled `Specular IOR Level` 0.3** and rougher plastics: kept, though it
  did not cause or fix the pale slabs (D-log honesty: it only softens glints).

## 11. Contract change requests

None.

## 12. Outcomes and retrospective

**Delivered:** `src/cpm/parts/` (six files) and `tests/parts/test_parts.py`. The parts module
builds alone in about 2.3 s: 17 stalls of six types, 1,064 objects with core (18,027 faces
outside the instancers), 63 packed images all Closest and within size, 306 bins of which 305
hold parts by the check's rule (at least 2 a stall), 40,947 instanced parts of 16 kinds in 77
instancers, 159 animated screens, lights tagged by stall, the repair merchants' stools.
`check-task T03` passes; `parts-stalls` passes.

**Not verified:**

- The look with the siblings present (buildings, signs, people, alley clutter, the final
  grade) and from the stills as T09 refines them; only the parts module with `atmos` (T08,
  still in progress) and the stage was seen.
- That T07's merchants fit the work boxes as left (the tests prove only that nothing of
  this module is in them).
- The hero still and the `dark-with-accents` share with these lamps and screens in the
  whole scene.
- 4K: the largest render looked at was 1920x1080 at 32 samples.
- Render time cost of 41,000 instances at the stills' 128 samples (a 1080p, 32-sample
  render of the parts_bins pose took 14.1 s with `atmos`, on a GPU shared with siblings).

**Retrospective:** the probes paid for themselves twice: the first proved the instancing
the check counts before any code depended on it, and the second turned a wrong guess (gloss)
into the real cause (count and contrast) in three short runs.
