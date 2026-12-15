# Cyberpunk Market: how it was built and checked

The [README](../README.md) shows what the market is and how to use it. This page holds the
detail behind it: the stack and the commands, what was checked and what was not, every known
limit, and what the build cost. The design is [architecture.md](../architecture.md); how to
work on the code is [AGENTS.md](../AGENTS.md); the work was split into the plans in
[plans/](../plans/README.md); the record of how the build was run, hour by hour, is
[RUN_LOG.md](RUN_LOG.md).

## How it was built

**What ships** is a Blender file, ten JPEG stills and an MP4 film with sound. The file needs
Blender 5.2 and its Cycles renderer, nothing else: it runs no Python when opened and carries
every texture packed inside it.

**What made it.** Of these, only Blender with Cycles is needed to use the release. Making
everything again from this repository needs Blender 5.2, ffmpeg and Node 24; none of them
ships, and no package is installed into any of them.

| Piece | Version (as each printed it here) | What it does |
|---|---|---|
| Blender | 5.2.2 LTS | Runs the scene scripts headless, renders the stills and the film's frames, and opens the file for the checks |
| Cycles | Blender's own, on the GPU through CUDA | Every render. OptiX failed to compile on this machine's driver in a neighbouring build, so CUDA is used |
| Python and numpy | 3.13.13 and 2.3.4, bundled with Blender | The scene code in `src/`, the in-Blender tests and checks, the film's render driver |
| ffmpeg and ffprobe | 9.0.2 | Cut, filter and mix the sound; encode the film; read the release files back for the checks |
| Node | v24.14.1 (`>=24.14.1 <25`, `stack.json`) | The gate, the per-task check, the plan check, the stills and release tools, the film's driver, the sound mix and the film's assembly; no npm package |
| git | 2.56.0 | Version control under the workspace's governance hooks |

Blender's path is read from `stack.json` (or the `BLENDER` environment variable); it need not
be on `PATH`. The commands, from the repository's root, with the times they took here:

```
node scripts/build.mjs                        # the scene from an empty file -> build/cyberpunk_market.blend (13 to 17 s)
node scripts/test.mjs --module core           # one module's in-Blender unit tests (core: 69, about 2 s)
node scripts/gate.mjs                         # the gate below (about 2.5 min)
node scripts/check-task.mjs T02               # one plan's check: its module's tests, a build, the checks it can run, a preview
node scripts/harness.mjs --only food --view wok --out .tmp/x.png   # one module on a neutral stage, for development
node tools/render-stills.mjs --shot wok --res 1920x1080 --samples 32   # one still, smaller (about 14 s of rendering)
node tools/release-build.mjs docs/release     # the compressed .blend and the ten 4K stills (about 27 min)
node tools/release-check.mjs docs/release     # release-file and release-stills, below (about 30 s)
node showcase/showcase.mjs render             # the film's 2,160 frames at 1920x1080, 32 samples -> renders/film (about 9 h)
node showcase/showcase.mjs render --preview   # the same at 960x540, 8 samples (82 min)
node showcase/showcase.mjs audio              # the five sound stems and the mix, from the render's timeline (7 to 12 s)
node showcase/showcase.mjs assemble --out docs/release/cyberpunk_market_showcase.mp4   # dissolves, fades, H.264, AAC
node showcase/showcase.mjs check docs/release/cyberpunk_market_showcase.mp4 --frames renders/film   # the film check, below
```

`release-build` builds the scene, saves it compressed into the release folder with the file
browser's remembered folder cleared, then renders the ten stills from that saved file at the
cameras' own settings (3840x2160, 128 samples, denoised, frame 1, JPEG quality 95). The
release was made that way on 2026-12-15 from 04:53 to 05:20, after the last change to the
product and the gate that passed on it, with no other Blender running at the start: 1,608 s
in all; the build 16.8 s (91.6 MB as built), the compressed save 3.9 s (14.2 MB), the ten
stills 1,587 s (mouth 163.7 s, wok 145.4, noodle_bar 163.4, grill_smoke 182.0, holograms
161.7, parts_bins 156.5, screens 133.1, groups 163.7, club 144.9, hero 169.1), each 1.2 to
1.9 MB.

The film was rendered from the released `.blend` by `showcase.mjs render`: 2,160 frames at
1920x1080 and 32 samples from 05:21 to 13:29, 8 h 7 min, about 13.5 s a frame (no other
Blender ran meanwhile). `audio` mixed the sound from the timeline that render wrote in 7.5 s,
and `assemble` made the film in 33.5 s: 1,944 frames, 81.00 s, 91.92 MB, into
`docs/release/`. The released files are kept in this repository, public under the MIT
licence since 2026-12-15 (`plans/T13-public-release.md`); nothing is published anywhere else.

