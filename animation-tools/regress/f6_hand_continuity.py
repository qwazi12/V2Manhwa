"""Numerical hand continuity, no media or production claim."""
import copy,tempfile,unittest
from pathlib import Path
import numpy as np
import f6_motion as F
from f6_hard_actions import request
import hand_transition as H
import vertical_pose as V
from motion3_clock import MotionClock

def stage_for(k,legacy=False,retain_stale_living=False):
    _,_,s=F.fixture(k);who=s['people'][0]['id'];side='R' if k==0 else 'L'
    s['samples_n']=241;s['shots']=[dict(s['shots'][0],i=[0,240],subject=[who],size='full',angle='eye',move='static',axis=None)]
    s['requests']=[request('idle',who,'idle',0,240)]
    # This manually shortened idle pose is a synthetic metric calibration,
    # not the original 3-second source plan or a living-performance claim.
    # Retain the old mismatched record solely for the negative control.
    if not retain_stale_living:
        original=s.get('source',{}).get('plan_sha256')
        for person in s['people']:person.pop('source_living',None)
        s['source']=dict(format='synthetic-reference-pose-1',original_plan_sha256=original,authority='NUMERIC_REFERENCE_ONLY_NO_SOURCE_OR_ART_APPROVAL')
    s['things']=[dict(id='cup' if k==0 else 'tool',shape=(dict(kind='box',size=[.1,.1,.1]) if legacy else dict(kind='prism',sides=6,radius=.038,height=.16)) if k==0 else dict(kind='prism',sides=8,radius=.025,height=.15),mass=dict(value=.2,source='synthetic metric fixture'),at=dict(held_by=who,hand=side))]
    return s,who,side

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name)
        c.controls=[]
        for k,n in [(0,'tall'),(1,'small')]:
            s,w,side=stage_for(k);rig=F.numeric_skeleton(c.root,n)
            solver=F.S.Solver(s,{n:rig});solver.stage_sha=F.S.stage_sha(s)
            m=solver.run()
            if m is None:raise AssertionError(solver.refused)
            c.controls.append((s,w,side,rig,solver,m))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_stale_source_living_reference_negative(self):
        for k in (0,1):
            old,_,_=stage_for(k,retain_stale_living=True)
            self.assertTrue(any('malformed source living continuity scope' in r for r in F.ST.problems(old)))
            fixed,_,_=stage_for(k)
            self.assertFalse(F.ST.problems(fixed));self.assertEqual(fixed['source']['format'],'synthetic-reference-pose-1')
            self.assertTrue(all('source_living' not in q for q in fixed['people']))
    def test_real_initial_grip_no_native_jump(self):
        for s,w,side,rig,solver,m in self.controls:
            g=next(x for x in m['contacts'] if x['mode']=='grip');self.assertEqual(g['i']['hold'],[0,240]);self.assertIsNone(g['i']['approach'])
            self.assertEqual(g['a']['part'],side+'hand');self.assertEqual(g['b']['object'],s['things'][0]['id'])
            obs=F.temporal.Motion(m,self.root)
            for f in F.SK.FINGERS:
                for n in (1,2,3,4):self.assertLess(np.max(np.linalg.norm(np.diff(obs.joint(w,side+f+str(n)),axis=0),axis=1)),.001)
            self.assertFalse([v for v in F.temporal.check(m,base=self.root) if v['verdict']=='FAIL'])
            obj=next(x for x in m['objects'] if x['id']==s['things'][0]['id'])
            tr=obj['transforms'];p=np.asarray([tr[0 if obj['static'] else i]['p'] for i in range(241)])
            wr=obs.joint(w,side+'wrist');rf=obs.turn[w][side+'wrist']
            relative=np.einsum('nji,nj->ni',rf,p-wr)
            self.assertLess(np.max(np.linalg.norm(relative-relative[0],axis=1)),.000005)
            clock=MotionClock.from_motion(m)
            for fps in (24,48,60):self.assertEqual(len(list(clock.full_export(fps))),fps)
    def test_physical_gate_not_bypassed_for_initial_hold(self):
        for s,w,side,rig,solver,m in self.controls:
            # Actual pose continuity is repaired, but the current independent
            # prop solid/patch support policy can still reject the geometry.
            fails=[v for g in (F.temporal,F.support,F.grasp) for v in g.check(m,base=self.root) if v['verdict']=='FAIL']
            out,why=F.S.solve(s,{s['people'][0]['skeleton']:rig})
            if fails:
                self.assertIsNone(out);self.assertTrue(any('independent native physical' in v['why'] for v in why),why)
            else:
                self.assertIsNotNone(out,why)
    def test_actual_local_finger_track_source_shape(self):
        for s,w,side,rig,sol,m in self.controls:
            sk=F.SK.load(rig);closed=sol.people[w].hand[side]
            clock=MotionClock([240,1],241)
            track=H.quintic_track(side,closed,clock,approach_i=0,acquire_i=80,release_i=160,open_i=240)
            # Repose a real source skeleton using exact native angles; no
            # world grip is claimed by this local primitive.
            base=V.angles(sk,m['samples'][0]['actors'][w]);rows=[]
            for i,p in enumerate(track):
                q=copy.deepcopy(base);q.update(p);rows.append(dict(i=i,actors={w:V.serialize(sk,q)}))
            test=copy.deepcopy(m);test['samples']=rows;test['contacts']=[];test['objects']=[];test['surfaces']=[]
            fails=[v for v in F.temporal.check(test,base=self.root) if v['verdict']=='FAIL']
            self.assertFalse(fails,[(v['rule'],v['observed']) for v in fails])
            self.assertEqual(track[80],closed);self.assertEqual(track[160],closed)
            # A single closed-hand frame inserted into an opening path is
            # not allowed by the old independent temporal checker.
            bad=copy.deepcopy(test);bad['samples'][2]['actors'][w]=copy.deepcopy(rows[80]['actors'][w])
            self.assertTrue(any(v['verdict']=='FAIL' for v in F.temporal.check(bad,base=self.root)))
    def test_exact_moving_material_fk_wrist_track(self):
        from f6_vertical_pose import fixture
        from scipy.spatial.transform import Rotation
        for morph,side in ((0,'L'),(1,'R')):
            sk,other,seed,_other,patch=fixture(self.root,morph,side)
            clock=MotionClock([240,1],121)
            J,Fm=V.exact_row(sk,seed);w=side+'wrist';center=J[w]+Fm[w]@np.array([.012,-.006,.009])
            mats=[]
            for i in range(clock.samples_n):
                u=i/clock.terminal_i;e=u**3*(10-15*u+6*u*u)
                mats.append(dict(i=i,center_m=(center+np.array([.009,-.007,.005])*e).tolist(),frame=(Rotation.from_rotvec([0.,.035*e,0.]).as_matrix()@Fm[w]).tolist()))
            rows=H.follow_material(sk,side,seed,clock,mats)
            p0=np.asarray(mats[0]['center_m']);R0=np.asarray(mats[0]['frame']);d=R0.T@(J[w]-p0);L=R0.T@Fm[w]
            for q,r in zip(rows,mats):
                X,A=V.exact_row(sk,q)
                p,R=H.material_wrist(r['center_m'],r['frame'],d,L)
                self.assertLess(np.linalg.norm(X[w]-p),.00002);self.assertLess(np.linalg.norm(A[w]-R),.0001)
            # No grip or contact is inferred from this test's material
            # target. Verify original temporal rules against real FK rows.
            _,_,_,_,_,m=self.controls[morph];q=copy.deepcopy(m)
            who=next(iter(q['skeletons']));q['samples_n']=121;q['samples']=[dict(i=i,actors={who:r}) for i,r in enumerate(rows)];q['presence']={who:[dict(i=[0,120],state='present',reason='numeric wrist control')]};q['contacts']=[];q['objects']=[];q['surfaces']=[]
            f=F.temporal.check(q,base=self.root);self.assertFalse([v for v in f if v['verdict']=='FAIL'],[(v['rule'],v['observed']) for v in f if v['verdict']=='FAIL'])
            bad=copy.deepcopy(mats);bad[2]['i']=1
            with self.assertRaises(ValueError):H.follow_material(sk,side,seed,clock,bad)
            bad=copy.deepcopy(mats);bad[2]['center_m'][0]+=9.
            with self.assertRaises(ValueError):H.follow_material(sk,side,seed,clock,bad)
    def test_bad_geometry_clock_or_side(self):
        _,_,side,_,sol,_=self.controls[0];P=next(iter(sol.people.values()));shape=P.hand[side];c=MotionClock([240,1],241)
        for kwargs in (dict(approach_i=0,acquire_i=1),dict(approach_i=True,acquire_i=50),dict(approach_i=0,acquire_i=60,release_i=120),dict(approach_i=0,acquire_i=60,release_i=120,open_i=121)):
            with self.assertRaises(ValueError):H.quintic_track(side,shape,c,**kwargs)
        with self.assertRaises(ValueError):H.blend('L' if side=='R' else 'R',shape,1.)
        with self.assertRaises(ValueError):H.blend(side,shape,1.0001)
        bad=copy.deepcopy(shape);bad.pop(next(iter(bad)))
        with self.assertRaises(ValueError):H.blend(side,bad,.5)
        with self.assertRaises(ValueError):H.material_wrist([0,0,0],np.diag([-1,1,1]),[0,0,0],np.eye(3))
        p,R=H.material_wrist([2,3,4],np.eye(3),[.01,.02,.03],np.eye(3));self.assertTrue(np.allclose(p,[2.01,3.02,4.03]));self.assertTrue(np.allclose(R,np.eye(3)))
if __name__=='__main__':unittest.main(verbosity=2)
