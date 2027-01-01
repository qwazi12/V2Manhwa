"""Ordinary production registry and stage/role declarations, inert data fixtures only."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from narration import reviewed_coordinator as C,source_review as SR
from studio import production_contract as PC
import run as RUN,policy as PL,gateset as GS
import narration_source_review as NS
class Tests(unittest.TestCase):
    def test_declarations(self):
        from studio import department_graph as DG
        for mode,(kind,path) in C.MODES.items():
            worker,department,makes=DG.declaration(mode,'stage',{'output_id':'out'})
            stage=dict(id='stage',department=department,run=['{py}',worker,mode],inputs=['x'],makes=makes)
            self.assertEqual(RUN.coordinator_mode(stage),mode)
            self.assertFalse(RUN.media_stage(stage))
            with self.assertRaises(ValueError):RUN.coordinator_mode({**stage,'diagnostic':True})
            with self.assertRaises(ValueError):RUN.coordinator_mode({**stage,'makes':[dict(id='x',kind=kind,path='wrong.json')]})
        roles=PC.requirements('typed-text','spoken',['clerk'],[24,48,60])
        self.assertIn('reviewed-narration-timing',roles['plan'].direct)
        self.assertIn('original-plan',roles['reviewed-narration-timing'].direct)
        self.assertEqual(dict(roles['narration-audio'].kinds),{'narration-source-audio':1})
        self.assertNotIn('reviewed-narration-timing',PC.requirements('typed-text','wordless',['clerk'],[24]).keys())
        self.assertEqual(PL.POLICY['human'][SR.GATE],'reviewer')
        self.assertEqual(PL.POLICY['gates'][SR.KIND]['reviewed-timing'],SR.RULES)
    def test_live_data(self):
        f=NS.Tests('test_signed_control');f.setUp();self.addCleanup(f.doCleanups)
        m=f.m;ids=list(SR.T.ROLES)
        self.assertEqual(C.document(m,'narration-set',ids),SR.W.exact_json(m.file('nset').read_bytes(),'set'))
        with self.assertRaises(ValueError):C.document(m,'narration-set',ids[:4])
        with self.assertRaises(ValueError):C.document(m,'reviewed-narration-timing',[*f.args,*ids])
        f.sign()
        d=C.document(m,'reviewed-narration-timing',[*f.args,*ids])
        q=m.root/'reviewed.json';q.write_bytes(SR.W.canon(d));m.register('timing',SR.KIND,q.name,parents=[*f.args,*ids])
        ctx=GS.Ctx(ROOT,{},q,m=m,id='timing')
        self.assertEqual(GS.run_gates(m,'timing',PL.POLICY,ctx)['reviewed-timing'],'PASS')
        self.assertEqual(C.document(m,'reviewed-narration-plan',['timing','source','reader']),d['plan'])
        with self.assertRaises(ValueError):C.document(m,'reviewed-narration-plan',['timing','source'])
        # Even a signed metadata successor cannot approve an offline source reading or release.
        q2=m.root/'plan.json';q2.write_bytes(SR.W.canon(d['plan']));m.register('plan-out','plan-2',q2.name,parents=['timing','source','reader'])
        result=GS.run_gates(m,'plan-out',PL.POLICY,GS.Ctx(ROOT,{},q2,m=m,id='plan-out'))
        self.assertNotEqual(result['plan'],'PASS')
        self.assertFalse(RUN.coordinator_mode({'run':['{py}','unknown.py','narration-set']}))

    def test_manager_late_signed_review_requires_rewitness(self):
        import tempfile
        from manifest import Manifest
        import manager as MG,dag_scheduler as D
        from keys import make
        with tempfile.TemporaryDirectory() as t:
            home=Path(t);root=home/'project';root.mkdir()
            trust,signers=make(home/'test-signers',{'owner':'owner','reviewer':'reviewer'})
            m=Manifest(root/'manifest.json','reviewfixture',trust=trust)
            (root/'source.txt').write_text('original fixture scene');m.register('source','data','source.txt');m.source('fixture',True,signers['owner'])
            policy=dict(raw=['data'],gates={'review-data':{'review':'review-1'}},human={'review':'reviewer'})
            def job(i,needs,kind):
                s=D.Stage(i,tuple(needs),(D.Output(i+'.out',i+'.json'),),(('cpu',1),),MG.digest(i),1,30.)
                return dict(stage=s.record(),department='planning',inputs=['source'],output_kinds={i+'.out':kind},capabilities=['python'],quote_micro=0)
            p=dict(format=MG.PLAN,project='reviewfixture',policy_sha256=MG.digest(policy),budget=dict(cap_micro=0,wall_ns=100*10**9),quotas=dict(workers=1,cpu=1),departments={'planning':1},workers={'worker':dict(departments=['planning'],capabilities=['python'],slots=1,no_paid=True)},required_stages=['a','b'],release_requested=False,jobs=[job('a',[],'review-data'),job('b',['a'],'data')])
            mgr=MG.Manager(root/'manager.json',m.path,policy,manifest_factory=lambda path,project:Manifest(path,project,trust=trust));mgr.initialize(p)
            snap=mgr.snapshot_for('a');claim=mgr.claim('a','worker',snap,10**9);mgr.begin(claim['claim_id'],'worker','attempt-1',snap,p['jobs'][0]['stage']['definition_sha256'],10**9)
            (root/'a.json').write_text('reviewable original metadata');m.register('a.out','review-data','a.json',parents=['source'])
            ref=MG.fresh_ref(m,'a.out')
            rec=D.Receipt('a',claim['key'],'attempt-1',1,snap,(ref,),True)
            mgr.finish(claim['claim_id'],'worker',receipt=rec,verify_receipt=lambda *_:True)
            z=mgr.status();self.assertEqual(z['jobs']['a']['state'],'REVIEW');self.assertTrue(z['reviewer_decisions'][0]['actionable']);self.assertFalse(z['owner_decisions'])
            m.record('a.out','review','PASS',[dict(rule='human-review',verdict='PASS',observed='disposable test-only signed metadata review')],rule_version='review-1',by=signers['reviewer'])
            z=mgr.status();self.assertEqual(z['jobs']['a']['state'],'REVIEWED_PENDING_REWITNESS');self.assertEqual(z['jobs']['b']['state'],'BLOCKED');self.assertFalse(z['reviewer_decisions'])
            with self.assertRaises(MG.ManagerError):mgr.claim('a','worker',snap,10**9,retry_stale=True)
            (root/'a.json').write_text('changed exact version');m.register('a.out','review-data','a.json',parents=['source'])
            z=mgr.status();self.assertEqual(z['jobs']['a']['state'],'STALE');self.assertEqual(z['jobs']['b']['state'],'BLOCKED')
            self.assertTrue(any(x['scope']['artifact']['version']!=ref.version for x in z['reviewer_decisions']))

if __name__=='__main__':unittest.main(verbosity=2)
