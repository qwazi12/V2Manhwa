"""Conditional exact current measured grounded-turn physical source authority.

Work orders and numeric proofs never infer actual measurement. A fresh typed
authority successor requires original owner-scope independent field/trace
records, distinct enrolled reviewer+owner, actual current native proof and
measured motion/material/rig. Only this narrowly scoped source force hold may
clear, not any global art, visual, owner or release requirement.
"""
import json,re,tempfile
from pathlib import Path
from motion import grounded_turn_force as F,grounded_turn_record as GR,worker as W,native_turn_authority as N
from studio.manifest import Manifest
from studio import role_output as RO
DIAG_WORK='grounded-turn-force-diagnostic-work-order';WORK='grounded-turn-force-work-order';REVIEW='grounded-turn-force-source-review';KIND='grounded-turn-force-authority'
MODES=(DIAG_WORK,WORK,REVIEW,KIND);WORKER='motion/grounded_turn_force_authority.py'
MEASURE='grounded-turn-force-source-observation-1'
RULES='grounded-turn-force-authority-3';WORK_RULES='grounded-turn-force-work-order-3';REVIEW_RULES='grounded-turn-force-review-3';DIAG_RULES='grounded-turn-force-diagnostic-work-order-3'
DG='grounded-turn-force-diagnostic-work';WG='grounded-turn-force-work';QG='grounded-turn-force-review';SG='grounded-turn-force-authority'
RG='grounded-turn-force-reviewer';OG='grounded-turn-force-owner';RR='grounded-turn-force-reviewer-2';OR='grounded-turn-force-owner-2'
ROOT=Path(__file__).resolve().parents[1]
REPLAY_CODE=('motion/grounded_turn_force_authority.py','motion/grounded_turn_force.py','motion/grounded_turn_record.py','motion/grounded_turn.py','motion/native_turn_authority.py','motion/stage.py','motion/solve.py','motion/worker.py','gates/support.py','gates/temporal.py','gates/grasp.py','gates/foot_clearance.py','gates/bodies.py','world/state_gate.py','studio/manifest.py','studio/gateset.py','studio/policy.py','studio/signer.py','studio/role_output.py','character/skeleton.py')
AUTH_CODE=REPLAY_CODE+('motion/grounded_jump_force.py','motion/supported_posture.py','world/body_parcels.py','world/prop_calibration.py','world/prop_transport.py','world/rigid_angular.py')
def required_code(mode):
    need(mode in MODES,'unknown source force implementation scope')
    return AUTH_CODE if mode==KIND else REPLAY_CODE+('motion/seat_cycle_force_work.py',) if mode==DIAG_WORK else REPLAY_CODE
def verify_code(m,ids,guards,mode):
    W.registered_code(entries(m,ids,[i for i in guards if m.d['artifacts'][i]['kind']=='code']),*(ROOT/x for x in required_code(mode)))

need=F.need;sha=F.sha;exact=F.exact
def selected_data(m,ids):return N.data_ids(m,ids)
def read(m,i,kind):return N.read(m,i,kind)
def parent(m,i,ids):return N.exact_parent_roles(m,i,ids)
def pins(m,ids):return {i:N.pin(m,i) for i in sorted(ids)}
def declaration(mode,i):
    need(mode in MODES and type(i) is str and i.strip(),'wrong exact grounded turn force output role')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def scene_rig_roles(m,ids,S,M,mi):
    # Whole native graph needs every exact scene rig for independent F3.
    # These scene roles provide no calibration/measurement authority.
    people=S['people'];actors=[q['id'] for q in people]
    need(actors and len(actors)==len(set(actors)) and set(actors)==set(M['skeletons']),'incomplete or aliased exact stage/native actor roster')
    selected=[i for i in ids if m.d['artifacts'][i]['kind']=='skeleton']
    direct=N.direct(m,mi);scene={};keys={}
    for q in people:
        who=q['id'];r=M['skeletons'][who]
        hits=[i for i in selected if m.d['artifacts'][i]['sha256']==r['sha256'] and m.file(i).name==r['path']]
        need(len(hits)==1,'missing/aliased exact native scene rig '+who)
        i=hits[0];p=N.pin(m,i,'skeleton');need(direct.get(i)==p,'scene rig is not exact direct native motion input '+who)
        key=q['skeleton'];need(key not in keys or keys[key]==i,'one stage skeleton key has conflicting native rig roles')
        keys[key]=i;scene[who]=p
    need(set(selected)=={v['id'] for v in scene.values()},'foreign or missing direct native scene rig')
    return scene

def turn_rig_roles(S,scene):
    rigs={}
    for r in S['requests']:
        if 'grounded_target_turn' not in (r.get('params') or {}):continue
        aid=r['id'];p=scene[r['actor']]
        need(aid not in rigs and r['params']['grounded_target_turn']['rig_sha256']==p['sha256'],'foreign exact turning actor rig')
        rigs[aid]=p
    need(rigs,'no source turn rig')
    return rigs

