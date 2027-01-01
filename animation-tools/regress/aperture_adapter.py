"""Actual generic native partial solver, two source contexts, no media."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:1]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from motion import aperture_adapter as A
from regress.native_aperture import inputs,pin,scope
from regress.f6_motion import numeric_skeleton
class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();h=Path(cls.tmp.name);cls.f=[]
        for k in (0,1):
            f=list(inputs(k));s,r,p,l,a,e,mat,pins=f
            from plan import planner
            p=planner.make(s,reading=r,delivery_rates=(24,48,60));f[2]=p
            a['plan_semantic_sha256']=p['plan_sha256'];l['requests']={x['id']:dict(target=dict(point=[0,0,0])) for x in p['actions']}
            ops=[q for q in A.N.A.SSE.compile_obligations(s,p,r)['obligations'] if q['field']=='aperture'];a['mechanisms'][0]['transitions']=[dict(obligation=q['id'],start_i=q['plan_window'][0]*10,end_i=q['effect_frame']*10) for q in ops]
            pins['plan']=pin('plan','plan-2',p);e['plan']=copy.deepcopy(pins['plan']);pins['author']=pin('author','data',a);e['author']=copy.deepcopy(pins['author'])
            actor=next(iter(l['people']));l['people'][actor]['at']=[-.75,0];l['people'][actor]['skeleton']='rig'
            pins['layout']=pin('layout','metric-layout',l);e['layout']=copy.deepcopy(pins['layout'])
            q=scope(f);state=A.N.native_state(q);sp=pin('state',A.N.KIND,state)
            path=numeric_skeleton(h,'tall' if not k else 'small');paths={'rig':path}
            original,partial,holds=A.body_stage(p,l,state,sp)
            body,why=A.SOLVE.solve(partial,paths)
            if body is None or why:raise AssertionError(why)
            rigs={actor:Path(path).read_bytes()}
            candidate=A.compose(original,partial,holds,body,state,sp,rigs)
            cls.f.append((p,l,state,sp,original,partial,holds,body,rigs,candidate))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_actual_native_controls(self):
        for p,l,state,sp,original,partial,holds,body,rigs,d in self.f:
            M=d['motion'];self.assertEqual(len(M['samples']),state['samples_n'])
            self.assertEqual(M['samples'],body['samples'])
            self.assertEqual({q['action']['verb'] for q in holds},{'open','close','reach'})
            self.assertTrue(original['unresolved']);self.assertFalse(partial['unresolved'])
            self.assertNotIn('reach',{q['verb'] for q in partial['requests']})
            self.assertTrue(A.N.verify_world(M,state,original,sp,[sp]))
            self.assertFalse(d['actor_execution_verified']);self.assertFalse(d['production_release']);self.assertFalse(d['clearance']['continuous_actual_body_collision_verified'])
            self.assertTrue(all(q['id'] not in M['things'] for q in state['objects']))
    def test_collision_and_duplicate_geometry(self):
        _,_,state,sp,original,partial,holds,body,rigs,_=self.f[0]
        b=copy.deepcopy(body);who=next(iter(b['skeletons']));j=b['samples'][10]['actors'][who]['joints']
        for q in j.values():q[0]+=1.75
        with self.assertRaises(A.PC.Hold):A.clearance(b,state,rigs)
        b=copy.deepcopy(body);target=state['replaces_rigid_prop_ids'][0];z=next(q for q in b['surfaces'] if q['object']==target);b['surfaces'].append(dict(z,id='duplicated-rigid-face'))
        with self.assertRaises(ValueError):A.compose(original,partial,holds,b,state,sp,rigs)
        b=copy.deepcopy(body);b['contacts'].append(dict(a=dict(actor=who),b=dict(object=target)))
        with self.assertRaises(A.PC.Hold):A.compose(original,partial,holds,b,state,sp,rigs)
    def test_source_clock_and_mode_faults(self):
        p,l,state,sp,original,partial,holds,body,rigs,_=self.f[1]
        l0=copy.deepcopy(l);next(iter(l0['people'].values()))['at']=[0.,0.]
        with self.assertRaises(ValueError):A.body_stage(p,l0,state,sp)
        bad=copy.deepcopy(state);bad['objects'][1]['transforms'][0]['p'][0]+=1.
        with self.assertRaises(ValueError):A.body_stage(p,l,bad,sp)
        reset=copy.deepcopy(state);cut=reset['logical_states'][0]['cuts'][1]['i'][0];reset['objects'][1]['transforms'][cut]=copy.deepcopy(reset['objects'][1]['transforms'][0]);resetpin=pin('state',A.N.KIND,reset)
        # Choose an explicit nonzero open sample if the exact cut happens to be closed.
        if reset['objects'][1]['transforms'][cut]==state['objects'][1]['transforms'][cut]:
            cut=next(i for i,q in enumerate(state['objects'][1]['transforms']) if q!=state['objects'][1]['transforms'][0]);reset['objects'][1]['transforms'][cut]=copy.deepcopy(reset['objects'][1]['transforms'][0]);resetpin=pin('state',A.N.KIND,reset)
        with self.assertRaises(ValueError):A.body_stage(p,l,reset,resetpin)
        b=copy.deepcopy(body);b['parents']['stage']='0'*64
        with self.assertRaises(ValueError):A.compose(original,partial,holds,b,state,sp,rigs)
        self.assertFalse(A.stage_metadata(None,None,None,[],[],None,None)['production_release'])
        with self.assertRaises(ValueError):A.stage_metadata(None,None,None,[],[],Path('/invalid'),None)
if __name__=='__main__':unittest.main(verbosity=2)
