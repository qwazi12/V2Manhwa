"""Ordinary manager metadata claims over two actual unrelated native solves.
Inert supplied-source metadata + disposable test signers, never media or spend.
Fixture policy isolates upstream unrelated native/visual approvals; actual
sound gates run, and actual production policy never claims the fixture.
"""
import sys,unittest,tempfile,importlib.util,copy
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import manager as MG,dag_scheduler as D,policy as PL
from finish import sound_review_handoff as H,sound_procurement as P,reviewed_sound as RS,local_sfx_mix as L,sound_assets as A
from gateset import Ctx
from manifest import Manifest
from motion import worker as W

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('reviewed_fixture',R/'regress/reviewed_sound.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);cls.fixture=mod.Tests;cls.fixture.setUpClass()
    @classmethod
    def tearDownClass(cls):cls.fixture.tearDownClass()
    def project(self,h,k):
        m,ids,put,people,assets=self.fixture().project(h,k,with_request=False,project_name='sound-queue-native-fixture');native=list(ids);put('inventory','data',dict(format=P.INVENTORY,assets=assets));m.source('exact original inert local inventory fixture',True,people['owner']);return m,native,put,people,assets
    def manager(self,m,native,root,policy,name):
        # Actual manager adapter from exact explicit selected inputs. The
        # pre-existing registered native fixtures are declared supplied
        # *test* snapshots, not production source stages or approvals.
        input_stage=dict(id='registered-fixture',files=['fixture-metadata-only']);p=dict(name=m.project,stages=[input_stage,
          dict(id='procure',department='sound',needs=['registered-fixture'],inputs=[*native,'inventory'],run=['{py}','finish/sound_coordinator.py','sound-procurement'],makes=[dict(id='procure.out',kind=P.KIND,path='sound-procurement.json')],diagnostic=True,retries=0),
          dict(id='binding',department='sound',needs=['registered-fixture'],inputs=native,run=['{py}',RS.COMMAND,'build'],makes=[dict(id='binding.out',kind=RS.KIND,path=RS.OUTPUT)],retries=0),
          dict(id='mix',department='sound',needs=['binding'],inputs=['binding.out'],run=['{py}',L.COMMAND,'plan'],makes=[dict(id='mix.out',kind=L.KIND,path=L.OUTPUT)],retries=0)])
        req={k:dict(department='sound',capabilities=['metadata'],resources={'cpu':1},quote_micro=0) for k in ('procure','binding','mix')}
        plan=MG.plan_from_validated_project(p,policy,source_ids={'registered-fixture':[*native,'inventory']},code_ids={k:[] for k in req},requirements=req,workers={'worker':dict(departments=['sound'],capabilities=['metadata'],slots=1,no_paid=True)},departments={'sound':1},quotas={'workers':1,'cpu':1},budget={'cap_micro':0,'wall_ns':600*10**9},required_stages=['binding','mix'])
        self.assertEqual(next(x['selected_inputs'] for x in plan['jobs'] if x['stage']['id']=='binding'),native)
        manager=MG.Manager(m.root/(name+'.json'),m.path,policy,manifest_factory=lambda path,project:Manifest(path,project,trust=m.trust));manager.initialize(plan);return manager
    def status(self,manager,stage):
        d=manager.status();return d['jobs'][stage],next(z for z in d['sound_decisions'] if z['stage']==stage)
    def finish(self,manager,m,claim,kind,doc,parents,gate,rv):
        sid=claim['stage'];snap=D.Snapshot(tuple(D.Ref.from_dict(r) for r in claim['snapshot']['refs']),claim['snapshot']['policy_key']);definition=manager.load()[1]['jobs'][sid][0].definition_sha256;manager.begin(claim['claim_id'],claim['worker'],'actual-metadata-fixture',snap,definition,60*10**9);i=claim['target_ids'][0];p=m.root/(sid+'.json');p.write_bytes(W.canon(doc));m.register(i,kind,p.name,parents=parents,guard_parents=['inventory'] if kind==RS.KIND else []);c=Ctx(R,{},p,m=m,id=i);rows=gate(c);self.assertTrue(all(x['verdict']=='PASS' for x in rows),rows);m.record(i,'reviewed-binding' if kind==RS.KIND else 'mix-intent','PASS',rows,rule_version=rv)
        snap=D.Snapshot(tuple(D.Ref.from_dict(r) for r in claim['snapshot']['refs']),claim['snapshot']['policy_key']);receipt=D.Receipt(sid,claim['key'],'actual-metadata-fixture',1,snap,(MG.fresh_ref(m,i),),False)
        def verify(live,s,r):return r==receipt and all(x['verdict']=='PASS' for x in gate(Ctx(R,{},live.file(i),m=live,id=i)))
        manager.finish(claim['claim_id'],claim['worker'],receipt=receipt,verify_receipt=verify)
    def test_two_native_current_late_review_and_stale_claim(self):
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t,patch.object(A,'pcm_header',return_value=meta):
                h=Path(t).resolve();m,native,put,people,assets=self.project(h,k)
                policy=dict(raw=sorted({a['kind'] for a in m.d['artifacts'].values()}|{P.KIND}),gates={RS.KIND:{'reviewed-binding':RS.RULES},L.KIND:{'mix-intent':L.RULES}},human={})
                q=self.manager(m,native,h,policy,'fixture-manager');real=self.manager(m,native,h,PL.POLICY,'production-policy-manager')
                r,z=self.status(q,'binding');self.assertEqual(r['state'],'REVIEW');self.assertFalse(z['ready'])
                if k==0:
                    self.assertEqual({t['gate'] for t in z['tasks']},{'source-rights','source-listening',H.ASSIGN});self.assertFalse(next(t['actionable'] for t in z['tasks'] if t['gate']==H.ASSIGN))
                with self.assertRaises(MG.ManagerError):q.claim('binding','worker',q.snapshot_for('binding'),10**9)
                for asset in assets:
                    for typ,g,rv,who in [('rights','source-rights',A.SOURCE_RIGHTS,'owner'),('listening','source-listening',A.SOURCE_LISTEN,'reviewer')]:m.record(asset['blob']['id'],g,'PASS',[A.source_review_row(m,asset['blob']['id'],asset,typ)],rv,by=people[who])
                r,z=self.status(q,'binding');self.assertEqual({t['gate'] for t in z['tasks']},{H.ASSIGN});self.assertTrue(z['tasks'][0]['actionable'])
                dp=P.build(m,[*native,'inventory']);choices=[dict(cue=r['cue'],asset=next(x['asset'] for x in r['options'] if x['status']=='CURRENT_RIGHTS_LISTENING_CANDIDATE')) for r in dp['rows']];request=P.request(m,[*native,'inventory'],choices);self.assertEqual(set(request['source_ids']),set(native));i,ed,cat,rows,payload=H.source_plan(m,native,request['request']);m.record(i,H.ASSIGN,'PASS',[H.assignment_row(payload)],H.RULES,by=people['owner'])
                r,z=self.status(q,'binding');self.assertEqual({t['gate'] for t in z['tasks']},{H.SEMANTIC});self.assertEqual(z['tasks'][0]['role'],'reviewer')
                decisions=[dict(id=t['id'],scope_sha256=t['scope_sha256'],decision=t['allowed'][0],evidence='Disposable exact native review fixture; no actual sound.') for t in RS.obligations(ed,cat,rows)];line=H.semantic_row(m,native,request['request'],decisions);m.record(i,H.SEMANTIC,'PASS',[line],H.RULES,by=people['owner']);self.assertFalse(self.status(q,'binding')[1]['ready']);m.record(i,H.SEMANTIC,'PASS',[line],H.RULES,by=people['reviewer'])
                r,z=self.status(q,'binding');self.assertTrue(z['ready']);self.assertEqual(r['state'],'READY');self.assertNotEqual(self.status(real,'binding')[0]['state'],'READY')
                claim=q.claim('binding','worker',q.snapshot_for('binding'),30*10**9);self.finish(q,m,claim,RS.KIND,RS.derive(m,native),native,RS.gate,RS.RULES)
                r,z=self.status(q,'mix');self.assertEqual(r['state'],'REVIEW');self.assertEqual({t['gate'] for t in z['tasks']},{H.RIGHTS,H.LISTEN});binding=RS.doc(m,'binding.out')
                for typ,g,who in [('rights',H.RIGHTS,'owner'),('listening',H.LISTEN,'reviewer')]:m.record('binding.out',g,'PASS',[H.local_row(m,'binding.out',binding,typ)],H.RULES,by=people[who])
                r,z=self.status(q,'mix');self.assertEqual(r['state'],'READY');self.assertTrue(z['ready']);c2=q.claim('mix','worker',q.snapshot_for('mix'),30*10**9)
                # Same exact bytes but re-signed assignment invalidates current
                # active/descendant claim and completed binding receipt.
                m.record(i,H.ASSIGN,'PASS',[H.assignment_row(payload)],H.RULES,by=people['owner']);self.assertEqual(self.status(q,'binding')[0]['state'],'STALE');self.assertEqual(self.status(q,'mix')[0]['state'],'RECOVERY_REQUIRED')
                self.assertEqual(q.status()['budget']['reserved_micro'],0);self.assertFalse(q.scheduler_receipts())
    def test_structural_source_hold_even_when_role_signatures_exist(self):
        # Test-only simulated independent source structural failure after valid
        # disposable role signatures; neither is a waiver of the actual gate.
        from studio.sound_review_queue import inspect
        with tempfile.TemporaryDirectory() as t,patch.object(A,'pcm_header',return_value=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')):
            h=Path(t).resolve();m,native,put,people,assets=self.project(h,0)
            for asset in assets:
                for typ,g,rv,who in [('rights','source-rights',A.SOURCE_RIGHTS,'owner'),('listening','source-listening',A.SOURCE_LISTEN,'reviewer')]:m.record(asset['blob']['id'],g,'PASS',[A.source_review_row(m,asset['blob']['id'],asset,typ)],rv,by=people[who])
            row={'output_kinds':{'out':RS.KIND},'selected_inputs':native};proc={'output_kinds':{'out':P.KIND},'selected_inputs':[*native,'inventory']}
            with patch.object(A,'verify_source_reviews',side_effect=ValueError('synthetic structural gate fail')):
                z=inspect(m,row,'binding',[proc])
            self.assertFalse(z['ready']);self.assertTrue(any('structural' in x for x in z['holds']));self.assertFalse(next(t['actionable'] for t in z['tasks'] if t['gate']==H.ASSIGN))
    def test_legacy_selected_scope_is_not_guessed(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();m,native,put,people,assets=self.project(h,1);from studio.sound_review_queue import inspect
            z=inspect(m,{'output_kinds':{'out':RS.KIND},'inputs':native},'legacy');self.assertFalse(z['ready']);self.assertIn('selected input roster absent',z['holds'][0]);self.assertFalse(z['tasks'])
if __name__=='__main__':unittest.main(verbosity=2)
