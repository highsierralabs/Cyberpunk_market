// The sound bed of the showcase film (T10 M1): five layers, a level model that follows the
// camera along the alley, the stems and the mix.
//
// Adapted from Cyberpunk_building (MIT), showcase/showcase.mjs (its `audio` step: layers cut
// from credited recordings, filtered, levelled to a loudness, mixed to -19 LUFS under a
// limiter, faded in and out), 2026-12-14. New here: the levels come from each frame's camera
// position in the film's timeline (architecture.md §3 "The film", D-09), the mix is summed in
// Node so that the stems add up to it exactly, and the club is reverberated by a room
// response made here.
//
// The layers (`LAYERS`) and their recordings are credited in showcase/audio/CREDITS.md. The
// level model (`MODEL`, `levelAt`): x is the camera's place along the alley (0 the street
// end, 96 the club's front).
//   rain, murmur   steady, but masked by the club near it: -dip times the club's level as a
//                  gain (-4.9 dB on the club shot, -3.3 on groups, -0.6 to -1.4 elsewhere)
//   traffic        -20 log10(1 + d / d0), d = max(0, x - 0), floored
//   club           the same with d = max(0, 96 - x)
//   cooking        the loudest cooktop at the camera: kind's own level - 20 log10(1 + d / d0),
//                  d the 3-D distance to the cooktop (layout.COOKTOPS), floored
// Across a dissolve the level moves linearly in dB from the outgoing shot's to the incoming
// shot's, as the picture does. Each layer's recording is first levelled to `lufs` (its
// loudness at 0 dB of the model); the sum is then levelled to TARGET_LUFS.
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT, blenderScript } from '../scripts/lib/blender.mjs';
import {
  CHANNELS, RATE, bandRmsDb, decode, ffmpeg, loudness, peakDb, rmsDb, sha1, writeWav, BAND_LOW, BAND_HIGH,
} from './sound.mjs';

export const AUDIO_DIR = join(ROOT, 'showcase', 'audio');
export const OUT_DIR = join(ROOT, 'showcase', 'out');
export const STEMS_DIR = join(OUT_DIR, 'stems');
export const WORK_DIR = join(OUT_DIR, 'work');
export const MIX_FILE = join(OUT_DIR, 'sound_bed.wav');
export const TIMELINE = join(ROOT, 'showcase', 'timeline.json');
export const STANDIN = join(OUT_DIR, 'timeline_standin.json');

/** Loudness of the finished sound (integrated, LUFS) and its ceiling (true peak, dBTP). */
export const TARGET_LUFS = -19;
export const TRUE_PEAK_MAX = -1.0;
/** The limiter's ceiling on sample peaks (dBFS), below the true-peak ceiling. */
export const LIMIT_DB = -2.0;
/** Fades of the sound: in at the start, out over the film's last second (its fade to black). */
export const FADE_IN = 1.0;
export const FADE_OUT = 1.0;

/** The five layers. Each source: a file in showcase/audio, the stretch of it used (`from`,
 *  `to`, seconds), where the layer starts in that stretch (`offset`), a crossfade (`xfade`)
 *  where the stretch repeats when the film is longer, and its level in the layer (`gain`). */
