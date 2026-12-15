# Sound sources of the showcase film

Six recordings make the film's sound bed: rain, the murmur of a crowd, food cooking (two
recordings), traffic, and a synthwave track heard as a club through walls. Four are dedicated
to the public domain under CC0 1.0, one was released into the public domain by its author,
and one carries the Public Domain Mark 1.0 applied by its recordist. Each is free to use,
change and pass on without permission or attribution; each is credited here anyway. They are
not covered by any licence of this repository's own work; each keeps the status given here.

Each licence was read again on the recording's own page on 2026-12-14 (the words read are
below). The Wikimedia Commons originals matched the SHA-1 the Commons API gives for them; the
archive.org original matched the SHA-1 in the item's metadata; OpenGameArt publishes no
checksum, so its SHA-1 is of the file as downloaded on 2026-12-14. The rain and traffic come
from the neighbouring build Cyberpunk_building (its `showcase/audio/CREDITS.md`), by the
operator's leave; the traffic is cut again, longer, from the same original.

`node showcase/showcase.mjs check <film> --cases sound-credits` checks this table against the
files: one row a file, an allowed licence, a source page, and the SHA-1 of the file kept.

| File here | Recording | Author (as credited) | Licence | Source page | SHA-1 of the original | SHA-1 of the file here |
|---|---|---|---|---|---|---|
| `rain-loopable-3.ogg` | "Rain (loopable)", file `3.ogg` of its OGG pack | Ylmir | CC0 1.0 | <https://opengameart.org/content/rain-loopable> | `f56de6b6c318a5f999f6e2f3b3c486bba2c3e1db` (the pack `Rain OGG.zip`) | `6e0981272ed9f6dedfaea9f81f4a1c4eb7ff044c` |
| `urban-street-rainy-afternoon_20-105s.flac` | "Urban Street on a Rainy Afternoon", seconds 20 to 105 | Extemporalist | CC0 1.0 | <https://commons.wikimedia.org/wiki/File:Urban_Street_on_a_Rainy_Afternoon.flac> | `201dc60eddfaa2c63c0a241342d7f7a0831e27b9` | `85f56d282f67e0e6eb70b17386e061d5cf7faeac` |
| `cafe-ambiance_465-555s.ogg` | "Cafe ambiance", seconds 465 to 555 | Marble Toast | CC0 1.0 | <https://commons.wikimedia.org/wiki/File:Cafe_ambiance.ogg> | `8021f4ca9645e900ffa1387e4b10d1185a7966c2` | `576555c4f4d168e8fc1649472dea1a9a1372916f` |
| `stir-frying-ch412.mp3` | "A-JIANG eel noodle阿江鱔魚 - Stir frying sound", radio aporee ::: maps, archive.org item `aporee_26748_30855` | the recordist of that item (the site shows only a shortened e-mail address, not repeated here) | Public Domain Mark 1.0 | <https://archive.org/details/aporee_26748_30855> | `6043da149ccbd01982cfbd829b07d224c8784fcc` | `6043da149ccbd01982cfbd829b07d224c8784fcc` |
| `barbecue.ogg` | "Barbecue" | aldor (via pdsounds.org) | Public domain (released by its author) | <https://commons.wikimedia.org/wiki/File:Barbecue.ogg> | `c6dd64be2b6b5770cc9306b089ca0fe5c931c3e3` | `c6dd64be2b6b5770cc9306b089ca0fe5c931c3e3` |
| `slampe-synthwave-house_57-141s.flac` | "Slampe - Synthwave House", seconds 57 to 141 | Fupi | CC0 1.0 | <https://opengameart.org/node/128636> | `3bb0bee2ffb16545e27376e5d8caf79c5f6d236d` (`slampe.wav`) | `bf24d38a0874cbd3d59278f7cd82ef00dde8e7a6` |

## The licence as read on each page (2026-12-14)

- **Rain (loopable)**, OpenGameArt, posted 28 March 2016 by Ylmir: the License(s) field reads
  "CC0", linked to the CC0 1.0 deed. The page: "Four loopable rain SFX, with a length varying
  between 25 and 45 seconds. Recorded about two hours ago with a single mono mic at my window,
  then I processed it a bit, trying to make it sound stereo."
