"""Pure metadata evidence remains live across static registry indexing."""
import sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
import keys
from manifest import Manifest
import obligations as O
class Tests(unittest.TestCase):
    def test_actual_guard_revision_and_current_independent_review(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);trust,people=keys.make(root/'disposable',{'test-reviewer':'reviewer'})
            p=root/'project';p.mkdir();m=Manifest(p/'manifest.json',project='original-metadata',trust=trust)
            (p/'source.txt').write_text('original');m.register('source','data','source.txt')
            (p/'guard.txt').write_text('guard');m.register('guard','data','guard.txt')
            (p/'record.txt').write_text('derived metadata');m.register('record','check','record.txt',parents=['source'],guard_parents=['guard'])
            evidence=[{'rule':'EXAMPLE','verdict':'PASS','observed':'disposable metadata review'}]
            m.record('record','review','PASS',evidence,rule_version='one',by=people['test-reviewer'])
            m.record('record','machine','PASS',evidence,rule_version='one')
            policy={'gates':{'check':{'review':'one','machine':'one'}},'human':{'review':'reviewer'}}
            live=lambda i,v,fp,g,rv:'PASS'
            missing=lambda i,v,fp,g,rv:None
            rows=O.findings_from_run(m,policy,live);self.assertEqual(len(rows),2);self.assertTrue(all(not r['not_run'] for r in rows))
            rows=O.findings_from_run(m,policy,missing);self.assertEqual(len(rows),2)
            self.assertEqual([bool(r['not_run']) for r in rows],[False,True])
            self.assertFalse(O.files_now(m)['record']['stale'])
            # Ordinary new guard revisions, even exact restored content, invalidate prior ancestry.
            (p/'guard.txt').write_text('changed');m.register('guard','data','guard.txt')
            (p/'guard.txt').write_text('guard');m.register('guard','data','guard.txt')
            self.assertTrue(O.files_now(m)['record']['stale'])
            m.register('record','check','record.txt',parents=['source'],guard_parents=['guard'])
            self.assertFalse(O.files_now(m)['record']['stale'])
            self.assertEqual(O.findings_from_run(m,policy,live),[])
if __name__=='__main__':unittest.main()
