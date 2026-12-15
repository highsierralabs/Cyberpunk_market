// The sound tools of the showcase film (T10): ffmpeg and ffprobe run without a shell, PCM
// decoded into Float32Arrays, WAV files written, levels and loudness measured.
//
// Adapted from Cyberpunk_building (MIT), showcase/showcase.mjs (its ffmpeg and loudness
// helpers), 2026-12-14; the PCM, window and band measures are new here.
//
// Every level is in dB relative to full scale. `loudness` is ffmpeg's EBU R128 scanner
// (integrated LUFS, loudness range, true peak); `rmsDb` and `windowsDb` are plain RMS over
// samples, unweighted, both channels together.
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { childEnv } from '../scripts/lib/blender.mjs';

export const RATE = 48000;
export const CHANNELS = 2;

/** Run ffmpeg (or ffprobe with `exe`); return {code, out (Buffer), err (string)}. */
export function run(args, { exe = 'ffmpeg', binary = false } = {}) {
  const pre = exe === 'ffmpeg' ? ['-hide_banner', '-nostdin', '-nostats'] : ['-hide_banner'];
  const r = spawnSync(exe, [...pre, ...args], {
    env: childEnv(), windowsHide: true, maxBuffer: 1 << 30, encoding: binary ? 'buffer' : 'utf8',
  });
  if (r.error) throw new Error(`${exe} could not be started: ${r.error.message}`);
  const err = binary ? r.stderr.toString('utf8') : r.stderr;
  return { code: r.status ?? 1, out: r.stdout, err };
}

/** ffmpeg that must succeed; returns its stderr. */
export function ffmpeg(args) {
  const r = run(args);
  if (r.code !== 0) {
    throw new Error('ffmpeg failed: ' + r.err.trim().split('\n').slice(-6).join(' | '));
  }
  return r.err;
}

export function ffmpegVersion() {
  const r = run(['-version']);
  return /ffmpeg version (\d+(\.\d+)*)/.exec(r.err + (r.out ?? ''))?.[1] ?? 'unknown';
}

/** ffprobe's streams and format of a file, or null. */
export function probe(file) {
  const r = run(['-v', 'error', '-show_streams', '-show_format', '-of', 'json', file], { exe: 'ffprobe' });
  if (r.code !== 0) return null;
  try { return JSON.parse(r.out); } catch { return null; }
}

/** SHA-1 of a file's bytes. */
export function sha1(file) {
  return createHash('sha1').update(readFileSync(file)).digest('hex');
}

/** Integrated loudness (LUFS), loudness range (LU) and true peak (dBTP) of a file's sound,
 *  or of a part of it (ss, t in seconds), with `filters` applied first. */
export function loudness(file, { ss, t, filters, stream } = {}) {
  const args = [];
  if (ss !== undefined) args.push('-ss', String(ss));
  if (t !== undefined) args.push('-t', String(t));
  args.push('-i', file);
  if (stream) args.push('-map', stream);
  args.push('-af', [filters, 'ebur128=framelog=quiet:peak=true'].filter(Boolean).join(','), '-f', 'null', '-');
  const err = ffmpeg(args);
  const sum = err.slice(err.lastIndexOf('Summary:'));
  const num = (re) => {
    const m = re.exec(sum)?.[1];
    return m === undefined ? Number.NaN : (m === '-inf' ? -Infinity : Number.parseFloat(m));
  };
  return {
    I: num(/I:\s+(-?[\d.]+|-inf) LUFS/),
    LRA: num(/LRA:\s+(-?[\d.]+) LU/),
    tp: num(/True peak:\s+Peak:\s+(-?[\d.]+|-inf) dBFS/),
  };
}

/** Decode a file's sound to interleaved float samples at RATE, stereo. `ss`/`t` cut it,
 *  `filters` is an ffmpeg audio filter chain applied after the resampling. */
export function decode(file, { ss, t, filters, stream } = {}) {
  const args = [];
  if (ss !== undefined) args.push('-ss', String(ss));
  if (t !== undefined) args.push('-t', String(t));
  args.push('-i', file);
  if (stream) args.push('-map', stream);
  else args.push('-vn');
  const chain = [`aresample=${RATE}`, `aformat=sample_fmts=flt:channel_layouts=stereo`, filters].filter(Boolean).join(',');
  args.push('-af', chain, '-f', 'f32le', '-acodec', 'pcm_f32le', '-');
  const r = run(args, { binary: true });
  if (r.code !== 0) throw new Error(`ffmpeg could not decode ${file}: ${r.err.trim().split('\n').slice(-3).join(' | ')}`);
  const buf = r.out;
  // A copy into an aligned buffer (the pipe's Buffer may start at any byte offset).
  const data = new Float32Array(buf.length >> 2);
  new Uint8Array(data.buffer).set(buf.subarray(0, data.length * 4));
  return data;
}

