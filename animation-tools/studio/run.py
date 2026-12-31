"""ONE RUNNER for any project.   python3 studio/run.py PROJECT.json [--out DIR] [--release FILE_ID DEST]
A project file lists its stages in order. A stage either names source files, or runs one command that makes files from the stages it needs.
The project file only says what to run. Nothing in it is authority: it cannot grant release permission, name a signer or lift a gate.

  0. VALID     the project file is checked before anything runs: plain unique stage ids, every need is a stage declared earlier (so no
               loops), one command per stage and it is this Python, outputs are relative paths of kinds the policy knows, no two outputs
               share a path (compared after tidying the path and ignoring case), none sits inside another, source files sit
               inside the tools or the project's own folder, and the output folder is not inside the tools' code. Anything else: exit 2.
  1. INPUTS    every file a stage reads is registered in the project's manifest: the stages it needs, every script its command names, and
               every script of these tools that those scripts import, followed all the way down. Edit any of them and what was made from
               them is made again. (Data files a script opens by itself are not found this way: list them as source files.)
     GIVEN     a file stage of a kind the policy lists under `given` (a model sheet, kind "design") is registered under its own id
               (design:FILE-NAME) and its gates are run like any made file's. The owner's signature on it is what approves it; until
               then whatever needs it is blocked. A sheet marked "fixture": true is registered as a DRAFT: stages that need it must
               be diagnostic, everything made from it is a draft, and none of it can be released, signed or not.
  2. BLOCKING  if an input is failed, unchecked, stale or a draft, the stage does not run. A stage marked "diagnostic" (a preview you need
               in order to see what is wrong) still runs. What a diagnostic stage makes is ALWAYS a DRAFT, clean inputs or not: a preview
               is never the film. A stage whose command failed blocks everything that needs it.
  3. RESUME    a stage is skipped only if its outputs are on record, unchanged, and were made by the same command, the same Python, under
               the same policy, from exactly the inputs now on record (same fingerprints and version numbers). Otherwise it runs.
  4. STAGING   every attempt writes into its own empty folder ({stage}). Outputs count only if THIS attempt wrote every one of them.
               A command that exits 0 without writing an output has failed. A file left by an earlier run is never mistaken for new.
     VERSIONS  nothing that was published is ever written over. Each successful attempt becomes its own read-only folder,
               OUT/.store/STAGE/VERSION/, by ONE rename, so a stage's whole set of files appears together or not at all; the manifest
               then names that version for every output in ONE write. If anything fails in between, the earlier version is still
               intact and still the one on record. OUT/<path> is a link to the version on record, kept for people and for {out} in
               commands; the manifest is the truth, and the links are checked before every stage and repaired by every run.
               Versions no record names any more are removed by a later run.
  5. RETRY     a failing command is tried again a bounded number of times ("retries", default 1) with a growing, jittered wait.
  6. COMMIT    under the manifest lock: the inputs are compared again with the snapshot taken before the command ran, by fingerprint AND
               version number, so an input changed and changed back in the meantime is caught. Only then is the version published
               and registered. On any failure nothing changes on record, the reason is in the report, and the run goes on to report.
               Two runners on the same project cannot publish over each other: the second finds the work done and discards its own.
  7. GATES     each file made is put through every gate the policy requires of its kind that has a check wired to it (studio/gateset.py),
               on every run. A verdict already on record is never taken on trust.
  8. RELEASE   --release FILE_ID DEST is the one way a file leaves a project. It happens only at the end of a run in which every stage
               completed and every gate was run again in this process and nothing blocks: a machine verdict is never believed from the
               record. The owner's signatures (release permission, playback) are verified at that moment. Otherwise nothing is copied.
  9. REPORT    OUT/gate-report.md and .json: what ran, what was skipped as current, what was blocked and by what, every verdict and finding.
Placeholders in a command: {py} this Python, {root} the tools, {out} the project's published files (read), {stage} this attempt's folder (write).
Exit code: 0 everything ran and nothing blocks a release; 3 everything ran but a release is blocked (the report says by what);
1 a stage failed or was blocked; 2 the project file is not valid and nothing was run."""
import sys,os,re,json,ast,subprocess,hashlib,time,random,uuid,datetime,shutil,unicodedata; from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'studio')]
import policy as PL, gateset, obligations, bodies, conversion, voice; from manifest import Manifest,sha,Blocked,promote
SKIP={'out','archive','audit','projects'}
MEDIA={'.png','.jpg','.jpeg','.webp','.gif','.exr','.tif','.tiff','.bmp','.heic','.heif','.avif','.mp4','.m4v','.mov','.mkv','.webm','.avi','.mpeg','.mpg','.ts','.mts','.m2ts','.wmv','.flv','.wav','.mp3','.aac','.m4a','.flac','.ogg','.opus','.aif','.aiff'}      # a file of these is a picture, a film or a sound, and is made as such: never as a raw kind, which no gate looks at
FINAL_SUFFIXES={'.mov','.mp4'}  # exact registered film kind and independently decoded gates are still required
def movie_signature(p):
    p=Path(p)
    with p.open('rb') as f:b=f.read(16)
    return len(b)>=8 and b[4:8] in (b'ftyp',b'moov',b'mdat',b'free',b'wide',b'skip',b'styp') and (int.from_bytes(b[:4],'big') in (0,1) or 8<=int.from_bytes(b[:4],'big')<=p.stat().st_size)
