// The showcase film's pictures (T10): the render driver's frames, the sequences the assembly
// and the film check read, the assembly itself, and ffmpeg decoders for the check.
//
// Adapted from Cyberpunk_building (MIT), showcase/showcase.mjs (its `render` and `assemble`
// steps: frames per shot, xfade dissolves, fades, H.264 with BT.709 tags), 2026-12-14. New
// here: frames a quick render left out are held from the last one rendered (a hard-linked
// sequence per shot; only in a shot whose render record says --every), the bit rate capped
// to keep the full film under 95 MB, and the dissolve's weights written down so the check can
// rebuild every dissolve frame.
import { spawn } from 'node:child_process';
import { copyFileSync, existsSync, linkSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT, childEnv } from '../scripts/lib/blender.mjs';
import { OUT_DIR } from './mix.mjs';
import { ffmpeg, probe, run as runFfmpeg } from './sound.mjs';

export const FRAMES_DIR = join(ROOT, 'renders', 'film');
export const FILM_FILE = join(OUT_DIR, 'cyberpunk_market_showcase.mp4');
/** The film's fade in from black at its start and out to black at its end (frames). */
export const FADE_FRAMES = 24;
/** H.264 High, quality-driven (CRF) under a cap: 9 Mb/s at most keeps an 81 s film under
 *  95 MB with its sound (9 * 81 / 8 = 91 MB of picture at the cap, 1.9 MB of AAC). */
export const VIDEO = { crf: 18, maxrate: '9M', bufsize: '18M', preset: 'slow', audio: '192k', maxBytes: 95e6 };

/** The weight of the incoming shot on frame k (0-based) of a dissolve of D frames: ffmpeg's
 *  xfade `fade` transition, progress 1 - k/D on the outgoing shot (frame 0 is the outgoing
 *  shot alone). The check rebuilds every dissolve frame with it. */
export const dissolveWeight = (k, D) => k / D;

/** Timeline frame numbers rendered for a shot (PNG files present in framesDir/<shot>/). */
export function renderedFrames(framesDir, shot) {
  const d = join(framesDir, shot);
  if (!existsSync(d)) return [];
  return readdirSync(d).map((f) => /^frame_(\d{4})\.png$/.exec(f)).filter(Boolean).map((m) => Number(m[1]))
    .filter((f) => statSync(join(d, `frame_${String(f).padStart(4, '0')}.png`)).size > 0).sort((a, b) => a - b);
}

/** For each shot, the PNG (timeline frame number) shown on each of its frames: the frame
 *  itself when rendered, else the last rendered before it (the first rendered for the frames
 *  before that). {name: {src: [frame per shot frame], rendered, held, missing: [frames not
 *  rendered]}}; a shot with no frame rendered has src null. */
export function sources(tl, framesDir) {
  const out = {};
  for (const s of tl.shots) {
    const have = new Set(renderedFrames(framesDir, s.name).filter((f) => f >= s.start && f < s.start + s.frames));
    const missing = [];
    for (let i = 0; i < s.frames; i++) if (!have.has(s.start + i)) missing.push(s.start + i);
    if (!have.size) { out[s.name] = { src: null, rendered: 0, held: s.frames, missing }; continue; }
    const first = Math.min(...have);
    let last = first;
    const src = [];
    for (let i = 0; i < s.frames; i++) {
      const f = s.start + i;
      if (have.has(f)) last = f;
      src.push(f < first ? first : last);
    }
    out[s.name] = { src, rendered: have.size, held: s.frames - have.size, missing };
  }
  return out;
}

/** Frame numbers as runs: [1050, 1051, 1052, 1060] -> "1050-1052, 1060" (at most 6 runs shown). */
export function frameRanges(frames) {
  const runs = [];
  for (const f of [...frames].sort((a, b) => a - b)) {
    const r = runs[runs.length - 1];
    if (r && f === r[1] + 1) r[1] = f;
    else runs.push([f, f]);
  }
  const txt = runs.slice(0, 6).map(([a, b]) => (a === b ? `${a}` : `${a}-${b}`)).join(', ');
  return runs.length > 6 ? `${txt} and ${runs.length - 6} more runs` : txt;
}