def diagnostic_source_base(m,ids,guards=()):
    from motion.seat_cycle_force_work import report_siblings
    need(len(guards)==len(set(guards)) and not set(ids)&set(guards),'duplicate or aliased diagnostic force guard')
    reports=[i for i in [*ids,*guards] if m.d['artifacts'][i]['kind']=='report']
    need(all(m.d['artifacts'][i]['kind'] in ('code','report') for i in guards),'foreign diagnostic force guard')
    ids=[i for i in selected_data(m,ids) if m.d['artifacts'][i]['kind']!='report'];qi=N.one(m,ids,GR.KIND);q,Q=read(m,qi,GR.KIND)
    need(m.d['artifacts'][qi]['draft'] is True and Q['format']==GR.FORMAT and Q['status']=='REPRODUCED_NATIVE_DIAGNOSTIC' and Q['production_eligible'] is False,'positive independently reproduced diagnostic target turn required')
    N.ancestry(m,qi);all_direct=N.direct(m,qi);direct={i:v for i,v in all_direct.items() if m.d['artifacts'][i]['kind'] not in ('code','report')};need(Q['parents']==direct,'exact proof source parent roster differs')
    need(set(ids)=={qi,*Q['parents']},'missing/foreign direct actual source turn proof inputs')
    roles={k:N.one(m,ids,k) for k in ('plan-2','metric-layout','stage','motion')}
    p,P=read(m,roles['plan-2'],'plan-2');l,L=read(m,roles['metric-layout'],'metric-layout');s,S=read(m,roles['stage'],'stage');n,M=read(m,roles['motion'],'motion')
    need(Q['stage_sha256']==s['sha256'] and Q['motion_sha256']==n['sha256'],'source/native proof differs from exact registered bytes')
    model=[i for i in ids if m.d['artifacts'][i]['kind']=='data' and m.file(i).resolve()==W.MODEL.resolve()];need(len(model)==1,'exact installed model proof data required')
    order=F.recipe(P,S,M,Q);scene=scene_rig_roles(m,ids,S,M,roles['motion']);rigs=turn_rig_roles(S,scene)
    need(set(order['turns'])==set(rigs) and all(order['turns'][a]['rig_sha256']==q['sha256'] for a,q in rigs.items()),'wrong exact source turn measurement subset')
    need(set(ids)=={qi,*roles.values(),*model,*[v['id'] for v in scene.values()]},'foreign or missing direct actual source force scene scope')
    siblings=report_siblings(m,list(direct),reports)
    inherited=report_siblings(m,list(direct),[i for i,v in all_direct.items() if v['kind']=='report']+[N.ref(m,r)['id'] for r in m.d['artifacts'][qi].get('guard_parents',[]) if m.d['artifacts'][r['id']]['kind']=='report'])
    technical=N.live(m,qi,'grounded-turn',GR.RULES)
    return dict(nonsemantic_report_siblings=dict(selected={i:dict(pin=N.pin(m,i),sibling_of=j,role='guard' if i in guards else 'selected') for i,j in siblings.items()},proof={i:dict(pin=N.pin(m,i),sibling_of=j) for i,j in inherited.items()}),proof=q,plan=p,layout=l,stage=s,motion=n,scene_rigs=scene,rigs=rigs,model=N.pin(m,model[0]),technical=technical,recipe=order,parents=pins(m,ids)),P,S,M
def diagnostic_work_payload(m,ids,guards=()):
    scope,_,_,_=diagnostic_source_base(m,ids,guards)
    return dict(format=DIAG_WORK+'-3',status='MISSING_INDEPENDENT_GROUNDED_TURN_CALIBRATION_AND_DYNAMIC_TRACE',scope=scope,production_eligible=False)
def code_guards(m,a,mode):
    out=[]
    for r in a.get('guard_parents',[]):
        p=N.ref(m,r);need(p['kind']=='code' or (mode==WORK and p['kind']=='articulation') or (mode==DIAG_WORK and p['kind']=='report'),'source force metadata guard cannot supply semantic evidence');out.append(p['id'])
    return out
