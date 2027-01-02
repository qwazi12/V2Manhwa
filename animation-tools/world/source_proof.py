"""Exact registered source-evidence receipts for authored world inputs.

A ledger binds the ORIGINAL registered raw candidate, its exact story/plan/
stage and exhaustive typed fields with native scope. A typed authored output
is a byte-identical copy descended from that raw input and this ledger. This
avoids a circular target fingerprint without granting authority to arbitrary
unregistered text. The role signature binds every value/source/span and all
raw parent versions. Derived world products replay the existing compiler or
wind adapter and inherit exact upstream source evidence, never new source facts.
No visual, physical, release or material-measurement approval is supplied.
"""
import json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'world')]
from manifest import Manifest
from studio import media_authority as MA
from assets import pack_gate as PG
from finish import cel_on_record as CEL
from plan import schema as PLAN
from world import plan_world as PW,wind_adapter as WIND
from grey3d.motion3_clock import MotionClock,export_rate

RULES='world-source-7'
FORMAT='world-source-evidence-1';NATIVE_FORMAT='world-source-evidence-2'
MODE='world-source-evidence-adopt';WORKER='world/source_proof.py';PATH='world-source-evidence.json'
KIND='world-source-evidence'
ASSUMPTION='world-engineering-assumption-1'
TARGETS={'world-directives':'world-directives-1','background-layout':'background-layout-1',
         'actor-state-plan':'actor-state-plan-1','air-spec':'motion3-air-1','air-roster':'air-roster-1'}
DERIVED={'actor-state-plan':'actor-state-plan.json','air-spec':'air-spec.json','air-roster':'air-roster.json','world-compile':'world-compile.json'}
ROOTFIELDS={
 'world-directives-1':({'format','plan_sha256','stage_sha256','actors','props','air'},{'format','plan_sha256','stage_sha256'}),
 'background-layout-1':({'format','scene','parents','locations','objects','surface_materials','anchors','shots'},{'format','parents'}),
 'actor-state-plan-1':({'format','cast','events','props','world_object_ids','cuts'},{'format'}),
 'motion3-air-1':({'format','gravity_mps2','field','entities'},{'format'}),
 'air-roster-1':({'format','entities'},{'format'}),
 'wind-1':({'format','spans'},{'format'}),
 'wind-authoring-1':({'format','source','commit','motion_sha256','field_sha256','events','gusts','ramps'},{'format','motion_sha256','field_sha256'}),
 'wind-adapter-contract-1':({'format','source','motion_sha256','units','basis','hz','samples_n','span_convention','between_samples','events','gusts','ramps'},
                           {'format','source','motion_sha256','units','basis','hz','samples_n'}),
}
MAX_FIELDS=100000
class Invalid(ValueError):pass
class Hold(ValueError):pass

def need(ok,msg):
    if not ok:raise Invalid(msg)
def text(s):return isinstance(s,str) and any(x.isalnum() for x in s)
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(d):return hashlib.sha256(canon(d)).hexdigest()
def same(a,b):return canon(a)==canon(b)
def pin(a):return CEL.pin(a)
def esc(x):return str(x).replace('~','~0').replace('/','~1')
def pointer(doc,path):
    need(isinstance(path,str) and path.startswith('/'),'invalid JSON pointer')
    v=doc
    for q in path[1:].split('/'):
        k=q.replace('~1','/').replace('~0','~')
        need(esc(k)==q,'noncanonical JSON pointer')
        if isinstance(v,list):
            need(k.isdecimal() and str(int(k))==k and int(k)<len(v),'source array pointer missing')
            v=v[int(k)]
        else:
            need(isinstance(v,dict) and k in v,'source field pointer missing');v=v[k]
    return v
def selected(rec,ref,kinds,label):
    need(isinstance(ref,dict) and ref.get('id') in rec,label+' unregistered source')
    p,a=rec[ref['id']]
    need(a['kind'] in kinds and same(pin(a),ref),label+' stale/wrong kind/version/hash/fingerprint')
    return p,a
def direct(a,id):return id in {r['id'] for r in a['parents']}
def require_direct(a,ids,label):need(all(direct(a,i) for i in ids),label+' not exact direct input')
def assert_live(c,kind=None):
    need(c.m is not None and c.id,'ordinary manifest context required')
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    need(m.d.get('project')==c.m.d.get('project'),'manifest project changed')
    rec=PG._closure(m,c.id,PG._declared(c))
    need(all(c.m.d['artifacts'].get(i)==a for i,(p,a) in rec.items()),'stale live context')
    p,a=rec[c.id]
    need(p==Path(c.file).resolve() and (kind is None or a['kind']==kind),'wrong current artifact')
    return m,rec,a,p
def unchanged(c,m,rec):
    m2=Manifest(m.path,project=m.project,trust=m.trust)
    need(PG._closure(m2,c.id,PG._declared(c))==rec,'input changed during source proof')
def one(a,rec,kind):
    ids=[p['id'] for p in a['parents'] if rec[p['id']][1]['kind']==kind]
    need(len(ids)==1,'exact one direct '+kind+' required')
    return ids[0]
def data_format(a,rec,fmt,kinds=None):
    found=[]
    for r in a['parents']:
        p,b=rec[r['id']]
        if b['kind'] not in (kinds or {'data'}) or p.suffix.lower()!='.json':continue
        d=CEL.read(p)
        if isinstance(d,dict) and d.get('format')==fmt:found.append((r['id'],d))
    need(len(found)==1,'exact one direct '+fmt+' data input required')
    return found[0]

def context_values_inputs(ledger,rec,a,*,native_story=False):
    C=ledger['context'];need(set(C) in ({'story','plan','stage'},{'story','plan','stage','motion'}),'bad source context fields')
    values={}
    for role,kinds in (('story',{'story-source'} if native_story else {'data'}),('plan',{'plan-2'}),('stage',{'stage'}),('motion',{'motion'})):
        if role not in C:continue
        p,b=selected(rec,C[role],kinds,role);require_direct(a,[b['id']],'ledger context');values[role]=CEL.read(p)
    return C,values

