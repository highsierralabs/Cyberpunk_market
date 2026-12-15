// The showcase film (T10): the stills as 8 s shots joined by 1 s dissolves, the closing
// pull-back to the hero held 10 s, over one continuous sound bed.
//
// Adapted from Cyberpunk_building (MIT), showcase/showcase.mjs, 2026-12-14.
//
//   node showcase/showcase.mjs render [--blend FILE] [--preview] [--res WxH] [--samples N]
//       [--shots a,b] [--every N] [--full a,b] [--out DIR] [--skip-existing] [--check]
//       [--contact DIR] [--timeline FILE|none]
//       the film's frames from a built .blend (default build/cyberpunk_market.blend, never saved)
//       into DIR/<shot>/frame_NNNN.png (default renders/film), NNNN the timeline frame, by
//       showcase/render_showcase.py; full mode 1920x1080 at 32 samples, --preview 960x540 at 8.
//       It writes showcase/timeline.json on every run. --every N renders every Nth frame of each
//       shot (with its first, still and last frames) except the shots named in --full; the
//       assembly holds the frames left out (only those: DIR/render.json records each shot's
//       --every). --skip-existing keeps the frames already in DIR only when DIR/render.json
//       says they were rendered at the same size and samples, from the same .blend (path, size,
//       modification time) and timeline (SHA-1); otherwise it refuses and renders nothing. A
//       run without it writes a fresh record for each shot it renders. --check renders nothing
//       and reports each shot's travel and anything within 0.5 m of the camera; --contact DIR
//       renders each shot's first, still and last frames
//   node showcase/showcase.mjs timeline [--blend FILE] [--timeline FILE]
//       showcase/timeline.json alone, from the still cameras in the file (no render)
//   node showcase/showcase.mjs timeline-standin [--out FILE]
//       a stand-in timeline from layout.STILLS (default showcase/out/timeline_standin.json),
//       in the render driver's shape (M1, before the render driver existed)
//   node showcase/showcase.mjs audio [--timeline FILE] [--out FILE] [--stems DIR] [--keep-work]
//       the sound bed: five stems (default showcase/out/stems/, float WAV, with stems.json)
//       and the mix (default showcase/out/sound_bed.wav, 48 kHz 24-bit), about 12 s. The
//       timeline: the one named, else showcase/timeline.json, else the stand-in. The
//       intermediate layers in showcase/out/work/ are deleted unless --keep-work
//   node showcase/showcase.mjs assemble [--frames DIR] [--timeline FILE] [--sound FILE] [--out FILE]
//       the film (default showcase/out/cyberpunk_market_showcase.mp4) from the frames (default
//       renders/film) and the sound bed (default showcase/out/sound_bed.wav, which must have been
//       mixed for the same timeline): dissolves, a 1 s fade in and out, H.264 High yuv420p
//       BT.709, at most 9 Mb/s, AAC 192 kb/s, +faststart. It refuses frames missing from a shot
//       whose render record does not say --every (a missing frame of a full render is a
//       failure, not a hold)
//   node showcase/showcase.mjs check <film> [--frames DIR] [--preview] [--timeline FILE]
//       [--stems DIR] [--audio-dir DIR] [--cases release-film,release-sound,sound-credits]
//       [--allow-standin]
//       the film check (architecture.md §6): release-film (showcase/check_film.mjs: the film
//       against the timeline and the shots' own frames in --frames; --preview accepts the
//       frames' size instead of 1920x1080, and frames held for frames not rendered, both as
//       qualifications; without it a held frame fails), release-sound (the film's sound and
//       the stems), sound-credits (showcase/audio and its CREDITS.md). With GCG_RESULT set it writes a
//       gcg-result/1 file there. A stand-in timeline fails release-sound unless
//       --allow-standin is given, and always fails release-film
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { spawn } from 'node:child_process';
import { ROOT, childEnv, findBlender, parseArgs } from '../scripts/lib/blender.mjs';
import { MIX_FILE, STANDIN, STEMS_DIR, TIMELINE, chooseTimeline, layoutPoints, mix, readTimeline, writeStandin } from './mix.mjs';
import { releaseSound, soundCredits } from './check_sound.mjs';
import { releaseFilm } from './check_film.mjs';
import { FILM_FILE, FRAMES_DIR, assemble } from './film.mjs';
import { ffmpegVersion, sha1 } from './sound.mjs';

const [cmd, ...rest] = process.argv.slice(2);
const o = parseArgs(rest, ['--out', '--timeline', '--stems', '--audio-dir', '--cases', '--blend', '--res', '--samples', '--shots',
  '--every', '--full', '--contact', '--frames', '--sound'], ['--allow-standin', '--keep-work', '--preview', '--skip-existing', '--check']);
const arg = (p) => (p ? resolve(process.cwd(), p) : undefined);
const BLEND = join(ROOT, 'build', 'cyberpunk_market.blend');

