"""Exact draft-only elevation pressure/torque/material procurement scope.

An existing independent ESTEP geometry/provisional wrench proof is necessary,
never sufficient for measured force or source authority. All semantic motion,
plan, layout, model and scene rigs must be exact selected current parents,
not a receipt, omitted guard, prior source or forged label.
"""
from pathlib import Path
from motion import elevated_step_force as F,elevated_step_record as E,native_turn_authority as N,worker as W
from motion.seat_cycle_force_work import report_siblings
from studio import role_output as RO
from manifest import Manifest
ROOT=Path(__file__).resolve().parents[1]
KIND='elevated-step-force-work-order';RULES=KIND+'-1';GATE='elevated-step-force-work';WORKER='motion/elevated_step_force_work.py'
CODE=(WORKER,'motion/elevated_step_force.py','motion/elevated_step_record.py','motion/elevated_step.py','motion/grounded_jump_force.py','motion/seat_cycle_force.py','motion/seat_cycle_force_work.py','motion/stage.py','motion/solve.py','motion/worker.py','motion/native_turn_authority.py','world/contact_wrench.py','world/prop_calibration.py','world/body_parcels.py','gates/support.py','gates/temporal.py','gates/grasp.py','studio/manifest.py','studio/gateset.py','studio/role_output.py')
need=F.need
def declaration(i):
    need(type(i) is str and i.strip(),'exact elevation force work output id required')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def source(m,ids,guards=()):
    need(len(ids)==len(set(ids)) and len(guards)==len(set(guards)) and not set(ids)&set(guards),'ambiguous elevation force work role identity')
    A=m.d['artifacts'];entries={}
    for i in [*ids,*guards]:
        N.pin(m,i);a=A[i];need(i not in guards or a['kind'] in ('code','report'),'semantic guard-only elevation force source forbidden')
        entries[i]=dict(path=str(m.file(i).resolve()),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draft=a['draft'],draws=a.get('draws'))
    W.registered_code(entries,*(ROOT/f for f in CODE))
    sem=[i for i in N.data_ids(m,ids) if A[i]['kind']!='report'];reports=[i for i in [*ids,*guards] if A[i]['kind']=='report']
    qi=N.one(m,sem,E.KIND);proof,Q=N.read(m,qi,E.KIND);N.ancestry(m,qi)
    need(A[qi]['draft'] is True and Q['format']==E.FORMAT and Q['status']=='REPRODUCED_NATIVE_DIAGNOSTIC' and Q['source_authority']=='UNVERIFIED' and Q['production_eligible'] is False,'not exact current draft independent ESTEP proof')
    all_direct=N.direct(m,qi);direct={i:p for i,p in all_direct.items() if p['kind'] not in ('code','report')}
    inherited=report_siblings(m,list(direct),[i for i,p in all_direct.items() if p['kind']=='report']+[N.ref(m,r)['id'] for r in A[qi].get('guard_parents',[]) if A[r['id']]['kind']=='report'])
    chosen_reports=report_siblings(m,list(direct),reports)
    need(Q['parents']==direct and set(sem)=={qi,*direct},'wrong exact selected independent ESTEP semantic source parents')
    roles={k:N.one(m,list(direct),k) for k in ('plan-2','metric-layout','stage','motion','data')}
    p,P=N.read(m,roles['plan-2'],'plan-2');l,L=N.read(m,roles['metric-layout'],'metric-layout');s,S=N.read(m,roles['stage'],'stage');n,M=N.read(m,roles['motion'],'motion');model=N.pin(m,roles['data'],'data')
    need(m.file(model['id']).resolve()==W.MODEL.resolve(),'foreign body segment model')
    need(A[s['id']]['draft'] is True and A[n['id']]['draft'] is True and Q['stage_sha256']==s['sha256'] and Q['motion_sha256']==n['sha256'],'wrong exact native draft stage/motion proof bytes')
    need(Q.get('original_failures')==0 and Q['wrench']==M.get('solver',{}).get('elevated_step_witness'),'prior actual native F3/geometry/provisional receipt differs')
    roster={q['id']:q for q in S['people']};need(set(roster)==set(M['skeletons']),'wrong actual scene cast')
    rigs={};keys={}
    for who,r in roster.items():
        sk=M['skeletons'][who];hits=[i for i in direct if A[i]['kind']=='skeleton' and A[i]['sha256']==sk['sha256'] and m.file(i).name==sk['path']]
        need(len(hits)==1,'missing exact current source actor rig')
        i=hits[0];key=r['skeleton'];need(key not in keys or keys[key]==i,'aliased exact scene rig');keys[key]=i;rigs[who]=N.pin(m,i,'skeleton')
    need(set(direct)==set(roles.values())|set(keys.values()) and all(N.direct(m,n['id']).get(i)==direct[i] for i in (p['id'],l['id'],s['id'],model['id'],*keys.values())),'missing/foreign exact scene native direct parent')
    # A stale or fabricated PASS in the manifest is insufficient.
    live=N.live(m,qi,'elevated-step',E.RULES)
    recipe=F.recipe(P,S,M)
    need(set(Q['actual_landings'])==set(recipe['steps']) and all(Q['actual_landings'][aid]['landing']==q['effect_i'] and Q['actual_landings'][aid]['actor']==q['actor'] for aid,q in recipe['steps'].items()),'actual independent ESTEP source landing differs')
    return dict(format=RULES,status='HOLD_INDEPENDENT_ELEVATION_FORCE_PRESSURE_SOURCE_CALIBRATION',model_status='NOT_EVALUATED_WITHOUT_EXACT_INDEPENDENT_CALIBRATION',source_authority='UNVERIFIED',production_eligible=False,proof=proof,parents={i:N.pin(m,i) for i in sorted(sem)},source_roles=dict(plan=p,layout=l,stage=s,motion=n,rigs=rigs,model=model),technical=live,recipe=recipe,nonsemantic_report_siblings=dict(selected={i:dict(pin=N.pin(m,i),sibling_of=j,role='guard' if i in guards else 'selected') for i,j in chosen_reports.items()},proof={i:dict(pin=N.pin(m,i),sibling_of=j) for i,j in inherited.items()}))