def articulation_guards(m,ids,guards,mode):
    # Articulation is a guard, not a substitute for a direct skeleton.
    from gates import bodies as B
    from studio import policy as PL
    need(len(guards)==len(set(guards)) and not set(ids)&set(guards),'duplicate or aliased source force guard')
    A=m.d['artifacts'];extra=[i for i in guards if A[i]['kind']!='code']
    if mode==DIAG_WORK:
        need(all(A[i]['kind']=='report' for i in extra),'only exact nonsemantic worker reports may guard diagnostic force work');return {}
    need(mode==WORK or not extra,'only actual WORK accepts exact articulation guards')
    if mode!=WORK:return {}
    need(all(A[i]['kind']=='articulation' for i in extra),'unrelated force work guard')
    rigs=[i for i in selected_data(m,ids) if A[i]['kind']=='skeleton']
    matched={}
    def found(i,g):
        try:N.live(m,i,g,PL.POLICY['gates']['articulation'][g]);return 'PASS'
        except (Exception,SystemExit):return None
    for rig in rigs:
        q=[j for j in extra if any(r['id']==rig for r in A[j]['parents'])]
        need(len(q)==1 and q[0] not in matched.values(),'missing/duplicate exact distinct rig articulation guard')
        j=q[0];N.ancestry(m,j)
        need(not A[j]['draft'] and not any(A[a]['draft'] for a in m._all_upstream(j)) and B.guarded_articulation(m,rig,extra,found),'unverified or stale actual rig articulation guard')
        matched[rig]=j
    need(set(extra)==set(matched.values()),'foreign articulation guard not matched to exactly one direct rig')
    return matched

def entries(m,ids,guards):
    all_ids=list(dict.fromkeys([*ids,*guards]));need(set(ids)&set(guards)==set(),'ambiguous direct and guard implementation role')
    E={}
    for i in all_ids:
        q=N.pin(m,i);a=m.d['artifacts'][i]
        need(i not in guards or a['kind']=='code','semantic guard-only force role forbidden')
        E[i]=dict(path=str(m.file(i).resolve()),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draft=a['draft'],draws=a.get('draws'),**({'guard_parents':a['guard_parents']} if a.get('guard_parents') else {}))
    return E
def replay_non_draft_source_roles(m,ids,guards=()):
    """Structural exact non-draft role graph and independent native recheck.
    This calculation alone is NOT source permission or measured authority.
    Allows explicit disposable numeric fixture exercise of the acyclic graph."""
    sem=selected_data(m,ids);need(all(m.d['artifacts'][i]['draft'] is False for i in sem),'draft source/motion cannot establish non-draft force work scope')
    for i in sem:
        N.ancestry(m,i);need(not any(m.d['artifacts'][a]['draft'] for a in m._all_upstream(i)),'draft ancestor cannot enter actual source force work scope')
    roles={k:N.one(m,sem,k) for k in ('plan-2','metric-layout','stage','motion')}
    p,P=read(m,roles['plan-2'],'plan-2');l,L=read(m,roles['metric-layout'],'metric-layout');s,S=read(m,roles['stage'],'stage');n,M=read(m,roles['motion'],'motion')
    model=[i for i in sem if m.d['artifacts'][i]['kind']=='data' and m.file(i).resolve()==W.MODEL.resolve()];need(len(model)==1,'exact installed model proof data required')
    scene=scene_rig_roles(m,sem,S,M,roles['motion']);rigs=turn_rig_roles(S,scene)
    need(set(sem)=={*roles.values(),*model,*[v['id'] for v in scene.values()]},'foreign or missing exact direct source/metric/native/scene rig role')
    # Exact original F3, finite target geometry and heading actually checked;
    # inline diagnostic metadata, not a registered draft ancestor.
    verify_code(m,ids,guards,WORK);Q=GR.build(entries(m,ids,[i for i in guards if m.d['artifacts'][i]['kind']=='code']),diagnostic=True)
    need(Q['parents']==pins(m,sem) and Q['stage_sha256']==s['sha256'] and Q['motion_sha256']==n['sha256'],'inline proof source byte roster differs')
    order=F.recipe(P,S,M,Q);need(set(order['turns'])==set(rigs) and all(order['turns'][a]['rig_sha256']==q['sha256'] for a,q in rigs.items()),'wrong exact source turn work scope')
    return dict(proof=dict(inline_remeasurement_sha256=sha(Q),authority='INDEPENDENT_NUMERIC_TARGET_TURN_CHECK_ONLY'),plan=p,layout=l,stage=s,motion=n,scene_rigs=scene,rigs=rigs,model=N.pin(m,model[0]),recipe=order,parents=pins(m,sem)),P,S,M
def source_base(m,ids,guards=()):
    # Closed qualification route; no draft diagnostic ancestor or source
    # approval is inferred from a non-draft artifact flag.
    sem=selected_data(m,ids);need(all(m.d['artifacts'][i]['draft'] is False for i in sem),'draft source/motion cannot establish non-draft force work scope')
    need(m.source_ok(),'current exact owner source permission required for non-draft work scope')
    pi=N.one(m,sem,'plan-2');_,P=read(m,pi,'plan-2')
    need(P.get('reader',{}).get('recorded_as')=='live','synthetic fixture source cannot establish non-draft measurement work')
    from policy import POLICY
    actual=[dict(artifact=pi,**N.live(m,pi,'plan',POLICY['gates']['plan-2']['plan']))]
    for i in sem:
        if m.d['artifacts'][i]['kind']=='skeleton':
            _,sk=read(m,i,'skeleton');need(sk.get('fixture') is False,'synthetic body rig cannot establish actual force work scope')
            actual.append(dict(artifact=i,**N.live(m,i,'skeleton',POLICY['gates']['skeleton']['skeleton'])))
    guarded=articulation_guards(m,ids,guards,WORK)
    scope,P,S,M=replay_non_draft_source_roles(m,ids,guards);scope['technical']=actual;scope['articulation_guards']={rig:N.pin(m,j,'articulation') for rig,j in guarded.items()}
    return scope,P,S,M
