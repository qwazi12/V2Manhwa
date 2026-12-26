"""PRODUCTION MANIFEST: the one record of what exists, what it was made from, what was checked, and what may be released.
Nothing is approved by being on disk. A file may go into a release only if it is registered, unchanged since it was checked,
built from unchanged inputs, and every required gate has a PASS for this exact version.

  m=Manifest('film/manifest.json')                       paths are relative to the manifest's folder
  m.source(origin='...', authorised=False)               where the story comes from and whether release is allowed at all
  m.register('bake','bake','../grey3d/bake.json')        a new version whenever the bytes or the inputs change
  m.register('sheet:V_pair1','sheet','sheets/V_pair1.png',parents=['bake'],shot='V',frames=[617,648])
  m.record('sheet:V_pair1','sheet','PASS',evidence=[...],rule_version='sheet-2')
  m.waive('bake','blocking',by='owner',reason='...')      only an unresolved NEEDS REVIEW, only for this exact version
  m.problems(['film'],REQUIRED)                          -> [] or every reason it is blocked, inputs included
  guard(m,ids,REQUIRED,mode)                             mode 'release' stops on any problem; mode 'draft' returns them

A problem is one of: UNREGISTERED, MISSING FILE, CHANGED (bytes differ from the registered version), STALE INPUT (an input changed after
this was made), NO VERDICT, STALE VERDICT (only an older version was checked), FAIL, NEEDS REVIEW (not resolved by a person), DRAFT
(made from blocked inputs: can never be released), NOT AUTHORISED (the source has no release permission on record)."""
import json,hashlib,os,datetime; from pathlib import Path
SCHEMA=1; VERDICTS=('PASS','FAIL','NEEDS REVIEW')
class Blocked(SystemExit):
    def __init__(s,problems):
        s.problems=problems; super().__init__('BLOCKED, nothing was written:\n'+'\n'.join(f"  {p['code']:14} {p['artifact']}"+(f" [{p['gate']}]" if p.get('gate') else '')+f"  {p['detail']}" for p in problems))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