**The film's timeline.** Ten shots in the stills' order. Each of the first nine is 192 frames
(8 s), and consecutive shots overlap by 24 frames (1 s) for the dissolve. Each is a slow move
whose middle frame is exactly its still's camera: a push (mouth, noodle_bar, screens, club),
an orbit (wok, groups), a crane (grill_smoke, parts_bins) or a pan (holograms), of 0.5 to 1.4
m or 7 to 9 degrees over the shot. The closing shot is 432 frames: one second on the
noodle-bowl hologram under its dissolve, a pull-back of 144 frames (6 s) that lands exactly
on the hero, 240 frames (10 s) held, and a 1 s fade. That is 2,160 frames rendered and a film
of 1,944 frames, 81 s. The mouth shot shows its scene 179 frames ahead of the film's clock,
which, with the traffic thinned in the polish, keeps large vehicles from filling its frame at
its opening, its still and its dissolve.

**The sound bed.** Five layers from six recordings (credited in
[showcase/audio/CREDITS.md](../showcase/audio/CREDITS.md)): rain and the crowd's murmur at a
steady level, dipping under the club near its end (4.9 dB on the club shot, 3.3 on the groups
shot, under 1.5 elsewhere: 11 dB times the club's level as a gain); cooking at the loudest nearby cooktop by its kind, falling off over about 2 m;
traffic falling off with distance from the street end and the club with distance from the
club's end, over about 6 m, each with a floor so it is faintly present everywhere. The levels that
move follow the render's own camera position frame by frame, and change in decibels straight
across a dissolve. The club's recording repeats every 158 beats (83.057 s at 114.14 a
minute) with a 0.9 s crossfade, so that its kick-forward opening plays under the groups and
club shots; its sections are evened over about 5 s, a soft clip gives the kick harmonics a
small speaker can play, and it is low-passed at 300 Hz (24 dB an octave) and put through a
room made here from seeded noise, as if heard through walls. That is version 1.0.1: in 1.0.0
the club was low-passed at 220 Hz (36 dB an octave) and played the song's dense middle
under the club's shots, a sub-bass drone that measured louder than the rain and that the
operator could not hear as a beat. The mix is levelled to -19 LUFS with a true
peak at most -1 dBTP.

### The parts of the code

The scene is the package `src/cpm/`: `core`, the shared kit and the contracts, and nine
modules that each build one part of the scene into their own collection (`CPM_<module>`), in
the order `atmos`, `buildings`, `ends`, `alley`, `food`, `parts`, `signs`, `people`, `shots`.
No module imports another; all of them place their work from one frozen layout
(`core/layout.py`: the alley, the 41 stall slots, the 26 cooktops, the stools, the 56 sign
and 8 hologram slots, the 135 people's places, the stills' rough places), and draw their
textures with the kit's pixel canvas, which packs each image into the file with Closest
sampling. The kit and the tooling were adapted from the operator's neighbouring build,
Cyberpunk Building, with its leave; each copied file names its origin.

| Path | What it holds | Plan |
|---|---|---|
| `src/cpm/core/` | Layout, palette, pixel canvas and bitmap font, shared materials, low-poly mesh helpers, loop timing and keyframe writers, module registry, render setup | T00 |
| `src/cpm/buildings/` | The two tall faces on the alley with their windows and rooms, balconies, air-conditioners, pipes, laundry, cables, and their tops | T01 |
| `src/cpm/food/` | The food stalls, cooktops, woks and flames, food bars and stools | T02 |
| `src/cpm/parts/` | The parts merchants: bins, trays, heaped parts, shelves, screens, repair benches | T03 |
| `src/cpm/ends/` | The cross street with its traffic and the market's sign; the club's front, sign and door | T04 |
| `src/cpm/alley/` | The wet floor and the clutter, tables, lights, lanterns and tarps between and over the stalls | T05 |
| `src/cpm/signs/` | Neon signs, blade signs and the eight hologram advertisements | T06 |
| `src/cpm/people/` | The 135 people, posed, with small looping motion | T07 |
| `src/cpm/atmos/` | Sky, fog, rain, drips, steam and smoke, and the compositor's look (bloom, grade, vignette) | T08 |
| `src/cpm/shots/` | The ten still cameras and the stills' render settings | T09 |
| `tools/` | Render the stills, build and check the release | T09 |
| `showcase/` | The film's moves, render driver, sound mix, assembly and check; the recordings and their credits | T10 |
| `tests/<module>/` | Each module's in-Blender unit tests (140 in all) | each module's plan |
| `tests/checks/` | The scene checks, run on a saved file | T00 |
| `scripts/` | The gate, the per-task check, the build and harness runners, the plan check, the evidence runner | T00 |

## What was checked, and what was not

