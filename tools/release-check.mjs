// T09: the release check of the scene file and the stills (architecture.md §6, R1 and R7).
//
//   node tools/release-check.mjs <dir>
//
// release-file: <dir>/cyberpunk_market.blend is under 95 MB (GitHub refuses files over 100
//   MB); its bytes, decompressed, hold no home-folder path, account name or machine name of
//   this machine (a hit is reported by kind and byte offset, never the text); a fresh Blender
//   opens it without allowing scripts and finds it saved to render at 3840x2160 at 100% (read
//   before anything is changed: the user renders at the file's own size and percentage),
//   every image packed with pixels, no image node
//   without an image, no library, no external path, no script to run, no driver that needs
//   Python, no module collection left out of the render; every still camera of the stills'
//   list (cpm.shots.poses.STILL_ORDER) is there, the hero among them, at least seven; each
//   renders at 320x180, 8 samples, and is not black.
// release-stills: <dir>/stills/ holds at least seven JPEGs, the hero's among them, one for
//   each still camera of the file and none without one; each 3840x2160 and at most 12 MB;
//   none black; every pair different by a picture measure (mean absolute difference of
//   160x90 thumbnails decoded by ffmpeg).
// Prints each case and exits 0 when both pass. With GCG_RESULT set, writes the cases there
// in the gcg-result/1 form.
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { homedir, hostname, userInfo } from 'node:os';
import { basename, join, resolve } from 'node:path';
import { zstdDecompressSync } from 'node:zlib';
import { blenderScript, findBlender, run, tail } from '../scripts/lib/blender.mjs';
import { ROOT, rel, secs } from './lib.mjs';

const BLEND_MAX_MB = 95;
const STILL_MAX_MB = 12;
const STILL_W = 3840;
const STILL_H = 2160;
const MIN_STILLS = 7;
const HERO = 'hero';
const NOT_BLACK_MEAN = 0.004;
const NOT_BLACK_P99 = 0.05;
const DIFFERENT_MEAN = 0.01;
const THUMB_W = 160;
const THUMB_H = 90;
// Each still against release-file's small renders of the file's cameras (planted-fault gaps,
// 2026-12-15, plans/T09-shots.md D9): its thumbnail is nearer its own camera's render than
// any other camera's, and its mean luma within STILL_LUMA_TOL of that render's. At 8f130ba the
// stills' own-camera difference was 0.022 to 0.046 against 0.086 or more to any other, luma
// within 5.1%; with the compositor off in the file (F01) the luma was 9.8 to 31% off, and a
// still replaced by a near framing of another (F10) was nearer that other camera.
const STILL_LUMA_TOL = 0.08;

const resultFile = process.env.GCG_RESULT || null;
for (const k of ['GCG_RUN_ID', 'GCG_RESULT']) delete process.env[k];

const argv = process.argv.slice(2);
if (argv.length !== 1 || argv[0].startsWith('--')) {
  console.log('usage: node tools/release-check.mjs <dir>');
  process.exit(2);
}
const dir = resolve(argv[0]);
const work = join(ROOT, '.tmp', 'release-check', basename(dir));
rmSync(work, { recursive: true, force: true });
mkdirSync(work, { recursive: true });
const t0 = Date.now();
const cases = [];

function report(id, issues, note, quals = []) {
  const outcome = issues.length ? 'fail' : 'pass';
  cases.push({ id, outcome, note: issues.length ? issues.join('; ') : note, qualifications: quals });
  console.log(`[release-check] ${outcome.toUpperCase().padEnd(4)} ${id.padEnd(15)} ${issues.length ? issues.slice(0, 8).join('; ') + (issues.length > 8 ? ` (+${issues.length - 8} more)` : '') : note}`);
  for (const q of quals) console.log(`[release-check]      qualification: ${q}`);
}

// ---------------------------------------------------------------- the bytes of the file

