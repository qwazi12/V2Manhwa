"""Data-only transport handshake/dispatch controls; no subprocess/provider/media."""
import sys,copy,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from regress import art_dispatch_store as F
from studio import art_transport as T
from finish.art_dispatch_store import Store
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):F.Tests.setUpClass()
    @classmethod
    def tearDownClass(cls):F.Tests.tearDownClass()
    def setUp(self):
        self.f=F.Tests('test_fixture_reserve_cas_and_restart');self.f.setUp();self.addCleanup(self.f.t.cleanup);self.g=self.f.guard();self.a=self.f.authorization(self.g);self.f.head=self.f.reserve(g=self.g,a=self.a)
    def backend(self,mode='normal',after=None):return T.MockTransport(self.f.backend(self.a).identity,mode=mode,after_handshake=after)
    def dispatch(self,b,head=None):return T.dispatch_fixture(self.f.store,head or self.f.head,'attempt-1',self.a,self.g,backend=b,test_trust=F.F.Controls.trust)
    def test_exact_once_started_fixture_then_no_retry(self):
        b=self.backend();x=self.dispatch(b);self.assertEqual(x['status'],'STARTED_FIXTURE_ONLY',x);self.assertFalse(x['production_eligible']);self.assertEqual(b.starts,1)
        s=self.f.store.snapshot(x['head']);a=s['attempts']['attempt-1'];self.assertIsNotNone(a['started']);self.assertEqual(next(iter(s['ledgers'].values()))['rows'][0]['status'],'running')
        y=self.dispatch(b,x['head']);self.assertEqual(y['status'],'BLOCKED_BEFORE_BEGIN');self.assertEqual(b.starts,1)
    def test_crash_lost_response_never_resume(self):
        b=self.backend('crash');x=self.dispatch(b);self.assertEqual(x['status'],'START_UNCERTAIN',x);self.assertEqual(b.starts,1);s=self.f.store.snapshot(x['head']);a=s['attempts']['attempt-1'];self.assertIsNotNone(a['begin']);self.assertIsNone(a['started'])
        y=self.dispatch(b,x['head']);self.assertEqual(y['status'],'BLOCKED_BEFORE_BEGIN');self.assertEqual(b.starts,1)
    def test_bad_handshake_and_guard_change_block_without_start(self):
        b=self.backend('bad-handshake');x=self.dispatch(b);self.assertEqual(x['status'],'START_UNCERTAIN',x);self.assertEqual(b.starts,0);self.assertIsNotNone(self.f.store.snapshot(x['head'])['attempts']['attempt-1']['begin'])
    def test_changed_source_after_handshake_prevents_launch(self):
        p=self.f.m.file('story');b=self.backend(after=lambda:p.write_text('mutated during handshake'));x=self.dispatch(b);self.assertEqual(x['status'],'START_UNCERTAIN',x);self.assertEqual(b.starts,0);self.assertIn('changed',x['detail'].lower())
    def test_expired_during_handshake_prevents_launch(self):
        b=self.backend(after=lambda:setattr(self.f,'now',self.f.now+2*10**9));x=self.dispatch(b);self.assertEqual(x['status'],'START_UNCERTAIN',x);self.assertEqual(b.starts,0);self.assertIn('deadline',x['detail'])
    def test_ack_without_independent_witness_holds(self):
        b=self.backend('unknown');x=self.dispatch(b);self.assertEqual(x['status'],'START_UNCERTAIN',x);self.assertEqual(b.starts,1);self.assertIsNone(self.f.store.snapshot(x['head'])['attempts']['attempt-1']['started'])
    def test_live_and_dry_run_cannot_use_fixture(self):
        b=self.backend();m=self.f.m;live=Store(m,'live',clock=lambda:self.f.now);h=live.initialize();x=T.dispatch(m,h,'attempt-1',self.a,self.g,root=R,project={},code_only=True);self.assertEqual(x['status'],'BLOCKED_BEFORE_BEGIN')
        with self.assertRaises(ValueError):T.dispatch_fixture(live,h,'attempt-1',self.a,self.g,backend=b,test_trust=F.F.Controls.trust)
        self.assertEqual(b.starts,0)
    def test_stale_authorization_and_head_before_begin(self):
        b=self.backend();a=copy.deepcopy(self.a);a['jobs']=['another'];x=T.dispatch_fixture(self.f.store,self.f.head,'attempt-1',a,self.g,backend=b,test_trust=F.F.Controls.trust);self.assertEqual(x['status'],'BLOCKED_BEFORE_BEGIN');self.assertEqual(b.starts,0)
        x=self.dispatch(b,'0'*64);self.assertEqual(x['status'],'BLOCKED_BEFORE_BEGIN');self.assertEqual(b.starts,0)
if __name__=='__main__':unittest.main(verbosity=2)
