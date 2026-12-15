// Adapted from Cyberpunk_building (MIT), scripts/build.mjs, 2026-12-14.
// Headless build of the scene: node scripts/build.mjs [--only a,b] [--skip a,b] [--out path]
//   [--extra-modules DIR]
// Runs src/build.py in a fresh Blender; prints its per-module lines; exits with its status.
import { join } from 'node:path';
import { ROOT, blenderScript, secs, tail } from './lib/blender.mjs';

const args = process.argv.slice(2);
const r = await blenderScript(join(ROOT, 'src', 'build.py'), args);
if (r.code !== 0) console.log(tail(r.out));
console.log(`[build.mjs] ${r.code === 0 ? 'ok' : 'FAILED'} in ${secs(r.ms)}`);
process.exit(r.code);
