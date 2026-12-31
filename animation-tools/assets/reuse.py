"""F3 deterministic, manifest-bound cache lookup. No drawing, signing or publication.

The caller supplies a request independently of the cache candidate (the planner's
approved recipe). A prior run must have registered that exact request as a direct
input, with every recipe dependency, before producing the candidate. Cache lookup
never guesses a similar asset from a name or from the candidate's own metadata.
A HIT permits reuse in this *same* manifest; production readiness/runner insertion
remains deliberately out of scope. Policy and live witness come from the trusted
caller, never a request/candidate file. Missing gates or context are misses.
"""
import hashlib, json, re, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
from manifest import Manifest, gates_for, fingerprint, sha

VERSION='f3-reuse-1'
FORMAT='asset-reuse-request-1'
# Required exact *direct* dependencies; a role may have several input artifacts.
ROLES={
 'source': {'source','worker','rules'},
 'design': {'source','worker','rules'},
 'rig': {'source','design','worker','rules'},
 'pose': {'source','design','rig','plan','worker','rules'},
 'layer': {'source','design','rig','pose','camera','worker','rules'},
 'render': {'source','design','rig','pose','camera','layer','worker','rules'},
}
KINDS={
 'source': {'panel','source'},'design': {'design','character-sheet','asset-pack'},
 'rig': {'rig','skeleton'},'pose': {'bake','motion','pose'},'layer': {'layer','cel'},
 'render': {'rendered','film'},'plan': {'plan'},'camera': {'camera','plan','bake','motion'},
 'worker': {'code'},'rules': {'code','data'},
}
OUTPUT={k:KINDS[k] for k in ROLES}
SCOPE={'series','source_chapter','actor','side','costume','state','prop','prop_owner','shot','camera'}
ENTRY={'role','id','kind','version','fingerprint','sha256'}
KEYS={'format','stage','scope','output_kind','dependencies'}
HEX=re.compile(r'^[a-f0-9]{64}$')
TOKEN=re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}$')
class Miss(ValueError): pass

def require(cond,why):
    if not cond: raise Miss(why)

def canonical(obj): return (json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()
def key(request): return hashlib.sha256(canonical(request)).hexdigest()
def token(x): return isinstance(x,str) and bool(TOKEN.fullmatch(x))
def hashval(x): return isinstance(x,str) and bool(HEX.fullmatch(x))
def plain_version(x): return type(x) is int and x>=1

def read_record(path):
    def pairs(P):
        d={}
        for k,v in P:
            require(k not in d,'duplicate request field'); d[k]=v
        return d
    def bad(x): raise Miss('nonfinite request value')
    return json.loads(Path(path).read_bytes(),object_pairs_hook=pairs,parse_constant=bad)

def validate(q):
    require(isinstance(q,dict) and set(q)==KEYS and q['format']==FORMAT,'unknown or incomplete request fields')
    stage=q['stage'];require(stage in ROLES,'unknown reuse department')
    require(q['output_kind'] in OUTPUT[stage],'output kind not appropriate for stage')
    s=q['scope'];require(isinstance(s,dict) and set(s)==SCOPE,'scope must explicitly identify series, source chapter, actor, side, costume/state, prop owner, shot and camera')
    require(token(s['series']) and plain_version(s['source_chapter']) and token(s['actor']) and token(s['costume']) and token(s['state']),'unresolved identity/source chapter/costume/state')
    require(s['side'] in ('L','R','C','both','none'),'unresolved actor side')
    require((s['prop'] is None and s['prop_owner'] is None) or (token(s['prop']) and s['prop_owner']==s['actor']),'wrong/unresolved prop owner')
    require(all(s[k] is None or token(s[k]) for k in ('shot','camera')),'invalid shot/camera scope')
    if stage in ('pose','layer','render'): require(token(s['shot']),'shot identity is required for shot-specific art')
    if stage in ('layer','render'): require(token(s['camera']),'camera identity required for visible layers/render')
    dep=q['dependencies'];require(isinstance(dep,list) and dep,'no dependencies')
    got=set();ids=set();roles=set()
    for r in dep:
        require(isinstance(r,dict) and set(r)==ENTRY,'unknown or incomplete dependency fields')
        role=r['role'];i=r['id'];require(role in ROLES[stage] and token(i) and r['kind'] in KINDS[role],'dependency role/kind/id mismatch')
        require(plain_version(r['version']) and hashval(r['fingerprint']) and hashval(r['sha256']),'unbound dependency version/fingerprint/hash')
        require(i not in ids,'duplicate dependency artifact (one ID cannot stand in for distinct roles)');ids.add(i);roles.add(role);got.add((role,i))
    require(roles==ROLES[stage],'missing mandatory dependency roles')
    require(dep==sorted(dep,key=lambda r:(r['role'],r['id'])),'dependency list must be in canonical order')
    return q

def snap(m,i,role):
    a=m.d['artifacts'].get(i);require(a is not None,'missing registered dependency '+i)
    return dict(role=role,id=i,kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])

