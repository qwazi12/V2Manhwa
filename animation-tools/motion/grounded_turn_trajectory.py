"""Source-bounded independently authored diagnostic turn foot/weight alternatives.

No approved stage or source event is changed. Every explicit alternative is
replayed through actual native FK, original F3 and finite calibrated wrench
model. An infeasible candidate is preserved as a numeric diagnostic, not
force/source approval. Separate wrapper from ordinary motion stage.
"""
import copy,math,tempfile
from pathlib import Path
import numpy as np
from motion import solve as S,actions as A,stage as ST,grounded_turn as GT,worker as W,grounded_turn_record as GR,grounded_turn_force as FORCE
from gates import temporal as T,support as SUP,grasp as G
FORMAT='grounded-turn-phase-author-1';INSPECT='grounded-turn-phase-inspection-1';RESULT='grounded-turn-phase-candidate-1'
need=GT.need
def sha(x):return W.sha(W.canon(x))
def inspect(plan,layout,stage,rigs):
    need(not ST.problems(stage) and ST.from_plan(plan,layout)==stage,'exact ordinary source metric stage required')
    turns=[r for r in stage['requests'] if GT.PARAM in (r.get('params') or {})]
    need(len(turns)==1 and len(stage['people'])==1 and len(rigs)==1,'only one unloaded exact source target turn supported by this candidate route')
    r=turns[0];m,a,b=GT.stage_record(stage,r);sol=S.Solver(stage,rigs);sol.plan();need(not sol.refused,'actual nominal source turn plan refused')
    P=sol.people[r['actor']];B=P.B;need(not B.grips and not B.holds_me and not B.flights and not B.spans and B.loose_from is None and all(len(B.stances[s])==2 for s in 'LR'),'bounded two-step grounded turn only')
    start=[B.stances[s][0] for s in 'LR'];end=[B.stances[s][1] for s in 'LR'];ground=m['surface'];need(all(x['surface']==ground and x['mode']=='plant' and x.get('path') is None and not x.get('heel_roll') for x in [*start,*end]),'moving/rolling support not implemented here')
    first=min('LR',key=lambda s:B.stances[s][0]['b']);yaw0=float(B.yaw[0]);yaw1=float(B.yaw[-1]);anticipate=r['source_phases']['anticipation'][0]
    return dict(format=INSPECT,plan_semantic_sha256=plan['plan_sha256'],layout_sha256=sha(layout),stage_sha256=sha(stage),rig_sha256=P.sha,actor=r['actor'],action=r['id'],target=m['target'],surface=ground,source_anticipation_i=anticipate,source_action_i=[a,b],source_effect_i=b,native_hz=stage['hz'],samples_n=sol.n,leg_length_m=float(P.M['leg']),nominal_steps={s:dict(lift_i=B.stances[s][0]['b'],land_i=B.stances[s][1]['a'],opening_origin_m=B.stances[s][0]['p'].tolist(),opening_yaw_deg=float(B.stances[s][0]['yaw']),terminal_origin_m=B.stances[s][1]['p'].tolist(),terminal_yaw_deg=float(B.stances[s][1]['yaw'])) for s in 'LR'},first_side=first,opening_yaw_deg=yaw0,target_yaw_deg=yaw1,production_eligible=False)
def validate(i,author):
    need(type(author) is dict and set(author)=={'format','inspection_sha256','actor','action','rig_sha256','source_effect_i','steps','yaw_keys','evidence'} and author['format']==FORMAT and author['inspection_sha256']==sha(i) and type(author['source_effect_i']) is int and all(author[k]==i[k] for k in ('actor','action','rig_sha256','source_effect_i')),'stale/foreign independent phase author/source')
    ev=author['evidence'];need(type(ev) is dict and set(ev)=={'kind','sha256','description'} and ev['kind'] in ('synthetic-fixture','metric-draft') and GT.seal(ev['sha256']) and type(ev['description']) is str and ev['description'].strip(),'independent turn phase evidence required')
    steps=author['steps'];need(type(steps) is list and len(steps)==2 and all(type(q) is dict for q in steps) and {q.get('side') for q in steps}=={'L','R'},'exact two independent material step phases required')
    a,b=i['source_action_i'];before=i['source_anticipation_i'];floor=i['nominal_steps']['L']['opening_origin_m'][1]
    previous=before-1
    for q in steps:
        need(type(q) is dict and set(q)=={'side','lift_i','land_i','target_origin_m','yaw_deg','clearance_m'} and type(q['lift_i']) is int and type(q['land_i']) is int and previous<q['lift_i']<q['land_i']<b and q['lift_i']>=before,'grounded turn phase creates airborne/overlap or alters source effect')
        need((q['land_i']-q['lift_i'])/(i['native_hz'][0]/i['native_hz'][1])>=.12,'unproved abrupt material foot swing')
        need(type(q['target_origin_m']) is list and len(q['target_origin_m'])==3 and all(type(x) in (int,float) and math.isfinite(x) for x in q['target_origin_m']) and q['target_origin_m'][1]==floor and type(q['yaw_deg']) in (int,float) and math.isfinite(q['yaw_deg']) and q['yaw_deg']==i['target_yaw_deg'],'foreign terminal support or facing')
        nominal=np.asarray(i['nominal_steps'][q['side']]['terminal_origin_m']);need(np.linalg.norm(np.asarray(q['target_origin_m'])-nominal)<=.15*i['leg_length_m'],'independent bounded terminal stance variation outside source route')
        need(type(q['clearance_m']) in (float,int) and math.isfinite(q['clearance_m']) and .005<=q['clearance_m']<=.1*i['leg_length_m'],'unsupported independently authored sole clearance')
        previous=q['land_i']
    keys=author['yaw_keys'];need(type(keys) is list and 2<=len(keys)<=6 and all(type(q) is list and len(q)==2 and type(q[0]) is int and type(q[1]) in (float,int) and math.isfinite(q[1]) for q in keys),'exact independent body yaw keys')
    need(keys[0]==[a,i['opening_yaw_deg']] and keys[-1]==[b,i['target_yaw_deg']] and all(x[0]<y[0] for x,y in zip(keys,keys[1:])),'body yaw must achieve unchanged exact source target/effect')
    d=A.wrap(i['target_yaw_deg']-i['opening_yaw_deg']);direction=np.sign(d);need(all((y[1]-x[1])*direction>=0 and abs(y[1]-x[1])*1.875/((y[0]-x[0])/(i['native_hz'][0]/i['native_hz'][1]))<=A.TURN_RATE for x,y in zip(keys,keys[1:])),'body yaw reverses or exceeds native turn rate')
    return author
