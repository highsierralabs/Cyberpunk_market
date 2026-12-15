// The film check's sound cases (architecture.md §6, R9): `release-sound` and `sound-credits`.
//
// release-sound reads the film's sound and the mix's stems (showcase/out/stems, written by
// `showcase.mjs audio` with stems.json): the film's sound is AAC 48 kHz stereo the
// timeline's length, at TARGET_LUFS +/- 1 with a true peak at most TRUE_PEAK_MAX, with no
// silence of 0.3 s between the fades; the stems were mixed from this timeline and add up to
// the film's sound; every stem is present under every shot; each stem's level by shot
// follows the level model; the traffic is louder on the street-end shots than on the club-end
// shots and the club the other way round; the cooking is louder on the shots nearest the
// cooktops than on the groups and club shots, read from the stem without the level model; the
// club's low end is present and its top cut; and on the club-end shots the club's beat is
// heard: it carries a share of the film sound's swings, in a band small speakers play.
//
// sound-credits reads showcase/audio and its CREDITS.md: every recording there has one row
// with an allowed licence, a source page and the SHA-1 of the file kept, and every recording
// the mix uses is there.
//
// New in this build (T10 M1). The thresholds are in SOUND; why each is what it is, is in
// plans/T10-film.md, Decision log.
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import {
  AUDIO_DIR, FADE_IN, FADE_OUT, LAYERS, STEMS_DIR, TARGET_LUFS, TRUE_PEAK_MAX, framesDb, powerMeanDb, soloSpans,
} from './mix.mjs';
import {
  BAND_HIGH, BAND_LOW, CHANNELS, RATE, bandRmsDb, decode, loudness, probe, quietStretches, rmsDb, sha1, silences,
} from './sound.mjs';

export const SOUND = {
  lufsTol: 1.0,
  durationTol: 0.05,
  silenceDb: -50,
  silenceS: 0.3,
  stemPresentDb: -70,
  levelTolDb: 1.0,
  endsMarginDb: 6.0,
  streetEndX: 24,
  clubEndX: 72,
  clubLowShareDb: -3,
  clubHighShareDb: -30,
  matchTolDb: 0.5,
  // cooking-near-cooktops (planted-fault gaps, 2026-12-15, plans/T10-film.md): the cooking stem
  // as written, on the shots nearest the cooktops against the groups and club shots. At 8f130ba
  // the near shots were 6.4 dB louder on average and the quietest 2.7 dB over the loudest far
  // one; with cooking's distance taken to mirrored cooktops (F12) -7.8 and -12.9 dB.
  cookNear: ['wok', 'noodle_bar', 'grill_smoke'],
  cookFar: ['groups', 'club'],
  cookMarginDb: 3.0,
  // club-beat (v1.0.1, after the operator listened, 2026-12-15, plans/T10-film.md): on each
  // club-end shot the club's beat carries at least clubBeatShare of the film sound's envelope
  // modulation, and the club stem in clubBand is within clubBandTolDb of the film's sound
  // there. v1.0.0 (a sub-bass drone the operator could not hear): 7 to 10% and 16 to 20 dB.
  clubBeatShare: 0.25,
  clubBeatRange: [1.5, 3.0],
  clubBand: 'highpass=f=250,highpass=f=250,highpass=f=250,highpass=f=250,lowpass=f=500,lowpass=f=500,lowpass=f=500,lowpass=f=500',
  clubBandTolDb: 8.0,
};

const ALLOWED = ['CC0 1.0', 'Public domain', 'Public Domain Mark 1.0', 'CC BY 3.0', 'CC BY 4.0'];
const REFUSED = /\b(SA|NC|ND)\b|share-?alike|non-?commercial|no-?deriv/i;

const f1 = (v) => (Number.isFinite(v) ? v.toFixed(1) : String(v));

