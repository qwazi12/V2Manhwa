"""Exact source-conditioned head gestures measured on actual native movement.

A real head pose can be measured; eye fixation, attention, emotion,
breathing calibration and production art are explicitly not established.
"""
import argparse,tempfile,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from fractions import Fraction
import numpy as np
from motion import worker as W,stage as ST,solve as SOL,actions as A,performance as PF
from grey3d.motion3_clock import MotionClock
from world import state_gate as WG
from gates import temporal as T,support as SUP,grasp as G
KIND='head-action-proof';FORMAT=KIND+'-1';RULES='source-head-action-record-1'
CODE=('motion/head_action_record.py','motion/grounded_turn_record.py','motion/layout.py','motion/performance.py','motion/actions.py','motion/stage.py','motion/solve.py','motion/worker.py','character/skeleton.py','gates/temporal.py','gates/support.py','gates/grasp.py','world/state_gate.py')
TOL_DEG=3. # explicit diagnostic angular comparison, not measured tissue/eyes
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(x):return W.sha(W.canon(x))
def keyed(rows):
    d={v['id']:v for v in rows};need(len(d)==len(rows),'duplicate source/native role');return d
def source_actions(P,S):
    need(P['plan_sha256']==sha({k:v for k,v in P.items() if k!='plan_sha256'}) and S['source']['plan_sha256']==P['plan_sha256'] and not P.get('unresolved'),'not exact resolved source plan/stage')
    clock=ST.clock(S);per=clock.hz/Fraction(*P['timing']['hz']);need(per.denominator==1 and P['timing']['frames']*per==clock.terminal_i,'wrong exact source/native clock')
    per=int(per);actors=keyed(P['characters']);props=keyed(P['props']);events=keyed(P['reader']['events']);req=keyed(S['requests']);scope={}
    for a in P['actions']:
        if a['verb'] not in ('look','notice','nod'):continue
        i=a['id'];who=a['actor'];target=a.get('target');need(a['role']=='told' and a['prov']['kind']=='source' and who in actors and i in req,'unresolved/non-told head action')
        ev=events[a['event']];need(ev['actor']==who and ev['verb']==a['verb'] and ev.get('target')==target,'source head action differs from independent reader event')
        q=req[i];v='nod' if a['verb']=='nod' else 'look';t=P['timing']['actions'][i];lo,hi=[f*per for f in t['f']];at=t['effect']*per
        need(q['actor']==who and q['verb']==v and q['i']==[lo,hi] and lo<at<hi and q.get('phases'),'exact explicit source head phases required')
        want={'down':[lo,at],'up':[at,hi]} if v=='nod' else {'turn_to':[lo,at],'hold':[at,hi]}
        need(A.phases(q)==want and at-lo>=clock.hz*Fraction(15,100) and (v!='nod' or hi-at>=clock.hz*Fraction(15,100)),'actual explicit head motion phases contradict source effect/minimum duration')
        need(a.get('target_part') in (None,'head','face'),'specific body/eye target unsupported by head-only proxy')
        expected=None if target is None else {'person':target} if target in actors and target!=who else {'thing':target} if target in props else {}
        need(expected!={} and q.get('target')==expected and (v!='look' or expected is not None) and (v!='nod' or expected is None or 'person' in expected),'wrong exact source head direction/target role')
        param=q.get('params') or {};amplitude=None
        if v=='nod':
            need(set(param)=={'nod_deg','nod_source'} and type(param['nod_deg']) in (int,float) and math.isfinite(param['nod_deg']) and 5<=param['nod_deg']<=25 and type(param['nod_source']) is str and bool(param['nod_source'].strip()),'exact explicitly authored diagnostic nod amplitude/source required')
            amplitude=float(param['nod_deg'])
        else:need(not param,'raw look override forbidden')
        scope[i]=dict(id=i,actor=who,verb=v,source=a['prov'],event=a['event'],i=[lo,hi],effect=at,target=expected,amplitude_deg=amplitude,amplitude_source=param.get('nod_source'))
    need(scope,'no exact supported source head action')
    # Only a single dominant head action per actor/time in this bounded
    # proof. A concurrent look+nod or overlapping gaze fade needs an explicit
    # combined performance proof; never silently ignore either request.
    for i,q in scope.items():
        for j,r in scope.items():
            if i>=j or q['actor']!=r['actor']:continue
            a,b=q['i'];c,d=r['i']
            if q['verb']=='look':b=min(clock.terminal_i,b+round(.4*float(clock.hz)))
            if r['verb']=='look':d=min(clock.terminal_i,d+round(.4*float(clock.hz)))
            need(max(a,c)>=min(b,d),'overlapping source head actions or gaze fade needs separate coupled proof')
    return scope