export const LAYERS = [
  {
    id: 'rain', lufs: -25, filters: 'highpass=f=90',
    note: 'steady; the recording is made to loop (45 s), so it repeats end to start',
    sources: [{ file: 'rain-loopable-3.ogg', from: 0, to: 45, offset: 1.0, xfade: 0, gain: 0 }],
  },
  {
    id: 'murmur', lufs: -27, filters: 'highpass=f=160,lowpass=f=6000',
    note: 'steady; an indoor cafe heard as an outdoor crowd: the room boom and the top cut',
    sources: [{ file: 'cafe-ambiance_465-555s.ogg', from: 0.5, to: 89.5, offset: 0, xfade: 0, gain: 0 }],
  },
  {
    id: 'cooking', lufs: -16.5, filters: 'highpass=f=120,lowpass=f=12000', crest: 12,
    note: 'a wok stir-fry over a barbecue sizzle, each repeating with a 1.5 s crossfade; the spatula clicks held to 12 dB over the layer loudness',
    sources: [
      { file: 'stir-frying-ch412.mp3', from: 0.6, to: 58.8, offset: 0, xfade: 1.5, gain: 0 },
      { file: 'barbecue.ogg', from: 12.5, to: 55.5, offset: 20, xfade: 1.5, gain: -4 },
    ],
  },
  {
    id: 'traffic', lufs: -23, crest: 14,
    filters: 'highpass=f=70,lowpass=f=4000,acompressor=threshold=0.001:ratio=4:attack=200:release=1500:knee=4',
    note: 'distant: the top above 4 kHz cut (the close raindrops softened); passing cars evened by a slow compressor (ratio 4 over -60 dBFS), clicks held to 14 dB over the layer loudness',
    sources: [{ file: 'urban-street-rainy-afternoon_20-105s.flac', from: 0, to: 85, offset: 0, xfade: 0, gain: 0 }],
  },
  {
    id: 'club', lufs: -9, room: true,
    filters: 'highpass=f=35,dynaudnorm=f=500:g=9:p=0.5:m=20,volume=12dB,asoftclip=type=tanh,volume=-12dB,lowpass=f=300,lowpass=f=300',
    note: 'heard through walls (v1.0.1, after the operator heard no thump in v1.0.0): the song\'s sections evened over about 5 s, '
      + 'the kick given harmonics by a soft clip so that small speakers carry it, low-passed at 300 Hz (24 dB an octave), a short '
      + 'room (RT60 0.45 s). The stretch repeats every 158 beats (83.057 s at 114.14 a minute) with a 0.9 s crossfade, starting '
      + '34.057 s in, so that its kick-forward opening plays from film 49.0 s, under the groups and club shots',
    sources: [{ file: 'slampe-synthwave-house_57-141s.flac', from: 0, to: 83.9574, offset: 34.0574, xfade: 0.9, gain: 0 }],
  },
];

export const MODEL = {
  rain: { kind: 'under-club', dip: 11 },
  murmur: { kind: 'under-club', dip: 11 },
  traffic: { kind: 'from-x0', d0: 6, floor: -26 },
  club: { kind: 'from-x1', d0: 6, floor: -26 },
  cooking: {
    kind: 'cooktops', d0: 2, floor: -20,
    kinds: { wok: 0, grill: 0, griddle: -2, fryer: -2, pot: -6, steamer: -6, kettle: -10 },
  },
};

/** The club's room: the direct sound, then a decaying noise tail 6 dB above it in energy. */
export const ROOM = { rt60: 0.45, length: 0.6, predelay: 0.012, tailOverDirectDb: 6, seed: 20261214 };

// ---------------------------------------------------------------------------- the layout

/** The layout's places (alley ends, cooktops, stills, film frame counts), read from the
 *  frozen layout by showcase/layout_points.py in a headless Blender. */
export async function layoutPoints() {
  const out = join(WORK_DIR, 'layout_points.json');
  mkdirSync(WORK_DIR, { recursive: true });
  const r = await blenderScript(join(ROOT, 'showcase', 'layout_points.py'), ['--out', out], { echo: false });
  if (r.code !== 0 || !existsSync(out)) throw new Error('showcase/layout_points.py failed: ' + r.out.slice(-600));
  return JSON.parse(readFileSync(out, 'utf8'));
}

// ---------------------------------------------------------------------------- the timeline

const r3 = (v) => Math.round(v * 1000) / 1000;

/** A stand-in for the render driver's timeline (T10 M1): every shot's camera held at its
 *  still's rough place (layout.STILLS); the closing shot held 12 m short of the hero's
 *  target along its line of sight under its dissolve, pulled back to the hero over 6 s
 *  (smoothstep), then held to the end. Same shape as the render driver's. */
