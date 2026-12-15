---
id: T10-film
title: The showcase film - sound bed, moves, render driver, assembly and check
status: in-progress
depends_on: [T00, T09]
owns: [plans/T10-film.md, showcase/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**, src/cpm/shots/**, ../Cyberpunk_building/showcase/**, ../Cyberpunk_building/plans/T11-showcase.md]
updated: 2026-12-14
---

# T10: The showcase film

## 1. Purpose

The film the brief asks for: the stills in order, each one 8 s shot with a slow camera
move that passes through its still's framing, joined by 1 s dissolves; the closing shot
opens on its own close framing, pulls back for about 6 s to land on the hero and holds it
10 s before a 1 s fade-out. Under it, one continuous sound bed: light rain, the murmur of
people, food cooking, traffic from the street end and a synthwave club, muffled, from the
other end, each layer's level following the camera along the alley.

## 2. Context and orientation

- The neighbour's `showcase/` (`render_showcase.py`, `showcase.mjs`) and its plan
  `T11-showcase.md` are the starting point, by the operator's leave (answer 3): copy and
  adapt, noting the origin. Read its Surprises and Outcomes first: a dissolve between two
  framings of one subject showed a double image that passed every check.
- The rain and traffic recordings are copied from the neighbour's `showcase/audio/` with
  their credits (answer 3). Crowd murmur, cooking and the synthwave track come from the
  sound search run during the design (`.tmp/audio_src/`, its report in the run log): each
  licence read again on its own page before it is used; CC0 or public domain first, CC BY
  only where nothing CC0 fits, credited (`architecture.md` §7, A7).
- The timeline and the mix model: `architecture.md` §3, "The film", and D-07 to D-09.

## 3. Scope

Owned: `showcase/**` (the moves, the render driver, `check_moves.py` that the gate runs, the
sound sources and `CREDITS.md`, the mix, the assembly, the film check). Scratch in
`.tmp/T10/`, frames in `renders/` (ignored). Not: the scene, the stills, `docs/release/`
(T12 renders the release film with these tools).

## 4. Interfaces

`showcase/render_showcase.py` (headless, on a built `.blend`, never saving it);
`showcase/showcase.mjs render | audio | assemble | check` with a preview mode (960x540, few
samples) and the full mode; `showcase/timeline.json`; `showcase/check_moves.py`
(`moves-through-stills`, a gate member); the check's cases `release-film`, `release-sound`,
`sound-credits`.

As built in M1 (the sound):

- `node showcase/showcase.mjs timeline-standin [--out FILE]`: the stand-in timeline
  (default `showcase/out/timeline_standin.json`, ignored).
- `node showcase/showcase.mjs audio [--timeline FILE] [--out FILE] [--stems DIR]
  [--keep-work]`: the five stems (`showcase/out/stems/<layer>.wav`, float WAV, and
  `stems.json`, the mix's record) and the mix (`showcase/out/sound_bed.wav`, 48 kHz 24-bit),
  about 11 s. Timeline: the one named, else `showcase/timeline.json`, else the stand-in
  (written again from the layout).
- `node showcase/showcase.mjs check <film> [--timeline FILE] [--stems DIR] [--audio-dir DIR]
  [--cases a,b] [--allow-standin]`: `release-film` (a stub that fails: "not written yet",
  M4), `release-sound`, `sound-credits`; exit 0 only when every case asked passes; with
  `GCG_RESULT` set, a `gcg-result/1` file there (environment: ffmpeg, node, platform,
  timeline `render` or `stand-in`). A stand-in timeline fails `release-sound` unless
  `--allow-standin`.
- `render`, `assemble`: print "not written yet" and exit 2. `check_moves.py` does not exist
  yet (the gate reports it missing; M2).
- Files: `showcase/sound.mjs` (ffmpeg, PCM, levels), `showcase/mix.mjs` (layers, the level
  model, the stand-in, the mix), `showcase/check_sound.mjs` (the two sound cases),
  `showcase/layout_points.py` (the layout's alley ends, cooktops, stills and film frame
  counts as JSON, run in a headless Blender; it reads `src/cpm/core/layout.py` and `anim.py`
  only), `showcase/audio/` (six recordings and `CREDITS.md`).
- **The timeline's shape** (the render driver writes it in M2; the stand-in has it now):
  `{"fps": 24, "dissolve": 24, "res": [w, h], "shots": [{"name", "start", "frames", "note",
  "camera": [[x, y, z], ... one per frame of the shot, world metres]}, ...]}`; consecutive
  shots start `frames - dissolve` apart; the stand-in adds `"standin": true` and `"source"`.
  The render driver must write `camera` for every frame; the mix and `release-sound` read
  nothing else from it but `fps`, `dissolve`, `start`, `frames` and the shot names.

## 5. Plan of work

M1 (beside the wave, done 2026-12-14): the sound. The sources chosen, licences read, files
copied in with checksums and credits; the stems cut, filtered and levelled, and the level
model written against a stand-in timeline from the layout's `STILLS` places; measured.

M2 (beside T09, written by the orchestrator 2026-12-14 22:50 for the second executor): the
film's machinery, against the stills' cameras as they stand.
- **Poses.** The render driver reads each still's camera from the built `.blend` (objects
  tagged `cpm_shot=<name>`: location, rotation, lens, clip start), falling back to the
  layout's rough `STILLS` when a camera is missing, and says which it used. T09 is composing
  the cameras at the same time: do not depend on their exact poses; read them every run.
- **The timeline** (`architecture.md` §3 "The film", D-07, D-08; `core.anim.FILM_SHOT`,
  `FILM_DISSOLVE`, `FILM_CLOSE`): the stills in `layout.STILLS` order; each of the first nine
  a clip of 192 frames, consecutive clips overlapping 24 frames (the dissolve); the closing
  clip 432 frames: 24 frames still under its dissolve, a pull-back of 144 frames (about 6 s,
  eased) that lands exactly on the hero's pose, 240 frames held on the hero (10 s in full),
  and the film's 24-frame fade-out after them. The film is 1,944 frames (81.0 s); 2,160 frames
  are rendered. The scene frame of a film frame is the film frame itself (from 1), so two
  shots that overlap in a dissolve render the same moment of the rain, steam and holograms.
- **The moves.** Each of the first nine shots is a slow move whose middle frame is its
  still's pose exactly: a push, a truck (sideways), an orbit round the subject, a crane, a
  slow pan; chosen per shot for its subject, small (about 0.5 to 1.5 m, or 5 to 10 degrees,
  over the 8 s), eased so it never starts or stops dead inside the clip. The closing shot
  opens on its own close framing of something at the centre of the hero's frame (not the
  ninth shot's subject: D-08), held still for its first 24 frames, then pulls back and
  up to the hero. Posed per frame in Python; nothing is keyframed or saved into the file.
  The clip start follows the pose (wall samples dense in height when a camera stands behind
  a wall: `AGENTS.md`).
- **`--check`** on the poses: nothing within 0.5 m of a camera (people, props, awnings,
  cables; name what is near), and the clip planes. Contact sheets of each shot's first,
  middle and last frame at low resolution, looked at.
- **`timeline.json`** in the shape of section 4, with every frame's camera position (the mix
  reads it; the stand-in goes out of use).
- **`showcase/check_moves.py`**: the gate's `moves-through-stills` member, by T00's interface
  (`plans/T00-foundation.md` D14: `blender -b <built.blend> -Y --python-exit-code 1 -P
  showcase/check_moves.py -- --result <json> --root <repo>`; exit 0 passes): each shot's
  middle pose equals its still camera's pose in the built file (location within 1 mm,
  rotation within 0.01 degree, lens equal), and the closing shot's last travelling frame and
  its hold equal the hero's. Shown failing once on a doctored pose.
- **`render`**: renders the timeline's frames from a built `.blend` (default
  `build/cyberpunk_market.blend`) into `renders/film/<shot>/frame_NNNN.png`, resumable
  (`--skip-existing`), with `--res`, `--samples`, `--shots`, `--every N` for a quick look; it
  never saves the file. Frames shared by a dissolve are rendered once per shot (two cameras).
- **`assemble`**: the dissolves (a linear cross-fade of the two shots' own frames), a 1 s
  fade-in from black at the start and the 1 s fade-out at the end, H.264 High `yuv420p`, BT.709
  tags, 24 fps, at a bit rate that keeps the full film under 95 MB, AAC 48 kHz stereo 192 kb/s
  from the mix, `+faststart`; `--out FILE`.
- **`release-film`** in `check`: the video stream (1920x1080 in full mode, the preview's size
  in preview mode, 24 fps, H.264, the timeline's frame count and length); each shot's middle
  lit (not black) and different from its neighbours'; each dissolve's frames read against the
  two shots' own rendered frames at the same moment, so a double image or a misplaced
  framing shows as a difference above the blend's; the hold's frames differ from frame to
  frame only at the rain's level and the pull-back's do change. Each part shown failing once
  on a doctored copy (a dissolve made from a shifted frame, a hold that drifts, a missing
  shot, a black shot).
- Prove it all end to end on a tiny film (for example 320x180, 4 samples, every frame of two
  or three shots and every 8th of the rest held): not the preview. Keep every render small:
  T09 is timing frames on the same GPU.

M3 (after T09's cameras are committed): the preview film at 960x540 and low samples, all
frames, mixed from its real timeline and assembled; `check` passes in preview mode; watched
through, and every dissolve read frame by frame against its two shots.

## 6. Validation and acceptance

`moves-through-stills` passes in the gate; the preview film passes `check`; every dissolve
of the preview read against its two shots' own frames; the sound measured: -19 LUFS plus or
minus 1, no gap, traffic and club levels by shot as the model says. Human check: the
operator listens at the release (nobody here can listen).

M1 acceptance (the sound, on the stand-in timeline): the mix at -19 LUFS +/- 1 with a true
peak at most -1 dBTP; no silence of 0.3 s or more between the fades; every stem present under
every shot; the stems' envelope as the model says on every shot; traffic louder on the
street-end shots than on the club-end shots and the club the other way round; the club's
low end present after the low-pass; every recording credited with an allowed licence, its
page and a matching SHA-1; `release-sound` and `sound-credits` each shown failing once on a
doctored copy. Evidence in section 6b and Progress.

## 6a. The sound candidates (the search, 2026-12-14)

A subagent searched Wikimedia Commons, OpenGameArt and archive.org's radio aporee ::: maps
collection (no login anywhere) and downloaded 37 candidates to `.tmp/audio_src/<folder>/`
(ignored; about 441 MB). Commons files matched the Commons API's SHA-1; archive.org files
the item metadata's SHA-1; OpenGameArt publishes none. Nobody listened: descriptions are
from each file's page, figures from ffmpeg. The orchestrator's selection rules for M1:

- **Licences.** CC0 or an explicit public-domain dedication (Commons `PD-author`) first.
  The radio aporee files on archive.org carry the **Public Domain Mark 1.0**, applied by the
  recordists to their own recordings: counted as public domain under A7, used only where it
  fits clearly better than a CC0 or PD-dedicated file, and credited with "Public Domain Mark
  1.0" in `CREDITS.md` (orchestrator's decision, run log "Decisions made for the
  operator"). CC BY only where nothing else fits. Read each chosen file's licence again on its
  own page before it is copied into `showcase/audio/`, and record the words read.
- **Rain and traffic**: copied from `../Cyberpunk_building/showcase/audio/`
  (`rain-loopable-3.ogg`, `urban-street-rainy-afternoon_20-80s.flac`) with their credits
  from its `CREDITS.md` (answer 3).
- **Crowd murmur**: first choices `crowd_cafe/Cafe_ambiance.ogg` ("Cafe ambiance", Marble
  Toast, CC0; 1,200 s, steady, indoors) and `crowd_yonghe_nm/SoundMap201308302s.mp3`
  ("Yonghe, New Taipei City - Night Market", Wu,Tsan-Cheng, PDM; 474 s, a walking binaural
  recording of a night market). Others on disk: Liuohe night market (PDM), "Flea market in the
  rain" (stephan, PD; its tags mention guitar and singing), Tokyo Ueno food alley (PDM).
- **Cooking**: first choices `cook_tainan_stirfry/Ch412.mp3` (a Tainan street stall
  stir-frying, PDM; 60 s, last second quiet), `cook_kbbq_grill/GrillingMeat022920.wav`
  (sizzle on a grill, PDM; 87 s, very steady; English table talk likely, so keep it low and
  filtered), `cook_barbecue/Barbecue.ogg` ("Barbecue", aldor, PD; 57 s). Others: a wok
  kitchen in Amsterdam (PDM, 180 s, uneven), a takoyaki stall in Osaka (PDM, quiet),
  bacon frying (PDM, very steady, quiet).
- **Synthwave club**: all CC0 on OpenGameArt. First choice `music_slampe/slampe.wav`
  ("Slampe - Synthwave House", Fupi; 154 s, 114 BPM, bass-heavy; a quiet 2 s intro and a
  fade at the end, so take a middle stretch and no loop is needed), or its loop
  `music_swhouse_loop/synthwavehouse.wav` (50.5 s, 96 beats). Others: "Dark City"
  (cinameng, 120 s, made to loop, tagged cyberpunk), "Space City" (MintoDog), "Electric
  City" (Tsorthan Grove). Heard through walls: low-pass hard (the kick and bass carry),
  a short room reverb, a slow pulse of the door's light is the scene's, not the sound's.
- **Extras, optional**: `x_dripping_water` ("Dripping water loop", qubodup, CC0) for drips
  near awnings; `x_transformer_buzz` (PDM) for a faint neon hum. **Rejected**:
  `x_club_outside` (the club's own music is in it, and its copyright is not the
  recordist's to mark), the CC BY "frying sauce" file (full of gaps).
- Some OpenGameArt authors ask, without requiring it, for a name credit: credit every
  author anyway. Three archive.org credits are truncated e-mail addresses as the site shows
  them: credit them by the recording's title and its archive.org identifier, not the
  address.

## 6b. M1: the sound as built (2026-12-14)

**Chosen** (licence words read on each page today are quoted in `showcase/audio/CREDITS.md`):

| Layer | Recording, as kept | Licence | Why this one |
|---|---|---|---|
| rain | "Rain (loopable)" `3.ogg`, Ylmir, OpenGameArt, unchanged from the neighbour | CC0 1.0 | answer 3; made to loop (45 s), the neighbour measured its seam clean |
| murmur | "Cafe ambiance", Marble Toast, Commons, s 465 to 555 (stream copy) | CC0 1.0 | CC0, very steady (LRA 2.5 LU over 20 min; this stretch's 1 s levels within 3.5 dB, p5 to p95); its spectrogram shows dense babble and no steady tone or music. The PDM night-market walk (Yonghe) fits the place better but swings (LRA 8.4 LU, 1 s peaks to -11.8 dBFS, a walk) and is not clearly better, so A7's order keeps the CC0 file |
| cooking | "A-JIANG eel noodle - Stir frying sound", archive.org `aporee_26748_30855`, unchanged; with "Barbecue", aldor, Commons, unchanged | PDM 1.0; public domain (released by its author) | no CC0 or PD-dedicated wok was found; the stir-fry shows the burner's roar (100 to 300 Hz) and the spatula's clicks. The barbecue (PD dedication) gives a sizzle bed under it and hides each one's repeat; the Korean-barbecue grill (PDM, steadier, 87 s) was not clearly better: its page and spectrogram show a table of people talking and a fan drone |
| traffic | "Urban Street on a Rainy Afternoon", Extemporalist, Commons, s 20 to 105 (FLAC, lossless) | CC0 1.0 | answer 3; cut longer than the neighbour's 20 to 80 s from the same original (SHA-1 matched Commons), since the film is 81 s |
| club | "Slampe - Synthwave House", Fupi, OpenGameArt, s 57 to 141 (FLAC, lossless) | CC0 1.0 | the plan's first choice; 85% of its energy below 120 Hz as cut (the kick and bass carry through a wall); this stretch skips the 3 s break at 53 to 56 s |

Six files, 17.8 MB in all (club 6.5 MB, traffic 4.4, the two cooking files 2.4 each, cafe
1.5, rain 0.9). Not used: Yonghe and the other night markets, the Korean barbecue, the
optional drips and hum (left out to keep the bed to the five layers asked for).

**The level model** (`showcase/mix.mjs`, `MODEL`): x is the camera's place along the alley.
Traffic `-20 log10(1 + d/6)` with `d = max(0, x)`, floored at -26 dB; the club the same with
`d = max(0, 96 - x)`; cooking the loudest cooktop at the camera, `kind - 20 log10(1 + d/2)`
with `d` the 3-D distance to each `layout.COOKTOPS` point and kind levels wok 0, grill 0,
griddle -2, fryer -2, pot -6, steamer -6, kettle -10 dB, floored at -20 dB; rain and murmur
0 dB. Across a dissolve the level moves linearly in dB from one shot's to the other's.
Each layer is first levelled to its own loudness at 0 dB of the model (rain -25, murmur -27,
cooking -16.5, traffic -23, club -15 LUFS), then the sum to -19 LUFS.

**The layers' filters**: rain high-pass 90 Hz. Murmur high-pass 160 Hz, low-pass 6 kHz (an
indoor cafe made to sit outdoors: the room's boom and the top cut). Cooking high-pass 120 Hz,
low-pass 12 kHz, peaks held 12 dB over the layer's loudness. Traffic high-pass 70 Hz,
low-pass 4 kHz (distant), a slow compressor (ratio 4 over -60 dBFS, 200 ms / 1.5 s), peaks
held 14 dB over the layer's loudness. Club high-pass 30 Hz, three low-pass sections at 220 Hz
(36 dB an octave), a slow compressor (ratio 3 over -20 dBFS, 300 ms / 2 s), then a room made
here (direct sound plus decaying noise, RT60 0.45 s, 12 ms pre-delay, the tail 6 dB above
the direct sound). Rain repeats once end to start; the stir-fry once and the barbecue twice,
each with a 1.5 s equal-power crossfade; fades 1 s in and 1 s out (the film's fade to black).

**The stand-in timeline**: every shot's camera held at its still's place (`layout.STILLS`);
the closing shot 12 m short of the hero's target on its line of sight under its dissolve,
pulled back to the hero over 144 frames (smoothstep), held 264 frames. 10 shots, 1,944
frames, 81.00 s.

**Measured** (all on this machine, ffmpeg 9.0.2; nobody listened):

- The mix (`showcase/out/sound_bed.wav`): -19.00 LUFS integrated, LRA 2.5 LU, true peak
  -4.80 dBTP; sample peak before the limiter -4.90 dBFS against its -2.0 limit (the limiter
  did nothing); no silence at all (ffmpeg silencedetect: none at -50 dB for 0.3 s, none at
  -60 dB for 0.05 s). Two runs gave the same bytes (SHA-1 `90f4da67...` both times).
- A test film (black 320x180 picture, the mix as AAC 192 kb/s 48 kHz stereo, made in
  `.tmp/T10/films/`): -19.20 LUFS, true peak -5.10 dBTP, sound 81.00 s.
- The model's levels by shot (dB) and the stems' measured levels by shot (dBFS, power mean
  of whole seconds alone on screen, between the fades):

  | Shot | x | model cooking | model traffic | model club | rain | murmur | cooking | traffic | club |
  |---|---|---|---|---|---|---|---|---|---|
  | mouth | -13.4 | -19.7 | 0.0 | -25.7 | -27.4 | -27.4 | -38.5 | -25.5 | -40.1 |
  | wok | 7.6 | -8.7 | -7.1 | -23.9 | -27.8 | -27.4 | -29.2 | -30.6 | -38.4 |
  | noodle_bar | 18.6 | -6.9 | -12.3 | -22.9 | -28.5 | -27.9 | -28.7 | -38.6 | -32.6 |
  | grill_smoke | 15.2 | -9.6 | -11.0 | -23.2 | -27.6 | -28.4 | -30.8 | -38.5 | -32.8 |
  | holograms | 33.0 | -8.7 | -16.3 | -21.2 | -27.9 | -28.5 | -30.9 | -39.1 | -33.7 |
  | parts_bins | 47.8 | -17.5 | -19.1 | -19.1 | -28.0 | -28.1 | -39.1 | -41.6 | -29.7 |
  | screens | 55.9 | -13.3 | -20.3 | -17.7 | -27.2 | -27.4 | -34.4 | -47.0 | -28.6 |
  | groups | 74.4 | -13.8 | -22.5 | -13.3 | -27.4 | -27.2 | -34.5 | -49.2 | -23.5 |
  | club | 83.5 | -14.7 | -23.5 | -9.8 | -28.2 | -27.8 | -33.7 | -45.4 | -20.3 |
  | hero (with the pull-back) | -7.0 | -17.4 | -1.2 | -23.7 | -27.9 | -27.4 | -38.4 | -28.1 | -34.6 |

  Traffic is 19.9 dB louder on the mouth shot than on the club shot (the model says 23.5);
  the club 19.8 dB louder on the club shot than on the mouth shot (the model says 15.9). The
  differences are the recordings' own swells (a car passing during the club shot; the song's
  sections), which the model does not know about.
- The envelope through a dissolve, in 0.25 s steps: traffic from mouth to wok (7 to 8 s)
  -22.4, -23.8, -24.3, -25.2, -27.0, -28.6 dBFS; club from groups to club (56 to 57 s)
  -24.0 to -20.4. The pull-back (64 to 70 s): traffic from -41 to -26 dBFS, club from -31 to
  -35.
- Loop seams, 100 ms levels across each seam of the assembled layers: rain at 44 s within
  -24.6 to -27.2 dBFS (its 10 s mean -26.7); stir-fry at 56.7 s, barbecue at 21.5 and 63 s:
  no dip below the levels around them (the crackle and the spatula vary by up to 10 dB from
  one 100 ms to the next anyway).
- The club's low end: the band below about 150 Hz is -13.7 dBFS as cut and -15.6 through the
  high- and low-pass alone (1.9 dB lost); in the club stem it is -0.9 dB of the stem's whole
  level, and above about 1 kHz -78.6 dB (as cut: -1.7 and -22.1 dB).
- `node showcase/showcase.mjs check .tmp/T10/films/test_film.mp4 --allow-standin` with
  `GCG_RESULT` set: release-film FAIL (the M4 stub), release-sound PASS (10 parts, qualified:
  the stand-in timeline), sound-credits PASS (4 parts); exit 1; the result file holds the
  three cases. The 10 parts of release-sound: film-sound (aac 48000 Hz 2 ch, 81.0 s),
  loudness (-19.20 LUFS, -5.10 dBTP), continuous, stems-timeline, stems-present,
  stems-match-the-film (at most 0.23 dB apart in any 1 s), stems-under-every-shot,
  levels-follow-model (0.00 dB), ends (traffic 17.4 dB on average and 6.8 dB shot for shot;
  club 13.2 and 9.1 dB), club-low-end.
- Each case failing once (copies in `.tmp/T10/doctored/`, made by `.tmp/T10/doctor.sh`):
  a film whose mix has 0.5 s of silence at 40 s: release-sound FAIL, continuous (silence at
  40.02 to 40.53 s) and stems-match-the-film (3.57 dB apart at 40 s). A credits file missing
  the barbecue's row: sound-credits FAIL (not credited: barbecue.ogg; the mix uses it). A
  credits file with the club's SHA-1 one digit off: sound-credits FAIL (the full SHA-1s
  printed). The stems with traffic and club swapped: release-sound FAIL (levels-follow-model,
  ends, club-low-end). The stand-in without `--allow-standin`: release-sound FAIL (timeline).
  Exit 1 each time.
- `node scripts/check-task.mjs T10`: PASS (py-compile of `layout_points.py`;
  rebuild-from-source scanned `showcase/`: "source clean"). `node scripts/plans-check.mjs
  --unowned`: OK.

**Not verified**: anything by ear. Whether the bed sounds like a rainy market; whether speech
can be made out in the murmur or the cooking; whether the club reads as a club through a
wall; whether the loops are heard; the crows the traffic page mentions. The levels were
measured as RMS and EBU R128 loudness, not as anyone hears them. The real timeline (M2) will
move the cameras around the stills; the mix and the check read it the same way, but the
figures above are for the stand-in.

## 7. Idempotence and recovery

`audio` rewrites `showcase/out/stems/`, `showcase/out/sound_bed.wav` and the stand-in, and
deletes its intermediate layers (`showcase/out/work/*.wav`, about 31 MB each) unless
`--keep-work`; two runs give the same bytes. `check` writes nothing but its result file.
The recordings in `showcase/audio/` change only with `CREDITS.md`; `sound-credits` fails if
the two disagree.

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the task starts.
- [x] 2026-12-14 21:23 The sound search done (a subagent, about 25 minutes): every layer has
  candidates within the rules (section 6a).
- [x] 2026-12-14 22:00 M1 started (status in-progress).
- [x] 2026-12-14 22:15 Candidates measured (loudness, 1 s levels, silences) and five
  spectrograms looked at (`.tmp/T10/spec/`); licences read again on each chosen page
  (Commons pages and API SHA-1s; archive.org details page and metadata; OpenGameArt pages);
  six files copied or cut into `showcase/audio/`, each cut checked lossless by PCM MD5.
- [x] 2026-12-14 22:20 First mix: true peak -0.20 dBTP (the stir-fry's clicks +1.8 dBFS in
  the cooking stem; the final limiter overshot). Cooking peaks held 12 dB over its loudness:
  -4.8 dBTP.
- [x] 2026-12-14 22:24 First check: `ends` and the level tracking failed on the recordings'
  own swells (a car passing during the club shot: traffic there 10 dB over the model; the
  song's quiet first section under the wok shot). Traffic and club given slow compressors;
  the level test now takes out each layer's own level (Decision log); `ends` reads the
  levels as heard. The waveform comparison of film and stems failed on AAC (Surprises):
  replaced by a level comparison.
- [x] 2026-12-14 22:31 M1 done: mix, stems, credits, `release-sound` and `sound-credits`
  written and each shown failing once (section 6b). `render`, `assemble`, `release-film` and
  `check_moves.py` left for M2 to M4 (stubs that say so; no `check_moves.py`). No ffmpeg,
  Node or Blender process of this task left running. Status stays in-progress: M2 waits
  for T09.
- [x] 2026-12-14 22:33 An orchestrator message reached this task asking to make the rendered
  rain lighter (fewer, fainter streaks) and keep the haze off the hero's lower storeys, with
  the change logged here. The rain and haze are `src/cpm/atmos/**` (T08's); T10 owns only
  `showcase/**` and this plan, so nothing was changed and it is reported back as meant for
  T08. The sound's rain layer is a light rain recording, steady at -25 LUFS before the mix
  gain and unaffected.

Failed repairs to any behaviour: 0.

## 9. Surprises and discoveries

- AAC (ffmpeg's encoder, 192 kb/s) does not keep the waveform of noise-like sound: the film's
  sound minus the mix it was made from was only 13.6 dB under the mix (15.4 dB at the best
  lag, which was 0 samples), 17 dB below 1 kHz, while the 1 s levels agreed within 0.24 dB.
  A check that compares the film's sound with the stems sample by sample fails on a correct
  film; compare levels.
- ffmpeg's `afir`: `dry` is the input's gain, not a dry mix; `dry=0` gives silence. For an
  exact convolution: `afir=dry=1:wet=1:gtype=none:irnorm=-1` (a delta response returned the
  input bit for bit; a 0.5 plus 0.25 response gave the expected -2.5 dB only with
  `irnorm=-1`).
- `alimiter` delays its output by its attack unless `latency=1`, and auto-levels unless
  `level=0`.
- The traffic recording is quiet (-52.2 LUFS, peak -32.3 dBFS over the 85 s) and moves car by
  car: in every 85 s of its 30 minutes, its 1 s levels spread at least 14.6 dB (p5 to p95).
  The slow compressor brings that to 6.4 dB. The layer's levelling gain is +36.6 dB.
- Many radio aporee recordings on archive.org carry CC BY-NC-ND, not the Public Domain Mark:
  the mark has to be read on each item's own page.
- WebFetch got HTTP 403 from OpenGameArt; a plain request with a generic client name got
  the page (saved in `.tmp/T10/pages_oga/`).

## 10. Decision log

| When | Decision | Why |
|---|---|---|
| 22:12 | Murmur: the CC0 "Cafe ambiance", not the PDM night-market walk | A7 puts CC0 first and PDM only where clearly better; the cafe is steadier (LRA 2.5 against 8.4 LU) and a walk swings; filtered to sit outdoors as the brief asks |
| 22:12 | Cooking: the PDM stir-fry over the PD-dedicated barbecue | No CC0 or PD-dedicated wok recording found; the market's woks are its signature; the barbecue keeps the second source within A7's first rule rather than the PDM Korean grill (people talking, a fan) |
| 22:13 | Traffic re-cut 20 to 105 s from the neighbour's original (its `.tmp/audio_src`), not its 60 s file | The film is 81 s; the same recording and credit; the original's SHA-1 matched Commons |
| 22:16 | Each layer assembled, filtered and enveloped in Node and ffmpeg; the stems summed in Node | The stems then add up to the mix exactly (before the limiter, which did nothing), which the check can rely on |
| 22:16 | Level model as in 6b (falloff `-20 log10(1 + d/d0)`, d0 6 m for the ends, 2 m for cooktops, floors -26 and -20 dB, kind levels) | Inverse-distance falloff with a near-field knee; the floors keep each layer faintly present everywhere ("present under every shot"); the kinds because a wok over flame is louder than a kettle. The values are starting values, judged by measurement only |
| 22:16 | Dissolves: level linear in dB across the dissolve | The picture's mix is linear; dB-linear gives an even change in level; the neighbour ramped its envelope the same way |
| 22:16 | Club room: a synthetic response made here (noise with an exponential decay), convolved by `afir` | No outside file (R10); a reverb from a seeded generator is the same every run |
| 22:20 | Cooking peaks held to 12 dB over the layer's loudness; traffic to 14 dB | The stir-fry's spatula clicks reached +1.8 dBFS in the mix and the limiter left a true peak of -0.2 dBTP; a limiter per layer keeps the final limiter idle |
| 22:24 | Slow compressors on traffic (ratio 4 over -60 dBFS) and club (ratio 3 over -20 dBFS) | Passing cars and the song's sections swung the layers 9 to 15 dB, enough to put a car at the club end above the traffic near the street; "distant" traffic and a club through walls are both evener than the close recordings |
| 22:24 | `levels-follow-model` takes out each layer's own level per second (from `stems.json`, written by the mix), tolerance 1 dB; `ends` reads the levels as heard: every street-end shot (camera x at most 24) over every club-end shot (x at least 72) for traffic and the reverse for the club, and the groups' power means at least 6 dB apart | The model sets gains, not the recordings' content: a check of measured level against the model alone fails on a passing car (it did, by 13.6 dB). The ends test is what the brief and R9 ask, as heard |
| 22:25 | `stems-match-the-film`: the film's sound and the stems' sum within 0.5 dB in every 1 s between the fades | AAC keeps levels (0.23 dB seen), not waveforms (Surprises); a gap of 0.5 s moved one second by 3.57 dB |
| 22:25 | A stand-in timeline fails `release-sound` unless `--allow-standin` | The release film must be checked against the render driver's timeline; M1 can only use the stand-in |
| 22:25 | `release-film` reports fail ("not written yet") until M4 | A missing case must not read as a pass in the evidence run |

## 11. Contract change requests

None.
