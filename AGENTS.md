# AGENTS.md: how to work on Cyberpunk Market

Cyberpunk Market is a rainy night food market in an alley a block long between two tall
buildings, generated in Blender 5.2 by the Python package in `src/cpm/`: food stalls with
cooks, electronics parts merchants, a crowd, neon, holograms, fog and rain, pixel textures on
low-poly forms. It ships as a `.blend`, 4K stills and a showcase film with a sound bed. The
design lives in `architecture.md` and is not repeated here: read §1 (what is promised), §3
(the module map and its rules) and §4 (the contracts) before a first change, and the row of
§8 for your task.

Evidence tags: `[O]` observed in this build on this machine; `[N]` observed in the
neighbouring build `Cyberpunk_building` (Blender 5.2.2, Cycles, this machine) and not yet
re-run here; `[W]` from a source listed at the end; `[I]` inferred, not tested; `[M]` from
memory.

## 1. Start here

### Commands

Blender is not on `PATH`. Its path is in `stack.json`; the Node scripts find it there. From
the Bash tool, `B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"`.

Working now:

```
node scripts/plans-check.mjs --unowned         # every plan parses; every file has one owner
"$B" --version                                  # Blender 5.2.2 LTS  [O]
"$B" -b --factory-startup --python-exit-code 1 -P <script.py> -- <args>   # a script headless  [O]
ffmpeg -version ; ffprobe -version              # 9.0.2  [O]
```

Built by T00; each run by the orchestrator on 2026-12-14 after T00 `[O]`:

```
node scripts/gate.mjs                    # the gate (architecture.md §6); fails while a module is missing
node scripts/gate.mjs --allow-missing    # passes with missing modules, listed as qualifications (11.1 s with none present)
node scripts/check-task.mjs T02          # per-task check: compile, the module's tests, a build of core + the module,
                                         #   the checks that need only it, a preview .tmp/T02/check.png (look at it)
node scripts/build.mjs [--only food] [--skip x] [--out build/x.blend]   # headless build -> build/cyberpunk_market.blend
node scripts/harness.mjs --only food --view food --out .tmp/T02/food.png [--res 960x540] [--samples 32]
        [--atmos] [--frame N] [--cam "x,y,z;tx,ty,tz;lens"] [--massing] [--ghosts] [--save x.blend]
                                         # one module on the neutral stage; --massing draws the layout's boxes where
                                         #   siblings' parts go, --ghosts grey building masses; --view top: the plan diagram
node scripts/harness.mjs --only none --view top --out .tmp/x.png   # the whole layout as a diagram (4.5 s)
node scripts/test.mjs --module core      # in-Blender unit tests (69 pass for core, about 2 s); --module <m> for yours
node scripts/gcg-evidence.mjs status     # the evidence harness (orchestrator only)
cd src; python -c "from cpm.core import layout; layout.describe()"   # the market as a table (any Python)
```

`--view` names (`core.layout.MODULE_VIEWS`): `atmos`, `buildings`, `ends`, `alley`, `food`,
`parts`, `signs`, `people`, `test_wall`, `top`, and every still's name (`layout.STILLS`).

