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
WORK='grounded-turn-force-work-order';REVIEW='grounded-turn-force-source-review';KIND='grounded-turn-force-authority'
MODES=(WORK,REVIEW,KIND);WORKER='motion/grounded_turn_force_authority.py'
MEASURE='grounded-turn-force-source-observation-1'
RULES='grounded-turn-force-authority-1';WORK_RULES='grounded-turn-force-work-order-1';REVIEW_RULES='grounded-turn-force-review-1'
WG='grounded-turn-force-work';QG='grounded-turn-force-review';SG='grounded-turn-force-authority'
RG='grounded-turn-force-reviewer';OG='grounded-turn-force-owner';RR='grounded-turn-force-reviewer-1';OR='grounded-turn-force-owner-1'
need=F.need;sha=F.sha;exact=F.exact
def selected_data(m,ids):return N.data_ids(m,ids)
def read(m,i,kind):return N.read(m,i,kind)
def parent(m,i,ids):return N.exact_parent_roles(m,i,ids)
def pins(m,ids):return {i:N.pin(m,i) for i in sorted(ids)}
def declaration(mode,i):
    need(mode in MODES and type(i) is str and i.strip(),'wrong exact grounded turn force output role')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def source_base(m,ids):
    ids=selected_data(m,ids);qi=N.one(m,ids,GR.KIND);q,Q=read(m,qi,GR.KIND)
    need(m.d['artifacts'][qi]['draft'] is True and Q['format']==GR.FORMAT and Q['status']=='REPRODUCED_NATIVE_DIAGNOSTIC' and Q['production_eligible'] is False,'positive independently reproduced diagnostic target turn required')
    N.ancestry(m,qi);direct=N.direct(m,qi);need(Q['parents']=={i:v for i,v in direct.items() if m.d['artifacts'][i]['kind']!='code'},'exact proof source parent roster differs')
    need(set(ids)=={qi,*Q['parents']},'missing/foreign direct actual source turn proof inputs')
    roles={k:N.one(m,ids,k) for k in ('plan-2','metric-layout','stage','motion')}
    p,P=read(m,roles['plan-2'],'plan-2');l,L=read(m,roles['metric-layout'],'metric-layout');s,S=read(m,roles['stage'],'stage');n,M=read(m,roles['motion'],'motion')
    need(Q['stage_sha256']==s['sha256'] and Q['motion_sha256']==n['sha256'],'source/native proof differs from exact registered bytes')
    model=[i for i in ids if m.d['artifacts'][i]['kind']=='data' and m.file(i).resolve()==W.MODEL.resolve()];need(len(model)==1,'exact installed model proof data required')
    order=F.recipe(P,S,M,Q);rigs={}
    for a,v in order['turns'].items():
        hits=[i for i in ids if m.d['artifacts'][i]['kind']=='skeleton' and m.d['artifacts'][i]['sha256']==v['rig_sha256']];need(len(hits)==1,'exact source force rig role differs')
        rigs[a]=N.pin(m,hits[0],'skeleton')
    need(set(ids)=={qi,*roles.values(),*model,*[v['id'] for v in rigs.values()]},'foreign or aliased source force scope')
    technical=N.live(m,qi,'grounded-turn',GR.RULES)
    return dict(proof=q,plan=p,layout=l,stage=s,motion=n,rigs=rigs,model=N.pin(m,model[0]),technical=technical,recipe=order,parents=pins(m,ids)),P,S,M
def work_payload(m,ids):
    scope,_,_,_=source_base(m,ids)
    return dict(format=WORK+'-1',status='MISSING_INDEPENDENT_GROUNDED_TURN_CALIBRATION_AND_DYNAMIC_TRACE',scope=scope,production_eligible=False)
def work_current(m,i):
    _,d=read(m,i,WORK);need(m.d['artifacts'][i]['draft'] is True and d==work_payload(m,list(N.direct(m,i))),'stale exact grounded turn force work order')
    return d
def original(m,i,roots):
    p,d=read(m,i,'data');a=m.d['artifacts'][i];need(i in roots and all(roots[i][k]==p[k] for k in ('sha256','fp','version')) and not a['parents'] and not a.get('guard_parents'),'measurement must be original current owner-scoped raw source, not synthesized by worker')
    return p,d
