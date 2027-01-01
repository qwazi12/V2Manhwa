"""Data-only immutable camera intent stage through actual register/replay gate."""
import json,sys,tempfile,subprocess,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from f6_motion import fixture,numeric_skeleton,S
from manifest import Manifest
from motion import camera_intent_worker as C,camera_intent as I
from f_world_record_worker import entries
import policy as PL,gateset as GS
class Tests(unittest.TestCase):
    def fixture(self,h):
        m=Manifest(h/'manifest.json','camera-intent-record')
        P,L,stage=fixture(0);mov,cam,why=S.solve_bundle(stage,{'tall':numeric_skeleton(h,'tall')});self.assertIsNotNone(mov,why)
        def reg(i,k,d,parents=()):
            p=h/(i+'.json');p.write_bytes(C.W.canon(d));m.register(i,k,p.name,parents=parents)
        reg('source','data',P['source']);reg('plan','plan-2',P,['source'])
        layout=dict(format='metric-layout-1',basis='rh-yup-m',unit='m',units=C.W.UNITS,source='original diagnostic metric geometry',plan_sha256=m.d['artifacts']['plan']['sha256'],plan_semantic_sha256=P['plan_sha256'],layout=L)
        reg('layout','metric-layout',layout,['plan']);reg('stage','stage',stage,['plan','layout']);reg('motion','motion',mov,['stage']);reg('camera','camera',cam,['plan','stage','motion'])
        return m,['source','plan','layout','stage','motion','camera']
    def test_actual_worker_gate(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();m,ids=self.fixture(h);snap=h/'inputs.json';snap.write_bytes(C.W.canon(entries(m,ids)));folder=h/'out'
            r=subprocess.run([sys.executable,str(ROOT/'motion/camera_intent_worker.py'),'--inputs',str(snap),'--output',str(folder),'--diagnostic'],cwd=ROOT,capture_output=True,text=True,timeout=90)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            p=folder/'camera-intent.json';m.register('intent','camera-intent',str(p.relative_to(h)),ids,draft=True)
            g=GS.run_gates(m,'intent',PL.POLICY,GS.Ctx(ROOT,{},p,m=m,id='intent'));ev=m.verdict('intent','intent')['evidence']
            self.assertEqual(g['intent'],'NEEDS REVIEW',ev);self.assertTrue(any(f['rule']=='CAMI-02' and f['verdict']=='PASS' for f in ev));self.assertTrue(any(f['rule']=='CAMI-03' and f['evidence']['kind']=='declared' for f in ev))
            d=json.loads(p.read_text());d['rows'][0]['authored']['move']='tracking';p.write_bytes(C.W.canon(d));m.register('intent','camera-intent',str(p.relative_to(h)),ids,draft=True)
            self.assertEqual(GS.run_gates(m,'intent',PL.POLICY,GS.Ctx(ROOT,{},p,m=m,id='intent'))['intent'],'FAIL')
    def test_selected_guard_only_refused(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();m,ids=self.fixture(h)
            m.register('camera','camera','camera.json',parents=['stage','motion'],guard_parents=['plan'])
            # plan remains transitive selected via stage, so isolate the
            # source binding itself: cut plan's selected source to guard.
            m.register('plan','plan-2','plan.json',parents=[],guard_parents=['source'])
            with self.assertRaises(ValueError):C.build(entries(m,ids)) # wrong invocation cannot grant authority
            with self.assertRaisesRegex(ValueError,'selected source ancestry|stale'):C.build(entries(m,ids),diagnostic=True)
if __name__=='__main__':unittest.main(verbosity=2)