function finish(id, parts, qualifications) {
  const failed = parts.filter((p) => !p.pass);
  for (const p of parts) console.log(`[showcase]    ${p.pass ? 'ok  ' : 'FAIL'} ${id} / ${p.name}: ${p.note}`);
  const note = failed.length
    ? `${failed.length} of ${parts.length} parts failed: ${failed.map((p) => `${p.name} (${p.note})`).join('; ')}`
    : `${parts.length} parts pass: ${parts.map((p) => p.name).join(', ')}`;
  return { id, outcome: failed.length ? 'fail' : 'pass', note, qualifications };
}

/** Whole seconds inside a shot's solo span and outside the fades: [{t0, f0, f1}] (seconds
 *  from the film's start, 1-based frames). */
function shotWindows(span, tl) {
  const out = [];
  const lo = Math.max((span.a - 1) / tl.fps, FADE_IN);
  const hi = Math.min(span.b / tl.fps, tl.seconds - FADE_OUT);
  for (let t = Math.ceil(lo - 1e-9); t + 1 <= hi + 1e-9; t += 1) {
    out.push({ t0: t, f0: Math.round(t * tl.fps) + 1, f1: Math.round((t + 1) * tl.fps) });
  }
  return out;
}

const median = (a) => {
  const s = [...a].sort((x, y) => x - y);
  return s.length ? (s.length % 2 ? s[(s.length - 1) / 2] : (s[s.length / 2 - 1] + s[s.length / 2]) / 2) : Number.NaN;
};

/** The part `cooking-near-cooktops`: [name, pass, note]. Each shot's level is the power mean
 *  of the cooking stem's 1 s RMS over the whole seconds of the frames where it is alone on
 *  screen (its frames less the dissolves, read from the timeline's shots), outside the fades.
 *  Every SOUND.cookNear shot must be over every SOUND.cookFar shot, and their power means
 *  apart by SOUND.cookMarginDb. */
export function cookingNearCooktops(cooking, tl) {
  const name = 'cooking-near-cooktops';
  const n = tl.shots.length;
  const lv = {};
  tl.shots.forEach((s, k) => {
    const span = { a: s.start + (k > 0 ? tl.dissolve : 0), b: s.start + s.frames - 1 - (k < n - 1 ? tl.dissolve : 0) };
    const ws = shotWindows(span, tl);
    if (!ws.length) return;
    const e = ws.reduce((acc, w) => acc + 10 ** (rmsDb(cooking, w.t0 * RATE, (w.t0 + 1) * RATE) / 10), 0);
    lv[s.name] = 10 * Math.log10(e / ws.length);
  });
  const absent = [...SOUND.cookNear, ...SOUND.cookFar].filter((k) => lv[k] === undefined);
  if (absent.length) return [name, false, `no shot ${absent.join(', ')} alone on screen in the timeline`];
  const pm = (names) => 10 * Math.log10(names.reduce((a, k) => a + 10 ** (lv[k] / 10), 0) / names.length);
  const order = Math.min(...SOUND.cookNear.map((k) => lv[k])) - Math.max(...SOUND.cookFar.map((k) => lv[k]));
  const mean = pm(SOUND.cookNear) - pm(SOUND.cookFar);
  const fmt = (names) => names.map((k) => `${k} ${f1(lv[k])}`).join(', ');
  return [name, order > 0 && mean >= SOUND.cookMarginDb,
    `cooking stem (dBFS) near the cooktops ${fmt(SOUND.cookNear)}; at the club end ${fmt(SOUND.cookFar)}: `
    + `${f1(mean)} dB louder near them on average (at least ${SOUND.cookMarginDb}), the quietest near shot ${f1(order)} dB over the loudest far one (over 0)`];
}

