"""Data-only exact repair planning/guard graph tests; no worker execution."""
import copy,json,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
import repair as RP,lineage as LN
from manifest import Manifest,sha
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);h=Path(self.t.name).resolve();self.h=h
        sources=[h/('source'+str(i)+'.json') for i in range(4)]
        for src in sources:src.write_text('{}')
        helper=h/'worker.py';helper.write_text('# inert fixture only\n')
        self.f=h/'project.json';q=dict(name='repair metadata',stages=[
          dict(id='intake',department='intake',files=[str(src) for src in sources],kind='data',assets={str(src):{'sha256':sha(src),'is':'data fixture'} for src in sources}),
          dict(id='layout',department='layout',needs=['intake'],run=['{py}',str(helper),'{inputs}','{stage}'],makes=[dict(id='layout',kind='data',path='layout.json')]),
          dict(id='check',department='world',needs=['intake','layout'],run=['{py}','world/precipitation_coordinator.py','precipitation-authoring'],makes=[dict(id='check',kind='precipitation-authoring',path='precipitation-authoring.json')],diagnostic=True,inputs=['src:'+p.name for p in sources],guard_inputs=['layout']),
          dict(id='final',department='finishing',needs=['check'],run=['{py}',str(helper),'{inputs}','{stage}'],makes=[dict(id='final',kind='data',path='final.json')])])
        # manifest/load fixture names are simple identifiers
        q['name']='repair-batch';self.f.write_text(json.dumps(q));out=h/'out';out.mkdir()
        self.G=RP.Project(self.f,out);self.m=Manifest(out/'manifest.json',q['name'])
        for i in ('layout','check','final'):
            p=out/(i+'.json');p.write_text('{}');self.m.register(i,'precipitation-authoring' if i=='check' else 'data',p.name,draft=i=='check')
        self.m.record('check','fixture-check','PASS',[dict(rule='FIXTURE-CHECK',verdict='PASS',observed='inert fixture metadata only')],rule_version='fixture-1')
        self.reg=[dict(id='FIXTURE',department='layout',causes={'guard':{'department':'layout','cause':'metadata fixture'}})]
        self.F=[dict(rule='FIXTURE',verdict='FAIL',artifact='final',entity='entity-'+str(i),fault='guard',frames=[i,i],units=[i],unit='frame',version=1,observed='inert test only') for i in range(40)]
    def test_guard_ancestor_and_invalidated(self):
        self.assertIn('layout',self.G.above('final'));self.assertIn('check',self.G.below(['layout']))
        o=RP.make_order(self.F[0],self.G,self.reg);self.assertEqual(o['stage'],'layout');self.assertTrue({'check','final'}<=set(o['invalidates']));self.assertIn('check:fixture-check',o['voids'])
    def test_batched_orders_match_individually_and_read_once(self):
        t=time.monotonic();expect=[RP.make_order(f,self.G,self.reg) for f in self.F];old=time.monotonic()-t
        with patch.object(LN,'approvals',wraps=LN.approvals) as ap,patch.object(self.G,'record',wraps=self.G.record) as rd:
            t=time.monotonic();got=RP.orders(self.F,self.G,self.reg);new=time.monotonic()-t
            self.assertEqual(got,expect);self.assertEqual(ap.call_count,1);self.assertEqual(rd.call_count,2)
        print('40 independent vs batched read-only repair plans:',round(old,4),round(new,4),'seconds')
    def test_concurrent_manifest_change_escalates(self):
        original=self.G.record;calls=0
        def record():
            nonlocal calls;calls+=1
            if calls==2:
                p=self.m.root/'other.json';p.write_text('{}');self.m.register('other','data',p.name)
            return original()
        with patch.object(self.G,'record',side_effect=record):
            self.assertTrue(all(x['status']=='ESCALATED' and 'changed during repair planning' in x['why'] for x in RP.orders(self.F,self.G,self.reg)))
    def test_project_change_before_planning_and_worker_refuses(self):
        order=RP.make_order(self.F[0],self.G,self.reg)
        self.f.write_bytes(self.f.read_bytes()+b' ')
        self.assertEqual(RP.make_order(self.F[0],self.G,self.reg)['status'],'ESCALATED')
        self.assertTrue(all(x['status']=='ESCALATED' for x in RP.orders(self.F,self.G,self.reg)))
        called=[]
        RP.work(order,self.F,lambda _:called.append('judge'),lambda _:called.append('worker'),self.reg,None,3,self.G)
        self.assertEqual(called,[]);self.assertEqual(order['status'],'ESCALATED')
    def test_duplicate_findings_merge_units_no_regression(self):
        f=copy.deepcopy(self.F[0]);f.update(frames=[2,3],units=[2,3]);o=RP.orders([self.F[0],f],self.G,self.reg)
        self.assertEqual(len(o),1);self.assertEqual(o[0]['frames'],[0,3]);self.assertEqual(o[0]['units'],[0,2,3])
if __name__=='__main__':unittest.main(verbosity=2)
