"""Actual source-bound rigid power grip over two unrelated morphology/shape cases.
No media: geometric feasibility only; pressure/capacity remains REVIEW.
"""
import copy,tempfile,unittest
from pathlib import Path
import numpy as np
import f6_motion as F
from f5_prop_handoff import plan,layout
from motion3_clock import MotionClock

STORIES=('In a kitchen, a cook holds a cup in his right hand.','In a workshop, a clerk holds a tool in his left hand.')
SHAPES=(dict(kind='prism',sides=6,radius=.038,height=.16),dict(kind='prism',sides=8,radius=.025,height=.15))

def stage_for(k,shape=None):
    p=plan(STORIES[k]);l=layout(p);who=p['characters'][0]['id'];obj=p['props'][0]['id'];morph='tall' if k==0 else 'small'
    l['people'][who]['skeleton']=morph;l['things'][obj]['shape']=copy.deepcopy(SHAPES[k] if shape is None else shape)
    return F.ST.from_plan(p,l),who,obj,morph

def fails(report,rule=None):return [r for r in report if r['verdict']=='FAIL' and (rule is None or r['rule']==rule)]

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name);c.controls=[]
        for k in range(2):
            s,w,obj,morph=stage_for(k);rig=F.numeric_skeleton(c.root,morph)
            m,cam,why=F.S.solve_bundle(s,{morph:rig},width=160,height=120)
            if m is None:raise AssertionError(why)
            c.controls.append((s,w,obj,morph,rig,m,cam))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_two_source_bound_actual_grips_all_native_gates(self):
        for k,(s,w,obj,morph,rig,m,cam) in enumerate(self.controls):
            side='R' if k==0 else 'L';g=next(c for c in m['contacts'] if c['mode']=='grip')
            self.assertEqual(g['a'],dict(actor=w,part=side+'hand',patch=side+'palm'));self.assertEqual(g['b']['object'],obj)
            self.assertEqual(g['i']['hold'],[0,m['samples_n']-1]);self.assertIsNone(g['load']['claim'])
            checks=[v for gate in (F.temporal,F.support,F.grasp) for v in gate.check(m,base=self.root)]
            self.assertFalse(fails(checks),[(v['rule'],v['observed']) for v in fails(checks)])
            self.assertTrue(any(v['rule']=='SUP-03' and v['verdict']=='PASS' and 'measured opposing digit contact' in v['observed'] for v in checks))
            self.assertTrue(any(v['rule']=='SUP-11' and v['verdict']=='NEEDS REVIEW' and 'pressure' in v['observed'] for v in checks))
            self.assertTrue(m['solver']['diagnostic_only'])
            aux=[c for c in m['contacts'] if c['b']['object']==obj and c['mode']=='touch' and c.get('contact_kind')!='edge_brush']
            self.assertGreaterEqual(len({c['a']['patch'] for c in aux}),3)
            obs=F.temporal.Motion(m,self.root);clock=MotionClock.from_motion(m)
            for fps in (24,48,60):
                ticks=list(clock.full_export(fps));self.assertEqual(len(ticks),int(clock.duration*fps));self.assertNotIn(clock.terminal_i,ticks)
            self.assertEqual(cam['parents']['motion_sha256'],F.C.sha(m))
    def test_oversized_square_refused_not_legacy_radial_fallback(self):
        s,w,obj,morph=stage_for(0,dict(kind='box',size=[.1,.1,.1]));rig=F.numeric_skeleton(self.root,morph)
        m,why=F.S.solve(s,{morph:rig});self.assertIsNone(m);self.assertTrue(any('finite rigid power grip infeasible' in r['why'] for r in why),why)
    def test_adjacent_brush_cannot_authorize_load_or_wrong_face(self):
        s,w,obj,morph,rig,m,cam=self.controls[1]
        edge=next(c for c in m['contacts'] if c.get('contact_kind')=='edge_brush')
        for fault in ('load','face','primary','digit'):
            q=copy.deepcopy(m);e=next(c for c in q['contacts'] if c['id']==edge['id'])
            if fault=='load':e['load']['claim']=20
            elif fault=='face':e['b']['surface']=obj+'_top'
            elif fault=='primary':q['contacts']=[c for c in q['contacts'] if not(c['a']==e['a'] and c['b']['object']==obj and c.get('contact_kind')!='edge_brush')]
            else:e['a']['patch']='Rindex_pad'
            self.assertTrue(fails(F.support.check(q,base=self.root),'SUP-03'),fault)
        q=copy.deepcopy(m);q['contacts']=[c for c in q['contacts'] if c['id']!=edge['id']]
        self.assertTrue(fails(F.support.check(q,base=self.root),'SUP-04'))
    def test_actual_body_penetration_and_thumb_claim_loss(self):
        for s,w,obj,morph,rig,m,_ in self.controls:
            q=copy.deepcopy(m);o=next(x for x in q['objects'] if x['id']==obj)
            o['transforms'][0]['p']=q['samples'][0]['actors'][w]['joints']['pelvis']
            # If nonstatic shift every actual material row instead.
            if not o['static']:o['transforms']=[dict(p=r['actors'][w]['joints']['pelvis'],q=t['q']) for r,t in zip(q['samples'],o['transforms'])]
            self.assertTrue(fails(F.support.check(q,base=self.root),'SUP-02'))
            q=copy.deepcopy(m);q['contacts']=[x for x in q['contacts'] if not(x['b']['object']==obj and 'thumb_pad' in x['a']['patch'])]
            findings=F.support.check(q,base=self.root)
            self.assertTrue(any('lack measured opposing digital contacts' in v['observed'] for v in fails(findings,'SUP-03')))
if __name__=='__main__':unittest.main(verbosity=2)
