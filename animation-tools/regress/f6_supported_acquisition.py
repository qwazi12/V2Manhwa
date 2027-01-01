"""Actual native source-bound supported rigid prop acquisition/release; no media.
Metric and rig controls synthetic. Pressure and real material calibration unproved.
Requires planner supported-reach source witness (e7caff5 or later).
"""
import sys,tempfile,copy,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R)]
from plan import planner,story,approach
from f5_prop_handoff import layout
import f6_motion as F
# use geometric test helper to derive fixture placements from exact body model
# (separate from production source-driven action solver)
import f6_hand_continuity as H
import prop_grasp as PG
def setup(k,candidate,root):
    # Explicit synthetic metric layout derived from a separately solved legal
    # source-rig pose, not scenario constants in production movement code.
    s,w,side=H.stage_for(k);rig=F.numeric_skeleton(root,s['people'][0]['skeleton'])
    ref=F.S.Solver(s,{s['people'][0]['skeleton']:rig});ref.stage_sha=F.S.stage_sha(s);m=ref.run()
    if m is None:raise ValueError(ref.refused)
    P=ref.people[w];wr=P.J[0,F.SK.JOINTS.index(side+'wrist')];Mh=P.F[0,F.SK.JOINTS.index(side+'wrist')]
    prop=s['things'][0];prop['shape']=dict(kind='prism',sides=10,radius=.039,height=.23) if k==0 else prop['shape']
    T=F.S.Thing(ref.W,prop);best=None;UP=np.array([0,1.,0])
    for face in range(T.m):
        sg=F.SK.sign_of(side);nf=T.normal(face);At=np.stack([nf,UP,np.cross(nf,UP)],1);Bh=np.array([[sg,0,0],[0,0,1.],[0,-sg,0]]).T;R=Bh@At.T
        err=np.linalg.norm(R.T-Mh)
        if best is None or err<best[0]:best=(err,face,R)
    _,face,R=best;nf=T.normal(face);seed,_=P.closed(side,T.ap+F.S.GAP,T.rc+2*F.S.GAP);cp=np.asarray(P.sk.patches[side+'palm']['center']);p0=cp-R@(nf*(T.ap+F.S.GAP)+UP*T.h/2)
    _,(_,fix),_=PG.fit_initial(P.sk,side,T.surfaces(),R,p0,seed,f'{T.id}_side{face}')
    p=wr+R.T@fix+candidate
    prop['at']=dict(surface='table_top',p=[p[0],p[2]])
    r=T.rc+.012;x,y,z=p
    s['surfaces'].append(dict(id='table_top',object='support_table',friction=dict(value=.65,source='numeric fixture'),local=[[x-r,y,z-r],[x-r,y,z+r],[x+r,y,z+r],[x+r,y,z-r]]))
    s['requests']=[dict(verb='grab',params=dict(supported_contact=dict(surface='table_top',face=face,source='synthetic exact metric source',reason='supported grasp without lifting')))]
    return s,rig
TEXTS=('In a kitchen, a cook waits by a cup on the counter. The cook reaches for the cup with his right hand. The cook grips the cup with his right hand. The cook releases the cup.',
'In a shop, a clerk waits beside a tool on the table. The clerk reaches for the tool with his left hand. The clerk grips the tool with his left hand. The clerk releases the tool.')
def source(k,root):
 stage,rig=setup(k,np.zeros(3),root);p=planner.make(story.text_source(TEXTS[k]),seconds=6,delivery_rates=(24,48,60));assert not p['unresolved'],p['unresolved']
 reach=next(a for a in p['actions'] if a['verb']=='reach');wit,why=approach.supported_reach(p,reach['id']);assert wit,why;l=layout(p)
 w=wit['actor'];obj=wit['target'];support=wit['support'];r=next(a for a in stage['requests'] if a['verb']=='grab')['params']['supported_contact'];l['people'][w]['skeleton']=stage['people'][0]['skeleton']
 t=stage['things'][0];l['things'][obj].update(shape=t['shape'],at=t['at'])
 l['objects'].append(dict(id=support,static=True,p=[0,0,0],q=[1,0,0,0]))
 top=next(s for s in stage['surfaces'] if s['id']=='table_top')
 l['supported_surfaces']={support:dict(id='table_top',object=support,local=top['local'],friction=top['friction'],source='synthetic exact finite support fixture')}
 l['requests'][wit['grip']]=dict(params=dict(supported_contact=r))
 # Allocate engine close based on actual source timing, not invented frame count.
 T=p['timing']['actions'][wit['grip']];a,b=[x*10 for x in T['f']];e=T['effect']*10
 l['requests'][wit['grip']]['motion_phases']=dict(approach=[a,a+10],close=[a+10,e],hold=[e,b])
 T=p['timing']['actions'][wit['release']];a,b=[x*10 for x in T['f']];e=T['effect']*10
 l['requests'][wit['release']]=dict(motion_phases=dict(open=[a,e],withdraw=[e,b]))
 st=F.ST.from_plan(p,l);assert not F.ST.problems(st),F.ST.problems(st);return st,rig,p,l,wit


