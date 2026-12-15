// Adapted from Cyberpunk_building (MIT), scripts/lib/blender.mjs, 2026-12-14.
// Find Blender, run it (or any program) and capture its output. No dependencies.
//
// Blender's path: the BLENDER environment variable if it names a file, else the first
// existing entry of stack.json's blender.candidates. Every child process gets the parent's
// environment without GCG_RUN_ID and GCG_RESULT (the evidence runner's variables belong to
// the gate alone).
import { spawn } from 'node:child_process';
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join, resolve, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');

export function rel(p) {
  return relative(ROOT, p).split(sep).join('/');
}

export function findBlender() {
  const env = process.env.BLENDER;
  if (env && existsSync(env)) return env;
  const stack = JSON.parse(readFileSync(join(ROOT, 'stack.json'), 'utf8'));
  for (const c of stack.blender.candidates) if (existsSync(c)) return c;
  throw new Error('Blender not found: set BLENDER or add its path to stack.json blender.candidates');
}

export function childEnv(extra = {}) {
  const e = { ...process.env, ...extra };
  delete e.GCG_RUN_ID;
  delete e.GCG_RESULT;
  return e;
}

const KEEP = /^\[(build|harness|test|checks|render|compile|rebuild)\]|Traceback|Error:|error:/;
const NOISE = /HIPEW initialization failed/;

/** Run a program; resolve {code, out, ms}. echo: print kept lines (or all with echo 'all'). */
export function run(exe, args, { echo = true, prefix = '', timeoutMs = 0, env, cwd = ROOT } = {}) {
  return new Promise((done) => {
    const t0 = Date.now();
    let out = '';
    let buf = '';
    const child = spawn(exe, args, { cwd, env: env ?? childEnv(), windowsHide: true, shell: false });
    const onData = (d) => {
      const s = d.toString();
      out += s;
      buf += s;
      let i;
      while ((i = buf.indexOf('\n')) >= 0) {
        const line = buf.slice(0, i).replace(/\r$/, '');
        buf = buf.slice(i + 1);
        if (NOISE.test(line)) continue;
        if (echo === 'all' || (echo && KEEP.test(line))) console.log(prefix + line);
      }
    };
    child.stdout.on('data', onData);
    child.stderr.on('data', onData);
    let timer = null;
    if (timeoutMs) timer = setTimeout(() => child.kill(), timeoutMs);
    child.on('error', (e) => {
      if (timer) clearTimeout(timer);
      done({ code: 127, out: out + String(e), ms: Date.now() - t0 });
    });
    child.on('close', (code) => {
      if (timer) clearTimeout(timer);
      if (buf && (echo === 'all' || (echo && KEEP.test(buf)))) console.log(prefix + buf);
      done({ code: code ?? 1, out, ms: Date.now() - t0 });
    });
  });
}

/** Run a Python script in a fresh headless Blender. blend: a file to open first;
 *  noScripts: open it without allowing scripts (-Y). */
export function blenderScript(script, scriptArgs = [], { blend, noScripts = false, ...opts } = {}) {
  const args = ['-b', '--factory-startup'];
  if (noScripts) args.push('-Y');
  if (blend) args.push(blend);
  args.push('--python-exit-code', '1', '-P', script, '--', ...scriptArgs);
  return run(findBlender(), args, opts);
}

/** The last n lines of an output, for a failure report. */
export function tail(out, n = 25) {
  return out.split(/\r?\n/).filter((l) => l && !NOISE.test(l)).slice(-n).join('\n');
}

/** Files under dir (recursive) whose name matches re. */
export function walk(dir, re = /.*/) {
  const outFiles = [];
  if (!existsSync(dir)) return outFiles;
  for (const name of readdirSync(dir)) {
    if (name === '__pycache__' || name === 'node_modules') continue;
    const p = join(dir, name);
    const st = statSync(p);
    if (st.isDirectory()) outFiles.push(...walk(p, re));
    else if (re.test(name)) outFiles.push(p);
  }
  return outFiles;
}

/** Split argv into {flags, rest}: flags named in `names` take a value. */
export function parseArgs(argv, names, bools = []) {
  const o = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (bools.includes(a)) o[a.slice(2)] = true;
    else if (names.includes(a)) o[a.slice(2)] = argv[++i];
    else o._.push(a);
  }
  return o;
}

export function secs(ms) {
  return (ms / 1000).toFixed(1) + ' s';
}
