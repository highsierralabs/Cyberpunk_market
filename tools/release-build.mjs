// T09: build the release's scene file and stills.
//
//   node tools/release-build.mjs <dir> [--skip-build] [--res WxH] [--samples N] [--shot a,b]
//
// 1. Builds the scene from source into build/cyberpunk_market.blend (src/build.py; skipped
//    with --skip-build, which uses the build already there).
// 2. Saves <dir>/cyberpunk_market.blend from it: every image packed, the file browsers'
//    remembered folder cleared, the hero the scene's camera, compressed (tools/release_save.py).
// 3. Renders the stills from the saved release file, opened without allowing scripts, into
//    <dir>/stills/<name>.jpg (JPEG quality 95) at the file's own settings (3840x2160, 128
//    samples denoised, frame 1). --res, --samples and --shot are for a quick trial only: a
//    release made with them fails tools/release-check.mjs.
// Writes <dir>/release-build.json (the file's size, each still's render time, the device,
// how many Blender processes were running at the start) and exits 0 when all three steps
// passed. The film is T10's (showcase/showcase.mjs).
import { existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { blenderScript, tail } from '../scripts/lib/blender.mjs';
import { ROOT, blenderProcesses, parseArgs, rel, renderStills, secs } from './lib.mjs';

let o;
try {
  o = parseArgs(process.argv.slice(2), ['--res', '--samples', '--shot', '--shots'], ['--skip-build']);
} catch (e) {
  console.log(`[release-build] ${e.message}`);
  process.exit(2);
}
if (o._.length !== 1) {
  console.log('usage: node tools/release-build.mjs <dir> [--skip-build] [--res WxH] [--samples N] [--shot a,b]');
  process.exit(2);
}
const dir = resolve(o._[0]);
mkdirSync(join(dir, 'stills'), { recursive: true });
const t0 = Date.now();
const record = { started: new Date().toISOString(), other_blender_processes_at_start: blenderProcesses(), steps: {} };
const fail = (step, why) => {
  console.log(`[release-build] ${step} FAIL\n${why}`);
  record.steps[step] = { outcome: 'fail' };
  writeFileSync(join(dir, 'release-build.json'), JSON.stringify(record, null, 1));
  process.exit(1);
};

const built = join(ROOT, 'build', 'cyberpunk_market.blend');
if (!o['skip-build']) {
  console.log('[release-build] building the scene from source');
  const b = await blenderScript(join(ROOT, 'src', 'build.py'), ['--out', built], { echo: false });
  const saved = b.out.split(/\r?\n/).find((l) => l.startsWith('[build] saved')) ?? '';
  const missing = b.out.split(/\r?\n/).find((l) => l.startsWith('[build] modules not present')) ?? '';
  if (b.code !== 0 || !existsSync(built)) fail('build', tail(b.out, 15));
  if (!/not present: none/.test(missing)) fail('build', `a module is missing: ${missing}`);
  console.log(`[release-build] build PASS ${secs(b.ms)}: ${saved.replace('[build] ', '')}`);
  record.steps.build = { outcome: 'pass', seconds: b.ms / 1000 };
} else if (!existsSync(built)) {
  fail('build', `--skip-build given and there is no ${rel(built)}`);
} else {
  record.steps.build = { outcome: 'skipped' };
}

const blend = join(dir, 'cyberpunk_market.blend');
const s = await blenderScript(join(ROOT, 'tools', 'release_save.py'), ['--out', blend], { blend: built, noScripts: true, echo: false });
if (s.code !== 0 || !existsSync(blend)) fail('save', tail(s.out, 15));
const mb = statSync(blend).size / 1e6;
for (const l of s.out.split(/\r?\n/).filter((l) => l.startsWith('[release]'))) console.log(`[release-build] ${l.slice(10)}`);
console.log(`[release-build] save PASS ${secs(s.ms)}: ${rel(blend)} ${mb.toFixed(1)} MB`);
record.steps.save = { outcome: 'pass', seconds: s.ms / 1000 };
record.blend = { file: 'cyberpunk_market.blend', megabytes: Number(mb.toFixed(2)) };
if (mb >= 95) fail('save', `the released file is ${mb.toFixed(1)} MB: GitHub refuses files over 100 MB; keep it well under`);

console.log('[release-build] rendering the stills from the released file');
const r = await renderStills(blend, join(dir, 'stills'), { shots: o.shot ?? o.shots, res: o.res, samples: o.samples, format: 'jpg' });
if (r.code !== 0 || !r.summary) fail('stills', tail(r.out, 15));
record.stills = r.summary;
record.steps.stills = { outcome: 'pass', seconds: r.ms / 1000 };
record.quick_trial = Boolean(o.res || o.samples || o.shot || o.shots);
record.seconds = (Date.now() - t0) / 1000;
writeFileSync(join(dir, 'release-build.json'), JSON.stringify(record, null, 1));
const st = r.summary;
console.log(`[release-build] stills PASS ${secs(r.ms)}: ${st.stills.length} at ${st.res[0]}x${st.res[1]}, ${st.samples} samples, ` +
  `device ${st.device}; other Blender processes at start: ${record.other_blender_processes_at_start ?? 'unknown'}`);
for (const x of st.stills) console.log(`[release-build]   ${x.name.padEnd(12)} ${x.seconds.toFixed(1).padStart(7)} s  ${(x.bytes / 1e6).toFixed(2)} MB`);
if (record.quick_trial) console.log('[release-build] quick trial (--res/--samples/--shot): not a release');
console.log(`[release-build] PASS in ${secs(Date.now() - t0)} -> ${rel(dir)}`);
process.exit(0);