def review_payload(m,ids):
    ids=selected_data(m,ids);wi=N.one(m,ids,WORK);w=work_current(m,wi);q=w['scope'];order=q['recipe'];base=[i for i in ids if i!=wi]
    need(m.source_ok(),'current exact owner-signed source permission required')
    _,P=read(m,q['plan']['id'],'plan-2');need(P.get('reader',{}).get('recorded_as')=='live' and not m.d['artifacts'][q['plan']['id']]['draft'],'source plan fixture/draft cannot establish actual physical measurement authority')
    for i in (q['stage']['id'],q['motion']['id'],q['layout']['id']):need(m.d['artifacts'][i]['draft'] is False,'draft physical source/stage/motion cannot establish measured source force authority')
    import policy as POL
    from character import skeleton as SK
    actual=[]
    for i,g in [(q['plan']['id'],'plan'),*[(v['id'],'skeleton') for v in q['rigs'].values()]]:
        a=m.d['artifacts'][i];need(a['draft'] is False,'draft source rig or plan')
        if g=='skeleton':
            _,sk=read(m,i,'skeleton');need(sk.get('fixture') is False,'synthetic fixture rig cannot establish measured force authority')
        actual.append(N.live(m,i,g,POL.POLICY['gates'][a['kind']][g]))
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
    return dict(format=REVIEW+'-1',work= N.pin(m,wi,WORK),recipe_sha256=sha(order),source_scope_sha256=sha(m.d['source']['scope']),source_permission_sha256=sha(m.d['source']),source_readers=[v['name'] for v in P['reader'].get('readers',[])],actual_source_checks=actual,records=records,production_eligible=False)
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
    refs=q['rigs'];paths={}
    with tempfile.TemporaryDirectory(prefix='grounded-turn-force-authority-') as td:
        root=Path(td)
        for v in refs.values():
            path=m.file(v['id']);raw=path.read_bytes();need(W.sha(raw)==v['sha256'],'actual force source rig changed')
            dst=root/path.name;need(not dst.exists() or dst.read_bytes()==raw,'force rig basename collision');dst.write_bytes(raw)
        report=F.numeric(S,M,order,cals,root,traces=traces,measured=True)
    ready=F.qualified_result(report,order)
    need(m.source_ok(),'source permission changed during exact physical authority')
    return dict(format=KIND+'-1',status='SIGNED_EXACT_MEASURED_GROUNDED_TURN_FORCE_SCOPE' if ready else 'HOLD_FORCE_MODEL_OR_MEASURED_TRACE',source_authority='MEASURED_GROUNDED_TURN_FORCE_SCOPE_VERIFIED' if ready else 'UNVERIFIED',clears_grounded_turn_force_hold_only=ready,measurement_scope_verified=True,production_eligible=False,work=N.pin(m,wi),review=N.pin(m,ri),motion=N.pin(m,mi),source_permission_sha256=sha(m.d['source']),signatures=signs,report=report)