def work_payload(m,ids,guards=()):
    scope,_,_,_=source_base(m,ids,guards)
    return dict(format=WORK+'-3',status='MISSING_INDEPENDENT_GROUNDED_TURN_CALIBRATION_AND_DYNAMIC_TRACE',scope=scope,production_eligible=False)
def work_current(m,i):
    _,d=read(m,i,WORK);a=m.d['artifacts'][i]
    need(a['draft'] is False and d==work_payload(m,list(N.direct(m,i)),code_guards(m,a,WORK)),'stale exact non-draft grounded turn force work order')
    return d
def original(m,i,roots):
    p,d=read(m,i,'data');a=m.d['artifacts'][i];need(i in roots and all(roots[i][k]==p[k] for k in ('sha256','fp','version')) and a['draft'] is False and not a['parents'] and not a.get('guard_parents'),'measurement must be original current owner-scoped raw source, not synthesized by worker')
    return p,d
def review_payload(m,ids,*,_prequalification=False):
    ids=selected_data(m,ids);wi=N.one(m,ids,WORK)
    if _prequalification:
        # Exact existing non-draft metadata and ancestry only. The closed
        # ordinary review computation below ALWAYS reruns work_current and
        # actual live source/rig gates; this private path only recognizes the
        # one force-hold dependency for preparation, never emits an artifact.
        _,w=read(m,wi,WORK);N.ancestry(m,wi);need(m.d['artifacts'][wi]['draft'] is False and w.get('format')==WORK+'-3' and w.get('production_eligible') is False,'not exact non-draft force work')
        want={i:q for i,q in N.direct(m,wi).items() if m.d['artifacts'][i]['kind']!='code'}
        need(w['scope']['parents']==want,'work source direct parent roster differs')
        q=w['scope'];_,st=read(m,q['stage']['id'],'stage');_,mo=read(m,q['motion']['id'],'motion');scene=scene_rig_roles(m,list(want),st,mo,q['motion']['id']);need(q['scene_rigs']==scene and q['rigs']==turn_rig_roles(st,scene),'work scene or turning measurement roles differ')
    else:w=work_current(m,wi)
    q=w['scope'];order=q['recipe'];base=[i for i in ids if i!=wi]
    need(m.source_ok(),'current exact owner-signed source permission required')
    _,P=read(m,q['plan']['id'],'plan-2');need(P.get('reader',{}).get('recorded_as')=='live' and not m.d['artifacts'][q['plan']['id']]['draft'],'source plan fixture/draft cannot establish actual physical measurement authority')
    for i in (q['stage']['id'],q['motion']['id'],q['layout']['id']):need(m.d['artifacts'][i]['draft'] is False,'draft physical source/stage/motion cannot establish measured source force authority')
    import policy as POL
    from character import skeleton as SK
    actual=[]
    for i,g in [(q['plan']['id'],'plan'),*[(i,'skeleton') for i in sorted({v['id'] for v in q['scene_rigs'].values()})]]:
        a=m.d['artifacts'][i];need(a['draft'] is False,'draft source rig or plan')
        if g=='skeleton':
            _,sk=read(m,i,'skeleton');need(sk.get('fixture') is False,'synthetic fixture rig cannot establish measured force authority')
        if not _prequalification:actual.append(N.live(m,i,g,POL.POLICY['gates'][a['kind']][g]))
    roots={v['id']:v for v in m.d['source']['scope']['inputs']};cals={};traces={};obs={}
    for i in base:
        pin,d=original(m,i,roots);aid=d.get('action');need(aid in order['turns'],'foreign exact source measurement action')
        turn=order['turns'][aid]
        if d.get('format')==F.FORMAT:
            need(aid not in cals,'duplicate exact source force calibration');cals[aid]=(pin,d)
        elif d.get('format')==F.OBS:
            need(aid not in traces,'duplicate exact measured dynamic source trace');traces[aid]=(pin,d)
        elif d.get('format')==MEASURE:
            exact(d,'format actor action rig_sha256 field unit value instrument source_identity','exact independent calibration observation')
            field=d['field'];need(field in F.FIELDS and (aid,field) not in obs and all(d[x]==turn[x] for x in ('actor','action','rig_sha256')) and all(type(d[x]) is str and d[x].strip() for x in ('instrument','source_identity')),'foreign or duplicate source observation role')
            obs[aid,field]=(pin,d)
        else:raise ValueError('foreign source force calibration input')
    need(set(cals)==set(traces)==set(order['turns']) and set(obs)=={(a,f) for a in cals for f in F.FIELDS},'missing complete independent calibrated material/rig/dynamics source roster')
    records={}
    _,native=read(m,q['motion']['id'],'motion')
    for aid,(pin,c) in cals.items():
        _,rig=read(m,q['rigs'][aid]['id'],'skeleton');sk=SK.Skeleton(rig);F.validate(c,order,sk,measured=True)
        rr={}
        for field,(unit,value) in F.fields(c).items():
            op,d=obs[aid,field];need(d['unit']==unit and W.canon(d['value'])==W.canon(value),'independently measured source value/unit differs: '+field)
            if field=='body_parcels':need(c['body_parcels']['evidence']['sha256']==op['sha256'],'body parcel calibration lacks exact independent original source hash')
            rr[field]=dict(pin=op,unit=unit,value_sha256=sha(value),instrument=d['instrument'],source_identity=d['source_identity'])
        tp,t=traces[aid]
        need(t.get('source_class')=='INDEPENDENT_MEASURED' and t.get('recipe_sha256')==sha(order) and t.get('calibration_sha256')==sha(c) and all(t.get(k)==order['turns'][aid][k] for k in ('actor','action','rig_sha256')) and all(type(t.get(k)) is str and t[k].strip() for k in ('instrument','source_identity')),'foreign or synthetic exact dynamic trace')
        F.trace_validate(t,c,order,F.trace_roster(native,order['turns'][aid]),sk.data['mass_kg'],sk.height,measured=True)
        records[aid]=dict(calibration=pin,observations=rr,dynamic_trace=dict(pin=tp,instrument=t['instrument'],source_identity=t['source_identity']))
    return dict(format=REVIEW+'-3',work= N.pin(m,wi,WORK),recipe_sha256=sha(order),source_scope_sha256=sha(m.d['source']['scope']),source_permission_sha256=sha(m.d['source']),source_readers=[v['name'] for v in P['reader'].get('readers',[])],actual_source_checks=actual,records=records,production_eligible=False)
