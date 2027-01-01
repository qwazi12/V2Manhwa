"""On-record independent native target-turn diagnostic; source/force held."""
import argparse,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
import numpy as np
from motion import worker as W,grounded_turn as GT,stage as ST,solve as SOL
from world import state_gate as WG
from gates import temporal as T,support as SUP,grasp as GR
KIND='grounded-turn-proof';FORMAT='grounded-turn-proof-1';RULES='grounded-turn-record-1'
need=GT.need
def pin(E,i):
    a=E[i];return dict(id=i,kind=a['kind'],version=a['version'],fp=a['fingerprint'],sha256=a['sha256'])
def one(E,kind,fmt):
    ids=[i for i,r in E.items() if r['kind']==kind]
    need(len(ids)==1,'exact one selected '+kind+' required');i=ids[0];d,b=W.read_json(E,i,{kind});need(d.get('format')==fmt,'foreign selected '+kind);return i,d,b
def direct(E,i,ids):
    for j in ids:need(any(W.ref_matches(x,j,E) for x in E[i]['parents']),'missing exact selected data parent '+j+' of '+i)
def target_geometry(stage,motion):
    # Independently reconstruct exact finite stationary target from the
    # published ordinary stage, not the producer's target-heading receipt.
    world=SOL.World(stage);targets={r['params'][GT.PARAM]['target'] for r in stage['requests'] if GT.PARAM in (r.get('params') or {})}
    obs={x['id']:x for x in motion['objects']};F={}
    for target in targets:
        t=world.things[target];o=obs[target];need(o['static'] is True and len(o['transforms'])==1 and t.start is not None,'actual target not static or finite')
        q=o['transforms'][0];need(np.linalg.norm(np.asarray(q['p'])-t.start)<=2e-6 and np.max(np.abs(SOL.quat_matrix(q['q'])-np.eye(3)))<=2e-6,'actual target transform differs from exact source metric support/shape')
        expected=dict(t.surfaces());actual={s['id']:s for s in motion['surfaces'] if s['object']==target}
        need(set(expected)==set(actual) and all(np.asarray(expected[i]).shape==np.asarray(actual[i]['local']).shape and np.max(np.abs(np.asarray(expected[i])-np.asarray(actual[i]['local'])))<=2e-6 for i in expected),'actual finite target shape differs from exact source geometry')
        # Require actual complete finite base within independently authored
        # ground support, including unchanged physical geometry and material.
        base=np.asarray(expected[target+'_base'])+t.start;sid=t.raw['at']['surface'];surface=world.surfaces[sid];poly=base[:,[0,2]]
        need(abs(SOL.area(SOL.clip_convex(poly,surface['poly']))-SOL.area(poly))<=1e-8,'target base not wholly supported by exact finite material')
        F[target]=dict(surface=sid,position_m=t.start.tolist(),face_ids=sorted(expected))
    return F
def build(E,*,diagnostic=False):
    need(diagnostic is True,'grounded turn proof diagnostic only')
    W.registered_code(E,ROOT/'motion/grounded_turn_record.py',ROOT/'motion/grounded_turn.py',ROOT/'motion/stage.py',ROOT/'motion/solve.py',ROOT/'gates/support.py',ROOT/'gates/temporal.py',ROOT/'gates/grasp.py',ROOT/'gates/foot_clearance.py')
    pi,p,_=one(E,'plan-2','plan-2');li,L,_=one(E,'metric-layout',W.LAYOUT);si,st,sraw=one(E,'stage','stage-1');mi,m,mraw=one(E,'motion','motion-3')
    _,_,layout=W.plan_and_layout(E,pi,li,True);need(type(E[si]['draft']) is bool and type(E[mi]['draft']) is bool and not p.get('unresolved'),'grounded source turn needs exact registered stage/motion and resolved source; proof itself stays draft')
    exact=ST.from_plan(p,layout);need(not ST.problems(exact) and W.canon(exact)==W.canon(st),'actual ordinary stage differs from exact source/metric stage')
    need(m['parents']['stage']==SOL.stage_sha(st),'actual native motion wrong source stage')
    requests=[r for r in st['requests'] if GT.PARAM in (r.get('params') or {})];need(bool(requests),'no source grounded target turn')
    direct(E,li,[pi]);direct(E,si,[pi,li])
    model=[i for i,a in E.items() if a['kind']=='data' and Path(a['path'])==W.MODEL.resolve()];need(len(model)==1,'exact installed body model must be selected')
    mapping={}
    for a in st['people']:
        who=a['id'];rig=m['skeletons'][who];hits=[i for i,v in E.items() if v['kind']=='skeleton' and v['sha256']==rig['sha256'] and Path(v['path']).name==rig['path']]
        need(len(hits)==1,'missing exact selected source rig '+who);mapping[a['skeleton']]=hits[0]
    sk=W.skeleton_inputs(E,mapping,layout,True);used={pi,li,si,mi,model[0],*mapping.values()}
    direct(E,mi,used-{mi});need(all(i in used or v['kind']=='code' for i,v in E.items()),'foreign selected semantic proof role')
    for r in requests:need(r['params'][GT.PARAM]['rig_sha256']==m['skeletons'][r['actor']]['sha256'],'native target turn rig differs from exact author')
    targets=target_geometry(st,m)
    with tempfile.TemporaryDirectory(prefix='grounded-turn-record-') as td:
        root=Path(td)
        for key,(rid,d,b) in sk.items():
            f=root/Path(E[rid]['path']).name;need(not f.exists() or f.read_bytes()==b,'rig basename collision');f.write_bytes(b)
        findings=[q for gate in (T.check,SUP.check,GR.check) for q in gate(m,base=root)]
        need(not [q for q in findings if q['verdict']=='FAIL'],'actual native motion fails original F3')
        witness=GT.measure(m,st,root,findings)
    need(witness==m.get('solver',{}).get('grounded_target_turn_witness'),'stored producer target-heading receipt differs from independent actual native measurement')
    return dict(format=FORMAT,status='REPRODUCED_NATIVE_DIAGNOSTIC',source_authority='UNVERIFIED',production_eligible=False,force_authority='HOLD_ACTUAL_ARTICULATED_TORQUE_AND_PRESSURE',stage_sha256=W.sha(sraw),motion_sha256=W.sha(mraw),targets=targets,witness=witness,parents={i:pin(E,i) for i in sorted(used)})