def gate(c,mode):
    rule,ver,fn,kind=(('GTRF-WORK-01',WORK_RULES,work_payload,WORK) if mode==WORK else ('GTRF-REVIEW-01',REVIEW_RULES,review_payload,REVIEW) if mode==REVIEW else ('GTRF-AUTH-01',RULES,authority_payload,KIND))
    def row(v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:500],expected='exact independently measured source-bound turn force scope only, no production waiver',evidence=dict(kind='measured',source='live direct source material/rig/calibration and independent native force review',checker=WORKER,checker_version=ver,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);N.ancestry(m,c.id);a=m.d['artifacts'][c.id]
        need(a['kind']==kind and a['draft']==(mode!=REVIEW),'wrong source turn force successor kind/draft')
        d=fn(m,list(N.direct(m,c.id)));need(c.file.read_bytes()==W.canon(d)+b'\n','published source turn force record differs from live exact replay')
        return [row('FAIL' if mode==KIND and not d['clears_grounded_turn_force_hold_only'] else 'PASS','exact measured-source force model status '+d.get('status','reviewed scope only')+'; no global production authorization')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def work_gate(c):return gate(c,WORK)
def review_gate(c):return gate(c,REVIEW)
def authority_gate(c):return gate(c,KIND)
def production_hold(m,selected,makes):
    """Only an exact live measured authority on this selected motion clears
    the grounded target-turn force/source-specific hold. No forward lookup."""
    import gateset as GS
    A=m.d['artifacts'];out=[]
    for i in selected:
        if A[i]['kind']!='motion':continue
        stages=[p['id'] for p in A[i]['parents'] if A[p['id']]['kind']=='stage']
        try:target=any(any('grounded_target_turn' in (r.get('params') or {}) for r in read(m,s,'stage')[1].get('requests',[])) for s in stages)
        except Exception:target=bool(stages)
        if not target:continue
        valid=[]
        for j in selected:
            if A[j]['kind']!=KIND:continue
            try:
                N.ancestry(m,j);_,d=read(m,j,KIND);need(d['motion']==N.pin(m,i,'motion') and d['status']=='SIGNED_EXACT_MEASURED_GROUNDED_TURN_FORCE_SCOPE' and d['source_authority']=='MEASURED_GROUNDED_TURN_FORCE_SCOPE_VERIFIED' and d['clears_grounded_turn_force_hold_only'] is True and d['measurement_scope_verified'] is True and d['production_eligible'] is False,'foreign or held source turn successor')
                need(m.source_ok() and d['source_permission_sha256']==sha(m.d['source']),'stale source permission')
                report=d['report'];wp,wr=read(m,d['work']['id'],WORK);need(wp==d['work'] and wr['scope']['motion']==d['motion'] and F.qualified_result(report,wr['scope']['recipe']),'actual measured dynamic force proof not complete')
                rows=GS.witness_rows(m,j,A[j]['version'],A[j]['fp'],SG,RULES)
                need(rows and all(v['verdict']=='PASS' for v in rows),'no current independent source turn force authority gate')
                valid.append(j)
            except (Exception,SystemExit):continue
        if len(valid)!=1:out.append(dict(code='GROUNDED TURN FORCE SOURCE HOLD',artifact=i,gate=SG,detail='Missing unique current exact signed measured dynamic torque/pressure/material/rig proof; numeric diagnostics cannot authorize it'))
    return out
REGISTRY=[]
for rule,purpose,kind,checker,controls,faults in (
    ('GTRF-WORK-01','exact current source turn force work order, no inferred calibration',WORK,'work_gate',['f6_grounded_turn_force:test_actual_two_native_force_work_and_model_scopes'],['f6_grounded_turn_force:test_wrong_fixture_and_foreign_measurement_refuse']),
    ('GTRF-REVIEW-01','exact original independently measured body/sole/ground and dynamic observation roster',REVIEW,'review_gate',['f6_grounded_turn_force:test_paired_math_contact_wrench_and_observed_trace'],['f6_grounded_turn_force:test_wrong_fixture_and_foreign_measurement_refuse']),
    ('GTRF-AUTH-01','exact current signed independent measured actual turn force and source scope',KIND,'authority_gate',['f6_grounded_turn_force:test_paired_math_contact_wrench_and_observed_trace'],['f6_grounded_turn_force:test_wrong_fixture_and_foreign_measurement_refuse'])):
    REGISTRY.append(dict(id=rule,family=kind,purpose=purpose,applies_to=['studio'],inputs=[GR.KIND,F.FORMAT,F.OBS,MEASURE],unit='item',tolerance='exact current source/rig/material/force, bounded independent trace uncertainty and native support',tolerance_source='actual independent measured source calibration; not a production waiver',department='movement',severity='blocking',checker=WORKER+':'+checker,controls=controls,faults=faults))
def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,mode,code_only=False):
    need(mode in MODES and declared==declaration(mode,declared['id']) and not [i for i in guards if m.d['artifacts'][i]['kind']!='code'],'only exact selected grounded turn force inputs/output')
    d={WORK:work_payload,REVIEW:review_payload,KIND:authority_payload}[mode](m,selected_ids)
    fresh=Manifest(m.path,project=m.project,trust=m.trust);need(fresh.d==m.d,'source force graph changed during stage')
    f=Path(output)/declared['path'];f.parent.mkdir(parents=True,exist_ok=True);need(not f.exists(),'never overwrite force source successor');f.write_bytes(W.canon(d)+b'\n')
    return dict(status=d.get('status','review source scope only'),production_eligible=False,sha256=W.sha(f.read_bytes()))
if __name__=='__main__':raise SystemExit('Use closed ordinary registered coordinator; live enrolled source authority required.')
