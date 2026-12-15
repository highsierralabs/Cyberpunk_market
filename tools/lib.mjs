// T09: what the stills tools share. No dependencies beyond Node and the repository's
// scripts/lib/blender.mjs (Blender's path, running a script headless).
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT, blenderScript, rel, secs } from '../scripts/lib/blender.mjs';

export { ROOT, rel, secs };

/** The number of Blender processes running now (Windows: tasklist; elsewhere: ps), or null
 *  when it cannot be read. Timing figures are evidence only when it is 0. */
export function blenderProcesses() {
  if (process.platform === 'win32') {
    const r = spawnSync('tasklist', ['/FI', 'IMAGENAME eq blender.exe', '/FO', 'CSV', '/NH'], { encoding: 'utf8' });
    if (r.status !== 0) return null;
    return r.stdout.split(/\r?\n/).filter((l) => /^"blender\.exe"/i.test(l)).length;
  }
  const r = spawnSync('ps', ['-A', '-o', 'comm='], { encoding: 'utf8' });
  if (r.status !== 0) return null;
  return r.stdout.split(/\n/).filter((l) => /(^|\/)blender$/i.test(l.trim())).length;
}

/** Render stills from a .blend with tools/render_stills.py; resolves {code, out, summary}. */
export async function renderStills(blend, outDir, { shots, res, samples, format = 'jpg', frame, quality } = {}) {
  const summaryPath = join(outDir, 'render-stills.json');
  const args = ['--out', outDir, '--format', format, '--summary', summaryPath];
  if (shots) args.push('--shots', shots);
  if (res) args.push('--res', res);
  if (samples) args.push('--samples', String(samples));
  if (frame) args.push('--frame', String(frame));
  if (quality) args.push('--quality', String(quality));
  const others = blenderProcesses();
  const r = await blenderScript(join(ROOT, 'tools', 'render_stills.py'), args, { blend, noScripts: true, echo: true, prefix: '  ' });
  let summary = null;
  if (existsSync(summaryPath)) {
    try { summary = JSON.parse(readFileSync(summaryPath, 'utf8')); } catch { summary = null; }
  }
  if (summary) summary.other_blender_processes_at_start = others;
  return { code: r.code, out: r.out, summary, ms: r.ms };
}

/** Split argv into {_: [positional], name: value} for the flags named (each takes a value)
 *  and the boolean flags named. */
export function parseArgs(argv, names, bools = []) {
  const o = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (bools.includes(a)) o[a.slice(2)] = true;
    else if (names.includes(a)) {
      if (i + 1 >= argv.length) throw new Error(`${a} needs a value`);
      o[a.slice(2)] = argv[++i];
    } else if (a.startsWith('--')) throw new Error(`unknown option ${a}`);
    else o._.push(a);
  }
  return o;
}
