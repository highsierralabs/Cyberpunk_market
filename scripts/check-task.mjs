// Adapted from Cyberpunk_building (MIT), scripts/check-task.mjs, 2026-12-14.
// The per-task check: node scripts/check-task.mjs <Tnn> [--extra-modules DIR]
//
// For the plan plans/<Tnn>-*.md: py-compile the Python files it owns; run its module's unit
// tests (tests/<module>; T00: tests/core); build core plus that module alone
// (.tmp/<Tnn>/check.blend; T00: no module; T08: the whole scene); run the scene checks that
// need only that module (T08: all of them) on the saved file in a fresh Blender; render one
// harness preview to .tmp/<Tnn>/check.png (480x270, 16 samples). Prints each step and exits
// 0 when every step passes, else 1. Safe beside other tasks' checks: it writes only under
// .tmp/<Tnn>/.
import { existsSync, mkdirSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT, blenderScript, rel, secs, tail, walk } from './lib/blender.mjs';
import { MODULES, build, printCase, printMember, pyCompile, sceneChecks, setPrefix, unitTests } from './lib/steps.mjs';

setPrefix('[check-task]');

const argv = process.argv.slice(2);
const task = argv.find((a) => /^T\d\d$/.test(a));
if (!task) {
  console.log('usage: node scripts/check-task.mjs <Tnn> [--extra-modules DIR]');
  process.exit(2);
}
const xi = argv.indexOf('--extra-modules');
const extraArgs = xi >= 0 ? ['--extra-modules', argv[xi + 1]] : [];
const planFile = readdirSync(join(ROOT, 'plans')).find((f) => f.startsWith(task + '-') && f.endsWith('.md'));
if (!planFile) {
  console.log(`[check-task] no plan plans/${task}-*.md`);
  process.exit(2);
}
const text = readFileSync(join(ROOT, 'plans', planFile), 'utf8').replace(/\r\n/g, '\n');
const fm = text.match(/^---\n([\s\S]*?)\n---/);
const ownsRaw = fm ? (fm[1].match(/owns:\s*\[([\s\S]*?)\]/) || [])[1] ?? '' : '';
const owns = ownsRaw.split(',').map((s) => s.trim()).filter(Boolean);
const modMatch = owns.map((o) => o.match(/^src\/cpm\/(\w+)\/\*\*$/)).find((m) => m && m[1] !== 'core');
const module = modMatch ? modMatch[1] : null;
const isCore = task === 'T00';
const whole = module === 'shots';
const work = join(ROOT, '.tmp', task);
mkdirSync(work, { recursive: true });

// owned Python files
const py = [];
for (const o of owns) {
  if (o.endsWith('/**')) py.push(...walk(join(ROOT, o.slice(0, -3)), /\.py$/));
  else if (o.endsWith('.py') && existsSync(join(ROOT, o))) py.push(join(ROOT, o));
}
console.log(`[check-task] ${task} (${planFile}): module ${module ?? (isCore ? 'core' : 'none')}, ${py.length} owned Python files`);
const steps = [];
const t0 = Date.now();

let s = py.length ? await pyCompile(py) : { id: 'py-compile', outcome: 'skip', note: 'no Python file owned yet', ms: 0, qualifications: [] };
steps.push(s); printMember(s);

const testModule = isCore ? 'core' : module;
if (testModule) {
  s = await unitTests(testModule, join(work, 'unit.json'), extraArgs);
  if (s.outcome === 'skip' && !isCore) s.note = `no tests in tests/${testModule} yet`;
  steps.push(s); printMember(s);
}

const blend = join(work, 'check.blend');
const only = whole ? [] : ['--only', module ?? 'none'];
const b = await build(blend, [...only, ...extraArgs]);
steps.push(b); printMember(b);
if (module && b.outcome === 'pass' && !b.present.includes(module)) {
  const nm = { id: 'module-present', outcome: 'fail', note: `cpm.${module} did not build: not present`, ms: 0, qualifications: [] };
  steps.push(nm); printMember(nm);
}

if (b.outcome === 'pass') {
  const sc = await sceneChecks(blend, join(work, 'checks.json'), { module: whole ? 'all' : (module ?? 'none'), outdir: join(work, 'checks') });
  const n = (o) => sc.cases.filter((c) => c.outcome === o).length;
  const sm = { id: 'scene-checks', ms: sc.ms, qualifications: [],
    outcome: !sc.cases.length ? 'fail' : (n('fail') ? 'fail' : 'pass'),
    note: sc.cases.length ? `${sc.cases.length} cases: ${n('pass')} pass, ${n('fail')} fail, ${n('skip')} skip` : (sc.error || 'did not run') };
  steps.push(sm); printMember(sm);
  for (const c of sc.cases) {
    printCase(c);
    // A part a case did not run (a camera or a thing absent from one module's build) says so
    // here, as the gate does under its verdict: a pass is not read as covering it.
    for (const q of c.qualifications ?? []) console.log(`[check-task]          qualified: ${q}`);
  }
}

const png = join(work, 'check.png');
const view = module && !whole ? module : 'hero';
const hOnly = whole ? MODULES.join(',') : (module ?? 'none');
const h = await blenderScript(join(ROOT, 'src', 'harness.py'),
  ['--only', hOnly, '--view', view, '--out', png, '--res', '480x270', '--samples', '16', ...extraArgs], { echo: false });
const hs = { id: 'preview', outcome: h.code === 0 && existsSync(png) ? 'pass' : 'fail', ms: h.ms, qualifications: [],
  note: h.code === 0 ? `${rel(png)} (view ${view}) - open it and look` : tail(h.out, 10) };
steps.push(hs); printMember(hs);

const bad = steps.filter((x) => x.outcome === 'fail').map((x) => x.id);
console.log(`[check-task] ${task} ${bad.length ? 'FAIL: ' + bad.join(', ') : 'PASS'} in ${secs(Date.now() - t0)}`);
process.exit(bad.length ? 1 : 0);