export async function releaseSound({ film, tl, points, stemsDir = STEMS_DIR, allowStandin = false }) {
  const id = 'release-sound';
  const parts = [];
  const quals = [];
  const add = (name, pass, note) => parts.push({ name, pass, note });
  if (tl.standin) {
    if (allowStandin) quals.push('the timeline is the stand-in from layout.STILLS, not the render driver\'s');
    else add('timeline', false, 'the timeline is the stand-in from layout.STILLS; the render driver\'s showcase/timeline.json is needed (or --allow-standin)');
  }
  // The film's sound stream.
  const p = probe(film);
  const au = p?.streams?.find((s) => s.codec_type === 'audio');
  if (!au) {
    add('film-sound', false, p ? 'the film has no sound stream' : 'the film cannot be read');
    return finish(id, parts, quals);
  }
  const dur = Number(au.duration);
  add('film-sound', au.codec_name === 'aac' && Number(au.sample_rate) === 48000 && au.channels === 2
    && Math.abs(dur - tl.seconds) <= SOUND.durationTol,
  `${au.codec_name} ${au.sample_rate} Hz ${au.channels} ch, ${f1(dur)} s against the timeline's ${tl.seconds.toFixed(2)} s`);
  const L = loudness(film, { stream: '0:a' });
  add('loudness', Math.abs(L.I - TARGET_LUFS) <= SOUND.lufsTol && L.tp <= TRUE_PEAK_MAX,
    `${L.I.toFixed(2)} LUFS (target ${TARGET_LUFS} +/- ${SOUND.lufsTol}), true peak ${L.tp.toFixed(2)} dBTP (at most ${TRUE_PEAK_MAX})`);
  const gaps = silences(film, { noise: SOUND.silenceDb, d: SOUND.silenceS, t0: FADE_IN, t1: tl.seconds - FADE_OUT, stream: '0:a' });
  add('continuous', gaps.length === 0, gaps.length
    ? `silence (below ${SOUND.silenceDb} dB for ${SOUND.silenceS} s or more) at ${gaps.map((g) => `${g.start.toFixed(2)}-${Number.isFinite(g.end) ? g.end.toFixed(2) : 'end'} s`).join(', ')}`
    : `no silence of ${SOUND.silenceS} s or more below ${SOUND.silenceDb} dB between the fades (${FADE_IN} s to ${(tl.seconds - FADE_OUT).toFixed(2)} s)`);
  // The stems and their record.
  const recFile = join(stemsDir, 'stems.json');
  if (!existsSync(recFile)) {
    add('stems', false, `no ${'stems.json'} in the stems folder: run node showcase/showcase.mjs audio`);
    return finish(id, parts, quals);
  }
  const rec = JSON.parse(readFileSync(recFile, 'utf8'));
  add('stems-timeline', rec.timeline?.sha1 === tl.sha1,
    rec.timeline?.sha1 === tl.sha1 ? `mixed from this timeline (SHA-1 ${tl.sha1.slice(0, 12)})` : 'the stems were mixed from another timeline: run audio again');
  const n = Math.round(tl.seconds * RATE);
  const stems = {};
  const missing = [];
  for (const Lr of LAYERS) {
    const f = join(stemsDir, `${Lr.id}.wav`);
    if (!existsSync(f)) { missing.push(Lr.id); continue; }
    stems[Lr.id] = decode(f);
  }
  const lengths = Object.entries(stems).map(([k, d]) => [k, d.length / CHANNELS]);
  const badLen = lengths.filter(([, m]) => Math.abs(m - n) > RATE * 0.01);
  add('stems-present', !missing.length && !badLen.length,
    missing.length ? `missing: ${missing.join(', ')}`
      : badLen.length ? `wrong length: ${badLen.map(([k, m]) => `${k} ${(m / RATE).toFixed(2)} s`).join(', ')}`
        : `${LAYERS.length} stems (${LAYERS.map((x) => x.id).join(', ')}), each ${tl.seconds.toFixed(2)} s`);
  if (missing.length) return finish(id, parts, quals);
  // The stems add up to the film's sound, second by second. (AAC does not keep the waveform of
  // noise-like sound: the difference of the waveforms was 13.6 dB under the mix on a correct
  // film, so the levels are compared, not the samples.)
  const filmPcm = decode(film, { stream: '0:a' });
  const sum = new Float32Array(n * CHANNELS);
  for (const d of Object.values(stems)) for (let i = 0; i < Math.min(sum.length, d.length); i++) sum[i] += d[i];
  let worst = 0;
  let worstT = 0;
  for (let t = FADE_IN; t + 1 <= tl.seconds - FADE_OUT; t += 1) {
    const r = Math.abs(rmsDb(filmPcm, t * RATE, (t + 1) * RATE) - rmsDb(sum, t * RATE, (t + 1) * RATE));
    if (!(r <= worst)) { worst = r; worstT = t; }
  }
  add('stems-match-the-film', worst <= SOUND.matchTolDb,
    `the film's sound and the stems' sum differ by up to ${worst.toFixed(2)} dB in a 1 s window between the fades (at ${worstT.toFixed(0)} s; at most ${SOUND.matchTolDb} dB)`);
  // Present under every shot: no 1 s window between the fades below the floor, no quiet stretch.
  const absent = [];
  for (const [k, d] of Object.entries(stems)) {
    let low = Infinity;
    for (let t = FADE_IN; t + 1 <= tl.seconds - FADE_OUT; t += 1) low = Math.min(low, rmsDb(d, t * RATE, (t + 1) * RATE));
    const q = quietStretches(d, { floorDb: SOUND.stemPresentDb, minS: SOUND.silenceS, t0: FADE_IN, t1: tl.seconds - FADE_OUT });
    if (low < SOUND.stemPresentDb || q.length) absent.push(`${k} (lowest 1 s ${f1(low)} dBFS${q.length ? `, quiet from ${q[0].start.toFixed(2)} s` : ''})`);
  }
  add('stems-under-every-shot', !absent.length, absent.length ? `below ${SOUND.stemPresentDb} dBFS: ${absent.join(', ')}`
    : `every stem above ${SOUND.stemPresentDb} dBFS in every 1 s between the fades, no quiet stretch of ${SOUND.silenceS} s`);
  // Each stem's level by shot against the model: the stem's level in each 1 s, less the
  // layer's own level there before its envelope (stems.json flat_1s, written by the mix), is
  // the envelope the stem carries; its median over each shot must be the model's level for
  // the camera there. The recordings' own swells (a passing car, a song's sections) are thus
  // not counted against the model; they do count in `ends` below, which reads levels as heard.
  const spans = soloSpans(tl);
  const level = {};
  const off = [];
  let worstOff = 0;
  for (const Lr of LAYERS) {
    const db = framesDb(Lr.id, tl, points);
    const d = stems[Lr.id];
    const own = rec.flat_1s?.[Lr.id];
    level[Lr.id] = {};
    for (const s of spans) {
      const ws = shotWindows(s, tl);
      if (!ws.length) continue;
      let e = 0;
      const r = [];
      for (const w of ws) {
        const m = rmsDb(d, w.t0 * RATE, (w.t0 + 1) * RATE);
        e += 10 ** (m / 10);
        const k = Math.round(w.t0);
        if (own && Math.abs(w.t0 - k) < 1e-6 && Number.isFinite(own[k])) r.push(m - own[k] - powerMeanDb(db, w.f0, w.f1));
        else r.push(Number.NaN);
      }
      level[Lr.id][s.name] = 10 * Math.log10(e / ws.length);
      const med = median(r);
      if (!(Math.abs(med) <= SOUND.levelTolDb)) off.push(`${Lr.id} on ${s.name} ${f1(med)} dB`);
      else worstOff = Math.max(worstOff, Math.abs(med));
    }
  }
  add('levels-follow-model', !off.length, off.length
    ? `the stems' envelope is off the model (more than ${SOUND.levelTolDb} dB): ${off.slice(0, 6).join(', ')}${off.length > 6 ? ` (+${off.length - 6} more)` : ''}`
    : `every stem's envelope within ${worstOff.toFixed(2)} dB of the model on every shot (at most ${SOUND.levelTolDb} dB)`);
  console.log('[showcase]    stem levels by shot (dBFS, measured):');
  console.log(`[showcase]      ${'shot'.padEnd(12)} ${'x'.padStart(6)} ${LAYERS.map((x) => x.id.padStart(8)).join(' ')}`);
  for (const s of spans) {
    if (level.rain[s.name] === undefined) continue;
    console.log(`[showcase]      ${s.name.padEnd(12)} ${s.x.toFixed(1).padStart(6)} ${LAYERS.map((x) => f1(level[x.id][s.name]).padStart(8)).join(' ')}`);
  }
  // The ends: traffic louder near the street, the club louder near the club.
  const streetShots = spans.filter((s) => s.x <= SOUND.streetEndX && level.traffic[s.name] !== undefined).map((s) => s.name);
  const clubShots = spans.filter((s) => s.x >= SOUND.clubEndX && level.traffic[s.name] !== undefined).map((s) => s.name);
  if (!streetShots.length || !clubShots.length) {
    add('ends', false, `the timeline needs shots at both ends (x <= ${SOUND.streetEndX}: ${streetShots.join(', ') || 'none'}; x >= ${SOUND.clubEndX}: ${clubShots.join(', ') || 'none'})`);
  } else {
    // Every street-end shot over every club-end shot (traffic), every club-end shot over every
    // street-end shot (club), and the two groups' power means apart by endsMarginDb.
    const mn = (id, names) => Math.min(...names.map((k) => level[id][k]));
    const mx = (id, names) => Math.max(...names.map((k) => level[id][k]));
    const pm = (id, names) => 10 * Math.log10(names.reduce((a, k) => a + 10 ** (level[id][k] / 10), 0) / names.length);
    const trOrder = mn('traffic', streetShots) - mx('traffic', clubShots);
    const clOrder = mn('club', clubShots) - mx('club', streetShots);
    const trMean = pm('traffic', streetShots) - pm('traffic', clubShots);
    const clMean = pm('club', clubShots) - pm('club', streetShots);
    add('ends', trOrder > 0 && clOrder > 0 && trMean >= SOUND.endsMarginDb && clMean >= SOUND.endsMarginDb,
      `traffic: street-end shots (${streetShots.join(', ')}) ${f1(trMean)} dB over the club-end shots (${clubShots.join(', ')}) on average, `
      + `the quietest street-end shot ${f1(trOrder)} dB over the loudest club-end shot; club: ${f1(clMean)} dB the other way on average, `
      + `${f1(clOrder)} dB shot for shot (each shot over each, and at least ${SOUND.endsMarginDb} dB on average)`);
  }
  // Cooking louder near the cooktops, from the cooking stem and the timeline alone (no level
  // model: nothing here reads framesDb or levelAt, so a fault in the model shows).
  add(...cookingNearCooktops(stems.cooking, tl));
  // The club's low end kept, its top cut.
  const clubFile = join(stemsDir, 'club.wav');
  const span = { ss: FADE_IN, t: tl.seconds - FADE_IN - FADE_OUT };
  const all = bandRmsDb(clubFile, '', span);
  const lowShare = bandRmsDb(clubFile, BAND_LOW, span) - all;
  const highShare = bandRmsDb(clubFile, BAND_HIGH, span) - all;
  add('club-low-end', lowShare >= SOUND.clubLowShareDb && highShare <= SOUND.clubHighShareDb,
    `club stem below about 150 Hz ${f1(lowShare)} dB of the whole (at least ${SOUND.clubLowShareDb}), above about 1 kHz ${f1(highShare)} dB (at most ${SOUND.clubHighShareDb})`);
  add(...clubBeat({ film, filmPcm, club: stems.club, clubFile, spans, tl }));
  return finish(id, parts, quals);
}

