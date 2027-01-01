"""Data-only generic native scene schedule and actual motion/camera replay.
Independent source panel fiction and metric layout fixtures, no media.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from f5_chapter_intent import fixture,envelopes
from plan import chapter_scene_native as CN,chapter_scene_assembly as CS,readings as RD,planner as PP,story,schema as X
from f5_generality import contract,rect
from f6_motion import numeric_skeleton
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name).resolve();self.rigs={n:numeric_skeleton(self.root,n) for n in ('tall','small')}
    def source(self,name,who,verb,locations,props,seconds=None):
        q=fixture(self.root,name,who,verb,locations,props);f,r=envelopes(q,who,verb,locations,props);c=RD.compare(q['text'],f,r,chapter_request=q);R=c['reading'];P=PP.make(story.text_source(q['text'],'typed story'),seconds=seconds,reading=R,delivery_rates=(24,48,60));return P,R,q
    def metric(self,s,walk,which,loc):
        p=s['plan'];who=p['characters'][0]['id'];origin=loc*2.;case=dict(actors={who:(which,origin,0,0)},props={z['id']:(origin+1.,2,[.3,.3,.3]) for z in p['props']});raw,c,ss=contract(p,case,self.rigs)
        if walk:
            sid=p['places'][0]['surfaces'][0]['id'];c['anchors']['goal']=dict(surface=sid,polygon_xz=rect(origin,.25),role='actor destination',source='synthetic independently authored metric region');c['action_constraints']={z['id']:dict(source='synthetic source walk route',goal_anchor='goal') for z in p['actions']}
        return c
    def test_actual_two_multiscene_native_schedules_and_edit_join(self):
        cases=[('oak','Mira','walks',['shop','yard'],['cup','crate'],'tall'),('ash','Niko','waits',['garden','station','garden'],['basket','lamp','bench'],'small')]
        for name,who,verb,places,props,rig in cases:
            P,R,q=self.source(name,who,verb,places,props);z=CN.propose_schedule(P,R,q);self.assertEqual(z['status'],'NEEDS REVIEW',z['unresolved']);self.assertNotEqual(z['new_frames'],z['prior_frames']);self.assertTrue(z['production_blocking']);self.assertEqual(z['source_plan_sha256'],P['plan_sha256'])
            self.assertEqual([s['location'] for s in z['scenes']],[name+':'+p for p in places]);self.assertEqual([a['global_action'] for s in z['scenes'] for a in s['action_map']],[a['id'] for a in P['actions']]);self.assertTrue(all(not s['reading']['review'] and s['reading']['recorded_as']=='fixture' for s in z['scenes']))
            bundles=[];author={}
            for i,s in enumerate(z['scenes']):
                metric=self.metric(s,verb=='walks',rig,i);author[s['scene']]=dict(metric=metric,skeleton_paths={rig:self.rigs[rig]});b=CN.numerical_scene(s,metric,{rig:self.rigs[rig]});bundles.append(b)
            j=CN.join_numerical(z,bundles,author);self.assertTrue(j['production_blocking']);self.assertEqual(j['global_frames'],z['new_frames']);self.assertTrue(all(e['diegetic_elapsed'] is None and e['transport'] is None for e in j['edits']))
            self.assertEqual([r['native_range'][0] for r in j['scenes']],[10*s['new_global_frames'][0] for s in z['scenes']]);self.assertEqual(j['exports'],{str(r):z['new_frames']*r//24 for r in (24,48,60)})
            with self.assertRaises(CN.Refused):CN.join_numerical(z,bundles[::-1],author)
    def test_actual_single_canonical_scene_and_edit_join(self):
        for name,who,verb,places,props,rig in [('larch','Mira','walks',['shop'],['cup'],'tall'),('beech','Niko','waits',['garden'],['basket'],'small')]:
            P,R,q=self.source(name,who,verb,places,props)
            a=CS.compile(P,q);self.assertEqual(len(a['scenes']),1);self.assertEqual(a['edits'],[])
            z=CN.propose_schedule(P,R,q);self.assertEqual(z['status'],'NEEDS REVIEW',z['unresolved']);self.assertEqual(len(z['scenes']),1);self.assertEqual(z['edits'],[])
            s=z['scenes'][0];self.assertEqual(s['panels'],a['scenes'][0]['panel_ids']);self.assertEqual([x['global_action'] for x in s['action_map']],[x['id'] for x in P['actions']])
            metric=self.metric(s,verb=='walks',rig,0);author={s['scene']:dict(metric=metric,skeleton_paths={rig:self.rigs[rig]})};b=CN.numerical_scene(s,metric,{rig:self.rigs[rig]})
            j=CN.join_numerical(z,[b],author);self.assertTrue(j['production_blocking']);self.assertEqual(j['global_frames'],z['new_frames']);self.assertEqual(j['edits'],[])
            self.assertEqual(j['exports'],{str(r):z['new_frames']*r//24 for r in (24,48,60)})
            with self.assertRaises(CN.Refused):CN.join_numerical(z,[],author)
    def test_frozen_short_scene_refuses_native_walk_and_fixed_duration_never_replanned(self):
        P,R,q=self.source('fir','Mira','walks',['shop','yard'],['cup','crate']);a=CS.compile(P,q);d=CN.compile(P,R,q,a);self.assertEqual(d['status'],'NEEDS REVIEW',d['unresolved'])
        s=d['scenes'][0];metric=self.metric(s,True,'tall',0)
        with self.assertRaisesRegex(CN.Refused,'too short for two steps'):CN.numerical_scene(s,metric,{'tall':self.rigs['tall']})
        P2,R2,q2=self.source('cedar','Niko','walks',['hall','garden'],['box','pail'],seconds=5)
        with self.assertRaisesRegex(CN.Refused,'natural draft'):CN.propose_schedule(P2,R2,q2)
    def test_ambiguous_local_identity_or_manipulated_source_never_moves(self):
        P,R,q=self.source('willow','Rina','walks',['hall','garden'],['cup','crate']);A=CS.compile(P,q);bad=copy.deepcopy(R);bad['events'][1]['actor']='foreign'
        with self.assertRaises(CN.Refused):CN.propose_schedule(P,bad,q)
        bad=copy.deepcopy(A);bad['scenes'][1]['source_units'].pop()
        with self.assertRaises((CN.Refused,CS.Refused)):CN.compile(P,R,q,bad)
if __name__=='__main__':unittest.main(verbosity=2)
