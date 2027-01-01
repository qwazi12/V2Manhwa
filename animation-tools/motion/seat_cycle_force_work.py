"""Draft-only registered procurement order for actual seat-force evidence.

No calibrated pressure or force is inferred. The current live independent
seat-cycle checker has already rerun exact native F3/contact and provisional
wrench. Only its exact selected direct source roster is admissible here.
"""
from pathlib import Path
from motion import seat_cycle_force as F,seat_cycle_record as SR,native_turn_authority as N,worker as W
from studio import role_output as RO
from manifest import Manifest
ROOT=Path(__file__).resolve().parents[1]
KIND='seat-cycle-force-work-order';RULES=KIND+'-1';GATE='seat-cycle-force-work';WORKER='motion/seat_cycle_force_work.py'
CODE=(WORKER,'motion/seat_cycle_force.py','motion/seat_cycle_record.py','motion/posture_stage.py','motion/supported_posture.py','motion/grounded_jump_force.py','motion/stage.py','motion/solve.py','motion/worker.py','motion/native_turn_authority.py','world/contact_wrench.py','world/prop_calibration.py','world/body_parcels.py','gates/support.py','gates/temporal.py','gates/grasp.py','studio/manifest.py','studio/gateset.py','studio/role_output.py')
need=F.need
def declaration(i):
    need(type(i) is str and i.strip(),'exact seat force work output id required')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def report_siblings(m,semantic_ids,reports):
    """No report can substitute source evidence. Admit only exact current
    published worker receipts in the selected stage/motion's immutable
    generation, with identical current direct and guard dependency pins."""
    A=m.d['artifacts'];targets=[i for i in semantic_ids if A[i]['kind'] in ('stage','motion')]
    accepted={}
    for j in reports:
        q=N.pin(m,j,'report');a=A[j];N.ancestry(m,j);rp=Path(a['path']).parts
        hits=[]
        for i in targets:
            b=A[i];bp=Path(b['path']).parts
            # Exact native worker receipt next to the stage/motion JSON,
            # identical producer generation and dependency roster.
            if len(bp)<5 or bp[:1]!=('.store',) or rp[:-1]!=bp[:-1] or rp[-1:]!=('receipt.json',):continue
            if bp[-1] not in ('stage.json','motion.json') or a['draft']!=b['draft'] or a['parents']!=b['parents'] or a.get('guard_parents',[])!=b.get('guard_parents',[]):continue
            hits.append(i)
        need(len(hits)==1 and hits[0] not in accepted.values(),'foreign or duplicate nonsemantic seat worker sibling report')
        accepted[j]=hits[0]
    return accepted

