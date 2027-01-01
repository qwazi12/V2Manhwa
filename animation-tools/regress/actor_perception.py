"""Source native actor-relative prerequisite checks; no audio or image."""
import copy,sys,unittest,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import actor_perception as AP
from regress.source_performance import source,intent,SP
from f5_generality import contract
from f6_motion import S,numeric_skeleton
from motion import stage as ST,layout as L,worker as W

class Tests(unittest.TestCase):
    def numeric(self,root,text,actor,target,facing):
        paths={k:numeric_skeleton(root,k) for k in ('small','tall')}
        s,r,p=source(text);raw,ct,ss=contract(p,dict(text=text,actors={actor:('small',-1,0,90),target:('tall',1,0,facing)},props={}),paths)
        stage=ST.from_plan(p,L.generate(raw,ct,ss)['layout']);self.assertFalse(ST.problems(stage));m,c,why=S.solve_bundle(stage,paths,width=160,height=120);self.assertIsNotNone(m,why)
        req=SP.obligations(p,s,r,intent(None,'wordless'));rigs={W.sha(Path(v).read_bytes()):Path(v).read_bytes() for v in paths.values()};return p,req,stage,m,rigs,c
    def test_two_actual_native_source_relative_geometry(self):
        with tempfile.TemporaryDirectory() as t:
            cases=[('In a station, a courier nods to a guard.','courier','guard',270),('In a hall, a clerk looks at a customer.','clerk','customer',90)]
            for text,actor,target,facing in cases:
                p,r,s,m,rigs,c=self.numeric(Path(t).resolve(),text,actor,target,facing)
                d=AP.derive(p,r,s,m,rigs);self.assertTrue(d['rows']);q=d['rows'][0];self.assertEqual((q['observer'],q['target']),(actor,target) if 'looks' in text else (target,actor));self.assertFalse(q['perception_approved']);self.assertEqual(q['i'][0],q['runs'][0]['i'][0]);self.assertEqual(q['i'][1],q['runs'][-1]['i'][1]);self.assertTrue(all(v['state']['auditory']=='NO_AUDIO_MODALITY_ESTABLISHED' for v in q['runs']))
                self.assertTrue(all(v['state']['observer_present'] and v['state']['target_present'] for v in q['runs']))
                print(text,q['runs'][:2],flush=True)
                expected='FRONT'
                self.assertIn(expected,{v['state']['head_hemisphere'] for v in q['runs']})
                self.assertIn('NO_INTERSECTION_IN_REGISTERED_GEOMETRY_ONLY',{v['state']['centre_ray'] for v in q['runs']})
                self.assertFalse(d['production_release']);self.assertFalse(d['physical_response_approved'])
    def test_general_world_source_response_roster(self):
        for text,who,verb,origin in [
            ('In a yard, a clerk waits. A guard stumbles. The clerk looks at the guard.','clerk','stumble','guard'),
            ('In a garden, a sailor waits. The wind gusts. The sailor looks.','sailor','gust','world')]:
            src,r,p=source(text);req=SP.obligations(p,src,r,intent(None,'wordless'));events=AP.source_roster(p,req)
            e=next(x for x in events if x['verb']==verb)
            self.assertEqual((e['actor'],e['actor_role']),(origin,'general_source_event'))
            self.assertTrue(any(r['actor']==who and r['response_f'] is not None for r in e['reactions']))
            rr=next(r for r in e['reactions'] if r['actor']==who)
            self.assertEqual(len(rr['response_f']),2)
            # Recorded source event obligation not silently waived by absent
            # camera or background actor status. Missing exact response row
            # must fail even when plan is otherwise self-sealed.
            q=copy.deepcopy(p);q['reactions']=[x for x in q['reactions'] if x['id']!=rr['id']]
            with self.assertRaises(Exception):AP.source_roster(q,req)
    def test_finite_obstruction_geometry(self):
        a=np.array([-1.,0.,0.]);b=np.array([1.,0.,0.]);wall=np.array([[0,-1,-1],[0,1,-1],[0,1,1],[0,-1,1]],float)
        self.assertEqual(AP.finite_segment_polygon(a,b,wall),'CROSS')
        self.assertEqual(AP.finite_segment_polygon(a,b,wall+np.array([0,2,0])),'DISJOINT')
        self.assertEqual(AP.finite_segment_polygon(a,b,wall+np.array([0,1,0])),'AMBIGUOUS')
        self.assertEqual(AP.finite_segment_polygon(a,b,wall[[0,2,1,3]]),'AMBIGUOUS')
        self.assertEqual(AP.finite_segment_polygon(a,b,wall+np.array([3,0,0])),'DISJOINT')
        c=np.array([0.,-1.,0.]);d=np.array([0.,1.,0.]);self.assertTrue(AP.capsule_intersection_possible(a,b,c,d,.1));self.assertFalse(AP.capsule_intersection_possible(a,b,c+[0,0,2],d+[0,0,2],.1))
    def test_motion_source_and_rig_faults(self):
        with tempfile.TemporaryDirectory() as t:
            p,r,s,m,rigs,c=self.numeric(Path(t).resolve(),'In a station, a courier nods to a guard.','courier','guard',270)
            q=copy.deepcopy(m);q['samples'][0]['actors'].pop('guard')
            for d in (q,dict(m,parents={'stage':'0'*64})):
                with self.assertRaises(Exception):AP.derive(p,r,s,d,rigs)
            with self.assertRaises(Exception):AP.derive(p,r,s,m,{})
            z=copy.deepcopy(r);z['events'][0]['actor']='guard'
            with self.assertRaises(Exception):AP.derive(p,z,s,m,rigs)
if __name__=='__main__':unittest.main(verbosity=2)
