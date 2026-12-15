// Adapted from Cyberpunk_building (MIT), scripts/harness.mjs, 2026-12-14.
// The dev harness: node scripts/harness.mjs --only <module|none> --view <name> --out <png>
//   [--res 960x540] [--samples 32] [--atmos] [--frame N] [--cam "x,y,z;tx,ty,tz;lens"]
//   [--massing] [--save x.blend] [--extra-modules DIR]
// Runs src/harness.py in a fresh Blender and prints where the PNG went.
import { join } from 'node:path';
import { ROOT, blenderScript, secs, tail } from './lib/blender.mjs';

const args = process.argv.slice(2);
const r = await blenderScript(join(ROOT, 'src', 'harness.py'), args);
if (r.code !== 0) console.log(tail(r.out));
console.log(`[harness.mjs] ${r.code === 0 ? 'ok' : 'FAILED'} in ${secs(r.ms)}`);
process.exit(r.code);