class Candidate(S.Solver):
    def __init__(self,stage,rigs,i,author,cal,feedback=None):
        derived=copy.deepcopy(stage);derived['grounded_turn_trajectory']=dict(format=RESULT,inspection_sha256=sha(i),author_sha256=sha(author),base_stage_sha256=sha(stage),calibration_sha256=sha(cal),feedback_sha256=sha(feedback) if feedback is not None else None,production_eligible=False)
        super().__init__(derived,rigs);self.stage_sha=S.stage_sha(derived);self.I=i;self.author=validate(i,author);self.feedback=feedback
        from world import body_parcels as BP
        P=self.people[i['actor']];need(cal['source_kind']=='SYNTHETIC_NUMERIC' and P.sha==cal['rig_sha256'],'wrong explicit numeric body calibration');P.grounded_turn_numeric_parcels=BP.validate(cal['body_parcels'],P.sk,P.sha,P.id)
    def plan(self):
        super().plan()
        if self.refused:return
        P=self.people[self.I['actor']];B=P.B;r=next(r for r in self.stage['requests'] if r['id']==self.I['action'])
        need(P.sha==self.I['rig_sha256'],'actual candidate rig differs')
        for side in 'LR':
            st=copy.deepcopy(B.stances[side][0]);st['b']=self.n-1;B.stances[side]=[st]
        for x in self.author['steps']:
            z=B.step(r,x['side'],x['lift_i'],x['land_i'],np.asarray(x['target_origin_m']),x['yaw_deg'],surface=self.I['surface']);z['grounded_turn_swing']=float(x['clearance_m'])
        keys=self.author['yaw_keys'];B.yaw[:]=self.I['opening_yaw_deg']
        for x,y in zip(keys,keys[1:]):A.ramp(B.yaw,x[0],y[0],y[1]-x[1])
        need(abs(B.yaw[-1]-self.I['target_yaw_deg'])<1e-9,'candidate terminal yaw differs')
    def com(self,P):
        if self.feedback is None:
            super().com(P);return
        offset=np.asarray(self.feedback['cop_offset_m'],float);need(offset.shape==(self.n,2) and np.isfinite(offset).all(),'invalid independent actual torque correction')
        actual=P.cop.copy();desired=actual[:,[0,2]]-offset
        # Keep the existing zero-angular proxy CoP within the actual
        # planned source support polygon at every sample. If independently
        # measured angular offset cannot fit, do not grant extra support.
        for k in range(self.n):
            Q=S.hull(self.soles(P,k));need(len(Q)>=3,'no exact support hull for angular compensation')
            v=desired[k]
            if S.outside(v,Q)>0:
                e=np.roll(Q,-1,axis=0)-Q
                t=np.clip(np.sum((v-Q)*e,axis=1)/np.sum(e*e,axis=1),0.,1.);pts=Q+t[:,None]*e;closest=pts[int(np.argmin(np.linalg.norm(pts-v,axis=1)))]
                desired[k]=closest
        try:
            P.cop[:,[0,2]]=desired
            super().com(P)
        finally:P.cop=actual
        C=P.C[:,[0,2]];acc=np.zeros_like(C);acc[1:-1]=(C[2:]-2*C[1:-1]+C[:-2])*self.hz**2;e=P.B.ext[:,[0,2]]+P.pulled
        P.lack=P.push[:,None]*actual[:,[0,2]]-(P.push[:,None]*C-P.hgt[:,None]*acc)-e;P.lack[[0,-1]]=0.;P.lack[P.air|(P.push<.05*S.G)]=0.