def request(m,stage,scope,output_kind,dependencies):
    """Build from trusted planner's exact {role:[artifact IDs]} and explicit scope.
    This does not assess the request or approve any input. Lookup checks live bytes.
    """
    require(isinstance(dependencies,dict),'planner dependencies must map roles to IDs')
    rows=[]
    for role,ids in dependencies.items():
        require(isinstance(ids,(list,tuple)) and ids,'planner dependency list missing')
        rows += [snap(m,i,role) for i in ids]
    return validate(dict(format=FORMAT,stage=stage,scope=dict(scope),output_kind=output_kind,
                         dependencies=sorted(rows,key=lambda r:(r['role'],r['id']))))

def safe_registered(m,i):
    """Restrict this cache to local, non-symlink files in the manifest root.
    External source roots require an authorized adapter; no arbitrary path fallback.
    """
    root=m.root.resolve();a=m.d['artifacts'].get(i);require(a is not None,'unregistered artifact '+i)
    rel=Path(a['path']); require(not rel.is_absolute() and '..' not in rel.parts and '\\' not in str(rel),'unsafe registered path '+i)
    p=root/rel;require(p.resolve().is_relative_to(root),'artifact escapes root '+i)
    cur=root
    for component in rel.parts:
        cur=cur/component;require(not cur.is_symlink(),'symlink artifact '+i)
    require(p.is_file(),'missing artifact '+i)
    require(sha(p)==a['sha256'],'content hash changed '+i)
    require(fingerprint(a['kind'],a['sha256'],a['parents'],a.get('shot'),a.get('frames'),a.get('draft'),a.get('draws'))==a['fp'],'artifact fingerprint changed '+i)
    return p

def exact_ancestry(m,seed):
    """Check paths and hashes independently over the exact transitive graph.
    Manifest remains the authority; no new transaction/approval protocol.
    """
    active=set();done=set();paths={};inodes={}
    def visit(i):
        require(i not in active,'cyclic dependency '+i)
        if i in done:return
        active.add(i);p=safe_registered(m,i);a=m.d['artifacts'][i]
        require(p not in paths or paths[p]==i,'different artifact IDs alias same registered path')
        paths[p]=i;st=p.stat();ino=(st.st_dev,st.st_ino);require(ino not in inodes or inodes[ino]==i,'hard-linked artifact alias');inodes[ino]=i;seen=set()
        for par in a['parents']:
            j=par['id'];require(j not in seen,'duplicate parent record');seen.add(j);visit(j)
            b=m.d['artifacts'][j];require(all(par[k]==b[k] for k in ('version','fp','sha256')),'stale parent snapshot '+j)
        active.remove(i);done.add(i)
    visit(seed);return done

def dependency_scope(m,q,dep):
    """A typed earlier cache product must belong to the same registered series
    and subject, not just be an asset of the right kind. The parent request is
    part of its signed/witnessed fingerprint. Source/code inputs are selected by
    the trusted planner and source permission; no inferred cross-series mapping.
    """
    role=dep['role']
    if role not in ('design','rig','pose','layer'): return
    A=m.d['artifacts'];a=A[dep['id']];found=[]
    for par in a['parents']:
        i=par['id'];p=A[i]
        if p['kind']!='data':continue
        try: d=read_record(safe_registered(m,i))
        except (ValueError,UnicodeError):continue
        if isinstance(d,dict) and d.get('format')==FORMAT:found.append((i,validate(d)))
    require(len(found)==1,'typed dependency has no unique verified recipe '+dep['id'])
    req,prev=found[0];require(prev['stage']==role,'typed dependency has wrong stage recipe '+dep['id'])
    require(prev['output_kind']==dep['kind'],'typed dependency output kind differs '+dep['id'])
    exact={x['id'] for x in prev['dependencies']}
    require({p['id'] for p in a['parents']}==exact|{req},'typed dependency has undeclared or missing recipe parents '+dep['id'])
    require(not A[req]['draft'] and {p['id'] for p in A[req]['parents']} in (set(),exact),'typed dependency request has unexplained parents '+dep['id'])
    require(safe_registered(m,req).read_bytes()==canonical(prev),'typed dependency recipe is not canonical '+dep['id'])
    for x in prev['dependencies']:
        require(x==snap(m,x['id'],x['role']),'typed dependency recipe snapshot changed '+x['id'])
        dependency_scope(m,prev,x)
    product_identity(m,prev,dep['id'])
    want=q['scope'];old=prev['scope']
    for name in ('series','source_chapter','actor','costume','state','prop','prop_owner'):
        require(old[name]==want[name],'typed dependency scope differs: '+dep['id']+'/'+name)
    require(old['side'] in (want['side'],'both'),'typed dependency side differs '+dep['id'])
    if role in ('pose','layer'):require(old['shot']==want['shot'],'typed dependency shot differs '+dep['id'])
    if role=='layer':require(old['camera']==want['camera'],'typed dependency camera differs '+dep['id'])

