// The showcase film (T10): the stills as 8 s shots joined by 1 s dissolves, the closing
// pull-back to the hero held 10 s, over one continuous sound bed.
//
// Adapted from Cyberpunk_building (MIT), showcase/showcase.mjs, 2026-12-14.
//
//   node showcase/showcase.mjs timeline-standin [--out FILE]
//       a stand-in timeline from layout.STILLS (default showcase/out/timeline_standin.json),
//       in the render driver's shape, for the sound until the render driver writes
//       showcase/timeline.json (T10 M2)
//   node showcase/showcase.mjs audio [--timeline FILE] [--out FILE] [--stems DIR] [--keep-work]
//       the sound bed: five stems (default showcase/out/stems/, float WAV, with stems.json)
//       and the mix (default showcase/out/sound_bed.wav, 48 kHz 24-bit), about 12 s. The
//       timeline: the one named, else showcase/timeline.json, else the stand-in. The
//       intermediate layers in showcase/out/work/ are deleted unless --keep-work
//   node showcase/showcase.mjs check <film> [--timeline FILE] [--stems DIR] [--audio-dir DIR]
//       [--cases release-film,release-sound,sound-credits] [--allow-standin]
//       the film check (architecture.md §6): release-film (not written yet: T10 M4),
//       release-sound (the film's sound and the stems), sound-credits (showcase/audio and
//       its CREDITS.md). With GCG_RESULT set it writes a gcg-result/1 file there. A stand-in
//       timeline fails release-sound unless --allow-standin is given
//   node showcase/showcase.mjs render | assemble
//       not written yet (T10 M2, M3)
import { writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { parseArgs } from '../scripts/lib/blender.mjs';
import { STANDIN, chooseTimeline, layoutPoints, mix, writeStandin } from './mix.mjs';
import { releaseSound, soundCredits } from './check_sound.mjs';
import { ffmpegVersion } from './sound.mjs';

const [cmd, ...rest] = process.argv.slice(2);
const o = parseArgs(rest, ['--out', '--timeline', '--stems', '--audio-dir', '--cases'], ['--allow-standin', '--keep-work']);
const arg = (p) => (p ? resolve(process.cwd(), p) : undefined);

async function timelineStandin() {
  const out = arg(o.out) ?? STANDIN;
  writeStandin(await layoutPoints(), out);
  console.log(`[showcase] stand-in timeline -> ${out}`);
}

async function audio() {
  const points = await layoutPoints();
  const tl = await chooseTimeline(arg(o.timeline), { points });
  const t0 = Date.now();
  const { record } = await mix(tl, points, { out: arg(o.out), stemsDir: arg(o.stems), keepWork: !!o['keep-work'] });
  const b = record.club_bands;
  console.log(`[showcase] club below 150 Hz: ${b.rawLow.toFixed(1)} dBFS as cut, ${b.lowPassedLow.toFixed(1)} through its high- and low-pass alone, `
    + `${b.filtLow.toFixed(1)} through the whole chain with the room, before levelling `
    + `(share of the filtered layer below 150 Hz ${(b.filtLow - b.filtAll).toFixed(1)} dB, above 1 kHz ${(b.filtHigh - b.filtAll).toFixed(1)} dB; `
    + `as cut ${(b.rawLow - b.rawAll).toFixed(1)} and ${(b.rawHigh - b.rawAll).toFixed(1)} dB)`);
  console.log('[showcase] the model by shot (dB, power mean over each shot alone on screen):');
  const ids = Object.keys(record.stems);
  console.log(`[showcase]   ${'shot'.padEnd(12)} ${'x'.padStart(6)} ${ids.map((i) => i.padStart(8)).join(' ')}`);
  for (const r of record.model_by_shot) {
    console.log(`[showcase]   ${r.shot.padEnd(12)} ${r.x.toFixed(1).padStart(6)} ${ids.map((i) => r[i].toFixed(1).padStart(8)).join(' ')}`);
  }
  console.log(`[showcase] audio done in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
}

async function check() {
  const film = arg(o._[0]);
  if (!film) {
    console.log('usage: node showcase/showcase.mjs check <film> [options] (see the top of this file)');
    process.exit(2);
  }
  const want = (o.cases ?? 'release-film,release-sound,sound-credits').split(',').map((s) => s.trim()).filter(Boolean);
  const cases = [];
  let timelineKind = 'none';
  for (const id of want) {
    let c;
    if (id === 'release-film') {
      c = { id, outcome: 'fail', note: 'not written yet: the picture checks of the film come in T10 M4', qualifications: [] };
    } else if (id === 'release-sound') {
      const points = await layoutPoints();
      const tl = await chooseTimeline(arg(o.timeline), { points });
      timelineKind = tl.standin ? 'stand-in' : 'render';
      c = await releaseSound({ film, tl, points, stemsDir: arg(o.stems), allowStandin: !!o['allow-standin'] });
    } else if (id === 'sound-credits') {
      c = soundCredits({ audioDir: arg(o['audio-dir']) });
    } else {
      c = { id, outcome: 'fail', note: 'no such case', qualifications: [] };
    }
    cases.push(c);
    console.log(`[showcase] ${c.outcome.toUpperCase()} ${c.id}: ${c.note}`);
    for (const q of c.qualifications) console.log(`[showcase]      qualified: ${q}`);
  }
  const fails = cases.filter((c) => c.outcome === 'fail').length;
  console.log(`[showcase] ${fails ? 'CHECK FAIL' : 'CHECK PASS'} ${cases.length - fails}/${cases.length}`);
  const resultFile = process.env.GCG_RESULT;
  if (resultFile) {
    writeFileSync(resultFile, JSON.stringify({
      schema: 'gcg-result/1',
      environment: { ffmpeg: ffmpegVersion(), node: process.version, platform: process.platform, timeline: timelineKind },
      cases: cases.map((c) => ({ id: c.id, outcome: c.outcome, ...(c.qualifications.length ? { qualifications: c.qualifications } : {}) })),
    }, null, 1));
  }
  process.exit(fails ? 1 : 0);
}

if (cmd === 'timeline-standin') await timelineStandin();
else if (cmd === 'audio') await audio();
else if (cmd === 'check') await check();
else if (cmd === 'render' || cmd === 'assemble') {
  console.log(`[showcase] ${cmd}: not written yet (T10 ${cmd === 'render' ? 'M2' : 'M3'})`);
  process.exit(2);
} else {
  console.log('usage: node showcase/showcase.mjs timeline-standin|audio|check|render|assemble [options] (see the top of this file)');
  process.exit(2);
}