def numeric_context_values(values):
    """Shared source/native clock math. Actual registered ancestry is
    established by context or local_context, never by this numeric helper."""
    story,P,S=values['story'],values['plan'],values['stage']
    need(story.get('format')=='story-source-1' and story.get('sha256')==PLAN.sha(story['units']),'story source semantic seal invalid')
    need(P.get('format')=='plan-2' and P.get('plan_sha256')==PLAN.sha({k:v for k,v in P.items() if k!='plan_sha256'})
         and same(P.get('source'),story),'plan is not exact current registered story source')
    need(S.get('format')=='stage-1' and (S.get('source') or {}).get('plan_sha256')==P['plan_sha256'],'stage differs from source plan')
    clock=MotionClock(S['hz'],S['samples_n']);rate=export_rate(P['timing']['hz']);step=clock.hz/rate
    need(step.denominator==1 and P['timing']['frames']*step==clock.terminal_i,'source/native clock mismatch')
    step=int(step)
    if 'motion' in values:
        M=values['motion'];need(M.get('format')=='motion-3' and M.get('basis')=='rh-yup-m' and MotionClock.from_motion(M)==clock,'native context motion clock differs')
        need((M.get('parents') or {}).get('stage')==hashlib.sha256(json.dumps(S,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'native context motion stage differs')
    units=story['units'];by={u['id']:u for u in units}
    need(len(by)==len(units) and all(isinstance(u.get('text'),str) for u in units),'invalid story source unit roster')
    omitted={r['unit'] for r in P.get('excluded',[]) if 'unit' in r}|{r['unit'] for r in story.get('excluded',[]) if 'unit' in r}
    first={};shots={};at=0
    for q in P['shots']:
        l,r=q['f'];need(type(l) is type(r) is int and l==at and l<r and r<=P['timing']['frames'],'plan shot partition differs')
        lo,hi=l*step,r*step;shots[q['id']]=[lo,hi if hi==clock.terminal_i else hi-1];at=r
        for u in q['units']:
            need(u in by and u not in omitted,'unknown/excluded source unit in shot')
            first.setdefault(u,lo)
    need(at==P['timing']['frames'],'plan shot scope incomplete')
    # A later told action sharing an editorial shot is still not source
    # evidence for an earlier state. Use its first exact timed onset where
    # the source unit has told actions; visual-only units retain shot entry.
    onset={}
    for q in P.get('actions',[]):
        if q.get('role')=='told' and q.get('unit') in first:
            f=P['timing']['actions'][q['id']]['f'][0]
            need(type(f) is int and 0<=f<=P['timing']['frames'],'invalid source action onset')
            u=q['unit'];onset[u]=min(onset.get(u,f*step),f*step)
    for u,v in onset.items():first[u]=max(first[u],v)
    need([(q['id'],q['i']) for q in S['shots']]==[(q['id'],[v*step for v in q['f']]) for q in P['shots']],'stage shot scope differs from source plan')
    return values,clock,by,first,shots


def native_dependencies(C,rec):
    require_direct(rec[C['stage']['id']][1],[C['plan']['id']],'stage plan')
    if 'motion' in C:require_direct(rec[C['motion']['id']][1],[C['stage']['id']],'motion stage')

def context(ledger,rec,a,*,native_story=False):
    C,values=context_values_inputs(ledger,rec,a,native_story=native_story)
    require_direct(rec[C['plan']['id']][1],[C['story']['id']],'plan story')
    native_dependencies(C,rec)
    return numeric_context_values(values)

def local_runtime(rec,pi):
    from motion import scene_runtime as RT,chapter_scene_runtime as CRT
    from finish import production_cels as PC
    ids=[i for i in PC.selected(rec[pi][1]) if rec[i][1]['kind']!='code']
    hits=[i for i in ids if rec[i][1]['kind'] in (RT.PLAN,CRT.PLAN)]
    if hits:
        need(len(ids)==len(hits)==1,'mixed or foreign source local runtime roles')
        return hits[0],rec[hits[0]][1]['kind']
    return None

def local_plan_record(rec,pi):
    return local_runtime(rec,pi) is not None

def _chapter_edges(m,project,ids):
    """Validate the full live graph, before applying any scene boundary.

    The runner resolves omitted inputs on e.g. shot-plan and native exposure
    from their needs. Resolve those too. The only extra dependencies allowed
    here are the runner's root implementation files, never semantic guards.
    """
    import os
    from manifest import dependency_refs,record_fingerprint
    from studio import run as RUN,native_role_selection as NRS
    from motion import worker as W
    MA.need(isinstance(m,Manifest) and m.project==project.get('name')==m.d['project']
            and m.path.is_file() and not m._held,'current chapter manifest required')
    live=Manifest(m.path,project=m.project,trust=m.trust)
    need(live.d==m.d,'stale chapter source manifest')
    A=live.d['artifacts'];D=NRS.declarations(project)
    stages={st['id']:st for st in project['stages']}
    need(len(stages)==len(project['stages']) and ids and len(set(ids))==len(ids)
         and set(ids)<=set(A),'duplicate or missing chapter source input or stage')
    full=set(ids)
    for i in ids:full.update(live._all_upstream(i))
    need(full<=set(A),'missing chapter source ancestor')
    files={}
    for i in full:
        a=A[i]
        need(a['id']==i and W.ishex(a['sha256']) and type(a['version']) is int and a['version']>0 and
             a['fp']==record_fingerprint(a),'stale chapter source fingerprint')
        for r in dependency_refs(a):
            need(all(A[r['id']][k]==v for k,v in r.items()),'stale selected or guard source edge')
        if i in D:
            st,o=D[i];parts=Path(a['path']).parts
            need(isinstance(st.get('run'),list) and len(st['run'])>=2 and st['run'][0]=='{py}'
                 and a['kind']==o['kind']!='code' and parts[:2]==('.store',st['id'])
                 and len(parts)>=4 and parts[3:]==Path(o['path']).parts and '..' not in parts
                 and a['draft'] is bool(st.get('diagnostic')),'foreign chapter source producer or draft')
        else:
            need(not dependency_refs(a) and not a['draft'],'missing producer of chapter ancestor '+i)
            if a['kind']=='code':
                need(i.startswith('src:') and Path(a['path']).suffix=='.py','foreign implementation ancestor')
            path=os.path.abspath(live.file(i))
            need(path not in files,'aliased chapter source file')
            files[path]=i

    # A manifest has no project-home field. Match the runner's given files
    # by their actual absolute paths, never by a basename or inferred home.
    roster={sid:[o['id'] for o in st['makes']] for sid,st in stages.items() if 'makes' in st}
    sources=set()
    for sid,st in stages.items():
        if 'files' not in st:continue
        need(sid not in roster and not st.get('needs') and 'run' not in st,'mixed chapter producer')
        roster[sid]=[]
        for f in st['files']:
            path=os.path.abspath(ROOT/f)
            if path not in files:continue
            i=files[path];a=A[i];k=st.get('kind','code')
            if k in RUN.PL.POLICY['given']:
                need(i==k+':'+Path(path).stem,'wrong chapter given source identity')
            else:
                k=k if k in ('data','panel','report') else 'code' if Path(path).suffix=='.py' else 'data'
                need(i.startswith('src:'),'wrong chapter source identity')
            h=(st.get('assets',{}).get(f) or {}).get('sha256')
            need(i not in sources and a['kind']==k and (h is None or h==a['sha256']),'foreign chapter source file')
            roster[sid].append(i);sources.add(i)
    need(all(i in D or i in sources or A[i]['kind']=='code' for i in full),'undeclared source or missing chapter producer')
    effective={}
    for i in full&set(D):
        st,o=D[i];deps=st.get('needs',[])
        need(len(deps)==len(set(deps)) and set(deps)<=set(roster)
             and all('files' not in stages[j] or len(roster[j])==len(stages[j]['files']) for j in deps),
             'missing or duplicate direct chapter producer')
        inputs=RUN.selected_inputs(st,roster)
        available={j for n in deps for j in roster[n]}
        need(available<=full,'registered chapter dependency missing')
        semantic=[j for j in inputs if A[j]['kind']!='code']
        guards={j for j in available-set(inputs) if A[j]['kind']!='code'}
        actual=[r['id'] for r in A[i]['parents'] if A[r['id']]['kind']!='code']
        protected={r['id'] for r in A[i].get('guard_parents',[]) if A[r['id']]['kind']!='code'}
        need(semantic==actual and guards==protected and available<={r['id'] for r in dependency_refs(A[i])},
             'chapter selected or guard ancestry differs from declaration')
        effective[i]=(dict(st,inputs=semantic),o)
    return live,D,effective,full


def _chapter_local_scope(m,project,ids):
    """Metadata selection only. No grant, asset read or approval is implied."""
    from manifest import dependency_refs
    from studio import scene_production_roles as S,chapter_global_source_scope as C
    from finish import chapter_local_audio_intent as L
    live,D,effective,full=_chapter_edges(m,project,ids)
    A=live.d['artifacts']
    def kind(i):return A[i]['kind']
    plans={i for i,(_,o) in D.items() if o['kind']=='plan-2'}
    need(plans and all(D[i][0].get('run')==['{py}',C.OP.WORKER,C.OP.PLAN] for i in plans),
         'missing chapter ordinary plan or mixed plan origins')
    def producer(i,module,mode,want):
        st,_=S.scoped_declaration(D,i,mode,module.WORKER,want['kind'],want)
        need(S.mode(st)==mode and not S.semantic(live,i,True),'foreign chapter scope producer or guard')
        return S.semantic(live,i)
    runtimes={}
    for pi in full&plans:
        parents=producer(pi,C.OP,C.OP.PLAN,C.OP.declaration(C.OP.PLAN,pi))
        ri=S.one_exact(parents,'chapter runtime for local plan')
        data=producer(ri,C.RT,C.RT.PLAN,C.RT.declaration(C.RT.PLAN,ri))
        need(C.RT.roles(C.RT.PLAN,map(kind,data)) and ri not in runtimes.values(),
             'foreign or repeated chapter runtime')
        review=S.one_exact(data,'chapter runtime review')
        prior=producer(review,C.RT,C.RT.REVIEW,C.RT.declaration(C.RT.REVIEW,review))
        need(C.RT.roles(C.RT.REVIEW,map(kind,prior)),'foreign chapter-local metric return')
        runtimes[pi]=ri
    boundaries=set()
    def audio(i,ci):
        selected=producer(i,L,L.MODE,L.declaration(i))
        shared=producer(ci,C,C.MODE,C.declaration(ci))
        need(L.roles(map(kind,selected)) and C.roles(map(kind,shared)),'wrong chapter audio/source roles')
        pi=S.one_exact(selected&plans,'selected local audio plan')
        wi=S.one_exact([j for j in shared if kind(j)==C.M.KIND],'chapter metric work')
        work=producer(wi,C.M,C.M.MODE,C.M.declaration(wi))
        ai=S.one_exact([j for j in selected if kind(j)=='audio-intent'],'given chapter audio intent')
        need(C.M.roles(map(kind,work)) and ai not in D
             and {j for j,(_,o) in D.items() if o['kind']==C.KIND}=={ci}
             and {j for j in selected if kind(j)==L.N.NARRATOR}=={j for j in work if kind(j)==L.N.NARRATOR},
             'foreign chapter metric, global source or audio intent')
        need(pi in shared and shared&plans==plans and set(runtimes.values())=={j for j in shared if kind(j)==C.RT.PLAN}
             and {j for j in A if kind(j)=='audio-intent'}=={ai},
             'foreign or incomplete chapter audio source cohort')
        for j in shared-plans:
            ancestors=S.actual_ancestors(live,j,guards=True)
            need(not any(kind(k) in ('plan-2',C.RT.PLAN,S.RT.PLAN) for k in ancestors),
                 'chapter source hides another plan edge')
            if j!=wi:need(wi in S.actual_ancestors(live,j),'chapter runtime does not select same metric work')
        boundaries.add((i,ci))

    # No guard receives the audio exception. A global scope may be reached
    # only on this exact selected edge, never by a second route or as a root.
    for i in full:
        if kind(i)==C.KIND:need(i not in ids,'global chapter source is not a local input')
        for r in dependency_refs(A[i]):
            if kind(r['id'])==C.KIND:
                need(kind(i)==L.KIND and direct(A[i],r['id']),'foreign chapter source boundary')
    selected=S.lane_ancestors(live,ids,chapter_audio=audio,guards=False)
    local=S.lane_ancestors(live,ids,chapter_audio=audio)
    declared=set().union(*(S.plans_in(effective,i,plans) for i in ids))
    need(len(declared)==1 and declared==selected&plans==local&plans and len(boundaries)<=1,
         'ambiguous source-local ordinary plan ancestry')
    pi=next(iter(declared))
    need({j for j in local if kind(j) in (C.RT.PLAN,S.RT.PLAN)}=={runtimes[pi]},'foreign local runtime ancestry')
    return pi,boundaries


def require_local_scope(m,project,ids):
    """Check exact local private producer scopes before selected tree reads."""
    from studio import scene_ordinary_plan as OP,chapter_scene_ordinary as CRO,media_authority as MA
    from studio import chapter_global_source_scope as C
    from finish import chapter_local_audio_intent as L
    chapter={C.KIND,L.KIND,C.RT.PLAN}
    if (any(st.get('run',[None,None])[1:2]==[CRO.WORKER] or
            any(o.get('kind') in chapter for o in st.get('makes',[])) for st in project.get('stages',[]))
            or any(a.get('kind') in chapter for a in getattr(m,'d',{}).get('artifacts',{}).values())):
        from studio import lineage as LN
        from finish import production_cels as PC
        try:
            pi,boundaries=_chapter_local_scope(m,project,list(ids))
        except (KeyError,TypeError,AttributeError,IndexError) as ex:
            raise Invalid('malformed registered chapter plan ancestry') from ex
        with MA.stage_scope(m,project,CRO.PLAN,CRO.declaration(CRO.PLAN,pi)):MA.active(CRO.PLAN)
        # An ordinary plan grant alone cannot authorize a shared chapter
        # scope or audio intent. Require both live, proven, witnessed records.
        for ai,ci in boundaries:
            for i,module in ((ci,C),(ai,L)):
                want=module.declaration(i)
                with MA.stage_scope(m,project,module.MODE,want):
                    MA.active(module.MODE)
                    st=next(s for s in project['stages'] if s.get('makes')==[want])
                    need(LN.proven(m,i,st),'missing current chapter source boundary receipt')
                    PC.approved(None,m,[i])
        return
    producers=[]
    for st in project.get('stages',[]):
        for module,mode in ((OP,OP.MODE),(CRO,CRO.PLAN)):
            if st.get('run')==['{py}',module.WORKER,mode]:
                producers.extend((o['id'],module,mode,o) for o in st.get('makes',[]))
    if not producers:return
    selected_ids=set(ids)
    for i in ids:
        if i in m.d['artifacts']:selected_ids.update(m._upstream(i))
    local=[(i,mod,mode,o) for i,mod,mode,o in producers if i in selected_ids]
    if local:
        need(len(local)==1,'ambiguous source-local ordinary plan ancestry')
        i,mod,mode,o=local[0]
        want=mod.declaration(i) if mod is OP else mod.declaration(mode,i)
        need(o==want,'wrong exact local source declaration')
        with MA.stage_scope(m,project,mode,want):MA.active(mode)

def chapter_projection_scope(r,runtime_pin,source,source_pin,reading_pin,plan,event):
    """Pure post-gate scope. Original canonical panel identities and documentary
    material scope are retained; projected reader is not a new reader."""
    need(r['origin']=='canonical-chapter-panels' and r['source_event']==event and
         r['normalized']==source_pin and r['reading']==reading_pin and
         r['plan']==plan and r['projection_source']==plan['source'],
         'foreign exact chapter runtime source/reader/plan')
    ensure_subset(source,r['projection_source'],r['source_units'])
    need(r['projected_reader']['recorded_as']=='fixture' and r['projected_reader']['review'] is None,
         'chapter scene projection cannot impersonate live reader')
    need(r['source_panels'] and len(set(r['source_panels']))==len(r['source_panels']) and
         [x['panel'] for x in r['source_panel_roles']]==r['source_panels'],
         'missing or foreign exact canonical chapter panel roster')
    return dict(origin=r['origin'],runtime=runtime_pin,source=source_pin,reading=reading_pin,
        chapter_source=r['source'],chapter_record=r['chapter_record'],work=r['work'],
        metric_return=r['metric_return'],source_event=event,scene=r['scene'],
        global_frames=r['global_frames'],global_native_range=r['local_native_range'],
        source_units=r['source_units'],source_panels=r['source_panels'],
        source_panel_roles=r['source_panel_roles'],source_action_map=r['source_action_map'],
        environment_binding=r['environment_binding'],environment_material_scope_sha256=r['environment_material_scope_sha256'],
        story=r['projection_source'])

def chapter_local_projection(c,m,rec,pi,si,ri=None):
    from studio import chapter_scene_ordinary as CRO,media_authority as MA
    from motion import chapter_scene_runtime as CRT
    from finish import production_cels as PC
    rid,kind=local_runtime(rec,pi)
    need(kind==CRT.PLAN and not rec[pi][1]['draft'],'exact approved chapter-local plan required')
    CRO.producer(c,pi,CRO.PLAN)
    with MA.stage_scope(m,c.project,CRO.PLAN,CRO.declaration(CRO.PLAN,pi)):
        CRO.prior(c,m,rec,pi,CRO.PLAN)
        r=CRT.read(rec,rid)['scope'];r0=r['reading']['id']
        need(r['source_panel_coverage_verified'] is True and si==r['normalized']['id'] and (ri is None or ri==r0),
             'missing current canonical chapter panel coverage or foreign normalized source')
        for k in ('source','normalized','reading','chapter_record','work','metric_return','environment_binding'):
            z=r[k];i=z['id'];need(i in rec and i in m._upstream(rid) and PC.pin(rec[i][1])==z and not rec[i][1]['draft'],'foreign current chapter projection role '+k)
        return chapter_projection_scope(r,PC.pin(rec[rid][1]),CEL.read(rec[si][0]),PC.pin(rec[si][1]),PC.pin(rec[r0][1]),CEL.read(rec[pi][0]),m.d['source']['event'])

def local_projection(c,m,rec,pi,si,ri=None):
    """Actual exact approved ordinary original source-local plan. The
    projected local story is never registered as a separate live source.
    Return exact runtime pins and local source only after current gate replay.
    """
    from motion import scene_runtime as RT
    from studio import scene_ordinary_plan as OP,media_authority as MA
    from finish import production_cels as PC
    from gateset import Ctx
    need(local_plan_record(rec,pi) and rec[pi][1]['draft'] is False,'current exact ordinary source-local plan required')
    a=rec[pi][1];rid,kind=local_runtime(rec,pi)
    if kind!=RT.PLAN:return chapter_local_projection(c,m,rec,pi,si,ri)
    hits=[st for st in c.project.get('stages',[]) if st.get('run')==['{py}',OP.WORKER,OP.MODE] and st.get('makes')==[OP.declaration(pi)]]
    need(len(hits)==1 and not hits[0].get('diagnostic'),'generic or foreign source-local plan producer refused')
    with MA.stage_scope(m,c.project,OP.MODE,OP.declaration(pi)):
        F=OP.gate(Ctx(c.root,c.project,rec[pi][0],m=m,id=pi));wait_native(bool(F) and not any(x['verdict'] in ('FAIL','NEEDS REVIEW') for x in F),'current exact source-local plan replay held')
        d=RT.read(rec,rid);r=d['scope'];r0=r['reading']['id'];need(si==r['source']['id'] and (ri is None or ri==r0) and r['source']==PC.pin(rec[si][1]) and r['reading']==PC.pin(rec[r0][1]) and r['source_event']==m.d['source']['event'],'foreign actual original source/reader or grant in local projection')
        P=CEL.read(rec[pi][0]);original=CEL.read(rec[si][0]);local=r['projection_source'];need(P==r['plan'] and P['source']==local,'current local projected source or plan differs')
        ensure_subset(original,local,r['source_units'])
        return dict(runtime=PC.pin(rec[rid][1]),source=PC.pin(rec[si][1]),reading=PC.pin(rec[r0][1]),source_event=r['source_event'],scene=r['scene'],global_frames=r['global_frames'],global_native_range=r['local_native_range'],source_units=r['source_units'],story=local)

def continuity_projection(c,m,rec,pi,si=None,ri=None):
    """Replay exact canonical local source and projected reading for the
    ordinary world department. A projected reader is never a new live
    independent reader; retain its original approved global reader pin."""
    from motion import scene_runtime as RT
    from finish import production_cels as PC
    need(local_plan_record(rec,pi),'no exact source-local ordinary plan')
    rid,kind=local_runtime(rec,pi)
    from studio import scene_ordinary_plan as OP,chapter_scene_ordinary as CRO
    mode,decl=(OP.MODE,OP.declaration(pi)) if kind==RT.PLAN else (CRO.PLAN,CRO.declaration(CRO.PLAN,pi))
    with MA.stage_scope(m,c.project,mode,decl):
        r=RT.read(rec,rid)['scope']
        source_i=r['source' if kind==RT.PLAN else 'normalized']['id'] if si is None else si
        reading_i=r['reading']['id'] if ri is None else ri
        q=local_projection(c,m,rec,pi,source_i,reading_i)
        R=r['projected_reader'];P=CEL.read(rec[pi][0])
    from plan import story
    need(not story.check_reading(R,q['story']) and story.ledger(R)==P['reader']['events'] and R.get('relations',[])==P['reader'].get('relations',[]),'foreign exact projected scene reader')
    # Its authority is the current global reader and exact OP replay above.
    scope={k:v for k,v in q.items() if k!='story'}
    return q['story'],R,scope

def ensure_subset(original,local,units):
    # Original unit IDs, bytes/offset/span metadata, and order retained. No
    # foreign source unit or edited textual alias can justify a local claim.
    need(original.get('format')==local.get('format')=='story-source-1' and original['sha256']==PLAN.sha(original['units']) and local['sha256']==PLAN.sha(local['units']),'stale source or projected source seal')
    U={u['id']:u for u in original['units']};need(len(U)==len(original['units']) and units==[u['id'] for u in local['units']] and len(set(units))==len(units) and [u for u in U if u in set(units)]==units and local['units']==[U[u] for u in units],'foreign/reordered/altered exact original source unit projection')

def local_context(ledger,rec,a,projection):
    C,values=context_values_inputs(ledger,rec,a,native_story=True)
    need(C['story']==projection['source'] and projection['runtime']['id'] in rec and pin(rec[projection['runtime']['id']][1])==projection['runtime'] and direct(rec[C['plan']['id']][1],projection['runtime']['id']), 'wrong exact selected source-local runtime projection')
    need(values['plan']['source']==projection['story'],'foreign projected local plan source')
    ensure_subset(values['story'],projection['story'],projection['source_units']);values['story']=projection['story'];native_dependencies(C,rec)
    out=numeric_context_values(values);clock=out[1];lo,hi=projection['global_native_range'];need(hi-lo==clock.terminal_i,'local native clock differs from exact original scene interval');return out

def scoped(v,span,end):
    if isinstance(v,dict) and 'i' in v:
        i=v['i']
        if type(i) is int:i=[i,i]
        need(isinstance(i,list) and len(i)==2 and all(type(x) is int for x in i) and 0<=i[0]<=i[1]<=end,'invalid authored native scope')
        return i
    return span
def slots(payload,end,shots):
    fmt=payload.get('format');need(fmt in ROOTFIELDS,'unsupported authored target format')
    required,header=ROOTFIELDS[fmt]
    need(set(payload)<=required,'unknown authored target fields')
    result={};missing=[('/'+k,'missing required field') for k in sorted(required-set(payload))]
    def leaf(path,value,span):
        need(len(result)<MAX_FIELDS,'source proof field budget exceeded')
        result[path]=dict(path=path,scope=list(span),value_sha256=digest(value))
    def walk(v,path,span):
        span=scoped(v,span,end)
        if fmt in ('wind-authoring-1','wind-adapter-contract-1') and path.startswith('/gusts/') and isinstance(v,dict) and 'at_i' in v:
            k=v['at_i'];need(type(k) is int and 1<=k<=end,'invalid authored gust native transition')
            # Gust is one exact native interpolation interval, not an
            # all-scene field claim. Do not give later source a wider horizon.
            span=[k-1,k]
        if isinstance(v,dict) and v:
            if path.startswith('/shots/') and v.get('id') in shots:span=shots[v['id']]
            for k,x in sorted(v.items()):
                q=path+'/'+esc(k)
                if k=='samples' and isinstance(x,list) and x and all(isinstance(y,dict) and type(y.get('i')) is int for y in x):
                    ticks=[r['i'] for r in x];need(ticks==sorted(set(ticks)) and 0<=ticks[0]<=ticks[-1]<=end,'invalid sampled field clock')
                    # Whole exact typed series is one obligation; no individual
                    # sample can be omitted or edited under the same digest.
                    leaf(q,x,[ticks[0],ticks[-1]])
                else:walk(x,q,span)
        elif isinstance(v,list) and any(isinstance(x,dict) for x in v):
            for i,x in enumerate(v):walk(x,path+'/'+str(i),span)
        else:leaf(path,v,span)
    for k in sorted(set(payload)-header):walk(payload[k],'/'+esc(k),[0,end])
    return result,missing

def completeness(d,S,P,clock):
    """Unwaivable missing authoring/coverage; structural kernels still judge physics."""
    bad=[];fmt=d['format'];end=clock.terminal_i
    def miss(path,msg):bad.append((path,msg))
    def fields(path,row,want):
        if not isinstance(row,dict):miss(path,'missing typed record');return
        for k in sorted(set(want)-set(row)):miss(path+'/'+k,'missing required field')
    if fmt=='world-directives-1':
        cast={p['id'] for p in S['people']};props={p['id'] for p in S['things']};objects={p['id'] for p in S['objects']}
        actors=d.get('actors',{});things=d.get('props',{});air=d.get('air')
        need(isinstance(actors,dict) and isinstance(things,dict) and set(actors)<=cast and set(things)<=props,'foreign directive actor/prop')
        for w in sorted(cast):
            rows=actors.get(w)
            if not isinstance(rows,list) or not rows:miss('/actors/'+esc(w),'missing actor directive');continue
            timeline=PW.intervals(rows,clock,w)
            # Current authored stage solver only admits all-present cast; any
            # future lifecycle adapter must provide exact native presence.
            presence=P['presence'].get(w,[]);rate=clock.hz/export_rate(P['timing']['hz']);present=set()
            for p in presence:
                if p['state']=='present':
                    a,b=[int(v*rate) for v in p['f']];present.update(range(a,b+(b==end)))
            if any((timeline[k] is not None)!=(k in present) for k in range(end+1)):miss('/actors/'+esc(w),'incomplete or foreign present actor spans')
            for j,q in enumerate(rows):fields(f'/actors/{esc(w)}/{j}',q,('i','condition','intent','attention','breathing','source'))
        for w in sorted(props):fields('/props/'+esc(w),things.get(w),('source','max_speed_mps','attachments'))
        fields('/air',air,('source','scope','entities','coverage','gravity_mps2','field'))
        if isinstance(air,dict) and all(k in air for k in ('scope','entities','coverage','field')):
            scope=PW.roster(air['scope'],'source effect scope');entity=PW.roster(air['entities'],'source entities');coverage=PW.roster(air['coverage'],'effect coverage')
            if set(scope)!=set(entity) or not scope:miss('/air/scope','missing/foreign air entities or empty roster')
            if set(coverage)!=cast|props|objects:miss('/air/coverage','incomplete cast/prop/set effect inventory')
            for j,e in enumerate(air['entities']):
                mode=e.get('mode');req={'tether':{'anchor','mass_kg','drag_kg_s','length_m','rest_world','stiffness_N_m','damping_kg_s','initial_tip_offset_m','initial_tip_velocity_mps','exposure'},'free':{'mass_kg','drag_kg_s','initial_position_m','initial_velocity_mps','settle_surface','exposure'},'rigid':{'position_m'}}.get(mode)
                if req is None:miss(f'/air/entities/{j}','unsupported material mode')
                else:fields(f'/air/entities/{j}',e,req|{'id','kind','mode','material_source'})
            f=air['field']
            if not isinstance(f,dict) or not f.get('samples'):miss('/air/field','missing independent field samples')
    elif fmt=='background-layout-1':
        for j,r in enumerate(d.get('locations',[])):
            fields(f'/locations/{j}',r,('id','palette','sky','states'))
            states=r.get('states',[])
            if [q.get('i') for q in states]!=list(range(end+1)):miss(f'/locations/{j}/states','incomplete native environment state track')
        if not d.get('locations'):miss('/locations','missing independent location inventory')
        for j,r in enumerate(d.get('objects',[])):fields(f'/objects/{j}',r,('id','location','role'))
        for j,r in enumerate(d.get('shots',[])):fields(f'/shots/{j}',r,('id','location'))
        for j,r in enumerate(d.get('anchors',[])):fields(f'/anchors/{j}',r,('id','surface','local'))
    elif fmt=='actor-state-plan-1':
        if {q.get('id') for q in d.get('cast',[])}!={q['id'] for q in S['people']}:miss('/cast','incomplete independent stage cast')
        for j,r in enumerate(d.get('cast',[])):
            fields(f'/cast/{j}',r,('id','role','lifecycle','states'))
            for k,q in enumerate(r.get('states',[])):fields(f'/cast/{j}/states/{k}',q,('i','id','state','condition','conscious','intent','attention','posture','action','source'))
    elif fmt=='air-roster-1':
        if not d.get('entities'):miss('/entities','empty material roster requires independent evidence')
        for j,r in enumerate(d.get('entities',[])):fields(f'/entities/{j}',r,('id','kind','mode','source','source_sha256'))
    elif fmt=='motion3-air-1':
        if not d.get('entities'):miss('/entities','empty material spec requires independent evidence')
        if not isinstance(d.get('field'),dict) or not d['field'].get('samples'):miss('/field','missing authored field samples')
    return bad

def explicit_air_null(payload,path):
    """A signed exact authored absence is not an unknown material value.
    Only the actual non-tether anchor and free no-surface cases supported
    by the native AIR kernel qualify; all other nulls retain HOLD.
    """
    if payload.get('format')!='world-directives-1':return False
    b=path.split('/')
    if len(b)!=5 or b[1]!='air' or b[2] not in ('scope','entities') or not b[3].isdigit():return False
    row=pointer(payload,'/'.join(b[:-1]))
    if b[4]=='anchor':return row.get('mode') in ('free','rigid') and row.get('anchor') is None
    return b[2]=='entities' and b[4]=='settle_surface' and row.get('mode')=='free' and row.get('settle_surface') is None and text(row.get('no_surface_reason'))

def quote(values,first,by,unit,span,quote,scope):
    need(unit in by and unit in first and first[unit]<=scope[0],'source unit is excluded, not shown yet, or future')
    t=by[unit]['text'];need(isinstance(span,list) and len(span)==2 and all(type(v) is int for v in span) and 0<=span[0]<span[1]<=len(t)
         and text(quote) and t[span[0]:span[1]]==quote,'source quote/span is not exact current source')
def field_units(path,value):
    """Exact unit convention for the typed field, not arbitrary source prose."""
    k=path.rsplit('/',1)[-1]
    if k in ('i','window','cuts','at_i'):return 'native-sample'
    if k=='samples':return 'typed-native-series'
    if k.endswith('_mps2'):return 'm/s^2'
    if k.endswith('_mps') or k=='speed':return 'm/s'
    if k.endswith('_kg_s'):return 'kg/s'
    if k.endswith('_N_m'):return 'N/m'
    if k.endswith('_kg'):return 'kg'
    if k.endswith('_m') or k=='local':return 'm'
    if k in ('rest_world','direction','factor'):return 'dimensionless'
    if '/palette/' in path:return 'RGB8'
    if type(value) is bool:return 'boolean'
    if isinstance(value,str):return 'text'
    if type(value) in (int,float):return 'schema-defined-number'
    return 'typed-json'

def approval_evidence(ledger,private_scope_sha256=None):
    # An original input must be signed before its own source grant. Preserve
    # its exact evidence. A later private response also signs the current
    # grant, target and ordered pins via the intake's rebuilt subject digest.
    unsigned={k:v for k,v in ledger.items() if k!='approval'}
    if private_scope_sha256 is None:return digest(unsigned)
    from studio import production_contract as PC
    need(ledger.get('format')==NATIVE_FORMAT and PC.hash_ok(private_scope_sha256),
         'exact current native private directive subject required')
    return digest(dict(private_scope_sha256=private_scope_sha256,ledger=unsigned))

def approval_facts(ledger,*,private_scope_sha256=None):
    r=ledger['raw']
    out=dict(action='approve-world-source-evidence',artifact=r['id'],version=r['version'],fingerprint=r['fp'],sha256=r['sha256'],
                gate='source-proof',rule_version=RULES,unit='typed-world-fields',units=[x['path'] for x in ledger['claims']],decision='source-proof-approved',
                evidence=approval_evidence(ledger,private_scope_sha256))
    if ledger.get('format')==NATIVE_FORMAT:out['project']=ledger['project_identity']['project']
    return out
def literal(value,quote_text):
    if isinstance(value,str):return value==quote_text
    try:return same(value,json.loads(quote_text))
    except ValueError:return False

def native_context(c,m,rec,a,d):
    from studio import source_normalization as SN
    from finish import production_cels as PC
    from gateset import Ctx
    C=d['context'];p=C['plan']['id'];st=C['story']['id']
    require_local_scope(m,c.project,[p]);need(all(z.get('draft') is False for _,z in rec.values()),'draft lineage cannot supply native source proof')
    wait_native(m.source_ok(),'current signed owner source grant required')
    need(d['project_identity']==m.source_scope()['identity'],'native source ledger from foreign physical project scope')
    _,r=selected(rec,d['reading'],{SN.READING},'canonical independent reading')
    ri=r['id'];need(direct(a,ri) and direct(r,st),'native source ledger reading not exact selected normalized source ancestor')
    projection=local_projection(c,m,rec,p,st,ri) if local_plan_record(rec,p) else None
    if projection is None:
        need(direct(rec[p][1],ri),'native source ledger reading not exact selected plan ancestor')
        need([i for i in PC.selected(rec[p][1]) if rec[i][1]['kind']==SN.SOURCE]==[st] and [i for i in PC.selected(rec[p][1]) if rec[i][1]['kind']==SN.READING]==[ri],'native plan has foreign or ambiguous selected source/reading')
    # Raw and independent reader accountability are rederived by existing
    # actual normalizer gates; current whole plan/stage/motion witnesses remain
    # mandatory. A byte-identical raw data alias is not a story-source.
    ids=[C[k]['id'] for k in ('story','plan','stage','motion') if k in C]+[ri]
    PC.approved(c,m,ids)
    for i,fn in ((st,SN.source_gate),(ri,SN.reading_gate)):
        f=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
        need(f and all(q['verdict']=='PASS' for q in f),'actual independent normalized source/reading replay failed '+i)
    return ri,projection

def wait_native(ok,msg):
    if not ok:raise Hold(msg)

def inspect_ledger(c,m,rec,a,d,packet=None):
    if d.get('format')==NATIVE_FORMAT:
        need(packet is not None and a.get('draft') is False,'native source proof requires distinct ordinary signed packet adoption')
    return _inspect_fields(c,m,rec,a,d,packet)

def _inspect_fields(c,m,rec,a,d,packet,*,private_scope_sha256=None):
    """Shared claim validation. An intake may check its own prospective bytes
    before registration. Only inspect_ledger admits a registered packet."""
    native=d.get('format')==NATIVE_FORMAT
    need(private_scope_sha256 is None or (native and packet is None),
         'a registered ledger cannot supply its own review scope')
    base={'format','raw','context','author','claims','approval'}
    need(set(d)==base|({'project_identity','reading'} if native else set()) and d['format'] in (FORMAT,NATIVE_FORMAT) and text(d['author']) and isinstance(d['claims'],list),'invalid source ledger format')
    # Never select legacy raw-alias path for a canonical typed plan, even if
    # a data file contains byte-identical normalized story JSON.
    pi=d['context']['plan']['id'];planrec=rec[pi][1]
    is_native=local_plan_record(rec,pi) or any(rec[j['id']][1]['kind'] in ('story-source','story-reading') for j in planrec['parents'])
    need(native==is_native,'canonical typed plan requires native source ledger and exact normalized story/reading, legacy data alias refused')
    reading=None;projection=None
    if native:
        from studio import typed_directive_intake as intake
        if packet is None:
            need(a.get('kind')==intake.KIND and a.get('draft') is False and a['id'] not in rec
                 and intake.PC.hash_ok(private_scope_sha256),'private directive response preflight only')
        else:
            _,pr=selected(rec,pin(rec[packet][1]),{'data',intake.KIND},'independent signed packet')
            need(a.get('draft') is False and direct(a,packet),'native source proof packet not selected')
            if pr['kind']==intake.KIND:
                private_scope_sha256=intake.require_packet(m,c,rec,a,packet,d)
                need(intake.PC.hash_ok(private_scope_sha256),'current registered directive subject required')
            need(same(CEL.read(rec[packet][0]),d),'native source proof packet differs')
        reading,projection=native_context(c,m,rec,a,d)
    rawpath,rawa=selected(rec,d['raw'],{'data','wind-source','wind-contract','wind-authoring'},'raw authored target')
    require_direct(a,[rawa['id']],'raw authored candidate')
    payload=CEL.read(rawpath);values,clock,by,first,shots=(local_context(d,rec,a,projection) if projection is not None else context(d,rec,a,native_story=native));P=values['plan'];S=values['stage']
    need(payload.get('format') in ROOTFIELDS,'unsupported source ledger target')
    if payload['format']=='world-directives-1':
        need(payload.get('plan_sha256')==d['context']['plan']['sha256'] and payload.get('stage_sha256')==d['context']['stage']['sha256'],'authored directive plan/stage hash differs')
    if payload['format'] in ('wind-adapter-contract-1','wind-authoring-1'):
        need('motion' in d['context'] and payload.get('motion_sha256')==WIND.digest(values['motion']),'wind contract motion mismatch')
    expected,missing=slots(payload,clock.terminal_i,shots);missing+=completeness(payload,S,P,clock)
    claims={};used={rawa['id'],*[r['id'] for r in d['context'].values()]};owner=False;verified_design=set()
    if native:
        used.add(reading)
        if packet is not None:used.add(packet)
    source_pins=set();independent_checked=set()
    for r in d['claims']:
        need(set(r)=={'path','scope','value_sha256','relation','evidence'} and r['path'] in expected and r['path'] not in claims,'foreign/duplicate authored field claim')
        want=expected[r['path']];need(r['scope']==want['scope'] and r['value_sha256']==want['value_sha256'],'claim scope or typed value differs')
        value=pointer(payload,r['path']);E=r['evidence'];ref=E.get('artifact') or {};relation=r['relation']
        ep,ea=selected(rec,ref,{'data','character-sheet','asset-catalog'}|({'story-source'} if native else set()),'field evidence')
        need(ea['id']!=rawa['id'] and ea['id']!=a['id'] and direct(a,ea['id']),'source is not independent registered direct evidence')
        if ea['id'] not in independent_checked:
            ancestors=PG._closure(m,ea['id'],PG._declared(c))
            need(rawa['id'] not in ancestors,'evidence depends on target candidate')
            independent_checked.add(ea['id'])
        used.add(ea['id']);source_pins.add(ea['sha256'])
        unit=E.get('unit');need(unit in first and first[unit]<=want['scope'][0],'future/excluded/wrong chapter source unit')
        if relation=='source-quote':
            need(set(E)=={'artifact','unit','span','quote'} and ea['id']==d['context']['story']['id'],'quote is not the independently registered story source')
            quote(values,first,by,unit,E['span'],E['quote'],want['scope'])
            need(literal(value,E['quote']),'observed quote does not literally support typed value; use explicitly authored inference')
        elif relation=='panel-description':
            need(set(E)=={'artifact','unit','pointer'} and ea['kind']=='data' and by[unit].get('kind')=='panel' and by[unit].get('record_sha256')==ea['sha256'],'source analysis is not exact current panel record')
            need(same(pointer(CEL.read(ep),E['pointer']),value),'panel description field differs from authored value')
        elif relation=='approved-design':
            need(set(E)=={'artifact','unit','pointer'} and ea['kind'] in ('character-sheet','asset-catalog'),'wrong approved design evidence type')
            v=CEL.read(ep);sourcepath=E['pointer']
            allow=('/palette/','/costume/') if ea['kind']=='character-sheet' else ('/materials/','/body/','/states/','/props/')
            need(any(sourcepath.startswith(k) for k in allow),'not a design/material fact')
            if ea['id'] not in verified_design:
                if ea['kind']=='character-sheet':need(c.found(ea['id'],'character-sheet')=='PASS','approved design lacks current exact witness')
                else:
                    from gateset import Ctx
                    F=PG.catalog(Ctx(c.root,c.project,ep,m=m,id=ea['id']))
                    need(F and all(x['verdict']=='PASS' for x in F),'approved material catalog lacks exact signed/witnessed proof')
                verified_design.add(ea['id'])
            need(same(pointer(v,sourcepath),value),'approved design field differs')
            # The material belongs to the precise actor, not another valid sheet.
            bits=r['path'].split('/')
            who=bits[2].replace('~1','/').replace('~0','~') if len(bits)>2 and bits[1]=='actors' else None
            if len(bits)>3 and bits[1]=='air' and bits[2] in ('entities','scope'):
                who=(pointer(payload,'/'+'/'.join(bits[1:4])).get('anchor') or {}).get('actor')
            need(who is not None and who==v.get('actor',v.get('character')),'approved design material has no exact same-actor owner')
        elif relation=='engineering-assumption':
            owner=True
            need(set(E)=={'artifact','unit','claim'} and ea['kind']=='data','wrong engineering assumption evidence')
            s=CEL.read(ep)
            need(set(s)=={'format','story','author','claims'} and s['format']==ASSUMPTION and same(s['story'],d['context']['story']) and text(s['author']),'bad independent authored assumption artifact')
            A={q['id']:q for q in s['claims']};need(len(A)==len(s['claims']) and E['claim'] in A,'missing/duplicate exact engineering claim')
            q=A[E['claim']]
            need(set(q)=={'id','path','scope','value','method','units','reason','unit','span','quote'} and q['path']==r['path'] and q['scope']==r['scope'] and same(q['value'],value)
                 and q['unit']==unit and q['method'] in ('engineering-model','author-choice','known-fixture') and q['units']==field_units(r['path'],value) and text(q['reason']),'assumption not independently scoped to this exact field/value')
            quote(values,first,by,unit,q['span'],q['quote'],want['scope'])
            if q['method']=='known-fixture':missing.append((r['path'],'synthetic fixture evidence only'))
        elif relation=='artifact-hash':
            owner=True
            need(set(E)=={'artifact','unit'} and r['path'].endswith('/source_sha256') and value==ea['sha256'] and ea['kind'] in ('data','character-sheet','asset-catalog'),'artifact hash does not identify this exact source')
            if ea['kind']=='data':
                ev=CEL.read(ep)
                need((ev.get('format')==ASSUMPTION and same(ev.get('story'),d['context']['story'])) or
                     (by[unit].get('kind')=='panel' and by[unit].get('record_sha256')==ea['sha256']),'material source hash is not a current independent assumption or description')
            elif ea['id'] not in verified_design:
                if ea['kind']=='character-sheet':need(c.found(ea['id'],'character-sheet')=='PASS','material hash lacks current approved sheet witness')
                else:
                    from gateset import Ctx
                    F=PG.catalog(Ctx(c.root,c.project,ep,m=m,id=ea['id']))
                    need(F and all(x['verdict']=='PASS' for x in F),'material hash lacks current approved catalog witness')
                verified_design.add(ea['id'])
        else:raise Invalid('unsupported source evidence relation')
        if (value is None and not explicit_air_null(payload,r['path'])) or isinstance(value,str) and (not text(value) or value.strip().lower() in ('unknown','not stated','unresolved')):missing.append((r['path'],'null/unknown value is not source proof'))
        if r['path'].endswith('/fixture') and value is True:missing.append((r['path'],'fixture is not production source evidence'))
        claims[r['path']]=r
    # Actual material inventory source hashes cannot be arbitrary typed strings.
    if payload.get('format')=='world-directives-1' and isinstance(payload.get('air'),dict):
        for j,q in enumerate(payload['air'].get('scope',[])):
            path=f'/air/scope/{j}/source_sha256'
            if q.get('source_sha256') not in source_pins or claims.get(path,{}).get('relation')!='artifact-hash':missing.append((path,'material source not an exact independent registered artifact'))
    missing += [(k,'uncovered authored field') for k in sorted(set(expected)-set(claims))]
    need(used=={r['id'] for r in a['parents'] if rec[r['id']][1]['kind']!='code'},'unused/foreign ledger evidence parent')
    sig=d['approval']
    if sig is None:missing.append(('approval','missing independent source approval'))
    else:
        from common import signature_problem,SG
        facts=approval_facts(d,private_scope_sha256=private_scope_sha256);form=SG.facts(**facts)
        need(isinstance(sig,dict) and set(sig)==set(SG.FORM)|{'sig'} and all(same(sig.get(k),v) for k,v in form.items() if k not in ('signer','key_id','event','time')),'stale/foreign source approval facts')
        need(sig.get('signer')!=d['author'],'source evidence author cannot approve own ledger')
        role='owner' if owner else 'reviewer'
        events=m.ledger()
        need(not signature_problem(sig,role,m.trust,dict(events) if native and packet is None else events),'invalid independent source approval or role')
        if native:need(SG.verify({k:v for k,v in sig.items() if k!='sig'},sig['sig'],m.trust,role)==role,'native source approval requires exact enrolled role, not owner acting as independent reviewer')
    return dict(ledger=d,raw=rawa,expected=expected,claims=claims,missing=missing,source_count=len(source_pins),owner_required=owner)

def declaration(mode,i):
    from finish import production_cels as PC
    need(mode==MODE and PC.AD.ident(i),'exact native WSP adoption mode')
    return dict(id=i,kind=KIND,path=PATH)

def stage_declared(c,a):
    from studio import role_output as RO
    hits=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and hits[0].get('diagnostic',False) is False and hits[0].get('run')==['{py}',WORKER,MODE] and len(hits[0].get('makes',[]))==1 and RO.matches(hits[0]['makes'][0],declaration(MODE,a['id'])),'native WSP ledger requires exact trusted signed-packet adoption')
    return hits[0]

def packet_input(rec,ids):
    from studio import typed_directive_intake as intake
    hits=[]
    for i in ids:
        p,a=rec[i]
        if a['kind']==intake.KIND:
            hits.append(i)
            continue
        if a['kind']!='data' or p.suffix.lower()!='.json':continue
        d=CEL.read(p)
        if isinstance(d,dict) and d.get('format')==NATIVE_FORMAT:hits.append(i)
    need(len(hits)==1,'exact one selected independently signed native WSP packet')
    return hits[0]

def exact_wsp_guards(m,rec,selected,guards):
    from motion import grounded_turn_force_authority as GTRF
    # Native source-ledger procurement can precede movement. The actual
    # world/wind consumers separately require exact motion context; a
    # pre-motion source ledger cannot attest to a measured turn.
    if any(rec[i][1]['kind']=='motion' for i in selected):
        qualified=GTRF.frontier_qualification_guards(m,selected,guards)
    else:
        need(not any(rec[i][1]['kind']==GTRF.KIND for i in guards),'turn qualification requires direct actual native motion')
        qualified=()
    need(not [i for i in guards if rec[i][1]['kind']!='code' and i not in qualified],'foreign non-code source ledger guard')
    return qualified

def ledger_inspect(c):
    from studio import source_normalization as SN
    from finish import production_cels as PC
    require_local_scope(c.m,c.project,[c.id]);m,rec,a,p=assert_live(c,KIND);d=CEL.read(p);packet=None
    if d.get('format')==NATIVE_FORMAT:
        st=stage_declared(c,a);s=PC.selected(a)
        need(set(st['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} ,'native WSP direct scope/guard mismatch')
        exact_wsp_guards(m,rec,s,PC.guarded(a))
        packet=packet_input(rec,s)
        need(Path(rec[packet][0]).read_bytes()==p.read_bytes(),'typed native WSP ledger is not byte-identical signed packet adoption')
    out=inspect_ledger(c,m,rec,a,d,packet)
    unchanged(c,m,rec)
    if packet:
        # Preserve actual independent signed event replay protection.
        now=Manifest(m.path,project=m.project,trust=m.trust)
        wait_native(now.source_ok() and now.d['source']==m.d['source'],'exact source grant changed during native WSP replay')
        SN._merge_ledger(c,m)
    return out

def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,mode,code_only=True):
    from finish import production_cels as PC,production_cel_worker as CW
    from motion import worker as MW
    from studio import source_normalization as SN,role_output as RO
    need(mode==MODE and type(code_only) is bool,'exact native WSP mode')
    if code_only:
        need(output is None,'code-only cannot write source ledger');return dict(mode=mode,production_release=False)
    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong native WSP output declaration')
    require_local_scope(m,project,selected_ids);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected_ids,guards)
    st=stage_declared(c,declared);need(set(st['inputs'])=={i for i in selected_ids if rec[i][1]['kind']!='code'} ,'wrong exact native WSP selected roles')
    exact_wsp_guards(live,rec,selected_ids,guards)
    PC.approved(c,live,[*selected_ids,*guards]);packet=packet_input(rec,selected_ids);raw=Path(rec[packet][0]).read_bytes();d=CEL.read(rec[packet][0])
    a=dict(id=declared['id'],draft=False,parents=[{'id':i} for i in selected_ids])
    proof=inspect_ledger(c,live,rec,a,d,packet);wait_native(not proof['missing'],'independent native WSP claims/signature incomplete')
    CW.snapshot_same(live,c,rec,selected_ids,guards);MW.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now=CW.snapshot_same(live,c,rec,selected_ids,guards);wait_native(now.d['source']==live.d['source'],'source grant changed during signed WSP staging')
        need(MW.sha(f.read_bytes())==MW.sha(raw),'staged native WSP packet changed')
        live.keep_events()
    except Exception:
        if f.is_file() and not f.is_symlink() and MW.sha(f.read_bytes())==MW.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':MW.sha(raw)},physical_verified=False,visual_verified=False,production_release=False)

def authored(c,m,rec,a,p):
    if a['kind']=='background-layout' and any(rec[q['id']][1]['kind']=='background-layout-authoring-result' for q in a['parents']):
        from world import native_layout_authoring as NLA
        return NLA.authored(c,m,rec,a,p)
    ids=[q['id'] for q in a['parents'] if rec[q['id']][1]['kind']==KIND]
    if not ids:raise Hold('missing independent signed world-source-evidence ledger')
    need(len(ids)==1,'ambiguous authored source proof ledger')
    from gateset import Ctx
    lid=ids[0];lp,_=rec[lid]
    out=ledger_inspect(Ctx(c.root,c.project,lp,m=m,id=lid))
    raw=out['raw'];need(direct(a,raw['id']) and a['sha256']==raw['sha256'],'typed authored target is not exact immutable reviewed raw copy')
    payload=CEL.read(p)
    need(TARGETS[a['kind']]==payload.get('format'),'wrong authored target format for kind')
    C=out['ledger']['context']
    if a['kind'] in ('world-directives','actor-state-plan','air-spec','air-roster'):
        require_direct(a,[C['plan']['id'],C['stage']['id']],'authored world source roots')
    if a['kind']=='world-directives':
        from world import approved_continuity_compile as ACC
        if out['ledger']['format']==NATIVE_FORMAT:
            from world import approved_world_directives as AWD
            hits=[st for st in c.project.get('stages',[]) if a['id'] in [o['id'] for o in st.get('makes',[])]]
            need(len(hits)==1 and hits[0].get('diagnostic',False) is False and hits[0].get('run')==['{py}',AWD.WORKER,AWD.MODE] and hits[0]['makes']==[AWD.declaration(AWD.MODE,a['id'])],'exact native approved directive adoption coordinator required')
            need('motion' in C and direct(a,C['motion']['id']),'native world directive must select exact signed motion')
        ACC.check_directives(c,m,rec,a,p)
    if a['kind']=='background-layout':
        need('motion' in C,'background layout must bind exact numeric motion')
        require_direct(a,[C['motion']['id']],'background layout motion')
        b=payload['parents'];need(b.get('motion')=={k:C['motion'][k] for k in ('id','version','sha256')},'background layout proof is for another movement')
        for role,kind in [('camera','camera'),('plan','picture-plan')]:
            j=one(a,rec,kind);z=rec[j][1]
            need(b.get(role)=={k:z[k] for k in ('id','version','sha256')},'background layout '+role+' binding differs')
            require_direct(z,[C['motion']['id']],'background '+role+' motion')
    return out

def derived(c,m,rec,a,p):
    if a.get('draft') is False:
        from world import approved_world_compile as AWC
        return AWC.approved_replay(c,m,rec,a,p)
    from gateset import Ctx
    ids={k:one(a,rec,kind) for k,kind in [('plan','plan-2'),('stage','stage'),('directives','world-directives')]}
    mo=[r['id'] for r in a['parents'] if rec[r['id']][1]['kind']=='motion'];need(len(mo)<=1,'ambiguous motion input')
    if mo:ids['motion']=mo[0]
    q,b=rec[ids['directives']];source=authored(Ctx(c.root,c.project,q,m=m,id=b['id']),m,rec,b,q)
    C=source['ledger']['context']
    need(all(ids[k]==C[k]['id'] for k in ('plan','stage')) and ('motion' not in C or ids.get('motion')==C['motion']['id']),'derived world source scope differs from upstream approved evidence')
    raw={k:rec[i][0].read_bytes() for k,i in ids.items()};pins={k:rec[i][1]['sha256'] for k,i in ids.items()}
    d=PW.compile_world(raw['plan'],raw['stage'],raw['directives'],pins,motion_bytes=raw.get('motion'),diagnostic=True)
    outputs=PW.serialized_outputs(d);need(p.read_bytes()==outputs[DERIVED[a['kind']]],'derived world output differs from current source/compiler')
    return source

def wind(c,m,rec,a,p):
    from gateset import Ctx
    mi=one(a,rec,'motion');wi,w=data_format(a,rec,'wind-1',{'data','wind-source'});ci,contract=data_format(a,rec,WIND.CONTRACT,{'data','wind-contract'});pi,pinrecord=data_format(a,rec,'wind-adapter-pin-1',{'data','wind-pin'})
    actual=WIND.adapt(CEL.read(rec[mi][0]),rec[wi][0].read_bytes(),pinrecord['pin'],contract)
    need(same(actual,CEL.read(p)),'wind field differs from exact registered adapter')
    ls=[r['id'] for r in a['parents'] if rec[r['id']][1]['kind']==KIND]
    if not ls:raise Hold('missing independent wind source and transition proof ledgers')
    found={}
    for j in ls:
        out=ledger_inspect(Ctx(c.root,c.project,rec[j][0],m=m,id=j));rid=out['raw']['id']
        need(rid not in found,'duplicate wind evidence target')
        need(out['ledger']['context'].get('motion')==pin(rec[mi][1]),'wind proof for another native movement')
        found[rid]=out
    # Preferred current worker: source velocity derives from exact air-spec;
    # only the independently authored transition contract needs its own ledger.
    au=[r['id'] for r in a['parents'] if rec[r['id']][1]['kind'] in ('data','wind-authoring') and rec[r['id']][0].suffix=='.json' and CEL.read(rec[r['id']][0]).get('format')=='wind-authoring-1']
    if au:
        need(len(au)==1 and set(found)=={au[0]},'wind worker needs exactly its authored transition ledger')
        ai=au[0];A=CEL.read(rec[ai][0]);si=one(a,rec,'air-spec');sp,sa=rec[si];spec=CEL.read(sp)
        M=CEL.read(rec[mi][0]);need(A.get('motion_sha256')==WIND.digest(M) and A.get('field_sha256')==WIND.digest(spec['field']),'wind authoring binds foreign motion/field')
        need(contract['source']['commit']==A['commit'] and all(same(A[k],contract[k]) for k in ('events','gusts','ramps')),'wind contract differs from approved transition facts')
        need(contract['source']['id']==wi and contract['source']['version']==str(rec[wi][1]['version']) and contract['source']['sha256']==rec[wi][1]['sha256'],'derived wind source identity/version changed')
        for x,y in zip(spec['field']['samples'],actual['samples']):
            need(x['i']==y['i'] and WIND.norm(WIND.sub(x['velocity_mps'],y['velocity_mps']))<=WIND.RAMP_TOL*max(1.,WIND.norm(x['velocity_mps'])),'derived wind samples differ from authored AIR field')
        need(len(spec['field']['samples'])==len(actual['samples']),'derived wind field sample count differs')
        cc=Ctx(c.root,c.project,sp,m=m,id=si)
        if any(rec[v['id']][1]['kind']==KIND for v in sa['parents']):src=authored(cc,m,rec,sa,sp)
        elif any(rec[v['id']][1]['kind']=='world-directives' for v in sa['parents']):src=derived(cc,m,rec,sa,sp)
        else:raise Hold('AIR source proof missing for derived wind field')
        need(same(src['ledger']['context'],found[ai]['ledger']['context']) or all(src['ledger']['context'].get(k)==found[ai]['ledger']['context'].get(k) for k in ('story','plan','stage')),'AIR and wind transition source context differ')
        return dict(expected={**{'air:'+k:v for k,v in src['expected'].items()},**{'transition:'+k:v for k,v in found[ai]['expected'].items()}},missing=src['missing']+found[ai]['missing'])
    need(set(found)=={wi,ci} and same(found[wi]['ledger']['context'],found[ci]['ledger']['context']),'missing exact raw wind source/contract ledger or scope differs')
    return dict(expected={j+':'+x:v for j,o in found.items() for x,v in o['expected'].items()},missing=[v for o in found.values() for v in o['missing']])

def row(c,r,v,msg,units,kind='measured'):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=r,verdict=v,entity=c.id,unit='field',units=units if v=='PASS' else [],missing=[] if v=='PASS' else units,shot=a.get('shot') or 'all',frames=a.get('frames'),
        observed=msg[:500],expected='exact scoped independent source/material facts or explicitly signed assumptions; no physical visual approval',
        evidence=dict(kind=kind,source='current registered raw source and canonical signed scope',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='world/source_proof.py',checker_version=RULES))
def result(c,mode):
    from finish import production_cels as PC
    try:
        require_local_scope(c.m,c.project,[c.id]);qualified=False;wind_qualified=False
        if mode=='ledger':out=ledger_inspect(c)
        else:
            m,rec,a,p=assert_live(c)
            if a['kind']=='wind-field':
                from world import approved_wind as AW
                # Only actual selected approved source successors, never a
                # relabelled diagnostic artifact or an ordinary numeric pin.
                srcs=[j['id'] for j in a['parents'] if rec[j['id']][1]['kind']=='wind-source']
                if a.get('draft') is False and len(srcs)==1 and AW.source_stage_present(c,rec[srcs[0]][1],'wind-source'):
                    out=AW.field_replay(c,m,rec,a,p);wind_qualified=True
                else:out=wind(c,m,rec,a,p)
            elif a['kind'] in DERIVED and not any(rec[r['id']][1]['kind']==KIND for r in a['parents']):
                if not any(rec[r['id']][1]['kind']=='world-directives' for r in a['parents']):raise Hold('missing typed authored directive source proof')
                out=derived(c,m,rec,a,p);qualified=a.get('draft') is False
            else:
                need(a['kind'] in TARGETS,'unsupported source proof target kind');out=authored(c,m,rec,a,p)
            unchanged(c,m,rec)
        missing=out['missing'];units=sorted(out['expected'])
        if missing:
            return [row(c,'WSP-01','NEEDS REVIEW',f'{len(missing)} source evidence gaps: '+str(missing[:4]),[k for k,v in missing],'declared')]
        rows=[row(c,'WSP-01','PASS',f'{len(units)} exact scoped authored source/approved engineering fields, no physical or visual approval',units)]
        if wind_qualified:rows.append(row(c,'WSP-04','PASS','exact current independently approved wind source transitions and actual AIR numeric replay; physical force/material and visual review remain independently owed',[c.id],'measured'))
        if qualified:
            f=row(c,'WSP-03','PASS','current exact approved source/material inventory and native numeric compiler replay; physical material and visual measurements remain owed',[c.id],'measured');f['evidence']['downstream_review']=out['numeric_review'];rows.append(f)
        if mode!='ledger' and c.m.d['artifacts'][c.id]['kind'] in (set(DERIVED)|{'wind-field'}) and not (qualified or wind_qualified):
            rows.append(row(c,'WSP-02','NEEDS REVIEW','derived diagnostic compiler/field: source provenance is not measured physical or visual approval',[c.id],'declared'))
        return rows
    except (Hold,PC.Hold,MA.Refused) as e:return [row(c,'WSP-01','NEEDS REVIEW',str(e),[c.id],'declared')]
    except (Exception,SystemExit) as e:return [row(c,'WSP-01','FAIL',str(e),[c.id])]
def ledger_gate(c):return result(c,'ledger')
def gate(c):return result(c,'target')
REGISTRY=[
 dict(id='WSP-01',family='world-source',purpose='exhaustive exact scoped source/approved assumption evidence and owner/reviewer decision',applies_to=['studio'],inputs=['world-source-evidence','story-source-1','world-directives','background-layout','wind-field'],unit='field',tolerance='exact',tolerance_source='registered source/field hashes and native scope',department='world',severity='blocking',controls=['world_source_proof:test_control','native_world_source_proof:test_actual_wind_ledger_adoption'],faults=['world_source_proof:test_stale_scope','world_source_proof:test_future_source','world_source_proof:test_missing_claim','native_world_source_proof:test_wrong_source_alias_and_guard','native_world_source_proof:test_stale_packet_and_source_grant'],checker='world/source_proof.py:result'),
 dict(id='WSP-02',family='world-source',purpose='derived source proof does not approve physical or visual output',applies_to=['studio'],inputs=['world-compile','actor-state-plan','air-roster','air-spec','wind-field'],unit='field',tolerance='not measured',tolerance_source='independent physical/art gate required',department='world',severity='blocking',controls=['world_source_proof:test_wind_typed_authority_replay'],faults=['world_source_proof:test_wind_typed_authority_replay'],checker='world/source_proof.py:result')]

REGISTRY.append(dict(id='WSP-03',family='world-source',purpose='independent current material source model and approved native numeric world replay, no physical or visual approval',applies_to=['studio'],inputs=['world-compile','actor-state-plan','air-roster','air-spec','world-source-evidence'],unit='field',tolerance='exact source and numerical replay',tolerance_source='current independent signed authored source fields',department='world',severity='blocking',controls=['approved_world_compile:test_actual_two_numeric_worlds'],faults=['approved_world_compile:test_missing_foreign_or_fixture_material','approved_world_compile:test_wrong_or_unrelated_material_subject'],checker='world/source_proof.py:result'))

REGISTRY.append(dict(id='WSP-04',family='world-source',purpose='exact independently approved wind source and transition model with actual AIR numeric replay, no physical force/material or visual approval',applies_to=['studio'],inputs=['wind-field','wind-source','wind-contract','wind-pin','world-source-evidence','air-tracks'],unit='field',tolerance='all sampled vectors and exact predecessor source fields',tolerance_source='current independently signed source field and native model',department='world',severity='blocking',controls=['approved_wind:test_two_actual_numeric_fields'],faults=['approved_wind:test_missing_or_foreign_transition_evidence','approved_wind:test_stale_predecessor_or_wrong_field'],checker='world/source_proof.py:result'))
