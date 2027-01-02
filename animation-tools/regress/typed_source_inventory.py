"""Unsigned metadata and static import text only. No worker or file is run."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_story_advance as A
from studio import typed_source_inventory as I


class ClosureTests(unittest.TestCase):
    """The scripts are inert text for the static scanner, never imported."""
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.first = self.home/'test_inventory_first.py'
        self.second = self.home/'test_inventory_second.py'
        self.shared = self.home/'test_inventory_shared.py'
        self.later = self.home/'test_inventory_later.py'
        self.first.write_text('import test_inventory_shared\n')
        self.second.write_text('import test_inventory_shared\nimport test_inventory_later\n')
        self.shared.write_text('# first-read metadata\n')
        self.entries = dict(one=[self.first],two=[self.first],
                            overlap=[self.second,self.first,self.second],
                            reverse=[self.first,self.second],direct=[self.shared])
        self.project = dict(stages=[dict(id=k,run=['{py}',*map(str,v)])
                                    for k,v in self.entries.items()])

    def test_order_and_membership_equal_unshared_traversal(self):
        from studio.code_closure import FrozenClosure
        desk = I.PD
        # Reference the original one-root-per-command-occurrence inventory.
        roots = [(sid,p) for sid,paths in self.entries.items() for p in paths]
        paths = FrozenClosure(desk.RUN.R,desk.RUN.SKIP).walk_many(
            [p for _,p in roots],ignore_syntax=True)
        expected,codes = {},{sid:[] for sid in self.entries}
        for (sid,_),group in zip(roots,paths,strict=True):
            for c in group:
                i = desk.srcid(c,self.home)
                expected[i] = (c.resolve(),'code',None)
                if i not in codes[sid]:
                    codes[sid].append(i)
        with patch.object(desk,'srcid',wraps=desk.srcid) as identify:
            actual = desk.actual_paths(self.project,self.home)
        self.assertEqual(actual,({},codes,expected,{}))
        self.assertEqual(list(actual[2]),list(expected))
        self.assertEqual(identify.call_count,len(expected))
        self.assertNotEqual(actual[1]['overlap'],actual[1]['reverse'])
        self.assertIsNot(actual[1]['one'],actual[1]['two'])

    def test_fresh_calls_reprobe_new_import_and_missing_entry(self):
        paths = I.PD.actual_paths
        i = I.PD.srcid(self.later,self.home)
        self.assertNotIn(i,paths(self.project,self.home)[2])
        self.later.write_text('# newly present import candidate\n')
        _,codes,items,issues = paths(self.project,self.home)
        self.assertFalse(issues)
        self.assertEqual(items[i],(self.later,'code',None))
        self.assertEqual([s for s,group in codes.items() if i in group],['overlap','reverse'])
        self.first.unlink()
        _,codes,_,issues = paths(self.project,self.home)
        self.assertEqual(set(issues),{'one','two','overlap','reverse'})
        self.assertEqual(codes['one'],[])
        self.assertIn(i,codes['overlap'])

    def test_final_verification_after_distribution_and_collisions(self):
        from studio.code_closure import ClosureChanged
        desk = I.PD
        original = desk.srcid
        def change(c,home):
            if c==self.shared:
                self.shared.write_text('# changed after closure traversal\n')
            return original(c,home)
        with patch.object(desk,'srcid',side_effect=change):
            self.assertRaises(ClosureChanged,desk.actual_paths,self.project,self.home)
        conflict = dict(id='source',kind='data',files=[str(self.shared)])
        bad = dict(stages=[conflict,*self.project['stages']])
        self.assertRaises(desk.Refused,desk.actual_paths,bad,self.home)

    def test_alias_of_repeated_worker_remains_an_independent_probe(self):
        from studio.code_closure import ClosureChanged
        desk = I.PD
        alias = self.home/'worker-alias.py'
        alias.symlink_to(self.first)
        self.project['stages'].append(dict(id='alias',run=['{py}',str(alias)]))
        codes = desk.actual_paths(self.project,self.home)[1]
        self.assertEqual(codes['alias'],codes['one'])
        original = desk.srcid
        def move(c,home):
            if c==self.first:
                alias.unlink()
                alias.symlink_to(self.second)
            return original(c,home)
        with patch.object(desk,'srcid',side_effect=move):
            self.assertRaises(ClosureChanged,desk.actual_paths,self.project,self.home)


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