def review_row(m,i,role):
    _,r=read(m,i,REVIEW);need(role in (RG,OG) and m.d['artifacts'][i]['draft'] is False and r==review_payload(m,list(N.direct(m,i))),'stale/noncurrent source force review')
    return dict(rule=role,verdict='PASS',observed='Exact current original independent calibrated body, material, support and measured dynamic records reviewed; no numerical or production waiver',witness=dict(review=N.pin(m,i),recipe_sha256=r['recipe_sha256'],scope_sha256=r['source_scope_sha256'],records_sha256=sha(r['records'])))
def review_current(m,i):
    _,d=read(m,i,REVIEW);r=review_row(m,i,RG);o=review_row(m,i,OG);rv=N.signed(m,i,RG,RR,'reviewer',r);ov=N.signed(m,i,OG,OR,'owner',o)
    norm=lambda x:re.sub(r'\W+','',str(x).casefold())
    authors={norm(v['source_identity']) for a in d['records'].values() for v in [*a['observations'].values(),a['dynamic_trace']]}
    need(rv['by']!=ov['by'] and rv['key_id']!=ov['key_id'] and norm(rv['by']) not in authors|{norm(x) for x in d['source_readers']},'independent source calibration reviewer cannot be owner, source reader or measurement author')
    return d,dict(reviewer=sha(rv),owner=sha(ov))
def authority_payload(m,ids):
    ids=selected_data(m,ids);wi=N.one(m,ids,WORK);ri=N.one(m,ids,REVIEW);mi=N.one(m,ids,'motion');need(set(ids)=={wi,ri,mi},'exact selected current motion/work/review required')
    w=work_current(m,wi);r,signs=review_current(m,ri);q=w['scope'];need(r['work']==N.pin(m,wi,WORK) and q['motion']==N.pin(m,mi,'motion'),'foreign current motion/work force authority')
    _,S=read(m,q['stage']['id'],'stage');_,M=read(m,mi,'motion');order=q['recipe'];cals={};traces={}
    for aid,d in r['records'].items():
        cals[aid]=read(m,d['calibration']['id'],'data')[1];traces[aid]=read(m,d['dynamic_trace']['pin']['id'],'data')[1]
    refs=q['scene_rigs'];paths={}
    with tempfile.TemporaryDirectory(prefix='grounded-turn-force-authority-') as td:
        root=Path(td)
        for v in refs.values():
            path=m.file(v['id']);raw=path.read_bytes();need(W.sha(raw)==v['sha256'],'actual force source rig changed')
            dst=root/path.name;need(not dst.exists() or dst.read_bytes()==raw,'force rig basename collision');dst.write_bytes(raw)
        report=F.numeric(S,M,order,cals,root,traces=traces,measured=True)
    ready=F.qualified_result(report,order)
    need(m.source_ok(),'source permission changed during exact physical authority')
    return dict(format=KIND+'-3',status='SIGNED_EXACT_MEASURED_GROUNDED_TURN_FORCE_SCOPE' if ready else 'HOLD_FORCE_MODEL_OR_MEASURED_TRACE',source_authority='MEASURED_GROUNDED_TURN_FORCE_SCOPE_VERIFIED' if ready else 'UNVERIFIED',clears_grounded_turn_force_hold_only=ready,measurement_scope_verified=True,production_eligible=False,work=N.pin(m,wi),review=N.pin(m,ri),motion=N.pin(m,mi),source_permission_sha256=sha(m.d['source']),signatures=signs,report=report)
