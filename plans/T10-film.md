---
id: T10-film
title: The showcase film - sound bed, moves, render driver, assembly and check
status: draft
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

## 5. Plan of work

M1 (beside the wave): the sound. The sources chosen, licences read, files copied in with
checksums and credits; the stems cut, filtered (the club low-passed and reverberated as if
heard through walls, the traffic distant), and the level model written against a stand-in
timeline from the layout's `STILLS` places; measured (loudness, continuity, levels by
shot). M2 (after T09): the moves around each still, `--check` for anything within 0.5 m of
a camera and clip planes, contact sheets of each shot's start, middle and end. M3: the
preview film at 960x540 rendered, mixed and assembled, watched through and every dissolve
read frame by frame. M4: the film check, each case shown failing once.

## 6. Validation and acceptance

`moves-through-stills` passes in the gate; the preview film passes `check`; every dissolve
of the preview read against its two shots' own frames; the sound measured: -19 LUFS plus or
minus 1, no gap, traffic and club levels by shot as the model says. Human check: the
operator listens at the release (nobody here can listen).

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

## 8. Progress

- [ ] 2026-12-14 Plan written by the orchestrator (design phase); body completed before
  the task starts.
- [x] 2026-12-14 21:23 The sound search done (a subagent, about 25 minutes): every layer has
  candidates within the rules (section 6a).

Failed repairs to any behaviour: 0.