class Manifest:
    def __init__(s,path,project=''):
        s.path=Path(path); s.root=s.path.parent
        s.d=json.loads(s.path.read_text()) if s.path.exists() else dict(schema=SCHEMA,project=project,source=dict(origin='',authorised=False,by='',date='',note='not recorded'),artifacts={},verdicts=[],waivers=[],releases=[])
    def save(s): t=s.path.with_suffix('.tmp'); t.write_text(json.dumps(s.d,indent=1,ensure_ascii=False)); os.replace(t,s.path)
    def file(s,i): return s.root/s.d['artifacts'][i]['path']
    def source(s,origin,authorised,by='',note=''): s.d['source']=dict(origin=origin,authorised=bool(authorised),by=by,date=now(),note=note); s.save()
    def register(s,i,kind,path,parents=(),shot=None,frames=None,draft=False,note=''):
        f=s.root/path
        if not f.exists(): raise Blocked([dict(code='MISSING FILE',artifact=i,detail=f'{path} does not exist, so it cannot be registered')])
        par=[]
        for p in parents:
            if p not in s.d['artifacts']: raise Blocked([dict(code='UNREGISTERED',artifact=p,detail=f'input of {i} is not in the manifest')])
            if not s.file(p).exists(): raise Blocked([dict(code='MISSING FILE',artifact=p,detail=f'input of {i} is missing')])
            par.append(dict(id=p,sha256=sha(s.file(p))))
        h=sha(f); old=s.d['artifacts'].get(i); same=old and old['sha256']==h and old['parents']==par and old.get('draft',False)==draft
        s.d['artifacts'][i]=dict(id=i,kind=kind,path=str(path),sha256=h,version=(old['version'] if same else (old['version']+1 if old else 1)),parents=par,shot=shot,frames=frames,draft=draft,note=note,registered=(old['registered'] if same else now()))
        s.save(); return s.d['artifacts'][i]
    def record(s,i,gate,verdict,evidence=(),rule_version='',tool=''):
        if verdict not in VERDICTS: raise ValueError(f'verdict must be one of {VERDICTS}, got {verdict!r}: missing or unclear evidence is NEEDS REVIEW, never PASS')
        if i not in s.d['artifacts']: raise Blocked([dict(code='UNREGISTERED',artifact=i,gate=gate,detail='a verdict needs a registered file to belong to')])
        a=s.d['artifacts'][i]
        if not s.file(i).exists() or sha(s.file(i))!=a['sha256']: raise Blocked([dict(code='CHANGED',artifact=i,gate=gate,detail='the file is not the registered version; register it again before recording a verdict')])
        s.d['verdicts'].append(dict(artifact=i,sha256=a['sha256'],version=a['version'],gate=gate,verdict=verdict,rule_version=rule_version,tool=tool,evidence=list(evidence),time=now())); s.save()
    def verdict(s,i,gate):
        """latest verdict of this gate for the registered version, or None"""
        a=s.d['artifacts'][i]; v=[x for x in s.d['verdicts'] if x['artifact']==i and x['gate']==gate and x['sha256']==a['sha256']]; return v[-1] if v else None
    def waive(s,i,gate,by,reason):
        v=s.verdict(i,gate) if i in s.d['artifacts'] else None
        if not by or not reason: raise ValueError('a waiver names who decided and why')
        if not v or v['verdict']!='NEEDS REVIEW': raise ValueError(f"only an open NEEDS REVIEW can be resolved by a person; {i} [{gate}] is {v['verdict'] if v else 'not checked'}. A FAIL is fixed, not waived.")
        s.d['waivers'].append(dict(artifact=i,sha256=v['sha256'],gate=gate,by=by,reason=reason,time=now())); s.save()
    def own(s,i,gates):
        """problems of this one artifact"""
        P=[]; add=lambda code,detail,gate=None: P.append(dict(code=code,artifact=i,gate=gate,detail=detail)); a=s.d['artifacts'].get(i)
        if not a: add('UNREGISTERED','not in the manifest'); return P
        if not s.file(i).exists(): add('MISSING FILE',f"{a['path']} is gone"); return P
        if sha(s.file(i))!=a['sha256']: add('CHANGED',f"{a['path']} was changed after version {a['version']} was registered; its checks no longer count"); return P
        if a.get('draft'): add('DRAFT','made in draft mode from blocked inputs; make it again from approved inputs')
        for p in a['parents']:
            q=s.d['artifacts'].get(p['id'])
            if not q or not s.file(p['id']).exists(): add('STALE INPUT',f"input {p['id']} is missing")
            elif sha(s.file(p['id']))!=p['sha256']: add('STALE INPUT',f"input {p['id']} changed after this was made; make it again and check it again")
        for g in gates:
            v=s.verdict(i,g)
            if v is None:
                old=[x for x in s.d['verdicts'] if x['artifact']==i and x['gate']==g]
                add('STALE VERDICT' if old else 'NO VERDICT',f"last checked as version {old[-1]['version']} ({old[-1]['verdict']}); this is version {a['version']}" if old else 'never checked',g)
            elif v['verdict']=='FAIL': add('FAIL','; '.join(f"{e.get('rule','')} {e.get('shot','')} {e.get('observed','')}".strip() for e in v['evidence'] if e.get('verdict')=='FAIL')[:300] or 'failed',g)
            elif v['verdict']=='NEEDS REVIEW' and not any(w['artifact']==i and w['gate']==g and w['sha256']==a['sha256'] for w in s.d['waivers']): add('NEEDS REVIEW','open questions a person has not resolved for this version',g)
        return P
    def problems(s,ids,required,_seen=None):
        """problems of these artifacts and of everything they were made from. required: {kind: [gates]}"""
        seen=set() if _seen is None else _seen; P=[]
        for i in ids:
            if i in seen: continue
            seen.add(i); a=s.d['artifacts'].get(i); P+=s.own(i,required.get(a['kind'],[]) if a else [])
            if a: P+=s.problems([p['id'] for p in a['parents']],required,seen)
        return P
def guard(m,ids,required,mode):
    """mode 'release': raise Blocked on any problem, including a source with no release permission. mode 'draft': return the problems."""
    if mode not in('release','draft'): raise SystemExit("say what this is for: --release (approved inputs only) or --draft (diagnosis; marked DRAFT, never releasable)")
    P=m.problems(ids,required)
    if mode=='release':
        if not m.d['source'].get('authorised'): P.insert(0,dict(code='NOT AUTHORISED',artifact='source',gate=None,detail='no release permission is recorded for the source material: '+(m.d['source'].get('note') or '')))
        if P: raise Blocked(P)
    return P
def promote(m,i,required,dest):
    """copy an artifact into the release folder. Only possible when it and everything under it is clean."""
    import shutil; guard(m,[i],required,'release'); a=m.d['artifacts'][i]; Path(dest).parent.mkdir(parents=True,exist_ok=True); shutil.copy(m.file(i),dest)
    m.d['releases'].append(dict(artifact=i,sha256=a['sha256'],version=a['version'],to=str(dest),time=now())); m.save(); return dest
if __name__=='__main__':
    import sys; m=Manifest(sys.argv[1]); A=m.d['artifacts']; print(f"{len(A)} artifacts, {len(m.d['verdicts'])} verdicts, {len(m.d['waivers'])} waivers, source authorised: {m.d['source'].get('authorised')}")
    for i,a in A.items(): print(f"  v{a['version']:<3}{a['kind']:8}{i:28}"+' '.join(f"{v['gate']}={v['verdict']}" for g in sorted({x['gate'] for x in m.d['verdicts'] if x['artifact']==i}) for v in [m.verdict(i,g)] if v))