def _native(plan,layout,stage,rigs,author,cal,feedback=None):
    I=inspect(plan,layout,stage,rigs);validate(I,author);rec=dict(format=RESULT,status='HOLD_NATIVE_TRAJECTORY',production_eligible=False,inspection_sha256=sha(I),author_sha256=sha(author),source_effect_i=I['source_effect_i'],original_f3_failures=[],model=None,reason=None)
    try:
        sol=Candidate(stage,rigs,I,author,cal,feedback);M=sol.run();need(M is not None,'actual candidate FK refused: '+str(sol.refused)[:1500])
        for who,P in sol.people.items():
            if P.sk.data.get('fixture') is False:M['skeletons'][who]['character']=P.sk.character
        with tempfile.TemporaryDirectory(prefix='grounded-turn-phase-native-') as td:
            root=Path(td)
            for who,P in sol.people.items():
                f=root/P.path.name;need(not f.exists(),'source rig basename collision');f.write_bytes(P.path.read_bytes())
            findings=[x for g in (T.check,SUP.check,G.check) for x in g(M,base=root)];bad=[dict(rule=x['rule'],observed=x['observed']) for x in findings if x['verdict']=='FAIL'];rec['original_f3_failures']=bad
            need(not bad,'original independent F3 refused revised turn trajectory')
            w=GT.measure(M,sol.stage,root,findings);M['solver']['grounded_target_turn_witness']=w;M['solver']['independent_native_checks']=dict(failed=0,review=sum(x['verdict']=='NEEDS REVIEW' for x in findings),diagnostic_only=True)
            proof=dict(format=GR.FORMAT,status='REPRODUCED_NATIVE_DIAGNOSTIC',production_eligible=False,witness=w);order=FORCE.recipe(plan,sol.stage,M,proof)
            # Calibration is exact previously authored independent fixture
            # material values. Bind to the new motion recipe without changing
            # or inventing any value; still no measured source authority.
            need(cal['source_kind']=='SYNTHETIC_NUMERIC' and cal['action']==I['action'] and cal['actor']==I['actor'] and cal['rig_sha256']==I['rig_sha256'],'only explicit same-actor numeric calibration supported here')
            c=copy.deepcopy(cal);c['recipe_sha256']=sha(order)
            model=FORCE.numeric(sol.stage,M,order,{I['action']:c},root);rec.update(native_sha256=sha(M),native_heading=w,model=model,status='HOLD_MEASURED_SOURCE_AUTHORITY' if model['model_feasible'] else 'HOLD_CALIBRATED_NUMERIC_WRENCH')
    except (ValueError,S.Refused,TypeError,KeyError,ArithmeticError,IndexError,StopIteration,AttributeError) as e:rec['reason']=str(e)[:1500]
    return rec

def native(plan,layout,stage,rigs,author,cal):
    return _native(plan,layout,stage,rigs,author,cal)
def refine(plan,layout,stage,rigs,author,cal,*,iterations=1):
    """Actual source-bounded numeric angular correction from a prior solved
    candidate, never a caller-supplied free pose curve. Full independent
    remeasurement after correction; report unsuccessful attempts too."""
    need(type(iterations) is int and 0<=iterations<=2,'bounded independently remeasured correction budget')
    first=native(plan,layout,stage,rigs,author,cal);results=[first];prior=first
    for _ in range(iterations):
        model=prior.get('model')
        if not model or model['model_feasible']:break
        r=model['turns'][cal['action']]['rows'];f=np.asarray([x['force_demand_N'] for x in r]);t=np.asarray([x['moment_demand_Nm'] for x in r])
        if len(f)!=stage['samples_n'] or not (f[:,1]>0).all():
            results.append(dict(format=RESULT,status='HOLD_ANGULAR_CORRECTION_UNSUPPORTED',production_eligible=False,source_effect_i=prior['source_effect_i'],reason='unproved angular correction would need unknown/tensile reaction',prior_model_sha256=sha(model),model=None,original_f3_failures=[]));break
        corr=np.column_stack((t[:,2]/f[:,1],-t[:,0]/f[:,1]))
        # A numerical smoothing proposal only; actual force recheck is
        # unfiltered at every native tick and original support stays fixed.
        w=max(1,round(.025*stage['hz'][0]/stage['hz'][1]));kernel=np.bartlett(2*w+1);kernel/=kernel.sum()
        corr=np.stack([np.convolve(np.pad(corr[:,i],w,mode='edge'),kernel,mode='valid') for i in (0,1)],1)
        feedback=dict(prior_model_sha256=sha(model),prior_native_sha256=prior['native_sha256'],author_sha256=sha(author),cop_offset_m=corr.tolist())
        prior=_native(plan,layout,stage,rigs,author,cal,feedback);prior['feedback_sha256']=sha(feedback);results.append(prior)
    return results