def media_signature(p):
    """Conservative byte-prefix detection, not a decoder or approval.
    Raw data outputs must not hide recognized media under another filename.
    An unrecognized signature never makes a file eligible for release.
    """
    p=Path(p)
    with p.open('rb') as f:b=f.read(64)
    if b.startswith((b'\x89PNG\r\n\x1a\n',b'\xff\xd8\xff',b'GIF87a',b'GIF89a',b'v/1\x01',b'II*\x00',b'MM\x00*',b'BM',b'\x1aE\xdf\xa3',b'fLaC',b'OggS',b'ID3',b'FLV',b'\x00\x00\x01\xba',b'\x00\x00\x01\xb3')):
        return True
    if len(b)>=12 and ((b[:4] in (b'RIFF',b'RF64') and b[8:12] in (b'WAVE',b'AVI ',b'WEBP')) or (b[:4]==b'FORM' and b[8:12] in (b'AIFF',b'AIFC'))):return True
    # ISO BMFF / QuickTime boxes, including an extensionless or renamed MP4/MOV.
    return movie_signature(p)

def release_target(P,release,POL):
    """Reject undeclared, intermediate or diagnostic destinations before stages run."""
    i,dest=release
    matches=[(st,o) for st in P['stages'] for o in st.get('makes',[]) if o['id']==i]
    def issue(detail):return dict(code='NOT FINAL FILM',artifact=i,gate='playback',detail=detail)
    if len(matches)!=1:return issue('release target is not a unique declared stage output')
    st,o=matches[0]
    if o['kind']!='film':return issue('only a declared final film can be released, never raw data or another intermediate kind')
    if st.get('diagnostic') or st.get('draft') or o.get('draft'):
        return issue('diagnostic or draft output is not a final film')
    film_gates=POL.get('gates',{}).get('film',{})
    if (POL.get('human',{}).get('playback')!='owner' or film_gates.get('playback')!='owner-1'
        or any(not film_gates.get(k) or film_gates[k]=='not-built' for k in ('timeline','final-decoded','sequence','shot'))):
        return issue('final film policy is missing mandatory decoded-film, semantic or owner playback gates')
    suffix=Path(o['path']).suffix.lower()
    if suffix not in FINAL_SUFFIXES or Path(dest).suffix.lower()!=suffix:
        return issue('final output and release destination must use the same supported film container suffix')
    return None

def release_registered(m,i,POL,dest):
    """Second boundary on current registered bytes; low-level promote repeats it."""
    a=m.d['artifacts'].get(i,{})
    def issue(detail):return dict(code='NOT FINAL FILM',artifact=i,gate='playback',detail=detail)
    if a.get('kind')!='film' or a.get('draft'):return issue('registered output is not a non-draft final film')
    p=m.file(i)
    if p.suffix.lower() not in FINAL_SUFFIXES or p.suffix.lower()!=Path(dest).suffix.lower():
        return issue('registered film container suffix differs from the requested release container')
    try:
        if not movie_signature(p):return issue('registered film has no recognized container signature')
    except OSError:return issue('registered film bytes cannot be checked')
    rv=POL.get('gates',{}).get('film',{}).get('playback')
    v=m.verdict(i,'playback',rv)
    if (POL.get('human',{}).get('playback')!='owner' or rv!='owner-1' or not v or v['verdict']!='PASS'
        or not m._signed(v,'owner',action='verdict',i=i,gate='playback',rule_version=rv,finding='',decision=v['verdict'],evidence=v['evidence'])):
        return issue('owner-signed playback PASS for the exact registered final film is missing')
    return None
obligations.PART_OF.setdefault('motion','movement')          # motion-3 is the movement of a film as much as the older bake is
def closure(p,seen):
    """the script and every script of these tools it imports, all the way down"""
    p=Path(p).resolve()
    if p in seen or not p.is_file() or p.suffix!='.py': return seen
    seen[p]=1
    try: T=ast.parse(p.read_text())
    except SyntaxError: return seen
    if str(R) not in sys.path:sys.path.append(str(R))
    from studio.code_closure import imports
    for q in imports(p,R,SKIP):closure(q,seen)
    return seen
now=lambda:datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def seal(g):
    """a published version is read-only, folders too: nothing in it can be written over, added or taken away by a later command"""
    for d,_,files in os.walk(g,topdown=False):
        for name in files:
            p=Path(d)/name
            if p.is_symlink():raise ValueError("symbolic link in staged output")
            os.chmod(p,0o444)
        os.chmod(d,0o555)
def rm(g):
    for d,_,_ in os.walk(g): os.chmod(d,0o755)
    shutil.rmtree(g,ignore_errors=True)
