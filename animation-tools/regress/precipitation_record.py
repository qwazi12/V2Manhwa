"""Actual immutable selected rain candidate worker+gate; numeric data only."""
import copy,importlib.util,json,sys,tempfile,subprocess,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from manifest import Manifest
from world import precipitation_record as R,precipitation as P
from f_world_record_worker import entries
import gateset as GS,policy as PL
spec=importlib.util.spec_from_file_location('_numeric_precip_fixture',ROOT/'regress/precipitation.py');F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
class Tests(unittest.TestCase):
    def fixture(self,h,k=0,second_place=False):
        D,_=F.fixture(k,second_place);m=Manifest(h/'manifest.json','precipitation-record');ids={k:'fixture:'+k for k in P.KINDS}
        deps={'source':[],'reading':['source'],'plan':['source','reading'],'motion':['plan'],'wind-source':['motion'],'wind-contract':['motion','wind-source'],'wind-pin':['wind-source','wind-contract'],'wind-field':['motion','wind-source','wind-contract','wind-pin']}
        for r in P.KINDS:
            if r=='spec':continue
            f=h/(r+'.json');f.write_bytes(F.enc(D[r]));m.register(ids[r],P.KINDS[r],f.name,[ids[x] for x in deps[r]],draft=True)
        D['spec']['parents']={r:R.REC.pin(ids[r],entries(m,[ids[r]])) for r in deps}
        f=h/'spec.json';f.write_bytes(F.enc(D['spec']));m.register(ids['spec'],R.SPEC,f.name,[ids[r] for r in deps],draft=True)
        return m,ids
    def test_actual_registered_worker(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();m,ids=self.fixture(h);s=ids['spec']
            g=GS.run_gates(m,s,PL.POLICY,GS.Ctx(ROOT,{},m.file(s),m=m,id=s));self.assertEqual(g['spec'],'NEEDS REVIEW',m.verdict(s,'spec')['evidence'])
            snap=h/'inputs.json';snap.write_bytes(R.W.canon(entries(m,list(ids.values()))));out=h/'output'
            p=subprocess.run([sys.executable,str(ROOT/'world/precipitation_record.py'),'--inputs',str(snap),'--output',str(out),'--diagnostic'],cwd=ROOT,capture_output=True,text=True,timeout=90);self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            target=out/'precipitation-tracks.json';m.register('tracks',R.TRACK,str(target.relative_to(h)),list(ids.values()),draft=True)
            g=GS.run_gates(m,'tracks',PL.POLICY,GS.Ctx(ROOT,{},target,m=m,id='tracks'));rows=m.verdict('tracks','transport')['evidence'];self.assertEqual(g['transport'],'NEEDS REVIEW',rows);self.assertTrue(any(f['rule']=='PPT-02' and f['verdict']=='PASS' for f in rows));self.assertTrue(any(f['rule']=='PPT-04' and f['evidence']['kind']=='declared' for f in rows))
    def test_current_source_clock_and_place_gate(self):
        for k in (0,1):
            for fault in (None,'shifted-stop','second-place'):
                with self.subTest(scene=k,fault=fault),tempfile.TemporaryDirectory() as t:
                    h=Path(t).resolve();m,ids=self.fixture(h,k,second_place=fault=='second-place');s=ids['spec']
                    if fault=='shifted-stop':
                        d=json.loads(m.file(s).read_bytes());d['schedule'][1]['i']+=1
                        f=h/'shifted-spec.json';f.write_bytes(F.enc(d));m.register(s,R.SPEC,f.name,[i for r,i in ids.items() if r!='spec'],draft=True)
                    g=GS.run_gates(m,s,PL.POLICY,GS.Ctx(ROOT,{},m.file(s),m=m,id=s));rows=m.verdict(s,'spec')['evidence']
                    self.assertEqual(g['spec'],'FAIL' if fault else 'NEEDS REVIEW',rows)
                    if fault:
                        self.assertTrue(any(x['rule']=='PPT-01' and x['verdict']=='FAIL' and ('effect tick' if fault=='shifted-stop' else 'scene-local world') in x['observed'] for x in rows),rows)
                        with self.assertRaises(P.Refused):R.build(entries(m,list(ids.values())),diagnostic=True)
                    else:
                        self.assertTrue(any(x['rule']=='PPT-01' and x['verdict']=='PASS' for x in rows),rows)
                        self.assertTrue(any(x['rule']=='PPT-03' and x['verdict']=='NEEDS REVIEW' for x in rows),rows)

    def test_selected_guard_and_changed_record(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();m,ids=self.fixture(h);s=ids['spec'];p=R.build(entries(m,list(ids.values())),diagnostic=True)['precipitation-tracks.json'];out=h/'tracks.json';d=json.loads(p);d['rows'][-1]['drained_kg']+=.1;out.write_bytes(R.W.canon(d));m.register('tracks',R.TRACK,out.name,list(ids.values()),draft=True)
            self.assertEqual(GS.run_gates(m,'tracks',PL.POLICY,GS.Ctx(ROOT,{},out,m=m,id='tracks'))['transport'],'FAIL')
            m.register(s,R.SPEC,'spec.json',[i for k,i in ids.items() if k not in ('spec','reading')],draft=True,guard_parents=[ids['reading']])
            with self.assertRaisesRegex(ValueError,'selected source ancestry'):R.build(entries(m,list(ids.values())),diagnostic=True)
if __name__=='__main__':unittest.main(verbosity=2)
