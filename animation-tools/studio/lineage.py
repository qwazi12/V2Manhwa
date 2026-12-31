"""LINEAGE. Was every file made from exactly what the project says it is made from, and does every approval still stand?

The list of required inputs is worked out here from the project file (studio/run.py's own rules: the stages a stage needs, the scripts its command names
and everything those import). A caller cannot hand in a list. What is on record is read from the runner's manifest (studio/manifest.py); nothing is recorded here.

  LIN-01 complete    the inputs on record are exactly the required ones: none missing, none extra; and the command reads nothing it did not declare
  LIN-02 unchanged   every file on record is the file on disk, and every input is still the version it was when the product was made
  LIN-03 current     nothing is made, however far down, from something that has since changed
  LIN-04 approvals   no approval stands on a file when the file, or anything it was made from, has changed since
  LIN-05 named       every asset is the one the plan names. A stage of source files may carry  "assets": {"<file as listed>": {"sha256":..., "is":"what it shows"}}.
                     A file that is not the named one fails however fresh its hash. An asset nobody named is NEEDS REVIEW
  LIN-06 provenance  the inputs were on record before the product was made. The runner stamps a product with a key made from its command and inputs before it
                     runs the command; the key is worked out again here and looked up in the run log. A product registered by hand afterwards has only
                     after-the-fact hashes: they show it has not changed since, not what it was made from (evidence `proxy`, NEEDS REVIEW)
Limits: a manifest and log forged by hand with a correct key cannot be told from true ones, because machine records are not signed. A data file a script opens by
itself is found only when the script names it in a plain string.

  python3 studio/lineage.py PROJECT.json [--out DIR]        exit 0 clear, 1 FAIL, 3 NEEDS REVIEW"""
import sys,os,ast,json,hashlib,re
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path: sys.path.insert(0,str(HERE))
import run as RUN, policy as PL
from manifest import Manifest,sha,gates_for,fingerprint
sys.path.append(str(HERE.parent/'gates'))
from rendered import finding as _finding,stamp_all

VERSION=RULES='lin-2.1'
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
    paths={os.path.normpath(o['path']):o['id'] for st in P['stages'] for o in st.get('makes',[])}
    def source(p,kind=None):
        i=f'{kind}:{p.stem}' if kind in given else source_id(p,home)
        need.setdefault(i,dict(stage=None,kind=kind if kind in given else 'code' if p.suffix=='.py' else 'data',inputs=set(),file=p,asset=None)); return i
    for st in P['stages']:
        sid=st['id']
        if 'files' in st:
            made[sid]=[]
            for f in st['files']:
                i=source((R/f).resolve(),st.get('kind','code')); need[i].update(stage=sid,asset=(st.get('assets') or {}).get(f)); made[sid].append(i)
            continue
        ins={i for n in st.get('needs',[]) for i in made[n]}; scripts,reads=command_reads(st,home,paths)
        for what,i in reads:
            if i not in ins: loose.append((sid,'FAIL',f'its command reads {what}, which is not one of its inputs'))
        ins|={source(p) for p in scripts}
        for what,p in files_named(scripts,R/st.get('cwd','.')):
            if not {source_id(p,home),f'design:{p.stem}'}&ins: loose.append((sid,'NEEDS REVIEW',f'{what}, which exists and is not one of its inputs'))
        for o in st['makes']: need[o['id']]=dict(stage=sid,kind=o['kind'],inputs=set(ins),file=None,asset=None,st=st)
        made[sid]=[o['id'] for o in st['makes']]
    return P,home,out,need,loose
def command_reads(st,home,paths):
    """-> (every script the command runs or imports, [(name, artifact id or None)] of the other files it reads)"""
    cwd=R/st.get('cwd','.'); scripts={}; reads=[]
    for x in st['run'][1:]:
        if '{stage}' in x: continue
        if '{out}' in x:                                             # something another stage made: the file itself, or the folder it is in
            q=os.path.normpath(x.split('{out}',1)[1].lstrip('/')); hit=[i for k,i in paths.items() if q==k or q.startswith(k+os.sep) or k.startswith(q+os.sep) or q=='.']
            reads+=[(f'{q} from the output folder',i) for i in hit or [None]]; continue
        c=Path(x.replace('{root}',str(R))); c=c if c.is_absolute() else cwd/c
        if not c.is_file(): continue
        if c.suffix=='.py' and RUN.inside(c,(R,home)): scripts.update(RUN.closure(c,{}))
        else: reads.append((c.name,source_id(c,home)))
    return list(scripts),reads
def files_named(scripts,cwd):
    """data files that exist and that a script names in a plain string"""
    out=[]
    for f in scripts:
        W={n.value for n in ast.walk(ast.parse(f.read_text())) if isinstance(n,ast.Constant) and isinstance(n.value,str) and NAMES_A_FILE.fullmatch(n.value)}
        for w in sorted(W):
            p=next((c for c in (cwd/w,f.parent/w,R/w) if c.is_file()),None)
            if p: out.append((f'{f.name} names the file {w}',p))
    return out

# ---------------------------------------------------------------- what is on record
def descendants(m,ids):
    """everything on record made from these, however far down"""
    kids=defaultdict(set); out=set(); todo=list(ids)
    for i,a in m.d['artifacts'].items():
        for p in a['parents']: kids[p['id']].add(i)
    while todo:
        for k in kids[todo.pop()]-out-set(ids): out.add(k); todo.append(k)
    return out