/** A sound's envelope: the RMS of the channels' mean in 10 ms steps over sample frames
 *  [f0, f1) (100 values a second). */
function envelope(data, f0, f1) {
  const hop = RATE / 100;
  const n = Math.floor((f1 - f0) / hop);
  const env = new Float64Array(n);
  for (let k = 0; k < n; k++) {
    let s = 0;
    for (let i = f0 + k * hop; i < f0 + (k + 1) * hop; i++) {
      let v = 0;
      for (let c = 0; c < CHANNELS; c++) v += data[i * CHANNELS + c];
      v /= CHANNELS;
      s += v * v;
    }
    env[k] = Math.sqrt(s / hop);
  }
  return env;
}

/** The power of an envelope's modulation (mean taken out, Hann window) at the DFT bins
 *  k * 100 / n Hz between lo and hi: [{f, p}]. */
function modulation(env, lo, hi) {
  const n = env.length;
  let mean = 0;
  for (const v of env) mean += v;
  mean /= n;
  const w = Float64Array.from(env, (v, i) => (v - mean) * (0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (n - 1))));
  const out = [];
  for (let k = Math.ceil((lo * n) / 100); k <= Math.floor((hi * n) / 100); k++) {
    let re = 0;
    let im = 0;
    const a = (-2 * Math.PI * k) / n;
    for (let i = 0; i < n; i++) { re += w[i] * Math.cos(a * i); im += w[i] * Math.sin(a * i); }
    out.push({ f: (k * 100) / n, p: re * re + im * im });
  }
  return out;
}