def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,mode=KIND,code_only=False):
    need(mode==KIND and declared==declaration(declared['id']),'wrong exact draft elevation work route')
    if code_only:need(output is None,'code-only no output');return dict(mode=KIND,production_eligible=False)
    d=source(m,selected_ids,guards);fresh=Manifest(m.path,project=m.project,trust=m.trust);need(m.d==fresh.d,'elevation force source graph changed')
    path=Path(output)/declared['path'];path.parent.mkdir(parents=True,exist_ok=True);need(not path.exists(),'never overwrite elevation work order');path.write_bytes(W.canon(d)+b'\n')
    return dict(status=d['status'],production_eligible=False,sha256=W.sha(path.read_bytes()))
def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule='ESTEPFORCE-WORK-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:600],expected='current exact independent ESTEP proof and actual source/rig/surface pressure procurement; model/source/production held',evidence=dict(kind='measured',source='live independent native elevation proof and exact current direct source bytes',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);a=m.d['artifacts'][c.id];N.ancestry(m,c.id)
        need(a['kind']==KIND and a['draft'] is True,'elevation work must be exact typed draft')
        d=source(m,list(N.direct(m,c.id)),[N.ref(m,r)['id'] for r in a.get('guard_parents',[])])
        need(c.file.read_bytes()==W.canon(d)+b'\n','published elevation force work differs from current source scope')
        return [row('PASS','exact current draft pressure/force work order reproduced; calibrated model and production authority still held')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id='ESTEPFORCE-WORK-01',family=KIND,purpose='exact source native elevation force calibration procurement scope, nonwaivable physical hold',applies_to=['studio'],inputs=[E.KIND,'plan-2','metric-layout-1','stage-1','motion-3','skeleton-1'],unit='item',tolerance='exact current independent source/native proof, current rigs and finite surfaces',tolerance_source='current actual native independent provisional geometry/wrench proof; independently calibrated pressure and articulated torque remain owed',department='movement',severity='blocking',checker=WORKER+':gate',controls=['f6_elevated_step_force_work:test_registered_two_draft_work_orders'],faults=['f6_elevated_step_force_work:test_registered_two_draft_work_orders','f6_elevated_step_force_work:test_exact_report_sibling_only'])]
if __name__=='__main__':raise SystemExit('Use exact registered diagnostic source elevation work order; no production approval.')
