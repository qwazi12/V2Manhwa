"""Exercise the real queue over inert in-memory records. No keys or workers."""
from pathlib import Path
import sys
from types import SimpleNamespace as Box
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import typed_story_retake as R

HEAD = 'a'*64


class Tests(unittest.TestCase):
    def setUp(self):
        # Manifest, witness and scheduler I/O are stand-ins, never approvals.
        def record(i):
            return dict(id=i,kind='test-plan',version=1,fp='b'*64,sha256='c'*64,
                        parents=[],guard_parents=[])
        artifacts = {i:record(i) for i in ('plan','guarded','selected','other')}
        artifacts['guarded']['guard_parents'] = [R.RQ.pin(artifacts['plan'])]
        artifacts['selected']['parents'] = [R.RQ.pin(artifacts['plan'])]
        self.e = dict(finding='test-only',rule='test-rule',fault='order',verdict='FAIL')
        self.live = Box(project='inert',trust='stand-in',d=dict(source={},artifacts=artifacts),
                        source_ok=lambda:True,own=lambda *a:[],_all_upstream=lambda i:set(),
                        verdict=lambda *a:dict(verdict='FAIL',evidence=[self.e]))
        self.prior = dict(status='COMPLETE',ordinal=1,stage='plan',claim_id='prior',
                          snapshot={'refs':[]},target_ids=['plan'])
        jobs = {i:(Box(outputs=[Box(id=i,path=i+'.json')],definition_sha256='d'*64,max_attempts=6),
                   dict(inputs=[],department='layout',output_kinds={i:'test-plan'})) for i in artifacts}
        self.q = dict(jobs=jobs,claims={'prior':self.prior},latest=dict(plan='prior'),ordinals=dict(plan=1),
                      head=HEAD,closure={i:[] for i in jobs})
        self.job = dict(state='REPAIR_REQUIRED',stage='plan',department='layout',last_claim='prior',
                        attempts=1,max_attempts=6,eligible_workers=['test'],snapshot_sha256=R.MG.digest({'refs':[]}))
        self.desk = Box(_record=lambda:(self.q,self.live),_retake_code_only=lambda:{'plan'},
                        status=lambda:dict(head=HEAD,queue=[self.job]),retake_status=self.queue,
                        manager=Box(trusted_head=HEAD,issues=lambda *a:[],
                                    stage_snapshot=lambda *a:Box(refs=[],record=lambda:{'refs':[]})),
                        path_problems=lambda *a:[],witness_problems=lambda *a:[])
        self.witness = self.stub(R.RQ.GS,'witness_rows',[self.e])
        for module in {R.MG,R.RQ.MG}:
            self.stub(module,'read_tree',{})

    def stub(self,module,key,value):
        p = patch.object(module,key,return_value=value)
        self.addCleanup(p.stop)
        return p.start()

    def queue(self,*,artifact,stage):
        return R.RQ.build(self.live,self.q,dict(gates={'test-plan':{'order':'v1'}}),
                          job_states={'plan':self.job},code_only={'plan'},
                          only_artifact=artifact,only_stage=stage,
                          rules=[dict(id='test-rule',department='layout')])

    def current(self,task=None,*,execution=False):
        return R._current(self.desk,self.live,HEAD,None if execution else 'plan',
                          'plan' if execution else None,task)

    def test_targeted_current_scope_and_limit(self):
        listing = self.current()
        self.assertFalse(listing['resume_eligible'])
        task, = listing['tasks']
        self.assertEqual(task['affected_stages'],['guarded','plan','selected'])
        self.assertEqual(task['outputs'],['plan'])
        self.assertEqual(task['department'],'layout')
        pin = task['task_id']
        for n in (1,2,3,4):
            self.prior['ordinal'] = self.q['ordinals']['plan'] = self.job['attempts'] = n
            out = self.current(pin)
            self.assertEqual(out['tasks'][0]['retries_remaining'],4-n)
            self.assertIs(out['resume_eligible'],n<4)
            for k in ('execution_authorized','release_authorized','provider_authorized','production_ready'):
                self.assertIs(out[k],False)
        self.prior['ordinal'] = self.q['ordinals']['plan'] = self.job['attempts'] = 1
        self.q['jobs']['plan'][0].max_attempts = self.job['max_attempts'] = 1
        self.assertFalse(self.current(pin)['resume_eligible'])

    def test_foreign_stale_unapproved_or_unwitnessed(self):
        pin = self.current()['tasks'][0]['task_id']
        with self.assertRaises(ValueError):self.current('f'*64)
        with patch.object(self.live,'source_ok',return_value=False):
            with self.assertRaises(ValueError):self.current(pin)
        with patch.object(self.desk.manager,'trusted_head','0'*64):
            with self.assertRaises(ValueError):self.current(pin)
        with patch.object(self.desk,'witness_problems',return_value=['missing']):
            self.assertFalse(self.current(pin)['resume_eligible'])
        with patch.dict(self.job,snapshot_sha256='0'*64):
            self.assertFalse(self.current(pin)['resume_eligible'])
        with patch.dict(self.e,finding='changed'):
            with self.assertRaises(ValueError):self.current(pin)
        busy = dict(stage='guarded',claim_id='busy',status='CLAIMED')
        with patch.dict(self.q['claims'],busy=busy):
            with self.assertRaises(ValueError):self.current(pin)
            self.assertFalse(self.current(self.current()['tasks'][0]['task_id'])['resume_eligible'])
        self.witness.return_value = None
        with self.assertRaises(ValueError):self.current(pin)
        self.assertFalse(self.current(self.current()['tasks'][0]['task_id'])['resume_eligible'])

    def test_failed_worker_without_terminal_evidence(self):
        self.prior.update(status='FAILED',settlement={})
        row, = self.current(execution=True)['tasks']
        self.assertEqual(row['category'],'INDEPENDENT_TERMINAL_REAP_EVIDENCE_REQUIRED')
        self.assertFalse(self.current(row['task_id'],execution=True)['resume_eligible'])

    def test_execution_requires_the_exact_observed_terminal_and_snapshot(self):
        terminal = dict(id='inert-event',version=1,fingerprint='a'*64,sha256='e'*64)
        self.live.d['artifacts']['inert-event'] = dict(kind='report')
        self.prior.update(status='FAILED',settlement=dict(error='test',terminal_evidence=terminal))
        for module in {R.MG,R.RQ.MG}:
            self.stub(module,'fresh_ref',module.D.Ref.from_dict(terminal))
        row, = self.current(execution=True)['tasks']
        self.assertTrue(self.current(row['task_id'],execution=True)['resume_eligible'])
        with patch.dict(self.prior,snapshot={'refs':[{'id':'other'}]}):
            with self.assertRaises(ValueError):self.current(row['task_id'],execution=True)
            changed, = self.current(execution=True)['tasks']
            self.assertFalse(self.current(changed['task_id'],execution=True)['resume_eligible'])
        with patch.dict(terminal,sha256='0'*64):
            with self.assertRaises(ValueError):self.current(row['task_id'],execution=True)

    def test_command_never_starts_a_retake_from_an_unpinned_request(self):
        import contextlib,io,json
        out = io.StringIO()
        args=['advance-story','--entry-spec','missing.json','--entry-sha256',HEAD,
              '--retake-request','not-a-task.json']
        with patch.object(R.T.RUN,'run',side_effect=AssertionError('worker invoked')), \
             patch.object(R.T.L,'pinned',side_effect=AssertionError('premature input read')), \
             contextlib.redirect_stdout(out):
            self.assertEqual(R.T.APP.main(args),3)
        result=json.loads(out.getvalue())
        self.assertIn('Retakes require',result['reason'])
        self.assertFalse(result['production_ready'] or result['release_authorized'])

    def test_reject_ambiguous_or_unpinned_selectors_before_read(self):
        args = dict(scope=None,scope_sha256=None,config=None,config_sha256=None,head=HEAD)
        for selector in ({},dict(artifact='plan',stage='plan'),dict(stage='plan',head=None),
                         dict(artifact='plan',task_id='review suggestion')):
            with self.assertRaises(ValueError):R.report(None,None,None,None,**{**args,**selector})


if __name__=='__main__':
    unittest.main()
