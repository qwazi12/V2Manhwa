"""Exact current role projection for legacy single-clock obligations.

No media reads, release authority or choosing output by filename/order.
Canonical declarations and live independent witnesses are mandatory.
Other delivery rates remain an explicit separate required roster.
"""
from pathlib import Path
import re
from studio import production_contract as PC,role_output as RO
PLAN_WORKERS=(('{py}','studio/source_normalization.py','compile-plan'),('{py}','narration/reviewed_coordinator.py','reviewed-narration-plan'))
FILM_WORKER={'bloodshot':('{py}','film/mux_coordinator.py','master'),'optical':('{py}','film/optical_master.py','optical-master')}
VIDEO_WORKER=('{py}','film/visual_video.py','visual-video')
TIMING_WORKER=('{py}','narration/reviewed_coordinator.py','reviewed-narration-timing')
NOI_WORKER=('{py}','studio/native_obligation_intent.py','native-obligation-intent')
def need(x,msg):
    if not x:raise ValueError(msg)
def pin(a):return {k:a[k] for k in ('id','kind','version','fp','sha256')}
def exact_pin(m,i,files):
    a=m.d['artifacts'][i];f=files[i]
    need(not a.get('draft') and not f.get('stale') and (f['version'],f['fingerprint'],f['sha256'])==(a['version'],a['fp'],a['sha256']),'not exact current non-draft '+i)
    return pin(a)
def parents(m,i):return {q['id'] for q in m.d['artifacts'][i]['parents']}
def ancestors(m,i):
    seen=set()
    def walk(j):
        if j in seen:return
        seen.add(j)
        for k in parents(m,j):walk(k)
    for j in parents(m,i):walk(j)
    return seen
def declarations(project):
    out={}
    for s in project.get('stages',[]):
        for o in s.get('makes',[]):
            i=o['id'];need(i not in out,'duplicate declared artifact '+i);out[i]=(s,o)
    return out
def declared_current(m,files,i,pair,*,require_lineage=True):
    s,o=pair;a=m.d['artifacts'][i];p=Path(a['path']).parts;want=Path(o['path']).parts
    need(a['kind']==o['kind'] and not s.get('diagnostic') and p[:2]==('.store',s['id']) and len(p)>=4 and p[3:]==want,'artifact not exact currently declared producer output '+i)
    A=m.d['artifacts'];need(set(s.get('inputs',[]))=={r['id'] for r in a['parents'] if A[r['id']]['kind']!='code'} and set(s.get('guard_inputs',[]))=={r['id'] for r in a.get('guard_parents',[]) if A[r['id']]['kind']!='code'},'selected semantic or guard roles differ from exact declaration')
    if require_lineage:
        from studio import lineage
        need(lineage.proven(m,i,s),'current ordinary immutable output lineage receipt missing or changed')
    return exact_pin(m,i,files)
def witness_default(m,i,g):
    import gateset as GS,policy as PL
    a=m.d['artifacts'][i];v=PL.POLICY['gates'][a['kind']][g];rows=GS.witness_rows(m,i,a['version'],a['fp'],g,v)
    return bool(rows) and all(q['verdict'] in ('PASS','NOT APPLICABLE') for q in rows) and any(q['verdict']=='PASS' for q in rows)
def data(m,i):return PC.strict(m.file(i).read_bytes())
def noncode_guards(m,i):
    return {r['id'] for r in m.d['artifacts'][i].get('guard_parents',[]) if m.d['artifacts'][r['id']]['kind']!='code'}

def selected_guards(m,files,stage,guards):
    A=m.d['artifacts'];guards=[] if guards is None else guards
    need(isinstance(guards,(list,tuple,set)) and len(guards)==len(set(guards)),'missing/duplicate actual constructor guard selection')
    for i in guards:exact_pin(m,i,files)
    ids={i for i in guards if A[i]['kind']!='code'}
    declared=stage.get('guard_inputs',[])
    need(len(declared)==len(set(declared)) and ids==set(declared),'actual non-code guard selection differs from exact constructor declaration')
    return ids

