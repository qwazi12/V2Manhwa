"""Actual Manager metadata deadlines on two unrelated projects; no workers run."""
import copy,tempfile,unittest
from pathlib import Path
from regress.production_desk import Case,S,D,write

class Tests(unittest.TestCase):
    def test_short_consuming_deadline_is_recovery_not_live_handoff(self):
        for k in (0,1):
            with self.subTest(project=k),tempfile.TemporaryDirectory() as t:
                x=Case(Path(t),k);a,b,c=x.names
                x.conf['workers']['backup']=copy.deepcopy(x.conf['workers']['one']);x.cs=write(x.cf,x.conf);x.d=x.open();x.snapshot()
                mg=x.d.manager;snap=mg.snapshot_for(a);claim=mg.claim(a,'one',snap,5*S)
                definition=mg.load()[1]['jobs'][a][0].definition_sha256
                mg.begin(claim['claim_id'],'one','first-attempt',snap,definition,S)
                x.clock.n+=2*S
                self.assertLess(x.clock.n,claim['expires_ns'])
                row=mg.status()['jobs'][a];self.assertEqual(row['state'],'RECOVERY_REQUIRED');self.assertIn('execution deadline',row['reasons'][0])
                self.assertEqual(x.open().manager.status()['jobs'][a]['state'],'RECOVERY_REQUIRED')
                head=mg.status()['head']
                with self.assertRaises(ValueError):mg.renew(claim['claim_id'],'one',3*S)
                with self.assertRaises(ValueError):mg.claim(a,'backup',snap,3*S)
                with self.assertRaises(ValueError):mg.verify_publication_claim(claim['claim_id'],'one','first-attempt',snap)
                self.assertEqual(mg.status()['head'],head)
                # Independent sibling remains eligible; first attempt's
                # actual reservation cannot simply be discarded.
                other=mg.claim(c,'two',mg.snapshot_for(c),3*S)
                self.assertEqual(other['stage'],c)
                term=x.out/'terminal.json';term.write_text('inert test-only reaped '+str(k));x.m.register('terminal','report',term.name)
                evidence=D.MG.fresh_ref(x.m,'terminal')
                with self.assertRaises(ValueError):mg.recover(claim['claim_id'],evidence=evidence,verify_reaped=lambda *_:False)
                mg.recover(claim['claim_id'],evidence=evidence,verify_reaped=lambda *_:True)
                self.assertEqual(mg.status()['jobs'][a]['state'],'READY')
                current=mg.snapshot_for(a);retry=mg.claim(a,'backup',current,3*S)
                self.assertEqual(retry['ordinal'],2);self.assertNotEqual(retry['claim_id'],claim['claim_id'])
                with self.assertRaises(ValueError):mg.begin(retry['claim_id'],'backup','first-attempt',current,definition,S)
                mg.begin(retry['claim_id'],'backup','second-attempt',current,definition,S)
                self.assertTrue(mg.verify_publication_claim(retry['claim_id'],'backup','second-attempt',current))
                with self.assertRaises(ValueError):mg.verify_publication_claim(claim['claim_id'],'one','first-attempt',snap)
                self.assertEqual(len(mg.load()[1]['claims']),3)
if __name__=='__main__':unittest.main(verbosity=2)