/** The part `club-beat`: [name, pass, note]. The beat is the strongest periodicity of the club
 *  stem's envelope in SOUND.clubBeatRange over the film between the fades. On each club-end
 *  shot (camera x at least SOUND.clubEndX, its frames alone on screen), the film's sound must
 *  carry at least SOUND.clubBeatShare of its envelope modulation (0.5 to 20 Hz) within 0.1 Hz
 *  of the beat or its double, and the club stem in SOUND.clubBand must be within
 *  SOUND.clubBandTolDb of the film's sound in that band: a beat that is heard, in a band that
 *  small speakers play. Read as heard: no level model, no mix setting. */
export function clubBeat({ film, filmPcm, club, clubFile, spans, tl }) {
  const name = 'club-beat';
  const whole = modulation(envelope(club, Math.round(FADE_IN * RATE), Math.round((tl.seconds - FADE_OUT) * RATE)), ...SOUND.clubBeatRange);
  const beat = whole.reduce((a, b) => (b.p > a.p ? b : a)).f;
  const near = (f) => Math.abs(f - beat) <= 0.1 || Math.abs(f - 2 * beat) <= 0.1;
  const shots = spans.filter((s) => s.x >= SOUND.clubEndX);
  if (!shots.length) return [name, false, `no club-end shot (camera x at least ${SOUND.clubEndX})`];
  const rows = [];
  let pass = true;
  for (const s of shots) {
    const t0 = Math.max((s.a - 1) / tl.fps, FADE_IN);
    const t1 = Math.min(s.b / tl.fps, tl.seconds - FADE_OUT);
    const m = modulation(envelope(filmPcm, Math.round(t0 * RATE), Math.round(t1 * RATE)), 0.5, 20);
    const tot = m.reduce((a, b) => a + b.p, 0);
    const share = m.filter((b) => near(b.f)).reduce((a, b) => a + b.p, 0) / tot;
    const span = { ss: t0, t: t1 - t0 };
    const filmBand = rmsDb(decode(film, { ...span, stream: '0:a', filters: SOUND.clubBand }));
    const clubBand = rmsDb(decode(clubFile, { ...span, filters: SOUND.clubBand }));
    const ok = share >= SOUND.clubBeatShare && filmBand - clubBand <= SOUND.clubBandTolDb;
    pass &&= ok;
    rows.push(`${s.name} ${(100 * share).toFixed(1)}%, ${f1(filmBand - clubBand)} dB${ok ? '' : ' (OVER)'}`);
  }
  return [name, pass, `the club's beat ${beat.toFixed(3)} Hz (${(60 * beat).toFixed(1)} a minute); on the club-end shots its share of the film sound's `
    + `envelope modulation and the club stem's distance under the film's sound at 250-500 Hz: ${rows.join('; ')} `
    + `(at least ${100 * SOUND.clubBeatShare}%, at most ${SOUND.clubBandTolDb} dB)`];
}

