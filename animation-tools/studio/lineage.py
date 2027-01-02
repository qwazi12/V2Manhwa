"""LINEAGE. Was every file made from exactly what the project says it is made from, and does every approval still stand?

The list of required inputs is worked out here from the project file (studio/run.py's own rules: the stages a stage needs, the scripts its command names
and everything those import). A caller cannot hand in a list. What is on record is read from the runner's manifest (studio/manifest.py); nothing is recorded here.

  LIN-01 complete    the inputs on record are exactly the required ones: none missing, none extra; and the command reads nothing it did not declare
  LIN-02 unchanged   every file on record is the file on disk, and every input is still the version it was when the product was made
  LIN-03 current     nothing is made, however far down, from something that has since changed
  LIN-04 approvals   no approval stands on a file when the file, or anything it was made from, has changed since
  LIN-05 named       every asset is the one the plan names. A stage of source files may carry  "assets": {"<file as listed>": {"sha256":..., "is":"what it shows"}}.
                     A file that is not the named one fails however fresh its hash. An asset nobody named is NEEDS REVIEW
  LIN-06 provenance  the product carries a receipt of the run that made it, and the receipt still agrees with everything (below). A product registered by hand has only
                     after-the-fact hashes: they show it has not changed since, not what it was made from (evidence `proxy`, NEEDS REVIEW)

RECEIPT. The runner writes one with write_receipt() inside the same transaction that publishes and records a product, into the product's own read-only version folder, and its hash
goes on record with the product. It holds: run, stage, attempt, key; the command as the project gives it and as it was run, folder, Python; every input with version, fingerprint and
hash as compared at that moment; EVERY file the attempt left, with hash and size (also those that are not registered: masks, frames); the code of the runner and of the checks that answer
for these products, each as one hash over the file and all it imports; start and end. broken() compares it with record and disk. unproven() does that for the inputs of a stage and
for all they were made from, BEFORE the stage runs: no drawing or rendering starts from a product without a good receipt.
WHAT IT DOES NOT PROVE. Receipts are not signed. Somebody who can write to the output folder can make a whole new receipt, folder, manifest entry and log line that agree with each other, with files no
run ever made, and this check will pass them (regress/f4_evidence.py LIN-FORGE-WHOLE shows it). It finds accidents, products put in by hand, edits, partial forgeries, and products of older code. It does
not keep out a determined writer: that takes another user account, or a signing key the writer cannot read. For a stage that always makes the same bytes, making it again and comparing is stronger.
A data file a script opens by itself is found only when the script names it in a plain string.

  python3 studio/lineage.py PROJECT.json [--out DIR]        exit 0 clear, 1 FAIL, 3 NEEDS REVIEW"""
import sys,os,ast,json,hashlib,re,stat,datetime
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
HERE=Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path: sys.path.insert(0,str(HERE.parent))
if str(HERE) not in sys.path: sys.path.insert(0,str(HERE))
from studio import run as RUN, policy as PL, receipt_binding as RB, scene_runtime_receipts as RTREC
from studio import implementation_tables as IT
from manifest import Manifest,sha,gates_for,fingerprint,record_fingerprint,dependency_refs
sys.path.append(str(HERE.parent/'gates'))
from rendered import finding as _finding,stamp_all
import observer as OB, gateset as GS

VERSION=RULES='lin-2.2'
R=RUN.R
NAMES_A_FILE=re.compile(r'[\w./ -]+\.(json|png|jpg|wav|txt|csv)')

def finding(rule,verdict,observed,entity,units=(),required=None,evidence='measured',unit='inputs',rec=None,sha256='',fault='',at='',**more):
    """units: the ids that were compared; required: the ids that had to be. gates/rendered.py finding() refuses a PASS when the two differ."""
    return dict(_finding(rule,verdict,observed,WHAT[rule],entity=entity,units=units,required=required,unit=unit,kind=evidence,source='project file, manifest and run log',artifact=(entity,sha256 or (rec or {}).get('sha256',''),(rec or {}).get('version',''),(rec or {}).get('fp','')),checker=('studio/lineage.py',VERSION),at=at,fault=fault,**more),artifact=entity)
def source_id(p,home):
    """the id studio/run.py gives a source file"""
    p=Path(p).resolve(); return 'src:'+(os.path.relpath(p,R) if RUN.inside(p,(R,)) else os.path.relpath(p,home))

# ---------------------------------------------------------------- what the project requires
def required(project,out=None):
    """-> (project, home folder, output folder, need, loose)
    need   {artifact id: dict(stage, kind, inputs={ids}, file=source path or None, asset=what the plan names or None, st=the stage that makes it)}
    loose  [(stage, verdict, what its command or scripts read without declaring it)]"""
    P,home,out=RUN.load(project,out); need={}; made={}; loose=[]; given=PL.POLICY.get('given',[])
    implementation_stages=IT.scope(P['stages'])
    # Freeze one static analysis for all command script entries. This is
    # scoped to this invocation only; actual stage reads and given_paths
    # still resolve in the same original topological stage order.
    from studio.code_closure import FrozenClosure,ClosureChanged
    scan=FrozenClosure(R,RUN.SKIP)
    entries={st['id']:command_script_entries(st,home) for st in P['stages'] if 'run' in st}
    forest=iter(scan.walk_many([p for roots in entries.values() for p in roots],ignore_syntax=True))
    closures={sid:[(p,next(forest)) for p in roots] for sid,roots in entries.items()}
    literals={}
    paths={os.path.normpath(o['path']):o['id'] for st in P['stages'] for o in st.get('makes',[])}
    given_paths={}
    def source(p,kind=None):
        i=f'{kind}:{p.stem}' if kind in given else source_id(p,home)
        fresh=i not in need
        need.setdefault(i,dict(stage=None,kind=kind if kind in set(given)|{'panel','data','report'} else 'code' if p.suffix=='.py' else 'data',inputs=set(),file=p,asset=None))
        if fresh:given_paths.setdefault(p.resolve(),set()).add(i)
        return i
    for st in P['stages']:
        sid=st['id']
        if 'files' in st:
            made[sid]=[]
            for f in st['files']:
                i=source((R/f).resolve(),st.get('kind','code')); need[i].update(stage=sid,asset=(st.get('assets') or {}).get(f)); made[sid].append(i)
            continue
        ins=set(RUN.selected_inputs(st,made)); all_ids={i for n in st.get('needs',[]) for i in made[n]}
        scripts,reads=command_reads(st,home,paths,given_paths,closures=closures[sid])
        for what,i in reads:
            if i not in ins: loose.append((sid,'FAIL',f'its command reads {what}, which is not one of its inputs'))
        code_ids={source(p) for p in scripts}
        ins|=code_ids
        if RUN.coordinator_mode(st) in RUN.CODE_GUARD_MODES:
            code_guards={i for i in ins if need[i]['kind']=='code'};all_ids|=code_guards;ins-=code_guards
        for p in scripts:
            if p not in literals:
                raw=p.read_bytes()
                if hashlib.sha256(raw).hexdigest()!=scan.sources[p][1]:raise ClosureChanged(f'{p}: source changed before named literal analysis')
                literals[p]=named_literals(raw)
        tables = dict(IT.PINS) if sid in implementation_stages else {}
        if any(need[i]['kind']!='data' or need[i]['file']!=R/i[4:] or
               need[i]['asset']['sha256']!=h for i,h in tables.items()):
            raise ValueError('Unbound implementation table.')
        for what,p,script,word in files_named(scripts,R/st.get('cwd','.'),literals=literals,origins=True):
            if not IT.reads(script,word,p,tables) and not (given_paths.get(p.resolve(),{source_id(p,home)}) & (ins|all_ids if RUN.coordinator_mode(st) in RUN.CODE_GUARD_MODES else ins)): loose.append((sid,'NEEDS REVIEW',f'{what}, which exists and is not one of its inputs'))
        for o in st['makes']: need[o['id']]=dict(stage=sid,kind=o['kind'],inputs=set(ins),guards=all_ids-ins,file=None,asset=None,st=st,**({'implementation':tables} if tables else {}))
        made[sid]=[o['id'] for o in st['makes']]
    # Named-literal paths were freshly resolved for each stage above,
    # not memoized as approvals. Recheck every source and import probe after
    # the entire graph derivation so changed/reverted first reads cannot hide.
    scan.verify()
    return P,home,out,need,loose

def command_script_entries(st,home):
    cwd=R/st.get('cwd','.');out=[]
    for x in st['run'][1:]:
        if any(k in x for k in ('{stage}','{inputs}','{out}')):continue
        c=Path(x.replace('{root}',str(R)));c=c if c.is_absolute() else cwd/c
        if c.is_file() and c.suffix=='.py' and RUN.inside(c,(R,home)):out.append(c)
    return out

def command_reads(st,home,paths,given_paths=None,*,closures=None):
    """-> (every script the command runs or imports, [(name, artifact id or None)] of the other files it reads)"""
    cwd=R/st.get('cwd','.'); scripts={}; reads=[]; given_paths=given_paths or {}; root_index=0
    for x in st['run'][1:]:
        if '{stage}' in x or '{inputs}' in x: continue
        if '{out}' in x:                                             # something another stage made: the file itself, or the folder it is in
            q=os.path.normpath(x.split('{out}',1)[1].lstrip('/')); hit=[i for k,i in paths.items() if q==k or q.startswith(k+os.sep) or k.startswith(q+os.sep) or q=='.']
            reads+=[(f'{q} from the output folder',i) for i in hit or [None]]; continue
        c=Path(x.replace('{root}',str(R))); c=c if c.is_absolute() else cwd/c
        if not c.is_file(): continue
        if c.suffix=='.py' and RUN.inside(c,(R,home)):
            if closures is None:scripts.update(RUN.closure(c,{}))
            else:
                from studio.code_closure import ClosureChanged
                if root_index>=len(closures) or closures[root_index][0]!=c:raise ClosureChanged('declared command roots changed during lineage analysis')
                scripts.update(closures[root_index][1]);root_index+=1
        else:
            ids=given_paths.get(c.resolve(),{source_id(c,home)})
            if len(ids)!=1:reads.append((c.name+' (ambiguous registered path)',None))
            else:reads.append((c.name,next(iter(ids))))
    if closures is not None and root_index!=len(closures):
        from studio.code_closure import ClosureChanged
        raise ClosureChanged('declared command roots changed during lineage analysis')
    return list(scripts),reads
@lru_cache(maxsize=512)
def named_literals(raw):
    return tuple(sorted({n.value for n in ast.walk(ast.parse(raw)) if isinstance(n,ast.Constant) and isinstance(n.value,str) and NAMES_A_FILE.fullmatch(n.value)}))

def files_named(scripts,cwd,*,literals=None,origins=False):
    """data files that exist and that a script names in a plain string"""
    out=[]
    for f in scripts:
        # Current exact bytes each call and fresh candidate path lookup.
        for w in named_literals(f.read_bytes()) if literals is None else literals[f]:
            # The historical fence declares a deny-list, not a source read.
            # Suppress only the exact literal if it occurs exclusively inside
            # that deny-list assignment in the actual bound checker file. Any
            # future second occurrence or direct project reference remains owed.
            if f.resolve()==(R/'studio/legacy_fence.py').resolve():
                tree=ast.parse(f.read_bytes());deny=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='LEGACY' for t in n.targets)]
                if len(deny)==1:
                    excluded={id(n) for n in ast.walk(deny[0])};occ=[n for n in ast.walk(tree) if isinstance(n,ast.Constant) and n.value==w]
                    if occ and all(id(n) in excluded for n in occ):continue
            p=next((c for c in (cwd/w,f.parent/w,R/w) if c.is_file()),None)
            if p:
                row=(f'{f.name} names the file {w}',p)
                out.append((*row,f,w) if origins else row)
    return out

# ---------------------------------------------------------------- what is on record
def descendants(m,ids):
    """everything on record made from these, however far down"""
    kids=defaultdict(set); out=set(); todo=list(ids)
    for i,a in m.d['artifacts'].items():
        for p in dependency_refs(a): kids[p['id']].add(i)
    while todo:
        for k in kids[todo.pop()]-out-set(ids): out.add(k); todo.append(k)
    return out
def moved(m):
    """{artifact: why} for every file that is not what its own record says, or was made from another version of a direct input"""
    A=m.d['artifacts']; W={}
    for i,a in A.items():
        if not m.file(i).is_file(): W[i]='its file is gone'
        elif sha(m.file(i))!=a['sha256']: W[i]='its file is not the one on record'
        elif record_fingerprint(a)!=a['fp']: W[i]='its record was edited'
        for p in dependency_refs(a):
            q=A.get(p['id'])
            if i not in W and (q is None or (q['fp'],q['version'],q['sha256'])!=(p['fp'],p['version'],p['sha256'])): W[i]=f"it was made from version {p['version']} of {p['id']}, which is now "+(f"version {q['version']}" if q else 'not on record')
    return W
def approvals(m,policy=None):
    """every PASS and every person's decision recorded for the version now on record: [(artifact, gate, 'VALID' or 'VOID', why)].
    One changed input, however far up, voids everything that stands on it. An approval of an older version is history: the manifest never counts it."""
    policy=policy or PL.POLICY; W=moved(m); A=m.d['artifacts']; out=[]
    for r in m.d['verdicts']+[dict(x,verdict='PASS',decision=True) for x in m.d['resolutions']]:
        i=r['artifact']; a=A.get(i)
        if not a or r['verdict']!='PASS' or (r['version'],r['fp'])!=(a['version'],a['fp']): continue
        if not r.get('decision') and m.verdict(i,r['gate'],r['rule_version']) is not r: continue              # replaced by a later verdict
        now=gates_for(policy,a['kind'])[0].get(r['gate']); why=next((f'{u}: {W[u]}' for u in [i]+sorted(m._all_upstream(i)) if u in W),'')
        if not why: why=unsigned(m,r,policy)
        if not why and not r.get('decision'): why=other_code(r['evidence'])
        if not why and now not in(None,r['rule_version']): why=f"it was given under rules {r['rule_version']}; they are now {now}"
        out.append((i,r['gate'],'VOID' if why else 'VALID',why))
    return out
def unsigned(m,r,policy):
    """why a person's decision does not count, or ''. A machine verdict has no signature to look at."""
    k=dict(i=r['artifact'],gate=r['gate'],rule_version=r['rule_version'])
    if r.get('decision'): bad=m._signed(r,'reviewer',action='resolve',finding=r['finding'],decision='resolved',evidence=dict(reason=r.get('reason'),evidence=r.get('evidence')),**k)
    elif r['gate'] in policy.get('human',{}): bad=m._signed(r,policy['human'][r['gate']],action='verdict',finding='',decision=r['verdict'],evidence=r['evidence'],**k)
    else: return ''
    return f'it carries no valid signature ({bad})' if bad else ''
