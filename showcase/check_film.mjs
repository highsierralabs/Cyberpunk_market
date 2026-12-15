// The film check's `release-film` case (architecture.md §6, R8; T10 M2): the film read back
// as pixels against the timeline and the shots' own rendered frames.
//
// Parts:
//   frames-rendered  every frame of every shot rendered: a frame missing from the frames is held
//                    from the last rendered one in the reference (and in the assembly), so a
//                    release film fails on any held frame; with --preview a held frame is a
//                    qualification (review round 1, finding 3)
//   video-stream     H.264 High yuv420p, 24 fps, BT.709 tags, the timeline's frame count and
//                    length, +faststart; 1920x1080 and at most 95 MB (a preview: the rendered
//                    frames' size, said as a qualification)
//   shots-lit        each shot's still frame lit (not black) and different from its neighbours'
//   dissolves        the film is in step with the shots' own frames: over each dissolve's inner
//                    frames the film matches the cross-fade of the two shots' own frames at the
//                    same moment (film.mjs dissolveWeight) better than with either shot moved by
//                    1 to FILM.lag frames either way, and at three frames inside each shot it
//                    matches the shot's own frame better than its frames up to FILM.lag away
//                    (a shot running early or late shows as another offset matching best). No
//                    tolerance: a tolerance taken from the film under test let a lagged shot
//                    raise its own (planted-fault gaps, 2026-12-15, plans/T10-film.md)
//   dissolve-frames  every frame of every dissolve, the first and last three included, within
//                    FILM.dissolveFrame of the cross-fade of the two shots' own frames (a black
//                    or wrong frame inside a dissolve; review round 1, finding 8)
//   no-double-image  at a quarter, half and three quarters of each dissolve, the two shots'
//                    own frames are either the same picture or pictures that small shifts do
//                    not bring together tile by tile (two framings of one subject a little
//                    apart show as a double image)
//   hold-and-pull    the hero's 10 s hold changes from frame to frame and from its start to any
//                    later frame only at the level of the rain and the scene's loops, and the
//                    pull-back before it does change
// The frames are compared at an analysis size (the film's, at most 480 wide; the double image
// at 160 wide), as mean absolute differences of 8-bit RGB over 255.
import { closeSync, openSync, readSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { FRAMES_DIR, VIDEO, decodeFrames, decodeVideo, dissolveWeight, fillSequence, frameRanges, frameSize } from './film.mjs';
import { probe } from './sound.mjs';

export const FILM = {
  fullRes: [1920, 1080],
  analysisWidth: 480,
  litMean: 0.02,
  litP99: 0.2,
  differ: 0.03,
  lag: 3,
  lagAt: [0.25, 0.5, 0.75],
  // Each dissolve frame's mean absolute difference from its cross-fade, at most this (fixed,
  // not taken from the film under test). Measured over all 216 dissolve frames of the M3
  // preview film (960x540, 8f130ba's timeline): 0.0092 to 0.0146 (median 0.0114, worst club>hero
  // frame 1536); the same film upscaled to 1080p and encoded under the 9 Mb/s cap: 0.0098 to
  // 0.0159. About twice the worst; frame 337 of the preview replaced by black measured 0.1105
  // (review round 1, finding 8).
  dissolveFrame: 0.03,
  ghostWidth: 160,
  ghostShift: 12,
  ghostSame: 0.012,
  ghostTiles: [4, 3],
  ghostRatio: 0.5,
  holdJump: 3.0,
  holdDrift: 2.0,
  holdMargin: 0.003,
  pullStep: 12,
  pullFactor: 2.0,
};

const f3 = (v) => (Number.isFinite(v) ? v.toFixed(3) : String(v));
const f4 = (v) => (Number.isFinite(v) ? v.toFixed(4) : String(v));

function mad(a, b) {
  let s = 0;
  for (let i = 0; i < a.length; i++) s += Math.abs(a[i] - b[i]);
  return s / (a.length * 255);
}

/** Mean absolute difference between a frame and the blend a*(1-w) + b*w. */
function madBlend(f, a, b, w) {
  let s = 0;
  for (let i = 0; i < f.length; i++) s += Math.abs(f[i] - (a[i] * (1 - w) + b[i] * w));
  return s / (f.length * 255);
}

function lumaStats(buf) {
  const n = buf.length / 3;
  const hist = new Uint32Array(256);
  let sum = 0;
  for (let i = 0; i < n; i++) {
    const y = 0.2126 * buf[i * 3] + 0.7152 * buf[i * 3 + 1] + 0.0722 * buf[i * 3 + 2];
    sum += y;
    hist[Math.min(255, Math.round(y))]++;
  }
  let c = 0;
  let p99 = 255;
  for (let v = 0; v < 256; v++) {
    c += hist[v];
    if (c >= 0.99 * n) { p99 = v; break; }
  }
  return { mean: sum / n / 255, p99: p99 / 255 };
}

/** Luma at w/k x h/k by box averaging an rgb24 frame of w x h (k integer). */
function grayDown(buf, [w, h], k) {
  const W = Math.floor(w / k);
  const H = Math.floor(h / k);
  const out = new Float32Array(W * H);
  for (let y = 0; y < H * k; y++) {
    for (let x = 0; x < W * k; x++) {
      const i = (y * w + x) * 3;
      out[Math.floor(y / k) * W + Math.floor(x / k)] += 0.2126 * buf[i] + 0.7152 * buf[i + 1] + 0.0722 * buf[i + 2];
    }
  }
  for (let i = 0; i < out.length; i++) out[i] /= k * k * 255;
  return { g: out, W, H };
}

/** Two pictures in a grid of tiles over the inner region (R from each edge): for each tile
 *  its difference unshifted (u) and the least difference a shift within R (not zero) gives
 *  (best). A tile of one subject seen twice a little apart has best well under u; a tile of
 *  two different subjects has not. Returns the tiles whose u is over `same`, with their
 *  ratio best / u, sorted by ratio, and how many tiles there were. */
function tileShifts(a, b, R, cols, rows, same) {
  const { W, H } = a;
  const tw = Math.floor((W - 2 * R) / cols);
  const th = Math.floor((H - 2 * R) / rows);
  const diff = (x0, y0, dx, dy) => {
    let s = 0;
    for (let y = y0; y < y0 + th; y++) {
      for (let x = x0; x < x0 + tw; x++) s += Math.abs(a.g[y * W + x] - b.g[(y + dy) * W + x + dx]);
    }
    return s / (tw * th);
  };
  const out = [];
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const x0 = R + c * tw;
      const y0 = R + r * th;
      const u = diff(x0, y0, 0, 0);
      if (u <= same) continue;
      let best = Infinity;
      let at = [0, 0];
      for (let dy = -R; dy <= R; dy++) {
        for (let dx = -R; dx <= R; dx++) {
          if (!dx && !dy) continue;
          const d = diff(x0, y0, dx, dy);
          if (d < best) { best = d; at = [dx, dy]; }
        }
      }
      out.push({ u, best, ratio: best / u, at, tile: [c, r] });
    }
  }
  return { tiles: out.sort((p, q) => p.ratio - q.ratio), count: cols * rows };
}

