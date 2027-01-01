"""Two unrelated source stories, morphologies and finite metric floors.
No media or source authority. Actual native FK/IK, independent original F3.
"""
import copy,math,tempfile,unittest
from pathlib import Path
import numpy as np
import f6_motion as F
from motion import grounded_crouch as GC
from motion import stage as ST,solve as S

def fixture(root,k):
    name='tall' if k==0 else 'small';txt=('A guard waits in a stone corridor. The guard crouches down. The guard rises.' if k==0 else 'A gardener waits in a garden. The gardener crouches down. The gardener stands up.')
    P=F.planner.make(F.story.text_source(txt),seconds=5,delivery_rates=(24,48,60));who=P['characters'][0]['id'];a=next(q for q in P['actions'] if q['verb']=='crouch');surf=P['places'][0]['surfaces'][0]['id'];rig=F.numeric_skeleton(root,name)
    pos=[-1.,.2,2.] if k else [0.,0.,0.];yaw=65. if k else 0.
    L=dict(people={who:dict(skeleton=name,at=[pos[0],pos[2]],surface=surf,facing=yaw)},surfaces={surf:dict(object='platform',friction=dict(value=.7 if k else .8,source='synthetic engineering fixture'),local=[[-1.,0.,-1.],[-1.,0.,1.],[1.,0.,1.],[1.,0.,-1.]])},objects=[dict(id='platform',static=True,p=pos,q=[1.,0.,0.,0.])],requests={})
    depth=.14 if k==0 else .075
    L['requests'][a['id']]=dict(params=dict(grounded_crouch=dict(format=GC.FORMAT,plan_sha256=P['plan_sha256'],action=a['id'],actor=who,surface=surf,lower_m=depth,evidence=dict(kind='synthetic-fixture',sha256='f'*64,description='independent numeric movement depth fixture'))))
    return P,L,ST.from_plan(P,L),{name:rig},a,depth
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name);c.controls=[]
        for k in (0,1):
            h=c.root/str(k);h.mkdir();P,L,stage,rig,a,d=fixture(h,k)
            assert not ST.problems(stage),ST.problems(stage)
            M,why=S.solve(stage,rig);print('actual native crouch',k,'PASS' if M else why,flush=True)
            c.controls.append((h,P,L,stage,rig,a,d,M,why))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_two_sources_crouch_return_and_stationary_feet(self):
        for h,P,L,stage,rig,a,d,M,why in self.controls:
            self.assertIsNotNone(M,why);who=a['actor'];obs=F.temporal.Motion(M,h)
            f=next(x for x in stage['requests'] if x['id']==a['id']);effect=P['timing']['actions'][a['id']]['effect']*10
            self.assertEqual(f['phases']['lower'][1],effect);self.assertEqual(f['phases']['hold'][0],effect)
            y=obs.joint(who,'pelvis')[:,1];self.assertGreater(float(y[0]-y[effect]),d*.65);self.assertAlmostEqual(y[0],y[-1],delta=.01)
            for side in 'LR':
                p=obs.patch(who,side+'sole');q=obs.place(who,p,p['points']);self.assertLess(float(np.linalg.norm(q-q[0],axis=2).max()),F.support.DRIFT[0])
            self.assertTrue(any(v['action']=='crouch' for v in M['state'][who]))
            fs=F.temporal.check(M,base=h)+F.support.check(M,base=h)+F.grasp.check(M,base=h)
            self.assertFalse([q for q in fs if q['verdict']=='FAIL'])
            self.assertTrue(M['solver']['diagnostic_only']);self.assertIn(a['id'],M['solver']['grounded_crouch_witness']);self.assertEqual(M['solver']['independent_native_checks']['failed'],0)
            print('native crouch',who,'pelvis lowering',float(y[0]-y[effect]),'relative height',float((y[effect]-stage['objects'][0]['p'][1])/F.SK.load(next(iter(rig.values()))).height),'native physical reviews',M['solver']['independent_native_checks']['review'],flush=True)
            for fps in (24,48,60):self.assertEqual(len(F.MotionClock.from_motion(M).full_export(fps)),5*fps)
    def test_wrong_or_missing_source_depth_and_native_capacity_refuse(self):
        h,P,L,stage,rig,a,d,M,why=self.controls[0]
        for op in ('missing','wrong_actor','stale_plan','wrong_surface','foreign_action','raw_phase','large_depth','short_depth','shallow_pose'):
            q=copy.deepcopy(L);r=q['requests'][a['id']];c=r['params']['grounded_crouch']
            if op=='missing':r.pop('params')
            elif op=='wrong_actor':c['actor']='unknown'
            elif op=='stale_plan':c['plan_sha256']='0'*64
            elif op=='wrong_surface':c['surface']='unknown'
            elif op=='foreign_action':c['action']='a00'
            elif op=='raw_phase':r['motion_phases']={'lower':[0,1]}
            elif op=='large_depth':c['lower_m']=1.
            elif op=='shallow_pose':c['lower_m']=.075
            else:c['lower_m']=.0001
            native=ST.from_plan(P,q);m,f=S.solve(native,rig);self.assertIsNone(m,op);self.assertTrue(f,op)
        q=copy.deepcopy(stage);next(r for r in q['requests'] if r['verb']=='crouch')['params']['grounded_crouch']['plan_sha256']='0'*64
        m,f=S.solve(q,rig);self.assertIsNone(m);self.assertTrue(f)
if __name__=='__main__':unittest.main(verbosity=2)
