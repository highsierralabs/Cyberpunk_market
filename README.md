# Cyberpunk Market

**Open [`docs/release/cyberpunk_market.blend`](docs/release/cyberpunk_market.blend) in
Blender 5.2, pick a camera, render. Or play the film,
[`docs/release/cyberpunk_market_showcase.mp4`](docs/release/cyberpunk_market_showcase.mp4).**
The ten 4K stills are beside them in [`docs/release/stills/`](docs/release/stills/).

A rainy night market in an alley a city block long, squeezed between two tall buildings.
Cooks stand over woks in flame, grills and steaming pots; merchants sell bins of chips,
boards and cables; patrons look over the stalls, sit at food bars and gather in groups.
Neon signs and hologram advertisements throw saturated colour into a dark canyon of wet
concrete, fog and constant light rain. Traffic passes the open end on a cross street, and a
synthwave nightclub glows at the other. Every surface wears a small pixel texture on a
faceted, low-poly form, and the whole scene, down to each texture, is made by the Python
scripts in this repository.

![Looking down the market from its mouth at night: stalls with cooks under their awnings down both sides, two woks glowing over blue flame on the right, neon signs (HOTEL, TEPPAN, NEKO, ZUZU WOK), a pixel noodle-bowl hologram overhead, lanterns and string lights receding to the far end's glow, and rain over a wet floor full of reflections](docs/screenshots/hero.jpg)

| | |
|---|---|
| ![Low across a wet cross street at night: the NIGHTWIRE MARKET neon sign over the alley's mouth, the lit stalls and steam inside, bollards, a hooded walker on the left and a red car's headlights on the right, rain falling against the dark buildings](docs/screenshots/mouth.jpg)<br>**Mouth.** The market's sign over the alley, seen from across the street, a car passing in the rain. | ![The FIRE WOK stall up close: two cooks at woks over blue gas flames with orange flames licking up the sides, steam rising, a menu board, stacked bowls, and two patrons at the counter, one in a striped top and beanie](docs/screenshots/wok.jpg)<br>**Wok.** Two cooks over woks in flame and steam at the FIRE WOK stall. |
| ![Along the noodle bar's lit yellow counter strip: four patrons seated on stools, the nearest in a mustard jacket with a cyan visor, a NOODLE menu board, and the alley receding past lanterns and neon to the VELVET OHM sign over a wet, reflecting floor](docs/screenshots/noodle_bar.jpg)<br>**Noodle bar.** Seated patrons along a lit counter, the alley running on to the club. | ![Looking straight up between the two buildings through the rain: a pink DANCE hologram of a dancing figure, neon blade signs (DATA and signs in katakana), strings of warm bulbs, red lanterns, lit windows and air-conditioners](docs/screenshots/holograms.jpg)<br>**Holograms.** Up through the rain at the dancer hologram and the blade signs. |
| ![Over a parts merchant's counter: red, blue, green and orange bins heaped with chips and components, trays of chips, shelves of drawers, the merchant behind the counter and a browser in a jacket with glowing green trim, the wet aisle and walkers beyond](docs/screenshots/parts_bins.jpg)<br>**Parts bins.** A chips merchant's bins and trays, the merchant and a browser. | ![The VELVET OHM nightclub at the alley's end: a big neon sign with an Omega, a doorway glowing magenta, posters, the bouncer in a jacket with cyan trim, and a queue along a red rope under string lights](docs/screenshots/club.jpg)<br>**Club.** VELVET OHM's sign, its glowing door, the bouncer and the queue. |

## What is in the market

- **The alley:** 96 m long and 9 m wide, between two buildings about 55 m tall whose faces
  are crowded with lit windows that show rooms, balconies, air-conditioners, pipes, cables
  and laundry.
- **The food stalls:** 24 of them, with 26 cooktops: woks over gas flame, noodle pots,
  grills, steamers, griddles, fryers and the drinks stalls' kettles. A cook stands at every
  cooktop and steam or smoke rises from each; seven stalls are food bars with stools.
- **The parts merchants:** 17 stalls of chips, boards, cables, drives, old screens and
  repair benches, with about 41,000 small parts heaped in 305 bins and trays and 159
  animated screens showing NO SIGNAL, colour bars, static, scopes and sunset grids.
- **The crowd:** 135 people: 26 cooks, 17 merchants, 25 patrons looking over the stalls, 20
  seated at the food bars, six groups gathered here and there (25 people), a queue of nine
  and a bouncer at the club, and 12 passers-by. They are posed, each with a small looping
  motion; the wok cooks toss their woks.
- **Neon and holograms:** neon signs in all 56 sign places, on the walls and hanging over
  the aisle as blade signs, some of them flickering, and eight animated hologram
  advertisements in the air, among them a steaming noodle bowl and a dancer. Every name and
  advertisement is invented.
- **The two ends:** at the street end, the NIGHTWIRE MARKET sign over the mouth and eight
  vehicles passing on the cross street; at the other, the VELVET OHM club: a big neon sign,
  a glowing doorway, posters, the bouncer and the queue along a red rope.
- **The weather:** a constant light rain, fog down the alley, steam and smoke over the
  cooktops, drips from the awnings, and a wet floor whose puddles mirror the neon.
- **The pixel look:** each texture is a small image (at most 256 pixels a side) drawn pixel
  by pixel and shown without smoothing, on flat-shaded low-poly forms.
- **Ten 4K stills:** the street mouth, a wok stall, the noodle bar, the grill's smoke, the
  holograms, the parts bins, the screens, a group, the club and the hero, each 3840x2160.
- **The showcase film:** the stills in order, each one an 8 s shot with a slow camera move
  through its framing, joined by 1 s dissolves; the last shot pulls back for about 6 s to
  land on the hero and holds it for 10 s. 81 s at 1920x1080 and 24 fps, with one continuous
  sound bed under it.
- **Made again from scripts:** the scripts in `src/` build the whole file from an empty
  scene in about 15 seconds, and others render the stills and the film and mix the sound.
  Nothing in it is downloaded but the six sound recordings, credited below.

## How to use it

![Twenty seconds of the film: a group at a standing table dissolves to the club's entrance, which dissolves to the noodle-bowl hologram; the camera pulls back down the alley over the stalls to the hero and holds](docs/screenshots/showcase_excerpt.webp)

*Twenty seconds of the film, 0:55 to 1:15: the club, the pull-back to the hero and the start
of its hold. Without sound, at 12 frames a second (the film is 24).*

**Open and render.** Open `docs/release/cyberpunk_market.blend` in Blender 5.2. Nothing needs
to be allowed: the file runs no Python and every texture is packed inside it. It opens on the
hero camera at frame 1. To render another still, select its camera (they are in the
`CPM_shots` collection), choose **View > Cameras > Set Active Object as Camera**, then
**Render > Render Image**.

| Camera | What it shows |
|---|---|
| `shots.hero` | The whole market from its mouth, just under the NIGHTWIRE MARKET sign: stalls and cooks down both sides, the noodle-bowl hologram overhead, the far end's glow |
| `shots.mouth` | Low from the far sidewalk across the wet cross street, into the alley's mouth under its sign |
| `shots.wok` | The FIRE WOK stall: two cooks over woks in flame and steam, patrons at the counter |
| `shots.noodle_bar` | Along the noodle bar's lit counter and its seated patrons, toward the club |
| `shots.grill_smoke` | Low across the aisle at the YAKI 3 grill stall: the cook, smoke rising to the red lanterns, a hooded passer-by |
| `shots.holograms` | Up through the rain between the two walls at the dancer hologram, the blade signs and the string lights |
| `shots.parts_bins` | Over a chips merchant's counter: bins and trays of parts, the merchant and a browser |
| `shots.screens` | A wall of stacked old monitors, the merchant between two browsers |
| `shots.groups` | A group at a standing table near the food bars, looking back toward the street |
| `shots.club` | The VELVET OHM club: its sign, the glowing door, the bouncer and the queue |

**Render settings in the file:** Cycles, 3840x2160 at 100%, 128 samples, denoised, with the
night's bloom, grade and vignette in the compositor. The file asks for GPU compute; Blender
uses a GPU only when one is turned on in **Edit > Preferences > System > Cycles Render
Devices**, and otherwise renders on the CPU. On the one machine it was made on (an RTX 4070
SUPER through CUDA) each still took 133 to 182 seconds at these settings, the hero 169.

**Press play.** The timeline runs frames 1 to 288 (12 seconds at 24 fps), and everything in
the scene moves on that loop: neon flickers, holograms play, rain falls, steam rises, cooks
toss their woks, traffic crosses the street end and the crowd makes its small motions.

**The film**, `docs/release/cyberpunk_market_showcase.mp4`: 81 seconds, 1920x1080 at 24 fps,
H.264 with AAC stereo sound. Nine 8 s shots joined by 1 s dissolves, each a slow push, orbit,
crane or pan through its still, then a pull-back of about 6 s from the noodle-bowl hologram
to the hero, held for 10 s before a 1 s fade.

**The released files**, in `docs/release/`:

| File | What it is |
|---|---|
| `cyberpunk_market.blend` | The scene, 14.2 MB, saved compressed, every texture packed |
| `stills/<camera>.jpg` | The ten stills, 3840x2160 JPEG, 1.2 to 1.9 MB each |
| `cyberpunk_market_showcase.mp4` | The film with its sound, 91.9 MB |

**To make it all again** the scripts need Blender 5.2, ffmpeg and Node 24; the commands are
in [docs/BUILD.md](docs/BUILD.md).

## The sound and its credits

The film's sound is one bed of five layers: light rain, the murmur of a crowd, food cooking,
traffic from the street end and a synthwave track heard as a club through its walls. Each
layer grows louder or softer with where the camera is along the alley: the traffic near the
mouth; the club at its end of the alley, where its kick thumps through the walls and the rain
and the crowd drop a little under it; the cooking by the cooktops. Six recordings make it, all in
the public domain; each is credited here anyway. Where each came from, how it was cut and
the licence words read on its page are in
[showcase/audio/CREDITS.md](showcase/audio/CREDITS.md).

| Layer | Recording | Author | Status |
|---|---|---|---|
| Rain | ["Rain (loopable)"](https://opengameart.org/content/rain-loopable), file `3.ogg` | Ylmir | CC0 1.0 |
| Crowd murmur | ["Cafe ambiance"](https://commons.wikimedia.org/wiki/File:Cafe_ambiance.ogg) | Marble Toast | CC0 1.0 |
| Cooking | ["A-JIANG eel noodle - Stir frying sound"](https://archive.org/details/aporee_26748_30855) (radio aporee ::: maps) | its recordist | Public Domain Mark 1.0 |
| Cooking | ["Barbecue"](https://commons.wikimedia.org/wiki/File:Barbecue.ogg) | aldor (via pdsounds.org) | Public domain, released by its author |
| Traffic | ["Urban Street on a Rainy Afternoon"](https://commons.wikimedia.org/wiki/File:Urban_Street_on_a_Rainy_Afternoon.flac) | Extemporalist | CC0 1.0 |
| Club | ["Slampe - Synthwave House"](https://opengameart.org/node/128636) | Fupi | CC0 1.0 |

Only the operator has listened. On version 1.0.0 the sound was "generally okay", but the
club's thump was lost under the rain; version 1.0.1 (2026-12-15) brought the club's beat
forward, and the operator approved it by ear on a clip of the club's end. The recordings were
chosen by their pages' descriptions and by measurement, and the rest of the mix was checked by
measurement.

## Good to know

- It needs Blender 5.2 with Cycles, nothing else. It is made for Cycles; how it looks in
  EEVEE or Workbench is not promised.
- A render uses the GPU only when Blender's preferences have one turned on (above). Without
  one it renders on the CPU; how long that takes was not measured.
- It was built and rendered only with Blender 5.2.2 LTS on one Windows machine with one RTX
  4070 SUPER. During the build it was opened only by scripts, not in Blender's own window.
- The sound has had one listener: the whole of version 1.0.0, and a 28 s clip of version
  1.0.1 at the club's end.
- In the film, video compression softens the pixel look: texels smaller than a few screen
  pixels blur.
- Every known limit is listed in [docs/BUILD.md](docs/BUILD.md#known-limits).

## Under the hood

Python run inside Blender 5.2 builds the scene from an empty file: one module for each part
(the buildings, the two ends, the alley floor and its clutter, the food stalls, the parts
stalls, the signs and holograms, the people, the weather and the cameras), all placed from
one frozen layout of the market, each drawing its own pixel textures with numpy and packing
them into the file. Every animation is keyframes that repeat every 288 frames or Geometry
Nodes reading the scene's time, so nothing runs when the file opens. For the film a driver
poses a camera on every frame around each still, and the sound mix reads those camera
positions to set each layer's level. The stack, the build commands, what was checked and by
whom, and the design are in [docs/BUILD.md](docs/BUILD.md),
[architecture.md](architecture.md) and the [run log](docs/RUN_LOG.md).

## Build cost

Built on 2026-12-14 and 15 by an autonomous run of the go-claude-go skill in Claude Code.

| | |
|---|---|
| Time | 16 h 53 min from the brief (20:50 on 2026-12-14) to the closeout (13:43 on 2026-12-15), 16 h 49 min of it active; 8 h 7 min of that was the film rendering |
| The operator's part | 4 questions answered and the design approved; after that, one change to the design answered (DC-01: name Node beside Blender and ffmpeg) |
| Agents | Claude Opus 5.5 orchestrating, with 21 subagents on Opus 5.5; reviewed by Codex (`gpt-6.2-astra`) in 2 rounds |
| Output | 3.1 million output tokens over 2,680 API responses |
| Metered cost | $273.94 at API prices as Claude Code metered it for the session: an estimate on a subscription, not a bill, and whether it counts the subagents is not established |

The breakdown by agent and by stage, and how to read these figures, is in
[docs/BUILD.md](docs/BUILD.md#build-cost).

## License

[MIT](LICENSE), for everything in this repository but the six sound recordings, which keep
their own public-domain status, given in [showcase/audio/CREDITS.md](showcase/audio/CREDITS.md).
