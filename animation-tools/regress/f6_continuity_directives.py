"""Actual unrelated source→layout→native motion→world-state gates, no media."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT)]
from f5_generality import contract
from f6_motion import numeric_skeleton,S,ST
from motion import layout as L
from plan import planner,story,continuity_obligations as CO
from world import continuity_directives as CD,plan_world as PW,actor_state as ACT
from grey3d.motion3_clock import MotionClock
CASES=[
 dict(text='A guard waits. A clerk nods. The clerk nods. The clerk waits.',actors={'guard':('tall',-1,0,0),'clerk':('small',1,1,0)},props={}),
 dict(text='A cook waits by a cup. A clerk nods. The cook looks at the clerk. The cook waits.',actors={'cook':('small',-1,0,75),'clerk':('tall',1,1,240)},props={'cup':(3,2,[.1,.2,.1])})]
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();paths={k:numeric_skeleton(Path(cls.tmp.name),k) for k in ('tall','small')};cls.controls=[]
        for case in CASES:
            p=planner.make(story.text_source(case['text']),delivery_rates=(24,48,60));pb,ct,ss=contract(p,case,paths);s=ST.from_plan(p,L.generate(pb,ct,ss)['layout']);m,c,why=S.solve_bundle(s,paths,width=160,height=120)
            assert m is not None,why
            ledger=CO.derive(p);end=m['samples_n']-1;B=[PW.canon(x) for x in (p,s,m,ledger)]
            u=dict(format=CD.FORMAT,plan_sha256=CD.digest(B[0]),stage_sha256=CD.digest(B[1]),ledger_sha256=CD.digest(B[3]),actors={},props={},air=None)
            for who,(_,x,z,yaw) in case['actors'].items():
                # Independently authored metric points ahead of each actor,
                # not an assertion of camera focus or fabricated source gaze.
                import math
                point=[x+5*math.sin(math.radians(yaw)),1.45,z+5*math.cos(math.radians(yaw))]
                u['actors'][who]=[dict(i=[0,end],condition='healthy',breathing=True,source='independent synthetic actor-state authoring',fallback_attention=dict(kind='point',point_m=point),
                    idle_intent='stands quietly, remaining in current world location',still_reason='independently authored quiet standing interval, measured physiology required')]
            for a in case['props']:u['props'][a]=dict(source='independently authored finite metric prop fixture',max_speed_mps=2.,attachments=[])
            cls.controls.append((p,s,m,c,ledger,B,u))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def go(self,B,u):
        raw=PW.canon(u);pin={k:CD.digest(v) for k,v in zip(('plan','stage','motion','ledger','author'),[*B,raw])}
        return CD.compile(*B,raw,pin,diagnostic=True),pin
    def test_actual_native_actor_state_no_cut_reset(self):
        for p,s,m,c,ledger,B,u in self.controls:
            out,pins=self.go(B,u);w=out['world'];self.assertIsNotNone(w['actor_state_plan'],w['unresolved']);self.assertFalse(out['production_eligible']);self.assertEqual(out['holds'],[])
            actual=w['tracks']['actor'];findings=w['tracks']['actor_findings']
            self.assertTrue(findings)
            # Existing actual state checker runs on the exact native motion.
            self.assertEqual(findings,ACT.check(m,w['actor_state_plan'],actual))
            self.assertFalse(any(r['verdict']=='FAIL' for r in findings),[r for r in findings if r['verdict']=='FAIL'])
            expected={r['id'] for r in p['characters']};self.assertEqual({r['id'] for r in w['actor_state_plan']['cast']},expected)
            self.assertEqual(w['actor_state_plan']['cuts'],[q['i'][0] for q in s['shots']])
            for who in expected:
                for row in out['directives']['actors'][who]:self.assertTrue(row['breathing'])
                for row in out['actor_provenance'][who]:self.assertIn(row['intent_authority'],('SOURCE_ACTION','INDEPENDENT_AUTHOR_NOT_SOURCE','DESIGNED_ACTION_REVIEW'))
            for sh in p['shots']:
                off=expected-{sh['focus'],*sh['extra']}
                for a in off:self.assertTrue(any(q['present'] and not q['in_shot_intent'] for q in ledger['actors'][a]))
            self.assertTrue(CD.verify(*B,PW.canon(u),pins,PW.canon(out),diagnostic=True))
    def test_source_native_serialized_transition_roster_across_cuts(self):
        from motion import source_transition as T
        for p,s,m,c,l,B,u in self.controls:
            q=T.scope(p,s,m);end=m['samples_n']-1
            self.assertEqual(q['native_terminal_i'],end);self.assertFalse(q['physical_motion_verified'])
            self.assertGreaterEqual(len(s['shots']),2)
            for who,actor in q['actors'].items():
                self.assertEqual(actor['intervals'][0]['i'][0],0);self.assertEqual(actor['intervals'][-1]['i'][1],end)
                self.assertEqual(actor['terminal']['i'],end)
                self.assertTrue(all(x['i'][1]==y['i'][0] for x,y in zip(actor['intervals'],actor['intervals'][1:])))
                self.assertEqual({r['i'][0] for r in actor['intervals'] if r['camera_cut']},{r['i'][0] for r in s['shots']})
                self.assertEqual({r['id'] for r in s['requests'] if r['actor']==who},set(actor['serialized_request_roster']))
            out,_=self.go(B,u);self.assertEqual(out['source_transition_scope'],q)
            # Existing continuity actor/geometry checks did not expose a
            # changed serialized state: independently recompute exact source
            # request/window, without altering even one joint or contact.
            who=next(a['actor'] for a in p['actions'] if a['verb']=='nod');index=next(i for i,r in enumerate(m['state'][who]) if r.get('action')=='nod')
            for fault in ('missing','duplicate','wrong-action','cut-reset','foreign-request','extra-idle'):
                bad=copy.deepcopy(m);r=bad['state'][who][index]
                if fault=='missing':bad['state'][who].pop(index)
                elif fault=='duplicate':bad['state'][who].append(copy.deepcopy(r))
                elif fault=='wrong-action':r['action']='idle'
                elif fault=='cut-reset':r['i'][0]+=1
                elif fault=='foreign-request':r['request']='foreign'
                else:bad['state'][who].append(dict(i=[0,0],request=None,action='idle',attention=None))
                self.assertEqual(bad['samples'],m['samples'])
                with self.assertRaises(ValueError):self.go([B[0],B[1],PW.canon(bad),B[3]],u)
    def test_registered_exact_world_input_replay(self):
        from studio.manifest import Manifest
        import keys
        _,_,_,_,_,B,u=self.controls[0]
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t).resolve();base=folder/'project';base.mkdir();trust,_=keys.make(folder/'keys',{'owner':'owner'})
            m=Manifest(base/'manifest.json',project='world-continuity',trust=trust)
            roles=dict(plan='plan',stage='stage',motion='motion',ledger='ledger',author='author',diagnostic=True)
            for i,kind,b,parents in [('plan','plan-2',B[0],[]),('stage','stage',B[1],['plan']),('motion','motion',B[2],['stage']),('ledger','source-continuity',B[3],['plan']),('author','continuity-authoring',PW.canon(u),['plan','stage','ledger'])]:
                q=base/(i+'.json');q.write_bytes(b);m.register(i,kind,q.name,parents=parents,draft=True)
            d=CD.prepare_registered(m,ROOT,{},**roles)
            self.assertEqual(d['registered']['ledger']['sha256'],CD.digest(B[3]))
            self.assertTrue(CD.verify_registered(m,ROOT,{},PW.canon(d),**roles))
            q=base/'ledger.json';q.write_bytes(B[3]+b' ');m.register('ledger','source-continuity',q.name,parents=['plan'],draft=True)
            with self.assertRaises(ValueError):CD.prepare_registered(m,ROOT,{},**roles)
    def test_missing_attention_and_idle_authoring_not_filled(self):
        _,_,_,_,_,B,u=self.controls[0]
        bad=copy.deepcopy(u);bad['actors']['guard'][0].pop('fallback_attention')
        out,_=self.go(B,bad);self.assertTrue(any('spatial attention' in r['why'] for r in out['holds']));self.assertIsNone(out['world']['actor_state_plan'])
        bad=copy.deepcopy(u);bad['actors']['clerk'][0].pop('idle_intent')
        out,_=self.go(B,bad);self.assertTrue(any('idle intent' in r['why'] for r in out['holds']))
        bad=copy.deepcopy(u);bad['actors']['guard'][0]['breathing']=False
        out,_=self.go(B,bad);self.assertTrue(any('conscious actor' in r['why'] for r in out['holds']))
        bad=copy.deepcopy(u);bad['actors']['guard'][0]['condition']='unconscious'
        with self.assertRaisesRegex(CD.Refused,'consciousness'):self.go(B,bad)
    def test_wrong_source_ledger_and_frozen_body(self):
        p,s,m,c,l,B,u=self.controls[0]
        fake=copy.deepcopy(l);fake['actors']['guard'][-1]['present']=False
        q=[*B[:3],PW.canon(fake)];v=copy.deepcopy(u);v['ledger_sha256']=CD.digest(q[-1])
        with self.assertRaises(ValueError):self.go(q,v)
        # Suppress the actual native breathing proxy with exact in-memory
        # data mutation only; author metadata must not certify it.
        m=copy.deepcopy(m);a='guard'
        initial=copy.deepcopy(m['samples'][0]['actors'][a])
        for row in m['samples']:row['actors'][a]=copy.deepcopy(initial)
        q=[B[0],B[1],PW.canon(m),B[3]]
        out,_=self.go(q,u)
        self.assertTrue(any(r['rule']=='ACT-02' and r['entity']==a and r['verdict']=='FAIL' for r in out['world']['tracks']['actor_findings']),out['world']['tracks'].get('actor_findings'))
if __name__=='__main__':unittest.main(verbosity=2)