def moved(m):
    """{artifact: why} for every file that is not what its own record says, or was made from another version of a direct input"""
    A=m.d['artifacts']; W={}
    for i,a in A.items():
        if not m.file(i).is_file(): W[i]='its file is gone'
        elif sha(m.file(i))!=a['sha256']: W[i]='its file is not the one on record'
        elif fingerprint(a['kind'],a['sha256'],a['parents'],a.get('shot'),a.get('frames'),a.get('draft'))!=a['fp']: W[i]='its record was edited'
        for p in a['parents']:
            q=A.get(p['id'])
            if i not in W and (q is None or (q['fp'],q['version'])!=(p['fp'],p['version'])): W[i]=f"it was made from version {p['version']} of {p['id']}, which is now "+(f"version {q['version']}" if q else 'not on record')
    return W
def approvals(m,policy=None):
    """every PASS and every person's decision recorded for the version now on record: [(artifact, gate, 'VALID' or 'VOID', why)].
    One changed input, however far up, voids everything that stands on it. An approval of an older version is history: the manifest never counts it."""
    policy=policy or PL.POLICY; W=moved(m); A=m.d['artifacts']; out=[]
    for r in m.d['verdicts']+[dict(x,verdict='PASS',decision=True) for x in m.d['resolutions']]:
        i=r['artifact']; a=A.get(i)
        if not a or r['verdict']!='PASS' or (r['version'],r['fp'])!=(a['version'],a['fp']): continue
        if not r.get('decision') and m.verdict(i,r['gate'],r['rule_version']) is not r: continue              # replaced by a later verdict
        now=gates_for(policy,a['kind'])[0].get(r['gate']); why=next((f'{u}: {W[u]}' for u in [i]+sorted(m._upstream(i)) if u in W),'')
        if not why: why=unsigned(m,r,policy)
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
def key_of(st,a):
    """the key studio/run.py stamps on a product before running its command (same recipe; regress/f4_evidence.py holds the two together)"""
    G=PL.POLICY; snap=sorted((p['id'],p['fp'],p['version']) for p in a['parents'])
    return hashlib.sha256(json.dumps([st['run'],st.get('cwd','.'),bool(st.get('diagnostic')),bool(a['draft']),st['makes'],snap,sys.version.split()[0],{k:G['gates'].get(k) for k in sorted({o['kind'] for o in st['makes']})},G.get('human')],sort_keys=True).encode()).hexdigest()[:16]
def provenance(m,i,q,log):
    """-> ('recorded before' | 'after the fact' | 'another recipe', why)"""
    a=m.d['artifacts'][i]; g=Path(a['path']).parts; k=re.search(r'^stage (.+); key ([0-9a-f]{16})$',a.get('note',''))
    if not k or k[1]!=q['stage'] or len(g)<4 or g[:2]!=('.store',q['stage']) or not g[2].startswith(k[2]+'-'): return 'after the fact','it was put on record by hand: its hashes show that it has not changed since, not what it was made from'
    rid=g[2].split('-')[1]
    if not any((l.get('runId'),l.get('stage'),l.get('state'))==(rid,q['stage'],'RAN') for l in log): return 'after the fact','the run log has no run that made it'
    if k[2]!=key_of(q['st'],a): return 'another recipe','it was made by another command, policy or Python, or from other inputs, than the project and the record now say'
    return 'recorded before',f'run {rid} had its inputs on record before it was made'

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
        if a['kind']!=q['kind']: f('LIN-01','FAIL',f"it is on record as {a['kind']}; the project says {q['kind']}",i,fault='extra-input')
        if n and have==q['inputs']: f('LIN-01','PASS',f'made from the {n} inputs the project gives it',i,units=have,required=q['inputs'])
        if q['file'] is not None and m.file(i).resolve()!=q['file']: f('LIN-02','FAIL','it is on record at another place than the project gives',i,fault='changed')
        f('LIN-02','FAIL' if i in W else 'PASS',W.get(i,'unchanged, and so are its inputs'),i,units={i}|have,unit='artifacts',fault='changed' if i in W else '')
        up=sorted(u for u in m._upstream(i) if u in W)
        f('LIN-03','FAIL' if up else 'PASS',f"stale: it is made from {', '.join(up[:4])}, and that has changed" if up else 'everything it is made from is current',i,units={i}|m._upstream(i),unit='artifacts',fault='stale' if up else '')
        if 'st' in q:
            p,why=provenance(m,i,q,log); v={'recorded before':'PASS','after the fact':'NEEDS REVIEW','another recipe':'FAIL'}[p]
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
 _r('LIN-04','approvals stand only on what was approved',['f4:LIN-OK','f4:LIN-OK-REMADE'],['f4:LIN-APPROVAL','f4:LIN-RESTORED'],{'void-approval':_c('something the approval covered changed after it was given')}),
 _r('LIN-05','every asset is the one the plan names',['f4:LIN-OK'],['f4:LIN-SWAPPED'],{'substituted':_c('another asset was put in the place of the named one','drawing')}),
 _r('LIN-06','inputs were on record before the product was made',['f4:LIN-OK'],['f4:LIN-BY-HAND'],{'after-the-fact':_c('the product was registered by hand and not made by the runner')}),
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