def product_identity(m,q,i):
    """Only identity adapters for currently understood typed artifacts. Old model
    sheet / rig contracts cover geometry, not actual costume or finished pixels.
    Unknown C2/pose/layer/render types deliberately cannot obtain a HIT until
    their consumer has an independently verified typed contract.
    """
    stage=q['stage'];scope=q['scope'];p=m.file(i)
    require(stage in ('design','rig'),'stage-specific output identity adapter not connected')
    require(scope['side']=='both' and scope['costume']==scope['state']=='geometry-only'
            and scope['prop'] is None and scope['prop_owner'] is None and scope['shot'] is None and scope['camera'] is None,
            'legacy geometry-only adapter cannot certify art/side/costume/prop/shot identities')
    d=read_record(p)
    require(isinstance(d,dict) and d.get('fixture') is not True,'fixture has no reusable production design identity')
    if stage=='design':
        require(d.get('format')=='model-sheet-1' and d.get('character')==scope['actor'],'model sheet identifies a different actor or format')
    else:
        require(d.get('format')=='rig-set-2','unsupported rig contract')
        # Current rigcontract.chars() canonical mapping, not a manifest label.
        import rigcontract
        chars=rigcontract.chars(d)
        require(isinstance(chars,dict) and set(chars)=={scope['actor']} and not chars[scope['actor']].get('fixture'),'rig identifies another actor/fixture')

def lookup(m,expected,request_id,candidate_id,*,policy,witness,target_chapter):
    """Read-only eligibility decision. HIT only means reuse exact artifact bytes.
    The trusted scheduler must insert/check this in its own transaction before use.
    No source grant, new human approval or release occurs here.
    """
    out=dict(status='MISS',request_key=None,artifact=None,production_eligible=False,
             integration='PENDING runner integration; not a release verdict')
    try:
        q=validate(expected);out['request_key']=key(q)
        require(plain_version(target_chapter) and target_chapter>=q['scope']['source_chapter'],'source chapter later than target')
        require(isinstance(m,Manifest),'cache requires trusted Manifest object')
        require(isinstance(policy,dict) and 'gates' in policy and callable(witness),'current policy and live machine witness required')
        require(canonical(Manifest(m.path,project=m.project,trust=m.trust).d)==canonical(m.d),'manifest changed; reload before cache check')
        require(m.source_ok(),'source permission not signed by owner')
        require(token(request_id) and token(candidate_id) and request_id!=candidate_id,'missing distinct registered request/candidate IDs')
        ids=exact_ancestry(m,candidate_id);A=m.d['artifacts'];a=A[candidate_id]
        require(a['kind']==q['output_kind'],'candidate output kind differs')
        # Request must have been a distinct direct parent of the actual product.
        direct={p['id'] for p in a['parents']};wanted={request_id}|{r['id'] for r in q['dependencies']}
        require(request_id in direct and direct==wanted,'candidate direct parents differ from independently required recipe')
        r=A[request_id];require(r['kind']=='data' and not r['draft'],'request is not registered non-draft data')
        require({p['id'] for p in r['parents']} in (set(),wanted-{request_id}),'request has undeclared or partial recipe parents')
        rp=safe_registered(m,request_id);prior=read_record(rp)
        require(canonical(prior)==canonical(q) and rp.read_bytes()==canonical(q),'registered request differs from independently expected exact key')
        for dep in q['dependencies']:
            require(dep==snap(m,dep['id'],dep['role']),'dependency no longer exact '+dep['id'])
            dependency_scope(m,q,dep)
        gates,bad=gates_for(policy,a['kind']);require(not bad and bool(gates),'candidate kind has no executable approval gate')
        product_identity(m,q,candidate_id)
        problems=m.problems([candidate_id],policy)+m.unwitnessed([candidate_id],policy,witness)
        require(not problems,'current manifest/gate proof blocked: '+str(problems[0] if problems else ''))
        # Resolved review is not enough for a reusable asset: explicit current PASS under every required rule.
        for i in ids:
            b=A[i]
            for g,rv in gates_for(policy,b['kind'])[0].items():
                v=m.verdict(i,g,rv)
                require(v is not None and v['verdict']=='PASS' and v.get('sha256')==b['sha256'] and v.get('fp')==b['fp'] and v.get('version')==b['version'],'not exact current PASS '+i+'/'+g)
        # Re-read after expensive checks. The caller still needs to hold runner transaction/lease for consumption.
        require(exact_ancestry(m,candidate_id)==ids,'input set changed during lookup')
        require(canonical(Manifest(m.path,project=m.project,trust=m.trust).d)==canonical(m.d),'manifest changed during cache check')
        out.update(status='HIT',artifact=dict(id=candidate_id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),why='exact current request, bytes, ancestry and witnessed approval match')
    except (Exception,SystemExit) as x:
        out['why']=str(x)[:500]
    return out
