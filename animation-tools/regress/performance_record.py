"""Actual registered native numeric replays; no raster, media, provider."""
import copy,sys,unittest,os
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R),str(R/'studio')]
import f5_performance_work_orders as Numeric
from finish import performance_record as PR,performance_work_orders as PO,performance_exposure as PE
from gateset import Ctx
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):Numeric.Tests.setUpClass()
    @classmethod
    def tearDownClass(cls):Numeric.Tests.tearDownClass()
    def put(self,m,i,kind,data,parents,guards=()):
        p=m.path.parent/(i+'.json');p.write_bytes(PE.canon(data));m.register(i,kind,p.name,parents=parents,guard_parents=guards,draft=True)
        return Ctx(R,{},p,m=m,id=i)
    def test_actual_numeric_replay(self):
        for m,roles,perf,g,*_ in Numeric.Tests.controls:
            c=Ctx(R,{},m.file('performance'),m=m,id='performance')
            self.assertEqual([x['verdict'] for x in PR.exposure(c)],['PASS','NEEDS REVIEW'])
            d=PO.prepare(m,'performance','guide',R,{},roles=roles)
            c=self.put(m,'work','performance-native-work-orders',d,['performance','guide'])
            self.assertEqual([x['verdict'] for x in PR.work(c)],['PASS','NEEDS REVIEW'])
    def test_registered_diagnostic_worker(self):
        m,r,perf,g,*_=Numeric.Tests.controls[0]
        from manifest import Manifest # same actual class used by shipped runner
        m=Manifest(m.path,project=m.project,trust=m.trust)
        ids=[r[k] for k in ('source','plan','stage','motion','camera','shots','xsheet')]
        self.assertEqual(PR.derive_selected(m,R,{'name':m.project},ids,'performance-exposure'),perf)
        args=dict(mode='performance-exposure',code_only=True)
        self.assertFalse(PR.stage_metadata(m,R,{},ids,[],None,{},**args)['production_eligible'])
        declared=dict(id='new-performance',kind=PR.EXPOSURE,path='performance-exposure.json')
        project=dict(name=m.project,stages=[dict(id='exposure',run=['{py}',PR.COMMAND,'performance-exposure'],diagnostic=True,inputs=ids,makes=[declared])])
        folder=m.root/('.staging/run-'+str(os.getpid())+'/perf-1');folder.mkdir(parents=True)
        receipt=PR.stage_metadata(m,R,project,ids,[],folder,declared,mode='performance-exposure',code_only=False)
        self.assertEqual(PE.canon(perf),PE.canon(PR.WG.read(folder/declared['path'])))
        self.assertFalse(receipt['provider_authorized'])
        with self.assertRaises(ValueError):PR.stage_metadata(m,R,project,ids,[],folder,declared,mode='performance-exposure',code_only=False)
    def test_guard_and_tamper(self):
        m,roles,perf,g,*_=Numeric.Tests.controls[0];ids=[roles[k] for k in ('source','plan','stage','motion','camera','shots','xsheet')]
        c=self.put(m,'guarded','performance-exposure',perf,ids[1:],ids[:1])
        self.assertEqual(PR.exposure(c)[0]['verdict'],'FAIL')
        d=copy.deepcopy(perf);d['art_approved']=True
        c=self.put(m,'tamper','performance-exposure',d,ids)
        self.assertEqual(PR.exposure(c)[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
