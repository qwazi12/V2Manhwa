"""Two unrelated supported original story/prop role rosters. Numeric
fixture geometry only, no image/model/media or owner approval."""
import sys,copy,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import run
from plan import planner,story
from regress import f_environment_art_jobs as Numeric
from world import environment_art_jobs as J
class T(unittest.TestCase):
    def source(self,k):
        text='A nurse waits in a room beside a desk.' if k==0 else 'A clerk waits in a station with a crate.'
        p=planner.make(story.text_source(text,'typed story'),delivery_rates=(24,48,60))
        self.assertFalse(p['unresolved']);self.assertEqual(len(p['props']),1);self.assertEqual(len(p['places']),1)
        prop=p['props'][0]['id'];self.assertIn(prop,('desk','crate'))
        t=Numeric.Tests();t.setUp();f=t.f;f.m['things']={prop:dict(geometry='closed-convex')}
        f.m['objects'][2]['id']=prop;f.m['surfaces'][2]['object']=prop;f.l['objects'][2]['id']=prop
        t.stage['things'][0]['id']=prop;t.tracks['props'][0]['id']=prop
        if k==0:
            x=f.m['objects'][2];x['static']=True;x['transforms']=x['transforms'][:1]
        else:t.stage['things'][0]['material']='metal';t.stage['things'][0]['shape']={'width_m':.9}
        t.proof=t.complete_proof(compressed=True)
        return t,prop
    def test_two_source_props_exact_art_scope(self):
        for k in (0,1):
            t,prop=self.source(k);w=t.work();p=[x for x in w['jobs'] if x['scope']['role']=='prop']
            self.assertTrue(p);self.assertTrue(all(j['scope']['identity']==prop and j['scope']['prop']['id']==prop for j in p))
            self.assertEqual(w['prop_role_roster'],[dict(id=prop,location='square',uses=22,disposition='SEPARATE_PROP_ART_WORK_REQUIRED')])
            self.assertFalse(any(f['object']==prop for j in w['jobs'] if j['scope']['role']=='background' for f in j['scope']['surfaces']))
    def test_actual_reclassification_omission_refused(self):
        for k in (0,1):
            t,prop=self.source(k);t.f.l['objects'][2]['role']='set-static' if k==0 else 'set-dynamic';t.proof=t.complete_proof(compressed=True)
            with self.assertRaisesRegex(ValueError,'reclassified into background'):t.work()
    def test_stage_or_motion_or_tracking_prop_missing(self):
        for k in (0,1):
            for which in ('motion','stage','tracks','extra','missing-native'):
                t,prop=self.source(k)
                if which=='motion':t.f.m['things']={}
                elif which=='stage':t.stage['things']=[]
                elif which=='tracks':t.tracks['props']=[]
                elif which=='extra':
                    t.stage['things'].append({'id':'foreign'});t.tracks['props'].append({'id':'foreign'})
                else:
                    t.f.m.pop('things')
                    with self.assertRaisesRegex(ValueError,'missing canonical motion'):J.prop_role_roster(t.f.m,t.f.l,t.stage,t.tracks,require_native=True)
                    continue
                with self.assertRaises(ValueError,msg=which):t.work()
    def test_omitting_optional_selected_prop_scope_cannot_hide_source_props(self):
        t,prop=self.source(0);t.f.l['objects'][2]['role']='set-static';t.proof=t.complete_proof(compressed=True)
        with self.assertRaisesRegex(ValueError,'stage and ownership'):J.recipe(t.f.m,t.f.c,t.f.p,t.f.l,t.proof,{})
        with self.assertRaisesRegex(ValueError,'ownership tracks absent'):J.prop_role_roster(t.f.m,t.f.l,t.stage,None,require_native=True)
    def test_no_prop_scene_background_and_unknown_object(self):
        t,_=self.source(1);f=t.f;f.m['things']={};f.m['objects'].pop();f.m['surfaces'].pop();f.l['objects'].pop();f.l['surface_materials'].pop('cartface');t.stage['things']=[];t.tracks['props']=[];t.proof=t.complete_proof(compressed=True);w=t.work()
        self.assertEqual(w['prop_role_roster'],[]);self.assertTrue(all(x['scope']['role']=='background' for x in w['jobs']))
        f.l['objects'][0]['role']='unclassified';t.proof=t.complete_proof(compressed=True)
        with self.assertRaises(ValueError):t.work()
if __name__=='__main__':unittest.main()