/** The end offset of the Zstandard frame (or skippable frame) starting at i (RFC 8878 §3.1). */
function zstdFrameEnd(buf, i) {
  const magic = buf.readUInt32LE(i);
  if ((magic & 0xfffffff0) === 0x184d2a50) return i + 8 + buf.readUInt32LE(i + 4);
  if (magic !== 0xfd2fb528) throw new Error(`no Zstandard frame at byte ${i}`);
  const fhd = buf[i + 4];
  const fcsFlag = fhd >> 6;
  const single = (fhd >> 5) & 1;
  const checksum = (fhd >> 2) & 1;
  const dictFlag = fhd & 3;
  let p = i + 5 + (single ? 0 : 1) + [0, 1, 2, 4][dictFlag] + [single ? 1 : 0, 2, 4, 8][fcsFlag];
  for (;;) {
    if (p + 3 > buf.length) throw new Error('the Zstandard data ends inside a frame (a truncated file)');
    const h = buf[p] | (buf[p + 1] << 8) | (buf[p + 2] << 16);
    const last = h & 1;
    const type = (h >> 1) & 3;
    const size = h >>> 3;
    p += 3 + (type === 1 ? 1 : size);
    if (type === 3) throw new Error(`reserved Zstandard block type at byte ${p}`);
    if (last) break;
  }
  return p + (checksum ? 4 : 0);
}

/** The .blend's own bytes. Blender saves a compressed file as many Zstandard frames (and a seek
 *  table); Node's decompressor stops after the first frame, so each frame is decompressed in
 *  turn. A plain file starts BLENDER and is returned as it is. */
function blendBytes(buf) {
  if (buf.length < 4 || buf.readUInt32LE(0) !== 0xfd2fb528) return { bytes: buf, compressed: false };
  const parts = [];
  let i = 0;
  let frames = 0;
  while (i < buf.length) {
    const end = zstdFrameEnd(buf, i);
    if (buf.readUInt32LE(i) === 0xfd2fb528) {
      parts.push(zstdDecompressSync(buf.subarray(i, end)));
      frames++;
    }
    i = end;
  }
  return { bytes: Buffer.concat(parts), compressed: true, frames };
}

/** [{kind, offset}] of this machine's identifying strings in bytes (case-insensitive). */
function identifyingHits(bytes) {
  const text = bytes.toString('latin1').toLowerCase();
  const needles = [];
  const home = homedir();
  if (home && home.length >= 4) {
    needles.push(['home-folder path', home]);
    needles.push(['home-folder path', home.split('\\').join('/')]);
    needles.push(['home-folder path', home.split('/').join('\\')]);
  }
  const user = (() => { try { return userInfo().username; } catch { return ''; } })();
  if (user && user.length >= 4) needles.push(['account name', user]);
  const host = hostname();
  if (host && host.length >= 4) needles.push(['machine name', host]);
  const hits = [];
  const seen = new Set();
  for (const [kind, n] of needles) {
    const i = text.indexOf(n.toLowerCase());
    if (i >= 0 && !seen.has(`${kind}@${i}`)) {
      seen.add(`${kind}@${i}`);
      hits.push({ kind, offset: i });
    }
  }
  return hits;
}

// ---------------------------------------------------------------- release-file

