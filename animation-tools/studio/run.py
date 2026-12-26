"""ONE RUNNER for any project.   python3 studio/run.py PROJECT.json [--out DIR]
A project file lists its stages in order. A stage either names source files, or runs one command that makes files from the stages it needs.
For every stage the runner does the same things, so no tool decides these for itself:
  1. INPUTS    every file a stage reads is registered in the project's manifest, and every file it makes is registered as made from them.
  2. BLOCKING  if an input is failed, unchecked, stale or a draft, the stage does not run. A stage marked "diagnostic" (a grey preview you
               need in order to see what is wrong) still runs, and what it makes is registered as DRAFT, which can never be released.
               A stage whose command failed blocks everything that needs it.
  3. RESUME    a stage whose outputs are on record, unchanged, and made from exactly the current inputs by the same command is not run again.
               A stage that was interrupted registered nothing, so it simply runs again.
  4. RETRY     a failing command is tried again a bounded number of times ("retries", default 1) with a growing, jittered wait.
  5. GATES     each file made is put through every gate the policy requires of its kind that has a check wired to it (studio/gateset.py).
               Gates are run on every run. A verdict already on record is never taken on trust: if it does not match what the check finds
               now, it is replaced and the report says so.
  5b. INPUTS AGAIN  after a stage's command ends, its inputs are hashed again. If one changed while the stage ran, nothing is registered.
  6. REPORT    OUT/gate-report.md and .json: what ran, what was skipped as current, what was blocked and by what, every verdict and open finding.
Exit code: 0 everything ran and nothing blocks a release; 3 everything ran but a release is blocked (the report says by what);
1 a stage failed or was blocked. A project file cannot grant release permission: that is recorded by the owner, never read from here."""
import sys,os,json,subprocess,hashlib,time,random,uuid,datetime; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio')]
import check as CK, gateset; from manifest import Manifest,sha,Blocked
now=lambda:datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def run(project,out=None,quiet=False):
    P=json.loads(Path(project).read_text()); out=Path(out or R/'out'/P['name']).resolve(); (out/'logs').mkdir(parents=True,exist_ok=True); rid=uuid.uuid4().hex[:12]; POL=CK.POLICY
    def log(level,msg,**k):
        with open(out/'logs'/'run.jsonl','a') as f: f.write(json.dumps(dict(timestamp=now(),level=level,service='studio.run',runId=rid,project=P['name'],message=msg,**k))+'\n')
        if not quiet: print(f"{level:5} {msg}"+(''.join(f' {a}={b}' for a,b in k.items() if a in('stage','state'))),flush=True)
    m=Manifest(out/'manifest.json',project=P['name']); src=P.get('source',{})
    if m.d['source'].get('origin')!=src.get('origin',''): m.source(src.get('origin',''),False,note=src.get('note',''))          # never True from a project file
    rel=lambda p:os.path.relpath(p,out); fmt=lambda x:x.replace('{py}',sys.executable).replace('{out}',str(out)).replace('{root}',str(R)); made={}; S=[]
    for st in P['stages']:
        sid=st['id']; row=dict(stage=sid,state='',why=[],attempts=0,draft=False,makes=[],gates={}); S.append(row)
        if 'files' in st:
            miss=[f for f in st['files'] if not (R/f).exists()]
            if miss: row.update(state='FAILED',why=[f'source file missing: {f}' for f in miss]); log('ERROR','source files missing',stage=sid,state='FAILED'); continue
            made[sid]=[m.register('src:'+f,st.get('kind','code'),rel(R/f))['id'] for f in st['files']]; row.update(state='REGISTERED',makes=made[sid]); log('INFO',f"{len(made[sid])} source files on record",stage=sid,state='REGISTERED'); continue
        need=st.get('needs',[]); dead=[n for n in need if n not in made]
        if dead: row.update(state='BLOCKED',why=[f'needs stage {n}, which did not complete' for n in dead]); log('WARN','blocked',stage=sid,state='BLOCKED'); continue
        ins=[i for n in need for i in made[n]]; probs=m.problems(ins,POL); row['draft']=bool(probs)
        if probs and not st.get('diagnostic'):
            row.update(state='BLOCKED',why=sorted({f"{p['code']} {p['artifact']}"+(f" [{p['gate']}]" if p.get('gate') else '') for p in probs})); log('WARN','blocked by its inputs',stage=sid,state='BLOCKED'); continue
        A=m.d['artifacts']; cmd=[fmt(x) for x in st['run']]; key=hashlib.sha256(json.dumps([st['run'],st.get('cwd',''),sorted((i,A[i]['fp'],A[i]['version']) for i in ins)]).encode()).hexdigest()[:16]
        def current(o):
            a=A.get(o['id']); f=out/o['path']
            return bool(a) and f.exists() and sha(f)==a['sha256'] and a.get('note','').endswith('key '+key) and a.get('draft',False)==bool(probs) and sorted((p['id'],p['fp'],p['version']) for p in a['parents'])==sorted((i,A[i]['fp'],A[i]['version']) for i in ins)
        if all(current(o) for o in st['makes']): row['state']='CURRENT'; log('INFO','outputs are current, not run again',stage=sid,state='CURRENT')
        else:
            tries=1+int(st.get('retries',1)); ok=False
            for k in range(tries):
                row['attempts']=k+1
                with open(out/'logs'/f'{sid}.log','a') as lf:
                    lf.write(f'--- {now()} run {rid} attempt {k+1}\n'); lf.flush()
                    try: rc=subprocess.run(cmd,cwd=R/st.get('cwd','.'),stdout=lf,stderr=subprocess.STDOUT,timeout=st.get('timeout',3600)).returncode
                    except subprocess.TimeoutExpired: rc=-1; lf.write('timed out\n')
                ok=rc==0 and all((out/o['path']).exists() for o in st['makes'])
                if ok: break
                log('WARN',f'attempt {k+1} of {tries} failed (exit {rc})',stage=sid)
                if k+1<tries: time.sleep(min(20,.5*2**k)*(1+random.random()*.25))
            if not ok: row.update(state='FAILED',why=[f'the command failed {tries} time(s); see logs/{sid}.log']); log('ERROR','failed',stage=sid,state='FAILED'); continue
            moved=[i for i in ins if not m.file(i).exists() or sha(m.file(i))!=m.d['artifacts'][i]['sha256']]
            if moved: row.update(state='FAILED',why=[f'input {i} changed while the stage was running; nothing was registered' for i in moved]); log('ERROR','an input changed during the stage',stage=sid,state='FAILED'); continue
            for o in st['makes']: m.register(o['id'],o['kind'],o['path'],parents=ins,shot=o.get('shot'),frames=o.get('frames'),draft=bool(probs),note=f"stage {sid}; key {key}")
            row['state']='RAN'; log('INFO','ran'+(' as a DRAFT: its inputs are not clean' if probs else ''),stage=sid,state='RAN')
        made[sid]=[o['id'] for o in st['makes']]; row['makes']=made[sid]
        def rerun(t,st=st):
            subprocess.run([x.replace('{py}',sys.executable).replace('{out}',str(t)).replace('{root}',str(R)) for x in st['run']],cwd=R/st.get('cwd','.'),capture_output=True); return Path(t)/st['makes'][0]['path']
        for o in st['makes']: row['gates'][o['id']]=gateset.run_gates(m,o['id'],POL,gateset.Ctx(R,P,out/o['path'],rerun))
    # ---- report
    outs=[i for r in S if r['state'] in('RAN','CURRENT') for i in r['makes']]; probs=m.problems(outs,POL) if outs else []; auth=bool(m.d['source'].get('authorised')); bad=[r for r in S if r['state'] in('FAILED','BLOCKED')]
    rep=dict(project=P['name'],runId=rid,time=now(),manifest_rev=m.d.get('rev'),stages=S,release=dict(blocked=bool(probs) or not auth or bool(bad),source_authorised=auth,problems=probs),files={i:dict(kind=a['kind'],version=a['version'],sha256=a['sha256'],draft=a['draft']) for i,a in m.d['artifacts'].items() if not i.startswith('src:')})
    (out/'gate-report.json').write_text(json.dumps(rep,indent=1))
    L=[f"# Gate report: {P['name']}",'',P.get('about',''),'',f"Run {rid}, {rep['time']}. Manifest revision {rep['manifest_rev']}.",'','## Stages','| Stage | State | Tries | Made | Why |','|---|---|---|---|---|']
    L+=[f"| {r['stage']} | {r['state']}{' (DRAFT)' if r['draft'] and r['state'] in('RAN','CURRENT') else ''} | {r['attempts'] or ''} | {', '.join(i for i in r['makes'] if not i.startswith('src:')) or (str(len(r['makes']))+' source files' if r['makes'] else '')} | {'; '.join(r['why'][:6])} |" for r in S]
    L+=['','## Gates','| File | Gate | Verdict |','|---|---|---|']+[f"| {i} | {g} | {v} |" for r in S for i,G in r['gates'].items() for g,v in G.items()]
    L+=['','## Release',f"**{'BLOCKED' if rep['release']['blocked'] else 'CLEAR'}**"+('' if auth else '. No release permission is on record for the source.'),'']+[f"- {p['code']} {p['artifact']}"+(f" [{p['gate']}]" if p.get('gate') else '')+f": {p['detail'][:200]}" for p in probs[:60]]+([f'- and {len(probs)-60} more (see gate-report.json)'] if len(probs)>60 else [])
    (out/'gate-report.md').write_text('\n'.join(L)+'\n'); log('INFO','report written',state='BLOCKED' if rep['release']['blocked'] else 'CLEAR')
    return rep,(1 if bad else 3 if rep['release']['blocked'] else 0)
if __name__=='__main__':
    a=sys.argv[1:]; out=a[a.index('--out')+1] if '--out' in a else None
    if not a or not Path(a[0]).exists(): sys.exit('say which project: python3 studio/run.py projects/NAME.json [--out DIR]')
    rep,code=run(a[0],out); print(f"\n{rep['project']}: release {'BLOCKED' if rep['release']['blocked'] else 'CLEAR'}; report in {Path(out or R/'out'/rep['project'])/'gate-report.md'}"); sys.exit(code)
