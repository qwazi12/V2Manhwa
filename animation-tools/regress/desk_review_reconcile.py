"""Actual Desk/Manager metadata reconciliation and explicit dependent handoff.
Uses the existing disposable signed inert-PCM fixture and sealed data receipt;
no audio decoding, rendering, media output, worker or provider execution.
"""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
# The regression filename above collides with the studio module if imported
# by name. Load its exact test file without replacing the actual studio route.
import importlib.util
spec=importlib.util.spec_from_file_location('rewitness_fixture_test',ROOT/'regress/review_rewitness.py')
F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
from studio import production_desk as PD
from studio import review_rewitness as RW
import manager as MG,gateset as GS,dag_scheduler as D,policy as PL,lineage as LN
from manifest import Manifest
from narration import timing_record as NTR
class Tests(unittest.TestCase):
    def test_actual_desk_reconcile_and_named_dependent_claim(self):
        f=F.Tests('test_actual_rewitness_and_restart');f.setUp();self.addCleanup(f.doCleanups);m=f.m;home=m.root
        # Use actual same source/runner graph and immutable already-published
        # fixture metadata. New desk journal has salted stage definitions.
        p=MG.strict(f.project.read_bytes());scope=dict(format=PD.PC.FORMAT,project=m.project,project_sha256=f.pin,source_mode='typed-text',source_sha256=m.d['artifacts']['text']['sha256'],audio_mode='spoken',cast=['clerk'],rates=[24,48,60],bindings={'source':['src-text'],'narration':['narration']},auxiliary=[z['id'] for z in p['stages'] if z['id'] not in ('src-text','narration')])
        sf=(home/'desk-scope.json').resolve();sf.write_bytes(MG.canonical(scope));ss=MG.AC.sha(sf.read_bytes())
        conf=dict(format=PD.FORMAT,project_sha256=f.pin,scope_sha256=ss,budget=dict(cap_micro=0,wall_ns=900*10**9),departments={'sound':1,'planning':1},quotas={'workers':1,'cpu':1},workers={'worker':dict(departments=['sound','planning'],capabilities=['python'],slots=1,no_paid=True)},jobs={})
        for sid in ('narration','dependent'):
            conf['jobs'][sid]=dict(department='sound' if sid=='narration' else 'planning',capabilities=['python'],resources={'cpu':1},quote_micro=0,credits_units=0,estimated_wall_ns=10**9,priority=100,work_mode='CODE_ONLY')
        cf=(home/'desk-config.json').resolve();cf.write_bytes(MG.canonical(conf));cs=MG.AC.sha(cf.read_bytes())
        desk=PD.Desk(f.project,home,sf,ss,cf,cs,journal=home/'desk-manager.json')
        desk.manager.manifest_factory=lambda path,project:Manifest(path,project,trust=m.trust)
        # Register only exact additional declared code roots, if any. No
        # new worker artifacts or stage execution, preserve original nset.
        with m._tx():
            for i,(path,kind,h) in desk.paths.items():
                if i not in m.d['artifacts']:
                    self.assertEqual(kind,'code');m._register(i,kind,str(path),[],None,None,False,'fixture exact code root')
        m.source('disposable exact desk source',True,f.f.signers['owner'])
        # Restored review stage's source audio machine gate (metadata mock
        # from original test fixture remains active); actual current output.
        for i in desk.plan['jobs'][0]['inputs']:
            if m.d['artifacts'][i]['kind']==NTR.AUDIO:
                GS.run_gates(m,i,PL.POLICY,GS.Ctx(ROOT,p,m.file(i),m=m,id=i))
        desk.manager.initialize(desk.plan)
        snap=desk.manager.snapshot_for('narration');cl=desk.manager.claim('narration','worker',snap,60*10**9);desk.manager.begin(cl['claim_id'],'worker','fixture-cached-1',snap,desk.plan['jobs'][0]['stage']['definition_sha256'],60*10**9)
        orig=D.Receipt('narration',cl['key'],'fixture-cached-1',1,snap,(MG.fresh_ref(m,'nset'),),True)
        desk.manager.finish(cl['claim_id'],'worker',receipt=orig,verify_receipt=lambda mm,s,r:LN.proven(mm,'nset',f.stage))
        _,q=desk.manager.load();head=q['head'];old_claims=q['claims'];old_cost=q['costs']
        # Wrong reviewer never appends a REWITNESS. Stale head and unrelated
        # claim also refuse before any journal change.
        f.sign('owner')
        with self.assertRaises(ValueError):desk.reconcile_review('narration',head=head)
        self.assertEqual(desk.manager.load()[1]['head'],head)
        f.sign()
        with self.assertRaises(ValueError):desk.reconcile_review('narration',head='0'*64)
        with self.assertRaises(ValueError):desk.reconcile_review('narration',head=head,claim_stage='narration',worker='worker',lease_ns=3*10**9)
        orig_config=cf.read_bytes();cf.write_bytes(orig_config+b' ')
        with self.assertRaises(ValueError):desk.reconcile_review('narration',head=head)
        cf.write_bytes(orig_config)
        result=desk.reconcile_review('narration',head=head)
        self.assertEqual(result['claim_state'],'NOT_REQUESTED');self.assertIsNone(result['claim'])
        _,q=desk.manager.load();self.assertEqual(q['claims'],old_claims);self.assertEqual(q['costs'],old_cost)
        self.assertEqual(q['ordinals'],{'narration':1});self.assertEqual(q['rewitnesses']['narration']['desk']['scope_sha256'],ss)
        # Process restart loses actual witnesses. No standalone claim.
        RW._LIVE.clear();GS.reset_witness(m)
        with self.assertRaises(ValueError):desk.claim('worker',3*10**9,stage='dependent',head=result['head'])
        actual=desk.reconcile_review('narration',head=result['head'],claim_stage='dependent',worker='worker',lease_ns=120*10**9)
        self.assertEqual(actual['reconciliation']['state'],'CURRENT_REWITNESS');self.assertEqual(actual['claim_state'],'CLAIMED',actual)
        self.assertEqual(actual['claim']['stage'],'dependent');self.assertEqual(actual['claim']['ordinal'],1)
        _,q=desk.manager.load();self.assertEqual(set(q['ordinals']),{'narration','dependent'});self.assertEqual(q['costs'],old_cost)
if __name__=='__main__':unittest.main(verbosity=2)