/** The render driver's record of a frames folder (<framesDir>/render.json), or null. */
export function renderRecord(framesDir) {
  const p = join(framesDir, 'render.json');
  if (!existsSync(p)) return null;
  try { return JSON.parse(readFileSync(p, 'utf8')); } catch { return null; }
}

/** Shots whose missing frames the assembly may not hold: a frame is held only in a shot that
 *  its render record says was rendered with --every (every > 1); a frame missing from a full
 *  render is a failure, not a freeze (review round 1, finding 3). [{name, missing, why}]. */
export function unheldMissing(tl, src, record) {
  const out = [];
  for (const s of tl.shots) {
    const m = src[s.name];
    if (!m.held) continue;
    const every = record?.shots?.[s.name]?.every;
    if (every > 1) continue;
    out.push({ name: s.name, missing: m.missing,
      why: every === undefined ? 'no render record for the shot' : `its render record says every ${every}` });
  }
  return out;
}

const pad = (f) => String(f).padStart(4, '0');

/** A complete sequence for every shot in seqDir/<shot>/frame_NNNN.png, each a hard link to
 *  the PNG it shows (`sources`); made again from nothing each time. Returns the sources. */
export function fillSequence(tl, framesDir, seqDir) {
  const src = sources(tl, framesDir);
  const missing = tl.shots.filter((s) => !src[s.name].src).map((s) => s.name);
  if (missing.length) throw new Error(`no frame rendered for ${missing.join(', ')} in ${framesDir}`);
  rmSync(seqDir, { recursive: true, force: true });
  for (const s of tl.shots) {
    const d = join(seqDir, s.name);
    mkdirSync(d, { recursive: true });
    src[s.name].src.forEach((from, i) => {
      const a = join(framesDir, s.name, `frame_${pad(from)}.png`);
      const b = join(d, `frame_${pad(s.start + i)}.png`);
      try { linkSync(a, b); } catch { copyFileSync(a, b); }
    });
  }
  return src;
}

/** The size of the rendered frames (the first PNG found), [w, h]. */
export function frameSize(seqDir, tl) {
  const s = tl.shots[0];
  const p = probe(join(seqDir, s.name, `frame_${pad(s.start)}.png`));
  const v = p?.streams?.[0];
  if (!v) throw new Error(`cannot read a frame in ${seqDir}`);
  return [v.width, v.height];
}

/** Assemble the film from the frames: each shot's sequence, the dissolves (xfade fade, see
 *  dissolveWeight), a fade in from black over the first FADE_FRAMES frames and out over the
 *  last, BT.709 tagged H.264 High yuv420p at 24 fps, the sound bed as AAC 48 kHz stereo,
 *  +faststart. Returns {file, frames, seconds, held, size}. */