def other_code(E):
    """evidence says which code found it (evidence.checker_sha256: the checker and all it imports). Is that still the code?"""
    for e in E:
        e=e.get('evidence') if isinstance(e.get('evidence'),dict) else {}; c,h=e.get('checker'),e.get('checker_sha256')
        if h and (not (R/str(c)).is_file() or OB.code_of(R/c)!=h): return f'the code of {c}, or of something it uses, has changed since'
    return ''
RECEIPT='.receipt.json'
def files_in(folder):
    """every file below a folder, except the receipt: {path: {sha256, bytes}}"""
    F=Path(folder); return {str(p.relative_to(F)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in sorted(F.rglob('*')) if p.is_file() and str(p.relative_to(F))!=RECEIPT}
def checks_of(st):
    """{kind:gate: the code that answers it now}, for what a stage makes"""
    routes={}
    for k in sorted({o['kind'] for o in st['makes']}):
        for g in PL.POLICY['gates'].get(k) or {}:
            r=GS.routed(k,g)
            if r:routes[f'{k}:{g}']=r[1]
    paths=list(dict.fromkeys(f for fs in routes.values() for f in fs))
    pins=OB.dependency_fingerprints(paths,root=R)
    return {key:{f:pins[f] for f in files} for key,files in routes.items()}
def sound_proof_matches(st,w,files,inputs=None,guards=None):
    """Exact sound receipt roster; no source waveform read or listening claim."""
    try:
        from finish import sound_coordinator as SC,local_sfx_package as LP,procedural_sound_source as PS
        from collections import Counter
        mode=RUN.coordinator_mode(st)
        if mode not in ('sound-stems','sound-master','local-stems','local-master') or RUN.coordinator_execution(mode)!='in-process-sound':return False
        if mode.startswith('local-'):LP.declarations({'stages':[st]},mode,st['makes'])
        else:SC.declaration(mode,{'stages':[st]},st['makes'])
        S,G=exact_receipt_inputs(st,w,inputs,guards);ks=Counter(q['kind'] for q in S.values() if q['kind']!='code')
        if set(files)!={o['path'] for o in st['makes']}:return False
        if w['mode']!=mode or w['format']!=(LP.RULES if mode.startswith('local-') else SC.RULES) or w['provider_authorized'] is not False or w['release'] is not False or w['production_approved'] is not False:return False
        common={'format','mode','authority','provider_authorized','release','selected','guards','outputs','production_approved'}
        if mode=='local-stems':
            if ks!=Counter({LP.L.KIND:1}) or w['authority']!='STAGED_LOCAL_SOURCE_STEMS_ONLY' or w['requires_independent_listening'] is not True:return False
            extra={'requires_independent_listening'}
        elif mode=='local-master':
            if ks!=Counter({LP.L.KIND:1,LP.REPORT:1,LP.PCM:3}) or w['authority']!='STAGED_LOCAL_SOURCE_MASTER_ONLY' or w['requires_gate']!=LP.MASTER_RULES:return False
            extra={'requires_gate'}
        else:
            if w['authority']!='STAGED_UNAPPROVED_SOUND_METADATA_OR_STEMS_ONLY' or type(w['samples_per_channel']) is not int or w['samples_per_channel']<=0:return False
            # Spoken archive is exactly one narration set plus exact one
            # typed original audio and four metadata records. Actual source
            # intent, sibling identity and listening remain independent gates.
            has_narration=bool(ks.get('narration'))
            if has_narration:
                if {k:ks.pop(k,0) for k in ('narration','narration-source-audio','data')}!={'narration':1,'narration-source-audio':1,'data':4}:return False
            if mode=='sound-stems':
                ks.pop('skeleton',0) # count independently bound to motion at worker/gate
                from finish import local_audio_scope as LA
                local=[k for k in LA.KINDS if ks[k]]
                expected=Counter([*SC.BASE.values(),*PS.EXTRA,'wind-source','wind-contract','wind-pin','wind-field'])
                if local:
                    if len(local)!=1 or ks[local[0]]!=1 or ks['audio-intent'] or has_narration:return False
                    expected.pop('audio-intent');expected[local[0]]=1;expected[LA.runtime_kind(local[0])]=1
                if ks!=expected:return False
                report=next(o for o in st['makes'] if o['kind']=='sound-worker-report')
                if w['report_sha256']!=files[report['path']]['sha256'] or w['requires_independent_listening'] is not True or w['codec_supervision']!='exact pinned executable before/after each invocation; shared monotonic child-process deadline':return False
                tools=w['tools'];unresolved=w['unresolved']
                if type(tools) is not dict or set(tools)!={'ffmpeg','ffprobe'} or not all(type(x) is dict and set(x)=={'path','sha256'} and isinstance(x['path'],str) and Path(x['path']).is_absolute() and '..' not in Path(x['path']).parts and isinstance(x['sha256'],str) and re.fullmatch('[a-f0-9]{64}',x['sha256']) for x in tools.values()) or not isinstance(unresolved,list):return False
                extra={'tools','samples_per_channel','report_sha256','unresolved','requires_independent_listening','codec_supervision'}
            else:
                if ks!=Counter(SC.SM.BASE.values()) or w['requires_gate']!=SC.SM.RULES:return False
                extra={'samples_per_channel','requires_gate'}
        if set(w)!=common|extra:return False
        expected={o['id']:dict(kind=o['kind'],path=o['path'],**exact_file_evidence(files,o['path'])) for o in st['makes']}
        return RB.same(w['outputs'],expected)
    except (KeyError,ValueError,TypeError,AttributeError,IndexError,StopIteration):return False

def design_return_matches(st,w,files,inputs=None,guards=None):
    try:
        from assets import design_returns as DR
        mode=RUN.coordinator_mode(st)
        if mode not in (DR.SOURCE_KIND,DR.DD.RAW_KIND) or RUN.coordinator_execution(mode)!='in-process-design-return' or len(st['makes'])!=1:return False
        o=st['makes'][0];f=exact_file_evidence(files,o['path']);S,G=exact_receipt_inputs(st,w,inputs,guards)
        rec={i:(None,p) for i,p in S.items()};DR.roles(rec,[i for i in S],DR.SOURCE_KIND if mode==DR.DD.RAW_KIND else None)
        expected=DR.SOURCE_RULES if mode==DR.SOURCE_KIND else DR.RULES
        z=w['measurement'];canvas=z['canvas']
        if set(z)!={'bytes','sha256','decoded_pixel_sha256','canvas','channels','visible_pixels'} or not isinstance(canvas,list) or len(canvas)!=2 or not all(type(k) is int and 64<=k<=4096 for k in canvas) or type(z['channels']) is not int or z['channels'] not in (3,4) or not isinstance(z['decoded_pixel_sha256'],str) or not re.fullmatch('[a-f0-9]{64}',z['decoded_pixel_sha256']) or type(z['visible_pixels']) is not int or not 16<=z['visible_pixels']<=canvas[0]*canvas[1]:return False
        return (set(w)=={'format','mode','output','measurement','selected','guards','provider_authorized','art_approved','production_release'} and w['format']==expected and w['mode']==mode and RB.same(w['output'],dict(o,sha256=f['sha256'])) and
                z['sha256']==f['sha256'] and RB.same(z['bytes'],f['bytes']) and set(files)=={o['path']} and
                w['provider_authorized'] is False and w['art_approved'] is False and w['production_release'] is False)
    except (KeyError,TypeError,ValueError,AttributeError,IndexError):return False

def component_materialization_matches(st,w,files):
    try:
        from assets import component_catalog as C
        o=st['makes'][0];f=files[o['path']]
        return w['format']==C.MAT_RULE and w['mode']=='component-materialized' and w['output']==dict(o,sha256=f['sha256']) and w['provider_authorized'] is False and w['art_approved'] is False and w['production_release'] is False
    except (KeyError,TypeError,ValueError,AttributeError):return False

def design_view_matches(st,w,files):
    try:
        from assets import design_view_materialization as V
        from assets import design_adoption as DA
        o=st['makes'][0];f=files[o['path']]
        return w['format']==V.RULES and w['mode']==V.KIND and w['output']==dict(o,sha256=f['sha256']) and DA.viewfile(w['role'])==o['path'] and re.fullmatch('[a-f0-9]{64}',w['job']) is not None and w['provider_authorized'] is False and w['art_approved'] is False and w['production_release'] is False
    except (KeyError,TypeError,ValueError,AttributeError):return False

def optical_master_matches(st,w,files):
    try:
        from film import optical_master as OM
        o=st['makes'][0];OM.declaration(OM.MASTER,o);OM.typed_roles([p['kind'] for p in w['selected']],OM.MASTER)
        e=w['execution_receipt'];f=files[o['path']];OM.MX._actual_ok(e['decode_findings'])
        return not st.get('diagnostic') and w['format']==OM.RULES and w['mode']==OM.MASTER and w['production_eligible'] is False and w['authority']=='OPTICAL_MASTER_ACTUAL_DECODE_NOT_PLAYBACK_OR_RELEASE' and [p['id'] for p in w['selected']]==st['inputs'] and e['format']==OM.RULES and e['authority']==w['authority'] and e['intent']==w['selected'][0] and e['admission']==w['selected'][1] and e['sound_master']==w['selected'][2] and e['output']['sha256']==f['sha256'] and e['output']['bytes']==f['bytes'] and e['release_authority'] is False and all(re.fullmatch('[a-f0-9]{64}',e[k]) for k in ('command_sha256','input_sha256')) and w['output']==o|e['output']
    except (KeyError,TypeError,AttributeError,ValueError):return False

def optical_production_execution_matches(st,w,files):
    try:
        from render import optical_production as OP
        o=st['makes'][0];OP.declaration(OP.EXECUTION,o);e=w['execution_receipt']
        return not st.get('diagnostic') and w['format']==OP.RULES and w['mode']==OP.EXECUTION and w['production_eligible'] is False and w['authority']=='ACTUAL_APPROVED_INPUT_OPTICAL_EXECUTION_ONLY' and [p['id'] for p in w['selected']]==st['inputs'] and [p['kind'] for p in w['selected']]==['renderrequest',OP.SOURCE,OP.IB.EXE_KIND,OP.BACKEND] and e['backend']==w['selected'][3] and e['executable']==w['selected'][2] and bool(e['invocations']) and bool(e['chunks']) and w['output']==o|{'sha256':files[o['path']]['sha256']}
    except (KeyError,TypeError,ValueError,AttributeError):return False

def optical_candidate_matches(st,w,files):
    try:
        from render import optical_candidate as C
        o=st['makes'][0];C.declaration(o);e=w['execution_receipt']
        return st.get('diagnostic') is True and w['format']==C.RULES and w['mode']==C.MODE and w['must_register_draft'] is True and w['production_eligible'] is False and w['authority']=='PRIVATE_OPTICAL_EXECUTION_ONLY' and [p['id'] for p in w['selected']]==st['inputs'] and [p['kind'] for p in w['selected']]==['renderrequest',C.O.ERC.LEDGER,C.IB.EXE_KIND,C.O.KIND,C.BACKEND] and e['backend']==w['selected'][4] and bool(e['invocations']) and bool(e['chunks']) and w['output']=={k:o[k] for k in ('id','kind','path')}|{'sha256':files[o['path']]['sha256']}
    except (KeyError,TypeError,AttributeError,ValueError):return False

def depth_rank_matches(st,w,files,inputs=None,guards=None):
    try:
        from render import depth_rank_worker as D,ranked_candidate as RC,environment_rank_consumer as ERC,native_optical_consumer as NCR
        mode=RUN.coordinator_mode(st)
        if mode not in (*D.MODES,NCR.MODE,ERC.RASTER_MODE,ERC.LEDGER_MODE,'rank-provider') or RUN.coordinator_execution(mode)!='in-process-depth-rank' or len(st['makes'])!=1:return False
        o=st['makes'][0];f=exact_file_evidence(files,o['path']);S,G=exact_receipt_inputs(st,w,inputs,guards)
        if set(files)!={o['path']} or not all(q['kind']=='code' for q in G.values()) or any(k in w and w[k] is not False for k in RB.NEVER):return False
        if mode==NCR.MODE:
            NCR.declaration(o)
            return st.get('diagnostic') is True and w['format']==NCR.RULES and w['mode']==mode and w['must_register_draft'] is True and w['production_eligible'] is False and w['authority']=='PRIVATE_OPTICAL_RASTER_CANDIDATE_ONLY' and w['scope']==dict(rate=str(o['fps']),shot=o['shot'],frames=o['frames']) and all(re.fullmatch('[a-f0-9]{64}',w[k]) is not None for k in ('source_recipe_sha256','schedule_sha256','decoded_rgba_sha256')) and [p['id'] for p in w['selected']]==st['inputs'] and [p['kind'] for p in w['selected']]==['renderrequest',NCR.R.KIND,NCR.STYLE_PROOF,NCR.RECEIVER_PROOF] and w['holds'] and w['output']=={k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']}
        if mode in (ERC.RASTER_MODE,ERC.LEDGER_MODE):
            ERC.declaration(mode,o)
            kinds=[p['kind'] for p in w['selected']];j=kinds.count(ERC.E.KIND);k=kinds.count(ERC.RASTER)
            roles=(kinds==['renderrequest',ERC.E.KIND] if mode==ERC.RASTER_MODE else j>0 and k>0 and kinds==['renderrequest']+[ERC.E.KIND]*j+[ERC.RASTER]*k)
            extra=(w['spec']['id']==o['id'] and w['spec']['shot']==o['shot'] and all(w['spec'][x]==v for x,v in o['draws'].items()) and w['spec']['request']==w['selected'][0] and w['spec']['environment_plan']==w['selected'][1] and bool(w['holds']) if mode==ERC.RASTER_MODE else True)
            return st.get('diagnostic') is True and w['format']==ERC.RULES and w['mode']==mode and w['must_register_draft'] is True and w['production_eligible'] is False and w['authority']==('PRIVATE_ENVIRONMENT_RANK_BYTES_ONLY' if mode==ERC.RASTER_MODE else 'PRIVATE_ENVIRONMENT_RANK_LEDGER_ONLY') and roles and extra and [p['id'] for p in w['selected']]==st['inputs'] and w['output']=={k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']}
        if mode=='rank-provider':
            return (st.get('diagnostic') is True and w['format']==RC.RULES and w['mode']==mode and
                    w['must_register_draft'] is True and w['production_eligible'] is False and
                    w['authority']=='RANKED_PROVIDER_PLAN_ONLY_NO_EXECUTION' and isinstance(w['holds'],list) and bool(w['holds']) and
                    [p['id'] for p in w['selected']]==st['inputs'] and [p['kind'] for p in w['selected']]==['renderrequest','depth-ranked-layer-ledger','bloodshot-executable'] and
                    w['output']=={k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']})
        if mode not in D.MODES:return False
        D.declaration(mode,o);kinds=[p['kind'] for p in w['selected']]
        if [p['id'] for p in w['selected'] if p['kind']!='code']!=st['inputs'] or w['format']!=D.RULES or w['mode']!=mode or w['must_register_draft'] is not True or w['production_eligible'] is not False:return False
        if not RB.same(w['output'],{k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']}) or not isinstance(w['holds'],list):return False
        common={'format','mode','output','selected','guards','holds','must_register_draft','production_eligible','authority'}
        if mode==D.RASTER_MODE:
            if kinds!=['renderrequest',D.N.KIND] or set(w)!=common|{'spec','recipe_sha256','rank_source_lineage_sha256','bsr_measurement'} or w['authority']!='PRIVATE_DIAGNOSTIC_RANK_BYTES_ONLY':return False
            spec=w['spec'];d=o['draws'];expected=D.D.rank_spec(w['selected'][0],w['selected'][1],d['rate'],d['n'],d['i'],o['shot'],{k:spec[k] for k in ('rank','rgba_sha256','ownership_sha256')})
            return RB.same(spec,expected) and spec['id']==o['id'] and spec['rank']==d['rank'] and w['bsr_measurement']['sha256']==f['sha256'] and all(D.MW.ishex(w[k]) for k in ('recipe_sha256','rank_source_lineage_sha256')) and D.MW.ishex(w['bsr_measurement']['decoded_bgra_sha256'])
        return kinds and kinds[0]=='renderrequest' and kinds.count('renderrequest')==1 and kinds.count(D.N.KIND)>0 and kinds.count(D.D.RASTER)>0 and set(kinds)=={'renderrequest',D.N.KIND,D.D.RASTER} and set(w)==common|{'proofs_sha256','mapping_sha256','frames'} and w['authority']=='PRIVATE_DIAGNOSTIC_RANK_LEDGER_METADATA' and type(w['frames']) is int and w['frames']>0 and all(D.MW.ishex(w[k]) for k in ('proofs_sha256','mapping_sha256'))
    except (KeyError,TypeError,ValueError,AttributeError,IndexError):return False

def environment_matches(st,w,files,inputs=None,guards=None):
    try:
        from render import environment_frame_plan as E,environment_rank_layers as ERL,actor_shadow as ASG
        from finish import native_effect_work as NEW,native_effect_geometry as NEG
        from render import native_optical_recipe as NOR,native_optical_proof as NOP,optical_successor as OSP
        o=st['makes'][0];f=files[o['path']];mode=st['run'][2]
        from render import backend_qualification as BQ
        if mode==BQ.MODE:
            BQ.declaration(o);BQ.roles([p["kind"] for p in w["selected"]])
            return not st.get("diagnostic") and w["format"]==BQ.RULES and w["mode"]==mode and w["production_eligible"] is False and w["authority"]=="INDEPENDENT_RUNTIME_BOUND_BACKEND_METADATA_ONLY" and [p["id"] for p in w["selected"]]==st["inputs"] and w["output"]==o|{"sha256":f["sha256"]}
        from render import source_shadow_proof as SSV
        if mode==SSV.KIND:return False # Actual independent full shadow instrument/observer not enrolled.
        from render import optical_physical_light as OPL
        if mode==OPL.KIND:return False # No enrolled instrument or authentic executable receipt exists.
        from render import optical_calibrated_acquisition as OCA
        if mode in OCA.MODES:
            OCA.declaration(mode,o);OCA.roles(mode,[p['kind'] for p in w['selected']])
            return not st.get('diagnostic') and w['format']==OCA.RULES and w['mode']==mode and w['production_eligible'] is False and w['authority']=='CALIBRATED_SOURCE_SCOPE_ONLY' and [p['id'] for p in w['selected']]==st['inputs'] and w['output']==o|{'sha256':f['sha256']}
        from render import optical_metric_worker as OMW
        if mode in OMW.MODES:
            OMW.declaration(mode,o);OMW.roles(mode,[p['kind'] for p in w['selected']])
            return not st.get('diagnostic') and w['format']==OMW.RULES and w['mode']==mode and w['production_eligible'] is False and w['authority']=='EXACT_NUMERIC_OR_INDEPENDENT_INPUT_WRITER_ONLY' and [p['id'] for p in w['selected']]==st['inputs'] and w['output']==o|{'sha256':f['sha256']}
        if mode=='production-optical-master-intent':
            from film import optical_master as OM
            OM.declaration(mode,o);OM.typed_roles([p['kind'] for p in w['selected']],mode)
            return not st.get('diagnostic') and w['format']==OM.RULES and w['mode']==mode and w['production_eligible'] is False and w['authority']=='EXACT_APPROVED_OPTICAL_MASTER_INPUT_ONLY' and [p['id'] for p in w['selected']]==st['inputs'] and w['output']==o|{'sha256':f['sha256']}
        if mode in ('production-optical-empty-plate','production-optical-visual-video'):
            from render import optical_auxiliary as AUX
            AUX.declaration(mode,o)
            return not st.get('diagnostic') and w['format']==AUX.RULES and w['mode']==mode and w['production_eligible'] is False and w['authority']=='EXACT_OPTICAL_AUXILIARY_ONLY' and [p['id'] for p in w['selected']]==st['inputs'] and [p['kind'] for p in w['selected']]==AUX.roles(mode) and w['output']==o|{'sha256':f['sha256']}
        if mode in ('production-optical-observed-mask','production-optical-part-observation'):
            from render import optical_parts as OPART
            roles=[p['kind'] for p in w['selected']]
            if mode==OPART.MASK:
                OPART.mask_decl(o)
                if roles!=['renderrequest','bloodshotlayers',OPART.Q.EXECUTION,OPART.DELIVERY] or not isinstance(w['scope'],list) or len(w['scope'])!=2:return False
            else:OPART.declaration(o);OPART.part_roles(roles)
            return not st.get('diagnostic') and w['format']==OPART.RULES and w['mode']==mode and w['production_eligible'] is False and [p['id'] for p in w['selected']]==st['inputs'] and w['output']==o|{'sha256':f['sha256']} and w['authority']==('EXACT_SUPPLIED_MASK_BYTES_NOT_INDEPENDENT_AUTHORITY' if mode==OPART.MASK else 'INDEPENDENT_ACTUAL_OPTICAL_PART_OBSERVATION_ONLY')
        if mode in ('production-optical-independent-review','production-optical-mux-admission'):
            from render import optical_review as OR
            OR.declaration(mode,o)
            return not st.get('diagnostic') and w['format']==(OR.RULES if mode==OR.REVIEW else OR.ADMISSION_RULES) and w['mode']==mode and w['production_eligible'] is False and w['authority']==('INDEPENDENT_ACTUAL_PRODUCTION_OPTICAL_REVIEW_ONLY' if mode==OR.REVIEW else 'APPROVED_OPTICAL_FLATTENED_INPUT_ONLY') and [p['id'] for p in w['selected']]==st['inputs'] and [p['kind'] for p in w['selected']]==(OR.ROLES if mode==OR.REVIEW else OR.ADMISSION_ROLES) and w['output']==o|{'sha256':f['sha256']}
        if mode in ('production-optical-source-proof','production-optical-source-frame'):
            from render import optical_production as OP
            OP.declaration(mode,o);roles=[p['kind'] for p in w['selected']]
            if mode==OP.SOURCE:OP.source_roles(roles)
            else:
                if roles!=['renderrequest','bloodshotlayers',OP.N.KIND,'world-source-evidence',OP.DELIVERY] or not re.fullmatch('[a-f0-9]{64}',w['decoded_rgba_sha256']):return False
            output=o|{'sha256':f['sha256']}
            return not st.get('diagnostic') and w['format']==OP.RULES and w['mode']==mode and w['production_eligible'] is False and [p['id'] for p in w['selected']]==st['inputs'] and w['output']==output and w['authority']==('INDEPENDENT_APPROVED_NATIVE_OPTICAL_SOURCE_ONLY' if mode==OP.SOURCE else 'ORIGINAL_APPROVED_DELIVERY_COPY_ONLY')
        if mode=='production-optical-qualification':
            from render import optical_qualification as OQ
            OQ.declaration(o)
            return not st.get('diagnostic') and w['format']==OQ.RULES and w['mode']==mode and w['production_eligible'] is False and w['authority']=='QUALIFIED_CURRENT_APPROVED_INPUT_TECHNICAL_SOURCE_ONLY' and [p['id'] for p in w['selected']]==st['inputs'] and [p['kind'] for p in w['selected']]==OQ.ROLES and w['output']=={k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']}
        if mode in (OSP.REVIEW,OSP.MODE):
            roles=[p['kind'] for p in w['selected']]
            if mode==OSP.REVIEW:
                OSP.review_declaration(o);extra=w['authority']=='PRIVATE_OPTICAL_PIXEL_REVIEW_METADATA_ONLY' and w['status'] in ('HELD','INDEPENDENT_ACTUAL_PIXEL_REVIEW_ONLY') and w['scope']==dict(rate=str(o['fps']),shot=o['shot'],frames=o['frames']) and roles==[OSP.C.KIND,OSP.C.R.KIND,OSP.C.STYLE_PROOF,OSP.C.RECEIVER_PROOF,OSP.INTENT]
            else:
                OSP.declaration(o);n=roles.count(OSP.C.KIND);extra=w['authority']=='PRIVATE_OPTICAL_SUCCESSOR_PROVIDER_METADATA_ONLY' and n>0 and roles==['renderrequest',OSP.ERC.LEDGER,OSP.IB.EXE_KIND]+[OSP.C.KIND]*n+[OSP.REVIEW]*n
            return st.get('diagnostic') is True and w['format']==OSP.RULES and w['mode']==mode and w['must_register_draft'] is True and w['production_eligible'] is False and extra and [p['id'] for p in w['selected']]==st['inputs'] and w['output']=={k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']}
        if mode in NOP.MODES:
            NOP.declaration(mode,o);roles=[p['kind'] for p in w['selected']]
            return st.get('diagnostic') is True and w['format']==NOP.RULES and w['mode']==mode and w['must_register_draft'] is True and w['production_eligible'] is False and w['authority']=='PRIVATE_INDEPENDENT_OPTICAL_PROOF_METADATA_ONLY' and w['status'] in ('HELD','INDEPENDENT_SOURCE_PROOF_ONLY') and w['scope']==dict(rate=str(o['fps']),shot=o['shot'],frames=o['frames']) and [p['id'] for p in w['selected']]==st['inputs'] and roles[:2]==[NOR.KIND,NOP.INTENT] and all(k in ('panel','plate','production-cel','bloodshot-raster','environment-prop-rgba','depth-ranked-raster','environment-depth-ranked-raster') for k in roles[2:]) and w['output']=={k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']}
        if mode==NOR.MODE:
            NOR.declaration(o)
            return st.get('diagnostic') is True and w['format']==NOR.RULES and w['mode']==mode and w['must_register_draft'] is True and w['production_eligible'] is False and w['authority']=='PRIVATE_FINITE_OPTICAL_RECIPE_METADATA_ONLY' and w['scope']==dict(rate=str(o['fps']),shot=o['shot'],frames=o['frames']) and [p['id'] for p in w['selected']]==st['inputs'] and [p['kind'] for p in w['selected']]==['renderrequest',NEG.KIND,'native-occlusion-observation',ERL.KIND] and w['output']=={k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']}
        if mode in (NEG.KIND,NEG.STYLE):
            NEG.declaration(mode,o);roles=[p['kind'] for p in w['selected']]
            return st.get('diagnostic') is True and w['format']==NEG.RULES and w['mode']==mode and w['must_register_draft'] is True and w['production_eligible'] is False and w['authority']=='PRIVATE_EFFECT_STYLE_OR_GEOMETRY_METADATA_ONLY' and w['scope']==dict(rate=str(o['fps']),shot=o['shot'],frames=o['frames']) and [p['id'] for p in w['selected']]==st['inputs'] and len(roles)>2 and roles[:2]==[NEG.NW.KIND,NEG.INTENT if mode==NEG.STYLE else NEG.STYLE] and all(k in ('panel','data','world-source-evidence','asset-pack') for k in roles[2:]) and w['output']=={k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']}
        if mode==NEW.KIND:
            NEW.declaration(o)
            return st.get('diagnostic') is True and w['format']==NEW.RULES and w['mode']==mode and w['must_register_draft'] is True and w['production_eligible'] is False and w['authority']=='PRIVATE_NATIVE_EFFECT_WORK_METADATA_ONLY' and w['scope']==dict(rate=str(o['fps']),shot=o['shot'],frames=o['frames']) and [p['id'] for p in w['selected']]==st['inputs'] and [p['kind'] for p in w['selected']] in (NEW.ROLES,NEW.ROLES+[NEW.PR.TRACK]) and w['output']=={k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']}
        if mode==ASG.KIND:
            ASG.declaration(o)
            return st.get('diagnostic') is True and w['format']==ASG.RULES and w['mode']==mode and w['must_register_draft'] is True and w['production_eligible'] is False and w['authority']=='PRIVATE_ACTOR_SHADOW_GEOMETRY_METADATA_ONLY' and w['scope']==dict(rate=str(o['fps']),shot=o['shot'],frames=o['frames']) and [p['id'] for p in w['selected']]==st['inputs'] and [p['kind'] for p in w['selected']]==['renderrequest','environment-frame-plan','native-guides'] and w['output']=={k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']}
        if mode==ERL.KIND:
            return (st.get('diagnostic') is True and w['format']==ERL.RULES and w['mode']==mode and w['must_register_draft'] is True and w['production_eligible'] is False and w['authority']=='PRIVATE_ENVIRONMENT_RANK_METADATA_ONLY' and
                w['scope']==dict(shot=o['shot'],frames=o['frames']) and [p['id'] for p in w['selected']]==st['inputs'] and
                [p['kind'] for p in w['selected']] in (['renderrequest','environment-frame-plan','native-occlusion-observation','depth-ranked-layer-ledger'],['renderrequest','environment-frame-plan','native-occlusion-observation','depth-ranked-layer-ledger','static-shadow-receiver-design']) and
                w['output']=={k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']})
        if w['format']!=E.RULES or w['mode']!=mode or w['production_eligible'] is not False or w['output']!={k:o[k] for k in ('id','kind','path')}|{'sha256':f['sha256']} or [p['id'] for p in w['selected']]!=st['inputs']:return False
        if mode=='environment-frame-plan':
            return st.get('diagnostic') is True and w['must_register_draft'] is True and w['authority']=='PRIVATE_ENVIRONMENT_WORK_METADATA_ONLY' and [p['kind'] for p in w['selected']] in (['renderrequest','environment-surface-package'],['renderrequest','environment-surface-package','environment-light-design']) and w['scope']=={'shot':o.get('shot'),'frames':o.get('frames'),'full':o.get('shot') in (None,'all')}
        if mode==E.LIGHT and len(w['selected'])>=2 and w['selected'][1]['kind']=='environment-light-authoring-request':
            from studio import chapter_light_requests as LR
            return not st.get('diagnostic') and LR.native_receipt(st,w,files,inputs,guards)
        return mode==E.LIGHT and not st.get('diagnostic') and w['physical_light_approved'] is False and w['authority']=='SIGNED_AUTHOR_LIGHT_DESIGN_ONLY' and len(w['selected'])>=3 and [p['kind'] for p in w['selected'][:2]]==['background-layout','environment-light-intent'] and all(p['kind'] in ('panel','data','world-source-evidence') for p in w['selected'][2:]) and w['source_intent']==w['selected'][1] and type(w['states']) is int and w['states']>0
    except (KeyError,TypeError,ValueError,AttributeError,IndexError):return False

def exact_receipt_inputs(st,w,inputs,guards):
    """Receipt binding only, not a live witness or approval."""
    S,G=RB.roster(inputs),RB.roster(guards)
    if set(S)&set(G) or {i for i,r in S.items() if r['kind']!='code'}!=set(st['inputs']):raise ValueError('receipt has foreign selected/guard roles')
    if not RB.same(RB.roster(w['selected']),S) or not RB.same(RB.roster(w['guards']),G):raise ValueError('receipt selected/guard pins differ from actual run')
    for r in [*S.values(),*G.values()]:
        if type(r['version']) is not int or r['version']<1 or not all(isinstance(r[k],str) and re.fullmatch('[a-f0-9]{64}',r[k]) for k in ('fp','sha256')):raise ValueError('invalid exact receipt pin')
    return S,G

def exact_file_evidence(files,p):
    f=files[p]
    if type(f) is not dict or set(f)!={'sha256','bytes'} or type(f['bytes']) is not int or f['bytes']<=0 or not isinstance(f['sha256'],str) or not re.fullmatch('[a-f0-9]{64}',f['sha256']):raise ValueError('invalid receipt file evidence')
    return f

def preview_media_matches(st,w,files,inputs=None,guards=None):
    try:
        from motion import preview_execution as PX
        mode=RUN.coordinator_mode(st)
        if mode not in PX.MODES or RUN.coordinator_execution(mode)!='in-process-preview-media' or len(st['makes'])!=1:return False
        o=st['makes'][0];PX.declaration(mode,o);f=exact_file_evidence(files,o['path'])
        S,G=exact_receipt_inputs(st,w,inputs,guards)
        common={'format','mode','output','selected','guards','provider_authorized','production_release'}
        if not RB.same(w['output'],dict(o,**f)) or w['mode']!=mode or w['production_release'] is not False or w['provider_authorized'] is not False:return False
        by={r['kind']:r for r in S.values() if r['kind']!='code'}
        if len(by)!=2 or len([r for r in S.values() if r['kind']!='code'])!=2:return False
        if mode!=PX.MODE:
            return set(w)==common|{'source_sha256'} and set(by)=={PX.T.KIND,PX.MODE} and w['format']==PX.READ_RULE and w['source_sha256']==f['sha256'] and set(files)=={o['path']}
        if set(w)!=common|{'execution_receipt','sidecar_directory'} or set(by)!={PX.T.KIND,PX.T.BACKEND}:return False
        d=w['execution_receipt'];directory=(Path(o['path']).parent/'readback').as_posix()
        if set(d)!={'format','execution_id','media_authorization','plan','backend','owner_decision_sha256','isolation_scope_sha256','supervision','child_receipt_sha256','outputs','measurement_meta','authority','production_release'}:return False
        if w['format']!=PX.RULES or d['format']!=PX.RULES or d['execution_id']!=o['id'] or w['sidecar_directory']!=directory or d['authority']!='ACTUAL_ISOLATED_BLENDER_GEOMETRY_AND_RGBA_ONLY' or d['production_release'] is not False:return False
        if not RB.same(d['plan'],by[PX.T.KIND]) or not RB.same(d['backend'],by[PX.T.BACKEND]):return False
        raw=PX.BP.canon(d)
        if hashlib.sha256(raw).hexdigest()!=f['sha256'] or len(raw)!=f['bytes']:return False
        sup=d['supervision']
        if type(sup['exit_code']) is not int or sup['exit_code']!=0 or sup['reaped'] is not True:return False
        expect={o['path'],directory+'/child-receipt.json'}
        if exact_file_evidence(files,directory+'/child-receipt.json')['sha256']!=d['child_receipt_sha256']:return False
        rows=d['outputs'];metas=d['measurement_meta'];seen=set();seen_ids=set();ns=[]
        if not isinstance(rows,list) or not rows or not isinstance(metas,list) or len(metas)!=len(rows):return False
        for row,meta in zip(rows,metas):
            n=row['n']
            if set(row)!={'n','i','shot','geometry_sha256','readbacks'} or type(n) is not int or n<0 or n in seen or type(row['i']) is not int or row['i']<0 or row['i']!=n*(240//o['fps']) or not isinstance(row['shot'],str) or not row['shot'] or not PX.C.hx(row['geometry_sha256']):return False
            if set(row['readbacks'])!=set(PX.C.KINDS) or set(meta)!={'n','roles'} or meta['n']!=n or set(meta['roles'])!=set(PX.C.KINDS):return False
            seen.add(n);ns.append(n)
            for k,x in row['readbacks'].items():
                if set(x)!={'id','kind','sha256'} or x['kind']!=k or not isinstance(x['id'],str) or not x['id'] or x['id'] in seen_ids or not PX.C.hx(x['sha256']):return False
                seen_ids.add(x['id']);pp=directory+'/'+PX.C.file_name(n,k);expect.add(pp)
                if exact_file_evidence(files,pp)['sha256']!=x['sha256'] or meta['roles'][k]['sha256']!=x['sha256']:return False
        return ns==sorted(ns) and set(files)==expect
    except (KeyError,TypeError,ValueError,AttributeError,IndexError):return False

def preview_visual_matches(st,w,files):
    try:
        from motion import preview_visual as PV
        mode=st['run'][2];o=st['makes'][0];PV.declaration(mode,o);f=files[o['path']]
        if mode not in PV.MODES or w['mode']!=mode or w['output']!=dict(o,sha256=f['sha256']) or w['production_release'] is not False or set(files)!={o['path']}:return False
        return mode!=PV.OBS or PV.hx(w.get('observer_receipt_sha256')) and PV.hx(w.get('supervision_sha256'))
    except (KeyError,TypeError,ValueError,AttributeError):return False

def visual_finish_matches(st,w,files,inputs=None,guards=None):
    try:
        from film import visual_video as VV,mux_coordinator as MC,scene_global_visual_master as GVM
        from render import observed_render as OR,native_render_acquisition as NRA,ordinary_auxiliary as OA
        mode=RUN.coordinator_mode(st)
        if mode not in (VV.MODE,OR.MODE,GVM.CLIP,*NRA.MODES,*OA.MODES) or RUN.coordinator_execution(mode)!='in-process-visual-finish' or len(st['makes'])!=1:return False
        o=st['makes'][0];f=exact_file_evidence(files,o['path']);S,G=exact_receipt_inputs(st,w,inputs,guards)
        common={'format','mode','release','provider_authorized','selected','guards','output'}
        records={i:(None,r) for i,r in S.items()};ids=[i for i,r in S.items() if r['kind']!='code']
        if mode in OA.MODES:
            OA.declaration(mode,o);OA.role_set([S[i]['kind'] for i in ids],mode);rv=OA.RECIPE_RULE if mode==OA.RECIPE else OA.PAINT_RULE
        elif mode in NRA.MODES:
            NRA.declaration(mode,o);roles=NRA.roles(records,ids,mode);rv=NRA.ACQ_RULE if mode==NRA.ACQ else NRA.FRAME_RULE
            if mode==NRA.FRAME and len(roles.get(NRA.NA.PLATE,[]))!=1:return False
        elif mode==OR.MODE:
            OR.declaration(o);roles=OR.group(records,ids);rv=OR.RULES
            if not roles.get(OR.NA.PLATE):return False
        else:
            if mode==GVM.CLIP:
                if o!=GVM.declaration(mode,o['id'],o['fps']) or not GVM.roles(mode,[S[i]['kind'] for i in ids]) or any(x['kind']!='code' for x in G.values()) or 'src:'+GVM.WORKER not in G:return False
            else:VV.declaration(o);VV.roles(records,ids)
            rv=MC.RULES
            if w.get('authority')!='STAGED_CANDIDATE_ONLY_EXISTING_RUNNER_MUST_REGISTER_AND_GATE':return False
            common|={'authority'}
        return set(w)==common and w['format']==rv and w['mode']==mode and w['release'] is False and w['provider_authorized'] is False and RB.same(w['output'],dict(o,**f)) and set(files)=={o['path']}
    except (KeyError,TypeError,ValueError,AttributeError,IndexError):return False

def precipitation_matches(st,w,files,inputs,guards):
    try:
        from world import precipitation_coordinator as PP
        from studio import role_output as RO
        mode=st['run'][2];o=st['makes'][0]
        if not st.get('diagnostic') or mode not in PP.MODES or not RO.matches(o,PP.declaration(mode,o['id'])):return False
        if set(w)!={'format','mode','output','selected','guards','must_register_draft','production_eligible','authority'} or w['format']!='precipitation-coordinator-1' or w['mode']!=mode or w['authority']!='NATIVE_WEATHER_METADATA_ONLY' or w['must_register_draft'] is not True or w['production_eligible'] is not False:return False
        if w['output']!=dict(o,sha256=files[o['path']]['sha256']) or set(files)!={o['path']}:return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        return [q['id'] for q in w['selected']]==st['inputs'] and PP.roles(mode,[q['kind'] for q in w['selected']]) and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind'] in ('code','report') for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def supplied_frame_proof_matches(st,w,files,inputs,guards):
    try:
        from world import supplied_background_frame_proof as SFP
        o=st['makes'][0]
        if st.get('diagnostic') or st.get('run')!=['{py}',SFP.WORKER,SFP.KIND] or o!=SFP.declaration(o['id']):return False
        if set(w)!={'format','mode','output','selected','guards','authority','production_release'} or w['format']!=SFP.RULES or w['mode']!=SFP.KIND or w['authority']!='EXACT_CURRENT_INDEPENDENT_SUPPLIED_SOURCE_ORDERED_FRAME_PROOF_ONLY' or w['production_release'] is not False:return False
        if set(files)!={o['path']} or w['output']!=dict(o,sha256=files[o['path']]['sha256']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid receipt roster')
            return {q['id']:q for q in rows}
        return bool(SFP.roles([q['kind'] for q in w['selected']])) and [q['id'] for q in w['selected']]==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def supplied_projection_matches(st,w,files,inputs,guards):
    try:
        from world import supplied_background_projection as SBP
        mode=st['run'][2];o=st['makes'][0]
        if st.get('diagnostic') or st.get('run')!=['{py}',SBP.WORKER,mode] or mode not in (*SBP.MODES,SBP.PLATE) or o!=(SBP.plate_declaration(o['id'],o['job'],o['use']) if mode==SBP.PLATE else SBP.declaration(mode,o['id'],o.get('job'),o.get('use'))):return False
        authorities={SBP.REQUEST:'CONDITIONAL_SOURCE_PROJECTION_WORK_ONLY',SBP.CANDIDATE:'CONDITIONAL_DETERMINISTIC_SOURCE_MAPPING_ONLY',SBP.OBS:'INDEPENDENT_PROJECTED_TARGET_SOURCE_OBSERVATION_ONLY',SBP.PLATE:'EXACT_INDEPENDENT_PROJECTED_TARGET_SOURCE_BYTES_ONLY'}
        if set(w)!={'format','mode','output','selected','guards','authority','ordered_renderer_layer_verified','production_release'} or w['format']!=SBP.RULES or w['mode']!=mode or w['authority']!=authorities[mode] or w['ordered_renderer_layer_verified'] is not False or w['production_release'] is not False:return False
        if set(files)!={o['path']} or w['output']!=dict(o,sha256=files[o['path']]['sha256']):return False
        if mode==SBP.PLATE and w['output']['sha256']!=w['selected'][1]['sha256']:return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid receipt roster')
            return {q['id']:q for q in rows}
        return [q['kind'] for q in w['selected']]==(SBP.PLATE_ROLES if mode==SBP.PLATE else SBP.ROLES[mode]) and [q['id'] for q in w['selected']]==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def supplied_background_plate_matches(st,w,files,inputs,guards):
    try:
        from world import supplied_background_adoption as SBA
        o=st['makes'][0]
        if st.get('diagnostic') or st.get('run')!=['{py}',SBA.WORKER,SBA.PLATE] or o!=SBA.plate_declaration(o['id'],o['job'],o['use']):return False
        if set(w)!={'format','mode','output','selected','guards','source','adoption','authority','all_rate_coverage_verified','production_release'} or w['format']!=SBA.PLATE_RULES or w['mode']!=SBA.PLATE or w['authority']!='EXACT_SUPPLIED_SAME_VIEW_ORIGINAL_BYTES_ONLY' or w['all_rate_coverage_verified'] is not False or w['production_release'] is not False:return False
        if set(files)!={o['path']} or w['output']!=dict(o,sha256=files[o['path']]['sha256']) or w['source']['sha256']!=w['output']['sha256']:return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        return [q['kind'] for q in w['selected']]==SBA.PLATE_ROLES and [q['id'] for q in w['selected']]==st['inputs'] and w['source']==w['selected'][3] and w['adoption']==w['selected'][0] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def scene_runtime_acoustic_work_matches(st,w,files,inputs,guards):
    """Private runtime sound metadata receipt, never PCM output.
    The gate independently checks original bytes and signed reviewer under
    exact current media scope; this only checks lineage/output identity."""
    try:
        from finish import scene_runtime_acoustic_work as N
        o=st['makes'][0]
        if st.get('diagnostic') is not True or st.get('run')!=['{py}',N.WORKER,N.MODE] or o!=N.declaration(o['id']):return False
        if set(files)!={o['path']} or w!=N.receipt(o,files[o['path']]['sha256'],w['selected'],w['guards']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid receipt roster')
            return {q['id']:q for q in rows}
        return [q['id'] for q in w['selected'] if q['kind']!='code']==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards)
    except (KeyError,TypeError,ValueError,AttributeError):return False



def scene_runtime_sound_roster_matches(st,w,files,inputs,guards):
    """Private runtime sound metadata receipt, never PCM output.
    The gate independently checks original bytes and signed reviewer under
    exact current media scope; this only checks lineage/output identity."""
    try:
        from finish import scene_runtime_sound_roster as N
        o=st['makes'][0]
        if st.get('diagnostic') is not True or st.get('run')!=['{py}',N.WORKER,N.MODE] or o!=N.declaration(o['id']):return False
        if set(files)!={o['path']} or w!=N.receipt(o,files[o['path']]['sha256'],w['selected'],w['guards']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid receipt roster')
            return {q['id']:q for q in rows}
        return [q['id'] for q in w['selected'] if q['kind']!='code']==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards)
    except (KeyError,TypeError,ValueError,AttributeError):return False


def scene_runtime_sound_matches(st,w,files,inputs,guards):
    """Private runtime sound metadata receipt, never PCM output.
    The gate independently checks original bytes and signed reviewer under
    exact current media scope; this only checks lineage/output identity."""
    try:
        from finish import scene_runtime_sound as N
        o=st['makes'][0]
        if st.get('diagnostic') is not True or st.get('run')!=['{py}',N.WORKER,N.MODE] or o!=N.declaration(o['id']):return False
        if set(files)!={o['path']} or w!=N.receipt(o,files[o['path']]['sha256'],w['selected'],w['guards']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid receipt roster')
            return {q['id']:q for q in rows}
        return [q['id'] for q in w['selected'] if q['kind']!='code']==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards)
    except (KeyError,TypeError,ValueError,AttributeError):return False

def scene_local_narration_matches(st,w,files,inputs,guards):
    """Private local narrator timing metadata receipt, never PCM output.
    The gate independently checks original bytes and signed reviewer under
    exact current media scope; this only checks lineage/output identity."""
    try:
        from narration import scene_local_timing as N
        o=st['makes'][0]
        if st.get('diagnostic') is not True or st.get('run')!=['{py}',N.WORKER,N.MODE] or o!=N.declaration(o['id']):return False
        if set(files)!={o['path']} or w!=N.receipt(o,files[o['path']]['sha256'],w['selected'],w['guards']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid receipt roster')
            return {q['id']:q for q in rows}
        return [q['id'] for q in w['selected'] if q['kind']!='code']==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards)
    except (KeyError,TypeError,ValueError,AttributeError):return False

def scene_narration_review_matches(st,w,files,inputs,guards):
    """Private original-audio review metadata receipt, never PCM output.
    The gate independently checks original bytes and signed reviewer under
    exact current media scope; this only checks lineage/output identity."""
    try:
        from narration import scene_narration_review as N
        o=st['makes'][0]
        if st.get('diagnostic') is not True or st.get('run')!=['{py}',N.WORKER,N.MODE] or o!=N.declaration(o['id']):return False
        if set(files)!={o['path']} or w!=N.receipt(o,files[o['path']]['sha256'],w['selected'],w['guards']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid receipt roster')
            return {q['id']:q for q in rows}
        return [q['id'] for q in w['selected'] if q['kind']!='code']==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards)
    except (KeyError,TypeError,ValueError,AttributeError):return False

def mouth_source_work_matches(st,w,files,inputs,guards):
    """Exact signed private speech metadata, not observed rendered output."""
    try:
        from finish import mouth_source_requirements as A
        o=st['makes'][0];A.declaration(o)
        if st.get('diagnostic') or st.get('run')!=['{py}',A.WORKER,A.KIND]:return False
        if set(w)!={'format','mode','output','selected','guards','provider_authorized','release'} or w['format']!=A.RULES or w['mode']!=A.KIND or w['provider_authorized'] is not False or w['release'] is not False:return False
        if set(files)!={o['path']} or w['output']!=dict(o,**files[o['path']]):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        s=roster(w['selected']);g=roster(w['guards']);d=[q for q in s.values() if q['kind']!='code']
        return len(d)==3 and {q['kind'] for q in d}=={'plan-2','audio-intent','narration'} and {q['id'] for q in d}==set(st['inputs']) and s==roster(inputs) and g==roster(guards) and not set(s)&set(g)
    except (KeyError,TypeError,ValueError,AttributeError):return False

def performance_reference_matches(st,w,files,inputs,guards):
    """Exact signed private supplemental reference receipt, never art approval."""
    try:
        from assets import performance_reference_assets as A
        o=st['makes'][0];mode=st['run'][2]
        if st.get('diagnostic') or st.get('run')!=['{py}',A.WORKER,mode] or mode not in A.MODES or o!=A.declaration(mode,o['id'],o.get('job')):return False
        if set(w)!={'format','mode','output','selected','guards','provider_authorized','production_release'} or w['format']!=A.RULES or w['mode']!=mode or w['provider_authorized'] is not False or w['production_release'] is not False:return False
        if set(files)!={o['path']} or w['output']!=dict(o,sha256=files[o['path']]['sha256']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        out=[q for q in w['selected'] if q['kind']!='code'];g=[q for q in w['guards'] if q['kind']!='code']
        return A.roles(mode,(q['kind'] for q in out)) and [q['id'] for q in out]==st['inputs'] and set(q['id'] for q in g)==set(st.get('guard_inputs',[])) and (not g or mode==A.JOBS and all(q['kind']==A.DD.JOB_KIND for q in g)) and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and not set(roster(w['selected']))&set(roster(w['guards']))
    except (KeyError,TypeError,ValueError,AttributeError):return False

def scene_actor_global_work_matches(st,w,files,inputs,guards):
    """Exact private global actor work receipt; no approval or media."""
    try:
        from assets import scene_actor_global_work as A
        o=st['makes'][0]
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('run')!=['{py}',A.WORKER,A.MODE] or o!=A.declaration(o['id']):return False
        if set(w)!={'format','mode','diagnostic','output','selected','guards','provider_authorized','production_release'} or w['diagnostic'] is not True or w['format']!=A.RULES or w['mode']!=A.MODE or w['provider_authorized'] is not False or w['production_release'] is not False:return False
        if set(files)!={o['path']} or w['output']!=dict(o,sha256=files[o['path']]['sha256']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        return A.roles(q['kind'] for q in w['selected'] if q['kind']!='code') and [q['id'] for q in w['selected'] if q['kind']!='code']==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards']) and not set(roster(w['selected']))&set(roster(w['guards']))
    except (KeyError,TypeError,ValueError,AttributeError):return False

def scene_actor_view_work_matches(st,w,files,inputs,guards):
    """Exact private actor view work receipt; no approval or media."""
    try:
        from assets import scene_actor_view_work as A
        o=st['makes'][0]
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('run')!=['{py}',A.WORKER,A.MODE] or o!=A.declaration(o['id']):return False
        if set(w)!={'format','mode','diagnostic','output','selected','guards','provider_authorized','production_release'} or w['diagnostic'] is not True or w['format']!=A.RULES or w['mode']!=A.MODE or w['provider_authorized'] is not False or w['production_release'] is not False:return False
        if set(files)!={o['path']} or w['output']!=dict(o,sha256=files[o['path']]['sha256']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        return A.roles(q['kind'] for q in w['selected'] if q['kind']!='code') and [q['id'] for q in w['selected'] if q['kind']!='code']==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards']) and not set(roster(w['selected']))&set(roster(w['guards']))
    except (KeyError,TypeError,ValueError,AttributeError):return False

def scene_department_join_matches(st,w,files,inputs,guards):
    """Exact private source performance work receipt; no approval or media."""
    try:
        from studio import scene_department_join as A
        o=st['makes'][0]
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('run')!=['{py}',A.WORKER,A.MODE] or o!=A.declaration(o['id']):return False
        if set(w)!={'format','mode','diagnostic','output','selected','guards','production_release'} or w['diagnostic'] is not True or w['format']!=A.RULES or w['mode']!=A.MODE or w['production_release'] is not False:return False
        if set(files)!={o['path']} or w['output']!=dict(o,sha256=files[o['path']]['sha256']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        return A.roles(q['kind'] for q in w['selected'] if q['kind']!='code') and [q['id'] for q in w['selected'] if q['kind']!='code']==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards']) and not set(roster(w['selected']))&set(roster(w['guards']))
    except (KeyError,TypeError,ValueError,AttributeError):return False

def scene_actor_drawing_work_matches(st,w,files,inputs,guards):
    """Exact private source performance work receipt; no approval or media."""
    try:
        from assets import scene_actor_drawing_work as A
        o=st['makes'][0]
        if st.get('diagnostic') is not True or st.get('guard_inputs') or st.get('run')!=['{py}',A.WORKER,A.MODE] or o!=A.declaration(o['id']):return False
        if set(w)!={'format','mode','diagnostic','output','selected','guards','provider_authorized','production_release'} or w['diagnostic'] is not True or w['format']!=A.RULES or w['mode']!=A.MODE or w['provider_authorized'] is not False or w['production_release'] is not False:return False
        if set(files)!={o['path']} or w['output']!=dict(o,sha256=files[o['path']]['sha256']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        return A.roles(q['kind'] for q in w['selected'] if q['kind']!='code') and [q['id'] for q in w['selected'] if q['kind']!='code']==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards']) and not set(roster(w['selected']))&set(roster(w['guards']))
    except (KeyError,TypeError,ValueError,AttributeError):return False

def scene_performance_work_matches(st,w,files,inputs,guards):
    """Exact private source performance work receipt; no approval or media."""
    try:
        from assets import scene_performance_work as A
        o=st['makes'][0]
        if st.get('diagnostic') or st.get('run')!=['{py}',A.WORKER,A.MODE] or o!=A.declaration(o['id']):return False
        if set(w)!={'format','mode','output','selected','guards','provider_authorized','production_release'} or w['format']!=A.RULES or w['mode']!=A.MODE or w['provider_authorized'] is not False or w['production_release'] is not False:return False
        if set(files)!={o['path']} or w['output']!=dict(o,sha256=files[o['path']]['sha256']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        return A.roles(q['kind'] for q in w['selected'] if q['kind']!='code') and [q['id'] for q in w['selected'] if q['kind']!='code']==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def scene_actor_intrinsic_matches(st,w,files,inputs,guards):
    """Exact private actor metadata receipt only; actual gate independently replays."""
    try:
        from assets import scene_actor_intrinsic as A
        o=st['makes'][0]
        if st.get('diagnostic') or st.get('run')!=['{py}',A.WORKER,A.MODE] or o!=A.declaration(o['id']):return False
        if set(w)!={'format','mode','output','selected','guards','authority','production_release'} or w['format']!=A.RULES or w['mode']!=A.MODE or w['authority']!='APPROVED_CURRENT_SOURCE_ACTOR_INTRINSIC_IDENTITY_AND_RIG_ONLY_NO_PLACEMENT_OR_PHYSICAL_STATE' or w['production_release'] is not False:return False
        if set(files)!={o['path']} or w['output']!=dict(o,sha256=files[o['path']]['sha256']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        return A.roles(q['kind'] for q in w['selected'] if q['kind']!='code') and [q['id'] for q in w['selected'] if q['kind']!='code']==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def supplied_background_media_matches(st,w,files,inputs,guards):
    """Receipt structure only; actual media gate remains independently required."""
    try:
        from world import supplied_background_adoption as SBA
        mode=st['run'][2];o=st['makes'][0]
        if st.get('diagnostic') or st.get('run')!=['{py}',SBA.WORKER,mode] or mode not in SBA.MEDIA_MODES or o!=SBA.declaration(mode,o['id']):return False
        if set(w)!={'format','mode','output','selected','guards','authority','production_release','actual_source_pixels_verified','plate_emitted','all_rate_coverage_verified'} or w['format']!=(SBA.OBS_RULES if mode==SBA.OBS else SBA.ADOPT_RULES) or w['mode']!=mode:return False
        if w['authority']!=('EXACT_SUPPLIED_SOURCE_OBSERVATION_ONLY' if mode==SBA.OBS else 'EXACT_SUPPLIED_SOURCE_ADOPTION_ONLY') or w['production_release'] is not False or w['actual_source_pixels_verified'] is not True or w['plate_emitted'] is not False or w['all_rate_coverage_verified'] is not False:return False
        if set(files)!={o['path']} or w['output']!=dict(o,sha256=files[o['path']]['sha256']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        return SBA.media_roles(mode,[q['kind'] for q in w['selected']]) and [q['id'] for q in w['selected']]==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def supplied_background_request_matches(st,w,files,inputs,guards):
    """Metadata-only original supplied source request, no pixel proof."""
    try:
        from world import supplied_background_adoption as SBA
        o=st['makes'][0]
        if st.get('diagnostic') or st.get('run')!=['{py}',SBA.WORKER,SBA.REQUEST] or o!=SBA.declaration(SBA.REQUEST,o['id'],o['job']):return False
        if set(w)!={'format','mode','output','selected','guards','authority','actual_pixels_verified','production_release'} or w['format']!=SBA.RULES or w['mode']!=SBA.REQUEST or w['actual_pixels_verified'] is not False or w['production_release'] is not False or w['authority']!='SUPPLIED_SOURCE_METADATA_REQUEST_ONLY':return False
        if set(files)!={o['path']} or w['output']!=dict(o,sha256=files[o['path']]['sha256']):return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        return [q['id'] for q in w['selected']]==st['inputs'] and [q['kind'] for q in w['selected']]==[SBA.SOURCE,SBA.J.KIND] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def optical_metric_request_matches(st,w,files,inputs,guards):
    """Exact non-media work-order receipt; not an observer/metric proof."""
    try:
        from render import optical_metric_request as MR
        o=st['makes'][0];MR.check(o)
        if st.get('diagnostic') or st.get('run')!=['{py}',MR.WORKER,MR.KIND] or set(w)!={'format','mode','output','selected','guards','source_grant','production_release'} or w['format']!=MR.RULES or w['mode']!=MR.KIND or w['production_release'] is not False:return False
        if w['output']!=dict(o,sha256=files[o['path']]['sha256']) or set(files)!={o['path']}:return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        g=w['source_grant']
        if set(g)!={'event','scope_sha256','origin'} or not all(isinstance(g[k],str) and g[k] for k in g) or not re.fullmatch('[a-f0-9]{64}',g['scope_sha256']):return False
        MR.source_roles([q['kind'] for q in w['selected']])
        return [q['id'] for q in w['selected']]==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def optical_frame_request_matches(st,w,files,inputs,guards):
    """Exact non-media work-order receipt; not an observer/pixel proof."""
    try:
        from render import optical_frame_attestation_request as FR
        o=st['makes'][0];FR.check(o)
        if st.get('diagnostic') or st.get('run')!=['{py}',FR.WORKER,FR.KIND] or set(w)!={'format','mode','output','selected','guards','source_grant','production_release'} or w['format']!=FR.RULES or w['mode']!=FR.KIND or w['production_release'] is not False:return False
        if w['output']!=dict(o,sha256=files[o['path']]['sha256']) or set(files)!={o['path']}:return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        g=w['source_grant']
        if set(g)!={'event','scope_sha256','origin'} or not all(isinstance(g[k],str) and g[k] for k in g) or not re.fullmatch('[a-f0-9]{64}',g['scope_sha256']):return False
        FR.source_roles([q['kind'] for q in w['selected']])
        return [q['id'] for q in w['selected']]==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def optical_camera_request_matches(st,w,files,inputs,guards):
    """Exact non-media work-order receipt; not an observer/calibration proof."""
    try:
        from render import optical_calibrated_camera_request as CR
        o=st['makes'][0];CR.check(o)
        if st.get('diagnostic') or st.get('run')!=['{py}',CR.WORKER,CR.KIND] or set(w)!={'format','mode','output','selected','guards','source_grant','production_release'} or w['format']!=CR.RULES or w['mode']!=CR.KIND or w['production_release'] is not False:return False
        if w['output']!=dict(o,sha256=files[o['path']]['sha256']) or set(files)!={o['path']}:return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        g=w['source_grant']
        if set(g)!={'event','scope_sha256','origin'} or not all(isinstance(g[k],str) and g[k] for k in g) or not re.fullmatch('[a-f0-9]{64}',g['scope_sha256']):return False
        CR.source_roles([q['kind'] for q in w['selected']])
        return [q['id'] for q in w['selected']]==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def optical_view_request_matches(st,w,files,inputs,guards):
    """Exact non-media work-order receipt; not an observer/posed view proof."""
    try:
        from render import optical_calibrated_view_request as VR
        o=st['makes'][0];VR.check(o)
        if st.get('diagnostic') or st.get('run')!=['{py}',VR.WORKER,VR.KIND] or set(w)!={'format','mode','output','selected','guards','source_grant','production_release'} or w['format']!=VR.RULES or w['mode']!=VR.KIND or w['production_release'] is not False:return False
        if w['output']!=dict(o,sha256=files[o['path']]['sha256']) or set(files)!={o['path']}:return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        g=w['source_grant']
        if set(g)!={'event','scope_sha256','origin'} or not all(isinstance(g[k],str) and g[k] for k in g) or not re.fullmatch('[a-f0-9]{64}',g['scope_sha256']):return False
        VR.source_roles([q['kind'] for q in w['selected']])
        return [q['id'] for q in w['selected']]==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def optical_reference_request_matches(st,w,files,inputs,guards):
    """Exact non-media work-order receipt; not an observer/reference proof."""
    try:
        from render import optical_calibrated_reference_request as RR
        o=st['makes'][0];RR.check(o)
        if st.get('diagnostic') or st.get('run')!=['{py}',RR.WORKER,RR.KIND] or set(w)!={'format','mode','output','selected','guards','source_grant','production_release'} or w['format']!=RR.RULES or w['mode']!=RR.KIND or w['production_release'] is not False:return False
        if w['output']!=dict(o,sha256=files[o['path']]['sha256']) or set(files)!={o['path']}:return False
        def roster(rows):
            if not isinstance(rows,list) or any(set(q)!={'id','kind','version','fp','sha256'} for q in rows) or len(set(q['id'] for q in rows))!=len(rows):raise ValueError('invalid exact receipt roster')
            return {q['id']:q for q in rows}
        g=w['source_grant']
        if set(g)!={'event','scope_sha256','origin'} or not all(isinstance(g[k],str) and g[k] for k in g) or not re.fullmatch('[a-f0-9]{64}',g['scope_sha256']):return False
        RR.source_roles([q['kind'] for q in w['selected']])
        return [q['id'] for q in w['selected']]==st['inputs'] and roster(w['selected'])==roster(inputs) and roster(w['guards'])==roster(guards) and all(q['kind']=='code' for q in w['guards'])
    except (KeyError,TypeError,ValueError,AttributeError):return False

def write_receipt(m,st,key,run,attempt,inputs,folder,command,started,guard_ids=(),execution='subprocess',worker_proof=None,implementation=None):
    """for studio/run.py, inside its transaction, after the inputs were compared and before the folder is published. -> the hash that goes on record"""
    if execution not in ('in-process-visual-finish','in-process-preview-visual','in-process-preview-media','subprocess','in-process-metadata','in-process-raster','in-process-render','in-process-mux','in-process-sound','in-process-design-return','in-process-component-materialization','in-process-design-view','in-process-depth-rank','in-process-environment-metadata',*RB.PRIVATE):raise ValueError('unknown execution receipt')
    A=m.d['artifacts']; o=dict(format='receipt-1',execution=execution,project=m.project,run=run,stage=st['id'],attempt=attempt,key=key,command=st['run'],ran=[str(x) for x in command],cwd=st.get('cwd','.'),python=sys.version.split()[0],makes=st['makes'],
        inputs=[{k:A[i][k] for k in('id','kind','version','fp','sha256')} for i in sorted(inputs)],files=files_in(folder),runner=OB.code_of(HERE/'run.py'),checks=checks_of(st),started=started,ended=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    if implementation is not None:
        if not IT.matches(m,implementation):raise ValueError('Implementation tables changed during execution.')
        o['implementation']=implementation
    if worker_proof is not None:o['worker_proof']=worker_proof
    mode=RUN.coordinator_mode(st);exact=RB.owns(mode)
    if guard_ids:o['guards']=[{k:A[i][k] for k in ('id','kind','version','fp','sha256')} for i in sorted(guard_ids)]
    if RUN.coordinator_execution(mode) in ('in-process-preview-media','in-process-visual-finish','in-process-sound','in-process-design-return','in-process-depth-rank') and (execution!=RUN.coordinator_execution(mode) or o['ran']!=['in-process',st['run'][1],mode]):raise ValueError('exact private preview/visual worker execution mismatch')
    if execution=='in-process-visual-finish' and not exact and not visual_finish_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[])):raise ValueError('exact visual finish receipt missing or wrong')
    if execution=='in-process-preview-visual' and not preview_visual_matches(st,worker_proof,o['files']):raise ValueError('exact independent preview visual receipt missing or wrong')
    if execution=='in-process-preview-media' and not preview_media_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[])):raise ValueError('exact private preview media receipt missing or wrong')
    if execution=='in-process-raster' and (not isinstance(worker_proof,dict) or not isinstance(worker_proof.get('recipe_hash'),str) or not re.fullmatch('[a-f0-9]{64}',worker_proof['recipe_hash'])):raise ValueError('exact native raster recipe receipt missing')
    if execution in ('in-process-render','in-process-mux') and (not isinstance(worker_proof,dict) or not isinstance(worker_proof.get('execution_receipt'),dict) or not isinstance(worker_proof.get('output'),dict)):raise ValueError('exact isolated media execution receipt missing')
    if execution=='in-process-mux' and RUN.coordinator_mode(st)=='optical-master' and not optical_master_matches(st,worker_proof,o['files']):raise ValueError('exact optical master execution receipt missing/wrong')
    if execution=='in-process-render' and RUN.coordinator_mode(st)=='production-optical-render-execution' and not optical_production_execution_matches(st,worker_proof,o['files']):raise ValueError('exact production optical execution receipt missing/wrong')
    if execution=='in-process-render' and RUN.coordinator_mode(st)=='optical-candidate' and not optical_candidate_matches(st,worker_proof,o['files']):raise ValueError('exact private optical execution receipt missing or wrong')
    if execution=='in-process-depth-rank' and not depth_rank_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[])):raise ValueError('exact private rank draft receipt missing or wrong')
    if execution=='in-process-environment-metadata' and not environment_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[])):raise ValueError('exact environment metadata receipt missing or wrong')
    if execution=='in-process-design-view' and not design_view_matches(st,worker_proof,o['files']):raise ValueError('exact materialized design view receipt missing or wrong')
    if execution=='in-process-component-materialization' and not component_materialization_matches(st,worker_proof,o['files']):raise ValueError('exact materialized component receipt missing or wrong')
    if execution=='in-process-design-return' and not design_return_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[])):raise ValueError('exact derived design-return receipt missing or wrong')
    if execution=='in-process-sound' and not sound_proof_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[])):raise ValueError('exact sound package receipt missing or wrong')
    if mode==RUN.PROVIDER_REQUEST_MODE:
        from studio import provider_request_stage as V
        if (execution!=RUN.coordinator_execution(mode) or o['ran']!=['in-process',st['run'][1],mode]
                or not V.receipt_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):
            raise ValueError('wrong provider request receipt')
    if mode==RUN.PROVIDER_POSITION_MODE:
        from studio import provider_position as V
        if (execution!=RUN.coordinator_execution(mode) or o['ran']!=['in-process',st['run'][1],mode]
                or not V.receipt_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):
            raise ValueError('wrong provider position receipt')
    if mode==RUN.PROVIDER_PREFLIGHT_MODE:
        from studio import provider_preflight_stage as V
        if (execution!=RUN.coordinator_execution(mode) or o['ran']!=['in-process',st['run'][1],mode]
                or not V.receipt_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):
            raise ValueError('wrong provider-preflight receipt')
    if mode==RUN.PROVIDER_READINESS_MODE:
        from studio import provider_readiness_stage as V
        if (execution!=RUN.coordinator_execution(mode) or o['ran']!=['in-process',st['run'][1],mode]
                or not V.receipt_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):
            raise ValueError('wrong provider-readiness-stage receipt')
    if mode==RUN.PROVIDER_ELIGIBILITY_MODE:
        from finish import art_execution as V
        if (execution!=RUN.coordinator_execution(mode) or o['ran']!=['in-process',st['run'][1],mode]
                or not V.receipt_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):
            raise ValueError('wrong provider-eligibility receipt')
    if mode==RUN.PROVIDER_START_MODE:
        from studio import art_executor_runtime as V
        if (execution!=RUN.coordinator_execution(mode) or o['ran']!=['in-process',st['run'][1],mode]
                or not V.receipt_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):
            raise ValueError('wrong provider-start receipt')
    if mode==RUN.PROVIDER_TERMINAL_MODE:
        from studio import provider_terminal_stage as V
        if (execution!=RUN.coordinator_execution(mode) or o['ran']!=['in-process',st['run'][1],mode]
                or not V.receipt_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):
            raise ValueError('wrong provider-terminal-stage receipt')
    if mode==RUN.PROVIDER_SETTLEMENT_MODE:
        from studio import provider_settlement_stage as V
        if (execution!=RUN.coordinator_execution(mode) or o['ran']!=['in-process',st['run'][1],mode]
                or not V.receipt_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):
            raise ValueError('wrong provider-settlement-stage receipt')
    if mode==RUN.PROVIDER_ATTEST_MODE:
        from studio import provider_attestation as V
        if (execution!=RUN.coordinator_execution(mode) or o['ran']!=['in-process',st['run'][1],mode]
                or not V.receipt_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):
            raise ValueError('wrong provider attestation receipt')
    if mode==RUN.PROVIDER_TOOL_MODE:
        from studio import provider_tool_validation as V
        if (execution!=RUN.coordinator_execution(mode) or o['ran']!=['in-process',st['run'][1],mode]
                or not V.receipt_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):
            raise ValueError('wrong provider tool validation receipt')
    if execution=='in-process-metadata' and not RB.floor(st,worker_proof,o['files'],o['inputs'],o.get('guards',[])):raise ValueError('metadata receipt does not speak of this run')
    if exact and (execution!=RUN.coordinator_execution(RUN.coordinator_mode(st)) or not RB.matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact worker receipt missing or wrong')
    mode=RUN.coordinator_mode(st)
    if mode in RUN.GLOBAL_MUX_MODES:
        from film import scene_global_mux as GMUX
        if execution!=GMUX.EXECUTION or o['ran']!=['in-process',st['run'][1],mode] or not GMUX.receipt_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]),A):raise ValueError('exact whole-source AV coordinator receipt missing or wrong')
    if RTREC.owns(mode) and (execution!=RTREC.EXECUTION or o['ran']!=['in-process',st['run'][1],mode] or not RTREC.matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]),A)):raise ValueError('exact private scene-runtime metadata receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.SUPPLIED_FRAME_PROOF and (execution!='in-process-metadata' or not supplied_frame_proof_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact supplied frame proof receipt missing or wrong')
    if RUN.coordinator_mode(st) in (RUN.SUPPLIED_PROJECTION_REQUEST,RUN.SUPPLIED_PROJECTION_PLATE)+RUN.SUPPLIED_PROJECTION_MEDIA and (execution!='in-process-metadata' or not supplied_projection_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact supplied projection receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.SUPPLIED_BACKGROUND_PLATE_MODE and (execution!='in-process-metadata' or not supplied_background_plate_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact supplied plate materialization receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.SCENE_RUNTIME_ACOUSTIC_WORK_MODE and (execution!='in-process-metadata' or not scene_runtime_acoustic_work_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact private runtime acoustic work timing receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.SCENE_RUNTIME_SOUND_ROSTER_MODE and (execution!='in-process-metadata' or not scene_runtime_sound_roster_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact private runtime sound roster timing receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.SCENE_RUNTIME_SOUND_MODE and (execution!='in-process-metadata' or not scene_runtime_sound_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact private runtime sound timing receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.SCENE_LOCAL_NARRATION_MODE and (execution!='in-process-metadata' or not scene_local_narration_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact private local narrator timing receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.SCENE_NARRATION_REVIEW_MODE and (execution!='in-process-metadata' or not scene_narration_review_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact private reviewed narrator metadata receipt missing or wrong')
    if RUN.coordinator_mode(st)=='mouth-source-requirements' and (execution!='in-process-metadata' or not mouth_source_work_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact mouth source metadata receipt missing or wrong')
    if RUN.coordinator_mode(st) in RUN.PERFORMANCE_REFERENCE_MODES and (execution!='in-process-metadata' or not performance_reference_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact supplemental performance reference receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.SCENE_GLOBAL_ACTOR_WORK_MODE and (execution!='in-process-metadata' or not scene_actor_global_work_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact private diagnostic source-global actor work receipt missing')
    if RUN.coordinator_mode(st)==RUN.SCENE_ACTOR_VIEW_WORK_MODE and (execution!='in-process-metadata' or not scene_actor_view_work_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact private diagnostic source-local actor view receipt missing')
    if RUN.coordinator_mode(st)==RUN.SCENE_DEPARTMENT_JOIN_MODE and (execution!='in-process-metadata' or not scene_department_join_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact private scene department join receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.SCENE_ACTOR_DRAWING_WORK_MODE and (execution!='in-process-metadata' or not scene_actor_drawing_work_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact private diagnostic source-local actor drawing receipt missing')
    if RUN.coordinator_mode(st)==RUN.SCENE_PERFORMANCE_WORK_MODE and (execution!='in-process-metadata' or not scene_performance_work_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact scene performance work receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.SCENE_ACTOR_INTRINSIC_MODE and (execution!='in-process-metadata' or not scene_actor_intrinsic_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact actor intrinsic metadata receipt missing or wrong')
    if RUN.coordinator_mode(st) in RUN.SUPPLIED_BACKGROUND_MEDIA_MODES and (execution!='in-process-metadata' or not supplied_background_media_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact supplied background actual observation/adoption receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.SUPPLIED_BACKGROUND_REQUEST_MODE and (execution!='in-process-metadata' or not supplied_background_request_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact supplied background metadata receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.OPTICAL_METRIC_REQUEST_MODE and (execution!='in-process-metadata' or not optical_metric_request_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact native metric metadata request receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.OPTICAL_FRAME_REQUEST_MODE and (execution!='in-process-metadata' or not optical_frame_request_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact native metric metadata request receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.OPTICAL_CAMERA_REQUEST_MODE and (execution!='in-process-metadata' or not optical_camera_request_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact native metric metadata request receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.OPTICAL_VIEW_REQUEST_MODE and (execution!='in-process-metadata' or not optical_view_request_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact native metric metadata request receipt missing or wrong')
    if RUN.coordinator_mode(st)==RUN.OPTICAL_REFERENCE_REQUEST_MODE and (execution!='in-process-metadata' or not optical_reference_request_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact native metric metadata request receipt missing or wrong')
    if RUN.coordinator_mode(st) in RUN.PRECIP_MODES and (execution!='in-process-metadata' or not precipitation_matches(st,worker_proof,o['files'],o['inputs'],o.get('guards',[]))):raise ValueError('exact diagnostic precipitation receipt/selected/guard scope missing or wrong')
    f=Path(folder)/RECEIPT; f.write_text(json.dumps(o,indent=1,sort_keys=True)); os.chmod(f,0o444); return sha(f)
NOTE=re.compile(r'^stage (.+?); (?:receipt ([0-9a-f]{64}); )?key ([0-9a-f]{16})$')
def broken(m,i,st,*,implementation=False):
    """-> ('none' | 'broken' | 'old' | '', why): the receipt of a product against the record, the stage that makes it, and the disk"""
    a=m.d['artifacts'][i]; g=Path(a['path']).parts; k=NOTE.match(a.get('note',''))
    if not k or not k[2]: return 'none','no receipt of a run is on record for it: its hashes show that it has not changed since, not what it was made from'
    if len(g)<4 or g[:2]!=('.store',st['id']) or k[1]!=st['id']: return 'broken','it is not in the folder of the stage that its receipt is for'
    D=m.root.joinpath(*g[:3]); f=D/RECEIPT
    if not f.is_file() or sha(f)!=k[2]: return 'broken','its receipt is gone or is not the one on record'
    try: r=json.loads(f.read_text()); have=[tuple(p[x] for x in('id','version','fp','sha256')) for p in r['inputs']]; guard_have=[tuple(p[x] for x in ('id','version','fp','sha256')) for p in r.get('guards',[])]
    except (ValueError,KeyError,TypeError): return 'broken','its receipt cannot be read'
    if implementation or 'implementation' in r:
        try:
            if not IT.matches(m,r.get('implementation')):
                return 'broken','missing, stale or substituted implementation tables'
        except (KeyError,ValueError,OSError,TypeError):
            return 'broken','unavailable implementation tables'
    if g[2]!=f"{r.get('key')}-{r.get('run')}-{r.get('attempt')}" or r.get('stage')!=st['id'] or r.get('key')!=k[3] or r.get('project')!=m.project: return 'broken','its receipt is of another run, stage or project'
    if sorted(have)!=sorted(tuple(p[x] for x in('id','version','fp','sha256')) for p in a['parents']): return 'broken','its receipt names other inputs than the record'
    if sorted(guard_have)!=sorted(tuple(p[x] for x in ('id','version','fp','sha256')) for p in a.get('guard_parents',[])):return 'broken','its receipt names different guard inputs than the record'
    if (r.get('command'),r.get('cwd'),r.get('makes'))!=(st['run'],st.get('cwd','.'),st['makes']): return 'broken','its receipt is of another command than the project now gives'
    # The fixed metadata worker ran in the current coordinator, not a shell or subprocess.
    mode=RUN.coordinator_mode(st);expected=RUN.coordinator_execution(mode)
    if r.get('execution','subprocess')!=expected:return 'broken','receipt execution mode differs from declared worker'
    if mode and r.get('ran')!=['in-process',st['run'][1],mode]:return 'broken','internal worker identity differs'
    if mode==RUN.PROVIDER_REQUEST_MODE:
        from studio import provider_request_stage as V
        if a.get('draft') or not V.receipt_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[])):
            return 'broken','wrong provider request receipt'
    if mode==RUN.PROVIDER_POSITION_MODE:
        from studio import provider_position as V
        if a.get('draft') or not V.receipt_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[])):
            return 'broken','wrong provider position receipt'
    if mode==RUN.PROVIDER_PREFLIGHT_MODE:
        from studio import provider_preflight_stage as V
        if a.get('draft') or not V.receipt_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[])):
            return 'broken','wrong provider-preflight receipt'
    if mode==RUN.PROVIDER_READINESS_MODE:
        from studio import provider_readiness_stage as V
        if a.get('draft') or not V.receipt_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[])):
            return 'broken','wrong provider-readiness-stage receipt'
    if mode==RUN.PROVIDER_ELIGIBILITY_MODE:
        from finish import art_execution as V
        if a.get('draft') or not V.receipt_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[])):
            return 'broken','wrong provider-eligibility receipt'
    if mode==RUN.PROVIDER_START_MODE:
        from studio import art_executor_runtime as V
        if a.get('draft') or not V.receipt_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[])):
            return 'broken','wrong provider-start receipt'
    if mode==RUN.PROVIDER_TERMINAL_MODE:
        from studio import provider_terminal_stage as V
        if a.get('draft') or not V.receipt_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[])):
            return 'broken','wrong provider-terminal-stage receipt'
    if mode==RUN.PROVIDER_SETTLEMENT_MODE:
        from studio import provider_settlement_stage as V
        if a.get('draft') or not V.receipt_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[])):
            return 'broken','wrong provider-settlement-stage receipt'
    if mode==RUN.PROVIDER_ATTEST_MODE:
        from studio import provider_attestation as V
        if a.get('draft') or not V.receipt_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[])):
            return 'broken','wrong provider attestation receipt'
    if mode==RUN.PROVIDER_TOOL_MODE:
        from studio import provider_tool_validation as V
        if a.get('draft') or not V.receipt_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[])):
            return 'broken','wrong provider tool validation receipt'
    if mode in RUN.GLOBAL_MUX_MODES:
        from film import scene_global_mux as GMUX
        if expected!=GMUX.EXECUTION or not GMUX.receipt_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]),m.d['artifacts'],output_artifact=a):return 'broken','exact whole-source AV coordinator receipt missing or wrong'
    if RTREC.owns(mode) and (expected!=RTREC.EXECUTION or not RTREC.matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]),m.d['artifacts'],output_artifact=a)):return 'broken','exact private scene-runtime metadata receipt missing or wrong'
    if mode==RUN.SUPPLIED_FRAME_PROOF and (a.get('draft') or not supplied_frame_proof_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact supplied frame proof receipt missing or wrong'
    if mode in (RUN.SUPPLIED_PROJECTION_REQUEST,RUN.SUPPLIED_PROJECTION_PLATE)+RUN.SUPPLIED_PROJECTION_MEDIA and (a.get('draft') or not supplied_projection_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact supplied projection receipt missing or wrong'
    if mode==RUN.SUPPLIED_BACKGROUND_PLATE_MODE and (a.get('draft') or not supplied_background_plate_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact supplied plate materialization receipt missing or wrong'
    if mode==RUN.SCENE_RUNTIME_ACOUSTIC_WORK_MODE and (not a.get('draft') or not scene_runtime_acoustic_work_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact private diagnostic runtime acoustic work timing receipt missing or wrong'
    if mode==RUN.SCENE_RUNTIME_SOUND_ROSTER_MODE and (not a.get('draft') or not scene_runtime_sound_roster_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact private diagnostic runtime sound roster timing receipt missing or wrong'
    if mode==RUN.SCENE_RUNTIME_SOUND_MODE and (not a.get('draft') or not scene_runtime_sound_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact private diagnostic runtime sound timing receipt missing or wrong'
    if mode==RUN.SCENE_LOCAL_NARRATION_MODE and (not a.get('draft') or not scene_local_narration_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact private diagnostic local narrator timing receipt missing or wrong'
    if mode==RUN.SCENE_NARRATION_REVIEW_MODE and (not a.get('draft') or not scene_narration_review_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact private diagnostic reviewed narrator metadata receipt missing or wrong'
    if mode=='mouth-source-requirements' and (a.get('draft') or not mouth_source_work_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact mouth source metadata receipt missing or wrong'
    if mode in RUN.PERFORMANCE_REFERENCE_MODES and (a.get('draft') or not performance_reference_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact supplemental performance reference receipt missing or wrong'
    if mode==RUN.SCENE_GLOBAL_ACTOR_WORK_MODE and (not a.get('draft') or not scene_actor_global_work_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact private draft source-global actor work receipt missing'
    if mode==RUN.SCENE_ACTOR_VIEW_WORK_MODE and (not a.get('draft') or not scene_actor_view_work_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact private draft scene actor view receipt missing'
    if mode==RUN.SCENE_DEPARTMENT_JOIN_MODE and (not a.get('draft') or not scene_department_join_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact private scene department join receipt missing'
    if mode==RUN.SCENE_ACTOR_DRAWING_WORK_MODE and (not a.get('draft') or not scene_actor_drawing_work_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact private draft scene actor drawing receipt missing'
    if mode==RUN.SCENE_PERFORMANCE_WORK_MODE and (a.get('draft') or not scene_performance_work_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact scene performance work receipt missing or wrong'
    if mode==RUN.SCENE_ACTOR_INTRINSIC_MODE and (a.get('draft') or not scene_actor_intrinsic_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact actor intrinsic metadata receipt missing or wrong'
    if mode in RUN.SUPPLIED_BACKGROUND_MEDIA_MODES and (a.get('draft') or not supplied_background_media_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact supplied background actual observation/adoption receipt missing or wrong'
    if mode==RUN.SUPPLIED_BACKGROUND_REQUEST_MODE and (a.get('draft') or not supplied_background_request_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact supplied background metadata receipt missing or wrong'
    if mode==RUN.OPTICAL_METRIC_REQUEST_MODE and (a.get('draft') or not optical_metric_request_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact native metric metadata request receipt missing or wrong'
    if mode==RUN.OPTICAL_FRAME_REQUEST_MODE and (a.get('draft') or not optical_frame_request_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact native metric metadata request receipt missing or wrong'
    if mode==RUN.OPTICAL_CAMERA_REQUEST_MODE and (a.get('draft') or not optical_camera_request_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact native metric metadata request receipt missing or wrong'
    if mode==RUN.OPTICAL_VIEW_REQUEST_MODE and (a.get('draft') or not optical_view_request_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact native metric metadata request receipt missing or wrong'
    if mode==RUN.OPTICAL_REFERENCE_REQUEST_MODE and (a.get('draft') or not optical_reference_request_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact native metric metadata request receipt missing or wrong'
    if mode in RUN.PRECIP_MODES and (not a.get('draft') or not precipitation_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact diagnostic precipitation receipt/selected/guard scope missing or wrong'
    exact=RB.owns(mode)
    if expected=='in-process-metadata' and not RB.floor(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[])):return 'broken','metadata receipt does not speak of the run that made this'
    if exact and (a.get('draft') or not RB.matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact worker receipt missing or wrong'
    if expected in ('in-process-preview-media','in-process-visual-finish','in-process-sound','in-process-design-return','in-process-depth-rank') and not exact:
        try:
            current=lambda rows:[{k:m.d['artifacts'][p['id']][k] for k in RB.PIN} for p in rows]
            I=current(a['parents']);G=current(a.get('guard_parents',[]))
            if a.get('draft') is not (expected=='in-process-depth-rank') or not RB.same(RB.roster(I),RB.roster(r['inputs'])) or not RB.same(RB.roster(G),RB.roster(r.get('guards',[]))):return 'broken','current exact private receipt input kind/version/guard differs'
        except (KeyError,TypeError,ValueError):return 'broken','current preview/visual receipt source unavailable'
    if expected=='in-process-visual-finish' and not exact and not visual_finish_matches(st,r.get('worker_proof'),r.get('files',{}),I,G):return 'broken','exact visual finish receipt missing or wrong'
    if expected=='in-process-preview-visual' and not preview_visual_matches(st,r.get('worker_proof'),r.get('files',{})):return 'broken','exact independent preview visual receipt missing or wrong'
    if expected=='in-process-preview-media' and not preview_media_matches(st,r.get('worker_proof'),r.get('files',{}),I,G):return 'broken','exact private preview media receipt missing or wrong'
    if expected=='in-process-raster' and (not isinstance(r.get('worker_proof'),dict) or not isinstance(r['worker_proof'].get('recipe_hash'),str) or not re.fullmatch('[a-f0-9]{64}',r['worker_proof']['recipe_hash'])):return 'broken','native raster recipe receipt missing'
    if expected in ('in-process-render','in-process-mux'):
        w=r.get('worker_proof');o=w.get('output') if isinstance(w,dict) else None
        if not isinstance(w,dict) or not isinstance(w.get('execution_receipt'),dict) or not isinstance(o,dict) or o.get('id')!=i or o.get('sha256')!=a['sha256']:return 'broken','isolated media execution evidence or exact output pin missing'
    if mode=='optical-master' and (a.get('draft') or not optical_master_matches(st,r.get('worker_proof'),r.get('files',{}))):return 'broken','exact optical master execution receipt missing/wrong'
    if mode=='production-optical-render-execution' and (a.get('draft') or not optical_production_execution_matches(st,r.get('worker_proof'),r.get('files',{}))):return 'broken','exact production optical execution receipt missing/wrong'
    if mode=='optical-candidate' and (not a.get('draft') or not optical_candidate_matches(st,r.get('worker_proof'),r.get('files',{}))):return 'broken','exact private optical execution receipt missing or wrong'
    if expected=='in-process-depth-rank' and (not a.get('draft') or not depth_rank_matches(st,r.get('worker_proof'),r.get('files',{}),I,G)):return 'broken','exact private rank draft receipt missing or wrong'
    if expected=='in-process-environment-metadata' and (bool(a.get('draft'))!=bool(st.get('diagnostic')) or not environment_matches(st,r.get('worker_proof'),r.get('files',{}),r.get('inputs',[]),r.get('guards',[]))):return 'broken','exact environment metadata receipt missing or wrong'
    if expected=='in-process-design-view' and not design_view_matches(st,r.get('worker_proof'),r.get('files',{})):return 'broken','exact materialized design view receipt missing or wrong'
    if expected=='in-process-component-materialization' and not component_materialization_matches(st,r.get('worker_proof'),r.get('files',{})):return 'broken','exact materialized component receipt missing or wrong'
    if expected=='in-process-design-return' and not design_return_matches(st,r.get('worker_proof'),r.get('files',{}),I,G):return 'broken','exact derived design-return receipt missing or wrong'
    if expected=='in-process-sound' and not sound_proof_matches(st,r.get('worker_proof'),r.get('files',{}),I,G):return 'broken','exact sound package receipt missing or wrong'
    if any(p.is_symlink() or (p.is_file() and p.stat().st_nlink>1) for p in D.rglob('*')): return 'broken','symbolic or hardlink aliases in the published version'
    if files_in(D)!=r.get('files'): return 'broken','the files of its version are not the ones the run left: something was changed, added or taken away'
    if r['files'].get(os.path.join(*g[3:]),{}).get('sha256')!=a['sha256']: return 'broken','the file on record is not one the run left'
    if any(stat.S_IMODE(p.stat().st_mode)&0o222 for p in [D,*D.rglob('*')]): return 'broken','its version can be written to: it was unlocked after it was published'
    if r.get('runner')!=OB.code_of(HERE/'run.py') or r.get('checks')!=checks_of(st): return 'old','it was made by an earlier runner or checker version'
    return '',f"run {r['run']} had its inputs on record before it was made, and left {len(r['files'])} file(s)"
def proven(m,i,st,*,implementation=False): return i in m.d['artifacts'] and not broken(m,i,st,implementation=implementation)[0]
def unproven(m,ids,stages):
    """for studio/run.py, before a stage runs: problems of these inputs and of all they were made from, in the form of Manifest.problems()"""
    implementation_stages=IT.scope(stages)
    by={o['id']:st for st in stages for o in st.get('makes',[])}; todo=set(ids)
    for i in ids: todo|=m._all_upstream(i)
    out=[]
    for i in sorted(todo):
        if i in by and i in m.d['artifacts']:
            w,why=broken(m,i,by[i],implementation=by[i]['id'] in implementation_stages)
            if w: out.append(dict(code='NO RECEIPT' if w=='none' else 'BAD RECEIPT',artifact=i,gate='LIN-06',detail=why))
    return out
def key_of(st,a):
    """the key studio/run.py stamps on a product before running its command (same recipe; regress/f4_evidence.py holds the two together)"""
    G=PL.POLICY; snap=sorted((p['id'],p['fp'],p['version']) for p in a['parents'])
    facts=[st['run'],st.get('cwd','.'),bool(st.get('diagnostic')),bool(a['draft']),st['makes'],snap,sys.version.split()[0],{k:G['gates'].get(k) for k in sorted({o['kind'] for o in st['makes']})},G.get('human')]
    if a.get('guard_parents'):facts.append({'guards':sorted((p['id'],p['fp'],p['version'],p['sha256']) for p in a['guard_parents'])})
    return hashlib.sha256(json.dumps(facts,sort_keys=True).encode()).hexdigest()[:16]
def provenance(m,i,q,log):
    """-> ('recorded before' | 'after the fact' | 'another recipe' | 'bad receipt' | 'old runner', why)"""
    a=m.d['artifacts'][i]; g=Path(a['path']).parts; k=NOTE.match(a.get('note',''))
    if not k or k[1]!=q['stage'] or len(g)<4 or g[:2]!=('.store',q['stage']) or not g[2].startswith(k[3]+'-'): return 'after the fact','it was put on record by hand: its hashes show that it has not changed since, not what it was made from'
    rid=g[2].split('-')[1]
    if not any((l.get('runId'),l.get('stage'),l.get('state'))==(rid,q['stage'],'RAN') for l in log): return 'after the fact','the run log has no run that made it'
    if k[3]!=key_of(q['st'],a): return 'another recipe','it was made by another command, policy or Python, or from other inputs, than the project and the record now say'
    w,why=broken(m,i,q['st'],implementation=bool(q.get('implementation'))); return {'':'recorded before','none':'after the fact','broken':'bad receipt','old':'old runner'}[w],why

# ---------------------------------------------------------------- the two compared
def check(project,out=None):
    """every finding about the lineage of a project that has been run. Nothing is written."""
    return stamp_all(compare(project,out),('',''))
def compare(project,out):
    A={}; P,home,out,need,loose=required(project,out); F=[]; f=lambda rule,v,why,i,**k:F.append(finding(rule,v,why,i,rec=A.get(i),**k))
    if not (out/'manifest.json').is_file(): return [finding('LIN-01','FAIL','nothing is on record: the project has not been run','project',required=set(need),unit='artifacts',fault='no-record')]
    m=Manifest(out/'manifest.json',project=P['name']); A=m.d['artifacts']; W=moved(m); log=[]
    if (out/'logs/run.jsonl').is_file():
        for l in (out/'logs/run.jsonl').read_text().splitlines():
            try: log.append(json.loads(l))
            except ValueError: pass                                  # a line cut off by a killed run
    for sid,v,why in loose: f('LIN-01',v,why,sid,evidence='measured' if v=='FAIL' else 'declared',fault='undeclared-input')
    for i in sorted(set(A)-set(need)):
        if not i.startswith('src:') or descendants(m,[i])&set(need): f('LIN-01','FAIL','it is on record and no stage of the project gives or makes it',i,fault='extra-input')
    for i,q in need.items():
        a=A.get(i)
        if a is None: f('LIN-01','FAIL','the project gives or makes it and it is not on record',i,required=[i],unit='artifacts',fault='missing-artifact'); continue
        have={p['id'] for p in a['parents']}; miss,extra=sorted(q['inputs']-have),sorted(have-q['inputs']); n=len(q['inputs'])
        if miss: f('LIN-01','FAIL',f"the project makes it from {n} inputs; not on record: {', '.join(miss[:6])}",i,units=q['inputs']&have,required=q['inputs'],fault='missing-input')
        if extra: f('LIN-01','FAIL',f"on record as inputs, and not in the project: {', '.join(extra[:6])}",i,units=have,required=q['inputs'],fault='extra-input')
        actual_guards={p['id'] for p in a.get('guard_parents',[])};expected_guards=q.get('guards',set())
        if actual_guards!=expected_guards:
            f('LIN-01','FAIL','guard-only inputs differ from exact declared omitted dependencies',i,units=actual_guards&expected_guards,required=expected_guards,fault='guard-input')
        if a['kind']!=q['kind']: f('LIN-01','FAIL',f"it is on record as {a['kind']}; the project says {q['kind']}",i,fault='extra-input')
        if n and have==q['inputs']: f('LIN-01','PASS',f'made from the {n} inputs the project gives it',i,units=have,required=q['inputs'])
        if q['file'] is not None and m.file(i).resolve()!=q['file']: f('LIN-02','FAIL','it is on record at another place than the project gives',i,fault='changed')
        f('LIN-02','FAIL' if i in W else 'PASS',W.get(i,'unchanged, and so are its inputs'),i,units={i}|have,unit='artifacts',fault='changed' if i in W else '')
        up=sorted(u for u in m._all_upstream(i) if u in W)
        f('LIN-03','FAIL' if up else 'PASS',f"stale: it is made from {', '.join(up[:4])}, and that has changed" if up else 'everything it is made from is current',i,units={i}|m._all_upstream(i),unit='artifacts',fault='stale' if up else '')
        if 'st' in q:
            p,why=provenance(m,i,q,log); v={'recorded before':'PASS','after the fact':'NEEDS REVIEW','another recipe':'FAIL','bad receipt':'FAIL','old runner':'NEEDS REVIEW'}[p]
            f('LIN-06',v,why,i,evidence='proxy' if p=='after the fact' else 'measured',units=[i],unit='artifacts',fault='' if v=='PASS' else p.replace(' ','-'))
        elif q['stage'] and q['kind']!='code': F.append(named_asset(i,q,need,a))
    Z=approvals(m); void=[z for z in Z if z[2]=='VOID']
    for i,g,_,why in void: f('LIN-04','FAIL',f'the approval of {g} no longer stands: {why}',i,gate=g,at=g,fault='void-approval',units=[f'{i}:{g}'],unit='approvals')
    if not void: f('LIN-04','PASS',f'{len(Z)} approvals on record, each for what is there now' if Z else 'no approval is on record, so none can be out of date','project',units=[f'{z[0]}:{z[1]}' for z in Z] or ['record'],unit='approvals')
    return F
def named_asset(i,q,need,rec=None):
    """LIN-05 for one asset a project is given"""
    z=q['asset'] or {}; h=sha(q['file']) if q['file'].is_file() else None; other=next((j for j,o in need.items() if j!=i and (o['asset'] or {}).get('sha256')==h),None)
    if not z.get('sha256'): return finding('LIN-05','NEEDS REVIEW','the plan does not name this asset by its hash, so another valid one in its place would not be noticed',i,required=[i],evidence='declared',unit='assets',fault='unnamed',sha256=h or '',rec=rec)
    if h==z['sha256']: return finding('LIN-05','PASS',f"the asset the plan names: {z.get('is','no description')}",i,units=[i],unit='assets',sha256=h,rec=rec)
    return finding('LIN-05','FAIL',f"it is not the asset the plan names ({z.get('is','no description')})"+(f'; it is the file of {other}' if other else ''),i,units=[i],unit='assets',fault='substituted',sha256=h or '',rec=rec)

def _r(id,purpose,controls,faults,causes): return dict(id=id,family='lineage',purpose=purpose,applies_to=['asset'] if id=='LIN-05' else ['studio'],inputs=['project file','manifest.json','logs/run.jsonl'],unit='artifacts',tolerance='exact',tolerance_source='exact comparison',department='production-record',severity='block',controls=controls,faults=faults,causes=causes,checker='studio/lineage.py')
_c=lambda c,d='production-record':dict(cause=c,department=d)
REGISTRY=[
 _r('LIN-01','a file is made from exactly the inputs the project gives it',['f4:LIN-OK'],['f4:LIN-MISSING-INPUT','f4:LIN-EXTRA-INPUT','f4:LIN-UNDECLARED'],{'missing-input':_c('the record lists fewer inputs than the stage has'),'undeclared-input':_c('the stage reads a file it does not declare','planning')}),
 _r('LIN-02','files and inputs are the ones on record',['f4:LIN-OK','f4:LIN-OK-REMADE'],['f4:LIN-CHANGED'],{}),
 _r('LIN-03','nothing is made from something that has since changed',['f4:LIN-OK','f4:LIN-OK-REMADE'],['f4:LIN-DESCENDANTS'],{'stale':_c('an input changed and the stages after it were not run again')}),
 _r('LIN-04','approvals stand only on what was approved',['f4:LIN-OK','f4:LIN-OK-REMADE'],['f4:LIN-APPROVAL','f4:LIN-RESTORED','f4:LIN-CODE'],{'void-approval':_c('something the approval covered changed after it was given')}),
 _r('LIN-05','every asset is the one the plan names',['f4:LIN-OK'],['f4:LIN-SWAPPED'],{'substituted':_c('another asset was put in the place of the named one','drawing')}),
 _r('LIN-06','inputs were on record before the product was made',['f4:LIN-OK'],['f4:LIN-BY-HAND','f4:LIN-FORGED','f4:LIN-RECEIPT-EDITED','f4:LIN-LEFTOVER'],{'bad-receipt':_c('the product, its record or its receipt was changed by hand after the run'),'after-the-fact':_c('the product was registered by hand and not made by the runner')}),
]
for _r_ in REGISTRY:
    if _r_['id'] in('LIN-01','LIN-04'): _r_['vanish']=['extra-input','undeclared-input','void-approval']      # cured by being gone (studio/repair.py)
WHAT={r['id']:r['purpose'] for r in REGISTRY}
if __name__=='__main__':
    a=sys.argv[1:]
    if not a: sys.exit('python3 studio/lineage.py PROJECT.json [--out DIR]')
    try: E=check(a[0],a[a.index('--out')+1] if '--out' in a else None)
    except RUN.Invalid as x: print('\n'.join(x.args[0])); sys.exit(1)
    for e in E: print(f"{e['verdict']:13}{e['rule']} {e['entity']}: {e['observed']}")
    sys.exit(1 if any(e['verdict']=='FAIL' for e in E) else 3 if any(e['verdict']!='PASS' for e in E) else 0)