def gate(c,mode):
    rule,ver,fn,kind=(('GTRF-DIAG-01',DIAG_RULES,diagnostic_work_payload,DIAG_WORK) if mode==DIAG_WORK else ('GTRF-WORK-01',WORK_RULES,work_payload,WORK) if mode==WORK else ('GTRF-REVIEW-01',REVIEW_RULES,review_payload,REVIEW) if mode==REVIEW else ('GTRF-AUTH-01',RULES,authority_payload,KIND))
    def row(v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:500],expected='exact independently measured source-bound turn force scope only, no production waiver',evidence=dict(kind='measured',source='live direct source material/rig/calibration and independent native force review',checker=WORKER,checker_version=ver,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);N.ancestry(m,c.id);a=m.d['artifacts'][c.id]
        need(a['kind']==kind and a['draft']==(mode==DIAG_WORK),'wrong source turn force successor kind/draft')
        guards=code_guards(m,a,mode);ids=list(N.direct(m,c.id));articulation_guards(m,ids,guards,mode);verify_code(m,ids,guards,mode);d=fn(m,ids,guards) if mode in (WORK,DIAG_WORK) else fn(m,ids);need(c.file.read_bytes()==W.canon(d)+b'\n','published source turn force record differs from live exact replay')
        return [row('FAIL' if mode==KIND and not d['clears_grounded_turn_force_hold_only'] else 'PASS','exact measured-source force model status '+d.get('status','reviewed scope only')+'; no global production authorization')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def diagnostic_work_gate(c):return gate(c,DIAG_WORK)
def work_gate(c):return gate(c,WORK)
def review_gate(c):return gate(c,REVIEW)
def authority_gate(c):return gate(c,KIND)
def permits_prequalification_hold(m,selected,mode,declared,blocker):
    """Exact single scoped metadata preparation exception for the force
    hold that this route itself must resolve. Never permits another FAIL,
    draft, review, owner gate, or any output outside these three modes."""
    try:
        if mode not in (WORK,REVIEW,KIND) or declared!=declaration(mode,declared['id']):return False
        if blocker.get('code')!='GROUNDED TURN FORCE SOURCE HOLD' or blocker.get('gate')!=SG:return False
        ids=selected_data(m,selected)
        if not m.source_ok():return False
        if any(m.d['artifacts'][i]['draft'] or any(m.d['artifacts'][a]['draft'] for a in m._all_upstream(i)) for i in ids):return False
        if mode==WORK:
            mi=N.one(m,ids,'motion')
            # The full work_payload subsequently independently remeasures
            # GR.build, actual source plan/rig checks and exact direct roles.
            stage=N.one(m,ids,'stage');pi=N.one(m,ids,'plan-2');li=N.one(m,ids,'metric-layout');_,P=read(m,pi,'plan-2')
            need(P.get('reader',{}).get('recorded_as')=='live','source fixture not actual work preparation')
            _,S=read(m,stage,'stage');_,M=read(m,mi,'motion');scene=scene_rig_roles(m,ids,S,M,mi);turn_rig_roles(S,scene)
            rigs={v['id'] for v in scene.values()}
            need(all(read(m,i,'skeleton')[1].get('fixture') is False for i in rigs),'missing or fixture exact source scene rig')
            model=[i for i in ids if m.d['artifacts'][i]['kind']=='data' and m.file(i).resolve()==W.MODEL.resolve()]
            need(len(model)==1 and set(ids)=={mi,pi,li,stage,*rigs,*model},'foreign/missing semantic preparation scene role')
            need(stage in N.direct(m,mi),'actual selected motion not from exact selected stage')
            need(not any(m.d['artifacts'][i]['kind'] in (GR.KIND,DIAG_WORK) for i in ids),'diagnostic artifact cannot enter actual preparation')
        elif mode==REVIEW:
            wi=N.one(m,ids,WORK);_,w=read(m,wi,WORK);mi=w['scope']['motion']['id']
            need(w['scope']['motion']==N.pin(m,mi,'motion') and mi in N.direct(m,wi),'source review does not descend from exact actual work motion')
            # Exact original owner-scope measured field/calibration and dynamic
            # trace roster, including actor/rig/material/native tick bindings.
            # Does not write/sign/review anything; the full closed coordinator
            # performs independent live proof and gate replay again.
            r=review_payload(m,ids,_prequalification=True);need(r['work']==N.pin(m,wi,WORK),'wrong direct review work source')
        else:
            mi=N.one(m,ids,'motion');wi=N.one(m,ids,WORK);ri=N.one(m,ids,REVIEW);need(set(ids)=={mi,wi,ri},'wrong exact qualification inputs')
            _,w=read(m,wi,WORK);_,r=read(m,ri,REVIEW);need(w['scope']['motion']==N.pin(m,mi,'motion') and r['work']==N.pin(m,wi,WORK),'foreign actual motion work/review')
        return blocker.get('artifact')==mi
    except (Exception,SystemExit):return False

def target_motion(m,i):
    A=m.d['artifacts']
    if A[i]['kind']!='motion':return False
    stages=[p['id'] for p in A[i]['parents'] if A[p['id']]['kind']=='stage']
    try:return any(any('grounded_target_turn' in (r.get('params') or {}) for r in read(m,s,'stage')[1].get('requests',[])) for s in stages)
    except Exception:return bool(stages)

def verified_authority(m,j,i):
    A=m.d['artifacts'];N.ancestry(m,j);_,d=read(m,j,KIND)
    exact(d,'format status source_authority clears_grounded_turn_force_hold_only measurement_scope_verified production_eligible work review motion source_permission_sha256 signatures report','malformed exact measured authority record')
    need(A[j]['draft'] is False and not any(A[a]['draft'] for a in m._all_upstream(j)) and d['format']==KIND+'-3' and d['motion']==N.pin(m,i,'motion') and d['status']=='SIGNED_EXACT_MEASURED_GROUNDED_TURN_FORCE_SCOPE' and d['source_authority']=='MEASURED_GROUNDED_TURN_FORCE_SCOPE_VERIFIED' and d['clears_grounded_turn_force_hold_only'] is True and d['measurement_scope_verified'] is True and d['production_eligible'] is False,'foreign or held source turn successor')
    need(m.source_ok() and d['source_permission_sha256']==sha(m.d['source']),'stale source permission')
    report=d['report'];wp,wr=read(m,d['work']['id'],WORK);rp,rr=read(m,d['review']['id'],REVIEW)
    parent(m,j,[i,wp['id'],rp['id']])
    need(wp==d['work'] and rp==d['review'] and rr['work']==wp and wr['scope']['motion']==d['motion'] and F.qualified_result(report,wr['scope']['recipe']),'actual measured dynamic force proof not complete')
    N.live(m,j,SG,RULES)
    return True

def verified_qualification_guards(m,selected,guards):
    # Guard candidates are explicitly supplied, not looked up in manifest.
    # Only direct/ancestor semantic motion selected by this worker can match.
    A=m.d['artifacts'];need(len(guards)==len(set(guards)) and not set(guards)&set(selected),'duplicate or aliased qualification guard')
    ids=set()
    def data_ancestry(i):
        if i in ids:return
        N.pin(m,i);ids.add(i)
        for j in N.direct(m,i):data_ancestry(j)
    for i in selected:data_ancestry(i)
    motions=[i for i in ids if target_motion(m,i)]
    accepted=[];used=set()
    for j in guards:
        if A[j]['kind']!=KIND:continue
        _,d=read(m,j,KIND);need(type(d.get('motion')) is dict and type(d['motion'].get('id')) is str,'malformed selected qualification motion pin');i=d['motion']['id']
        need(i in motions and i not in used,'foreign, duplicate or no selected target turn motion for qualification guard')
        verified_authority(m,j,i);used.add(i);accepted.append(j)
    return tuple(accepted)

def frontier_qualification_guards(m,selected,guards):
    """Closed source-neutral production frontier; absence is not a waiver.

    Every canonical consumer directly selects its exact native motion. Read
    only that scope to decide whether turn evidence is owed, not unrelated
    source or media ancestors. Existing strict guard verification remains
    authoritative once a guard is supplied.
    """
    A=m.d['artifacts']
    need(len(selected)==len(set(selected)) and len(guards)==len(set(guards)) and not set(selected)&set(guards),'duplicate or aliased frontier qualification roles')
    motions=[i for i in selected if A[i]['kind']=='motion'];need(len(motions)==1,'exact one direct native motion required at turn qualification frontier')
    i=motions[0];N.pin(m,i,'motion')
    st=[r for r in A[i]['parents'] if A[r['id']]['kind']=='stage']
    need(len(st)==1,'missing unique exact direct native stage at turn qualification frontier')
    N.ref(m,st[0]);_,stage=read(m,st[0]['id'],'stage')
    need(type(stage.get('requests')) is list and all(type(r) is dict and type(r.get('params') or {}) is dict for r in stage['requests']),'malformed current native stage action scope')
    target=any('grounded_target_turn' in (r.get('params') or {}) for r in stage['requests'])
    present=[j for j in guards if A[j]['kind']==KIND]
    need(len(present)==int(target),'missing exact grounded turn force authority at source qualification frontier' if target else 'foreign grounded turn force authority for non-turn source motion')
    if not target:return ()
    accepted=verified_qualification_guards(m,selected,guards)
    need(set(accepted)==set(present),'exact current source turn force authority required')
    return accepted

def production_hold(m,selected,makes,*,qualification_scope=None):
    """Only explicit current scoped authority can clear its own motion hold."""
    A=m.d['artifacts'];out=[];scope=selected if qualification_scope is None else qualification_scope
    for i in selected:
        if not target_motion(m,i):continue
        valid=[]
        for j in scope:
            if A[j]['kind']!=KIND:continue
            try:
                verified_authority(m,j,i);valid.append(j)
            except (Exception,SystemExit):continue
        if len(valid)!=1:out.append(dict(code='GROUNDED TURN FORCE SOURCE HOLD',artifact=i,gate=SG,detail='Missing unique current exact signed measured dynamic torque/pressure/material/rig proof; numeric diagnostics cannot authorize it'))
    return out
REGISTRY=[]
for rule,purpose,kind,checker,controls,faults in (
    ('GTRF-DIAG-01','exact diagnostic source turn force work order (no production ancestry)',DIAG_WORK,'diagnostic_work_gate',['f6_grounded_turn_force:test_actual_two_native_force_work_and_model_scopes'],['f6_grounded_turn_force:test_wrong_fixture_and_foreign_measurement_refuse']),
    ('GTRF-WORK-01','exact current non-draft source turn force work order, no inferred calibration',WORK,'work_gate',['f6_grounded_turn_force:test_acyclic_non_draft_numeric_source_roles_no_diagnostic_parent'],['f6_grounded_turn_force:test_wrong_fixture_and_foreign_measurement_refuse']),
    ('GTRF-REVIEW-01','exact original independently measured body/sole/ground and dynamic observation roster',REVIEW,'review_gate',['f6_grounded_turn_force:test_paired_math_contact_wrench_and_observed_trace'],['f6_grounded_turn_force:test_wrong_fixture_and_foreign_measurement_refuse']),
    ('GTRF-AUTH-01','exact current signed independent measured actual turn force and source scope',KIND,'authority_gate',['f6_grounded_turn_force:test_paired_math_contact_wrench_and_observed_trace','f6_grounded_turn_force:test_exact_qualification_algebra_only_not_source_approval'],['f6_grounded_turn_force:test_wrong_fixture_and_foreign_measurement_refuse'])):
    REGISTRY.append(dict(id=rule,family=kind,purpose=purpose,applies_to=['studio'],inputs={DIAG_WORK:[GR.KIND,'plan-2','stage-1','motion-3','skeleton-1'],WORK:['plan-2','metric-layout-1','stage-1','motion-3','skeleton-1'],REVIEW:[WORK,F.FORMAT,F.OBS,MEASURE],KIND:['motion-3',WORK,REVIEW]}[kind],unit='item',tolerance='exact current source/rig/material/force, bounded independent trace uncertainty and native support',tolerance_source='actual independent measured source calibration; not a production waiver',department='movement',severity='blocking',checker=WORKER+':gate',controls=controls,faults=faults))
next(r for r in REGISTRY if r['id']=='GTRF-DIAG-01')['faults'].append('f6_grounded_turn_force:test_diagnostic_force_worker_exact_native_receipts_only')
next(r for r in REGISTRY if r['id']=='GTRF-AUTH-01')['faults'].append('grounded_turn_force_routes:test_low_level_release_guard_keeps_turn_force_held_without_evidence')
def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,mode,code_only=False):
    need(mode in MODES and declared==declaration(mode,declared['id']) ,'only exact selected grounded turn force inputs/output')
    articulation_guards(m,selected_ids,guards,mode);verify_code(m,selected_ids,guards,mode);d=work_payload(m,selected_ids,guards) if mode==WORK else diagnostic_work_payload(m,selected_ids,guards) if mode==DIAG_WORK else {REVIEW:review_payload,KIND:authority_payload}[mode](m,selected_ids)
    fresh=Manifest(m.path,project=m.project,trust=m.trust);need(fresh.d==m.d,'source force graph changed during stage')
    f=Path(output)/declared['path'];f.parent.mkdir(parents=True,exist_ok=True);need(not f.exists(),'never overwrite force source successor');f.write_bytes(W.canon(d)+b'\n')
    return dict(status=d.get('status','review source scope only'),production_eligible=False,sha256=W.sha(f.read_bytes()))
if __name__=='__main__':raise SystemExit('Use closed ordinary registered coordinator; live enrolled source authority required.')