**The gate** (`node scripts/gate.mjs`) has 19 cases, all required. Seven are its members, in
order: `plans-check` (every plan parses and every file has exactly one owner), `py-compile`
(117 files of `src/`, `tests/`, `tools/` and `showcase/` compiled with Blender's Python),
`unit-tests` (140 in-Blender tests of the modules), `build` (the scene from an empty factory
scene into a file), `modules-present` (all nine modules built), `scene-checks`, and
`moves-through-stills` (each shot of the film passes exactly through its still's camera). The
other twelve are the scene checks, run on the saved file reopened in a fresh Blender that
does not allow scripts, with pictures rendered at 480x270 and 16 samples. The last gate before
the release build (04:53 on 2026-12-15, receipt `20261215T125049703Z-gate-9c4f81`, the
evidence runner's) passed 19 of 19 in 144.9 s on the GPU through CUDA, with no qualification:

| Case | For | What it reads and requires | What it measured |
|---|---|---|---|
| `file-reopens` | R1 | The saved file reopened without scripts: every image packed with pixels, no driver that needs Python, no outside path | 681 images packed, no driver, no outside path |
| `cameras-render` | R1 | Every still camera rendered: none black, all different from each other | 10 cameras |
| `alley-frame` | R2 | Two building masses at least 30 m tall facing across the alley; at least 80 m from the road to the club; vehicles moving at the street end; the club sign seen from the club camera (hidden from render, the picture's mean luma moves by at least a third of its part) | 56.7 m and 55.2 m tall, faces 96.0 m; road to club 99.2 m; 8 moving vehicles; club sign 0.0212 (at least 0.0073); counted, not judged: 2,105 props, 243 neon objects, 8 holograms, 135 people |
| `food-stalls` | R3 | A cooktop at each of its places, a cook at each, moving steam over each; the steam seen from the grill_smoke camera | 24 food stalls, 26 cooktops, 39 flames, 26 cooks; steam 0.0147 (at least 0.0028) |
| `parts-stalls` | R3 | At least 2 bins a parts stall each holding at least 6 parts; the parts seen from the parts_bins camera | 17 stalls, 305 bins, 40,947 parts, 159 screens; parts 0.0197 (at least 0.0094) |
| `people-placed` | R4 | A person at every place, counts by role, every mesh rendered | 135: cooks 26, merchants 17, browsers 25, seated 20, in groups 25 (6 groups), queue 9, bouncer 1, passers-by 12 |
| `neon-holo` | R5 | Coloured neon in at least 40 sign slots; each hologram's frame index changing; the holograms seen from the holograms camera | 226 coloured neon objects in 56 slots, 60 flickering; 8 holograms; 0.0078 (at least 0.0033) |
| `rain-and-fog` | R5 | Fog above a density floor; rain moving at the film's start, middle and end; wet ground; the rain seen from the hero camera | densities 0.050 and 0.011; rain moving over frames 1-8, 1081-1088, 1937-1944; 0.0033 (at least 0.0028) |
| `dark-with-accents` | R5 | The hero: median luminance at most 0.12 and at least 1% of pixels bright and saturated | median 0.110, accents 5.5% |
| `pixel-textures` | R6 | Every image node Closest; every image within the size targets; each module's share of equal adjacent texels at least 0.6 of its own figure at commit 8f130ba | 730 nodes, 681 images; shares from people 0.062 to food 0.725, each at least 1.66 times its floor |
| `low-poly` | R6 | No smooth face, no custom normals, no subdivision or normal-changing modifier or node group, face budgets | 4,635 meshes flat, 235,718 faces |
| `rebuild-from-source` | R10 | Built from an empty factory scene by the build; every object in its module's collection; no file read or network access in the source | 5,315 objects; source clean |

**The release check** (`node tools/release-check.mjs docs/release`) reads the released files
themselves. `release-file`: the `.blend` is under 95 MB; its bytes, decompressed frame by
frame, hold no home-folder path, account name or machine name of this machine; a fresh
Blender opens it without scripts and finds it saved to render at 3840x2160 at 100%, every
image packed with pixels, no outside path, library or Python driver, and every still camera
there, each rendering at 320x180 and not black. `release-stills`: one JPEG for each camera of
the file and none other, each 3840x2160 and at most 12 MB, none black, all different, no
render stamp or path in its header, and each nearer its own camera's render from the file
than any other camera's and within 8% of its mean luma. On the release (05:20, 2026-12-15) it
passed 2 of 2: 681 images packed, no driver, the hero the scene camera; ten stills, each
nearest its own camera by a factor of at least 3.29 and at most 4.4% off its luma. Run again
through the evidence runner on the committed files (13:37, receipt
`20261215T213731810Z-release-check-82c44c`) with the same figures, in 34.4 s.

**The film check** (`node showcase/showcase.mjs check`) has three cases. `release-film`, in
seven parts: the stream (H.264 High `yuv420p` with BT.709 tags, 1920x1080, 24 fps, the
timeline's frame count and length, `faststart`, at most 95 MB); every frame rendered, none
held; each shot's still frame lit and different from the next; each dissolve's frames, and
frames inside each shot, best matched by the shots' own frames at offset 0 among -3 to +3;
every dissolve frame within 0.03 of its cross-fade; no double image of one subject framed
twice; the 10 s hold free of jumps and drift, and the pull-back moving. `release-sound`, in
twelve parts: AAC stereo the film's length, loudness and true peak within target, no silence
between the fades, the stems mixed from this timeline and matching the film second by second,
each of the five layers present under every shot and following the mix's plan, traffic
louder on the street-end shots than the club's and the club the other way, cooking louder by
the cooktops than at the club end (measured from the stems alone, not from the mix's own
level model), the club's low end present, and (since version 1.0.1) the club's beat heard on
the club-end shots: at least 25% of the film sound's swings at the beat, and the club within
8 dB of the whole sound at 250-500 Hz, a band small speakers play. `sound-credits`: every recording credited with an allowed licence, a source page and
a matching checksum. On the release film (13:38 on 2026-12-15, receipt
`20261215T213806915Z-film-check-697bdc`, the evidence runner's) it passed 3 of 3 with every
part: 1,944 frames, 81.00 s, 91.92 MB, H.264 High 1920x1080; every one of the 2,160 rendered
frames used, none held; offset 0 the best match in 48 of 48 places (the nearest other offset
1.19 times as far); dissolve frames within 0.0111 to 0.0134 of their cross-fades (limit
0.03); the hold's frame-to-frame change at most 0.0172; -19.20 LUFS and -3.30 dBTP; traffic
18.3 dB louder on the street-end shots on average and the club 16.4 dB louder at its end;
cooking 6.4 dB louder by the cooktops. On the 960x540 preview film it had passed 3 of 3, the
last time after the review's repairs (04:47). On version 1.0.1's film (14:41 on 2026-12-15,
receipt `20261215T224132130Z-film-check-173d0e`) it passed 3 of 3, `release-sound` with twelve
parts: the picture's figures as above, 91.94 MB; -19.20 LUFS and -2.00 dBTP; traffic 18.3 dB
louder on the street-end shots; the club 9.9 dB louder at its end on average and 7.4 shot for
shot (16.4 and 12.2 in 1.0.0: the club is louder everywhere now); cooking 6.4 dB louder by the
cooktops; the club's beat (113.9 a minute) 38.0% and 38.7% of the sound's swings on the groups
and club shots, the club 3.1 and 1.3 dB under the whole at 250-500 Hz. On 1.0.0's film
`club-beat` fails: 3.0% and 9.1%, 16.8 and 12.5 dB.

**What the checks read.** Five kinds of thing. The scene's data in a saved file (the state
checks): they show that the parts are there, tagged, placed, packed and animated, not how
they look. Pictures rendered from that file and read back as pixels (`cameras-render`, the
five "seen" parts, `dark-with-accents`, `pixel-textures`' texel shares, the release check's
stills, the film's decoded frames): they show that something of the right kind is drawn, lit
and in place, measured against a margin, not that it is beautiful. The release files' bytes,
sizes, dimensions, durations and streams, read by ffprobe. The sound, measured by ffmpeg as
levels and loudness, never heard. And a person's eyes, below; those have no receipt. The
evidence runner's receipts for the gate, release and film runs, with the release assessment
that lists them, are in
[`docs/verification/cyberpunk-market-v1.0.0/`](verification/cyberpunk-market-v1.0.0/); version
1.0.1's (the gate 19 of 19 in 148.7 s, the release check 2 of 2, the film check 3 of 3, run
14:38 to 14:41 on 2026-12-15) in
[`docs/verification/cyberpunk-market-v1.0.1/`](verification/cyberpunk-market-v1.0.1/).

**Machine.** Windows 10, one NVIDIA RTX 4070 SUPER with 12 GB, CUDA; Blender 5.2.2 LTS only.
Every time on this page was taken on that machine. Several agents shared the GPU during the
build, so a time is evidence only from an idle machine: the stills' times above and T09's
1080p frame times (12.9 to 15.8 s a frame at 32 samples, mean 14.5 s over the ten cameras)
were taken with no other Blender running.

**Deliberate faults.** Twelve faults, one on each output path of architecture.md §6, were
planted by an agent that wrote none of the checks, in copies of commit 8f130ba outside the
build folder, each chosen to leave the scene looking right and the result wrong. At first no
scene, release or film check caught any of them: ten passed every case, and two (people
scaled to a hundredth, a Weighted Normal modifier on the buildings) were caught only by a
module's unit test. Two checks were built so they could not see their fault: the film's
dissolve tolerance came from the film under test, and the sound's level check reused the
mix's own level model. A second agent then closed each gap with a part of an existing case,
and each re-planted fault failed it: the club sign, steam, parts, holograms and rain each
"seen" in a picture (`alley-frame`, `food-stalls`, `parts-stalls`, `neon-holo`,
`rain-and-fog`); softened textures by their equal-texel share (`pixel-textures`); a Weighted
Normal modifier in any module (`low-poly`); the compositor switched off and a still swapped
for another camera's framing, by each still against its own camera's render
(`release-stills`); a shot three frames late, by dissolves judged at offset 0 (`release-film`);
cooking's distances mirrored along the alley, by cooking measured from the stems
(`release-sound`). The people scaled to a hundredth are still caught by a unit test only.
What each tightened part still cannot see is listed under "Known limits". Before that, the
foundation's executor showed each scene check failing on a scratch scene built to lack its
subject (15 of 15), T09 each release-check case on a doctored copy (8 of 8), and T10 each part
of the film and sound checks on a doctored film or credits file; each repair of the review
was shown failing on its fault before it passed.

**Looked at, not measured.** Each module's executor looked at its part in harness pictures,
at a wide and a close view. T09 looked at the ten stills at 4K, full size and in 1:1 crops.
T10 looked at the 960x540 preview film every 24th frame, at its pull-back every 12 frames,
and at all nine dissolves frame by frame against the two shots' own frames: no subject
appears in both shots of any dissolve, and no frame jumps. T11 looked at the ten stills
before and after the polish at 1920x1080, 64 samples. The orchestrating agent looked at each
module's pictures as it came in, at the stills after T09 and after the polish, and at the
released stills as a sheet in film order with the wok at full size in a crop (05:20). The
writer of this page looked at the ten released stills at 1280 pixels wide and at the seven
README pictures at 1920: the wok's back wall reads as a block pattern at the top left, the
club still is mostly magenta, and faint octagonal outlines of the club's speaker rings still
show at floor level by its door. The full film watched through and its dissolves read frame by
frame: the orchestrating agent read each of the nine dissolves as six frames from 24 before
its start to 30 after, every shot at its middle, the pull-back and the hold every 30 to 80
frames, and a hold frame and a dissolve frame at full size (13:31). Each dissolve is a plain
cross-fade between two different subjects, with no subject doubled; the close opens on the
noodle-bowl hologram, pulls back over the HOTEL sign and the awnings to the hero, and holds
it with only the rain and the people moving before the fade. Seen and
left on purpose (T11's list): the YAKI sign over the grill stall mostly hidden behind the
stall's own awning; the hooded passer-by in the grill still's foreground, part of its
composition; and three matters of taste for the operator, below. The operator's look at the
release is theirs, and not recorded here.

**Not verified.**

- **Blender's window.** The file was opened only headless, without allowing scripts, as the
  checks do; the build did not use a live Blender. The way a user renders (choose a camera,
  then Render Image from the menu) was not tried.
- **Another machine, GPU or system.** Only this Windows machine with one RTX 4070 SUPER, and
  only Blender 5.2.2 LTS. Render times on the CPU or another GPU are unknown.
- **EEVEE and Workbench.** Not tried; the file is made for Cycles.
- **The sound by ear.** Nobody working on the build can listen. The operator listened to
  version 1.0.0 ("generally okay", but the club's thump lost under the rain) and approved a
  28 s clip of 1.0.1's club end by ear. The rest of 1.0.1 has not been listened through, and
  whether speech can be made out in the murmur and whether the recordings' loops are heard are
  still for a listener.
- **The fryer and the noodle stockpot up close**, brightened in the polish: no still frames
  them. The drinks stall's counter front, also changed in the polish, was not looked at again.
- **The JPEG quality.** 95 is set by the stills' settings, not read back from the files.

**Reviewed, and looked at by others.** Before the review a tester who knew nothing of the code
(a Claude subagent, Opus 5.5 as launched) was given copies of a candidate release (the
`.blend`, ten 4K stills and the 960x540 preview film) and section 1 of the design as text,
and worked with them hands-on: it opened the file and rendered two cameras headless and
measured the film's frames and sound with ffmpeg. It made 15 findings: the build folder's path
written into every still's metadata (render stamps were then turned off in the kit, and
`release-stills` taught to read each still's header); the sound's credits not beside the
release (they are in the README and `showcase/audio/CREDITS.md`); and 13 picture items, the
weakest the hero (the market hidden behind the sign and holograms, a BAO sign reading BFC),
the mouth's traffic, heavy rain and the market sign flickering to NIGHT IRE in the film's
last hold. The polish pass took up the picture items.

The code was then reviewed by Codex (model `gpt-6.2-astra`, as its own output reported),
read-only, in two rounds. Round 1 read the product at commit 3880e52 (the source, scripts,
tests, tools, the film's code, the design, AGENTS.md and `stack.json`, without the plans, the
run log or the recordings) and made 12 findings, one marked unmet and eleven lesser; all
twelve were confirmed by reading the code. The unmet one was resolved by a design change: R10
said the scripts rebuild everything "with Blender 5.2 and ffmpeg alone", while the sound mix,
the film's assembly and every driver run on Node; the operator amended R10 to name Node 24
(DC-01 in the run log).
Eight were repaired: the wok made its own object, tossed in step with its cook's hand; the
awnings' drips faded by where the drop is, not where it hangs; a frame missing from a render
refused instead of held; a resume refused over different settings; the released file
required to be saved at 3840x2160 at 100%; every dissolve frame held to a fixed bound; the
rain probe moved onto the film's last frames; and a stamp pattern that a shell had broken.
One was corrected in the design text only (the mouth shot's scene offset blends two scene
moments in its dissolve, with no visible effect), and two were written down as limits. Round
2, the confirmation, read the repairs (3880e52 to 033d95b): it judged six repairs complete
and two incomplete (held frames in a preview, and the resume's record), which are left as
limits, and found six new small items, also written down as limits below. It named none a
blocker; the reserve round was not used, and the product did not change after it.

## Known limits

- **Cycles only.** The file is made for Cycles; how it looks in EEVEE or Workbench is not
  promised.
- **The GPU needs Blender's preferences.** The file asks for GPU compute, but Blender uses a
  GPU only when one is turned on in Edit > Preferences > System > Cycles Render Devices.
  Without one it renders on the CPU with no message (seen in the neighbouring build with the
  same settings); how long that takes was not measured.
- **Render times are from one machine**, one RTX 4070 SUPER through CUDA: a 4K still at 128
  samples took 133 to 182 s, and a 1080p film frame at 32 samples about 14 s.
- **The sound has had one listener**, the operator, on their own device: version 1.0.0 whole
  (the club's beat lost under the rain, changed in 1.0.1) and 1.0.1's club end as a clip.
  Otherwise it was chosen by its pages' descriptions and checked by measurement.
- **The club's recording wraps at 0:49**, under the screens-to-groups dissolve: a 0.9 s
  crossfade on the recording's beat grid. The join was in the clip the operator approved; it
  could not be measured, since the song's stretch before it has no steady beat to compare.
- **The rain dips under the club**, about 5 dB on the club shot and 3 on the groups shot, as
  if masked by the music; the picture's rain does not change.
- **The pixel look blurs in the film**: at 1080p, texels smaller than a few screen pixels are
  softened by the compression. The encoder's 9 Mb/s cap (it keeps the film under 95 MB)
  binds, coding most shots below the quality the encoder would otherwise choose. Measured on
  the release film: 8.88 Mb/s of video overall, nine of the ten shots at 8.0 to 10.1 Mb/s; the
  mouth shot encoded alone at the same quality setting without the cap asks 15.8 Mb/s, and
  the lightest, screens, 7.8 (6.2 in the film). Not compared by eye against an uncapped copy.
- **Two thin margins at the hero.** `dark-with-accents` measures a median luminance of 0.110
  against its limit of 0.12 (a wider 24 mm framing measured 0.123), and the rain seen from the
  hero camera moves the picture's mean luma by 0.0033 against a floor of 0.0028. More light,
  haze or less rain near the hero can fail the gate.
- **The YAKI sign is mostly hidden** behind its stall's awning in the grill still. The frozen
  layout puts its sign slot at 3.45 to 4.15 m behind a 2.35 m awning; showing it needs the
  slot higher or a camera about 2.6 m up.
- **Three matters of taste, left for the operator:** the wok stall's back wall still reads as
  a block pattern at its top left (and a patron covers the second cook); the club still is
  mostly magenta; and the screens still shows only a few faint streaks of rain, since it looks
  into a stall under its awning.
- **Faint octagonal rings** of the club's speakers show at floor level by its door in the club
  still, dimmed in the polish, not removed.
- **Scrolling holograms step.** A sprite sheet's 2,048-texel width lets the text and menu
  holograms move only in steps, like an LED ticker, not scroll smoothly; the menu hologram
  floats over the bottom glyphs of a banner behind it.
- **Steam brushes the awnings.** About 4% of the steam's puffs over a loop pass through an
  awning's front edge as they spill out.
- **No enterable interiors**: the windows show rooms as pictures with depth, and the club's
  inside is a glow of haze and light through its door. The vehicles' wheels do not turn, and
  motion blur was not tried.
- **The sound check compares one level a second.** A quiet layer dropped from the mix alone,
  about 10 dB under the whole, moves the film's per-second level by less than the check's
  0.5 dB tolerance; the layer checks read the stems, not the film. No plausible mistake in
  this pipeline was found that would do it while the stems are right.
- **Translucent drawing on the pixel canvas.** The kit's drawing helper combines a
  translucent shape's opacity with what is under it by taking the larger of the two, not by
  compositing over it. No texture was found where it shows; the helper is frozen, and changing
  it would change every texture after the polish.
- **What the checks do not show**, each from the planted faults or a reading of the code:
  - Each "seen" part reads one camera at frame 1: steam from the grill camera only, parts from
    the parts camera, holograms from the holograms camera, rain from the hero. Steam, parts,
    holograms or rain missing elsewhere would pass.
  - `release-stills` compares each still with a 320x180 render of its camera: a change of the
    grade that moves the mean luma less than 8% (a hue shift, the bloom alone) would pass, and
    two cameras of the file that frame the same thing would each match their own render.
  - `pixel-textures` reads each module's median: softening a minority of one module's images,
    or a dithered texture, would pass. That the texels read at a shot's distance rests on
    looking.
  - `low-poly` would not see smooth shading made inside a material (a bevel or a normal map)
    or by a Geometry Nodes node other than Set Shade Smooth.
  - `people-placed` would not see a size error in a person's meshes or a child's scale; a
    unit test catches a person's root scaled.
  - `release-film` reads three frames inside each shot, so a wrong frame inside a shot that
    falls between them would pass (each dissolve frame is held to its cross-fade). A shot
    out of step by more than 3 frames is expected to fail, but was not tried. Its
    double-image measure catches a clean double image, not every one: reading every dissolve
    frame by frame is the check of record.
  - `release-sound`'s cooking part would pass a level-model fault that keeps cooking louder
    on the three shots by the cooktops than at the club end; the rain's and the murmur's
    levels by shot are not ordered by place.
  - The strict film check reads the rendered frames on disk, not the frames as encoded: a
    hold encoded into the film before the missing frame was rendered would pass it. The
    release chain renders every frame before it assembles.
- **Developer tools**, which do not touch the released files:
  - In a preview rendered with `--every`, a frame missing from that preview's own schedule is
    held without a word. The release film is unaffected: it is rendered with every frame, and
    there the assembly refuses a missing frame.
  - Rendering a shot again with `--every` over a folder rewrites the whole shot's record, so a
    later `--skip-existing` can accept frames still at the old samples.
  - A shot's record is written after its last frame, so an interrupted shot cannot resume
    from the frames it finished: it renders again, at most 192 frames.
  - The resume's fingerprint (the timeline's camera positions) does not see a change of the
    lens's interpolation.
  - Two renders of different shots into one folder at the same time can lose one shot's
    record.
  - The wok's unit test measures the cook's hand against any point of the wok, so it would
    pass with the wooden grip missing. T02's per-task check now needs the people module,
    because the toss test imports it.
  - `core.anim.FILM_FRAMES` (2,160) counts the rendered clip frames, not the film's 1,944
    frames; the film ends at frame 1,944.
  - Two builds of the same source are not byte-identical.
  - The released `.blend` is compressed as many Zstandard frames, so a byte scan that does
    not decompress every frame, such as the repository's `pre-push` hook, cannot see inside
    it; `release-file` decompresses every frame and scans for this machine's names and home
    paths.
- **Not verified on real hardware:** any machine, GPU or Blender version other than the one
  above; the file in Blender's own window.

## Build cost

Figures as of 2026-12-15 13:43 (Pacific), when this section was written: the closeout
commit, the last gate and release-check runs, the tag and the push came after and are not in
them, nor is version 1.0.1's change to the sound after the release.

| | |
|---|---|
| Started | 2026-12-14 20:50 (Pacific), the brief |
| Elapsed | 16 h 53 min from the brief to this section |
| Active time | 1,009 min (16 h 49 min): the clock less the opening questions' wait of at most 4 min, against no ceiling (full mode names none) |
| The operator's part | Four opening questions in one call (at most 4 min); the design approval (asked 21:11, answered 21:18; a subagent worked meanwhile, so not taken out); DC-01 after it (asked and answered at 05:22, the film rendering meanwhile) |
| Models | Claude Opus 5.5 (`claude-opus-5-5`) for the orchestrating session and all 21 subagents: the sound search, every task's executor, the stranger's pass, the planted faults, the gaps, the review repairs and the pages. Codex with `gpt-6.2-astra` for the two review rounds |
| API responses | 2,680 |
| Output tokens | 3,084,602 |
| Input tokens | 5,548 uncached, 11,091,671 written to cache, 757,666,126 read from cache |
| Metered cost | $273.94, read 13:43 from the session's usage log (it read $1.52 at 20:51, before the run's first step) |
| What the meter covers | The session as Claude Code metered it; whether that includes the subagents is not established |
| Weekly meter | 30% at the start, 41% at the closeout |

**By stage**, from the run log's progress lines, by the clock:

| Stage | Minutes | What it covers |
|---|---:|---|
| Opening set and design | 25 | 20:50 to 21:19: the machine and the neighbouring build read, the questions, the repository, a prototype render, the design, to the operator's approval; the questions' wait taken out |
| Foundation | 42 | 21:19 to 22:01: T00 (the kit, the layout, the gate, the checks) and the evidence contract |
| The parallel tasks | 50 | 22:01 to 22:51: T01 to T08 and the sound bed, side by side, each checked and committed; the gate over the whole scene |
| Integration and its checks | 239 | 22:51 to 02:50: T09 (the cameras and stills) and T10's film machinery side by side, then the preview film (82 min of rendering) and the strict gate |
| The stranger's pass and its repairs | 82 | 02:50 to 04:12: the stranger's pass, the planted faults and the gaps they showed, with the polish (T11, 03:04 to 04:08) beside them |
| Polish | | Inside the row above |
| Review rounds and repairs | 41 | 04:12 to 04:53: round 1 and its repairs by two executors, the gate; round 2 (05:23 to 05:27) ran inside the next row |
| Release and closeout | 530 | 04:53 to 13:43: the release build again (27 min), the film (8 h 7 min of rendering, then the mix, the assembly and its check), the README and this page beside it, DC-01, the film watched, the evidence kept |

**By agent**, from Claude Code's own transcripts, each API response counted once:

| Agent | Model | API responses | Input (uncached) | Output | Cache writes | Cache reads | First to last response |
|---|---|---:|---:|---:|---:|---:|---:|
| Main session (orchestrating) | `claude-opus-5-5` | 412 | 894 | 380,871 | 1,010,698 | 122,021,335 | 1012 min |
| Find free sound recordings for the film | `claude-opus-5-5` | 61 | 124 | 59,366 | 235,505 | 8,163,348 | 25 min |
| T00 foundation executor | `claude-opus-5-5` | 98 | 196 | 193,224 | 439,338 | 31,915,936 | 35 min |
| T01 buildings executor | `claude-opus-5-5` | 71 | 142 | 161,522 | 404,063 | 20,607,730 | 31 min |
| T02 food stalls executor | `claude-opus-5-5` | 75 | 152 | 120,924 | 353,580 | 19,670,241 | 24 min |
| T03 parts merchants executor | `claude-opus-5-5` | 97 | 196 | 162,312 | 382,727 | 27,079,741 | 32 min |
| T04 alley ends executor | `claude-opus-5-5` | 77 | 156 | 151,389 | 386,302 | 21,056,677 | 28 min |
| T05 alley floor executor | `claude-opus-5-5` | 94 | 188 | 166,252 | 423,502 | 28,623,016 | 40 min |
| T06 neon and holograms executor | `claude-opus-5-5` | 82 | 166 | 126,266 | 385,096 | 23,398,807 | 27 min |
| T07 people executor | `claude-opus-5-5` | 70 | 140 | 118,184 | 342,593 | 17,939,449 | 28 min |
| T08 atmosphere executor | `claude-opus-5-5` | 126 | 258 | 151,448 | 455,193 | 41,621,575 | 47 min |
| T10 M1 sound bed executor | `claude-opus-5-5` | 120 | 248 | 167,821 | 400,322 | 31,102,807 | 33 min |
| T09 stills executor | `claude-opus-5-5` | 186 | 390 | 142,049 | 419,920 | 52,285,597 | 95 min |
| T10 M2 film machinery executor | `claude-opus-5-5` | 114 | 242 | 154,704 | 374,824 | 32,600,450 | 42 min |
| T10 M3 preview film executor | `claude-opus-5-5` | 167 | 362 | 121,813 | 2,664,409 | 40,989,164 | 137 min |
| Stranger's-eyes pass on the market | `claude-opus-5-5` | 50 | 100 | 45,749 | 178,900 | 6,576,010 | 9 min |
| Planted faults on the 12 output paths | `claude-opus-5-5` | 103 | 210 | 77,041 | 274,748 | 21,807,117 | 29 min |
| T11 polish executor | `claude-opus-5-5` | 282 | 574 | 202,534 | 601,530 | 107,263,806 | 64 min |
| Close the planted-fault gaps | `claude-opus-5-5` | 117 | 240 | 112,557 | 333,921 | 30,167,490 | 31 min |
| Review repairs A: wok toss, drips | `claude-opus-5-5` | 119 | 244 | 120,179 | 394,161 | 36,088,307 | 28 min |
| Review repairs B: film, render, checks | `claude-opus-5-5` | 81 | 164 | 79,310 | 273,860 | 16,332,248 | 24 min |
| T12 M3: README, build page, screenshots | `claude-opus-5-5` | 78 | 162 | 69,087 | 356,479 | 20,355,275 | 12 min |
| **All agents** | `claude-opus-5-5` | 2,680 | 5,548 | 3,084,602 | 11,091,671 | 757,666,126 | |

**How to read these.**

- The dollar figure is what Claude Code metered at API prices. On a subscription it is an
  estimate of the work's size, not a bill.
- Whether the metered figure counts the subagents' usage is not established; the token
  table above does count them.
- The weekly meter is the account's, so a change in it is an upper bound if other sessions
  ran in the same hours.
- Not counted: the reviewer's own usage (Codex, another service); the machine's work
  (Blender's builds and renders, among them the film's 8 h 7 min and the stills' 27 min,
  ffmpeg's encodes); the closeout's last runs, the tag and the push.
- A subagent's "first to last response" is its span by the clock, tool runs included. The
  spans overlap where agents ran side by side, so they do not add up to the build's time.