/** Write interleaved float samples as a 32-bit float WAV file. */
export function writeWav(file, data, { rate = RATE, channels = CHANNELS } = {}) {
  mkdirSync(dirname(file), { recursive: true });
  const bytes = data.length * 4;
  const h = Buffer.alloc(58);
  h.write('RIFF', 0, 'ascii');
  h.writeUInt32LE(50 + bytes, 4);
  h.write('WAVE', 8, 'ascii');
  h.write('fmt ', 12, 'ascii');
  h.writeUInt32LE(18, 16);
  h.writeUInt16LE(3, 20); // IEEE float
  h.writeUInt16LE(channels, 22);
  h.writeUInt32LE(rate, 24);
  h.writeUInt32LE(rate * channels * 4, 28);
  h.writeUInt16LE(channels * 4, 32);
  h.writeUInt16LE(32, 34);
  h.writeUInt16LE(0, 36);
  h.write('fact', 38, 'ascii');
  h.writeUInt32LE(4, 42);
  h.writeUInt32LE(data.length / channels, 46);
  h.write('data', 50, 'ascii');
  h.writeUInt32LE(bytes, 54);
  writeFileSync(file, Buffer.concat([h, Buffer.from(data.buffer, data.byteOffset, bytes)]));
}

/** RMS in dBFS over sample frames [f0, f1) of interleaved stereo data. */
export function rmsDb(data, f0 = 0, f1 = data.length / CHANNELS) {
  const a = Math.max(0, Math.floor(f0)) * CHANNELS;
  const b = Math.min(data.length, Math.floor(f1) * CHANNELS);
  if (b <= a) return -Infinity;
  let s = 0;
  for (let i = a; i < b; i++) s += data[i] * data[i];
  return s > 0 ? 10 * Math.log10(s / (b - a)) : -Infinity;
}

/** Sample peak in dBFS over sample frames [f0, f1). */
export function peakDb(data, f0 = 0, f1 = data.length / CHANNELS) {
  let p = 0;
  for (let i = Math.floor(f0) * CHANNELS; i < Math.min(data.length, Math.floor(f1) * CHANNELS); i++) {
    const v = Math.abs(data[i]);
    if (v > p) p = v;
  }
  return p > 0 ? 20 * Math.log10(p) : -Infinity;
}

/** RMS in dBFS of consecutive windows of `win` seconds from t0 to t1 (seconds). */
export function windowsDb(data, t0, t1, win = 1.0) {
  const out = [];
  for (let t = t0; t + win <= t1 + 1e-9; t += win) out.push({ t, db: rmsDb(data, t * RATE, (t + win) * RATE) });
  return out;
}

/** Stretches of at least `minS` seconds where the 10 ms RMS stays below `floorDb`, between
 *  t0 and t1 (seconds): [{start, end}]. */
export function quietStretches(data, { floorDb = -50, minS = 0.3, t0 = 0, t1 = data.length / CHANNELS / RATE } = {}) {
  const hop = Math.round(RATE * 0.01);
  const out = [];
  let run0 = null;
  for (let f = Math.floor(t0 * RATE); f + hop <= Math.floor(t1 * RATE); f += hop) {
    const q = rmsDb(data, f, f + hop) < floorDb;
    if (q && run0 === null) run0 = f;
    if (!q && run0 !== null) {
      if ((f - run0) / RATE >= minS) out.push({ start: run0 / RATE, end: f / RATE });
      run0 = null;
    }
  }
  if (run0 !== null && (t1 * RATE - run0) / RATE >= minS) out.push({ start: run0 / RATE, end: t1 });
  return out;
}

/** ffmpeg's silencedetect over a file's sound between t0 and t1: [start seconds]. */
export function silences(file, { noise = -50, d = 0.3, t0 = 0, t1 = Infinity, stream } = {}) {
  const args = ['-i', file];
  if (stream) args.push('-map', stream);
  args.push('-af', `silencedetect=noise=${noise}dB:d=${d}`, '-f', 'null', '-');
  const err = ffmpeg(args);
  const starts = [...err.matchAll(/silence_start: (-?[\d.]+)/g)].map((m) => Number(m[1]));
  const ends = [...err.matchAll(/silence_end: (-?[\d.]+)/g)].map((m) => Number(m[1]));
  return starts.map((s, i) => ({ start: s, end: ends[i] ?? Infinity }))
    .filter((x) => x.end > t0 && x.start < t1);
}

/** Unweighted RMS (dBFS) of a file through an ffmpeg filter chain (a band, for example). */
export function bandRmsDb(file, filters, { ss, t } = {}) {
  const args = [];
  if (ss !== undefined) args.push('-ss', String(ss));
  if (t !== undefined) args.push('-t', String(t));
  args.push('-i', file, '-af', [filters, 'astats=measure_perchannel=none:measure_overall=RMS_level'].filter(Boolean).join(','), '-f', 'null', '-');
  const err = ffmpeg(args);
  const m = [...err.matchAll(/RMS level dB:\s+(-?[\d.]+|-inf)/g)].pop()?.[1];
  return m === undefined ? Number.NaN : (m === '-inf' ? -Infinity : Number.parseFloat(m));
}

/** The low and high bands the club's check reads: below about 150 Hz, above about 1 kHz
 *  (each four 2-pole sections, 48 dB an octave). */
export const BAND_LOW = 'lowpass=f=150,lowpass=f=150,lowpass=f=150,lowpass=f=150';
export const BAND_HIGH = 'highpass=f=1000,highpass=f=1000,highpass=f=1000,highpass=f=1000';

export function db2lin(db) {
  return 10 ** (db / 20);
}