def chapter_guard(m,project,D,files,plan,ids,wit,require_lineage):
    """Current chapter-only proof; actual panel/source/shot crosswalk is
    exclusively the independently replayed NC verifier's responsibility."""
    from studio import native_chapter_coverage as NC
    from series import approved_chapter_coverage as AC
    from gateset import Ctx
    if not NC.is_chapter(m,plan):
        need(not ids,'typed text narration cannot consume a foreign semantic guard');return None
    need(len(ids)==1,'chapter narration requires one current approved chapter coverage guard')
    i=next(iter(ids));need(i in D and D[i][0].get('run')==['{py}',AC.WORKER,AC.KIND] and D[i][1]==AC.declaration(i),'foreign approved chapter coverage guard declaration')
    declared_current(m,files,i,D[i],require_lineage=require_lineage);need(wit(i,AC.KIND),'current approved chapter coverage gate missing')
    c=Ctx(Path(__file__).resolve().parents[1],project,m.file(plan),m=m,id=plan)
    need(NC.verify_guard(m,c,plan,sorted(ids))==i,'exact original/retimed chapter coverage guard failed independent replay')
    return i

def pre_chapter_coverage(m,project,D,files,original,inputs,guards,wit,require_lineage):
    """The chapter proof itself precedes reviewed retiming. The original plan
    is visible only to this exact constructor; NC independently derives the
    panel coverage proof before any legacy pre-art row can be deferred."""
    from series import approved_chapter_coverage as AC
    from studio import native_chapter_coverage as NC
    A=m.d['artifacts'];need(isinstance(inputs,(list,tuple,set)) and len(inputs)==len(set(inputs)),'missing/duplicate direct chapter proof constructor inputs')
    for i in inputs:exact_pin(m,i,files)
    direct={i for i in inputs if A[i]['kind']!='code'}
    hits=[i for i,p in D.items() if p[0].get('run')==['{py}',AC.WORKER,AC.KIND] and not p[0].get('diagnostic')]
    need(len(hits)==1,'missing/ambiguous exact approved chapter constructor')
    j=hits[0];stage,o=D[j]
    need(stage.get('makes')==[o] and o==AC.declaration(j) and stage.get('cwd','.')=='.' and set(stage.get('inputs',[]))==direct and not selected_guards(m,files,stage,guards),'foreign chapter proof constructor selected scopes')
    need(j not in files or files[j].get('stale') or not wit(j,AC.KIND),'chapter constructor output already independently current')
    declared_current(m,files,original,D[original],require_lineage=require_lineage);P=data(m,original)
    need(NC.is_chapter(m,original) and P.get('format')=='plan-2' and not P.get('unresolved') and wit(original,'plan'),'current independent original chapter plan required')
    need(original in direct and sorted(A[i]['kind'] for i in direct)==sorted(['data','chapter-source-record','series-research','series-research-continuity','plan-2']),'exact chapter original/history source roster required')
    prior={i for i in parents(m,original) if A[i]['kind']!='code'}
    need(direct-{original}<=prior,'chapter constructor source/history differs from original plan')
    for k,g in [('chapter-source-record','source-context'),('series-research','series-research'),('series-research-continuity','series-research-continuity')]:
        i=next(i for i in direct if A[i]['kind']==k);need(wit(i,g),'current independent chapter source/history witness missing')
    for k,g in [('story-source','normalize-source'),('story-reading','normalize-reading')]:
        ids=[i for i in prior if A[i]['kind']==k];need(len(ids)==1,'foreign original chapter source/reader')
        exact_pin(m,ids[0],files);need(wit(ids[0],g),'current independent original chapter source/reader missing')
    return {'authority':'PRE_CHAPTER_COVERAGE_CONSTRUCTION_ONLY_NOT_FINAL','mode':AC.KIND,'stage_id':stage['id'],'output':j,'original_plan':original,'inputs':sorted(direct),'guards':[]}