- **Urban Street on a Rainy Afternoon**, Wikimedia Commons, "Own work", 9 February 2015, by
  Extemporalist: "I, the copyright holder of this work, hereby publish it under the following
  license: This file is made available under the Creative Commons CC0 1.0 Universal Public
  Domain Dedication. The person who associated a work with this deed has dedicated the work to
  the public domain by waiving all of their rights to the work worldwide under copyright law,
  including all related and neighboring rights, to the extent allowed by law." The page:
  "Moderate traffic on a 2 lane urban street in Kelowna on a rainy afternoon. Percussive
  sounds of raindrops on hard surfaces in foreground. Crows in the background."
- **Cafe ambiance**, Wikimedia Commons, "Own work", 7 July 2024, by Marble Toast: "I, the
  copyright holder of this work, hereby publish it under the following license: This file is
  made available under the Creative Commons CC0 1.0 Universal Public Domain Dedication." The
  page: "The gentle back ground sound of a cafe with people chatting".
- **A-JIANG eel noodle - Stir frying sound**, archive.org (radio aporee ::: maps), published
  2014-03-23: the page's "Usage" line reads "Public Domain Mark 1.0", linked to the Public
  Domain Mark 1.0 deed; the item's metadata `licenseurl` is the same deed. The page: "The cook
  stir and fry the eel. 鱔魚意麵快炒聲". The mark was applied by the recordist to their own
  recording; this build counts it as public domain (run log, "Decisions made for the
  operator") and uses it because nothing CC0 or dedicated to the public domain found by the
  search is a wok stir-fry.
- **Barbecue**, Wikimedia Commons, 3 July 2008, by aldor, from pdsounds.org: "This audio file
  come from pdsounds.org and has been released into the public domain by its author." "This
  work has been released into the public domain by its author, aldor. This applies worldwide.
  In some countries this may not be legally possible; if so: aldor grants anyone the right to
  use this work for any purpose without any conditions, unless such conditions are required
  by law." The page: "A barbecue in Brunoy (near Paris), in june 2008".
- **Slampe - Synthwave House**, OpenGameArt, posted 10 July 2021 by Fupi: the License(s)
  field reads "CC0", linked to the CC0 1.0 deed. The page: "A song made out of samples from
  my other songs! It ended up sounding like this weird synthwavey house fusion."

## How each file was cut

- `rain-loopable-3.ogg`: copied unchanged from Cyberpunk_building, which took it unchanged
  from the pack (45.0 s, 44.1 kHz stereo Vorbis).
- `urban-street-rainy-afternoon_20-105s.flac`: seconds 20 to 105 of the 30-minute original
  (91,187,572 bytes, 48 kHz 16-bit stereo FLAC), cut without loss:
  `ffmpeg -ss 20 -t 85 -i <original> -c:a flac -compression_level 8 <file>`. Its samples
  decode to the same MD5 as the original's seconds 20 to 105. Its first 60 s are the
  neighbour's cut (`urban-street-rainy-afternoon_20-80s.flac`); the film is 81 s long.
- `cafe-ambiance_465-555s.ogg`: seconds 465 to 555 of the 20-minute original (the steadiest
  stretch by its level second by second), cut by copying the Vorbis stream, not re-encoded:
  `ffmpeg -ss 465 -t 90 -i <original> -c:a copy <file>`. Its samples from 10 s decode to the
  same MD5 as the original's from 475 s.
- `stir-frying-ch412.mp3`, `barbecue.ogg`: copied unchanged (60.1 s and 57.0 s).
- `slampe-synthwave-house_57-141s.flac`: seconds 57 to 141 of the 154-second original
  (44.1 kHz 16-bit stereo WAV), cut without loss:
  `ffmpeg -ss 57 -t 84 -i slampe.wav -c:a flac -compression_level 8 <file>`. Its samples
  decode to the same MD5 as the original's seconds 57 to 141.

## What was not done

Nobody listened to these recordings. They were chosen by their pages' descriptions, by
measurement (loudness, level second by second, silences) and by looking at spectrograms:
no steady tone or music was seen in the cafe stretch; the barbecue shows broadband crackle
with a few voice-like harmonic events; the stir-fry shows a burner's roar between about 100
and 300 Hz with the spatula's clicks across the band. Whether any speech can be made out in
the crowd or the cooking, whether the crows the traffic page mentions are heard, and whether
the club reads as a club, are for a listener to judge.

The operator listened to the film on 2026-12-15 (v1.0.0): the sound "generally okay", but
the club's thump not heard under the rain. In v1.0.1 the mix plays the club recording's
kick-forward opening (seconds 0 to 15 of this cut, which repeats every 158 beats) under the
club-end shots, gives the kick harmonics and dips the rain and the murmur under it; the
operator approved that by ear on a clip of the film's 0:42 to 1:10. The recordings and their
cuts did not change.