async function driver(extra, label) {
  const blend = arg(o.blend) ?? BLEND;
  if (!existsSync(blend)) {
    console.log(`[showcase] no ${blend}: build it first (node scripts/build.mjs)`);
    process.exit(2);
  }
  const t0 = Date.now();
  const args = ['-b', '--factory-startup', blend, '--python-exit-code', '1', '-P', join(ROOT, 'showcase', 'render_showcase.py'), '--', ...extra];
  const r = await new Promise((done) => {
    const c = spawn(findBlender(), args, { cwd: ROOT, env: childEnv(), windowsHide: true });
    let buf = '';
    const on = (d) => {
      buf += d.toString();
      let i;
      while ((i = buf.indexOf('\n')) >= 0) {
        const line = buf.slice(0, i).replace(/\r$/, '');
        buf = buf.slice(i + 1);
        if (/^\[showcase\]|Traceback|Error|^\s+File "/.test(line)) console.log(line);
      }
    };
    c.stdout.on('data', on);
    c.stderr.on('data', on);
    c.on('error', (e) => done({ code: 127, err: String(e) }));
    c.on('close', (k) => done({ code: k ?? 1 }));
  });
  if (r.code !== 0) {
    console.log(`[showcase] ${label} FAILED (exit ${r.code})`);
    process.exit(1);
  }
  console.log(`[showcase] ${label} done in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
}

async function render() {
  const preview = !!o.preview;
  const extra = ['--out', arg(o.out) ?? FRAMES_DIR, '--res', o.res ?? (preview ? '960x540' : '1920x1080'),
    '--samples', o.samples ?? (preview ? '8' : '32'), '--every', o.every ?? '1'];
  if (o.shots) extra.push('--shots', o.shots);
  if (o.full) extra.push('--full', o.full);
  if (o['skip-existing']) extra.push('--skip-existing');
  if (o.check) extra.push('--check');
  if (o.contact) extra.push('--contact', arg(o.contact));
  if (o.timeline) extra.push('--timeline', o.timeline === 'none' ? 'none' : arg(o.timeline));
  await driver(extra, o.check ? 'check' : 'render');
}

async function timeline() {
  await driver(['--timeline-only', '--timeline', arg(o.timeline) ?? TIMELINE], 'timeline');
}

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

function assembleCmd() {
  const tl = readTimeline(arg(o.timeline) ?? TIMELINE);
  if (tl.standin) {
    console.log('[showcase] a stand-in timeline: render first (node showcase/showcase.mjs render)');
    process.exit(2);
  }
  const sound = arg(o.sound) ?? MIX_FILE;
  const rec = join(STEMS_DIR, 'stems.json');
  if (!existsSync(sound)) {
    console.log(`[showcase] no ${sound}: run audio first`);
    process.exit(2);
  }
  if (!o.sound && (!existsSync(rec) || JSON.parse(readFileSync(rec, 'utf8')).timeline?.sha1 !== sha1(tl.file))) {
    console.log('[showcase] the sound bed was mixed for another timeline: run audio again (node showcase/showcase.mjs audio)');
    process.exit(2);
  }
  const t0 = Date.now();
  let r;
  try {
    r = assemble(tl, { framesDir: arg(o.frames) ?? FRAMES_DIR, sound, out: arg(o.out) ?? FILM_FILE });
  } catch (e) {
    console.log(`[showcase] assemble refused: ${e.message}`);
    process.exit(1);
  }
  const held = Object.entries(r.held).filter(([, v]) => v).map(([k, v]) => `${k} ${v}`);
  console.log(`[showcase] film ${r.frames} frames, ${r.seconds.toFixed(2)} s, ${(r.size / 1e6).toFixed(2)} MB in ${((Date.now() - t0) / 1000).toFixed(1)} s -> ${r.file}`
    + (held.length ? `\n[showcase] frames held (not rendered): ${held.join(', ')}` : ''));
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
  let points = null;
  for (const id of want) {
    let c;
    if (id === 'release-film' || id === 'release-sound') {
      points = points ?? await layoutPoints();
      const tl = await chooseTimeline(arg(o.timeline), { points });
      timelineKind = tl.standin ? 'stand-in' : 'render';
      c = id === 'release-film'
        ? await releaseFilm({ film, tl, framesDir: arg(o.frames) ?? FRAMES_DIR, preview: !!o.preview })
        : await releaseSound({ film, tl, points, stemsDir: arg(o.stems), allowStandin: !!o['allow-standin'] });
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

if (cmd === 'render') await render();
else if (cmd === 'timeline') await timeline();
else if (cmd === 'timeline-standin') await timelineStandin();
else if (cmd === 'audio') await audio();
else if (cmd === 'assemble') assembleCmd();
else if (cmd === 'check') await check();
else {
  console.log('usage: node showcase/showcase.mjs render|timeline|timeline-standin|audio|assemble|check [options] (see the top of this file)');
  process.exit(2);
}
