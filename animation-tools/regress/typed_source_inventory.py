"""Temporary unsigned text/JSON only. The advance-story fixture forbids any run."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_story_advance as A
from studio import typed_source_inventory as I


class Tests(unittest.TestCase):
    def setUp(self):
        self.home,spec = A.fixture(self)
        from studio import typed_candidate_requests as CA
        self.observer = A.F.ref(self.home,'drawing-eye.json',dict(role=CA.CEL_OBSERVER,inert=True))
        spec['factory'][CA.FIELD] = {CA.CEL_OBSERVER:self.observer}
        self.story = Path(spec['source']['ref']['path'])
        self.entry = A.F.ref(self.home,'original-entry.json',spec)
        first = A.Tests.command(self,self.entry)
        self.ref = first['project']
        self.project = I.PC.strict(Path(self.ref['path']).read_bytes())
        self.args = ['--report-sha256',first['report']['sha256'],'--project',self.ref['path'],
                     '--project-sha256',self.ref['sha256']]
        self.out = self.home/'owner-review'
        self.out.mkdir()
        self.path = self.out/I.NAME

    def prepare(self,*extra):
        with patch.object(I.Manifest,'_sign',side_effect=AssertionError('no source signature')):
            return A.Tests.command(self,self.entry,*self.args,'--out',str(self.out),
                                   '--prepare-source',*extra)

    def test_public_setup_only_and_exact_recheck(self):
        report = self.prepare()
        self.assertIn('owner-signed',report['reason'],report)
        row = report['source_inventory']
        self.assertEqual(row['format'],I.FORMAT)
        self.assertIn('different project identity',report['reason'])
        hold = row['reader_hold']
        self.assertEqual(hold['code'],'READER_SCOPE_MISMATCH')
        self.assertFalse(hold['protocol_verified'] or hold['reader_dispatch_authorized'])
        self.assertTrue(row['source_authorization_required'])
        for k in ('source_on_record','execution_authorized','provider_authorized',
                  'media_authorized','release_authorized'):
            self.assertIs(row[k],False)
        self.assertEqual(list(self.out.iterdir()),[self.path])
        before = self.path.read_bytes()
        identity = self.path.stat()
        m = I.Manifest(self.path,project=self.project['name'])
        self.assertFalse(m.source_ok())
        self.assertIs(m.d['source']['authorised'],False)
        self.assertEqual(row['scope_sha256'],I.SG.digest(m.source_scope()))
        self.assertEqual(row['manifest_sha256'],I.PC.sha(before))
        self.assertEqual(row['project_sha256'],self.ref['sha256'])
        roots = m.d['artifacts']
        from studio import typed_candidate_requests as CA
        observer = roots[CA.IO.CAP+':drawing-eye']
        self.assertEqual(observer['sha256'],self.observer['sha256'])
        self.assertFalse(observer['parents'])
        self.assertFalse(m.d['verdicts'])
        _,_,expected,faults = I.PD.actual_paths(self.project,self.home)
        self.assertFalse(faults)
        self.assertEqual(set(roots),set(expected))
        self.assertEqual(len(roots),row['registered_roots'])
        self.assertTrue({'code','data','audio-intent'}<={r['kind'] for r in roots.values()})
        self.assertTrue(any(not i.startswith('src:') for i in roots))
        for i,(p,kind,pin) in expected.items():
            self.assertEqual(m.file(i).resolve(),p)
            self.assertEqual(roots[i]['kind'],kind)
            if pin is not None:self.assertEqual(roots[i]['sha256'],pin)
        with self.assertRaises(ValueError):
            A.T._data_manifest(self.project,self.home,self.out)
        with patch.object(I,'_stage',side_effect=AssertionError('must not replace on recheck')):
            self.assertEqual(self.prepare()['source_inventory'],row)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(self.path.stat().st_ino,identity.st_ino)
        self.assertEqual(self.path.stat().st_mtime_ns,identity.st_mtime_ns)
        self.story.write_text('Changed original',encoding='utf8')
        self.assertNotIn('source_inventory',self.prepare())
        self.assertEqual(self.path.read_bytes(),before)

    def test_no_existing_file_or_alias_replaced(self):
        note = self.out/'keep.txt'
        note.write_text('existing work')
        self.assertNotIn('source_inventory',self.prepare())
        self.assertFalse(self.path.exists())
        saved = self.home/'saved.txt'
        note.rename(saved)
        self.path.symlink_to(saved)
        self.assertNotIn('source_inventory',self.prepare())
        self.assertTrue(self.path.is_symlink())
        self.assertEqual(saved.read_text(),'existing work')
        self.path.unlink()
        self.path.write_text('{"source":{"authorised":true}}')
        before = self.path.read_bytes()
        self.assertNotIn('source_inventory',self.prepare())
        self.assertEqual(before,self.path.read_bytes())

    def test_competing_writer_and_source_change(self):
        stage = I._stage
        def race(*args):
            result = stage(*args)
            self.path.write_text('another writer')
            return result
        with patch.object(I,'_stage',side_effect=race):
            self.assertNotIn('source_inventory',self.prepare())
        self.assertEqual(self.path.read_bytes(),b'another writer')
        self.path.unlink()
        def change(*args):
            result = stage(*args)
            self.story.write_text(self.story.read_text()+' ')
            return result
        with patch.object(I,'_stage',side_effect=change):
            self.assertNotIn('source_inventory',self.prepare())
        self.assertEqual(list(self.out.iterdir()),[])


if __name__=='__main__':
    unittest.main()