/** The credits table of CREDITS.md: rows of the first table whose header starts "File here". */
export function readCredits(file) {
  const lines = readFileSync(file, 'utf8').split(/\r?\n/);
  const h = lines.findIndex((l) => /^\|\s*File here\s*\|/.test(l));
  if (h < 0) return { error: 'no table with a "File here" column' };
  const rows = [];
  for (let i = h + 2; i < lines.length && lines[i].startsWith('|'); i++) {
    const c = lines[i].split('|').slice(1, -1).map((x) => x.trim());
    rows.push({ line: i + 1, cells: c });
  }
  return { header: lines[h].split('|').slice(1, -1).map((x) => x.trim()), rows };
}

export function soundCredits({ audioDir = AUDIO_DIR } = {}) {
  const id = 'sound-credits';
  const parts = [];
  const add = (name, pass, note) => parts.push({ name, pass, note });
  const credits = join(audioDir, 'CREDITS.md');
  if (!existsSync(credits)) {
    add('credits-file', false, 'no CREDITS.md beside the recordings');
    return finish(id, parts, []);
  }
  const t = readCredits(credits);
  if (t.error) {
    add('credits-table', false, t.error);
    return finish(id, parts, []);
  }
  const want = ['File here', 'Recording', 'Author (as credited)', 'Licence', 'Source page', 'SHA-1 of the original', 'SHA-1 of the file here'];
  add('credits-table', want.every((w, i) => t.header[i] === w), `columns: ${t.header.join(' | ')}`);
  const onDisk = readdirSync(audioDir).filter((f) => f !== 'CREDITS.md' && !f.startsWith('.')).sort();
  const byFile = new Map();
  const rowProblems = [];
  const licences = {};
  for (const r of t.rows) {
    const [fileCell, rec, author, lic, src, shaOrig, shaHere] = r.cells;
    const file = /^`([^`]+)`$/.exec(fileCell ?? '')?.[1];
    if (!file) { rowProblems.push(`line ${r.line}: no file name in backticks`); continue; }
    if (byFile.has(file)) rowProblems.push(`${file}: credited twice`);
    byFile.set(file, r);
    if (!rec || !author) rowProblems.push(`${file}: no recording title or author`);
    const allowed = ALLOWED.find((a) => (lic ?? '').startsWith(a));
    if (!allowed || REFUSED.test(lic ?? '')) rowProblems.push(`${file}: licence "${lic}" is not one allowed (${ALLOWED.join(', ')})`);
    else licences[allowed] = (licences[allowed] ?? 0) + 1;
    if (!/^<https?:\/\/[a-z0-9.-]+\.[a-z]{2,}\/[^>\s]*>$/i.test(src ?? '')) rowProblems.push(`${file}: no source page`);
    if (!/`[0-9a-f]{40}`/.test(shaOrig ?? '')) rowProblems.push(`${file}: no SHA-1 of the original`);
    const here = /^`([0-9a-f]{40})`$/.exec(shaHere ?? '')?.[1];
    if (!here) rowProblems.push(`${file}: no SHA-1 of the file here`);
    else if (existsSync(join(audioDir, file))) {
      const s = sha1(join(audioDir, file));
      if (s !== here) rowProblems.push(`${file}: SHA-1 ${s} does not match the credited ${here}`);
    }
  }
  add('rows', !rowProblems.length, rowProblems.length ? rowProblems.join('; ')
    : `${t.rows.length} rows, each with a title, an author, an allowed licence (${Object.entries(licences).map(([k, v]) => `${k} x${v}`).join(', ')}), a source page and SHA-1s that match`);
  const uncredited = onDisk.filter((f) => !byFile.has(f));
  const stale = [...byFile.keys()].filter((f) => !onDisk.includes(f));
  add('every-file-credited', !uncredited.length && !stale.length,
    uncredited.length || stale.length
      ? [uncredited.length ? `not credited: ${uncredited.join(', ')}` : '', stale.length ? `credited but not here: ${stale.join(', ')}` : ''].filter(Boolean).join('; ')
      : `${onDisk.length} recordings in showcase/audio, each credited once`);
  const used = [...new Set(LAYERS.flatMap((l) => l.sources.map((s) => s.file)))];
  const notThere = used.filter((f) => !onDisk.includes(f) || !byFile.has(f));
  add('mix-sources-credited', !notThere.length, notThere.length ? `the mix uses ${notThere.join(', ')}, not here or not credited`
    : `the ${used.length} recordings the mix uses are here and credited`);
  return finish(id, parts, []);
}
