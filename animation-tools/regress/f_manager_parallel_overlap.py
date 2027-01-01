"""Two distinct real Desk/Manager metadata projects, no worker execution."""
import tempfile, unittest
from pathlib import Path
from regress.production_desk import Case, S, D

class Tests(unittest.TestCase):
    def test_first_producer_must_not_overlap_active_current_input(self):
        for k in (0,1):
            with self.subTest(project=k),tempfile.TemporaryDirectory() as t:
                x=Case(Path(t),k);a,b,c=x.names;x.snapshot()
                # An imported existing metadata checkpoint can be an explicit
                # additional input before its scheduled producer's first run.
                p=x.out/(a+'.json');p.write_text('original checkpoint '+str(k))
                oid=a+'-out';x.m.register(oid,'data',p.name)
                # Second project consumes it only through a registered guard
                # parent, not a selected direct content role.
                extra=oid
                if k:
                    g=x.out/'scope.json';g.write_text('original guarded scope')
                    x.m.register('scope','data',g.name,guard_parents=[oid])
                    extra='scope'
                # Independent second department consumes that exact checkpoint.
                mg=x.d.manager;snap=mg.snapshot_for(c,extra_refs=[extra])
                consumer=mg.claim(c,'two',snap,3*S)
                self.assertIn(oid,{r['id'] for r in consumer['snapshot']['refs']})
                self.assertEqual(mg.status()['jobs'][a]['state'],'BLOCKED')
                self.assertNotIn(a,{r['stage'] for r in x.d.episode_schedule()['dispatch_wave']})
                head=mg.status()['head']
                with self.assertRaisesRegex(ValueError,'active affected dependent'):
                    mg.claim(a,'one',mg.snapshot_for(a),3*S)
                self.assertEqual(mg.status()['head'],head)
                # Reconcile reservation using inert terminal metadata only.
                terminal=x.out/'terminal.json';terminal.write_text('test-only canceled reservation '+str(k));x.m.register('terminal','report',terminal.name)
                mg.finish(consumer['claim_id'],'two',error='test-only reservation settled',terminal_evidence=D.MG.fresh_ref(x.m,'terminal'),verify_terminal=lambda *_:True)
                self.assertEqual(mg.status()['jobs'][a]['state'],'READY')
                producer=mg.claim(a,'one',mg.snapshot_for(a),3*S)
                self.assertEqual(producer['ordinal'],1)
                # Reverse ordering is likewise held even though the old
                # checkpoint bytes remain readable.
                with self.assertRaisesRegex(ValueError,'producer still active'):
                    mg.claim(c,'two',mg.snapshot_for(c,extra_refs=[extra]),3*S)
                self.assertEqual(len(mg.load()[1]['claims']),2)

if __name__=='__main__':unittest.main(verbosity=2)