/** moov before mdat at the top level of an MP4. */
function faststart(file) {
  const fd = openSync(file, 'r');
  try {
    const size = statSync(file).size;
    let pos = 0;
    const h = Buffer.alloc(16);
    while (pos + 8 <= size) {
      readSync(fd, h, 0, 16, pos);
      let len = h.readUInt32BE(0);
      const type = h.toString('latin1', 4, 8);
      if (type === 'moov') return true;
      if (type === 'mdat') return false;
      if (len === 1) len = Number(h.readBigUInt64BE(8));
      if (len < 8) return false;
      pos += len;
    }
    return false;
  } finally {
    closeSync(fd);
  }
}

function finish(id, parts, qualifications) {
  const failed = parts.filter((p) => !p.pass);
  for (const p of parts) console.log(`[showcase]    ${p.pass ? 'ok  ' : 'FAIL'} ${id} / ${p.name}: ${p.note}`);
  const note = failed.length
    ? `${failed.length} of ${parts.length} parts failed: ${failed.map((p) => `${p.name} (${p.note})`).join('; ')}`
    : `${parts.length} parts pass: ${parts.map((p) => p.name).join(', ')}`;
  return { id, outcome: failed.length ? 'fail' : 'pass', note, qualifications };
}

export async function releaseFilm({ film, tl, framesDir = FRAMES_DIR, preview = false, log = console.log }) {
  const id = 'release-film';
  const parts = [];
  const quals = [];
  if (tl.standin) {
    return finish(id, [{ name: 'timeline', pass: false, note: 'a stand-in timeline: the film is checked against the render driver\'s' }], quals);
  }
  const seqDir = join(framesDir, '_seq');
  const src = fillSequence(tl, framesDir, seqDir);
  const held = tl.shots.filter((s) => src[s.name].held).map((s) => `${s.name} ${src[s.name].rendered}/${s.frames}`);
  // --- frames-rendered: a release film has every frame rendered; a held frame is a freeze in it.
  const heldAt = tl.shots.filter((s) => src[s.name].held).map((s) => `${s.name} ${src[s.name].held} (${frameRanges(src[s.name].missing)})`);
  if (!held.length) {
    parts.push({ name: 'frames-rendered', pass: true, note: `every frame of the ${tl.shots.length} shots rendered (${tl.shots.reduce((n, s) => n + s.frames, 0)} frames)` });
  } else if (preview) {
    quals.push(`frames not rendered are held from the last rendered one: ${held.join(', ')}`);
    parts.push({ name: 'frames-rendered', pass: true, note: `preview: frames not rendered, held from the last rendered one: ${heldAt.join(', ')} (qualified)` });
  } else {
    parts.push({ name: 'frames-rendered', pass: false, note: `frames not rendered, held from the last rendered one: ${heldAt.join(', ')}; a release film has every frame rendered (--preview to accept holds)` });
  }
  const res = preview ? frameSize(seqDir, tl) : FILM.fullRes;
  if (preview) quals.push(`preview: checked at the rendered size ${res[0]}x${res[1]}, not 1920x1080`);

  // --- video-stream
  const p = probe(film);
  const v = p?.streams?.find((s) => s.codec_type === 'video');
  const fps = v ? (([a, b]) => a / b)(String(v.r_frame_rate).split('/').map(Number)) : Number.NaN;
  const dur = Number(p?.format?.duration);
  const size = statSync(film).size;
  const fst = faststart(film);
  const streamOk = !!v && v.codec_name === 'h264' && v.profile === 'High' && v.pix_fmt === 'yuv420p'
    && Math.abs(fps - tl.fps) < 1e-6 && v.width === res[0] && v.height === res[1]
    && v.color_primaries === 'bt709' && v.color_transfer === 'bt709' && v.color_space === 'bt709'
    && Math.abs(dur - tl.seconds) <= 0.05 && fst && (preview || size <= VIDEO.maxBytes);
  // The frames, decoded once.
  const aw = Math.min(res[0], FILM.analysisWidth);
  const an = [aw, Math.round((aw * res[1]) / res[0])];
  const want = new Map();
  const mids = tl.shots.map((s) => s.start + s.meets);
  for (const f of mids) want.set(f, null);
  const inShot = tl.shots.map((s) => FILM.lagAt.map((q) => s.start + Math.round(s.frames * q)));
  for (const fs of inShot) for (const f of fs) want.set(f, null);
  const D = tl.dissolve;
  for (let k = 1; k < tl.shots.length; k++) for (let j = 0; j < D; j++) want.set(tl.shots[k].start + j, null);
  const hero = tl.shots[tl.shots.length - 1];
  const [h0, h1] = hero.hold;
  const pull0 = hero.start + (hero.params?.lead ?? tl.dissolve) - 1;
  const pullFrames = [];
  for (let f = pull0; f < hero.arrive; f += FILM.pullStep) pullFrames.push(f);
  pullFrames.push(hero.arrive);
  for (const f of pullFrames) want.set(f, null);
  const hold12 = [];
  for (let f = h0; f <= h1; f += FILM.pullStep) hold12.push(f);
  for (const f of hold12) want.set(f, null);
  const holdFF = [];
  const holdDrift = [];
  let prev = null;
  let first = null;
  let n = 0;
  try {
    n = await decodeVideo(film, an, (i, buf) => {
      const f = i + 1;
      if (want.has(f)) want.set(f, buf);
      if (f >= h0 && f <= h1) {
        if (prev) holdFF.push({ f, d: mad(prev, buf) });
        if (f === h0) first = buf;
        else if ((f - h0) % 60 === 0 || f === h1) holdDrift.push({ f, d: mad(first, buf) });
        prev = buf;
      }
    });
  } catch (e) {
    parts.push({ name: 'video-stream', pass: false, note: `cannot decode: ${e.message}` });
    return finish(id, parts, quals);
  }
  parts.push({
    name: 'video-stream', pass: streamOk && n === tl.total,
    note: `${v?.codec_name} ${v?.profile} ${v?.width}x${v?.height} ${v?.pix_fmt} ${f3(fps)} fps ${v?.color_primaries}/${v?.color_transfer}/${v?.color_space}, `
      + `${n} frames (timeline ${tl.total}), ${f3(dur)} s (${f3(tl.seconds)}), ${(size / 1e6).toFixed(2)} MB${preview ? '' : ` (at most ${VIDEO.maxBytes / 1e6})`}, faststart ${fst}`,
  });
  const frame = (f) => want.get(f);
  if (n !== tl.total) {
    for (const name of ['shots-lit', 'dissolves', 'dissolve-frames', 'no-double-image', 'hold-and-pull']) {
      parts.push({ name, pass: false, note: `not read: the film has ${n} frames, the timeline ${tl.total}` });
    }
    return finish(id, parts, quals);
  }

  // --- shots-lit: the film's still frames; and the coding error, film against its own source
  const own = (s, f) => decodeFrames(seqDir, s.name, f, 1, an)[0];
  const coding = [];
  const lit = [];
  tl.shots.forEach((s, k) => {
    const f = mids[k];
    const st = lumaStats(frame(f));
    lit.push(st);
    coding.push(mad(frame(f), own(s, f)));
  });
  const nd = mids.slice(1).map((f, k) => mad(frame(mids[k]), frame(f)));
  const litOk = lit.every((s) => s.mean > FILM.litMean && s.p99 > FILM.litP99) && nd.every((d) => d > FILM.differ);
  parts.push({
    name: 'shots-lit', pass: litOk,
    note: `mean/p99 luma ${tl.shots.map((s, k) => `${s.name} ${f3(lit[k].mean)}/${f3(lit[k].p99)}`).join(', ')}; `
      + `next shot differs by ${nd.map(f3).join(', ')} (lit: mean over ${FILM.litMean} and p99 over ${FILM.litP99}; differ over ${FILM.differ})`,
  });

  // --- dissolves: the film in step with the shots' own frames, by frame offset. Over a
  // dissolve's inner frames j (lag to D-1-lag, so every offset stays inside both shots' frames
  // there) the mean difference from the cross-fade with the outgoing shot moved by o frames,
  // and with the incoming shot moved by o; inside each shot the difference from its own frame
  // f+o. Offset 0 must match best (ties pass: held frames make neighbours equal).
  const L = FILM.lag;
  const offs = [];
  for (let o = -L; o <= L; o++) offs.push(o);
  const bestIsZero = (d) => offs.every((o) => o === 0 || d.get(0) <= d.get(o));
  const bestOff = (d) => offs.reduce((b, o) => (d.get(o) < d.get(b) ? o : b), 0);
  const ratioOf = (d) => Math.min(...offs.filter((o) => o !== 0).map((o) => d.get(o))) / d.get(0);
  const steps = [];
  const worst = [];
  const ghosts = [];
  const overD = [];
  let nDis = 0;
  for (let k = 1; k < tl.shots.length; k++) {
    const A = tl.shots[k - 1];
    const B = tl.shots[k];
    const fa = decodeFrames(seqDir, A.name, B.start, D, an);
    const fb = decodeFrames(seqDir, B.name, B.start, D, an);
    let w = { d: -1, j: 0 };
    for (let j = 0; j < D; j++) {
      const d = madBlend(frame(B.start + j), fa[j], fb[j], dissolveWeight(j, D));
      if (d > w.d) w = { d, j };
      nDis++;
      if (!(d <= FILM.dissolveFrame)) overD.push({ name: `${A.name}>${B.name}`, f: B.start + j, j, d });
    }
    worst.push({ name: `${A.name}>${B.name}`, ...w, f: B.start + w.j });
    const dA = new Map();
    const dB = new Map();
    for (const o of offs) {
      let sa = 0;
      let sb = 0;
      let m = 0;
      for (let j = L; j < D - L; j++) {
        const wj = dissolveWeight(j, D);
        sa += madBlend(frame(B.start + j), fa[j + o], fb[j], wj);
        sb += madBlend(frame(B.start + j), fa[j], fb[j + o], wj);
        m++;
      }
      dA.set(o, sa / m);
      dB.set(o, sb / m);
    }
    steps.push({ name: `${A.name}>${B.name} (${A.name})`, d: dA, f: B.start });
    steps.push({ name: `${A.name}>${B.name} (${B.name})`, d: dB, f: B.start });
    // --- no-double-image: the two shots' own frames at 1/4, 1/2, 3/4 of the dissolve
    let g = null;
    for (const j of [D / 4, D / 2, (3 * D) / 4].map(Math.round)) {
      const k2 = Math.round(an[0] / FILM.ghostWidth);
      const t = tileShifts(grayDown(fa[j], an, k2), grayDown(fb[j], an, k2), FILM.ghostShift, ...FILM.ghostTiles, FILM.ghostSame);
      // Half the tiles or more alike (u under ghostSame): the same picture, a matched join.
      const med = t.tiles.length >= t.count / 2 ? t.tiles[Math.floor(t.tiles.length / 2)].ratio : Number.NaN;
      const bad = Number.isFinite(med) && med < FILM.ghostRatio;
      const shift = t.tiles.length ? t.tiles[0].at : [0, 0];
      if (!g || bad || (!g.bad && Number.isFinite(med) && !(med >= g.med))) g = { med, n: t.tiles.length, bad, shift, f: B.start + j };
      if (bad) break;
    }
    ghosts.push({ name: `${A.name}>${B.name}`, ...g });
  }
  // Inside each shot: the film frame against the shot's own frames f-lag .. f+lag.
  tl.shots.forEach((s, k) => {
    for (const f of inShot[k]) {
      const run = decodeFrames(seqDir, s.name, f - L, 2 * L + 1, an);
      const d = new Map(offs.map((o) => [o, mad(frame(f), run[o + L])]));
      steps.push({ name: `${s.name} frame ${f}`, d, f });
    }
  });
  const badD = steps.filter((x) => !bestIsZero(x.d));
  const tight = steps.reduce((m, x) => (ratioOf(x.d) < ratioOf(m.d) ? x : m), steps[0]);
  parts.push({
    name: 'dissolves', pass: !badD.length,
    note: `${worst.length} dissolves (inner ${D - 2 * L} of ${D} frames, each shot moved by -${L} to +${L}) and ${tl.shots.length} shots `
      + `(${FILM.lagAt.length} frames each, against their own frames -${L} to +${L}): offset 0 matches best in ${steps.length - badD.length} of ${steps.length}`
      + (tight ? `; the tightest ${tight.name}, the nearest other offset ${ratioOf(tight.d).toFixed(2)}x offset 0's ${f4(tight.d.get(0))}` : '')
      + (badD.length ? `; OUT OF STEP at ${badD.map((x) => `${x.name} (best offset ${bestOff(x.d) > 0 ? '+' : ''}${bestOff(x.d)}: `
        + `${f4(x.d.get(bestOff(x.d)))} against ${f4(x.d.get(0))} at 0)`).join(', ')}` : ''),
  });
  // --- dissolve-frames: every dissolve frame near its cross-fade, by a fixed bound.
  const worstAll = worst.reduce((m, x) => (x.d > m.d ? x : m), { d: -1, f: 0, name: '' });
  parts.push({
    name: 'dissolve-frames', pass: !overD.length,
    note: `${nDis} dissolve frames (all ${D} of each of ${worst.length}) against the cross-fade of the two shots' own frames, each at most ${FILM.dissolveFrame}: `
      + `worst by dissolve ${worst.map((x) => `${x.name} ${f4(x.d)} at ${x.f}`).join(', ')}; worst of all ${f4(worstAll.d)} at ${worstAll.f}`
      + ` (the coding error on the still frames ${f4(Math.min(...coding))} to ${f4(Math.max(...coding))})`
      + (overD.length ? `; OVER at ${overD.slice(0, 8).map((x) => `${x.name} frame ${x.f} (dissolve frame ${x.j}: ${f4(x.d)})`).join(', ')}`
        + (overD.length > 8 ? ` (+${overD.length - 8} more)` : '') : ''),
  });
  const badG = ghosts.filter((x) => x.bad);
  parts.push({
    name: 'no-double-image', pass: !badG.length,
    note: `the two shots' own frames as luma at ${FILM.ghostWidth} wide in ${FILM.ghostTiles.join(' x ')} tiles, each tile's least difference `
      + `under a shift within ${FILM.ghostShift} px over its difference unshifted, median over the tiles that differ: `
      + `${ghosts.map((x) => `${x.name} ${Number.isFinite(x.med) ? x.med.toFixed(2) : 'same picture'}`).join(', ')}; `
      + `a double image: a median under ${FILM.ghostRatio}`
      + (badG.length ? `; DOUBLE at ${badG.map((x) => `${x.name} frame ${x.f} (median ${x.med.toFixed(2)}, shift ${x.shift.join(',')})`).join(', ')}` : ''),
  });

  // --- hold-and-pull
  const med = (a) => { const s = [...a].sort((x, y) => x - y); return s.length ? s[Math.floor(s.length / 2)] : Number.NaN; };
  const rain = med(holdFF.map((x) => x.d));
  const jump = holdFF.reduce((m, x) => (x.d > m.d ? x : m), { d: -1, f: 0 });
  const drift = holdDrift.reduce((m, x) => (x.d > m.d ? x : m), { d: -1, f: 0 });
  const steps12 = hold12.slice(1).map((f, k) => mad(frame(hold12[k]), frame(f)));
  const level12 = med(steps12);
  const pulls = pullFrames.slice(1).map((f, k) => ({ f, d: mad(frame(pullFrames[k]), frame(f)) }));
  const q = Math.floor(pulls.length / 4);
  const midPull = pulls.slice(q, pulls.length - q);
  const pullMin = midPull.reduce((m, x) => (x.d < m.d ? x : m), { d: Infinity, f: 0 });
  const jumpOk = jump.d <= FILM.holdJump * rain + FILM.holdMargin;
  const driftOk = drift.d <= FILM.holdDrift * level12 + FILM.holdMargin;
  const pullOk = pullMin.d > FILM.pullFactor * level12;
  parts.push({
    name: 'hold-and-pull', pass: jumpOk && driftOk && pullOk,
    note: `hold frames ${h0}-${h1}: frame to frame median ${f4(rain)}, largest ${f4(jump.d)} at ${jump.f} (at most ${FILM.holdJump}x + ${FILM.holdMargin})${jumpOk ? '' : ' JUMP'}; `
      + `from its first frame largest ${f4(drift.d)} at ${drift.f} against the hold's ${FILM.pullStep}-frame level ${f4(level12)} (at most ${FILM.holdDrift}x + ${FILM.holdMargin})${driftOk ? '' : ' DRIFT'}; `
      + `pull-back ${pull0}-${hero.arrive} in ${FILM.pullStep}-frame steps ${pulls.map((x) => f3(x.d)).join(' ')}, its middle half at least ${f4(pullMin.d)} (over ${FILM.pullFactor}x the hold's)${pullOk ? '' : ' STILL'}`,
  });
  log(`[showcase] release-film read ${n} frames at ${an[0]}x${an[1]}`);
  return finish(id, parts, quals);
}