export function standinTimeline(points) {
  const { fps, shot, dissolve, close } = points.film;
  const PULL = 6 * fps;
  const STANDOFF = 12;
  const shots = [];
  let start = 1;
  points.stills.forEach((s, k) => {
    const last = k === points.stills.length - 1;
    const frames = last ? close : shot;
    let camera;
    let note;
    if (!last) {
      camera = Array.from({ length: frames }, () => s.location.map(r3));
      note = 'stand-in: held at the still\'s rough place';
    } else {
      const d = s.target.map((v, i) => v - s.location[i]);
      const len = Math.hypot(...d);
      const from = s.target.map((v, i) => v - (d[i] / len) * STANDOFF);
      camera = Array.from({ length: frames }, (_, i) => {
        if (i < dissolve) return from.map(r3);
        const u = Math.min(1, (i - dissolve + 1) / PULL);
        const e = u * u * (3 - 2 * u);
        return from.map((v, j) => r3(v + (s.location[j] - v) * e));
      });
      note = `stand-in: ${STANDOFF} m short of the hero's target under the dissolve, pulled back over ${PULL} frames, held`;
    }
    shots.push({ name: s.name, start, frames, note, camera });
    start += frames - dissolve;
  });
  return {
    fps, dissolve, res: [1920, 1080], standin: true,
    source: 'stand-in from layout.STILLS (showcase.mjs timeline-standin); the render driver replaces it',
    shots,
  };
}

/** Read and check a timeline; adds `total` (frames) and `seconds`. */
export function readTimeline(file) {
  const t = JSON.parse(readFileSync(file, 'utf8'));
  const bad = (why) => { throw new Error(`timeline ${file}: ${why}`); };
  if (!(t.fps > 0) || !(t.dissolve >= 0) || !Array.isArray(t.shots) || !t.shots.length) bad('needs fps, dissolve and shots');
  t.shots.forEach((s, k) => {
    if (typeof s.name !== 'string' || !(s.frames > 0) || !(s.start >= 1)) bad(`shot ${k} needs name, start, frames`);
    if (!Array.isArray(s.camera) || s.camera.length !== s.frames) bad(`shot ${s.name}: camera needs one [x, y, z] a frame (${s.frames})`);
    if (s.camera.some((p) => !Array.isArray(p) || p.length !== 3 || p.some((v) => !Number.isFinite(v)))) bad(`shot ${s.name}: a camera position is not [x, y, z]`);
    if (k > 0 && s.start !== t.shots[k - 1].start + t.shots[k - 1].frames - t.dissolve) bad(`shot ${s.name} does not start ${t.dissolve} frames before the previous one ends`);
  });
  const last = t.shots[t.shots.length - 1];
  t.total = last.start + last.frames - 1;
  t.seconds = t.total / t.fps;
  t.file = file;
  t.sha1 = sha1(file);
  t.standin = t.standin === true;
  return t;
}

/** The timeline to use: the one named, else showcase/timeline.json, else the stand-in
 *  (written again from the layout each time, the same bytes while the layout is the same). */
export async function chooseTimeline(named, { points } = {}) {
  if (named) return readTimeline(named);
  if (existsSync(TIMELINE)) return readTimeline(TIMELINE);
  writeStandin(points ?? await layoutPoints(), STANDIN);
  return readTimeline(STANDIN);
}

export function writeStandin(points, file) {
  mkdirSync(join(file, '..'), { recursive: true });
  writeFileSync(file, JSON.stringify(standinTimeline(points), null, 1) + '\n');
}

// ---------------------------------------------------------------------------- the level model