from motion3_clock import MotionClock

def failures(r,rule=None):return [v for v in r if v['verdict']=='FAIL' and (rule is None or v['rule']==rule)]

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name);c.controls=[]
        for k in (0,1):
            s,rig,p,l,w=source(k,c.root);m,why=F.S.solve(s,{s['people'][0]['skeleton']:rig})
            if m is None:raise AssertionError(why)
            c.controls.append((s,rig,p,l,w,m,None))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_two_unrelated_source_stories_actual_native_acquisition_release(self):
        for s,rig,p,l,w,m,cam in self.controls:
            grip=next(c for c in m['contacts'] if c['mode']=='grip');r=m['supported_grips'][grip['id']]
            self.assertEqual(r['support']['source_relation'],w);self.assertGreater(grip['i']['hold'][0],0)
            self.assertIsNotNone(grip['i']['release']);self.assertIsNone(grip['load']['claim'])
            rec=next(o for o in m['objects'] if o['id']==w['target']);self.assertTrue(rec['static']);self.assertEqual(len(rec['transforms']),1)
            state=m['things'][w['target']]['grip_state'];self.assertEqual([v['holder'] for v in state],[None,w['actor'],None]);self.assertTrue(all(v['support']==r['support']['surface'] for v in state))
            self.assertEqual([v['i'] for v in state],[[0,grip['i']['hold'][0]-1],grip['i']['hold'],[grip['i']['release'],m['samples_n']-1]])
            self.assertTrue(any(c.get('contact_kind')=='grasp_transition' for c in m['contacts']))
            fs=[v for g in (F.temporal,F.support,F.grasp) for v in g.check(m,base=self.root)]
            self.assertFalse(failures(fs),[(v['rule'],v['observed']) for v in failures(fs)])
            self.assertTrue(any(v['rule']=='SUP-03' and v['verdict']=='PASS' and 'static supported base' in v['observed'] for v in fs))
            self.assertTrue(any(v['rule']=='SUP-11' and v['verdict']=='NEEDS REVIEW' and 'pressure' in v['observed'] for v in fs))
            self.assertTrue(m['solver']['diagnostic_only'])
            clock=MotionClock.from_motion(m)
            for fps in (24,48,60):self.assertEqual(len(list(clock.full_export(fps))),int(clock.duration*fps))
            # Motion acceptance is separate from camera capability. Preserve
            # unsupported source actor-insert rather than rewrite the shot.
            try:cam=F.C.solve_camera(s,m,width=160,height=120)
            except Exception as exc:self.assertIn('actor insert',str(exc))
            else:self.assertEqual(cam['parents']['motion_sha256'],F.C.sha(m))
    def test_source_support_binding_fails_closed(self):
        s,rig,p,l,w,m,cam=self.controls[0]
        for fault in ('missing','wrong_object','wrong_surface','no_relation'):
            q=copy.deepcopy(l)
            if fault=='missing':q.pop('supported_surfaces')
            elif fault=='wrong_object':q['supported_surfaces'][w['support']]['object']='floor'
            elif fault=='wrong_surface':q['things'][w['target']]['at']['surface']='wrong'
            else:q['requests'][w['grip']]['params']['supported_contact']['surface']='wrong'
            self.assertTrue(F.ST.problems(F.ST.from_plan(p,q)),fault)
    def test_native_forged_lifecycle_or_support_refused(self):
        s,rig,p,l,w,m,cam=self.controls[1];gid=next(iter(m['supported_grips']))
        for fault in ('missing','actor','event','raised','transition_load','state'):
            q=copy.deepcopy(m)
            if fault=='missing':q['supported_grips']={}
            elif fault=='actor':q['supported_grips'][gid]['actor']='someone_else'
            elif fault=='event':q['things'][w['target']]['events']=[]
            elif fault=='raised':next(o for o in q['objects'] if o['id']==w['target'])['transforms'][0]['p'][1]+=.03
            elif fault=='transition_load':next(c for c in q['contacts'] if c.get('contact_kind')=='grasp_transition')['load']['claim']=10.
            else:q['things'][w['target']]['grip_state'][-1]['holder']=w['actor']
            self.assertTrue(failures(F.support.check(q,base=self.root),'SUP-03'),fault)

if __name__=='__main__':unittest.main(verbosity=2)
