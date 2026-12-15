// Adapted from Cyberpunk_building (MIT), scripts/test.mjs, 2026-12-14.
// The in-Blender unit tests: node scripts/test.mjs [--module <name>] [--result path]
//   [--extra-modules DIR]
// Runs tests/run_tests.py; prints each test; exits 1 on a failure.
import { join } from 'node:path';
import { ROOT, blenderScript, parseArgs, secs, tail } from './lib/blender.mjs';

const o = parseArgs(process.argv.slice(2), ['--module', '--result', '--extra-modules']);
const result = o.result ?? join(ROOT, '.tmp', 'test', `${o.module ?? 'all'}.json`);
const a = ['--result', result];
if (o.module) a.push('--module', o.module);
if (o['extra-modules']) a.push('--extra-modules', o['extra-modules']);
const r = await blenderScript(join(ROOT, 'tests', 'run_tests.py'), a);
if (r.code !== 0 && !/\[test\] \d+ passed/.test(r.out)) console.log(tail(r.out));
console.log(`[test.mjs] ${r.code === 0 ? 'ok' : 'FAILED'} in ${secs(r.ms)}`);
process.exit(r.code);
