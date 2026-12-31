"""Native numerical relaxation of source-idle actors, not a render or breath certification."""
import copy,sys,tempfile,unittest,math
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'motion'),str(R/'gates')]
from f6_metric_layout import contract_fixture
from f6_motion import numeric_skeleton
from motion import solve as S,stage as ST,layout as L
from world import actor_state as ACT
import temporal,support,grasp

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.rows=[]
        for k,text in enumerate(('A clerk waits by a wooden counter in a room. The clerk looks at a clock.',
            'A guard waits in a stone corridor.')):
            dd=cls.root/f'story{k}';dd.mkdir()
            p,raw,c,ss,paths=contract_fixture(1,dd,text)
            stage=ST.from_plan(p,L.generate(raw,c,ss)['layout'])
            # Independently authored original second morphology; no inherited
            # source pose, same shared metric scene and fixed registered feet.
            if k:
                stage['people'][0]['skeleton']='tall';paths={'tall':numeric_skeleton(dd,'tall')}
            m,err=S.solve(stage,paths);assert m is not None,err
            cls.rows.append((p,stage,m,paths))
        dd=cls.root/'freeze';dd.mkdir()
        p,raw,c,ss,paths=contract_fixture(1,dd,'A clerk waits by a wooden counter in a room.')
        st=ST.from_plan(p,L.generate(raw,c,ss)['layout'])
        for r in st['requests']:
            if r['verb']=='idle':r['params']['physiology']=dict(mode='freeze',source='original fixture explicit stillness',reason='independent numerical hold control, no source unconscious diagnosis')
        m,e=S.solve(st,paths);assert m is not None,e;cls.frozen=(p,st,m,paths)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def actor_rows(self,row,conscious=True,breathing=True):
        p,s,m,paths=row;w=s['people'][0]['id'];n=m['samples_n'];end=n-1
        # Independent test intent/attention. Named prop positions are exactly
        # from the declared native static geometry, not invented gaze targets.
        target=next((r['target'].get('thing') for r in s['requests'] if r['verb']=='look'),None)
        if not target:target=next(iter(m['things']),None)
        point=[0.,1.3,3.]
        if target:
            t=next(x for x in s['things'] if x['id']==target);o=next(x for x in m['objects'] if x['id']==target)
            h=t['shape']['size'][1] if t['shape']['kind']=='box' else t['shape']['height'];point=list(o['transforms'][0]['p']);point[1]+=h/2
        # Source-facing watch/rest semantics known to this independent fixture;
        # a look is explicitly preserved during its actual authored interval.
        state=[dict(i=[0,end],id=w+'-watch',state='stationary watch',condition='healthy' if conscious else 'unconscious',
                    conscious=conscious,intent='watch the named object' if conscious else 'explicit diagnostic freeze',
                    attention=dict(kind='point',point_m=point),posture='standing',action='watch' if conscious else 'rest',
                    source='original independent fixture state',still_reason='standing quietly',breathing=breathing,responds_to=[])]
        props=[dict(id=t['id'],max_speed_mps=1.,states=[dict(i=[0,end],owner=None,mode='rest',attachment=None,source='static stage fixture')]) for t in s['things']]
        AP=dict(format=ACT.INPUT,cast=[dict(id=w,role='background',lifecycle=[dict(i=[0,end],present=True,reason='original fixture presence')],states=state)],
                events=[],props=props,world_object_ids=[x['id'] for x in s['objects']],cuts=[x['i'][0] for x in s['shots']])
        A=ACT.compile_state(m,AP);return ACT.check(m,AP,A)
    def test_two_morphologies_native(self):
        for row in self.rows:
            p,s,m,paths=row;w=s['people'][0]['id'];J=np.array([x['actors'][w]['joints']['chest'] for x in m['samples']])
            d=float(np.linalg.norm(np.ptp(J,axis=0)));print(w,'chest p-p m',round(d,6),'foot drift mm',m['solver']['measures'][w]['foot_drift_mm'],flush=True)
            self.assertGreaterEqual(d,ACT.BREATH)
            self.assertLess(d,.025)
            self.assertLess(m['solver']['measures'][w]['foot_drift_mm'],.01)
            F=self.actor_rows(row);self.assertFalse([x for x in F if x['verdict']=='FAIL'],F)
            print(w,'ACT-02',[(x['verdict'],x['observed']) for x in F if x['rule']=='ACT-02'],flush=True)
            self.assertTrue(any(x['rule']=='ACT-02' and x['verdict']=='PASS' for x in F),F)
            root=np.array([x['actors'][w]['root']['p'] for x in m['samples']])
            self.assertGreaterEqual(float(np.linalg.norm(np.ptp(J-root,axis=0))),ACT.BREATH)
            # No evasion of stillness threshold by creating faster motion.
            allj=np.array([list(x['actors'][w]['joints'].values()) for x in m['samples']])
            self.assertLess(float(np.linalg.norm(np.diff(allj,axis=0),axis=2).max()*240),ACT.CALM)
    def test_real_temporal_support_grasp(self):
        for p,s,m,paths in self.rows:
            path=Path(next(iter(paths.values()))).parent/'relaxed-motion.json';path.write_text(S.text(m))
            for gate in (temporal,support,grasp):
                rows=gate.check(path);self.assertFalse([r for r in rows if r['verdict']=='FAIL'],(gate.__name__,[r for r in rows if r['verdict']=='FAIL'][:3]))
    def test_no_independent_actor_clone(self):
        declarations=[]
        for p,s,m,_ in self.rows:
            x=next(d['value'] for d in m['declared'] if d['field'].endswith('.idle_weight_breathing'));declarations.append(x)
            self.assertGreater(x['period_s'],2.5);self.assertLess(x['period_s'],4.5)
            self.assertLess(x['crouch_amplitude_m'],.013)
        self.assertNotEqual(declarations[0]['phase_rad'],declarations[1]['phase_rad'])
        self.assertNotEqual(declarations[0]['torso_m'],declarations[1]['torso_m'])
    def test_explicit_freeze_not_breathing_override(self):
        p,s,m,paths=self.frozen;w=s['people'][0]['id']
        d=float(np.linalg.norm(np.ptp([r['actors'][w]['joints']['chest'] for r in m['samples']],axis=0)))
        self.assertLess(d,ACT.BREATH)
        self.assertTrue(any('explicit authored freeze' in x['why'] for x in m['unknown']))
        self.assertTrue(any(x['rule']=='ACT-02' and x['verdict']=='FAIL' for x in self.actor_rows(self.frozen)))
        # Independent unconscious diagnostic state may remain still but is not
        # a validated conscious freeze or a certified unconscious standing pose.
        rows=self.actor_rows(self.frozen,conscious=False,breathing=False)
        self.assertFalse(any(x['rule']=='ACT-02' and x['verdict']=='FAIL' for x in rows))
        self.assertTrue(any(x['rule']=='ACT-05' and x['verdict']=='NEEDS REVIEW' for x in rows))
    def test_invalid_freeze_refused(self):
        p,s,m,paths=self.frozen;s=copy.deepcopy(s)
        s['requests'][0]['params']['physiology'].pop('source')
        out,e=S.solve(s,paths);self.assertIsNone(out);self.assertTrue(any('physiology' in x['why'] for x in e))
if __name__=='__main__':unittest.main()
