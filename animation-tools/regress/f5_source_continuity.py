"""Persistent background/source continuity over ordinary non-action scenes."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from plan import planner,story,schema as X,continuity_obligations as C
CASES=[
'A cook waits by a cup. A guard enters. The cook looks at the guard. The guard leaves. The cook waits.',
'In a room, a clerk waits by a table. A guard nods. The clerk smiles. The guard looks at the clerk. The clerk waits.']
def plan(s):return planner.make(story.text_source(s),delivery_rates=(24,48,60))
class Tests(unittest.TestCase):
    def test_actor_lifecycle_and_departed_attention(self):
        p=plan(CASES[0]);d=C.derive(p);self.assertFalse(d['world_verified']);self.assertFalse(d['production_eligible'])
        g=d['actors']['guard'];self.assertFalse(g[0]['present']);self.assertTrue(any(r['present'] for r in g));self.assertFalse(g[-1]['present'])
        end=d['actors']['cook'][-1];self.assertTrue(end['present']);self.assertEqual(end['state']['attention'],'guard')
        self.assertEqual(end['attention_authority'],'DEPARTED_TARGET_REQUIRES_RETARGET_OR_LAST_KNOWN_LOCATION')
        self.assertTrue(any('target left scene' in x for x in end['obligations']))
        self.assertEqual(set(d['props']),{'cup'})
        self.assertTrue(all(r['state']['held_by'] is None and r['holders']==[] for r in d['props']['cup']))
        self.assertTrue(all(r['identity']==p['props'][0]['prov'] for r in d['props']['cup']))
        self.assertTrue(C.verify(p,C.canon(d)))
    def test_offcamera_actor_still_has_individual_activity_and_prop_state(self):
        p=plan(CASES[1]);d=C.derive(p);g=d['actors']['guard']
        self.assertTrue(all(r['present'] for r in g))
        self.assertTrue(any(not r['in_shot_intent'] and r['activity'] for r in g))
        self.assertTrue(any(not r['in_shot_intent'] and any('outside planned shot' in x for x in r['obligations']) for r in g))
        self.assertTrue(any(r['behavior']=='UNSPECIFIED_LIVING_IDLE' and r['state']['attention']=='clerk' for r in g))
        for rows in [*d['actors'].values(),*d['props'].values()]:
            self.assertEqual(rows[0]['f'][0],0);self.assertEqual(rows[-1]['f'][1],d['frames'])
            self.assertTrue(all(a['f'][1]==b['f'][0] for a,b in zip(rows,rows[1:])))
        # Previous hold logic incorrectly copied a past wait through a
        # later action and inferred another actor's camera focus as gaze.
        self.assertFalse(any('attention is on' in h['reason'] for h in p['holds']))
        V=X.View(p)
        for h in p['holds']:
            if h['prov']['kind']=='source':self.assertTrue(any(a['verb']=='wait' and a['actor']==h['who'] and a['prov']==h['prov'] and V.T[a['id']]['f'][0]<=h['f'][0] and V.T[a['id']]['f'][1]>=h['f'][1] for a in p['actions']))
    def test_native_offcamera_actor_kept_but_not_living_motion_approved(self):
        text='A guard waits. A clerk nods. The clerk nods. The clerk waits.'
        p=plan(text);d=C.derive(p)
        from f5_generality import contract
        from f6_motion import numeric_skeleton,S,ST
        from motion import layout as L
        from grey3d.motion3_clock import MotionClock
        with tempfile.TemporaryDirectory() as temp:
            paths={k:numeric_skeleton(Path(temp),k) for k in ('tall','small')}
            case=dict(text=text,actors={'guard':('tall',-1,0,75),'clerk':('small',1,1,240)},props={})
            pb,ct,ss=contract(p,case,paths);stage=ST.from_plan(p,L.generate(pb,ct,ss)['layout']);mo,ca,why=S.solve_bundle(stage,paths,width=160,height=120)
            self.assertIsNotNone(mo,why);self.assertIsNotNone(ca,why)
            c=MotionClock.from_motion(mo)
            off=[r for r in d['actors']['guard'] if r['present'] and not r['in_shot_intent']]
            self.assertTrue(off)
            for r in off:
                self.assertTrue(any('outside planned shot' in o for o in r['obligations']))
                self.assertTrue(any('individual breathing' in o for o in r['obligations']))
                lo,hi=[int(i*c.hz/24) for i in r['f']]
                self.assertTrue(all('guard' in q['actors'] for q in mo['samples'][lo:hi]))
            # Independent camera gate checks actual persistent anchors even
            # when the actor is not in the framed subject roster.
            from gates import motion_camera as GC
            from motion import camera as CAM
            rows=GC.check(ca,stage,mo,p,base=Path(temp))
            axes=[r for r in rows if r['rule']=='MCAM-08']
            self.assertTrue(len(axes)>=2 and all(r['verdict']=='PASS' for r in axes),axes)
            # Independent sample-level camera faults: same-side names,
            # unknown actor, and an axis actor not alive in this span.
            sid=stage['shots'][-1]['id']
            for how in ('foreign','same','absent','flip'):
                P,U,M,Cam=copy.deepcopy((p,stage,mo,ca))
                q=U['shots'][-1];a=q['axis']
                if how=='foreign':a['left']='foreign'
                elif how=='same':a['left']=a['right']
                elif how=='flip':a['left'],a['right']=a['right'],a['left']
                else:
                    M['presence']['guard']=[dict(i=[0,c.terminal_i],state='absent',reason='planted')]
                P['shots'][-1]['axis'].update(a);X.seal(P);U['source']['plan_sha256']=P['plan_sha256']
                M['parents']['stage']=CAM.sha(U);Cam['parents']=dict(stage_sha256=CAM.sha(U),motion_sha256=CAM.sha(M))
                # For a flip, new solver could choose the opposite side; the
                # independent checker must flag existing camera or pair flip.
                rr=GC.check(Cam,U,M,P,base=Path(temp))
                self.assertTrue(any(r['rule'] in (('MCAM-01','MCAM-08') if how=='same' else ('MCAM-08',)) and r['verdict']=='FAIL' for r in rr),how)
                with self.assertRaises((ValueError,CAM.Refused)):
                    CAM.solve_camera(U,M,width=160,height=120)
            # Numerical presence alone does not certify idle performance.
            self.assertFalse(d['world_verified']);self.assertTrue(d['requires_native_review'])
    def test_missing_identity_absence_and_fake_activity(self):
        p=plan(CASES[1]);d=C.derive(p);wrong=copy.deepcopy(d);wrong['actors']['guard'][-1]['present']=False
        with self.assertRaises(C.Refused):C.verify(p,C.canon(wrong))
        wrong=copy.deepcopy(d);wrong['props'].clear()
        with self.assertRaises(C.Refused):C.verify(p,C.canon(wrong))
        wrong=copy.deepcopy(p);wrong['presence']['guard'][-1]['state']='absent';X.seal(wrong)
        with self.assertRaises(C.Refused):C.derive(wrong)
        wrong=copy.deepcopy(p);h=next(h for h in wrong['holds'] if h['who']=='guard');h['reason']='attention is on table, who has the action';X.seal(wrong)
        self.assertTrue(any(r['rule']=='PLN-16' and r['verdict']=='FAIL' for r in X.check(wrong)))
        wrong=copy.deepcopy(p);h=next(h for h in wrong['holds'] if h['who']=='guard');wait=next(a for a in wrong['actions'] if a['actor']=='clerk' and a['verb']=='wait');h['prov']=copy.deepcopy(wait['prov']);X.seal(wrong)
        self.assertTrue(any(r['rule']=='PLN-16' and r['verdict']=='FAIL' for r in X.check(wrong)))
        wrong=copy.deepcopy(d);wrong['actors']['guard'][-1]['activity']=[{'role':'told','verb':'walk'}]
        with self.assertRaises(C.Refused):C.verify(p,C.canon(wrong))
if __name__=='__main__':unittest.main(verbosity=2)
