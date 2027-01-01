"""Registered independent source/native indicative index point proof, draft only.
No source calibration or force/material/visual approval."""
import argparse,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from fractions import Fraction
from motion import worker as W,stage as ST,hand_point as HP
from grey3d.motion3_clock import MotionClock
from world import state_gate as WG
from gates import temporal as T,support as SUP,grasp as G
KIND='hand-point-proof';FORMAT=KIND+'-1';RULES='source-hand-point-record-1'
CODE=('motion/hand_point_record.py','motion/hand_point.py','motion/hand_transition.py','motion/rectangular_props.py','motion/grounded_turn_record.py','motion/stage.py','motion/actions.py','motion/solve.py','motion/worker.py','character/skeleton.py','gates/temporal.py','gates/support.py','gates/grasp.py','world/state_gate.py')
need=HP.need

def measure(P,S,M,base):
    need(P['plan_sha256']==W.sha(W.canon({k:v for k,v in P.items() if k!='plan_sha256'})) and S['source']['plan_sha256']==P['plan_sha256'] and not P.get('unresolved'),'exact resolved original plan/metric stage required')
    c=MotionClock.from_motion(M);r=ST.clock(S);per=c.hz/Fraction(*P['timing']['hz']);need((c.hz,c.samples_n)==(r.hz,r.samples_n) and per.denominator==1 and P['timing']['frames']*per==c.terminal_i,'actual native motion clock differs');need(M['parents']['stage']==W.sha(W.canon(S)),f'actual native motion source differs: {M["parents"]["stage"]} vs {W.sha(W.canon(S))}')
    c.require_ticks(M['samples']);per=int(per);req={q['id']:q for q in S['requests'] if q['verb']=='point'};src={q['id']:q for q in P['actions'] if q['verb']=='point'}
    need(req and set(req)==set(src),'exact source point request roster differs')
    for i,a in src.items():
        q=req[i];f=HP.source(P,a,q['params'][HP.PARAM]);need(q['phases']=={k:[v*per for v in r] for k,r in f.items()},'actual published point differs from exact source timing')
    rows=[v for g in (T.check,SUP.check,G.check) for v in g(M,base=base)];need(not any(v['verdict']=='FAIL' for v in rows),'actual published point fails original strict native physical gates')
    observed=HP.measure(M,S,base);need(observed==M['solver'].get('hand_point_witness'),'published solver point witness differs from independent actual native observation')
    return dict(actions=observed,original_F3_failures=0,original_F3_reviews=sum(v['verdict']=='NEEDS REVIEW' for v in rows),production_eligible=False,holds=['independently calibrated real body inertia, joint/ground force and pressure','source performance and visual review'])

def pin(E,i):
    q=E[i];return dict(id=i,kind=q['kind'],version=q['version'],fp=q['fingerprint'],sha256=q['sha256'])
def build(E,*,diagnostic=False):
    from motion import grounded_turn_record as GR
    need(diagnostic is True,'point proof always draft diagnostic')
    W.registered_code(E,*(ROOT/f for f in CODE))
    pi,P,_=GR.one(E,'plan-2','plan-2');li,L,_=GR.one(E,'metric-layout',W.LAYOUT);si,S,sraw=GR.one(E,'stage','stage-1');mi,M,mraw=GR.one(E,'motion','motion-3')
    _,_,layout=W.plan_and_layout(E,pi,li,True);need(E[si]['draft'] is True and E[mi]['draft'] is True,'diagnostic exact native source stage/motion required')
    exact=ST.from_plan(P,layout);need(not ST.problems(exact) and W.canon(exact)==W.canon(S),'published point stage differs from exact source/metric rederive')
    GR.direct(E,si,[pi,li]);GR.direct(E,li,[pi]);model=[i for i,q in E.items() if q['kind']=='data' and Path(q['path'])==W.MODEL.resolve()];need(len(model)==1,'exact native anatomical model role')
    keys={}
    for q in S['people']:
        r=M['skeletons'][q['id']];hits=[i for i,v in E.items() if v['kind']=='skeleton' and v['sha256']==r['sha256'] and Path(v['path']).name==r['path']]
        need(len(hits)==1 and (q['skeleton'] not in keys or keys[q['skeleton']]==hits[0]),'missing/aliased exact native point scene rig');keys[q['skeleton']]=hits[0]
    sk=W.skeleton_inputs(E,keys,layout,True);used={pi,li,si,mi,*model,*keys.values()};GR.direct(E,mi,used-{mi});need(all(i in used or e['kind']=='code' for i,e in E.items()),'foreign selected native hand point proof role')
    with tempfile.TemporaryDirectory(prefix='native-point-proof-') as td:
        base=Path(td)
        for key,(rid,d,b) in sk.items():
            dst=base/Path(E[rid]['path']).name;need(not dst.exists() or dst.read_bytes()==b,'rig basename collision');dst.write_bytes(b)
        observed=measure(P,S,M,base)
    return dict(format=FORMAT,status='REPRODUCED_SOURCE_INDICATIVE_POINT_DIAGNOSTIC',production_eligible=False,source_authority='UNVERIFIED',motion_sha256=W.sha(mraw),stage_sha256=W.sha(sraw),measurements=observed,parents={i:pin(E,i) for i in sorted(used)})
