"""Source-bound aligned two-tread ascent with actual calibrated heel-off.
Kept separate from proven staggered ascent until full F3 and wrench pass.
"""
import copy,tempfile,unittest,sys,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'motion'),str(ROOT/'regress'),str(ROOT/'studio')]
from regress.f6_elevated_sequence import fixture as multi,F
from regress.f6_foot_roll import fixture as foot
from motion import elevated_step as ES,stage as ST,solve as S
def fixture(root,k,roll=True,short_body=False):
    P,L,_,A=multi(root,k);adult=dict(F.F.BODIES['tall'],height=1.65,hips=.046,shin=.26,thigh=.255,foot=.108,bulk=.9) if k==1 and not short_body else None;_,rig=foot(root,k,body_override=adult);sk=F.SK.load(rig);who=A[0]['actor'];op=L['people'][who];op['skeleton']='adult2' if adult is not None else 'tall' if k==0 else 'small';R=F.SK.root_matrix(op['facing']);tr=np.asarray(L['objects'][0]['p']);half=abs(sk.offset['Lhip'][0])
    req=[L['requests'][a['id']]['params']['elevated_step'] for a in A];side=req[0]['foot'];other=req[1]['foot'];base=req[0]['base_surface'];first,second=[a['target'] for a in A]
    w=sk.parts[side+'foot']['radius'];z=sk.patches[side+'sole']['center'][2];fore=sk.offset[side+'ball'][2]+sk.offset[side+'toe'][2]-z+w;back=z-sk.offset[side+'heel'][2]+w
    # Explicit conventional contiguous full-width treads. Both foot material
    # envelopes fit each tread, no source step support invented or moved later.
    a0=-fore-.015;z1=back+.015;edge=z1+fore+.015;z2=edge+back+.015;end=z2+fore+.015
    op['at']=(R@np.array([0.,0.,a0])+tr)[[0,2]].tolist()
    def plane(y,a,b):return [[-.8,y,a],[-.8,y,b],[.8,y,b],[.8,y,a]]
    h1=.06 if k==0 else .035 if short_body else .055;h2=.12 if k==0 else .065 if short_body else .105
    L['surfaces'][base]['local']=plane(0.,-1.5,end);L['surfaces'][first]['local']=plane(h1,0.,edge);L['surfaces'][second]['local']=plane(h2,edge,end)
    for a,r,foot_side,zz,hh in zip(A,req,(side,other),(z1,z2),(h1,h2)):
        r.update(format=ES.FORMAT3 if roll else ES.FORMAT2,rig_sha256=hashlib.sha256(Path(rig).read_bytes()).hexdigest(),normal_capacity_N={x:sk.data['mass_kg']*20. for x in 'LR'},sole_center_m=(R@np.array([half if foot_side=='L' else -half,hh,zz])+tr).tolist())
        if roll:
            t=P['timing']['actions'][a['id']];r['heel_roll']=dict(start_i=t['f'][0]*10,pitch_deg=18. if k==0 else 14.,toe_capacity_N=sk.data['mass_kg']*20.,min_toe_load_bw=.05)
    return P,L,rig,A
class Tests(unittest.TestCase):
    def test_aligned_two_native_source_stairs(self):
        from motion import foot_roll as FR
        from world import plan_world as PW
        from f6_plan_world import compile
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                h=Path(d)/str(k);h.mkdir();p,l,r,A=fixture(h,k);st=ST.from_plan(p,l);self.assertFalse(ST.problems(st),ST.problems(st));M,why=S.solve(st,{st['people'][0]['skeleton']:r});print('aligned roll',k,'PASS' if M else why,flush=True);self.assertIsNotNone(M,why)
                who=A[0]['actor'];obs=F.temporal.Motion(M,h);K=F.support.Contacts(obs);self.assertEqual(M['solver']['independent_native_checks']['failed'],0);self.assertEqual(len(M['heel_roll_transitions']),2);self.assertTrue({'upper','upper2'}<=set(K.solids))
                typed=[x for x in M['contacts'] if x.get('contact_kind')=='foot_roll_transition'];self.assertTrue(typed)
                for a,z in zip(A,M['heel_roll_transitions']):
                    rq=next(q for q in st['requests'] if q['id']==a['id']);rep=M['solver']['elevated_step_witness'][a['id']];self.assertEqual(rep['landing_i'],rq['phases']['swing'][1]);self.assertGreater(rep['heel_roll']['max_toe_load_N'],0.);self.assertGreater(rep['loads'][-1]['upper_N'],0.);FR.measured_roll_scope(obs,K,z)
                for fps in (24,48,60):self.assertEqual(len(F.MotionClock.from_motion(M).full_export(fps)),8*fps)
                for q in typed:self.assertTrue(FR.validate_transition(obs,K,q))
                # Faults must fail the actual typed geometry validator, not
                # disappear under a global shallow-contact exception.
                q=typed[0]
                for field,val in (('contact_parent','foreign'),('load',{'claim':1.,'unit':'N'}),('i',dict(q['i'],hold=[0,0]))):
                    f=copy.deepcopy(q);f[field]=val
                    with self.assertRaises(ValueError):FR.validate_transition(obs,K,f)
                tampered=copy.deepcopy(M);next(c for c in tampered['contacts'] if c['id']==q['id'])['contact_parent']='foreign';o=F.temporal.Motion(tampered,h);K2=F.support.Contacts(o)
                self.assertTrue(any(x['rule']=='SUP-03' and x['verdict']=='FAIL' for x in F.support.claims(o,K2)))
                end=st['samples_n']-1;D=dict(format=PW.FORMAT,plan_sha256=PW.raw_sha(PW.canon(p)),stage_sha256=PW.raw_sha(PW.canon(st)),actors={who:[dict(i=[0,end],condition='healthy',intent='source aligned ascending steps',attention=dict(kind='point',point_m=[0.,1.,3.]),breathing=True,still_reason='standing before and after source steps',source='numeric fixture')]},props={},air=None)
                world=compile(p,st,D,M,diagnostic=True);self.assertIsNotNone(world['actor_state_plan'],world['unresolved'])
    def test_short_body_and_previous_flat_ankle_refused(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d)/'short';h.mkdir();p,l,r,A=fixture(h,1,short_body=True);st=ST.from_plan(p,l);M,why=S.solve(st,{st['people'][0]['skeleton']:r});self.assertIsNone(M);self.assertTrue(any('too far' in x['why'] for x in why),why)
            h=Path(d)/'flat';h.mkdir();p,l,r,A=fixture(h,0,roll=False);st=ST.from_plan(p,l);M,why=S.solve(st,{st['people'][0]['skeleton']:r});print('flat control',bool(M),why,flush=True);self.assertIsNone(M,why)
if __name__=='__main__':unittest.main()
