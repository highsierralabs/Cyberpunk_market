// T09: render the stills headless.
//
//   node tools/render-stills.mjs [--blend FILE] [--shot a,b] [--res WxH] [--samples N]
//                                [--out DIR] [--format jpg|png] [--frame N]
//
// Defaults: every still camera (tagged cpm_shot) of build/cyberpunk_market.blend at the file's
// own settings (3840x2160, 128 samples denoised, frame 1) into renders/stills/ as JPEG quality
// 95. The file is opened without allowing scripts and never saved. Prints each still's render
// time, how many Blender processes were running before it started (times are evidence only
// when none was), and writes <out>/render-stills.json. Exits 0 when every still was written.
import { existsSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { ROOT, parseArgs, rel, renderStills, secs } from './lib.mjs';

let o;
try {
  o = parseArgs(process.argv.slice(2), ['--blend', '--shot', '--shots', '--res', '--samples', '--out', '--format', '--frame']);
} catch (e) {
  console.log(`[render-stills] ${e.message}`);
  process.exit(2);
}
const blend = resolve(o.blend ?? join(ROOT, 'build', 'cyberpunk_market.blend'));
const out = resolve(o.out ?? join(ROOT, 'renders', 'stills'));
const format = o.format ?? 'jpg';
if (!existsSync(blend)) {
  console.log(`[render-stills] no file ${blend}: build it first (node scripts/build.mjs)`);
  process.exit(2);
}
if (!['jpg', 'png'].includes(format)) {
  console.log('[render-stills] --format is jpg or png');
  process.exit(2);
}
console.log(`[render-stills] ${rel(blend)} -> ${rel(out)}`);
const r = await renderStills(blend, out, { shots: o.shot ?? o.shots, res: o.res, samples: o.samples, format, frame: o.frame });
const s = r.summary;
if (r.code !== 0 || !s) {
  console.log(r.out.split(/\r?\n/).filter((l) => /Error|Traceback|\[render\]/.test(l)).slice(-12).join('\n'));
  console.log(`[render-stills] FAIL (Blender exit ${r.code})`);
  process.exit(1);
}
writeFileSync(join(out, 'render-stills.json'), JSON.stringify(s, null, 1));
const others = s.other_blender_processes_at_start;
console.log(`[render-stills] ${s.stills.length} stills, ${s.res[0]}x${s.res[1]}, ${s.samples} samples, frame ${s.frame}, ` +
  `device ${s.device}; other Blender processes at start: ${others ?? 'unknown'}`);
for (const x of s.stills) console.log(`[render-stills]   ${x.name.padEnd(12)} ${x.seconds.toFixed(1).padStart(7)} s  ${(x.bytes / 1e6).toFixed(2)} MB`);
console.log(`[render-stills] done in ${secs(r.ms)}`);
process.exit(0);
