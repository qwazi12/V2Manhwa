"""Distinct design candidate raster work orders through shared art transport.

A complete role roster is derived from approved design planning metadata.
No art produced, no provider invoke, no design approval. Returned pixels
remain separate candidate bytes requiring actual C2/C3 source/anatomy gates.
"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from assets import design_jobs as DJ
from finish import production_cels as PC,art_dispatch as AD
from motion import worker as W
from manifest import Manifest
JOB_KIND='design-art-job-set';FORMAT='design-art-job-set-1';RULES='design-art-jobs-3';INTENT='design-dispatch-intent-1'
GATE='design-art-jobs';ROLE='design-painter';STAGE='design-art-dispatch'
RAW_KIND='design-art-raw';RETURN_KIND='design-art-candidate-set'
class Invalid(ValueError):pass
def need(ok,msg):
    if not ok:raise Invalid(msg)
def validate_intent(d):
    need(type(d) is dict and set(d)=={'format','model','canvas','work_jobs'} and d['format']==INTENT,'wrong design dispatch intent')
    m=d['model'];need(type(m) is dict and set(m)=={'provider','model','version','adapter','tool','executable_sha256'} and all(AD.ident(m[k]) for k in ('provider','model','version','adapter','tool')) and W.ishex(m['executable_sha256']) and m['adapter'] not in ('dry_run','not_enrolled'),'exact future live design model/tool required')
    need(type(d['canvas']) is list and len(d['canvas'])==2 and all(type(x) is int and 64<=x<=4096 for x in d['canvas']),'explicit bounded design candidate canvas')
    need(type(d['work_jobs']) is list and d['work_jobs'] and d['work_jobs']==sorted(set(d['work_jobs'])) and all(type(x) is str and any(x.startswith(k) and W.ishex(x[len(k):]) for k in ('design:','scene-design:','chapter-scene-design:')) for x in d['work_jobs']),'exact selected design subject work IDs required')
    return d

def recipe(d,workpin,intent,intentpin,references):
    validate_intent(intent)
    need(d.get('format')==DJ.FORMAT and d.get('version')==DJ.RULES and d.get('jobs_sha256')==W.sha(W.canon({k:v for k,v in d.items() if k!='jobs_sha256'})) and d['source_authorized'] and d['plan_reviewed'],'source/independent design planning not approved')
    by={j['job_id']:j for j in d['jobs']};need(len(by)==len(d['jobs']),'duplicate source design work IDs')
    jobs=[];wanted_sources=set()
    for i in intent['work_jobs']:
        j=by.get(i);need(j is not None,'foreign source design work ID')
        need(j['status'] in ('NEW_DESIGN_REQUIRED','DESIGN_OR_REUSE_REVIEW') and not j['reusable_pack'],'no drawing for unresolved identity or exact reusable pack')
        need(set(j['holds'])<= {'STATE_OR_AUTHORIZED_PACK_UNKNOWN','NO_UNIQUE_CURRENT_APPROVED_PACK'} and j['scope']['canonical_entity'] and j['source_spans'],'source identity, state or scope unresolved')
        if d.get('source_mode')=='typed-text':
            author=j['requirements'].get('original_authoring')
            need(type(author) is dict and author.get('authority')=='OWNER_AUTHORED_NOT_CANON_OR_SOURCE_IMAGE' and author['subject']['canonical_entity']==j['scope']['canonical_entity'],'explicit approved original creative intent required')
            src=[x for x in d['inputs'] if x['id']==d['roles']['source']];need(len(src)==1,'original typed text source pin absent')
            wanted_sources.update({src[0]['sha256'],author['intent']['sha256']})
        else:
            crops={x.get('crop_sha256') for x in j['source_spans']};need(crops and all(W.ishex(x) for x in crops),'exact authorized source crop required for design candidate');wanted_sources.update(crops)
        model=intent['model'];tool=j['future_authoring'];need(type(tool) is dict and tool['tool']==model['tool'] and tool['model']==model['model'] and tool['tool_sha256']==model['executable_sha256'],'distinct provider model/tool not authorized for this work')
        req=j['requirements'];kind=j['scope']['kind'];roles=[]
        if kind=='character':
            need(req['costume_variants'],'character costume/state evidence required')
            state_refs=[x['fact_id'] for x in req['costume_variants']]
            # No chosen-state default and no reuse of one image as different
            # directions, sides, expressions, hand views or footwear views.
            for state in sorted(set(state_refs)):
                roles += [dict(role='turnaround:'+v,state=state) for v in req['views']]
                roles += [dict(role='expression:'+v,state=state) for v in req['expressions']]
                roles += [dict(role='hand:'+x['side']+':'+x['face'],state=state) for x in req['hand_views']]
                roles += [dict(role='foot:'+x['side']+':'+x['view'],state=state) for x in req['foot_views']]
        else:roles=[dict(role='view:'+v,state=None) for v in req['views']]
        need(roles and len({(x['role'],x['state']) for x in roles})==len(roles),'invalid/duplicate exact design role')
        for r in roles:
            # Role IDs allow slug only, not prose masquerading as expression.
            import re
            need(re.fullmatch(r'[A-Za-z0-9_-]+(?::[A-Za-z0-9_-]+)*',r['role']) is not None,'canonical role identifier required; unparsed expression HOLD')
            item=dict(work_job=i,subject=j['scope'],source_spans=j['source_spans'],requirements_sha256=W.sha(W.canon(req)),role=r['role'],state=r['state'],canvas=intent['canvas'],disposition='PAINT_CANDIDATE')
            item['id']=AD.digest(item);jobs.append(item)
    need(jobs and len({j['id'] for j in jobs})==len(jobs),'empty/duplicate candidate raster roster')
    need(type(references) is list and len(references)==len(wanted_sources) and {x['sha256'] for x in references}==wanted_sources and len({x['id'] for x in references})==len(references) and all(x['kind'] in (('data','original-design-intent') if d.get('source_mode')=='typed-text' else ('data','panel')) for x in references),'exact complete selected original design crop roster required')
    out=dict(format=FORMAT,version=RULES,authority='DESIGN_CANDIDATE_WORK_ORDER_ONLY',work_order=workpin,intent=intentpin,model=intent['model'],references=sorted(references,key=lambda x:x['id']),jobs=sorted(jobs,key=lambda x:x['id']),provider_authorized=False,art_approved=False,production_release=False)
    out['jobs_sha256']=AD.digest(out);return out

def scene_recipe(work,workpin,author,authorpin,sourcepin,intent,intentpin):
    """Original source-first design work; same candidate transport, no fake
    global physical plan or source artwork. Owner intent only authors the
    explicit visual/style/metric choices; independent C2/C3 still owed.
    """
    from assets import original_authoring as OA
    validate_intent(intent)
    def rewrap(p):return dict(id=p['id'],kind=p['kind'],version=p['version'],fingerprint=p['fp'],sha256=p['sha256'])
    source=rewrap(sourcepin);need(authorpin['kind']==OA.KIND and workpin['kind']==OA.SCENE_WORK and work['source']==sourcepin,'foreign exact source-first job authority')
    OA.scene_validate(author,work,source,rewrap(work['source_authority']),rewrap(workpin))
    by={j['job_id']:j for j in work['jobs']};need(len(by)==len(work['jobs']),'duplicate current source work IDs')
    subjects={x['plan_subject']:x for x in author['subjects']};jobs=[]
    for i in intent['work_jobs']:
        j=by.get(i);need(j is not None and i=='scene-design:'+W.sha(W.canon({k:v for k,v in j.items() if k!='job_id'})) and not j['design_approved'] and not j['provider_authorized'] and not j['production_ready'],'foreign current source-only design job')
        need(set(j['holds'])<={'EXPLICIT_OWNER_ORIGINAL_STYLE_SCALE_PALETTE_REQUIRED','INDEPENDENT_SOURCE_DESIGN_AND_METRIC_CALIBRATION_REQUIRED'},'unresolved exact source design obligation')
        who=j['subject']['source_entity'];a=subjects[who];need(a['canonical_entity']==j['subject']['canonical_entity'] and a['kind']==j['subject']['kind'] and j['source_mentions'],'foreign exact owner design subject')
        req=j['requirements'];state=a['state'];kind=a['kind']
        if kind=='character':
            roles=[f'turnaround:{v}' for v in req['views']]+[f'expression:{v}' for v in req['expressions']]+[f"hand:{x['side']}:{x['face']}" for x in req['hand_views']]+[f"foot:{x['side']}:{x['view']}" for x in req['foot_views']]
        else:roles=['view:'+v for v in req['views']]
        need(roles and len(roles)==len(set(roles)),'duplicate exact source candidate role')
        import re
        for role in roles:
            need(re.fullmatch(r'[A-Za-z0-9_-]+(?::[A-Za-z0-9_-]+)*',role) is not None,'unmapped source role')
            item=dict(work_job=i,subject=dict(plan_subject=who,canonical_entity=a['canonical_entity'],kind=kind),source_spans=j['source_mentions'],requirements_sha256=W.sha(W.canon(dict(requirements=req,owner=authorpin,subject=a))),role=role,state=state,canvas=intent['canvas'],disposition='PAINT_CANDIDATE')
            jobs.append(dict(item,id=AD.digest(item)))
    need(jobs and len(jobs)==len({j['id'] for j in jobs}),'empty or duplicate scene design roles')
    out=dict(format=FORMAT,version=RULES,authority='DESIGN_CANDIDATE_WORK_ORDER_ONLY',work_order=workpin,intent=intentpin,model=intent['model'],references=sorted([sourcepin,authorpin],key=lambda p:p['id']),jobs=sorted(jobs,key=lambda j:j['id']),provider_authorized=False,art_approved=False,production_release=False)
    out['jobs_sha256']=AD.digest(out);return out

def derive_selected(m,c,rec,selected,guards):
    parents=[i for i in selected if rec[i][1]['kind']!='code']
    # Distinct component intent uses the same shared authorization, job IDs,
    # provider budget, transport and candidate return path. It cannot blend a
    # turnaround intent with independently approved component work.
    from assets import component_jobs as CJ,performance_reference_assets as PRA
    if any(rec[p][1]['kind']==PRA.REQUEST for p in parents):return PRA.dispatch(m,c,rec,selected,guards)
    from assets import chapter_scene_design_dispatch as CSD
    if any(rec[p][1]['kind']==CSD.REQUEST for p in parents):return CSD.dispatch(m,c,rec,selected,guards)
    from world import environment_art_dispatch as EAD
    from world import native_environment_intent as NEI
    typed=[p for p in parents if rec[p][1]['kind']==NEI.INTENT]
    if typed:
        need(len(typed)==1,'ambiguous exact typed environment dispatch intent')
        return EAD.derive_selected(m,c,rec,selected,guards,typed[0],None)
    for p in parents:
        if rec[p][1]['kind']!='data' or rec[p][0].suffix.lower()!='.json':continue
        try:z=W.exact_json(rec[p][0].read_bytes(),'legacy environment dispatch intent')
        except ValueError:continue
        if type(z) is dict and z.get('format')==EAD.INTENT:
            raise PC.Hold('legacy late raw environment dispatch intent cannot authorize typed native art; derive reviewed intent from current work')
    component=[]
    for p in parents:
        if rec[p][1]['kind']!='data' or rec[p][0].suffix.lower()!='.json':continue
        try:z=W.exact_json(rec[p][0].read_bytes(),'component dispatch intent')
        except ValueError:continue
        if type(z) is dict and z.get('format')==CJ.INTENT:component.append((p,z))
    if component:
        need(len(component)==1 and not any(rec[i][1]['kind'] in (DJ.KIND,'typed-scene-design-work-orders') for i in parents),'cannot mix component and turnaround work orders')
        return CJ.derive_selected(m,c,rec,selected,guards,*component[0])
    from assets import original_authoring as OA
    work=[i for i in parents if rec[i][1]['kind'] in (DJ.KIND,OA.SCENE_WORK)];need(len(work)==1,'exact selected design work order required');w=work[0]
    # Intent is the only selected JSON role carrying this exact format.
    intents=[]
    for i in parents:
        if rec[i][1]['kind']!='data' or rec[i][0].suffix.lower()!='.json':continue
        try:z=W.exact_json(rec[i][0].read_bytes(),'design intent')
        except ValueError:continue
        if type(z) is dict and z.get('format')==INTENT:intents.append((i,z))
    need(len(intents)==1,'exact selected design dispatch intent required');i,intent=intents[0]
    need(all(not z['draft'] for _,z in rec.values()),'draft ancestry cannot dispatch')
    PC.approved(c,m,[*selected,*guards])
    if rec[w][1]['kind']==OA.SCENE_WORK:
        doc=W.exact_json(rec[w][0].read_bytes(),'current source-first design work');source=doc['source']['id'];owners=[j for j in parents if rec[j][1]['kind']==OA.KIND];need(len(owners)==1 and set(parents)=={w,i,source,owners[0]} and doc['source']==PC.pin(rec[source][1]) and DJ.live(m,w,'source-design-work'),'exact current source-first design work/source/owner intent required')
        ai=owners[0];author=W.exact_json(rec[ai][0].read_bytes(),'current source-first owner design intent');si=doc['source_authority']['id'];p0,context=OA.original_context(m,c,rec,si,ai);need(p0==source and doc['source_event']==m.d['source']['event'] and doc['source_authority']==PC.pin(rec[si][1]),'foreign current source-first authority')
        return scene_recipe(doc,PC.pin(rec[w][1]),author,PC.pin(rec[ai][1]),PC.pin(rec[source][1]),intent,PC.pin(rec[i][1]))
    need(DJ.live(m,w,'design-jobs'),'current independent design work-order gate required')
    ancestor=m._all_upstream(w);rids=set(parents)-{w,i};need(rids and rids<=ancestor,'design reference not in exact authorized original work-order ancestry')
    return recipe(W.exact_json(rec[w][0].read_bytes(),'design work set'),PC.pin(rec[w][1]),intent,PC.pin(rec[i][1]),[PC.pin(rec[j][1]) for j in sorted(rids)])

def make(c):
    from assets import performance_reference_assets as PRA
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    from assets import chapter_scene_design_dispatch as CSD
    with PRA.job_scope(m,c.project,c.id),CSD.job_scope(m,c.project,c.id):
        rec=PC.exact(m,c,c.id);a=rec[c.id][1]
        need(a['kind']==JOB_KIND and not a['draft'],'non-draft design art job set required')
        # The output itself and all selected/guard ancestors must be current.
        return derive_selected(m,c,{i:x for i,x in rec.items() if i!=c.id},[x['id'] for x in a['parents']],[x['id'] for x in a.get('guard_parents',[])])

def stage_jobs(m,root,project,selected,guards=(),output=None,*,declared=None,code_only=True):
    from finish import production_cel_worker as CW
    need(type(code_only) is bool,'explicit code-only flag')
    if code_only:
        need(output is None,'code-only cannot stage')
        return dict(format=RULES,authority='CODE_ONLY_NO_DESIGN_CANDIDATE_JOB_ARTIFACT',provider_authorized=False,production_release=False)
    from assets import performance_reference_assets as PRA,chapter_scene_design_dispatch as CSD
    need(not any(m.d['artifacts'].get(i,{}).get('kind')==CSD.REQUEST for i in selected),'chapter design jobs require exact signed private stage')
    need(not any(m.d['artifacts'].get(i,{}).get('kind')==PRA.REQUEST for i in selected),'supplemental reference jobs require dedicated signed private stage, not legacy design dispatcher')
    from studio import role_output as RO
    need(type(declared) is dict and AD.ident(declared.get('id')) and RO.matches(declared,dict(id=declared['id'],kind=JOB_KIND,path='design-art-jobs.json')),'exact design candidate work-order staging declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    d=derive_selected(live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards)
    raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        CW.snapshot_same(live,c,rec,selected,guards)
        need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'staged candidate work order changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode='design-art-jobs',output=dict(id=declared['id'],kind=JOB_KIND,path=declared['path'],sha256=W.sha(raw),items=len(d['jobs'])),
                selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,production_release=False,authority='CANDIDATE_WORK_ORDER_ONLY')

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,why):return [dict(rule='DAJ-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='exact approved design input roles and candidate image work roster, not artwork approval',evidence=dict(kind='measured',source='independent design role replay',checker='assets/design_dispatch.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        d=make(c);need(W.exact_json(c.file.read_bytes(),'design dispatch jobs')==d,'candidate job roster differs')
        return row('PASS','exact candidate artwork roles and source bounds; no provider permission or image approval')
    except (Exception,SystemExit):return row('FAIL','design candidate work order refused or changed')

def standing(m,job_set_id,root,project,job_ids,want=None):
    from assets import performance_reference_assets as PRA
    try:
        from assets import chapter_scene_design_dispatch as CSD
        with PRA.job_scope(m,project,job_set_id),CSD.job_scope(m,project,job_set_id):return _standing(m,job_set_id,root,project,job_ids,want)
    except (Exception,SystemExit) as e:return [dict(code='ART_SCOPE',detail=str(e)[:200])],{}

def _standing(m,job_set_id,root,project,job_ids,want=None):
    from gateset import Ctx
    from policy import POLICY
    F={}
    try:
        m=Manifest(m.path,project=m.project,trust=m.trust);a=m.d['artifacts'][job_set_id];c=Ctx(root,project,m.file(job_set_id),m=m,id=job_set_id)
        d=make(c);need(W.exact_json(c.file.read_bytes(),'design art jobs')==d,'design candidate job set differs')
        records=PC.exact(m,c,job_set_id);A=m.d['artifacts'];need(DJ.live(m,job_set_id,GATE),'fresh design-art-jobs witness missing')
        PC.approved(c,m,[job_set_id]);need(m.source_ok() and POLICY['gates'][JOB_KIND].get(AD.AUTH_GATE)==AD.AUTH_RULES and POLICY['human'].get(AD.AUTH_GATE)=='owner','source/owner scope policy absent')
        v=m.verdict(job_set_id,AD.AUTH_GATE,AD.AUTH_RULES);need(v and v['verdict']=='PASS' and len(v['evidence'])==1,'exact owner art scope missing')
        if d['authority'] in ('SOURCE_PERFORMANCE_CANDIDATE_WORK_ORDER_ONLY','CHAPTER_SCENE_DESIGN_CANDIDATE_WORK_ORDER_ONLY'):
            from assets.design_review_identity import source_owner
            source_owner(m,a,AD.AUTH_GATE,AD.AUTH_RULES)
        s=v['evidence'][0].get('scope');need(type(s) is dict and set(s)==set(AD.AUTH_SCOPE) and AD.authorization_evidence(**s)[0]['scope']==s,'malformed owner scope')
        by={j['id']:j for j in d['jobs']};ask=list(job_ids)
        need(ask and len(ask)==len(set(ask)) and set(ask)<=set(s['jobs'])<=set(by),'foreign design job or owner scope')
        model=d['model'];need((model['provider'],model['model'],model['version'],model['adapter'])==(s['provider'],s['model'],s['provider_version'],s['adapter']),'owner provider scope differs from exact candidate design model')
        if want:
            need((want['provider'],want['model'],want['version'],want['adapter'],want['scope_sha256'],want['executable_sha256'])==(s['provider'],s['model'],s['provider_version'],s['adapter'],s['scope_sha256'],model['executable_sha256']),'requested design model/executable differs')
            need(AD.whole(want['ceiling_micro']) and want['ceiling_micro']<=s['max_ceiling_micro'] and AD.whole(want['attempt'],1) and want['attempt']<=s['max_attempts'],'design spend/retry ceiling exceeded')
        F=dict(job_set=PC.pin(a),inputs=sorted((PC.pin(A[p['id']]) for p in a['parents']),key=lambda x:x['id']),closure_sha256=PC.closure_digest(m,job_set_id),records={i:AD.ref(A[i]) for i in records},auth=dict(event=v['event']),source=dict(event=m.d['source']['event']),jobs=[by[j] for j in sorted(ask)])
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,job_set_id)==records,'design authority changed during check')
        return [],F
    except (Exception,SystemExit) as e:return [dict(code='ART_SCOPE',detail=str(e)[:200])],F

REGISTRY=[dict(id='DAJ-01',family='design-art-jobs',purpose='exact independent design reference and candidate view jobs',applies_to=['studio'],inputs=['design-job-set-1',INTENT],unit='item',tolerance='exact',tolerance_source='current source grounded role inventory',department='assets',severity='blocking',checker='assets/design_dispatch.py:gate',controls=['f_design_dispatch:test_exact_recipe'],faults=['f_design_dispatch:test_unknown_or_reused_refused'])]

RETURN_FORMAT='design-art-candidate-set-1'
RETURN_RULES='design-art-candidate-set-2'
def delivery_shape(d,a,jobs):
    from finish.art_authority_shape import check
    check(a,expected_kind=JOB_KIND)
    need(type(d) is dict and set(d)==set('format version job_set authorization authorization_sha256 attempt_id scope_sha256 reservation_event_sha256 terminal_event_sha256 store_head_sha256 terminal_evidence terminal_attestation settlement_attestation charge_evidence charged_micro files fixture art_approved'.split()) and d['format']==RETURN_FORMAT and d['version']==RETURN_RULES and d['fixture'] is False and d['art_approved'] is False,'invalid design candidate return envelope')
    need(jobs.get('format')==FORMAT and jobs.get('version')==RULES and d['job_set']==a['job_set'] and d['authorization_sha256']==a['authorization_sha256'] and d['attempt_id']==a['reservation']['attempt_id'] and d['scope_sha256']==a['scope_sha256'],'foreign candidate job order/attempt')
    need(all(W.ishex(d[k]) for k in ('reservation_event_sha256','terminal_event_sha256','store_head_sha256')) and d['reservation_event_sha256']!=d['terminal_event_sha256'] and d['store_head_sha256']==d['terminal_event_sha256'],'missing independent durable event scope')
    need(AD.whole(d['charged_micro']) and d['charged_micro']<=a['reservation']['reserved_micro'],'unknown/over-cap actual charge')
    by={j['id']:j for j in jobs['jobs']};need(len(by)==len(jobs['jobs']) and type(d['files']) is list and [x['job'] for x in d['files']]==a['jobs'],'incomplete/foreign candidate raster return scope')
    for x in d['files']:
        need(type(x) is dict and set(x)=={'job','raw','canvas','sha256','bytes'} and x['job'] in by and x['canvas']==by[x['job']]['canvas'],'wrong exact candidate role or canvas')
        r=x['raw'];need(type(r) is dict and set(r)=={'id','kind','version','fp','sha256'} and r['kind']==RAW_KIND and r['sha256']==x['sha256'] and W.ishex(r['fp']) and W.ishex(r['sha256']) and AD.whole(r['version'],1) and AD.whole(x['bytes'],1),'not exact design raw candidate bytes')
    need(len({x['raw']['id'] for x in d['files']})==len(d['files']),'duplicate raw candidate identity')
    for k,kind in {'authorization':'art-execution-authorization','terminal_evidence':'provider-terminal-delivery-evidence','terminal_attestation':'provider-terminal-attestation','settlement_attestation':'provider-settlement-attestation','charge_evidence':'provider-charge-attestation'}.items():
        r=d[k];need(type(r) is dict and set(r)=={'id','kind','version','fp','sha256'} and r['kind']==kind and W.ishex(r['fp']) and W.ishex(r['sha256']) and AD.whole(r['version'],1),'incorrect settled candidate evidence role')
    return d

def return_gate(c):
    """Same actual durable transport verifier, not an alternate path. Raw
    bytes never imply a valid sheet, rig, creative catalog or asset pack."""
    a=c.m.d['artifacts'][c.id]
    def row(v,why):return [dict(rule='DAC-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='exact current design candidate transport receipt; not approved design',evidence=dict(kind='measured',source='shared actual independent terminal and durable settlement verifier',checker='assets/design_dispatch.py',checker_version=RETURN_RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        from studio.art_terminal_verifier import verify_terminal_delivery
        from finish.art_dispatch_store import Store
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]['kind']==RETURN_KIND and not rec[c.id][1]['draft'],'wrong design candidate kind')
        d=W.exact_json(c.file.read_bytes(),'design candidate set')
        def fetch(p):
            x=rec[p['id']][1];need(PC.pin(x)==p,'candidate return pin differs');return W.exact_json(rec[p['id']][0].read_bytes(),'candidate metadata')
        auth=fetch(d['authorization']);jobs=fetch(d['job_set']);delivery_shape(d,auth,jobs)
        needed={d[k]['id'] for k in ('authorization','job_set','terminal_evidence','terminal_attestation','settlement_attestation','charge_evidence')}|{x['raw']['id'] for x in d['files']}
        actual={p['id'] for p in rec[c.id][1]['parents'] if rec[p['id']][1]['kind']!='code'};need(needed==actual,'exact selected returned design evidence roster differs')
        need(all(DJ.live(m,x['raw']['id'],'raw-provenance') for x in d['files']),'missing current independent raw design candidate evidence')
        st=Store(m,'live');snap=st.snapshot();s=st.settlement_record(snap['head'],d['attempt_id'])
        need(verify_terminal_delivery(m,auth,d,s,raw_kind=RAW_KIND),'common actual independent transport and terminal receipt declined')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'candidate source changed')
        return row('PASS','current candidate bytes and paid attempt receipt verified; candidate is not a character sheet or approved asset')
    except (Exception,SystemExit):return row('FAIL','design candidate bytes or independent shared transport evidence refused')

REGISTRY.append(dict(id='DAC-01',family='design-art-candidate',purpose='verify separate returned design candidate bytes through common durable art transport',applies_to=['studio'],inputs=[RETURN_FORMAT,FORMAT],unit='item',tolerance='exact scope and terminal proof',tolerance_source='current durable journal and independent terminal proof',department='assets',severity='blocking',checker='assets/design_dispatch.py:return_gate',controls=['f_design_dispatch:test_candidate_return_shape'],faults=['f_design_dispatch:test_cross_kind_return_refused']))