/** A layer's level (dB) for a camera at p = [x, y, z]. */
export function levelAt(id, p, points) {
  const m = MODEL[id];
  const fall = (d, d0) => -20 * Math.log10(1 + Math.max(0, d) / d0);
  if (m.kind === 'steady') return 0;
  // Masked by the club: down by `dip` dB times the club's own level as a gain (1 at its door).
  if (m.kind === 'under-club') return -m.dip * 10 ** (levelAt('club', p, points) / 20);
  if (m.kind === 'from-x0') return Math.max(m.floor, fall(p[0] - points.alley.x0, m.d0));
  if (m.kind === 'from-x1') return Math.max(m.floor, fall(points.alley.x1 - p[0], m.d0));
  if (m.kind === 'cooktops') {
    let best = -Infinity;
    for (const c of points.cooktops) {
      const d = Math.hypot(p[0] - c.pos[0], p[1] - c.pos[1], p[2] - c.pos[2]);
      best = Math.max(best, (m.kinds[c.kind] ?? 0) + fall(d, m.d0));
    }
    return Math.max(m.floor, best);
  }
  throw new Error(`no model for ${id}`);
}

/** Which shots are on screen at a timeline frame (1-based), with their picture weights. */
export function onScreen(tl, f) {
  const act = tl.shots.map((s, k) => ({ s, k })).filter(({ s }) => f >= s.start && f <= s.start + s.frames - 1);
  if (act.length === 1) return [{ ...act[0], w: 1 }];
  const [a, b] = act;
  const w = (f - b.s.start + 0.5) / tl.dissolve;
  return [{ ...a, w: 1 - w }, { ...b, w }];
}

/** A layer's level (dB) at every timeline frame: index f - 1. */
export function framesDb(id, tl, points) {
  const out = new Float64Array(tl.total);
  for (let f = 1; f <= tl.total; f++) {
    let db = 0;
    for (const { s, w } of onScreen(tl, f)) db += w * levelAt(id, s.camera[f - s.start], points);
    out[f - 1] = db;
  }
  return out;
}

/** Each shot's span on screen alone (frames, inclusive), and the camera's median x there. */
export function soloSpans(tl) {
  const n = tl.shots.length;
  return tl.shots.map((s, k) => {
    const a = s.start + (k > 0 ? tl.dissolve : 0);
    const b = s.start + s.frames - 1 - (k < n - 1 ? tl.dissolve : 0);
    const xs = s.camera.slice(a - s.start, b - s.start + 1).map((p) => p[0]).sort((u, v) => u - v);
    return { name: s.name, a, b, x: xs[Math.floor(xs.length / 2)] };
  });
}

/** Power mean (dB) of a level series over frames [a, b] (1-based, inclusive). */
export function powerMeanDb(db, a, b) {
  let s = 0;
  for (let f = a; f <= b; f++) s += 10 ** (db[f - 1] / 10);
  return 10 * Math.log10(s / (b - a + 1));
}

/** Per-sample linear gain from per-frame dB (linear in dB between frame centres). */
function gainAt(db, fps, i) {
  const x = (i / RATE) * fps - 0.5;
  const k = Math.max(0, Math.min(db.length - 1, Math.floor(x)));
  const k1 = Math.min(db.length - 1, k + 1);
  const u = Math.max(0, Math.min(1, x - k));
  return 10 ** ((db[k] + (db[k1] - db[k]) * u) / 20);
}

// ---------------------------------------------------------------------------- building a layer

/** The stretch of a source the film needs: n sample frames from `offset` into the stretch
 *  repeated end to start (with an equal-power crossfade of `xfade` seconds). */