async function releaseFile() {
  const blend = join(dir, 'cyberpunk_market.blend');
  const issues = [];
  if (!existsSync(blend)) {
    report('release-file', [`no ${basename(blend)} in ${rel(dir)}`], '');
    return null;
  }
  const mb = statSync(blend).size / 1e6;
  if (mb >= BLEND_MAX_MB) issues.push(`the file is ${mb.toFixed(1)} MB (at most ${BLEND_MAX_MB})`);
  let compressed = false;
  try {
    const b = blendBytes(readFileSync(blend));
    compressed = b.compressed;
    if (b.bytes.subarray(0, 7).toString('latin1') !== 'BLENDER') issues.push('not a .blend file (no BLENDER header after decompression)');
    for (const h of identifyingHits(b.bytes)) issues.push(`${/^[aeiou]/.test(h.kind) ? "an" : "a"} ${h.kind} of this machine at byte ${h.offset} of the ${compressed ? 'decompressed ' : ''}file`);
  } catch (e) {
    issues.push(`the file's bytes could not be read: ${e.message}`);
  }
  const resPath = join(work, 'release_file.json');
  const r = await blenderScript(join(ROOT, 'tools', 'release_file_check.py'),
    ['--result', resPath, '--outdir', join(work, 'renders')], { blend, noScripts: true, echo: false });
  let res = null;
  try { res = JSON.parse(readFileSync(resPath, 'utf8')); } catch { /* below */ }
  if (!res) {
    issues.push(`Blender could not check the file: ${tail(r.out, 6).replace(/\n/g, ' | ')}`);
    report('release-file', issues, '');
    return null;
  }
  issues.push(...res.issues);
  // The render size the file was saved with, before release_file_check.py set its own: a user
  // who opens the file and renders a still gets this (review round 1, finding 7).
  const sv = res.saved_render;
  const savedOk = !!sv && sv.res?.[0] === STILL_W && sv.res?.[1] === STILL_H && sv.percentage === 100;
  if (!savedOk) {
    issues.push(sv ? `the file is saved to render at ${sv.res[0]}x${sv.res[1]} at ${sv.percentage}% `
      + `(${Math.round((sv.res[0] * sv.percentage) / 100)}x${Math.round((sv.res[1] * sv.percentage) / 100)}), not ${STILL_W}x${STILL_H} at 100%`
      : 'the file\'s saved render size was not read');
  }
  const missing = res.expected.filter((n) => !res.cameras.includes(n));
  if (missing.length) issues.push(`still camera${missing.length > 1 ? 's' : ''} missing: ${missing.join(', ')}`);
  if (!res.cameras.includes(HERO)) issues.push('no hero camera');
  if (res.cameras.length < MIN_STILLS) issues.push(`${res.cameras.length} still cameras (at least ${MIN_STILLS})`);
  for (const [n, v] of Object.entries(res.renders)) {
    if (v.mean < NOT_BLACK_MEAN || v.p99 < NOT_BLACK_P99) issues.push(`camera ${n} renders black (mean ${v.mean}, p99 ${v.p99})`);
  }
  const quals = [];
  if (res.device !== 'CUDA') quals.push(`rendered on ${res.device}`);
  if (res.scene_camera !== HERO) quals.push(`the file's camera is ${res.scene_camera ?? 'none'}, not the hero`);
  report('release-file', issues,
    `${mb.toFixed(1)} MB${compressed ? ' compressed' : ''}, no identifying string; saved to render at ${STILL_W}x${STILL_H} at 100%; ` +
    `opened without scripts: ${res.images} images packed, ` +
    `${res.drivers} drivers all simple, no external path; ${res.cameras.length} still cameras (hero present), each renders, none black`, quals);
  return res;
}

// ---------------------------------------------------------------- release-stills

/** {width, height} from a JPEG's start-of-frame marker, or null. */
function jpegSize(buf) {
  if (buf.length < 4 || buf[0] !== 0xff || buf[1] !== 0xd8) return null;
  let i = 2;
  while (i + 4 <= buf.length) {
    if (buf[i] !== 0xff) return null;
    let m = buf[i + 1];
    while (m === 0xff && i + 2 < buf.length) { i++; m = buf[i + 1]; }
    if (m === 0xd8 || m === 0x01 || (m >= 0xd0 && m <= 0xd7)) { i += 2; continue; }
    if (m === 0xd9 || m === 0xda) return null;
    const len = buf.readUInt16BE(i + 2);
    if ([0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf].includes(m)) {
      return { height: buf.readUInt16BE(i + 5), width: buf.readUInt16BE(i + 7) };
    }
    i += 2 + len;
  }
  return null;
}