def pre_retime(m,project,D,files,original,final,inputs,guards,construction,wit,require_lineage):
    """Exact constructor scope only; metadata evidence, never an audio replay
    or permission to use original downstream. Caller supplies direct inputs,
    not the transitive dependency closure used for gate checks."""
    A=m.d['artifacts'];need(construction in (TIMING_WORKER[-1],PLAN_WORKERS[1][-1]),'not exact reviewed narration constructor')
    need(isinstance(inputs,(list,tuple,set)) and len(inputs)==len(set(inputs)),'missing/duplicate direct constructor selections')
    direct={i for i in inputs if A[i]['kind']!='code'}
    for i in inputs:exact_pin(m,i,files)
    worker=TIMING_WORKER if construction==TIMING_WORKER[-1] else PLAN_WORKERS[1]
    target=[i for i,p in D.items() if tuple(p[0].get('run',[]))==worker and not p[0].get('diagnostic')]
    need(len(target)==1,'missing/ambiguous exact reviewed constructor declaration')
    j=target[0];stage,o=D[j];path='reviewed-narration-timing.json' if worker==TIMING_WORKER else 'reviewed-narration-plan.json'
    kind='reviewed-narration-timing' if worker==TIMING_WORKER else 'plan-2'
    need(stage.get('makes')==[o] and o==dict(id=j,kind=kind,path=path) and stage.get('cwd','.')=='.' and set(stage.get('inputs',[]))==direct and (worker==TIMING_WORKER or j==final),'constructor target or direct source roster differs')
    need(j not in files or files[j].get('stale') or not wit(j,'reviewed-timing' if worker==TIMING_WORKER else 'plan'),'constructor output already current and independently witnessed')
    actual_guards=selected_guards(m,files,stage,guards)
    declared_current(m,files,original,D[original],require_lineage=require_lineage);P=data(m,original)
    need(P.get('format')=='plan-2' and not P.get('unresolved') and wit(original,'plan'),'original source plan not independently witnessed')
    chapter_guard(m,project,D,files,original,actual_guards,wit,require_lineage)
    prior={i for i in parents(m,original) if A[i]['kind']!='code'}
    def one(ids,k):
        v=[i for i in ids if A[i]['kind']==k];need(len(v)==1,'missing/ambiguous exact '+k);return v[0]
    source=one(prior,'story-source');reader=one(prior,'story-reading')
    for i,g in ((source,'normalize-source'),(reader,'normalize-reading')):
        exact_pin(m,i,files);need(wit(i,g),'current original source/reader independent witness missing')
    if worker==TIMING_WORKER:
        ni=one(direct,'narration')
    else:
        ti=one(direct,'reviewed-narration-timing');need(direct==prior|{ti},'reviewed successor must retain original selected source roles')
        declared_current(m,files,ti,D[ti],require_lineage=require_lineage);T=data(m,ti);need(tuple(D[ti][0].get('run',[]))==TIMING_WORKER and D[ti][1]['path']=='reviewed-narration-timing.json' and wit(ti,'reviewed-timing') and T.get('format')=='reviewed-narration-timing-1','exact current independently witnessed reviewed timing missing')
        need(noncode_guards(m,ti)==actual_guards,'reviewed timing and final constructor chapter guard differ')
        ni=one(parents(m,ti),'narration')
    ns=data(m,ni);roles={'text','audio','words','scope','plan'};need(ns.get('format')=='narration-set-1' and set(ns)==roles|{'format'},'invalid exact narration-set metadata')
    pp=parents(m,ni);refs=dict(nset=ni,original_plan=original,source=source,reader=reader)
    for r in roles:
        matches=[i for i in pp if A[i]['kind']==('narration-source-audio' if r=='audio' else 'data') and A[i]['sha256']==ns[r]]
        need(len(matches)==1,'missing/ambiguous exact narration source '+r);refs[r]=matches[0]
    need(len(set(refs.values()))==9 and pp=={refs[r] for r in roles},'foreign or duplicate narration source roster')
    for i in refs.values():exact_pin(m,i,files)
    need(wit(ni,'narration') and wit(refs['audio'],'source-audio'),'current independent narration/source audio witness missing') # voice.timing includes signed NAR-03 source witness
    if worker==TIMING_WORKER:need(direct==set(refs.values()),'timing constructor did not select exact nine roles')
    else:
        pins={k:dict(id=i,version=A[i]['version'],fingerprint=A[i]['fp'],sha256=A[i]['sha256']) for k,i in refs.items()}
        need(T.get('inputs')==pins and parents(m,ti)-{i for i in parents(m,ti) if A[i]['kind']=='code'}==set(refs.values()),'reviewed timing exact source role pins differ')
    return {'authority':'PRE_RETIME_CONSTRUCTION_ONLY_NOT_FINAL','mode':construction,'stage_id':stage['id'],'output':j,'original_plan':original,'inputs':sorted(direct),'guards':sorted(actual_guards)}

