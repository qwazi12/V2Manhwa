"""SOURCE-LEVEL SUITE RUNNER. Runs the regress suites that only read code and data, one at a time, and says plainly which it did not run.

  python3 regress/ci_source.py [--list] [--only NAME ...] [--timeout SECONDS] [--json FILE]

  DISCOVERY  every regress/*.py that is a suite. A file that only defines things, or that says it is "not a suite", is a HELPER and is listed.
  DEFERRED   a suite is read before it is run (never imported): its own source, the regress modules it imports, and the tool scripts it
             names in the commands it starts. It is DEFERRED, with the reasons, when any of them
               - imports a picture, film or sound codec library,
               - names a renderer, encoder or player (ffmpeg, Blender, Bloodshot, ...),
               - writes a picture or sound container by hand (PNG or WAV signature bytes),
               - names media files, writes binary files and can reach a codec library through its imports,
               - cannot be parsed, or runs other suites that are deferred.
             A deferred suite is not run and is never counted as passed. The reading errs on the side of deferring.
  GUARD      while a suite runs, the first folder on PATH holds stand-ins for the media tools that only leave a note and exit non-zero.
             A suite that reaches for one is reported BLOCKED-MEDIA (not passed, not failed): it belongs with the deferred ones.
             A tool called by absolute path is not caught by this; the reading above is the first line.
  RUN        each remaining suite in its own process, one after the other, never two at once, with PYTHONDONTWRITEBYTECODE=1 and a
             timeout (default 900 s). At the timeout the whole process group is stopped and the suite is recorded TIMEOUT.
  RECORD     exit code, seconds, and the case counts read from the suite's own output where it prints them.
  REPORT     a table and one JSON summary. Exit 1 if any suite failed or timed out, else 0. Deferred suites do not make it 0-with-a-pass:
             they are counted and named in the summary every time.

A suite that passes here has passed its own made-up cases on this source. That is not acceptance of the studio."""
import ast, json, os, re, signal, stat, subprocess, sys, tempfile, time
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKIP_DIRS = {'out', 'archive', '__pycache__', '.git'}
CODECS = {'cv2', 'PIL', 'imageio', 'moviepy', 'av', 'bpy', 'wave', 'soundfile', 'pydub', 'matplotlib', 'skimage', 'pygame', 'sounddevice', 'audioop', 'aifc', 'sunau'}
TOOLS = ('ffmpeg', 'ffprobe', 'ffplay', 'blender', 'bloodshot', 'afconvert', 'afplay', 'sox', 'magick', 'x264', 'x265', 'prores')
TOOL_RE = re.compile(r'(?i)(?<![a-z])(' + '|'.join(TOOLS) + r'|libx26[45])(?![a-z])')
MAGIC = (b'\x89PNG', b'IHDR', b'IDAT', b'RIFF', b'WAVEfmt', b'ftyp', b'moov')
MEDIA_EXT = re.compile(r'(?i)\.(png|jpe?g|webp|gif|exr|tiff?|bmp|mp4|mov|mkv|webm|avi|m4v|wav|mp3|aac|m4a|flac|ogg)(?![a-z0-9])')
DATA_ONLY_REVIEWED = frozenset({
    'f5_grounding_guard.py','f5_planner.py','f5_chapter_reader_execution.py',
    'f5_reader_launch.py','f5_chapter_reader_bridge.py','f5_reader_provider.py',
    'f5_narration.py','f6_metric_layout.py','f6_run_native.py','f6_hard_actions.py',
    'f6_loaded_catch.py','f6_morphology.py','f6_vertical_arrest.py','f6_plan_world.py',
    'f4_provider_guard.py','f4_production_preflight.py','dag_runner_adapter.py',
    'dag_process_worker.py','dag_sandbox_preflight.py','production_contract.py',
    'f4_project_factory.py','f_air_invariants.py','world_source_proof.py',
    'visibility_worker.py','prop_continuity.py','source_state_effects.py',
    'source_permission.py','f4_release_boundary.py','semantic_witness.py'
})
STUBS = ('ffmpeg', 'ffprobe', 'ffplay', 'blender', 'bloodshot', 'afconvert', 'afplay', 'sox', 'magick', 'convert', 'say', 'claude', 'codex', 'gemini', 'curl', 'wget')