def smooth(u):u=min(1.,max(0.,float(u)));return u*u*u*(10-15*u+6*u*u)
def point_for(q,N,S,M):
    target=q['target']
    if target is None:return None
    if 'person' in target:
        who=target['person'];need(who in N.actors,'unknown native source person target')
        return N.joint(who,'head')
    thing=target['thing'];stage=keyed(S['things'])[thing];world=SOL.World(S);t=world.things[thing]
    obj=keyed(M['objects'])[thing];need(t.start is not None and obj['transforms'],'named source prop has no exact static metric placement')
    p=np.asarray([v['p'] for v in obj['transforms']],float);rot=np.asarray([v['q'] for v in obj['transforms']],float)
    need(p.shape[1:]==(3,) and np.isfinite(p).all() and np.max(np.abs(p-t.start))<=2e-6 and np.max(np.abs(rot-[1.,0.,0.,0.]))<=2e-6,'native gaze target moved or changed relative to exact source prop')
    expected=dict(t.surfaces());native={v['id']:v['local'] for v in M['surfaces'] if v['object']==thing}
    need(set(native)==set(expected) and all(np.asarray(native[k]).shape==np.asarray(expected[k]).shape and np.max(np.abs(np.asarray(native[k])-np.asarray(expected[k])))<=2e-6 for k in native),'native gaze target finite geometry differs')
    return np.broadcast_to(np.asarray(t.start)+[0.,t.h/2,0.],(N.n,3))
def measure(P,S,M,base):
    scope=source_actions(P,S);clock=MotionClock.from_motion(M);clock.require_ticks(M['samples']);need(M['parents']['stage']==sha(S) and (clock.hz,clock.samples_n)==(ST.clock(S).hz,ST.clock(S).samples_n),'wrong actual source/native head motion')
    N=T.Motion(M,base);need(set(N.skeleton)==set(N.actors)=={q['id'] for q in S['people']},'missing exact native scene rig or actor')
    findings=[v for gate in (T.check,SUP.check,G.check) for v in gate(M,base=base)]
    need(not any(v['verdict']=='FAIL' for v in findings),'actual head action fails original strict native F3')
    out={}
    for i,q in scope.items():
        who=q['actor'];a,b=q['i'];mid=q['effect'];verb=q['verb'];target=point_for(q,N,S,M);actual=PF.measured_head(M,who,a,b);expected=[]
        state=[v for v in M.get('state',{}).get(who,[]) if v.get('request')==i];need(len(state)==1 and state[0]['i']==[a,b] and state[0]['action']==verb,'missing actual source head action state')
        for k in range(a,b+1):
            v=np.zeros(2)
            if target is not None:
                pos=target[max(0,k-1)] if 'person' in q['target'] else target[k]
                chest=N.turn[who]['chest'][k];head=N.joint(who,'neck')[k]+chest@N.skeleton[who].offsets['head'];d=chest.T@(pos-head)
                need(np.isfinite(d).all() and np.linalg.norm(d)>1e-6,'missing/degenerate actual head target geometry')
                # At native tick zero a person's initial body estimate may
                # differ, but the envelope gives exactly zero weight.
                raw=np.array([-math.degrees(math.atan2(d[0],d[2])),math.degrees(math.atan2(-d[1],math.hypot(d[0],d[2])))])
                if verb=='look':w=smooth((k-a)/(mid-a))
                else:
                    third=max(1,round((b-a)/3));w=smooth((k-a)/third)*smooth((b-k)/third)
                v=w*raw
            if verb=='nod':v[1]+=PF.envelope(k,a,mid,b,q['amplitude_deg'])
            expected.append(v.tolist())
        ex=np.asarray(expected);error=np.abs(actual-ex);need(np.isfinite(error).all() and float(np.max(error))<=TOL_DEG,'actual native head rotations disagree with independent source-timed direction/gesture')
        if verb=='nod':
            # Measured dynamic pitch rather than a copied source record.
            gesture=actual[:,1]-(ex[:,1]-np.asarray([PF.envelope(k,a,mid,b,q['amplitude_deg']) for k in range(a,b+1)]))
            need(float(gesture[mid-a])>=q['amplitude_deg']-TOL_DEG and abs(float(gesture[0]))<=TOL_DEG and abs(float(gesture[-1]))<=TOL_DEG,'actual head did not nod and recover at exact source effect')
            peak=float(gesture[mid-a])
        else:
            # Genuinely independently measured direction on effect/hold;
            # no eye fixation or perceptual visibility claim.
            peak=None
        out[i]=dict(scope=q,max_head_component_error_deg=float(np.max(error)),effect_actual_deg=actual[mid-a].tolist(),measured_pitch_peak_deg=peak,native_i=[a,b],measured_tick_count=b-a+1,head_direction_only=True,eye_fixation_verified=False)
    return dict(actions=out,original_F3_failures=0,original_F3_reviews=sum(v['verdict']=='NEEDS REVIEW' for v in findings),production_eligible=False,holds=['actual eye motion, perception and expression/visual source review','real physiology and calibrated performance authority'])
