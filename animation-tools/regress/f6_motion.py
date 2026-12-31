"""Generic plan->motion-3->camera-1 regression using two unrelated offline stories.
No media, no rendering or external models: synthetic numeric skeletons/layouts.
"""
import copy,json,math,os,sys,tempfile,unittest
from pathlib import Path
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('VECLIB_MAXIMUM_THREADS','1')
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'motion'),str(R/'plan'),str(R/'character'),str(R/'world'),str(R/'grey3d'),str(R/'gates'),str(R)]
import planner,story,stage as ST,solve as S,camera as C,skeleton as SK,fixture as F,temporal,support,grasp
from motion3_clock import MotionClock

STORIES=('A guard walks along a stone corridor.','A clerk waits by a wooden counter. The clerk looks at a clock.')

def numeric_skeleton(root,name):
    b=F.BODIES[name]; d=SK.build(dict(character='fixture-'+name,id='fixture-sheet-'+name,version=1,fixture=True,height=b['height'],offsets=F.offsets(b),widths=F.widths(b)),'0'*64)
    d['mass_kg']=70 if name=='tall' else 48; p=root/(name+'.json');SK.save(d,p);return str(p)

def fixture(k,source_text=None):
    P=planner.make(story.text_source(STORIES[k] if source_text is None else source_text),seconds=3); surf=P['places'][0]['surfaces'][0]['id'];who=P['characters'][0]['id']
    L=dict(people={who:dict(skeleton='tall' if k==0 else 'small',at=[0,0],surface=surf,facing=0)},surfaces={surf:dict(object='platform',friction=dict(value=.8,source='synthetic engineering fixture'),local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]])},objects=[dict(id='platform',static=True,p=[0,0,0],q=[1,0,0,0])],requests={})
    if k==0:L['requests'][P['actions'][0]['id']]=dict(target=dict(distance=.4),part='R')
    else:
        L['things']={prop['id']:dict(shape=dict(kind='box',size=[.4,.8,.4] if prop['id']=='counter' else [.12,.2,.12]),mass=dict(value=15 if prop['id']=='counter' else .5,source='synthetic layout'),at=dict(surface=surf,p=[2.,3.] if prop['id']=='counter' else [1.,3.])) for prop in P['props']}
        for act in P['actions']:L['requests'][act['id']]=dict(target=dict(point=[1.,1.55,3.] if act['verb']=='look' else [2.,1.,3.]))
    return P,L,ST.from_plan(P,L)

class MotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.paths={n:numeric_skeleton(cls.root,n) for n in ('tall','small')};cls.controls=[]
        for k in range(2):
            P,L,stage=fixture(k);M,Cam,ref=S.solve_bundle(stage,cls.paths)
            if M is None:raise AssertionError(f'story {k} refused {ref}')
            cls.controls.append((P,L,stage,M,Cam));(cls.root/f'motion{k}.json').write_text(S.text(M))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_unrelated_plan_stories_and_lineage(self):
        for k,(P,L,stage,M,Cam) in enumerate(self.controls):
            with self.subTest(story=k):
                self.assertEqual(M['format'],'motion-3');self.assertEqual(stage['source']['plan_sha256'],P['plan_sha256']);self.assertEqual(M['parents']['stage'],S.stage_sha(stage));self.assertEqual(Cam['parents']['motion_sha256'],C.sha(M));self.assertTrue(M['solver']['diagnostic_only']);self.assertTrue(Cam['diagnostic_only'])
                self.assertTrue(stage['declared']);self.assertFalse(stage['unresolved']);self.assertEqual(set(M['skeletons']),{P['characters'][0]['id']})
                self.assertTrue(all(v['state']=='present' for v in M['presence'][P['characters'][0]['id']]))
    def test_native_and_24_48_60_camera_ticks(self):
        for P,L,stage,M,Cam in self.controls:
            clock=MotionClock.from_motion(M);self.assertEqual(clock.samples_n,721)
            rows=[r for shot in stage['shots'] for r in Cam['samples'][shot['id']]];self.assertEqual([r['i'] for r in rows],list(range(720)))
            idx={r['i']:r for r in rows}
            for fps in (24,48,60):
                ticks=list(clock.full_export(fps));self.assertEqual(len(ticks),fps*3);self.assertNotIn(720,ticks);self.assertTrue(all(i in idx and len(idx[i]['matrix'])==3 for i in ticks))
    def test_walk_moves_look_turns_without_fake_position(self):
        p,_,_,M,_=self.controls[0];w=p['characters'][0]['id'];first=M['samples'][0]['actors'][w]['root']['p'];last=M['samples'][-1]['actors'][w]['root']['p'];self.assertAlmostEqual(last[2]-first[2],.4,delta=.02);self.assertGreater(M['solver']['measures'][w]['travel']['steps'],1)
        p,_,_,M,_=self.controls[1];w=p['characters'][0]['id'];self.assertGreater(M['solver']['measures'][w]['head_turn_deg_s'],1.);self.assertLess(M['solver']['measures'][w]['foot_drift_mm'],.001);self.assertEqual(set(M['things']),{x['id'] for x in p['props']})
    def test_original_motion_gates_and_contacts(self):
        for k,(_,_,stage,M,Cam) in enumerate(self.controls):
            self.assertTrue(M['contacts']);self.assertTrue(all(c['b']['surface']==stage['surfaces'][0]['id'] for c in M['contacts'] if c['mode']=='plant'))
            for g in (temporal,support,grasp):
                reports=g.check(self.root/f'motion{k}.json');bad=[r for r in reports if r['verdict']=='FAIL']
                self.assertEqual(bad,[],(k,g.__name__,[(b['rule'],b['observed']) for b in bad[:5]]))
    def test_missing_metric_and_unsupported_action_refused(self):
        p,L,_,_,_=self.controls[0];bad=copy.deepcopy(L);bad['requests'][p['actions'][0]['id']].pop('target');stage=ST.from_plan(p,bad);M,F=S.solve(stage,self.paths);self.assertIsNone(M);self.assertTrue(F)
        q=copy.deepcopy(p);q['actions'][0]['verb']='teleport';M,F=S.solve(ST.from_plan(q,L),self.paths);self.assertIsNone(M);self.assertTrue(any('no movement' in x['why'] for x in F))
    def test_initial_edge_invalid_polygon_and_invalid_clock(self):
        base=self.controls[0][2]
        for what in ('edge','star','clock','duplicate','shot-gap'):
            s=copy.deepcopy(base)
            if what=='edge':s['people'][0]['at']=[20,20]
            elif what=='star':s['surfaces'][0]['local']=[[math.cos(2*math.pi*k/5),0,-math.sin(2*math.pi*k/5)] for k in (0,2,4,1,3)]
            elif what=='clock':s['samples_n']=True
            elif what=='duplicate':s['objects'][0]['q']=[2,0,0,0]
            else:s['shots'][0]['i'][0]=20
            m,r=S.solve(s,self.paths);self.assertIsNone(m,what);self.assertTrue(r,what)
    def test_camera_refuses_bad_stage_binding_and_unsupported_view(self):
        _,_,stage,M,Cam=self.controls[0];bad=copy.deepcopy(stage);bad['shots'][0]['size']='insert'
        with self.assertRaises(ValueError):C.solve_camera(bad,M)
        m=copy.deepcopy(M);m['parents']['stage']=S.stage_sha(bad)
        with self.assertRaises(Exception):C.solve_camera(bad,m)
    def test_replay_byte_determinism(self):
        _,_,stage,M,Cam=self.controls[1];m,c,f=S.solve_bundle(stage,self.paths);self.assertFalse(f);self.assertEqual(S.text(m),S.text(M));self.assertEqual(S.text(c),S.text(Cam))

if __name__=='__main__':unittest.main(verbosity=2)