class Invalid(Exception): pass
inside=lambda p,roots:any(Path(p).resolve()==r.resolve() or r.resolve() in Path(p).resolve().parents for r in roots)
def load(project,out):
    pf=Path(project).resolve(); home=pf.parent; bad=[]; POL=PL.POLICY; known=set(POL['gates'])|set(POL['raw'])
    try: P=json.loads(pf.read_text())
    except Exception as x: raise Invalid([f'the project file cannot be read: {type(x).__name__}'])
    tok=lambda x:isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',x) is not None
    if not isinstance(P,dict) or not tok(P.get('name')): raise Invalid(['the project needs a short plain name'])
    S=P.get('stages'); seen=set(); made=set(); where={}; RESERVED={'manifest.json','manifest.json.lock','gate-report.md','gate-report.json','repair-orders.json','logs'}
    if not isinstance(S,list) or not S: raise Invalid(['the project lists no stages'])
    fps_=P.get('fps',24); fps_=fps_ if isinstance(fps_,list) else [fps_]
    if not fps_ or any(type(x) is not int or x not in bodies.timeline.RATES for x in fps_): bad.append(f"fps is one or more of {', '.join(map(str,sorted(bodies.timeline.RATES)))}")
    draws=lambda d:isinstance(d,dict) and set(d)=={'actor','side','part'} and tok(d['actor']) and tok(d['part']) and d['side'] in('L','R','C')
    for st in S:
        sid=st.get('id') if isinstance(st,dict) else None
        if not tok(sid): bad.append('every stage needs a short plain id'); continue
        if sid in seen: bad.append(f'stage id {sid} is used twice')
        if 'department' in st and not tok(st['department']): bad.append(f'{sid}: department is a short plain name')
        A_=st.get('assets',{})
        if not isinstance(A_,dict) or any(not isinstance(v,dict) or not re.fullmatch('[0-9a-f]{64}',str(v.get('sha256',''))) or not str(v.get('is','')).strip() for v in A_.values()): bad.append(f'{sid}: assets names each file with its sha256 and what it is')
        elif set(A_)-set(st.get('files',[]) if isinstance(st.get('files',[]),list) else []): bad.append(f'{sid}: assets names a file this stage does not list')
        for z in list(A_.values() if isinstance(A_,dict) else [])+[o for o in st.get('makes') or [] if isinstance(o,dict)]:
            if isinstance(z,dict) and 'draws' in z and not draws(z['draws']): bad.append(f'{sid}: draws says which actor, side (L, R or C) and part one layer shows')
        if ('files' in st)==('run' in st): bad.append(f'{sid}: a stage either lists source files or runs one command')
        elif 'files' in st:
            if not isinstance(st['files'],list) or not st['files'] or any(not isinstance(f,str) or not inside(R/f,(R,home)) for f in st['files']): bad.append(f'{sid}: source files must sit inside the tools or the project\'s own folder')
            k_=st.get('kind','code'); GIV=POL.get('given',[])
            if k_ not in POL['raw'] and k_ not in GIV: bad.append(f"{sid}: files are registered as a raw kind ({', '.join(POL['raw'])}) or as a kind a project is given ({', '.join(GIV)})")
            if k_ in GIV:
                for f in st['files'] if isinstance(st['files'],list) else []:
                    i_=f'{k_}:{Path(str(f)).stem}'
                    if not tok(Path(str(f)).stem) or i_ in made: bad.append(f'{sid}: every {k_} file needs a short plain name of its own, used once in the project ({Path(str(f)).name})')
                    made.add(i_)
        else:
            for n in st.get('needs',[]):
                if n not in seen: bad.append(f'{sid}: needs {n}, which is not a stage declared before it (undeclared, or a loop)')
            run=st['run']
            if not (isinstance(run,list) and len(run)>1 and all(isinstance(x,str) for x in run) and run[0]=='{py}'): bad.append(f'{sid}: the command is a list that starts with {{py}}; only this Python is run')
            if not inside(R/str(st.get('cwd','.')),(R,)): bad.append(f'{sid}: the working folder must be inside the tools')
            mk=st.get('makes')
            if not isinstance(mk,list) or not mk: bad.append(f'{sid}: a command stage says what it makes')
            for o in mk if isinstance(mk,list) else []:
                if not isinstance(o,dict) or not tok(o.get('id')) or o['id'] in made: bad.append(f'{sid}: every output needs its own plain id, used once in the project'); continue
                made.add(o['id']); p=str(o.get('path',''))
                if not p or Path(p).is_absolute() or '..' in Path(p).parts or p.startswith('.'): bad.append(f"{sid}: output {o['id']} needs a relative path inside the output folder"); continue
                c=tuple(unicodedata.normalize('NFC',x).casefold() for x in Path(os.path.normpath(p)).parts)          # the path as the disk will see it
                if c[0] in RESERVED or any(x.startswith('.') for x in c): bad.append(f"{sid}: output {o['id']} would sit on a name the runner keeps for itself ({p})")
                for c2,o2 in where.items():
                    if c==c2: bad.append(f"{sid}: outputs {o2} and {o['id']} are the same file ({p})")
                    elif c[:len(c2)]==c2 or c2[:len(c)]==c: bad.append(f"{sid}: output {o['id']} ({p}) sits inside, or holds, output {o2}")
                where[c]=o['id']
                if o.get('kind') not in known: bad.append(f"{sid}: output {o['id']} is of a kind the policy does not know ({o.get('kind')})")
                elif o['kind'] in POL['raw'] and Path(p).suffix.lower() in MEDIA: bad.append(f"{sid}: output {o['id']} is a picture, film or sound file, so it cannot be made as {o['kind']}, which no gate looks at")
                if 'fps' in o and (type(o['fps']) is not int or o['fps'] not in fps_): bad.append(f"{sid}: output {o['id']} is at a rate the project does not deliver")
            if not isinstance(st.get('retries',1),int) or not 0<=st.get('retries',1)<=5: bad.append(f'{sid}: retries is a whole number from 0 to 5')
        seen.add(sid)
    out=Path(out or R/'out'/P['name']).resolve()
    if out==R or out in R.parents or (inside(out,(R,)) and not inside(out,(R/'out',))): bad.append('the output folder may not be inside the tools (only under their out/ folder) or contain them')
    if bad: raise Invalid(bad)
    return P,home,out
def not_true(m,result,POL):
    """NOT APPLICABLE lines that the obligations contradict: the film has something the rule is owed on, and the gate said there was nothing"""
    if not result: return []
    owed={}; out=[]
    for o in result['obligations']:
        if o['rule'] and not o['entity'].startswith('none:') and o['state'] not in(obligations.MET,obligations.EXCUSED): owed.setdefault(o['rule'].rsplit('/',1)[-1],[]).append(o['entity'])
    for i,a in m.d['artifacts'].items():
        for g,rv in (POL['gates'].get(a['kind']) or {}).items():
            for e in (m.verdict(i,g,rv) or {}).get('evidence',[]):
                if e['verdict']=='NOT APPLICABLE' and e['entity']==i and e['rule'] in owed: out.append(dict(code='UNTRUE NOT APPLICABLE',artifact=i,gate=g,detail=f"{e['rule']} says there is nothing for it here; the film has {', '.join(owed[e['rule']][:4])}"))
    return out