/** A still decoded by ffmpeg to a THUMB_W x THUMB_H RGB thumbnail in 0..1, or null. */
function thumbnail(path) {
  const r = spawnSync('ffmpeg', ['-v', 'error', '-i', path, '-vf', `scale=${THUMB_W}:${THUMB_H}:flags=area`,
    '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], { maxBuffer: 1 << 24 });
  if (r.status !== 0 || !r.stdout || r.stdout.length !== THUMB_W * THUMB_H * 3) return null;
  const a = new Float32Array(r.stdout.length);
  for (let i = 0; i < a.length; i++) a[i] = r.stdout[i] / 255;
  return a;
}

function lumaStats(a) {
  const n = a.length / 3;
  const l = new Float32Array(n);
  let sum = 0;
  for (let i = 0; i < n; i++) {
    l[i] = 0.2126 * a[3 * i] + 0.7152 * a[3 * i + 1] + 0.0722 * a[3 * i + 2];
    sum += l[i];
  }
  const sorted = Array.from(l).sort((x, y) => x - y);
  return { mean: sum / n, p99: sorted[Math.min(n - 1, Math.floor(0.99 * n))] };
}

// A still's header (everything before the first start-of-scan marker) holds no render
// stamp and no file path: Blender's default metadata writes the .blend's own path, the date
// and the render time into a JPEG's comment segments (the stranger's pass, 2026-12-15;
// added by the orchestrator under T09). Cycles' own statistics (Blender:cycles.*: samples
// and timings) are left alone. Says what kind of string, never the string.
const STAMP_PATTERNS = [
  [/Blender:(File|Date|Time|Hostname|Note|Scene|Camera|Lens|Frame|Marker|Memory)|RenderTime/, 'Blender stamp metadata'],
  [/[A-Za-z]:[\\/][^\0]{2}/, 'a drive path'],
  [/\/(Users|home)\//, 'a home-folder path'],
];

function stampIn(buf) {
  let end = buf.length;
  for (let i = 2; i + 1 < buf.length; i++) {
    if (buf[i] === 0xff && buf[i + 1] === 0xda) { end = i; break; }
  }
  const head = buf.subarray(0, end).toString('latin1');
  for (const [re, what] of STAMP_PATTERNS) if (re.test(head)) return what;
  return '';
}

function releaseStills(fileRes) {
  const sdir = join(dir, 'stills');
  const issues = [];
  if (!existsSync(sdir)) {
    report('release-stills', [`no stills folder in ${rel(dir)}`], '');
    return;
  }
  const files = readdirSync(sdir).filter((f) => /\.jpe?g$/i.test(f)).sort();
  const names = files.map((f) => f.replace(/\.jpe?g$/i, ''));
  if (files.length < MIN_STILLS) issues.push(`${files.length} JPEG stills (at least ${MIN_STILLS})`);
  if (!names.includes(HERO)) issues.push('no hero still (hero.jpg)');
  if (fileRes) {
    const noStill = fileRes.cameras.filter((c) => !names.includes(c));
    const noCam = names.filter((n) => !fileRes.cameras.includes(n));
    if (noStill.length) issues.push(`no still for camera${noStill.length > 1 ? 's' : ''} ${noStill.join(', ')}`);
    if (noCam.length) issues.push(`still${noCam.length > 1 ? 's' : ''} without a camera in the file: ${noCam.join(', ')}`);
  }
  const thumbs = {};
  let maxMb = 0;
  for (const f of files) {
    const p = join(sdir, f);
    const n = f.replace(/\.jpe?g$/i, '');
    const buf = readFileSync(p);
    const mb = buf.length / 1e6;
    maxMb = Math.max(maxMb, mb);
    const sz = jpegSize(buf);
    if (!sz) { issues.push(`${f} is not a readable JPEG`); continue; }
    if (sz.width !== STILL_W || sz.height !== STILL_H) issues.push(`${f} is ${sz.width}x${sz.height}, not ${STILL_W}x${STILL_H}`);
    if (mb > STILL_MAX_MB) issues.push(`${f} is ${mb.toFixed(1)} MB (at most ${STILL_MAX_MB})`);
    const stamp = stampIn(buf);
    if (stamp) issues.push(`${f} carries ${stamp} in its header`);
    const t = thumbnail(p);
    if (!t) { issues.push(`${f} could not be decoded by ffmpeg`); continue; }
    const st = lumaStats(t);
    if (st.mean < NOT_BLACK_MEAN || st.p99 < NOT_BLACK_P99) issues.push(`${f} is black (mean ${st.mean.toFixed(4)}, p99 ${st.p99.toFixed(3)})`);
    thumbs[n] = t;
  }
  const keys = Object.keys(thumbs);
  const madOf = (a, b) => {
    let d = 0;
    for (let k = 0; k < a.length; k++) d += Math.abs(a[k] - b[k]);
    return d / a.length;
  };
  let least = Infinity;
  let leastPair = '';
  for (let i = 0; i < keys.length; i++) {
    for (let j = i + 1; j < keys.length; j++) {
      const d = madOf(thumbs[keys[i]], thumbs[keys[j]]);
      if (d < least) { least = d; leastPair = `${keys[i]}/${keys[j]}`; }
      if (d < DIFFERENT_MEAN) issues.push(`${keys[i]} and ${keys[j]} are the same picture (mean difference ${d.toFixed(4)})`);
    }
  }
  // Each still is its own camera's picture: nearest that camera's small render, luma alike.
  const match = [];
  const renders = {};
  if (!fileRes) issues.push('the stills were not compared with the file\'s renders: release-file did not run');
  else {
    for (const [c, v] of Object.entries(fileRes.renders)) {
      const t = v.png && existsSync(v.png) ? thumbnail(v.png) : null;
      if (t) renders[c] = t;
      else issues.push(`camera ${c}'s small render could not be read`);
    }
  }
  for (const n of keys) {
    if (!renders[n]) continue;
    const own = madOf(thumbs[n], renders[n]);
    let near = { c: '', d: Infinity };
    for (const [c, t] of Object.entries(renders)) {
      if (c === n) continue;
      const d = madOf(thumbs[n], t);
      if (d < near.d) near = { c, d };
    }
    const ls = lumaStats(thumbs[n]).mean;
    const lr = lumaStats(renders[n]).mean;
    const off = lr > 0 ? Math.abs(ls / lr - 1) : Infinity;
    match.push({ n, own, near, off });
    if (near.c && near.d <= own) {
      issues.push(`${n}.jpg is nearer camera ${near.c}'s render (${near.d.toFixed(3)}) than its own camera's (${own.toFixed(3)})`);
    }
    if (!(off <= STILL_LUMA_TOL)) {
      issues.push(`${n}.jpg's mean luma ${ls.toFixed(3)} is ${(off * 100).toFixed(1)}% off its camera's render (${lr.toFixed(3)}; at most ${STILL_LUMA_TOL * 100}%)`);
    }
  }
  if (match.length) {
    console.log(`[release-check]      stills against the file's renders: ${match.map((m) => `${m.n} own ${m.own.toFixed(3)}, `
      + `nearest other ${m.near.c} ${m.near.d.toFixed(3)}, luma ${(m.off * 100).toFixed(1)}% off`).join('; ')}`);
  }
  const worstOff = match.reduce((m, x) => Math.max(m, x.off), 0);
  const tightest = match.reduce((m, x) => Math.min(m, x.near.d / x.own), Infinity);
  report('release-stills', issues,
    `${files.length} stills, each ${STILL_W}x${STILL_H}, largest ${maxMb.toFixed(1)} MB, hero present, one per camera, none black; ` +
    `least different pair ${leastPair} (mean difference ${Number.isFinite(least) ? least.toFixed(3) : 'n/a'}); ` +
    `each still nearest its own camera's render (the nearest other at least ${Number.isFinite(tightest) ? tightest.toFixed(2) : 'n/a'}x as far), ` +
    `luma at most ${(worstOff * 100).toFixed(1)}% off it (at most ${STILL_LUMA_TOL * 100}%)`);
}

// ---------------------------------------------------------------- run

console.log(`[release-check] ${rel(dir)}`);
const blenderVersion = (await run(findBlender(), ['-b', '--factory-startup', '--version'], { echo: false })).out
  .match(/Blender (\d+\.\d+\.\d+)/)?.[1] ?? 'unknown';
const fileRes = await releaseFile();
releaseStills(fileRes);
const pass = cases.every((c) => c.outcome === 'pass');
console.log(`[release-check] ${pass ? 'PASS' : 'FAIL'} in ${secs(Date.now() - t0)}`);
if (resultFile) {
  writeFileSync(resultFile, JSON.stringify({
    schema: 'gcg-result/1',
    environment: { blender: blenderVersion, device: fileRes?.device ?? 'unknown', platform: process.platform, node: process.version, mode: 'release' },
    cases: cases.map((c) => ({ id: c.id, outcome: c.outcome, ...(c.qualifications.length ? { qualifications: c.qualifications } : {}) })),
  }, null, 1));
}
process.exit(pass ? 0 : 1);
