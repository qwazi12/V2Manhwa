"""Real native two-source collector+exposure mapped to exact SSE obligations."""
import copy,json,sys,tempfile,unittest,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from world import source_weather_evidence as W,record_worker as REC,source_state_effects as S,precipitation_exposure as PPE
from f_world_record_worker import entries
import importlib.util
_s=importlib.util.spec_from_file_location('_fixture_precipitation_exposure',ROOT/'regress'/'precipitation_exposure.py');_f=importlib.util.module_from_spec(_s);_s.loader.exec_module(_f);actual=_f.actual
import gateset as GS,policy as PL
class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.f=[]
        for k in (0,1):
            h=Path(cls.tmp.name).resolve()/str(k);h.mkdir();m,ids,p,s=actual(k,h);all_ids=list(ids.values())
            f=h/'precipitation-exposure.json';f.write_bytes(PPE.build(entries(m,all_ids),diagnostic=True)['precipitation-exposure.json']);m.register('exposure',PPE.KIND,f.name,all_ids,draft=True)
            scope=[ids[x] for x in ('source','reading','plan','track')]+['exposure']
            cls.f.append((m,ids,p,scope))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual_source_candidate_binding(self):
        for k,(m,ids,p,scope) in enumerate(self.f):
            snap=m.root/'weather-sse-inputs.json';snap.write_bytes(REC.W.canon(entries(m,scope)));out=m.root/'source-weather-output'
            r=subprocess.run([sys.executable,str(ROOT/'world/record_worker.py'),'--inputs',str(snap),'--mode','source-state','--output',str(out),'--diagnostic'],cwd=ROOT,capture_output=True,text=True,timeout=180);self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            f=out/'source-state-effects.json';raw=f.read_bytes();m.register('sse',S.KIND,str(f.relative_to(m.root)),scope,draft=True)
            result=GS.run_gates(m,'sse',PL.POLICY,GS.Ctx(ROOT,{},f,m=m,id='sse'));self.assertEqual(result['source-state-effects'],'NEEDS REVIEW',m.verdict('sse','source-state-effects')['evidence'])
            v=m.verdict('sse','source-state-effects')['evidence'];self.assertTrue(any(x['rule']=='SSE-05' and x['verdict']=='PASS' for x in v))
            q=json.loads(raw);w=q['weather_evidence'];self.assertFalse(w['production_eligible'])
            found=[x for x in w['source_obligations'] if x['numeric_status'].startswith('FINITE_MODEL_')]
            self.assertEqual({x['numeric_status'] for x in found},{'FINITE_MODEL_RAIN_ONSET','FINITE_MODEL_RAIN_CESSATION','FINITE_MODEL_OUTLET_DISCHARGE'})
            self.assertTrue(all(x['status']=='HOLD_SOURCE_PHYSICAL_AND_VISUAL' for x in w['source_obligations']))
            self.assertEqual(any(x.get('possible_interceptor_samples',0)>0 for x in found),bool(k))
            # Original source obligations remain separate and held, including
            # actor/prop behavior not described by a finite collector.
            self.assertTrue(all(f['status']==S.HOLD for f in q['findings'] if f['id'] in {x['obligation'] for x in w['source_obligations']}))
    def test_foreign_event_or_exposure(self):
        m,ids,p,scope=self.f[0];E=entries(m,scope)
        with self.assertRaises(ValueError):REC.build({i:a for i,a in E.items() if i!='exposure'},'source-state',diagnostic=True)
        bad=copy.deepcopy(E);bad['exposure']['parents']=[x for x in E['exposure']['parents'] if x['id']!=ids['track']]
        with self.assertRaises(ValueError):REC.build(bad,'source-state',diagnostic=True)
        Q=json.loads(REC.build(E,'source-state',diagnostic=True)['source-state-effects.json']);Q['weather_evidence']['source_obligations'][0]['numeric_status']='PRODUCTION_ACCEPTED'
        f=m.root/'forged-weather.json';f.write_bytes(REC.W.canon(Q));m.register('forged',S.KIND,f.name,scope,draft=True)
        self.assertEqual(GS.run_gates(m,'forged',PL.POLICY,GS.Ctx(ROOT,{},f,m=m,id='forged'))['source-state-effects'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