def index():
    """{module name: [files]} of the tools, by file name; a name held by several files maps to all of them"""
    by = {}
    for p in ROOT.rglob('*.py'):
        if not SKIP_DIRS & set(p.relative_to(ROOT).parts): by.setdefault(p.stem, []).append(p)
    return by


@lru_cache(maxsize=2048)
def parse(p):
    try: return ast.parse(p.read_text())
    except (SyntaxError, UnicodeDecodeError, OSError): return None


def docstrings(tree):
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str):
            out.add(id(n.body[0].value))
    return out


def constants(tree):
    doc = docstrings(tree)
    return [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, (str, bytes)) and id(n) not in doc]


def imported(tree):
    """names this file imports: top-level module names, and for `from a import b` also b and a.b"""
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names: out.add(a.name); out.add(a.name.split('.')[0]); out.add(a.name.split('.')[-1])
        elif isinstance(n, ast.ImportFrom) and n.module:
            out.add(n.module); out.add(n.module.split('.')[0]); out.add(n.module.split('.')[-1])
            for a in n.names: out.add(a.name)
        elif isinstance(n, ast.Call) and getattr(n.func, 'id', getattr(n.func, 'attr', '')) in ('__import__', 'import_module') and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
            out.add(n.args[0].value.split('.')[0]); out.add(n.args[0].value.split('.')[-1])
    return out


def local(names, by):
    return {p for n in names for p in by.get(n, [])}


def direct(p, tree):
    """reasons found in this one file"""
    why = []
    libs = sorted(imported(tree) & CODECS)
    if libs: why.append(f"{p.name} imports {', '.join(libs)}")
    C = constants(tree)
    tools = sorted({m.group(1).lower() for c in C if isinstance(c, str) for m in TOOL_RE.finditer(c)} | {m.group(1).lower() for c in C if isinstance(c, bytes) for m in TOOL_RE.finditer(c.decode('latin1'))})
    if tools: why.append(f"{p.name} names {', '.join(tools)}")
    magic = sorted({k.decode('latin1').strip('\x89') for c in C for k in MAGIC if (k in c if isinstance(c, bytes) else k.decode('latin1') in c)})
    if magic: why.append(f"{p.name} holds container signature bytes ({', '.join(magic)})")
    return why


def binary_writes(tree):
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call): continue
        name = getattr(n.func, 'attr', getattr(n.func, 'id', ''))
        if name in ('write_bytes', 'imwrite', 'imencode', 'writeframes', 'tofile', 'savefig'): return True
        if name == 'open' and any(isinstance(a, ast.Constant) and isinstance(a.value, str) and 'b' in a.value and ('w' in a.value or 'a' in a.value or '+' in a.value) for a in list(n.args[1:]) + [k.value for k in n.keywords]): return True
    return False


def reach(p, by, seen):
    """every tools file this file imports, all the way down"""
    if p in seen: return seen
    seen.add(p); t = parse(p)
    if t is not None:
        for q in local(imported(t), by): reach(q, by, seen)
    return seen


def is_helper(tree, text):
    if 'not a suite' in (ast.get_docstring(tree) or '').lower(): return True
    plain = (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign)
    path_call = lambda n: isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and ast.unparse(n.value.func) in ('sys.path.insert', 'sys.path.append')
    return all(isinstance(n, plain) or path_call(n) or (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)) for n in tree.body)