export function assemble(tl, { framesDir = FRAMES_DIR, sound, out = FILM_FILE, seqDir } = {}) {
  seqDir = seqDir ?? join(framesDir, '_seq');
  const bad = unheldMissing(tl, sources(tl, framesDir), renderRecord(framesDir));
  if (bad.length) {
    throw new Error(`frames missing from a render made without --every, which the assembly does not hold: `
      + `${bad.map((b) => `${b.name} ${b.missing.length} (${frameRanges(b.missing)}; ${b.why})`).join(', ')}; `
      + 'render them (render --shots <name> --skip-existing)');
  }
  const src = fillSequence(tl, framesDir, seqDir);
  const held = Object.fromEntries(Object.entries(src).map(([k, v]) => [k, v.held]));
  mkdirSync(join(out, '..'), { recursive: true });
  const D = tl.dissolve / tl.fps;
  const fadeS = FADE_FRAMES / tl.fps;
  const inputs = [];
  const g = [];
  tl.shots.forEach((s, i) => {
    inputs.push('-framerate', String(tl.fps), '-start_number', String(s.start), '-i', join(seqDir, s.name, 'frame_%04d.png'));
    g.push(`[${i}:v]format=rgb24,setpts=PTS-STARTPTS,settb=1/${tl.fps}[v${i}]`);
  });
  let last = 'v0';
  for (let i = 1; i < tl.shots.length; i++) {
    g.push(`[${last}][v${i}]xfade=transition=fade:duration=${D}:offset=${((tl.shots[i].start - 1) / tl.fps).toFixed(6)}[x${i}]`);
    last = `x${i}`;
  }
  g.push(`[${last}]fade=t=in:st=0:d=${fadeS},fade=t=out:st=${(tl.seconds - fadeS).toFixed(6)}:d=${fadeS},`
    + 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,'
    + 'setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv[v]');
  const graph = join(OUT_DIR, 'film_graph.txt');
  mkdirSync(OUT_DIR, { recursive: true });
  writeFileSync(graph, g.join(';\n'));
  const a = tl.shots.length;
  ffmpeg(['-y', ...inputs, '-i', sound, '-/filter_complex', graph, '-map', '[v]', '-map', `${a}:a`,
    '-c:v', 'libx264', '-preset', VIDEO.preset, '-crf', String(VIDEO.crf), '-maxrate', VIDEO.maxrate, '-bufsize', VIDEO.bufsize,
    '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-r', String(tl.fps), '-g', String(tl.fps * 2),
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
    '-c:a', 'aac', '-b:a', VIDEO.audio, '-ar', '48000', '-ac', '2',
    '-t', tl.seconds.toFixed(4), '-movflags', '+faststart', out]);
  return { file: out, frames: tl.total, seconds: tl.seconds, held, size: statSync(out).size, seqDir };
}

// ---------------------------------------------------------------------------- decoding for the check

/** Decode a video's frames as rgb24 at w x h, BT.709 limited range read back to full range;
 *  calls onFrame(index from 0, Buffer) for each; resolves the frame count. */
export function decodeVideo(file, [w, h], onFrame) {
  return new Promise((done, fail) => {
    const c = spawn('ffmpeg', ['-hide_banner', '-nostdin', '-v', 'error', '-i', file, '-map', '0:v:0',
      '-vf', `scale=w=${w}:h=${h}:flags=area:in_color_matrix=bt709:in_range=limited,format=rgb24`,
      '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], { env: childEnv(), windowsHide: true });
    const size = w * h * 3;
    let buf = Buffer.alloc(0);
    let n = 0;
    let err = '';
    c.stderr.on('data', (d) => { err += d.toString(); });
    c.stdout.on('data', (d) => {
      buf = buf.length ? Buffer.concat([buf, d]) : d;
      while (buf.length >= size) {
        onFrame(n++, Buffer.from(buf.subarray(0, size)));
        buf = buf.subarray(size);
      }
    });
    c.on('error', fail);
    c.on('close', (code) => (code === 0 ? done(n) : fail(new Error(`ffmpeg decode failed: ${err.slice(-400)}`))));
  });
}

/** A run of a shot's sequence frames (timeline frames f0 .. f0 + count - 1) as rgb24 at w x h. */
export function decodeFrames(seqDir, shot, f0, count, [w, h]) {
  const r = spawnSyncFfmpeg(['-v', 'error', '-framerate', '24', '-start_number', String(f0), '-i', join(seqDir, shot, 'frame_%04d.png'),
    '-frames:v', String(count), '-vf', `scale=w=${w}:h=${h}:flags=area,format=rgb24`, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']);
  const size = w * h * 3;
  if (r.out.length < size * count) throw new Error(`${shot}: ${r.out.length / size} of ${count} frames from ${f0} decoded`);
  return Array.from({ length: count }, (_, k) => r.out.subarray(k * size, (k + 1) * size));
}

function spawnSyncFfmpeg(args) {
  const r = runFfmpeg(args, { binary: true });
  if (r.code !== 0) throw new Error('ffmpeg failed: ' + r.err.slice(-400));
  return r;
}