function assemble(src, n) {
  const seg = decode(join(AUDIO_DIR, src.file), { ss: src.from, t: src.to - src.from });
  const L = seg.length / CHANNELS;
  const X = Math.round((src.xfade ?? 0) * RATE);
  const P = L - X;
  const off = Math.round((src.offset ?? 0) * RATE);
  const out = new Float32Array(n * CHANNELS);
  const g = 10 ** ((src.gain ?? 0) / 20);
  let repeats = 0;
  for (let i = 0; i < n; i++) {
    const p = off + i;
    const k = Math.floor(p / P);
    const q = p - k * P;
    repeats = Math.max(repeats, k);
    for (let c = 0; c < CHANNELS; c++) {
      let v;
      if (k >= 1 && q < X) {
        const th = ((q + 0.5) / X) * (Math.PI / 2);
        v = seg[(q + P) * CHANNELS + c] * Math.cos(th) + seg[q * CHANNELS + c] * Math.sin(th);
      } else v = seg[q * CHANNELS + c];
      out[i * CHANNELS + c] = v * g;
    }
  }
  return { data: out, seconds: L / RATE, repeats };
}

/** The club's room response: a stereo impulse response written as a WAV file. */
function writeRoom(file) {
  const n = Math.round(ROOM.length * RATE);
  const pre = Math.round(ROOM.predelay * RATE);
  const ir = new Float32Array(n * CHANNELS);
  let seed = ROOM.seed >>> 0;
  const rnd = () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296 * 2 - 1;
  };
  let e = 0;
  const tail = new Float32Array(n * CHANNELS);
  for (let i = pre; i < n; i++) {
    const env = 10 ** ((-60 * ((i - pre) / RATE) / ROOM.rt60) / 20);
    for (let c = 0; c < CHANNELS; c++) {
      const v = rnd() * env;
      tail[i * CHANNELS + c] = v;
      e += v * v;
    }
  }
  const k = Math.sqrt((CHANNELS * 10 ** (ROOM.tailOverDirectDb / 10)) / e);
  for (let i = 0; i < tail.length; i++) ir[i] = tail[i] * k;
  for (let c = 0; c < CHANNELS; c++) ir[c] = 1;
  writeWav(file, ir);
}

/** One layer: assembled, filtered (and given the room), levelled to its `lufs`. */
function buildLayer(L, n) {
  const parts = L.sources.map((s) => assemble(s, n));
  const raw = new Float32Array(n * CHANNELS);
  for (const p of parts) for (let i = 0; i < raw.length; i++) raw[i] += p.data[i];
  const rawFile = join(WORK_DIR, `${L.id}_raw.wav`);
  const filtFile = join(WORK_DIR, `${L.id}_filtered.wav`);
  writeWav(rawFile, raw);
  if (L.room) {
    const ir = join(WORK_DIR, 'club_room_ir.wav');
    writeRoom(ir);
    ffmpeg(['-y', '-i', rawFile, '-i', ir, '-filter_complex',
      `[0:a]${L.filters}[f];[f][1:a]afir=dry=1:wet=1:gtype=none:irnorm=-1[o]`, '-map', '[o]', '-c:a', 'pcm_f32le', filtFile]);
  } else {
    ffmpeg(['-y', '-i', rawFile, '-af', L.filters, '-c:a', 'pcm_f32le', filtFile]);
  }
  const m = loudness(filtFile);
  const cal = L.lufs - m.I;
  // A layer with a `crest` has its peaks held to that many dB over its loudness (a limiter
  // after the levelling gain); the others are only levelled.
  let data;
  if (L.crest) {
    const limFile = join(WORK_DIR, `${L.id}_limited.wav`);
    ffmpeg(['-y', '-i', filtFile, '-af', `volume=${cal.toFixed(3)}dB,alimiter=limit=${(10 ** ((L.lufs + L.crest) / 20)).toFixed(5)}`
      + ':level=0:latency=1:attack=1:release=60', '-c:a', 'pcm_f32le', limFile]);
    data = decode(limFile);
  } else {
    data = decode(filtFile);
  }
  const out = new Float32Array(n * CHANNELS);
  out.set(data.subarray(0, Math.min(data.length, out.length)));
  const k = L.crest ? 1 : 10 ** (cal / 20);
  for (let i = 0; i < out.length; i++) out[i] *= k;
  return {
    data: out, measured: m.I, cal, rawFile, filtFile,
    sources: L.sources.map((s, i) => ({ file: s.file, stretch: [s.from, s.to], seconds: parts[i].seconds, repeats: parts[i].repeats })),
  };
}