def select(m,project,files,*,witness=None,inputs=None,guards=None,construction=None):
    """Read-only role result; pending output is not evidence or a global
    early-stage blocker. Caller retains every other per-rate gate."""
    wit=witness or (lambda i,g:witness_default(m,i,g));require_lineage=witness is None;A=m.d['artifacts']
    out=dict(applicable=False,roles={},projection_rate=None,pre_retime=None,pre_chapter=None,rates={},source_roles={},problems=[],pending_roles=[])
    def issue(role,about,why,code='NOT ON RECORD'):
        out['problems'].append(dict(code=code,about=about,detail=str(why)[:300],role=role))
    try:
        # Scope to a real native delivery/profile or retiming graph. A
        # standalone single canonical source-only plan has no role collision
        # and stays on its existing exact source metadata policy route.
        sts=[s for s in project.get('stages',[]) if isinstance(s,dict) and not s.get('diagnostic')]
        plans=[o for s in sts if tuple(s.get('run') or ()) in PLAN_WORKERS for o in (s.get('makes') or []) if isinstance(o,dict) and o.get('kind')=='plan-2']
        has_retime=any(tuple(s.get('run') or ())==PLAN_WORKERS[1] for s in sts)
        has_noi=any(isinstance(o,dict) and o.get('kind')=='native-obligation-intent' for s in sts for o in (s.get('makes') or []))
        out['applicable']=bool(project.get('render_mode') in ('bloodshot','optical','ordinary-prop') or has_noi or has_retime or len(plans)>1)
        if not out['applicable']:return out
        D=declarations(project);plan_decls={i:p for i,p in D.items() if p[1]['kind']=='plan-2' and tuple(p[0].get('run',[])) in PLAN_WORKERS and not p[0].get('diagnostic')}
        noi_decls={i:p for i,p in D.items() if p[1]['kind']=='native-obligation-intent' and tuple(p[0].get('run',[]))==NOI_WORKER and not p[0].get('diagnostic')}
        declared_plans={i for i,p in D.items() if p[1]['kind'] in ('plan','plan-2') and not p[0].get('diagnostic')}
        declared_noi={i for i,p in D.items() if p[1]['kind']=='native-obligation-intent' and not p[0].get('diagnostic')}
        need(declared_plans==set(plan_decls) and declared_noi==set(noi_decls),'foreign/mixed canonical plan or expected-intent declaration')
        need(m.source_ok(),'current exact owner source permission required for canonical projection')
        rates=PC.rates_of(project);profile=project.get('render_mode','bloodshot');need(profile in ('bloodshot','optical','ordinary-prop'),'unsupported explicit render profile')
        out['rates']={str(r):dict(expected_frames=None,film=None,video=None) for r in rates}
        original=[i for i,p in plan_decls.items() if tuple(p[0]['run'])==PLAN_WORKERS[0]];retimed=[i for i,p in plan_decls.items() if tuple(p[0]['run'])==PLAN_WORKERS[1]]
        need(len(original)==1 and len(retimed)<=1,'ambiguous canonical source-plan declarations')
        need(plan_decls[original[0]][1]['path']=='plan.json' and all(plan_decls[i][1]['path']=='reviewed-narration-plan.json' for i in retimed),'foreign canonical plan output path')
        fi=retimed[0] if retimed else original[0]
        foreign=[i for i,a in A.items() if a['kind'] in ('plan','plan-2') and i not in plan_decls and not (a.get('draft') and i in D and D[i][0].get('diagnostic'))]
        if foreign:issue('plan','plan','foreign/ambiguous canonical plan records '+','.join(sorted(foreign)),code='MORE THAN ONE')
        elif retimed and construction=='approved-chapter-coverage':
            try:
                out['pre_chapter']=pre_chapter_coverage(m,project,D,files,original[0],inputs,guards,wit,require_lineage)
                out['roles']['plan']=original[0]
                out['pending_roles']=['final-plan','native-obligation-intent',*[f'film@{r}' for r in rates]]
                return out
            except Exception as e:
                issue('plan',fi,e);return out
        elif retimed and construction in (TIMING_WORKER[-1],PLAN_WORKERS[1][-1]):
            try:
                out['pre_retime']=pre_retime(m,project,D,files,original[0],fi,inputs,guards,construction,wit,require_lineage)
                out['roles']['plan']=original[0]
                out['pending_roles']=['final-plan','native-obligation-intent',*[f'film@{r}' for r in rates]]
                return out
            except Exception as e:
                issue('plan',fi,e);return out
        elif fi not in files:
            out['pending_roles'].append('plan');issue('plan',fi,'canonical final plan not published; original cannot substitute retimed source')
        else:
            try:
                declared_current(m,files,fi,plan_decls[fi],require_lineage=require_lineage);P=data(m,fi)
                need(P['format']=='plan-2' and not P.get('unresolved') and wit(fi,'plan'),'canonical final source plan not independently witnessed')
                if retimed:
                    oi=original[0];declared_current(m,files,oi,plan_decls[oi],require_lineage=require_lineage);need(wit(oi,'plan'),'current original source plan not witnessed')
                    prior={i for i in parents(m,oi) if A[i]['kind']!='code'};direct={i for i in parents(m,fi) if A[i]['kind']!='code'}
                    ts=[i for i in direct if A[i]['kind']=='reviewed-narration-timing'];need(len(ts)==1 and direct==prior|set(ts),'retimed final did not retain exact original source and timing role')
                    ti=ts[0];need(ti in D and tuple(D[ti][0].get('run',[]))==TIMING_WORKER and D[ti][1]['path']=='reviewed-narration-timing.json','foreign exact reviewed timing declaration');declared_current(m,files,ti,D[ti],require_lineage=require_lineage);T=data(m,ti)
                    tg=noncode_guards(m,ti);fg=noncode_guards(m,fi);need(tg==fg,'reviewed timing and final plan chapter guards differ')
                    chapter_guard(m,project,D,files,oi,tg,wit,require_lineage)
                    chapter_guard(m,project,D,files,fi,fg,wit,require_lineage)
                    original_pin=dict(id=oi,version=A[oi]['version'],fingerprint=A[oi]['fp'],sha256=A[oi]['sha256'])
                    need(oi in parents(m,ti) and T.get('format')=='reviewed-narration-timing-1' and T['inputs']['original_plan']==original_pin and T['plan']==P and wit(ti,'reviewed-timing'),'retimed final differs from exact selected original/reviewed timing')
                out['roles']['plan']=fi
            except Exception as e:issue('plan',fi,e)
        noi=None
        if len(noi_decls)!=1:
            issue('film','coverage','missing/ambiguous canonical native expected delivery declaration',code='MORE THAN ONE' if len(noi_decls)>1 else 'NOT ON RECORD')
        else:
            i=next(iter(noi_decls))
            if i not in files:out['pending_roles'].append('native-obligation-intent')
            else:
                try:
                    from studio import native_obligation_intent as NOI
                    need(RO.matches(noi_decls[i][1],NOI.declaration(i)),'foreign exact native intent path');declared_current(m,files,i,noi_decls[i],require_lineage=require_lineage);d=data(m,i);need(wit(i,'native-obligations') and d['format']=='native-obligation-intent-1' and d['authority']=='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT' and d['production_release'] is False,'expected delivery intent not independently witnessed')
                    need(out['roles'].get('plan')==d['roles']['plan']['id'] and d['roles']['plan']==exact_pin(m,fi,files),'NOI final source plan differs')
                    need(set(d['roles'])=={'plan','motion','exposure','picture','sound'},'wrong exact native intent role roster')
                    for role,q in d['roles'].items():need(q==exact_pin(m,q['id'],files) and q['id'] in parents(m,i),'foreign/stale exact NOI role '+role)
                    need(set(d['rates'])=={str(x) for x in rates},'NOI missing/foreign requested rates')
                    for r in rates:
                        q=d['rates'][str(r)];need(q['fps']==r and type(q['frames']) is int and q['frames']>0 and re.fullmatch('[0-9a-f]{64}',q['clock_sha256']),'invalid exact NOI rate/frame map')
                    e=d['coverage']['export'];r=e['fps'];need(type(r) is int and r in rates and e['frames']==d['rates'][str(r)]['frames'],'wrong independently witnessed legacy projection scope')
                    out['projection_rate']=r;out['source_roles']={k:v['id'] for k,v in d['roles'].items()};out['source_roles']['native-obligation-intent']=i
                    for f in rates:out['rates'][str(f)]['expected_frames']=d['rates'][str(f)]['frames']
                    noi=d
                except Exception as e:issue('film',i,e)
        for role,worker,kind,gates in [('video',VIDEO_WORKER,'video',('delivered',)),('film',FILM_WORKER.get(profile),'film',('timeline','final-decoded'))]:
            if worker is None or role=='video' and profile!='bloodshot':continue
            all_kind={i:p for i,p in D.items() if p[1]['kind']==kind and not p[0].get('diagnostic')}
            known={i:p for i,p in all_kind.items() if tuple(p[0].get('run',[]))==worker}
            if set(all_kind)!=set(known):issue('film',role,'foreign mixed-profile '+kind+' declaration',code='MORE THAN ONE')
            extras=[i for i,a in A.items() if a['kind']==kind and i not in known and not (a.get('draft') and i in D and D[i][0].get('diagnostic'))]
            if extras:issue('film',role,'foreign/undeclared '+kind+' artifacts '+','.join(sorted(extras)),code='MORE THAN ONE')
            def valid_output(p):
                o=p[1];r=o.get('fps')
                return type(r) is int and r in rates and o['path']==(f'visual-{r}.mov' if role=='video' else f'masters/{r}/master.mov' if profile=='bloodshot' else f'optical-masters/{r}/master.mov')
            foreign_rate=any(not valid_output(p) for p in known.values())
            if foreign_rate:issue('film',role,'foreign output rate declaration')
            for r in rates:
                ids=[i for i,p in known.items() if p[1].get('fps')==r]
                slot=dict(id=ids[0] if len(ids)==1 else None,declared=len(ids)==1,current=False,witnessed=False)
                out['rates'][str(r)][role]=slot
                if len(ids)!=1:issue('film',f'{role}@{r}','missing or ambiguous exact declared rate output',code='MORE THAN ONE' if len(ids)>1 else 'NOT ON RECORD');continue
                j=ids[0]
                if j not in files:out['pending_roles'].append(f'{role}@{r}');continue
                try:
                    need(valid_output(known[j]),'foreign exact profile output rate/path');declared_current(m,files,j,known[j],require_lineage=require_lineage);slot['current']=True
                    need(noi is not None,'exact native rate/plan scope not yet witnessed')
                    scope=ancestors(m,j);need({noi['roles']['plan']['id'],noi['roles']['motion']['id']}<=scope,'output not derived from exact current canonical source/motion')
                    if role=='film':need(noi['roles']['sound']['id'] in scope,'final output not derived from exact native sound plan')
                    need(all(wit(j,g) for g in gates),'current independent per-rate output evidence not witnessed')
                    slot['witnessed']=True
                except Exception as e:issue('film',f'{role}@{r}',e)
                if role=='film' and slot['witnessed'] and r==out['projection_rate'] and not extras and set(all_kind)==set(known) and not foreign_rate:
                    out['roles']['film']=j
        if profile=='ordinary-prop':issue('film','film','ordinary-prop internal mixed master is not generic final film; legacy release remains held')
        if out['projection_rate'] is not None:
            slot=out['rates'][str(out['projection_rate'])].get('film')
            if not slot or not slot['witnessed']:out['pending_roles'].append('film')
        if noi:
            ss=[i for i,p in D.items() if p[1]['kind']=='soundtrack' and p[0].get('run',['',''])[1:2]==['finish/sound_coordinator.py'] and not p[0].get('diagnostic')]
            if len(ss)==1 and ss[0] in files:
                try:
                    j=ss[0];declared_current(m,files,j,D[j],require_lineage=require_lineage);need({noi['roles']['motion']['id'],noi['roles']['sound']['id']}<=ancestors(m,j),'soundtrack not exact current motion/sound plan');need(wit(j,'soundtrack'),'soundtrack independent witness missing');out['roles']['soundtrack']=j
                except Exception as e:issue('soundtrack',ss[0],e)
        return out
    except Exception as e:
        out['applicable']=bool(out['applicable'] or project.get('render_mode') in ('bloodshot','optical','ordinary-prop'))
        if out['applicable']:issue('plan','project',e)
        return out