def repair_orders(project,out,P,m,S,LN,rid):
    """OUT/repair-orders.json: one order for everything that failed in this run, for the department that can cure it. Orders only: nothing is carried out here.
    Carrying them out is studio/repair.py repair(judge, workers, ...), with workers handed in by whoever calls it"""
    import repair as RP
    F=[]
    for r in S:
        for i in r['makes']:
            if i not in m.d['artifacts']:continue
            a=m.d['artifacts'][i]
            for g,rv in (PL.POLICY['gates'].get(a['kind']) or {}).items():
                if g in PL.POLICY.get('human',{}):
                    v=m.verdict(i,g,rv)
                    E=v['evidence'] if v and not m._signed(v,PL.POLICY['human'][g],action='verdict',i=i,gate=g,rule_version=rv,finding='',decision=v['verdict'],evidence=v['evidence']) else []
                else:E=gateset.witness_rows(m,i,a['version'],a['fp'],g,rv) or []
                F += [dict(e,artifact=i,version=a['version'],gate=g,run=rid) for e in E if e['verdict']=='FAIL']
    F+=[dict(f,artifact=f.get('artifact') or f.get('entity')) for f in LN if f['verdict']=='FAIL']; O=[]
    if F:
        try: rules=(obligations._REGISTRY or [obligations.REG.Registry()])[0].rules; O=RP.orders(F,RP.Project(project,out),rules)
        except Exception as x: O=[dict(id='none',rule='REPAIR',entity='project',status='ESCALATED',observed='',why=f'the orders could not be worked out ({type(x).__name__}: {str(x)[:140]})',cause='unknown',department=None,artifact=None)]
    for o in O:
        mine=[f for f in F if RP.key(f)==o.get('key')]; o.update(unit=next((f.get('unit') for f in mine),None),units=[u for f in mine for u in (f.get('missing') or f.get('missing_units') or [])][:200],findings=[f.get('key') for f in mine][:50])
        if o['status']=='OPEN': o['status']='PLANNED'
    dep={st['id']:st.get('department') for st in P['stages']}
    O+=[dict(id=hashlib.sha256(f"{r['stage']}/run".encode()).hexdigest()[:12],key=f"stage/{r['stage']}",rule='RUN',entity=r['stage'],unit='stage',units=[r['stage']],artifact=None,stage=r['stage'],observed='; '.join(r['why'])[:400],cause='the command failed; see its log',department=dep.get(r['stage']),status='PLANNED' if dep.get(r['stage']) else 'ESCALATED',why='' if dep.get(r['stage']) else 'the stage names no department') for r in S if r['state']=='FAILED']
    (out/'repair-orders.json').write_text(json.dumps(dict(project=P['name'],runId=rid,time=now(),dry_run=True,orders=O),indent=1,default=str)); return O
def alive(pid):
    try: os.kill(pid,0); return True
    except Exception: return False
