"""Pure data legacy compatibility controls; no image/audio/video files created."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parent.parent;sys.path[:0]=[str(R),str(R/'studio')]
from studio import legacy_on_record as L
from manifest import Manifest,Blocked
import gateset as GS,policy as P
class Tests(unittest.TestCase):
    def setUp(self):self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.m=Manifest(self.d/'manifest.json',project='legacy-fixture')
    def tearDown(self):self.t.cleanup()
    def file(self,id,kind,data,parents=(),draft=False):
        p=self.d/(id+'.json' if isinstance(data,(dict,list)) else id+'.txt');p.write_text(json.dumps(data) if isinstance(data,(dict,list)) else data)
        self.m.register(id,kind,p.name,parents=parents,draft=draft);return p
    def fixture(self,edit=None):
        for x in ('p1','p2'):self.file(x,'panel','synthetic source metadata only '+x)
        led=dict(format='legacy-panel-ledger-1',panels=[dict(id=f'001_00{i}',artifact=x,sha256=self.m.d['artifacts'][x]['sha256']) for i,x in enumerate(('p1','p2'),1)],script_panels=['001_001'],source_note='synthetic independent source ledger')
        plan=dict(format='legacy-plan-1',fps=24,rows=[{'id':'S1','panel':'001_001','sec':1.,'sec_authored':1.},{'id':'S2','panel':'001_002','sec':1.,'sec_authored':1.}],excluded={},carried={})
        parents=['ledger']
        if edit:edit(led,plan,parents)
        self.file('ledger','data',led,['p1','p2']);p=self.file('oldplan','plan',plan,parents,True)
        return GS.Ctx(self.d,{},p,m=self.m,id='oldplan')
    def gate(self,c,g,fn):
        kind=self.m.d['artifacts'][c.id]['kind'];old=GS.ROUTES.get(kind);op=P.POLICY['gates'].get(kind)
        try:
            GS.ROUTES[kind]={g:(fn,['studio/legacy_on_record.py','plan/coverage.py','gates/timeline.py','world/state_gate.py'])};P.POLICY['gates'][kind]={g:L.RULES}
            GS.run_gates(self.m,c.id,P.POLICY,c);return self.m.verdict(c.id,g,L.RULES)
        finally:
            if old is None:GS.ROUTES.pop(kind,None)
            else:GS.ROUTES[kind]=old
            if op is None:P.POLICY['gates'].pop(kind,None)
            else:P.POLICY['gates'][kind]=op
    def test_valid_plan(self):
        c=self.fixture()
        self.assertEqual(self.gate(c,'coverage',L.coverage)['verdict'],'PASS')
        self.assertEqual(self.gate(c,'frames',L.frames)['verdict'],'PASS')
    def test_unknown_panel_or_parent(self):
        c=self.fixture(lambda l,p,ps:p['rows'][1].update(panel='001_099'))
        self.assertEqual(self.gate(c,'coverage',L.coverage)['verdict'],'FAIL')
    def test_missing_panel(self):
        c=self.fixture(lambda l,p,ps:p['rows'].pop())
        self.assertEqual(self.gate(c,'coverage',L.coverage)['verdict'],'FAIL')
    def test_conflicting_panel_exclusion(self):
        c=self.fixture(lambda l,p,ps:p['excluded'].update({'001_001':'long enough reason'}))
        self.assertEqual(self.gate(c,'coverage',L.coverage)['verdict'],'FAIL')
    def test_stale_panel_hash(self):
        c=self.fixture(lambda l,p,ps:l['panels'][0].update(sha256='a'*64))
        self.assertEqual(self.gate(c,'coverage',L.coverage)['verdict'],'FAIL')
    def test_unexecuted_python(self):
        p=self.file('legacy','plan','raise RuntimeError("must never execute")',draft=True)
        v=self.gate(GS.Ctx(self.d,{},p,m=self.m,id='legacy'),'coverage',L.coverage)
        self.assertEqual(v['verdict'],'FAIL')
    def test_wrong_frames(self):
        c=self.fixture(lambda l,p,ps:p['rows'][0].update(sec=1.01))
        self.assertEqual(self.gate(c,'frames',L.frames)['verdict'],'FAIL')
    def test_missing_authored_bounds(self):
        c=self.fixture(lambda l,p,ps:[r.pop('sec_authored') for r in p['rows']])
        self.assertEqual(self.gate(c,'frames',L.frames)['verdict'],'NEEDS REVIEW')
    def test_legacy_asset_migration_hold(self):
        for kind in L.PAIRS:
            p=self.file(kind,kind,'synthetic metadata, no media',draft=True)
            v=self.gate(GS.Ctx(self.d,{},p,m=self.m,id=kind),kind,L.artifact)
            self.assertEqual(v['verdict'],'NEEDS REVIEW');self.assertEqual(v['evidence'][-1]['evidence']['kind'],'declared')
    def test_changed_asset(self):
        p=self.file('image','sheet','old metadata',draft=True);p.write_text('changed')
        with self.assertRaises(Blocked):self.gate(GS.Ctx(self.d,{},p,m=self.m,id='image'),'sheet',L.artifact)
        self.assertIsNone(self.m.verdict('image','sheet',L.RULES))
if __name__=='__main__':unittest.main(verbosity=2)