def commands(tree):
    """the strings of this file that are part of a command it starts: arguments of a subprocess call, and lists that hold this Python
    (sys.executable, or the runner's {py}), which is how a stage's command is written. A file merely listed elsewhere is not a command."""
    out = []
    starts = ('run', 'Popen', 'call', 'check_call', 'check_output', 'system', 'popen', 'execv', 'execvp', 'spawnv')
    for n in ast.walk(tree):
        hit = isinstance(n, ast.Call) and getattr(n.func, 'attr', getattr(n.func, 'id', '')) in starts
        if isinstance(n, (ast.List, ast.Tuple)):
            hit = any((isinstance(e, ast.Constant) and e.value == '{py}') or (isinstance(e, ast.Attribute) and ast.unparse(e) == 'sys.executable') or (isinstance(e, ast.Name) and e.id in ('PY', 'PYTHON')) for e in n.elts)
        if hit: out += [c.value for c in ast.walk(n) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
    return out


def classify(by):
    """{name: dict(kind='SUITE'|'HELPER', defer=[reasons])}"""
    files = sorted(p for p in HERE.glob('*.py') if p.resolve() != Path(__file__).resolve())
    trees = {p: parse(p) for p in files}; out = {}
    helpers = {p for p, t in trees.items() if t is not None and is_helper(t, p.read_text())}
    suites = [p for p in files if p not in helpers]
    def family(p, seen):
        """this file and the regress modules it imports, all the way down"""
        if p in seen or trees.get(p) is None: return seen
        seen.add(p)
        for q in local(imported(trees[p]), by):
            if q.parent == HERE and q in trees: family(q, seen)
        return seen
    for p in files:
        if p in helpers: out[p.name] = dict(kind='HELPER', defer=[]); continue
        t = trees[p]
        if t is None: out[p.name] = dict(kind='SUITE', defer=['it cannot be parsed, so it cannot be read before it is run']); continue
        why = []; fam = family(p, set()); named = set()
        for q in sorted(fam):
            why += direct(q, trees[q])
            for c in commands(trees[q]):
                if True:
                    for w in re.findall(r'[A-Za-z0-9_./-]+\.py\b', c):
                        cands = [ROOT / w] if (ROOT / w).is_file() else by.get(Path(w).stem, [])
                        named |= {x.resolve() for x in cands if x.resolve() not in {f.resolve() for f in fam}}
        for q in sorted(named):
            tq = parse(q)
            if tq is None: continue
            why += [f'its commands name {q.relative_to(ROOT)}: {w}' for w in direct(q, tq)]
            if q.parent == HERE:
                for r in sorted(family(q, set()) - {q}) if q in trees else []:
                    why += [f'its commands name {q.name}, which imports: {w}' for w in direct(r, trees[r])]
        ext = sorted({m.group(1).lower() for q in fam for c in constants(trees[q]) if isinstance(c, str) for m in MEDIA_EXT.finditer(c)})
        if ext and any(binary_writes(trees[q]) for q in fam):
            libs = sorted({lib for q in reach(p, by, set()) for lib in ((imported(parse(q)) & CODECS) if parse(q) is not None else ())})
            if libs: why.append(f"it names media files (.{', .'.join(ext)}), writes binary files and reaches {', '.join(libs)} through its imports")
        out[p.name] = dict(kind='SUITE', defer=list(dict.fromkeys(why)), runs=sorted(q.name for q in named if q.parent == HERE and q not in helpers and q.name != p.name))
    changed = True
    while changed:                                              # a suite that runs deferred suites is deferred with them
        changed = False
        for n, c in out.items():
            if c['kind'] == 'SUITE' and not c['defer']:
                d = [r for r in c.get('runs', []) if out.get(r, {}).get('defer')]
                if d: c['defer'] = [f"it runs {', '.join(d)}, which is deferred"]; changed = True
    return out


def counts(text):
    """(passed, total) as the suite itself printed them, or (None, None)"""
    m = re.findall(r'(\d+)\s+of\s+(\d+)\s+(?:passed|ok|caught)', text, re.I)
    if m: return int(m[-1][0]), int(m[-1][1])
    m = re.findall(r'(?im)^.*?(\d+)\s*/\s*(\d+)\s*(?:passed|pass|ok)\b', text) or re.findall(r'(?im)^.*?(?:passed|pass|ok)\D{0,12}(\d+)\s*/\s*(\d+)', text)
    if m: return int(m[-1][0]), int(m[-1][1])
    m = re.findall(r'(?m)^Ran (\d+) tests? in', text)
    if m:
        total = int(m[-1]); f = re.search(r'FAILED \(([^)]*)\)', text); bad = sum(int(x) for x in re.findall(r'(?:failures|errors)=(\d+)', f.group(1))) if f else 0
        return total - bad, total
    good = len(re.findall(r'(?m)^\s*(?:PASS|ok|OK|CAUGHT)\b', text)); bad = len(re.findall(r'(?m)^\s*(?:FAIL|not ok|MISSED|NOT CAUGHT|ERROR)\b', text))
    return (good, good + bad) if good + bad else (None, None)


def guard_dir(folder):
    """stand-ins for the media tools: leave a note and refuse"""
    d = Path(folder) / 'bin'; d.mkdir(); note = Path(folder) / 'reached'
    for name in STUBS:
        f = d / name; f.write_text(f'#!/bin/sh\necho "{name}" >> "{note}"\necho "ci_source: {name} is not run by the source-level runner" >&2\nexit 97\n'); f.chmod(f.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return d, note


def run_one(name, timeout, keep):
    with tempfile.TemporaryDirectory() as t:
        d, note = guard_dir(t); log = Path(t) / 'out.txt'
        # Do not carry API/provider credentials or shell config into tests.
        env = {k:os.environ[k] for k in ('HOME','TMPDIR','LANG','LC_ALL','TZ','SYSTEMROOT') if k in os.environ}
        env.update(PYTHONDONTWRITEBYTECODE='1',PATH=str(d)+os.pathsep+os.defpath,CI_SOURCE='1')
        began = time.monotonic(); state = None
        with open(log, 'wb') as f:
            p = subprocess.Popen([sys.executable, str(HERE / name)], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, start_new_session=True)
            try: rc = p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                state = 'TIMEOUT'
                for sig in (signal.SIGTERM, signal.SIGKILL):
                    try: os.killpg(p.pid, sig)
                    except (ProcessLookupError, PermissionError): pass
                    try: p.wait(timeout=10); break
                    except subprocess.TimeoutExpired: pass
                rc = p.returncode
            else:
                try: os.killpg(p.pid, signal.SIGKILL)               # nothing a suite started is left running beside the next one
                except (ProcessLookupError, PermissionError): pass
        secs = round(time.monotonic() - began, 1); text = log.read_text(errors='replace')
        reached = sorted(set(note.read_text().split())) if note.exists() else []
        if keep: Path(keep).mkdir(parents=True, exist_ok=True); (Path(keep) / (Path(name).stem + '.log')).write_text(text)
    ok, total = counts(text)
    if state is None: state = 'BLOCKED-MEDIA' if reached else 'PASSED' if rc == 0 else 'FAILED'
    if state == 'PASSED' and (not isinstance(total,int) or total<=0): state='UNVERIFIED'
    if state == 'PASSED' and ok!=total: state='FAILED'      # exit 0 with failing cases printed is not a pass
    return dict(suite=name, state=state, exit=rc, seconds=secs, passed=ok, total=total, reached=reached, tail=[l[:200] for l in text.strip().splitlines()[-3:]])


def main(argv):
    arg = lambda k, d=None: argv[argv.index(k) + 1] if k in argv and len(argv) > argv.index(k) + 1 else d
    timeout = float(arg('--timeout', 900)); only = []
    if '--only' in argv:
        for a in argv[argv.index('--only') + 1:]:
            if a.startswith('--'): break
            only.append(a if a.endswith('.py') else a + '.py')
    if not only and '--list' not in argv:
        print('Source-only runner requires an explicit --only list of reviewed suites; use --list for inventory.',file=sys.stderr)
        return 2
    available={x.name for x in HERE.glob('*.py') if x.resolve()!=Path(__file__).resolve()}
    unknown=sorted(set(only)-available)
    if unknown:
        print('UNKNOWN SUITES (not run): '+', '.join(unknown),file=sys.stderr)
        return 2
    C = classify(index()); rows = []
    for name, c in C.items():
        if only and name not in only: continue
        if c['kind'] == 'HELPER': rows.append(dict(suite=name, state='HELPER', why=['defines things for suites; nothing to run'])); continue
        # Static AST classification is advisory; it cannot prove that dynamic
        # Python calls do not emit media. Only explicitly reviewed data-only
        # suite names may run, and static concerns still cause deferral.
        if name not in DATA_ONLY_REVIEWED:
            rows.append(dict(suite=name,state='DEFERRED',why=['not in explicitly reviewed data-only suite allowlist']+c['defer']));continue
        if c['defer']: rows.append(dict(suite=name, state='DEFERRED', why=c['defer'])); continue
        if '--list' in argv: rows.append(dict(suite=name, state='WOULD RUN')); continue
        print(f'running {name} ...', file=sys.stderr, flush=True)
        rows.append(run_one(name, timeout, arg('--logs')))
        print(f"  {rows[-1]['state']} in {rows[-1]['seconds']} s", file=sys.stderr, flush=True)
    num = lambda r: f"{r['passed']}/{r['total']}" if r.get('total') is not None else '-'
    print(f"{'suite':36}{'state':15}{'exit':>5}{'cases':>10}{'seconds':>9}  note")
    for r in rows:
        note = '; '.join(r.get('why', []))[:150] or ('reached for ' + ', '.join(r['reached']) if r.get('reached') else (r['tail'][-1][:110] if r.get('tail') and r['state'] != 'PASSED' else ''))
        print(f"{r['suite']:36}{r['state']:15}{str(r.get('exit', '')):>5}{num(r):>10}{str(r.get('seconds', '')):>9}  {note}")
    S = {k: [r['suite'] for r in rows if r['state'] == k] for k in ('PASSED', 'FAILED', 'UNVERIFIED', 'TIMEOUT', 'BLOCKED-MEDIA', 'DEFERRED', 'HELPER', 'WOULD RUN')}
    summary = dict(python=sys.version.split()[0], timeout_s=timeout, one_at_a_time=True,
                   counts={k.lower(): len(v) for k, v in S.items()},
                   cases=dict(passed=sum(r.get('passed') or 0 for r in rows if r['state'] in ('PASSED', 'FAILED')), total=sum(r.get('total') or 0 for r in rows if r['state'] in ('PASSED', 'FAILED')), suites_without_counts=[r['suite'] for r in rows if r['state'] in ('PASSED', 'FAILED') and r.get('total') is None]),
                   failed=S['FAILED'], timeout=S['TIMEOUT'], blocked_media=S['BLOCKED-MEDIA'], deferred_not_run_not_passed=S['DEFERRED'], suites=rows)
    print('\nSUMMARY ' + ', '.join(f'{k.lower()} {len(v)}' for k, v in S.items() if v) + '. Deferred and blocked suites were not judged: they are not passes.')
    js = json.dumps(summary, indent=1)
    if arg('--json'): Path(arg('--json')).write_text(js + '\n')
    print(js)
    if '--list' in argv:return 0
    if S['FAILED'] or S['UNVERIFIED'] or S['TIMEOUT'] or S['BLOCKED-MEDIA']:return 1
    if S['DEFERRED'] or not S['PASSED']:return 3
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