def run(project,out=None,quiet=False,release=None):
    try: P,home,out=load(project,out)
    except Invalid as x:
        if not quiet: [print('INVALID',b) for b in x.args[0]]
        return dict(project=str(Path(project).name),invalid=x.args[0],stages=[],release=dict(blocked=True,source_authorised=False,problems=[])),2
    if release:
        problem=release_target(P,release,PL.POLICY)
        if problem:
            if not quiet:print('NOT RELEASED',problem['detail'])
            return dict(project=P['name'],stages=[],released=None,release=dict(blocked=True,source_authorised=False,problems=[problem])),3
    (out/'logs').mkdir(parents=True,exist_ok=True); rid=uuid.uuid4().hex[:12]; POL=PL.POLICY
    import lineage                                              # here, because lineage reads this module
    def log(level,msg,**k):
        with open(out/'logs'/'run.jsonl','a') as f: f.write(json.dumps(dict(timestamp=now(),level=level,service='studio.run',runId=rid,project=P['name'],message=msg,**k))+'\n')
        if not quiet: print(f"{level:5} {msg}"+(''.join(f' {a}={b}' for a,b in k.items() if a in('stage','state'))),flush=True)
    for d in (out/'.staging').glob('*'):                        # folders left by a runner that was killed; a live runner's folder is left alone
        try: dead=not alive(int(d.name.rsplit('-',1)[1]))
        except Exception: dead=True
        if dead: shutil.rmtree(d,ignore_errors=True)
    stg=out/'.staging'/f'{rid}-{os.getpid()}'; stg.mkdir(parents=True); store=out/'.store'
    m=Manifest(out/'manifest.json',project=P['name']); gateset.reset_witness(m); src=P.get('source',{})
    if m.d['source'].get('origin')!=src.get('origin',''): m.source(src.get('origin',''),False,note=src.get('note',''))          # never True from a project file
    def views():
        """point OUT/<path> at the version on record for every published file; return the ones that could not be pointed"""
        bad_=[]
        with m._lock():
            m._load()
            for i,a in m.d['artifacts'].items():
                q=Path(a['path']).parts
                if q[:1]!=('.store',) or len(q)<4: continue
                v=out.joinpath(*q[3:]); t=m.file(i)
                try:
                    if v.is_symlink() and os.path.realpath(v)==os.path.realpath(t): continue
                    v.parent.mkdir(parents=True,exist_ok=True); tmp=v.with_name(f'.{v.name}.{rid}.link')
                    if tmp.is_symlink() or tmp.exists(): tmp.unlink()
                    os.symlink(os.path.relpath(t,v.parent),tmp); os.replace(tmp,v)
                except OSError as x: bad_.append(i)
        return bad_
    def sweep():
        """remove versions no record names. Under the lock: a version is published and recorded inside one hold of it, so none is in between."""
        with m._lock():
            m._load(); keep={Path(a['path']).parts[:3] for a in m.d['artifacts'].values()}
            for g in store.glob('*/*'):
                if ('.store',g.parent.name,g.name) not in keep: rm(g)
    lost=views()
    if not lost: sweep()
    rel=lambda p:os.path.relpath(p,out); fmt=lambda x,stage:x.replace('{py}',sys.executable).replace('{out}',str(out)).replace('{root}',str(R)).replace('{stage}',str(stage)).replace('{inputs}',str(stg/'inputs.json')); made={}; S=[]
    def given(f,kind,shows=None):                                          # a file the project is given that has gates of its own (a model sheet): registered under its own id, a fixture as a DRAFT
        p=(R/f).resolve(); i=f'{kind}:{p.stem}'; a=m.d['artifacts'].get(i)
        try: fx=json.loads(p.read_text()).get('fixture') is True
        except Exception: fx=False
        if not a or sha(p)!=a['sha256'] or bool(a.get('draft'))!=fx or a.get('draws')!=shows: m.register(i,kind,rel(p),draft=fx,draws=shows,note='given to the project'+(' as a FIXTURE: a draft, never releasable' if fx else ''))
        return i
    def source(f,declared=None):
        p=(R/f).resolve(); i='src:'+(os.path.relpath(p,R) if inside(p,(R,)) else os.path.relpath(p,home)); a=m.d['artifacts'].get(i)
        kind=declared if declared in ('panel','data','report') else 'code' if p.suffix=='.py' else 'data'
        if a and a['kind']!=kind: raise ValueError(f'{i} was registered as {a["kind"]}; not as {kind}. Register a new typed artifact through migration, not relabeling.')
        if not a or sha(p)!=a['sha256']:m.register(i,kind,rel(p))
        return i
    def a_film(more=()): return bool(P.get('plan') or P.get('coverage')) or any(k not in POL['raw'] and k not in POL['parts'] for k in [a['kind'] for a in m.d['artifacts'].values()]+list(more))
    def above(ids): return list(dict.fromkeys([*ids,*sorted(set().union(*(m._upstream(i) for i in ids)))])) if ids else []
    def whole_result():
        """everything the film owes, worked out from what is on record now"""
        if not a_film(): return None
        if worked.get('rev')!=m.d.get('rev'): worked.update(rev=m.d.get('rev'),result=obligations.run_problems(m,P,R,POL)[1])
        return worked['result']
    worked={}
    def on_the_side():
        """the plan and the coverage file say what the film owes, so they are files on record like any other: given by a stage, the coverage file as kind coverage"""
        out_=[]
        for what,kinds in(('plan',None),('coverage',('coverage',))):
            if P.get(what) and not any(st.get('kind','code') in (kinds or [st.get('kind','code')]) and (R/f).resolve()==(R/P[what]).resolve() for st in P['stages'] for f in st.get('files',[])): out_.append(dict(code='COVERAGE NOT ON RECORD',artifact=what,gate='coverage',detail=f'the project names a {what} file that no stage of it gives'+(' as kind coverage' if kinds else '')+': what the film owes cannot rest on a file read on the side'))
        return out_
    def confirms(i,g):
        """a gate that found nothing its rules apply to is believed only when what the film owes was worked out and owes none of those rules"""
        v=m.verdict(i,g,POL['gates'][m.d['artifacts'][i]['kind']][g]); r=whole_result(); owed={o['rule'].rsplit('/',1)[-1] for o in r['obligations'] if o['rule'] and not o['entity'].startswith('none:')} if r else None
        return owed is not None and not owed&{e['rule'] for e in v['evidence']}
    m.confirms=confirms
    def blockers(ins,makes):
        """what keeps a stage from running: problems of its inputs, and whatever is still owed on ANY file they come from, however many stages back"""
        far=above(ins); kinds={m.d['artifacts'][i]['kind'] for i in far}; more=bodies.not_ready(m,ins,makes,gateset.Ctx(R,P,out,None,m).found)
        if set(makes)&set(POL['picture']) and not kinds&{'bake','motion'}: more.append(dict(code='NO MOVEMENT',artifact='project',gate=None,detail='this stage makes pictures of a film and no movement is on record among what it is made from'))
        if 'motion' in kinds|set(makes) and kinds&set(POL['left_handed']): more.append(dict(code='MIXED HANDS',artifact='project',gate=None,detail='older left-handed data ('+', '.join(i for i in far if m.d['artifacts'][i]['kind'] in POL['left_handed'])+') and motion-3, which is right-handed, meet in this stage: a character could be mirrored without anybody noticing. There is no accepted record of a conversion yet, so this is always refused'))
        if not a_film(makes): return m.problems(ins,POL)+more
        more+=conversion.unconverted(m,ins,makes)
        if set(makes)&{'soundtrack','rendered','video','film'}: more+=voice.owed(m,P,True)
        ins=far; probs=m.problems(ins,POL)+obligations.run_problems(m,P,R,POL,inputs=ins)[0]; return probs+more+(on_the_side() if kinds&{'bake','motion'} or set(makes)&set(POL['picture']) else [])
    for st in P['stages']:
        sid=st['id']; row=dict(stage=sid,state='',why=[],attempts=0,draft=False,makes=[],gates={}); S.append(row)
        try:
            if 'files' in st:
                miss=[f for f in st['files'] if not (R/f).is_file()]
                if miss: row.update(state='FAILED',why=[f'source file missing: {os.path.basename(f)}' for f in miss]); log('ERROR','source files missing',stage=sid,state='FAILED'); continue
                kind=st.get('kind','code')
                if kind in POL.get('given',[]):
                    made[sid]=[given(f,kind,((st.get('assets') or {}).get(f) or {}).get('draws')) for f in st['files']]; row.update(state='REGISTERED',makes=made[sid],draft=any(m.d['artifacts'][i].get('draft') for i in made[sid]))
                    for i in made[sid]: row['gates'][i]=gateset.run_gates(m,i,POL,gateset.Ctx(R,P,m.file(i),None,m,i))
                    log('INFO',f"{len(made[sid])} {kind} file(s) on record"+(' (FIXTURE: draft)' if row['draft'] else ''),stage=sid,state='REGISTERED'); continue
                made[sid]=[source(f,kind) for f in st['files']]; row.update(state='REGISTERED',makes=made[sid]); log('INFO',f"{len(made[sid])} source files on record",stage=sid,state='REGISTERED'); continue
            need=st.get('needs',[]); dead=[n for n in need if n not in made]
            if dead: row.update(state='BLOCKED',why=[f'needs stage {n}, which did not complete' for n in dead]); log('WARN','blocked',stage=sid,state='BLOCKED'); continue
            ins=[i for n in need for i in made[n]]; cwd=R/st.get('cwd','.')
            for x in st['run'][1:]:                                 # every script the command names is an input too
                if '{out}' in x or '{stage}' in x: continue
                c=Path(fmt(x,'')); c=c if c.is_absolute() else cwd/c
                if c.suffix=='.py' and c.is_file() and inside(c,(R,home)): ins+=[source(f) for f in closure(c,{})]
            ins=list(dict.fromkeys(ins)); probs=blockers(ins,[o['kind'] for o in st['makes']])+lineage.unproven(m,ins,P['stages']); diag=bool(st.get('diagnostic')); draft=diag or bool(probs); row['draft']=draft
            if probs and not diag:
                row.update(state='BLOCKED',why=sorted({f"{p['code']} {p['artifact']}"+(f" [{p['gate']}]" if p.get('gate') else '') for p in probs})); log('WARN','blocked by its inputs',stage=sid,state='BLOCKED'); continue
            snap=sorted((i,m.d['artifacts'][i]['fp'],m.d['artifacts'][i]['version']) for i in ins)
            # Every upstream input is rechecked at publication, not just the
            # immediate dependency records. Diagnostics can use failed gates,
            # not mutable or missing data.
            all_snap={i:(m.d['artifacts'][i]['fp'],m.d['artifacts'][i]['version'],m.d['artifacts'][i]['sha256']) for i in above(ins)}
            def moved_inputs():
                A=m.d['artifacts'];bad=[]
                for i,(fp,version,h) in all_snap.items():
                    q=A.get(i)
                    if not q or (q['fp'],q['version'],q['sha256'])!=(fp,version,h) or not m.file(i).is_file() or sha(m.file(i))!=h:bad.append(i)
                return bad
            moved=moved_inputs()
            if moved:row.update(state='FAILED',why=[f'input {i} is not its registered bytes before the stage' for i in moved]);log('ERROR','input snapshot changed',stage=sid,state='FAILED');continue
            key=hashlib.sha256(json.dumps([st['run'],st.get('cwd','.'),diag,draft,st['makes'],snap,sys.version.split()[0],{k:POL['gates'].get(k) for k in sorted({o['kind'] for o in st['makes']})},POL.get('human')],sort_keys=True).encode()).hexdigest()[:16]
            def current(o):
                A=m.d['artifacts']; a=A.get(o['id'])
                if not a or Path(a['path']).parts[:2]!=('.store',sid) or Path(*Path(a['path']).parts[3:])!=Path(os.path.normpath(o['path'])): return False
                f=m.file(o['id'])
                return a['kind']==o['kind'] and f.is_file() and not (o['kind'] in POL['raw'] and media_signature(f)) and sha(f)==a['sha256'] and a.get('note','').endswith('key '+key) and lineage.proven(m,o['id'],st) and bool(a.get('draft'))==draft and sorted((p['id'],p['fp'],p['version']) for p in a['parents'])==snap
            if all(current(o) for o in st['makes']): row['state']='CURRENT'; log('INFO','outputs are current, not run again',stage=sid,state='CURRENT')
            else:
                lost=[i for i in views() if i in ins]
                if lost: row.update(state='FAILED',why=[f'OUT could not be pointed at the version of {i} on record, so this stage was not run on it' for i in lost]); log('ERROR','inputs could not be brought in line with the record',stage=sid,state='FAILED'); continue
                tries=1+int(st.get('retries',1)); ok=False; sd=None; why=''
                for k in range(tries):
                    row['attempts']=k+1; sd=stg/f'{sid}-{k+1}'; sd.mkdir(); began=now()
                    # A worker receives the runner's exact authorized direct
                    # inputs, not the writable manifest or guessed output links.
                    inputs={}
                    for i in ins:
                        a=m.d['artifacts'][i];inputs[i]=dict(version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],path=str(m.file(i).resolve()),kind=a['kind'],draft=bool(a.get('draft')),draws=a.get('draws'),parents=a['parents'])
                    tmp=stg/f'inputs-{sid}-{k+1}.json';tmp.write_text(json.dumps(inputs,sort_keys=True));os.chmod(tmp,0o444);os.replace(tmp,stg/'inputs.json')
                    with open(out/'logs'/f'{sid}.log','a') as lf:
                        lf.write(f'--- {now()} run {rid} attempt {k+1}\n'); lf.flush()
                        try: rc=subprocess.run([fmt(x,sd) for x in st['run']],cwd=cwd,stdout=lf,stderr=subprocess.STDOUT,timeout=st.get('timeout',3600)).returncode
                        except subprocess.TimeoutExpired: rc=-1; lf.write('timed out\n')
                    lost=[o['id'] for o in st['makes'] if not ((sd/o['path']).is_file() and (sd/o['path']).stat().st_size>0)]
                    # Check actual raw output bytes, not only filename extensions.
                    # Never follow a staged symlink while classifying bytes.
                    for o in st['makes']:
                        p=sd/o['path']
                        if o['kind'] in POL['raw'] and p.is_file() and not any(q.is_symlink() for q in (p,*[x for x in p.parents if x!=sd and sd in x.parents])):
                            try:
                                if media_signature(p):lost.append(o['id']+' (media bytes disguised as raw data)')
                            except OSError:lost.append(o['id']+' (cannot classify raw output bytes)')
                    # Do not follow a generated symlink (including nested paths)
                    # or a hardlink to an external input when sealing output.
                    unsafe=[str(p.relative_to(sd)) for p in sd.rglob('*') if p.is_symlink() or (p.is_file() and p.stat().st_nlink>1)]
                    if unsafe:lost+=['unsafe staged file: '+p for p in unsafe]
                    ok=rc==0 and not lost; why=f'exit {rc}' if rc else f"the command exited 0 but this attempt did not write: {', '.join(lost)}"
                    if ok: break
                    shutil.rmtree(sd,ignore_errors=True); log('WARN',f'attempt {k+1} of {tries} failed ({why})',stage=sid)
                    if k+1<tries: time.sleep(min(20,.5*2**k)*(1+random.random()*.25))
                if not ok: row.update(state='FAILED',why=[f'failed {tries} time(s), last: {why}. Nothing was published; see logs/{sid}.log']); log('ERROR','failed',stage=sid,state='FAILED'); continue
                gen=store/sid/f'{key}-{rid}-{row["attempts"]}'
                try:
                  with m._tx():                                     # commit: inputs compared again, then the whole version published by one rename and recorded in one write
                    A=m.d['artifacts']; moved=moved_inputs()
                    if moved: row.update(state='FAILED',why=[f'input {i} changed while the stage was running (it is not the version this stage read); nothing was published' for i in moved])
                    elif all(current(o) for o in st['makes']): row['state']='CURRENT'; row['why']=['another run published the same work first; this run\'s copy was discarded']
                    else:
                        for o in st['makes']:
                            p=sd/o['path']
                            if o['kind'] in POL['raw'] and media_signature(p):
                                raise ValueError('media bytes disguised as raw output: '+o['id'])
                            os.chmod(p,0o444)
                        slip=lineage.write_receipt(m,st,key,rid,row['attempts'],ins,sd,[fmt(x,sd) for x in st['run']],began); gen.parent.mkdir(parents=True,exist_ok=True); os.rename(sd,gen); seal(gen)
                        for o in st['makes']: m.register(o['id'],o['kind'],os.path.relpath(gen/o['path'],out),parents=ins,shot=o.get('shot'),frames=o.get('frames'),draft=draft,note=f"stage {sid}; receipt {slip}; key {key}",draws=o.get('draws'))
                        row['state']='RAN'
                except Exception as x:                              # nothing was recorded: the earlier version is untouched and still the one on record
                    rm(gen); row.update(state='FAILED',why=[f'could not publish what the stage made ({type(x).__name__}: {str(x)[:120]}). Nothing changed on record; the earlier version, if any, is intact'])
                shutil.rmtree(sd,ignore_errors=True)
                if row['state']=='FAILED': log('ERROR',row['why'][0][:160],stage=sid,state='FAILED'); continue
                lost=[o['id'] for o in st['makes'] if o['id'] in views()]
                if lost: row['why']+=[f'published and on record, but OUT/{o["path"]} could not be pointed at it; the next run repairs the link' for o in st['makes'] if o['id'] in lost]; row['unlinked']=lost
                log('INFO',('ran' if row['state']=='RAN' else 'made by another run meanwhile')+(' (DRAFT: a diagnostic preview)' if diag else ' (DRAFT: its inputs are not clean)' if draft else ''),stage=sid,state=row['state'])
            made[sid]=[o['id'] for o in st['makes']]; row['makes']=made[sid]
            def rerun(t,st=st,cwd=cwd):
                subprocess.run([fmt(x,t) for x in st['run']],cwd=cwd,capture_output=True); return Path(t)/st['makes'][0]['path']
            for o in st['makes']: row['gates'][o['id']]=gateset.run_gates(m,o['id'],POL,gateset.Ctx(R,P,m.file(o['id']),rerun,m,o['id']))
        except Exception as x: row.update(state='FAILED',why=row['why']+[f'the runner could not finish this stage ({type(x).__name__}: {str(x)[:140]}). Nothing it made was recorded']); log('ERROR',row['why'][-1][:160],stage=sid,state='FAILED')
    shutil.rmtree(stg,ignore_errors=True)
    try: (out/'.staging').rmdir()
    except OSError: pass
    unlinked=views()
    if not unlinked: sweep()
    # ---- report
    outs=[i for r in S if r['state'] in('RAN','CURRENT') for i in r['makes']]; 
    checked=list(dict.fromkeys([i for r in S if r['state'] in ('RAN','CURRENT','REGISTERED') for i in r['makes']]))
    # Given designs are also real approval obligations. A stage-less artifact
    # is not allowed to make an otherwise blocked run look ready.
    probs=m.problems(checked,POL)+m.unwitnessed(checked,POL,gateset.witness(m)) if checked else []
    if a_film(): probs+=obligations.run_problems(m,P,R,POL)[0]; probs+=not_true(m,whole_result(),POL)
    probs=probs+on_the_side()+voice.owed(m,P,True)
    m.keep_events(); auth=m.source_ok()
    if not auth: probs.append(dict(code='NOT AUTHORISED',artifact='source',gate='source',detail='no current owner signature authorizes release of this source'))
    bad=[r for r in S if r['state'] in('FAILED','BLOCKED')]+([dict(stage='(links)')] if unlinked else [])
    try: LN=[f for f in lineage.check(project,out) if f['verdict'] not in('PASS','NOT APPLICABLE')]
    except Exception as x: LN=[dict(rule='LIN',verdict='FAIL',entity='project',observed=f'the lineage check itself failed ({type(x).__name__}: {str(x)[:140]})')]
    if any(f['verdict']=='FAIL' for f in LN): bad.append(dict(stage='(lineage)'))
    probs=probs+[dict(code='LINEAGE '+f['verdict'],artifact=str(f.get('entity','project')),gate=f['rule'],detail=str(f['observed'])) for f in LN]
    rep=dict(project=P['name'],runId=rid,time=now(),manifest_rev=m.d.get('rev'),stages=S,release=dict(blocked=bool(probs) or not auth or bool(bad),source_authorised=auth,problems=probs),unlinked=unlinked,files={i:dict(kind=a['kind'],version=a['version'],sha256=a['sha256'],draft=a['draft'],path=a['path']) for i,a in m.d['artifacts'].items() if not i.startswith('src:')})
    (out/'gate-report.json').write_text(json.dumps(rep,indent=1)); orders=repair_orders(project,out,P,m,S,LN,rid)
    L=[f"# Gate report: {P['name']}",'',P.get('about',''),'',f"Run {rid}, {rep['time']}. Manifest revision {rep['manifest_rev']}.",'','## Stages','| Stage | State | Tries | Made | Why |','|---|---|---|---|---|']
    L+=[f"| {r['stage']} | {r['state']}{' (DRAFT)' if r['draft'] and r['state'] in('RAN','CURRENT') else ''} | {r['attempts'] or ''} | {', '.join(i for i in r['makes'] if not i.startswith('src:')) or (str(len(r['makes']))+' source files' if r['makes'] else '')} | {'; '.join(r['why'][:6])} |" for r in S]
    if unlinked: L+=['',f"OUT could not be pointed at the version on record for: {', '.join(unlinked)}. The record and the versions are intact; the next run repairs the links."]
    L+=['','## Gates','| File | Gate | Verdict |','|---|---|---|']+[f"| {i} | {g} | {v} |" for r in S for i,G in r['gates'].items() for g,v in G.items()]
    L+=['','## Release',f"**{'BLOCKED' if rep['release']['blocked'] else 'CLEAR'}**"+('' if auth else '. No release permission signed by the owner is on record for the source.'),'']+[f"- {p['code']} {p['artifact']}"+(f" [{p['gate']}]" if p.get('gate') else '')+f": {p['detail'][:200]}" for p in probs[:60]]+([f'- and {len(probs)-60} more (see gate-report.json)'] if len(probs)>60 else [])
    L+=['','## Repair orders',f'{len(orders)} planned in repair-orders.json. Nothing is repaired by this run.' if orders else 'None: nothing failed.']
    code=1 if bad else 3 if rep['release']['blocked'] else 0
    if release:                                                 # the one way out: only after this run re-ran every gate and found nothing blocking
        i,dest=release; rep['released']=None
        if code: L+=['',f'## Release of {i}','**NOT RELEASED**: this run did not end clear.']; log('WARN',f'{i} not released: the run did not end clear',state='NOT RELEASED')
        elif i not in outs: code=3; rep['release']['blocked']=True; L+=['',f'## Release of {i}','**NOT RELEASED**: it is not a file a stage of this project made or confirmed in this run.']; log('WARN',f'{i} not released: not made or confirmed by this run',state='NOT RELEASED')
        else:
            try:
                last=Manifest(out/'manifest.json',project=P['name'],trust=m.trust); last.confirms=confirms
                problem=release_registered(last,i,POL,dest)
                if problem:raise Blocked([problem])
                promote(last,i,POL,dest,gateset.witness(m)); rep['released']=dict(artifact=i,dest=str(dest)); L+=['',f'## Release of {i}',f'**RELEASED** to {dest}']; log('INFO',f'{i} released',state='RELEASED')
            except Blocked as x: code=3; rep['release']['blocked']=True; rep['release']['problems']=x.problems; L+=['',f'## Release of {i}','**NOT RELEASED**']+[f"- {q['code']} {q['artifact']}: {q['detail'][:200]}" for q in x.problems[:40]]; log('WARN',f'{i} not released',state='NOT RELEASED')
        (out/'gate-report.json').write_text(json.dumps(rep,indent=1))
    (out/'gate-report.md').write_text('\n'.join(L)+'\n'); log('INFO','report written',state='BLOCKED' if rep['release']['blocked'] else 'CLEAR')
    return rep,code
if __name__=='__main__':
    a=sys.argv[1:]; out=a[a.index('--out')+1] if '--out' in a else None
    if not a or not Path(a[0]).is_file(): sys.exit('say which project: python3 studio/run.py projects/NAME.json [--out DIR]')
    rel=(a[a.index('--release')+1],a[a.index('--release')+2]) if '--release' in a and len(a)>a.index('--release')+2 else None
    if '--release' in a and not rel: sys.exit('say what to release and where: --release FILE_ID DEST')
    rep,code=run(a[0],out,release=rel)
    if code==2: print('\nthe project file is not valid; nothing was run'); sys.exit(2)
    if rel: print(f"{rel[0]}: {'RELEASED to '+rel[1] if rep.get('released') else 'NOT RELEASED'}")
    print(f"\n{rep['project']}: release {'BLOCKED' if rep['release']['blocked'] else 'CLEAR'}; report in {Path(out or R/'out'/rep['project'])/'gate-report.md'}"); sys.exit(code)