def pin(E,i):
    q=E[i];return dict(id=i,kind=q['kind'],version=q['version'],fp=q['fingerprint'],sha256=q['sha256'])
def build(E,*,diagnostic=False):
    from motion import grounded_turn_record as GR
    need(diagnostic is True,'head action proof always diagnostic')
    W.registered_code(E,*(ROOT/f for f in CODE))
    pi,p,_=GR.one(E,'plan-2','plan-2');li,L,_=GR.one(E,'metric-layout',W.LAYOUT);si,S,sraw=GR.one(E,'stage','stage-1');mi,M,mraw=GR.one(E,'motion','motion-3')
    _,_,layout=W.plan_and_layout(E,pi,li,True);need(E[si]['draft'] is True and E[mi]['draft'] is True,'draft-only head action source/native input')
    exact=ST.from_plan(p,layout);need(not ST.problems(exact) and W.canon(exact)==W.canon(S),'published stage differs from exact source/metric stage')
    GR.direct(E,si,[pi,li]);GR.direct(E,li,[pi]);model=[i for i,q in E.items() if q['kind']=='data' and Path(q['path'])==W.MODEL.resolve()];need(len(model)==1,'exact native anatomical model role')
    keys={}
    for q in S['people']:
        who=q['id'];r=M['skeletons'][who];hits=[i for i,v in E.items() if v['kind']=='skeleton' and v['sha256']==r['sha256'] and Path(v['path']).name==r['path']]
        need(len(hits)==1 and (q['skeleton'] not in keys or keys[q['skeleton']]==hits[0]),'missing/aliased exact head motion scene rig');keys[q['skeleton']]=hits[0]
    sk=W.skeleton_inputs(E,keys,layout,True);used={pi,li,si,mi,*model,*keys.values()};GR.direct(E,mi,used-{mi});need(all(i in used or e['kind']=='code' for i,e in E.items()),'foreign selected head proof role')
    with tempfile.TemporaryDirectory(prefix='source-head-proof-') as td:
        base=Path(td)
        for key,(rid,d,b) in sk.items():
            dst=base/Path(E[rid]['path']).name;need(not dst.exists() or dst.read_bytes()==b,'rig basename collision');dst.write_bytes(b)
        out=measure(p,S,M,base)
    return dict(format=FORMAT,status='REPRODUCED_SOURCE_HEAD_GEOMETRY_DIAGNOSTIC',production_eligible=False,source_authority='UNVERIFIED',motion_sha256=W.sha(mraw),stage_sha256=W.sha(sraw),measurements=out,parents={i:pin(E,i) for i in sorted(used)})
def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule='HEAD-ACTION-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:600],expected='exact actual source-conditioned head pose, not eyes or production',evidence=dict(kind='measured',source='live registered source/native head geometry and original F3',checker=CODE[0],checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        _,R=WG.snapshot(c);a=R[c.id][0];need(a['kind']==KIND and a['draft'] is True,'head action proof always draft')
        E={p['id']:dict(kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],path=f,parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws'),**({'guard_parents':b['guard_parents']} if b.get('guard_parents') else {})) for p in a['parents'] for b,f in [R[p['id']]]}
        d=build(E,diagnostic=True);need(c.file.read_bytes()==W.canon(d)+b'\n' and WG.snapshot(c)[1]==R,'stale or forged exact source head proof')
        return [row('PASS','actual source native head geometry verified; eye/perception and visual source authority held')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id='HEAD-ACTION-01',family=KIND,purpose='actual source-conditioned head action native diagnostic',applies_to=['studio'],inputs=['plan-2','metric-layout-1','stage-1','motion-3','skeleton-1'],unit='item',tolerance='exact source effects and 3 degree diagnostic head-component comparison',tolerance_source='independent native head FK and explicit authored diagnostic choreography, not eye or actual anatomy calibration',department='movement',severity='blocking',checker=CODE[0]+':gate',controls=['f6_head_action_record:test_two_registered_source_actions'],faults=['f6_head_action_record:test_two_registered_source_actions'])]
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        s,h,E=W.snapshot(a.inputs);d=build(E,diagnostic=a.diagnostic);W.fresh(s,h,E);W.atomic_output(Path(a.output),{'proof.json':W.canon(d)+b'\n'})
    except Exception as e:print('REFUSED:',str(e)[:600]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