def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule='GTRN-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:600],expected='registered source role, actual native body target bearing, finite support and F3 independently remeasured',evidence=dict(kind='measured',source='live selected source and native geometry',checker='motion/grounded_turn_record.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        _,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'target turn proof exact typed draft only')
        E={p['id']:dict(kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],path=f,parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws'),**({'guard_parents':b['guard_parents']} if b.get('guard_parents') else {})) for p in a['parents'] for b,f in [S[p['id']]]}
        d=build(E,diagnostic=True);need(c.file.read_bytes()==W.canon(d)+b'\n','published source turn receipt differs from independent actual native replay');need(WG.snapshot(c)[1]==S,'source native turn input changed')
        return [row('PASS','exact source/native grounded turn diagnostic reproduced; torque, pressure and source authority held')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def production_hold(m,selected,makes):
    """Source turn diagnostic proof is never a torque/pressure clearance."""
    import json
    out=[];A=m.d['artifacts']
    for i in selected:
        if A[i]['kind']!='motion':continue
        stages=[p['id'] for p in A[i]['parents'] if A[p['id']]['kind']=='stage']
        if not any(any(GT.PARAM in (r.get('params') or {}) for r in json.loads(m.file(sid).read_bytes()).get('requests',[])) for sid in stages):continue
        proof=[j for j in selected if A[j]['kind']==KIND and any(p['id']==i and (p['sha256'],p['fp'],p['version'])==(A[i]['sha256'],A[i]['fp'],A[i]['version']) for p in A[j]['parents'])]
        passed=len(proof)==1 and m.verdict(proof[0],'grounded-turn',RULES) and m.verdict(proof[0],'grounded-turn',RULES)['verdict']=='PASS'
        out.append(dict(code='GROUNDED TURN HOLD',artifact=i,gate='grounded-turn',detail='current independent numeric ground turn proved; actual calibrated articulated torque/pressure and source authority held' if passed else 'grounded turn needs exact independent current native diagnostic proof and calibrated torque/pressure/source authority'))
    return out
REGISTRY=[dict(id='GTRN-01',family='grounded-turn-record',purpose='actual native source target turn heading and finite support independently remeasured',applies_to=['studio'],inputs=['plan-2','metric-layout-1','stage-1','motion-3','skeleton-1'],unit='item',tolerance='exact source effect and actual finite ground/contact/body target orientation',tolerance_source='source-sealed direction and independent metric/rig fixture; torque held',department='movement',severity='blocking',checker='motion/grounded_turn_record.py:gate',controls=['f6_grounded_turn_record:test_actual_registered_two_target_turn_proofs'],faults=['f6_grounded_turn_record:test_stale_foreign_and_guard_only_target_turn_refuse'])]
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        s,h,E=W.snapshot(a.inputs);d=build(E,diagnostic=a.diagnostic);W.fresh(s,h,E);W.atomic_output(Path(a.output),{'proof.json':W.canon(d)+b'\n'})
    except Exception as e:print('REFUSED:',str(e)[:600]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
