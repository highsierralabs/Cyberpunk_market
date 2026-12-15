// Adapted from Cyberpunk_building (MIT), scripts/gate.mjs, 2026-12-14.
// The gate (architecture.md §6): node scripts/gate.mjs [--allow-missing] [--extra-modules DIR]
//
// Members, in order, each printed with its result and time: plans-check (--unowned),
// py-compile (src/, tests/, tools/, scripts/, showcase/ with Blender's Python), unit-tests
// (every tests/<module>), build (from an empty factory scene to
// build/gate/cyberpunk_market.blend), modules-present, scene-checks (every case of
// tests/checks and the modules' contributed checks, run on the saved file in a fresh Blender
// that does not allow scripts, pictures at 480x270, 16 samples), and moves-through-stills
// (T10's showcase/check_moves.py on the saved file; see steps.mjs). Then GATE PASS or GATE
// FAIL and the gate's time, and under it every line that qualifies the pass (a module not
// present, a skipped case, a CPU fallback, a pass with a stated limit).
//
// A module not present fails the gate unless --allow-missing is given; then the gate can
// pass, and says which modules were missing. Without it, a skipped scene check or a missing
// showcase/check_moves.py fails too. --extra-modules DIR is for testing the gate on
// toy modules outside the tree; it is printed as a qualification.
//
// Under the evidence runner (GCG_RUN_ID and GCG_RESULT set) it writes its cases to
// GCG_RESULT in the gcg-result/1 form: one case per member and per scene check, plain ids.
// GCG_RUN_ID and GCG_RESULT are taken out of every child's environment.
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT, findBlender, run, secs } from './lib/blender.mjs';
import { MODULES, build, movesThroughStills, plansCheck, printCase, printMember, pyCompile, sceneChecks, unitTests } from './lib/steps.mjs';

const GATE_BUDGET_S = 600;
const argv = process.argv.slice(2);
const allowMissing = argv.includes('--allow-missing');
const xi = argv.indexOf('--extra-modules');
const extra = xi >= 0 ? argv[xi + 1] : null;
const resultFile = process.env.GCG_RUN_ID && process.env.GCG_RESULT ? process.env.GCG_RESULT : null;
for (const k of ['GCG_RUN_ID', 'GCG_RESULT']) delete process.env[k];

const t0 = Date.now();
const work = join(ROOT, '.tmp', 'gate');
rmSync(work, { recursive: true, force: true });
mkdirSync(work, { recursive: true });
const members = [];
const quals = [];
const extraArgs = extra ? ['--extra-modules', extra] : [];
if (extra) quals.push('gate: toy modules from an extra path were built (test only, not the tree)');

const blenderVersion = (await run(findBlender(), ['-b', '--factory-startup', '--version'], { echo: false })).out
  .match(/Blender (\d+\.\d+\.\d+)/)?.[1] ?? 'unknown';
console.log(`[gate] Blender ${blenderVersion}, node ${process.version}${allowMissing ? ', --allow-missing' : ''}`);
let m = await plansCheck();
members.push(m); printMember(m);
m = await pyCompile(['src', 'tests', 'tools', 'scripts', 'showcase'].map((d) => join(ROOT, d)));
members.push(m); printMember(m);
m = await unitTests(null, join(work, 'unit.json'), extraArgs);
members.push(m); printMember(m);
quals.push(...m.qualifications);
const blend = join(ROOT, 'build', 'gate', 'cyberpunk_market.blend');
const b = await build(blend, extraArgs);
members.push(b); printMember(b);
if (b.outcome === 'pass' && b.ms > 240000) quals.push(`build: ${secs(b.ms)}, over the 4-minute target`);
const mp = { id: 'modules-present', ms: 0, qualifications: [] };
if (b.outcome !== 'pass') Object.assign(mp, { outcome: 'fail', note: 'the build failed' });
else if (!b.missing.length) Object.assign(mp, { outcome: 'pass', note: `all ${MODULES.length} modules present` });
else if (allowMissing) {
  Object.assign(mp, { outcome: 'pass', note: `not present: ${b.missing.join(', ')} (allowed)` });
  mp.qualifications.push(`modules not present: ${b.missing.join(', ')}`);
} else Object.assign(mp, { outcome: 'fail', note: `not present: ${b.missing.join(', ')}` });
members.push(mp); printMember(mp);
quals.push(...mp.qualifications);

let cases = [];
let device = 'not rendered';
if (b.outcome === 'pass') {
  const sc = await sceneChecks(blend, join(work, 'checks.json'), { module: 'all', outdir: join(work, 'pictures'), allowMissing });
  const sm = { id: 'scene-checks', ms: sc.ms, qualifications: [] };
  cases = sc.cases;
  device = sc.device;
  const n = (o) => cases.filter((c) => c.outcome === o).length;
  if (!cases.length) Object.assign(sm, { outcome: 'fail', note: 'no result: ' + (sc.error || 'the checks did not run') });
  else Object.assign(sm, { outcome: n('fail') ? 'fail' : 'pass', note: `${cases.length} cases: ${n('pass')} pass, ${n('fail')} fail, ${n('skip')} skip; device ${device}` });
  members.push(sm); printMember(sm);
  for (const c of cases) {
    printCase(c);
    for (const q of c.qualifications ?? []) quals.push(`${c.id}: ${q}`);
  }
} else {
  members.push({ id: 'scene-checks', ms: 0, qualifications: [], outcome: 'fail', note: 'not run: no build' });
  console.log('[gate] scene-checks     not run: no build');
}
const mv = b.outcome === 'pass'
  ? await movesThroughStills(blend, join(work, 'moves.json'), allowMissing)
  : { id: 'moves-through-stills', outcome: 'fail', note: 'not run: no build', ms: 0, qualifications: [] };
members.push(mv); printMember(mv);
quals.push(...mv.qualifications.map((q) => `moves-through-stills: ${q}`));

const secsTotal = (Date.now() - t0) / 1000;
if (secsTotal > GATE_BUDGET_S) quals.push(`gate: ${secsTotal.toFixed(0)} s, over its ${GATE_BUDGET_S} s budget`);
const failed = members.filter((x) => x.outcome === 'fail').map((x) => x.id)
  .concat(cases.filter((c) => c.outcome === 'fail').map((c) => c.id));
const pass = failed.length === 0;
console.log(`${pass ? 'GATE PASS' : 'GATE FAIL'} in ${secsTotal.toFixed(1)} s (budget ${GATE_BUDGET_S} s)${pass ? '' : ': ' + failed.join(', ')}`);
if (quals.length) {
  console.log(pass ? 'The pass is qualified:' : 'Qualifications:');
  for (const q of quals) console.log('  - ' + q);
}

if (resultFile) {
  const out = {
    schema: 'gcg-result/1',
    environment: {
      blender: blenderVersion,
      device: String(device),
      platform: process.platform,
      node: process.version,
      mode: allowMissing ? 'allow-missing' : 'full',
    },
    cases: [
      ...members.map((x) => ({ id: x.id, outcome: x.outcome, ...(x.qualifications.length ? { qualifications: x.qualifications } : {}) })),
      ...cases.map((c) => ({ id: c.id, outcome: c.outcome, ...(c.qualifications?.length ? { qualifications: c.qualifications } : {}) })),
    ],
  };
  writeFileSync(resultFile, JSON.stringify(out, null, 1));
}
process.exit(pass ? 0 : 1);
