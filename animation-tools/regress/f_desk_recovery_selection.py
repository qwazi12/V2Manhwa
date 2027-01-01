"""Actual two unrelated Desk metadata takeover scenarios, no worker execution."""
import tempfile,unittest
from pathlib import Path
from regress.production_desk import Case,S,D,write

class Tests(unittest.TestCase):
    def test_exact_recovery_request_not_shadowed_by_unrelated_ready_priority(self):
        for k in (0,1):
            with self.subTest(project=k),tempfile.TemporaryDirectory() as t:
                x=Case(Path(t),k);a,b,c=x.names
                # Takeover worker can do both original departments. Intake
                # is independent and has higher declared priority than c.
                x.conf['workers']['one']['departments'].append(x.conf['jobs'][c]['department'])
                x.cs=write(x.cf,x.conf);x.d=x.open();st=x.snapshot()
                previous=x.d.claim('two',3*S,stage=c,head=st['head'])
                x.clock.n+=4*S
                term=x.out/'terminal.json';term.write_text('test only observed reaped reservation '+str(k));x.m.register('terminal','report',term.name)
                x.d.manager.recover(previous['claim_id'],evidence=D.MG.fresh_ref(x.m,'terminal'),verify_reaped=lambda *_:True)
                st=x.d.status();rows={r['stage']:r for r in st['queue']}
                self.assertEqual(rows[a]['state'],'READY_CODE_ONLY');self.assertEqual(rows[b]['state'],'BLOCKED');self.assertEqual(rows[c]['state'],'REPAIR_REQUIRED')
                self.assertIn('one',rows[a]['eligible_workers']);self.assertIn('one',rows[c]['eligible_workers'])
                task=x.d.retake_status(stage=c)['execution_tasks'][0];self.assertTrue(task['actionable'])
                for bad in (dict(execution_task_id='0'*64),dict(execution_task_id=task['id'],retake_artifact='unrelated'),dict(execution_task_id=task['id'],stage=a)):
                    with self.assertRaises(ValueError):x.d.claim('one',3*S,head=st['head'],retry_claim=previous['claim_id'],repair_reason='test wrong scope',**bad)
                self.assertEqual(len(x.d.manager.load()[1]['claims']),1)
                # An exact takeover request must select this scoped retry
                # even though an unrelated first attempt has higher priority.
                h=x.d.claim('one',3*S,head=st['head'],retry_claim=previous['claim_id'],repair_reason='test scoped takeover',execution_task_id=task['id'])
                self.assertEqual(h['stage'],c);self.assertEqual(h['ordinal'],2);self.assertEqual(h['execution_retake_scope']['id'],task['id'])
                st=x.d.status();self.assertEqual(next(r for r in st['queue'] if r['stage']==b)['state'],'BLOCKED')
                with self.assertRaises(ValueError):x.d.claim('one',3*S,head=st['head'],retry_claim=previous['claim_id'],repair_reason='already claimed',execution_task_id=task['id'])
                self.assertEqual(len(x.d.manager.load()[1]['claims']),2)
    def test_first_attempt_rejects_partial_or_foreign_retake_scope(self):
        for k in (0,1):
            with self.subTest(project=k),tempfile.TemporaryDirectory() as t:
                x=Case(Path(t),k);a,b,c=x.names;st=x.snapshot()
                with self.assertRaises(ValueError):x.d.claim('one',3*S,head=st['head'],retake_artifact='unrelated')
                self.assertEqual(len(x.d.manager.load()[1]['claims']),0)
                h=x.d.claim('one',3*S,head=st['head']);self.assertEqual(h['stage'],a)
if __name__=='__main__':unittest.main(verbosity=2)
