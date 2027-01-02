"""Inert refusals only. No signatures, registered stages or reader responses."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import typed_reader_resume as R


class Tests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name).resolve()
        self.target = self.home/'out'
        self.target.mkdir()
        self.m = R.Manifest(self.target/'manifest.json',project='inert',trust=R.SG.PINNED)
        self.project = dict(name='inert',stages=[])

    def test_unsigned_or_wrong_scope_refused_without_writes(self):
        for target in (self.target,self.home):
            with self.assertRaises(ValueError):
                R.checked(self.project,self.home,{},target,self.m)
        self.assertEqual(list(self.target.iterdir()),[])

    def test_durable_event_required_and_no_rollback(self):
        # In-memory placeholders do not assert signature validity.
        self.m.d['source'] = dict(authorised=True,event='inert')
        self.m._events = {'inert':'pending'}
        for ledger in ({},{'inert':'changed'},{'inert':'pending','rcr:pair:old':'present'}):
            self.m.d['events'] = ledger
            with self.assertRaises(ValueError):
                R._ledger(self.m)
        self.assertFalse(self.m.path.exists())

    def test_stale_changed_and_aliased_prefix(self):
        from studio import typed_story_advance as T
        data = T.APP.FACTORY.canon(self.project)
        pin = R.PC.sha(data)
        path = self.home/('reader-project-'+pin+'.json')
        ref = dict(path=str(path),sha256=pin,requires_fresh_exact_scope=True)
        path.write_bytes(data+b' ')
        with self.assertRaises(ValueError):
            R._saved(self.project,self.home,ref)
        path.write_bytes(data)
        (self.home/'alias.json').hardlink_to(path)
        with self.assertRaises(ValueError):
            R._saved(self.project,self.home,ref)
        with self.assertRaises(ValueError):
            R._saved(self.project,self.home,dict(ref,requires_fresh_exact_scope=1))

    def test_no_evidence_from_unexpected_roles(self):
        roots = {'src:story','src:roster','src:worker'}
        products = {R.SN.SOURCE,R.RO.KIND}
        for records in (roots|{R.RO.KIND},roots|products|{'src:reader-first'},
                        roots|products|{R.CR.COMMIT_SET},(roots|products)-{'src:worker'}):
            with self.assertRaises(ValueError):
                R._outputs(records,roots)

    def test_wrong_parent_and_missing_code_refused_before_file_read(self):
        i = R.SN.SOURCE
        st = dict(id=R.NORMALIZE,run=[],makes=[dict(id=i,kind=i)],inputs=['src:story'])
        for parent,guards in (('src:roster',[dict(id='src:worker')]),('src:story',[])):
            self.m.d['artifacts'][i] = dict(id=i,kind=i,draft=False,version=1,
                                            parents=[dict(id=parent)],guard_parents=guards)
            with self.assertRaises(ValueError):
                R._records(self.m,dict(stages=[st]),{i},{R.NORMALIZE:['src:worker']})

    def test_copied_scope_rejected_even_with_same_nonce(self):
        identity = dict(R.RA.scope(self.m),root_ino=-1)
        self.m.d['source']['scope'] = dict(identity=identity,inputs=[])
        with self.assertRaises(ValueError):
            R._inventory(self.m,{},self.target)


if __name__=='__main__':
    unittest.main()
