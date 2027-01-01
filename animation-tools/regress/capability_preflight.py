"""Capability preflight across unrelated original story grammars; data only."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import render
from studio import capability_preflight as C
from plan import story,planner
from motion import stage as ST
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.policy,cls.routes=C.actual_routes()
    def probe(self,text,p=None,s=None,**kw):
        raw=text.encode();p0=C.canonical(p) if p is not None else None;s0=C.canonical(s) if s is not None else None
        return C.probe(raw,C.sha(raw),'typed-text',plan_raw=p0,plan_sha256=C.sha(p0) if p0 else None,stage_raw=s0,stage_sha256=C.sha(s0) if s0 else None,policy=self.policy,routes=self.routes,**kw)
    def plan(self,text):return planner.make(story.text_source(text),delivery_rates=(24,48,60))
    def has(self,r,feature,status=None):self.assertTrue(any(x['feature']==feature and (status is None or x['status']==status) for x in r['demands']),[x['feature'] for x in r['demands']])
    def test_unrelated_locomotion_and_prop_grammar(self):
        text='A woman walks in a courtyard. She turns and waits.';p=self.plan(text);r=self.probe(text,p)
        self.has(r,'native-action:walk','CONDITIONAL');self.has(r,'native-action:turn','CONDITIONAL');self.has(r,'missing-native-stage','BLOCKED');self.assertFalse(r['production_ready'])
        text='A man carries a cup. He gives the cup to a woman.';p=self.plan(text);r=self.probe(text,p)
        self.has(r,'native-action:carry','CONDITIONAL');self.has(r,'native-action:give','CONDITIONAL');self.has(r,'exact-prop-attachment','CONDITIONAL');self.has(r,'prop-identity','CONDITIONAL');self.assertEqual(len([x for x in r['demands'] if x['feature']=='actor-identity']),2);self.assertFalse(r['production_ready'])
    def test_unknown_novel_source_no_plan_never_invented(self):
        r=self.probe('A woman dances in the water. She teleports through a wall.')
        self.has(r,'unresolved-reading','BLOCKED');self.has(r,'missing-plan','BLOCKED');self.assertFalse(any(x['feature'].startswith('native-action:') for x in r['demands']));self.assertEqual(r['status'],'BLOCKED')
    def test_sitting_proxy_drop_and_rain_are_not_supported(self):
        text='A boy sits on a chair. He drops a ball.';p=self.plan(text);r=self.probe(text,p)
        self.has(r,'unsupported-initial-posture','BLOCKED');self.has(r,'rigid-drop','BLOCKED');self.has(r,'native-action:sit_down','CONDITIONAL');self.has(r,'ordinary-action:BLOCKED_SPECIALIZED_SOURCE_AUTHORITY','BLOCKED')
        text='Rain falls in the courtyard. A guard runs across the courtyard.';r=self.probe(text,self.plan(text))
        self.has(r,'source-effect:precipitation','BLOCKED');self.has(r,'sky-event','BLOCKED');self.assertIn('precipitation',r['routes']);self.assertFalse(r['production_ready'])
    def test_source_and_native_stage_pin_and_target_mutation(self):
        text='A clerk looks at a clock.';p=self.plan(text);s=ST.from_plan(p,{})
        r=self.probe(text,p,s);self.has(r,'stage-contract','BLOCKED');self.assertFalse(any(x['feature']=='foreign-native-stage' for x in r['demands']))
        s=copy.deepcopy(s);s['source']['plan_sha256']='0'*64;s['requests'][0]['target']={'thing':'other'};r=self.probe(text,p,s);self.has(r,'foreign-native-stage','BLOCKED');self.has(r,'native-action-target-mismatch','BLOCKED')
        raw=text.encode();with_bad=C.canonical(p)
        with self.assertRaises(ValueError):C.probe(raw,C.sha(raw),'typed-text',plan_raw=with_bad,plan_sha256='0'*64,policy=self.policy,routes=self.routes)
        r=self.probe('A child looks at a window.',p);self.has(r,'invalid-plan','BLOCKED')
    def test_valid_native_layout_two_unrelated_controls_stays_conditional(self):
        # Real stage adapter on unrelated synthetic metric layouts (no render).
        for text in ('A clerk waits in a room.','A guard walks along a stone corridor.'):
            p=self.plan(text);who=p['characters'][0]['id'];surf=p['places'][0]['surfaces'][0]['id'];L=dict(people={who:dict(skeleton='numeric',at=[0,0],surface=surf,facing=0)},surfaces={surf:dict(object='surface',friction=dict(value=.8,source='synthetic fixture'),local=[[-5,0,-5],[-5,0,5],[5,0,5],[5,0,-5]])},objects=[dict(id='surface',static=True,p=[0,0,0],q=[1,0,0,0])],requests={})
            for a in p['actions']:
                if a['verb']=='walk':L['requests'][a['id']]=dict(target={'distance':.4})
            s=ST.from_plan(p,L);r=self.probe(text,p,s);self.assertFalse(any(x['feature']=='foreign-native-stage' for x in r['demands']));self.assertFalse(any(x['feature']=='native-action-missing-or-substituted' for x in r['demands']));self.assertFalse(r['production_ready'])
    def test_dropped_source_action_reseal_still_blocked(self):
        text='A woman walks in a courtyard. She turns and waits.';p=self.plan(text);p=copy.deepcopy(p);p['actions']=[a for a in p['actions'] if a['verb']!='turn'];Pseal=__import__('plan.schema',fromlist=['seal']);Pseal.seal(p)
        r=self.probe(text,p);self.assertEqual(r['status'],'BLOCKED');self.has(r,'native-action:turn','CONDITIONAL');self.assertTrue(any(x['feature'] in ('invalid-plan','missing-source-action','plan-gates') for x in r['demands']))
    def test_actual_routes_current_source_hashes_no_enrollment(self):
        r=self.probe('A woman waits in a room.',self.plan('A woman waits in a room.'));self.assertTrue(any(x['state']=='CONNECTED_CONDITIONAL' and x['checker_files'] for rows in r['routes'].values() for x in rows));self.assertTrue(any(x['state'] in ('UNBUILT','MISSING_ROUTE') for rows in r['routes'].values() for x in rows));self.assertFalse(r['provider_invoked']);self.assertFalse(r['media_generated']);self.assertEqual({x['source_verb'] for x in r['handlers']},set(C.P.ACTIONS))
    def test_actual_ordinary_request_envelope_exact_phases_and_faults(self):
        from motion import approved_native as AN
        for text in ('A clerk waits in a room.','A guard walks along a stone corridor.'):
            p=self.plan(text);who=p['characters'][0]['id'];surf=p['places'][0]['surfaces'][0]['id']
            L=dict(people={who:dict(skeleton='numeric',at=[0,0],surface=surf,facing=0)},surfaces={surf:dict(object='surface',friction=dict(value=.8,source='synthetic fixture'),local=[[-5,0,-5],[-5,0,5],[5,0,5],[5,0,-5]])},objects=[dict(id='surface',static=True,p=[0,0,0],q=[1,0,0,0])],requests={})
            for a in p['actions']:
                i,j=[x*10 for x in p['timing']['actions'][a['id']]['f']]
                if a['verb']=='walk':
                    ta=round(min(1.,.35*(j-i)/240)*240)
                    L['requests'][a['id']]=dict(target={'distance':.4},part='L',motion_phases=dict(start=[i,i+ta],cycle=[i+ta,j-ta],settle=[j-ta,j]))
                else:L['requests'][a['id']]=dict(motion_phases=dict(breathe=[i,j]))
            s=AN.stage_scope(p,dict(layout=L));r=self.probe(text,p,s);E=r['ordinary_action_envelope'];self.assertFalse(E['ordinary_stage_verified']);self.assertFalse(E['production_ready'])
            a=p['actions'][0];q=next(x for x in E['actions'] if x['action']==a['id']);self.assertEqual(q['ordinary_status'],'CONDITIONAL_EXACT_REQUEST',q);self.assertEqual(q['actual_request'],s['requests'][0]);self.assertEqual(q['native_ticks'],s['requests'][0]['i'])
            for fault in ('phase','source-phase','actor','interval','duplicate','target-alias'):
                bad=copy.deepcopy(s);z=bad['requests'][0]
                if fault=='phase':next(iter(z['phases'].values()))[1]-=1
                elif fault=='source-phase':z['source_phases']={'foreign':[1,2]}
                elif fault=='actor':z['actor']='foreign'
                elif fault=='interval':z['i'][1]-=1
                elif fault=='duplicate':bad['requests'].append(copy.deepcopy(z))
                else:z['verb']='turn'
                got=self.probe(text,p,bad)['ordinary_action_envelope'];q=next(x for x in got['actions'] if x['action']==a['id']);self.assertNotEqual(q['ordinary_status'],'CONDITIONAL_EXACT_REQUEST',(fault,q))
    def test_diagnostic_handler_not_ordinary_source_capability(self):
        for text,verb in (('A woman walks in a courtyard. She turns and waits.','turn'),('A man carries a cup. He gives the cup to a woman.','give')):
            p=self.plan(text);r=self.probe(text,p);q=next(x for x in r['ordinary_action_envelope']['actions'] if (x.get('planned') or {}).get('verb')==verb)
            self.assertTrue(q['diagnostic_callable']);self.assertEqual(q['ordinary_status'],'BLOCKED_SPECIALIZED_SOURCE_AUTHORITY');self.assertFalse(r['production_ready'])
if __name__=='__main__':unittest.main(verbosity=2)