def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule='POINT-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:600],expected='exact approved-only diagnostic source timing and actual indicative index point FK, no production authorization',evidence=dict(kind='measured',source='live registered source/native indicative hand articulation and original strict F3',checker=CODE[0],checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        _,R=WG.snapshot(c);a=R[c.id][0];need(a['kind']==KIND and a['draft'] is True,'point proof always draft')
        E={p['id']:dict(kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],path=f,parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws'),**({'guard_parents':b['guard_parents']} if b.get('guard_parents') else {})) for p in a['parents'] for b,f in [R[p['id']]]}
        d=build(E,diagnostic=True);need(c.file.read_bytes()==W.canon(d)+b'\n' and WG.snapshot(c)[1]==R,'stale or forged exact hand point proof')
        return [row('PASS','actual source indicative index point FK and original strict F3 reproduced; physical calibration and real source/visual hold retained')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

def production_hold(m,selected,makes):
    """No approved film/motion consumption from diagnostic point physics;
    a verified numerical proof never clears actual calibrated performance."""
    A=m.d['artifacts'];out=[]
    for i in selected:
        if A[i]['kind']=='plan-2' and 'stage' in makes:
            try:P=W.exact_json(m.file(i).read_bytes(),'point production source plan')
            except (ValueError,OSError,KeyError,TypeError):continue
            if any(r.get('verb')=='point' for r in P.get('actions',[])):out.append(dict(code='HAND POINT SOURCE HOLD',artifact=i,gate='hand-point',detail='source point stage currently requires independent calibrated performance; diagnostic-only metric pose'))
            continue
        if A[i]['kind']=='stage' and 'motion' in makes:stages=[i]
        elif A[i]['kind']=='motion':stages=[p['id'] for p in A[i]['parents'] if A[p['id']]['kind']=='stage']
        else:continue
        for sid in stages:
            try:S=W.exact_json(m.file(sid).read_bytes(),'point production stage')
            except (ValueError,OSError,KeyError,TypeError):continue
            if not any(r.get('verb')=='point' for r in S.get('requests',[])):continue
            out.append(dict(code='HAND POINT SOURCE HOLD',artifact=i,gate='hand-point',detail='native point currently exact numerical diagnostic only; independent actual source performance, measured force/material body authority and visual review not implemented'))
            break
    return out
REGISTRY=[dict(id='POINT-01',family=KIND,purpose='exact source-conditioned indicative index point native diagnostic',applies_to=['studio'],inputs=['plan-2','metric-layout-1','stage-1','motion-3','skeleton-1'],unit='item',tolerance='exact source/native gesture clock, calibrated draft joint limits, actual serialized FK and original F3',tolerance_source='independent actual articulated native remeasurement and source-bound draft metric inputs, not real anatomical calibration',department='movement',severity='blocking',checker=CODE[0]+':gate',controls=['f6_hand_point:test_registered_independent_point_proof'],faults=['f6_hand_point:test_registered_independent_point_proof','f6_hand_point:test_two_native_indicative_points_and_refusals'])]
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        s,h,E=W.snapshot(a.inputs);d=build(E,diagnostic=a.diagnostic);W.fresh(s,h,E);W.atomic_output(Path(a.output),{'proof.json':W.canon(d)+b'\n'})
    except Exception as e:print('REFUSED:',str(e)[:600]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