// ---------------------------------------------------------------------------- the mix

/** Mix the bed for a timeline: stems in STEMS_DIR, the mix in `out`, a record in
 *  STEMS_DIR/stems.json. Prints what it measured; returns the record. */
export async function mix(tl, points, { out = MIX_FILE, stemsDir = STEMS_DIR, log = console.log, keepWork = false } = {}) {
  mkdirSync(WORK_DIR, { recursive: true });
  mkdirSync(stemsDir, { recursive: true });
  const n = Math.round(tl.seconds * RATE);
  log(`[showcase] timeline ${tl.standin ? 'STAND-IN ' : ''}${tl.file}: ${tl.shots.length} shots, ${tl.total} frames, ${tl.seconds.toFixed(2)} s`);
  const spans = soloSpans(tl);
  const layers = [];
  const flat = {};
  for (const L of LAYERS) {
    const b = buildLayer(L, n);
    // Each layer's own level, second by second, before its envelope (the check reads it).
    flat[L.id] = [];
    for (let t = 0; t + 1 <= tl.seconds + 1e-9; t += 1) flat[L.id].push(rmsDb(b.data, t * RATE, (t + 1) * RATE));
    const db = framesDb(L.id, tl, points);
    for (let i = 0; i < n; i++) {
      const g = gainAt(db, tl.fps, i);
      b.data[i * 2] *= g;
      b.data[i * 2 + 1] *= g;
    }
    layers.push({ L, ...b, db });
    log(`[showcase] ${L.id.padEnd(8)} ${b.sources.map((s) => `${s.file} ${s.stretch[0]}-${s.stretch[1]} s${s.repeats ? ` (repeats ${s.repeats}x)` : ''}`).join(' + ')}; `
      + `${b.measured.toFixed(1)} LUFS filtered -> ${L.lufs} (${b.cal >= 0 ? '+' : ''}${b.cal.toFixed(1)} dB)`);
  }
  // The fades, then the level of the whole.
  const fade = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const t = i / RATE;
    const a = Math.min(1, t / FADE_IN);
    const z = Math.min(1, (tl.seconds - t) / FADE_OUT);
    fade[i] = Math.max(0, Math.min(a, z));
  }
  const sum = new Float32Array(n * CHANNELS);
  for (const l of layers) for (let i = 0; i < n; i++) {
    sum[i * 2] += l.data[i * 2] * fade[i];
    sum[i * 2 + 1] += l.data[i * 2 + 1] * fade[i];
  }
  const preFile = join(WORK_DIR, 'premix.wav');
  writeWav(preFile, sum);
  const pre = loudness(preFile);
  const gain = TARGET_LUFS - pre.I;
  const G = 10 ** (gain / 20);
  // The stems as they are in the mix: levelled, enveloped, faded, and given the mix's gain.
  const stems = {};
  const final = new Float32Array(n * CHANNELS);
  for (const l of layers) {
    for (let i = 0; i < n; i++) {
      l.data[i * 2] *= fade[i] * G;
      l.data[i * 2 + 1] *= fade[i] * G;
      final[i * 2] += l.data[i * 2];
      final[i * 2 + 1] += l.data[i * 2 + 1];
    }
    const f = join(stemsDir, `${l.L.id}.wav`);
    writeWav(f, l.data);
    stems[l.L.id] = { file: `${l.L.id}.wav`, lufs: l.L.lufs, cal: +l.cal.toFixed(3), filters: l.L.filters, room: !!l.L.room, sources: l.sources };
  }
  const sumFile = join(WORK_DIR, 'sum.wav');
  writeWav(sumFile, final);
  const peakBefore = peakDb(final);
  ffmpeg(['-y', '-i', sumFile, '-af', `alimiter=limit=${(10 ** (LIMIT_DB / 20)).toFixed(5)}:level=0:latency=1:attack=5:release=50`,
    '-c:a', 'pcm_s24le', '-ar', String(RATE), out]);
  const m = loudness(out);
  log(`[showcase] mix: premix ${pre.I.toFixed(2)} LUFS, gain ${gain.toFixed(2)} dB; sample peak before the limiter ${peakBefore.toFixed(2)} dBFS `
    + `(limit ${LIMIT_DB}); final ${m.I.toFixed(2)} LUFS, LRA ${m.LRA.toFixed(1)} LU, true peak ${m.tp.toFixed(2)} dBTP -> ${out}`);
  // The model's levels by shot, for the record and the log.
  const byShot = spans.map((s) => {
    const row = { shot: s.name, frames: [s.a, s.b], x: +s.x.toFixed(2) };
    for (const l of layers) row[l.L.id] = +powerMeanDb(l.db, s.a, s.b).toFixed(2);
    return row;
  });
  const record = {
    schema: 'cpm-sound-stems/1',
    timeline: { file: tl.file.startsWith(ROOT) ? tl.file.slice(ROOT.length + 1).split('\\').join('/') : 'given', sha1: tl.sha1, standin: tl.standin, seconds: tl.seconds },
    rate: RATE, channels: CHANNELS, target_lufs: TARGET_LUFS, gain_db: +gain.toFixed(3),
    fade_in: FADE_IN, fade_out: FADE_OUT, limit_db: LIMIT_DB, peak_before_limit_db: +peakBefore.toFixed(2),
    model: MODEL, room: ROOM, stems, model_by_shot: byShot,
    flat_1s: {
      note: 'each layer levelled and given the mix gain, before its envelope and the fades: RMS dBFS of each 1 s from 0 s',
      ...Object.fromEntries(Object.entries(flat).map(([k, v]) => [k, v.map((x) => +(x + gain).toFixed(3))])),
    },
    mix: { file: out.startsWith(ROOT) ? out.slice(ROOT.length + 1).split('\\').join('/') : 'given', lufs: m.I, lra: m.LRA, true_peak: m.tp, sha1: sha1(out) },
    club_bands: Object.fromEntries(Object.entries(clubBands()).map(([k, v]) => [k, +v.toFixed(2)])),
  };
  writeFileSync(join(stemsDir, 'stems.json'), JSON.stringify(record, null, 1) + '\n');
  // The work files are large (about 31 MB a layer and stage): kept only when asked.
  if (!keepWork) {
    for (const f of readdirSync(WORK_DIR)) if (f.endsWith('.wav') && f !== 'club_room_ir.wav') rmSync(join(WORK_DIR, f));
  }
  return { record, layers, spans };
}

/** The club's low end (dB in the band below about 150 Hz) as cut, through its high- and
 *  low-pass filters alone (no compressor, no room), and through the whole chain before the
 *  levelling gain; and its levels above about 1 kHz. */
export function clubBands() {
  const raw = join(WORK_DIR, 'club_raw.wav');
  const filt = join(WORK_DIR, 'club_filtered.wav');
  const club = LAYERS.find((l) => l.id === 'club');
  const passes = club.filters.split(',').filter((f) => /^(high|low)pass=/.test(f)).join(',');
  return {
    rawLow: bandRmsDb(raw, BAND_LOW), filtLow: bandRmsDb(filt, BAND_LOW),
    lowPassedLow: bandRmsDb(raw, `${passes},${BAND_LOW}`),
    rawAll: bandRmsDb(raw), filtAll: bandRmsDb(filt), filtHigh: bandRmsDb(filt, BAND_HIGH), rawHigh: bandRmsDb(raw, BAND_HIGH),
  };
}

export { rmsDb };