def source(m,ids,guards=()):
    # Exact selected data only. Code may be guards but cannot fill a
    # semantic source slot, and no unregistered proof or calibration input.
    need(len(ids)==len(set(ids)) and len(guards)==len(set(guards)) and not set(ids)&set(guards),'ambiguous seat force work input identity')
    E={}
    for i in [*ids,*guards]:
        p=N.pin(m,i);a=m.d['artifacts'][i]
        need(i not in guards or a['kind'] in ('code','report'),'semantic guard-only seat-force source forbidden')
        E[i]=dict(path=str(m.file(i).resolve()),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draft=a['draft'],draws=a.get('draws'))
    W.registered_code(E,*(ROOT/f for f in CODE))
    sem=[i for i in N.data_ids(m,ids) if m.d['artifacts'][i]['kind']!='report'];reports=[i for i in [*ids,*guards] if m.d['artifacts'][i]['kind']=='report'];qi=N.one(m,sem,SR.KIND);q,Q=N.read(m,qi,SR.KIND);N.ancestry(m,qi)
    need(m.d['artifacts'][qi]['draft'] is True and Q['format']==SR.FORMAT and Q['status']=='REPRODUCED_NATIVE_DIAGNOSTIC' and Q['source_authority']=='UNVERIFIED' and Q['production_eligible'] is False,'not exact current draft native seat cycle proof')
    all_direct=N.direct(m,qi);direct={i:p for i,p in all_direct.items() if p['kind'] not in ('code','report')}
    inherited=report_siblings(m,list(direct),[i for i,p in all_direct.items() if p['kind']=='report']+[N.ref(m,r)['id'] for r in m.d['artifacts'][qi].get('guard_parents',[]) if m.d['artifacts'][r['id']]['kind']=='report'])
    selected_reports=report_siblings(m,list(direct),reports)
    need(Q['parents']==direct and set(sem)=={qi,*direct},'missing/foreign exact directly selected native seat proof roles')
    roles={k:N.one(m,list(direct),k) for k in ('plan-2','metric-layout','stage','motion','skeleton','data')}
    p,P=N.read(m,roles['plan-2'],'plan-2');l,L=N.read(m,roles['metric-layout'],'metric-layout');s,S=N.read(m,roles['stage'],'stage');n,M=N.read(m,roles['motion'],'motion');rig=N.pin(m,roles['skeleton'],'skeleton');model=N.pin(m,roles['data'],'data')
    need(m.file(roles['data']).resolve()==W.MODEL.resolve() and set(direct)==set(roles.values()),'foreign model or unsupported multi-actor/object source scope')
    need(m.d['artifacts'][roles['stage']]['draft'] is True and m.d['artifacts'][roles['motion']]['draft'] is True,'seat force work order uses exact draft-native scope only')
    need(Q['stage_sha256']==s['sha256'] and Q['motion_sha256']==n['sha256'],'wrong actual source proof byte identity')
    order=F.recipe(P,S,M)
    need(order['rig_sha256']==rig['sha256'] and M['skeletons'][order['actor']]['path']==m.file(rig['id']).name and all(N.direct(m,n['id']).get(j)==direct[j] for j in (p['id'],l['id'],s['id'],rig['id'],model['id'])),'actual selected source/native rig/model parent differs')
    # This live witness exists only after actual independent checker
    # execution in the current process. A stored PASS cannot qualify.
    technical=N.live(m,qi,'seat-cycle',SR.RULES)
    need(Q['cycle']['original_failures']==0 and Q['cycle']['seat_bearing_start_i']==order['source_effects']['sit'] and Q['cycle']['stand_effect_i']==order['source_effects']['rise'],'current native proof does not match source seat/rise')
    return dict(format=RULES,status='HOLD_MISSING_COMPLETE_CHAIR_AND_INDEPENDENT_CALIBRATION',model_status='NOT_EVALUATED_WITHOUT_EXACT_INDEPENDENT_CALIBRATION',source_authority='UNVERIFIED',production_eligible=False,proof=q,parents={i:N.pin(m,i) for i in sorted(sem)},source_roles=dict(plan=p,layout=l,stage=s,motion=n,rig=rig,model=model),technical=technical,recipe=order,nonsemantic_report_siblings=dict(selected={i:dict(pin=N.pin(m,i),sibling_of=j,role='guard' if i in guards else 'selected') for i,j in selected_reports.items()},proof={i:dict(pin=N.pin(m,i),sibling_of=j) for i,j in inherited.items()}))
def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,mode=KIND,code_only=False):
    need(mode==KIND and declared==declaration(declared['id']),'wrong exact seat force work route')
    if code_only:need(output is None,'code-only no output');return dict(mode=KIND,production_eligible=False)
    d=source(m,selected_ids,guards);fresh=Manifest(m.path,project=m.project,trust=m.trust);need(m.d==fresh.d,'seat force work graph changed')
    path=Path(output)/declared['path'];path.parent.mkdir(parents=True,exist_ok=True);need(not path.exists(),'never overwrite seat force work order');path.write_bytes(W.canon(d)+b'\n')
    return dict(status=d['status'],production_eligible=False,sha256=W.sha(path.read_bytes()))
def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule='SEATFORCE-WORK-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:600],expected='exact current native seat proof and source/calibrated angular/pressure procurement work only; production held',evidence=dict(kind='measured',source='live independently measured native seat proof and exact selected source bytes',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);a=m.d['artifacts'][c.id];N.ancestry(m,c.id)
        need(a['kind']==KIND and a['draft'] is True,'seat force work order must remain exact typed draft')
        ids=list(N.direct(m,c.id));guards=[N.ref(m,r)['id'] for r in a.get('guard_parents',[])]
        d=source(m,ids,guards);need(c.file.read_bytes()==W.canon(d)+b'\n','published seat force work differs from live exact source scope')
        return [row('PASS','exact current draft work order reproduced; physical model and source authority held')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id='SEATFORCE-WORK-01',family=KIND,purpose='exact current source seat-force calibration procurement and nonwaivable model hold',applies_to=['studio'],inputs=[SR.KIND,'plan-2','metric-layout-1','stage-1','motion-3','skeleton-1'],unit='item',tolerance='exact current live native proof and unchanged source/rig/body metrics',tolerance_source='current native independent source proof; actual calibrated angular/pressure evidence still owed',department='movement',severity='blocking',checker=WORKER+':gate',controls=['f6_seat_cycle_force_work:test_registered_two_draft_work_orders'],faults=['f6_seat_cycle_force_work:test_registered_two_draft_work_orders','f6_seat_cycle_force_work:test_exact_report_sibling_only','terminal_scene_diagnostic_routes:test_seat_work_actual_diagnostic_graph_and_report_siblings'])]
if __name__=='__main__':raise SystemExit('Use exact registered diagnostic studio work order; no production approval.')