T09 and T10 create the stills tools (`tools/`) and the film's driver (`showcase/showcase.mjs
render | audio | assemble | check`); their plans give the arguments.

### Who edits this file

The orchestrator. An agent that learns something the next agent needs writes it under
Surprises in its plan and says so in its report; the orchestrator carries it here.

### Source of truth, highest first

1. The operator's instruction in the session.
2. `architecture.md` for the design; the contract files in `src/cpm/core/` for interfaces.
   If the two disagree, stop and report it.
3. Blender's own behaviour at 5.2.2, read by running it (`bpy` introspection, a headless
   probe) over any snippet from memory or the web.
4. This file.
5. Your plan.

### Never

- Write a path your plan does not own (its frontmatter `owns`). Report a defect elsewhere.
- Write code for a task that has no plan.
- Change `src/cpm/core/**`, `scripts/**` or `stack.json` from any task but T00 (after T00,
  only by a contract change request).
- Run a git command that writes (`add`, `commit`, `stash`, `reset`, `restore`, `checkout`,
  `clean`). The orchestrator commits.
- Drive the operator's live Blender (the Blender MCP). This build runs Blender headless only.
- Download a 3D model, texture or image, use an asset library or a paid generator (the MCP's
  `generate_*`, `search_assets`, `import_asset`), or load an image file from outside the
  repository. The only downloaded files in the build are the sound recordings in
  `showcase/audio/`, each credited (T10).
- Use a real brand, logo, trademark or recognisable person. Every name and advertisement is
  invented.
- Write a Python driver that is not a simple expression (it needs the user to allow scripts).
- Leave a Blender, ffmpeg or Node process running.
- Write this machine's name, the account name or a home-folder path into a tracked file (use
  paths relative to the repository). If a check must look for one, describe it in words and
  report the file and line of a hit, never the text.

### This machine

- Windows 10, PowerShell 5.1 and Git Bash. In the Bash tool use forward slashes; heredocs
  mangle backslashes and quotes here, so write scripts with the Write tool, then run them.
- `core.autocrlf=true` machine-wide; `.gitattributes` pins LF and marks `.blend`, pictures,
  video and sound binary.
- Python's `open(p, "w")` writes CRLF here: pass `newline="\n"` `[N]`.
- GPU: one RTX 4070 SUPER, 12 GB. Cycles uses CUDA; OptiX fails to compile on this driver
  `[N]`. Cycles prints `WARNING HIPEW initialization failed` at start: harmless `[O]`.
- Other sessions and sibling tasks may run Blender on the GPU at the same time; a render's
  time is evidence only on an idle machine.
- Scratch goes in `.tmp/<task id>/` (ignored). Build output in `build/`, renders in
  `renders/` (ignored).

## 2. How this run is governed

This build is run autonomously by an orchestrator under the `go-claude-go` skill. The rows
under "What is agreed" in `architecture.md` (§7) change only with the operator's approval.
An agent that finds one of them has to change records the evidence in its plan, sets the
plan `blocked`, and reports to the orchestrator first thing; it does not decide it.
Everything else (how a part is built, numbers in §5, approaches) is decided by the agent and
logged in its plan's Decision log. The run's record is `docs/RUN_LOG.md`, written only by
the orchestrator.

## 3. Blender 5.2 as observed here

### Running

- Headless: `blender -b --factory-startup --python-exit-code 1 -P script.py -- args`.
  Arguments after `--` are the script's (`sys.argv[sys.argv.index("--") + 1:]`) `[O]`. A
  Python error fails the process only with `--python-exit-code 1` `[N]`.
- Device: `bpy.context.preferences.addons["cycles"].preferences.compute_device_type =
  "CUDA"`, `get_devices()`, set `use` on the CUDA devices, `scene.cycles.device = "GPU"`.
  Preferences are not stored in the `.blend`: set them in every headless run `[O]`.
  `core.render.configure` does it.
- Render engine identifiers are `CYCLES`, `BLENDER_EEVEE`, `BLENDER_WORKBENCH`; there is no
  `BLENDER_EEVEE_NEXT`. The enum read from `bl_rna` under-reports; assign inside
  `try/except TypeError` `[N]`.
- Speed: the prototype market (84 objects, 37,098 faces, 63 point lights, 320 neon bars,
  30,000 rain quads, one haze volume over the alley) rendered in 10.2 s at 1920x1080 with
  32 samples and in 91 s at 3840x2160 with 128 `[O]`.

### Stale advice

| Advice you may remember | Reality at Blender 5.2.2 |
|---|---|
| `action.fcurves` | Gone: `'Action' object has no attribute 'fcurves'`. Use `act.layers[0].strips[0].channelbag(id.animation_data.action_slot).fcurves`; `core.anim` wraps it `[N]` |
| `scene.use_nodes = True` and `scene.node_tree` for the compositor | Deprecated (removal in 6.0). Make a `CompositorNodeTree` node group, set `scene.compositing_node_group` to it, give it an `Image` output socket and end in a `NodeGroupOutput` `[N]` |
| `glare.glare_type = "BLOOM"` | The Glare node's options are input sockets: `glare.inputs["Type"].default_value = "Bloom"`, and `Threshold`, `Strength`, `Size`, `Quality` likewise `[N]` |
| `material.use_nodes = True` | Deprecated (removal in 6.0); a new material already has a node tree with a Principled BSDF `[O]` |
| Find a node by its name (`nodes["Principled BSDF"]`) | Names are localised: find by type, `next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")` |
| Random Value node `outputs[1]` for a float | One output, named `Value`; index it by name `[N]` |
| Principled BSDF `Transmission`, `Emission` | `Transmission Weight`, `Emission Color`, `Emission Strength` `[O]` |
| `BLENDER_EEVEE_NEXT` | `BLENDER_EEVEE` `[N]` |
| `CollectionObject.object` | No such attribute `[N]` |

### The frozen contract's conventions (T00) `[O: T00]`

- Headings are degrees counter-clockwise from +X: 0 faces the club, 90 north, 180 the street,
  -90 south (not the neighbour's convention). `layout.yaw(heading, model_front)` turns a
  model; a figure built facing -Y uses `model_front=-90`.
- Stall slot boxes (`layout.Stall`): `back` (0 to 0.45 m from the face), `work` (0.45 to 1.3,
  where the cook or merchant stands), `counter` (1.3 to 2.0 at the aisle, top at 0.95 m),
  `awning`, `awning_edge`. Cooktops sit on the counter's middle line. Stools stand 0.4 m into
  the aisle. `layout.obstacles()` and `walkable()` say what floor is free.
- Tags (`core.scene.TAGS`, each docstring names the check that reads it): a stall's bodies
  carry `cpm_stall=<slot name>` (for example `s01_wok`), not its kind; cooktops
  `cpm_cooktop=<COOKTOPS name>`; stools `cpm_seat=<SEATS name>`; bins `cpm_bin=<slot>`; parts
  `cpm_part=<kind>` (only objects' origins or an instancer's instances count: parts joined into
  one mesh are not counted); a person's root object carries `cpm_person=<anchor>`, `cpm_role`
  and `cpm_group`, at the anchor's floor point even when seated (`Anchor.seat_height`); steam is
  one object per cooktop, `cpm_steam=<cooktop>`; neon `cpm_neon` with `cpm_slot=<slot>`;
  holograms `cpm_hologram` with `cpm_slot`; the club `cpm_club=front|entrance|sign`; the road
  `cpm_road`; vehicles `cpm_vehicle=<lane>`; props `cpm_prop=<kind>`; lights
  `cpm_module_light=<what they light>`.
- The market's sign over the mouth and the club's sign are `SIGN_SLOTS` (`market_sign`,
  `club_sign`) filled by `ends`; the other 54 sign slots are `signs`'.
- Under AgX, brighter neon lowers the share of bright saturated pixels: neon at strength 30
  flooded the walls (median luminance 0.216); 1.5 with full hologram sprites passed
  `dark-with-accents` (share 1.5%, median 0.027). Keep sign emission about 1.5 to 3 and get the
  glow from bloom (toy scene, T00 Surprises).
- `materials.steam` makes a moving card snapped to texels (`texels=0` for a smooth one);
  `materials.screen` an opaque animated sprite screen.
- Thresholds of the scene checks are in `plans/T00-foundation.md`, Decision log D9.

### Observed in wave 1 (2026-12-14)

- Emission under AgX turns pastel above about 2: flames hold their colour at 1.6 (orange) and
  2.0 (blue) `[O: T02]`; a lit box face in the full neon colour reads pastel unless its
  brightest channel is scaled to about 0.62; violet `#9b3cff` reads lavender at 1.8 to 2.0,
  `#7a22ff` stays violet `[O: T06]`.
- Building faces are nearly black under the atmosphere except where lit: lights of 25 to 45 W
  0.3 m off the wall make the structure read; 2.5 W does nothing visible `[O: T01]`.
- Point lights show as white discs in panes made of Transparent mixed with Glossy: set
  `visible_glossy = False` on those lights (as well as `visible_transmission` behind
  Principled glass) `[O: T01]`.
- A test that reads `world_bounds` right after building must call
  `bpy.context.view_layer.update()` first, or `matrix_world` is identity `[O: T01]`.
- The Fresnel node's output is `Factor`; `ShaderNodeBsdfGlossy` still exists `[O: T01]`.
- Geometry Nodes instancing from a render-hidden source mesh renders, and the depsgraph lists
  each instance with the instancer as parent, which is what `parts-stalls` counts `[O: T03]`.
- Shared meshes with per-object materials (`slot.link = "OBJECT"`) work at 5.2.2 `[O: T07]`.
- `cpm_group` is `none` for a person in no group (`core.scene.tag` refuses an empty string):
  a count of groups skips `none` and `queue` `[O: T07]`.
- Tiles with black grout at a 4-texel pitch read as a QR code at a close still's distance;
  grout a shade darker than the glaze reads as tiles `[O: T02]`.
- A sprite sheet's 2,048-texel width makes a scrolling hologram step like an LED ticker
  `[O: T06]`.
- To use `tests/checks/checks_r5.py`'s helpers from a module test, put `tests/checks` on the
  path and pop its registered checks first, or a second load raises "registered twice"
  `[O: T04]`. An exact periodic path: `ends.traffic.path_keys` `[O: T04]`.
- ffmpeg 9.0.2: `afir` with `dry=0` gives silence (an exact convolution needs
  `dry=1:wet=1:gtype=none:irnorm=-1`); `alimiter` needs `level=0` and `latency=1` or it
  auto-levels and delays `[O: T10]`.

### Observed by T09 and T10 (2026-12-14 and 15)

- The whole scene: 5,283 objects, about 236,000 faces, 682 packed images; builds in about
  13 s; the strict gate ran in about 123 s, and in about 157 s since the parts that read
  pictures were added (2026-12-15, the planted-fault gaps; measured with another Blender
  rendering, so an upper bound) `[O]`.
- A 1080p frame at 32 samples takes 12.9 to 15.8 s on a quiet GPU (mean 14.5 s over the ten
  cameras): about 9 h for the film's 2,160 frames; a 4K still at 128 samples 128 to 168 s
  `[O: T09]`. Times taken while another Blender renders are upper bounds only.
- The released `.blend` saved with `compress=True` is 14.1 MB (91.2 MB uncompressed).
  Blender writes a compressed file as many Zstandard frames (46 here), and a decompressor that
  stops after the first frame sees 67 KB of 91 MB: the `pre-push` hook's byte scan cannot see
  inside it. `tools/release-check.mjs` walks every frame and scans for the machine's name,
  the account name and home paths, reporting only the kind and offset `[O: T09]`.
- ffmpeg's `xfade=fade` gives the incoming shot weight k/24 on a dissolve's k-th frame;
  H.264 at 320x180 leaves a coding error of 0.010 to 0.013 (mostly rain); the film is encoded
  CRF 18 capped at 9 Mb/s `[O: T10]`.
- The film check's double-image measure (a median over 4x3 tiles) catches a clean double
  image, not every one: with rain and people moving, doubles read inside the real dissolves'
  range. Reading every dissolve frame by frame stays the check of record `[O: T10]`.

### Carried over from the neighbour's build (each `[N]` until seen here)

- A generated image whose pixels were never written does not pack: `pack()` does nothing,
  silently. Make images with `core.pixel.Canvas.to_image`; the runner packs every image at
  the end of a build.
- `Canvas.to_image(name)` replaces an image of the same name; a material made earlier keeps
  pointing at the removed image and renders pink. Make each material and its image once.
- The Mix node's sockets share names across data types (`A`, `B`, `Result` for float, vector
  and colour); by name you get the float one. Use identifiers (`A_Color`, `B_Color`,
  `Result_Color`, `Factor_Float`) through `core.materials.sock`.
- `Object.matrix_world` is stale until the depsgraph updates; `core.geom` computes the matrix
  itself for UVs.
- `obj.parent = p` from Python leaves `matrix_parent_inverse` at identity: the child's
  location and rotation are in the parent's frame.
- `src/` reads no file at all: the `rebuild-from-source` check fails on `open(`,
  `images.load` and the like anywhere in `src/`. Tools may read render output; scene code
  may not.
- The checks find things by tags (`core.scene.TAGS`, set with `core.scene.tag(obj, key,
  value)`). An untagged thing is invisible to the checks.
- `core.materials.is_emissive` reads a socket's current value, not its animation: a neon tube
  that starts dark is not counted.
- Hologram emission much above 2 turns pastel under AgX; about 1.8 keeps the colours. A
  uniform faint light cone reads as a solid glass box; a ray texture fixes it.
- `core.anim.wave` puts 8 keys in a cycle, so its `cycles` must divide 36.
- For a one-sided clear sheet (an umbrella, a tarp), Transparent mixed with Glossy reads
  better than Principled transmission.
- In Cycles 5.2.2 lights are hidden from camera rays but visible to rays through glass: a
  small point light renders as a white disc through a pane. Set `visible_transmission =
  False` on lights behind glass.
- `core.render.configure` resets `view_settings.look` to None; the whole grade lives in the
  compositor (`atmos`).
- `atmos` builds first, so no other module's objects exist when it runs: it places steam by
  the layout's points, never by looking for another module's objects.
- Rain within 0.6 m of the active camera is culled through the Active Camera node, which
  re-evaluates when `scene.camera` changes; each streak's opacity rises over 0.6-2.5 m and
  falls to 0.4 over 22-60 m, and the awnings' drips fade in over 1.6-4.0 m (T11: the white
  blades near the camera were drips, not rain); `transparent_max_bounces` at least 32
  (rain, steam cards and holograms stack transparent layers).
- A Bump node fed by a Closest-sampled height map shows nothing; world-space normals through
  a Normal Map node set to World space work.
- A seeded `random.Random` draw can clump; draw from a shuffled deck to keep a mix at its
  weights.
- A broad fill light lights the rain far more than the walls (a blue curtain). Cycles light
  linking to the module's own collection lights only that module. An area light the fog can
  see draws a lit box in the haze: set `visible_volume_scatter = False` on fills.
- A `.blend` saved from `--factory-startup` carried the user's Documents folder as the file
  browser's last folder; the build clears it before saving (the `pre-push` hook scans binary
  files too).
- Two builds of the same source are not byte-identical (the `.blend` hashes differ).
- A film camera behind a wall sees past it with its clip start; a camera that tilts needs
  the clip start set from wall samples dense in height (every 0.2 m), or a wedge of wall
  shows at the frame's edge.
- In the neighbour's film a dissolve between two framings of one subject from moving
  cameras showed a double image that passed every automated check; it was seen by eye and
  measured after. Read a dissolve frame by frame.

### Animation

- Every animation is periodic over `core.anim.LOOP_FRAMES` (288 frames at 24 fps). Use
  keyframes with a Cycles F-modifier, or Geometry Nodes with the Scene Time node. A keyframed
  node socket (`socket.keyframe_insert("default_value", frame=f)`) animates a material `[N]`.
- The Cycles F-modifier repeats with a period of last key minus first key: a cycle needs a
  closing key at frame 289 equal to frame 1. Every `core.anim` writer adds it; hand-written
  keyframes must too `[N]`.
- Drivers only as simple expressions (`driver.is_simple_expression` is `True`) `[N]`.
- With `scene.cycles.use_animated_seed = False` the noise pattern is the same on every frame
  `[N]`.
- The film's timeline runs past frame 288; periodic animation carries on through it.

### What the checks read since the planted-fault pass (2026-12-15)

- A scene case that promises something is *seen* renders one still camera at 480x270 with the
  thing hidden from render and compares the mean luma with the normal picture
  (`tests/checks/cpm_checks.py` `seen_part`): the club sign (club camera), steam (grill_smoke),
  parts (parts_bins), holograms (holograms), rain (hero). Mean luma, not mean absolute
  difference: hiding a transparent thing reshuffles the samples behind it, and the absolute
  difference keeps half the contribution even when the thing is invisible `[O: gaps]`.
- Margins on 8f130ba: parts 2.0x its threshold, steam 2.6x, rain 2.7x, club sign and
  holograms 3.0x. Lightening the rain to under about 37% of its 8f130ba contribution fails
  `rain-and-fog`; a change that lowers one on purpose resets its threshold with a decision
  note in T00's plan, never by itself.
- `pixel-textures` holds each module's median share of equal adjacent texels to at least 0.6
  of its own figure at 8f130ba (people 0.062 and alley 0.144 are dithered by design, so no
  single floor works). A module that redraws its textures on purpose updates its figure in
  `checks_r6.py` with a note.
- `low-poly` refuses custom split normals, Weighted Normal, Normal Edit, Subdivision and
  Multires modifiers, and a node group with Set Shade Smooth on or Smooth by Angle, in every
  module.
- `release-stills` holds each still to its own camera's render from the released file
  (nearest, and mean luma within 8%) and refuses a render stamp or a path in its header.
  `core.render.configure` turns every `use_stamp*` setting off: Blender's defaults write the
  .blend's path, the date and the render time into every PNG and JPEG `[O]`. Cycles' own
  statistics (`Blender:cycles.*`) are still written; they hold no path.
- `release-film` judges dissolves by frame offset (offset 0 best among -3 to +3), with no
  tolerance taken from the film under test; `release-sound` checks cooking by shot from the
  stems, without the mix's level model.
- `check-task` prints each case's qualifications (a part not run in a one-module build).
- After review round 1 (2026-12-15): `render --skip-existing` refuses a folder whose render record
  differs in size, samples, the `.blend` (path, size, time) or the timeline's hash, and folders
  rendered before that change are refused; `assemble` holds a missing frame only where the record
  says `--every`, and `release-film` without `--preview` fails on any held frame. `release-file`
  reads the saved resolution before it renders. The film ends at frame 1944
  (`9 * (FILM_SHOT - FILM_DISSOLVE) + FILM_CLOSE`); `core.anim.FILM_FRAMES` (2160) is the count of
  rendered clip frames, not the film's last frame.
- Each wok is its own object (`food.<cooktop>_wok`, `cpm_prop=wok`), tossed 18 times a loop; its
  cook's hand holds the left grip. Both modules take the phase from the cooktop's name with
  `toss_phase(name) = zlib.crc32(name) / 2**32`, pinned by a test in each, so neither reads the
  other's objects.
- v1.0.1 (2026-12-15, after the operator listened): a layer levelled by LUFS can be heard as
  nothing. The club, all below 250 Hz, sat 4 LU over the rain at its door and no beat was heard.
  The club now plays its recording's kick-forward opening under the club-end shots (it wraps
  every 158 beats at film 49.0 s), with harmonics from a soft clip and a 300 Hz wall, and the
  rain and murmur dip under it (`under-club`). `release-sound`'s `club-beat` reads the beat as
  heard; measure any change to the club, rain or murmur with it. The film re-assembles from
  `renders/film` in about 35 s, so a sound change needs no render.
- After T11 (2026-12-15) the hero stands at the mouth at eye level, 17 mm, and two of its
  margins are thin: `dark-with-accents` median 0.110 against 0.12 (a 24 mm framing measured
  0.123), and the rain seen from the hero 0.0033 against 0.0028. Measure any change to lights,
  haze or rain against the hero before committing it.

### The pixel look

- Every image texture node uses `interpolation = "Closest"`. Images are made by
  `core.pixel.Canvas.to_image`, which packs them.
- numpy row 0 is the top of a canvas; Blender's `image.pixels` starts at the bottom row: flip
  before `foreach_set` (the kit does).
- Flat shading everywhere; no Subdivision or Multiresolution modifier.

## 4. Plan files

### When a plan is required

- Every task in `architecture.md` §8 has a plan, written before its first line of code.
- After that, any change that spans several files, has more than one reasonable approach, or
  touches a contract, ownership or the gate gets a plan (a new one or a revision).
- Skip it only for a small fix inside a module you own that an existing check proves; note
  the fix under Progress in that module's plan.

### Where plans live

`plans/T##-slug.md`; `plans/README.md` is the index and holds RUN's `owns` list. Plans are
never moved, renamed or deleted.

### What a plan contains

A plan is self-contained (an agent with only the plan, this file, `architecture.md` and the
contracts can do the task) and living (kept current as the work goes). Frontmatter:

```yaml
---
id: T02-food
title: The food stalls
status: ready        # draft | ready | in-progress | blocked | done | abandoned
depends_on: [T00]
owns: [plans/T02-food.md, src/cpm/food/**, tests/food/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**]
updated: 2026-12-14
---
```

Headings, in order: Purpose; Context and orientation; Scope; Interfaces; Plan of work
(milestones `M1`...); Validation and acceptance (ending with human checks); Idempotence and
recovery; Progress (dated checkboxes, and the count of failed repairs to any behaviour);
Surprises and discoveries; Decision log; Contract change requests; Outcomes and
retrospective. A short task leaves out headings it has nothing to say under.

### Status

| Status | Meaning |
|---|---|
| `draft` | Being written. No code yet |
| `ready` | Checked by the orchestrator against `architecture.md` and the contracts. May be executed |
| `in-progress` | Being executed. A `done` plan returns here if a defect is found in its paths |
| `blocked` | Waiting on a contract change, a dependency, or a decision that is the operator's. The reason is in Progress |
| `done` | Acceptance has run, evidence is in the plan, Outcomes is written |
| `abandoned` | Stopped on purpose, with the reason in Outcomes |

Status lives only in the plan's frontmatter. Bump `updated` with every change.

### Keeping a plan alive

Update Progress at every stop. Log surprises and decisions when they happen. If the plan and
the disk disagree, the disk wins and the plan is corrected. Once `ready`, run it through;
stop and report only for: a contract change you cannot work without; a change to what is
agreed; two failed repairs to the same behaviour (do not try a third of the same kind); or
the time your brief gave you running out.

### Deviations

- **Small course change:** amend the plan and add a Decision log entry.
- **Contract change needed:** do not work round it. File it under "Contract change requests"
  with the exact additive diff, set `blocked` if you cannot go on, and tell the
  orchestrator. T00's owner makes the edit.
- **A change to what is agreed:** do not decide it. Record the evidence, set `blocked`,
  report.
- **Defect in another task's paths:** do not edit it. Record it with evidence and report.
- **Acceptance:** never loosen a threshold to get a pass without a Decision log entry. A
  check is never relaxed to make the gate pass.

### Parallel tasks

1. Disjoint `owns` lists (`node scripts/plans-check.mjs` fails otherwise).
2. Shared files have one owner: T00 owns `core`, `scripts`, `stack.json`, the test runner
   and the scene checks; the orchestrator owns RUN's files.
3. Contracts freeze before parallel work starts.
4. One executor per plan.
5. Headless Blender processes are each task's own; scratch goes in `.tmp/<task id>/`.
6. Use the per-task check while siblings run; the whole gate is the orchestrator's.
7. No git command that writes.

### On completion

Run the acceptance list and paste short evidence into the plan; write Outcomes, including
what was not verified; set `status: done`; bump `updated`. Do not extend scope quietly.

## 5. Definition of done

Before a task is reported done, each from a run the agent made itself:

- The plan's acceptance list passes, with the evidence in the plan.
- `node scripts/check-task.mjs <id>` exits 0.
- The agent looked at its part in a harness render (a PNG it opened and viewed) and wrote
  down what it saw, at a wide and a close view. For sound, the agent measured it and wrote
  down the figures (nobody here can listen).
- The report lists what ran and the result, what was looked at and seen, and what was not
  verified.

Never claim a check you did not run. A check proves only what it tested.

## 6. Git

- Branch `main`, direct commits. Subjects open with the plan's id (`T02: ` or `T02 M2: `) or
  `RUN: `; ASCII only, at most 72 characters; no AI attribution (the hook refuses it).
- The orchestrator commits, by path, each finished unit; agents never write to git.
- The remote is `highsierralabs/Cyberpunk_market`, public under the MIT licence since
  2026-12-15 (`plans/T13-public-release.md`): a push publishes. Commit and push only when the
  operator asks. The `pre-push` hook (kit
  1.1) scans every tracked file, binary ones as bytes, for home paths, machine names and
  credentials.
- Hooks: `git config core.hooksPath .githooks` in a fresh clone.
- Not tracked: `.tmp/`, `build/`, `out/`, `renders/`, `*.blend1`, `.gcg/runs/`,
  `.gcg/assessments/`.
- The rest: `docs/GOVERNANCE.md`.

## 7. Sources

Read for this build, 2026-12-14:

- Blender 5.2.2's own behaviour, by the prototype `.tmp/proto/proto_alley.py` (render times
  above) and a version probe (Python 3.13.13, numpy 2.3.4).

Carried over: `Cyberpunk_building/AGENTS.md` (2026-12-14), its `architecture.md` and its
`plans/T11-showcase.md` (the showcase film's method and its lessons).
