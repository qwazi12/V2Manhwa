"""Durable signed event merge controls (no real keys)."""
import tempfile,sys,unittest,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT)]
from manifest import Manifest
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);p=Path(t.name);self.path=p/'manifest.json';(p/'source.txt').write_text('fixture');m=Manifest(self.path,project='ledger');m.register('source','data','source.txt');self.open=lambda:Manifest(self.path,project='ledger')
    def test_concurrent_conflict_and_idempotent(self):
        a,b=self.open(),self.open();a.ledger()['event']='a'*64;b.ledger()['event']='b'*64;a.keep_events();fresh=self.open();self.assertEqual(fresh.d['events']['event'],'a'*64)
        with self.assertRaisesRegex(ValueError,'manifest changed'):b.keep_events()
        rev=fresh.d['rev'];fresh.ledger()['event']='a'*64;fresh.keep_events();self.assertEqual(self.open().d['rev'],rev)
        fresh.ledger()['event']='b'*64
        with self.assertRaisesRegex(ValueError,'conflicts'):fresh.keep_events()
        self.assertEqual(self.open().d['events']['event'],'a'*64)
    def test_literal_draft_source_role(self):
        from studio import source_normalization as SN
        m=self.open();m.d['artifacts']['source']['draft']=None
        with self.assertRaisesRegex(ValueError,'literal boolean'):SN._rows(m,['source'])
    def test_stale_witness_cleared_even_before_checker_runs(self):
        import gateset as GS
        m=self.open();m.ledger()['event']='a'*64;m.keep_events();a=m.d['artifacts']['source'];policy=dict(gates={'data':{'test-gate':'r1'}},raw=[]);k=GS._key(m,'source',a['version'],a['fp'],'test-gate','r1')
        # This is an in-memory cache unit control, not a production verdict.
        GS.SEEN[k]='PASS';GS.SEEN_ROWS[k]='test-old';GS.SEEN_TOOLS[k]='test-old';m.ledger()['event']='b'*64
        with self.assertRaisesRegex(ValueError,'conflicts'):GS.run_gates(m,'source',policy,GS.Ctx(ROOT,{},m.file('source'),m=m,id='source'))
        self.assertNotIn(k,GS.SEEN);self.assertNotIn(k,GS.SEEN_ROWS);self.assertNotIn(k,GS.SEEN_TOOLS)
    def test_write_refuses_conflict(self):
        a,b=self.open(),self.open();a.ledger()['event']='a'*64;b.ledger()['event']='b'*64;a.keep_events()
        with self.assertRaisesRegex(ValueError,'conflicts'):b.register('another','data','source.txt')
        m=self.open();self.assertNotIn('another',m.d['artifacts']);self.assertEqual(m.d['events']['event'],'a'*64)
if __name__=='__main__':unittest.main(verbosity=2)
