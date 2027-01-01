"""Actual immutable source-only capability worker, no media."""
import sys,tempfile,subprocess,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from manifest import Manifest
from studio import capability_record as C
from motion import worker as W
from f_world_record_worker import entries
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    def fixture(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);h=Path(t.name).resolve();m=Manifest(h/'manifest.json','fixture');f=h/'source.txt';f.write_text('In a garden, a gardener walks. The gardener stops.');m.register('source','data',f.name);return m,h
    def test_worker_actual_gate(self):
        m,h=self.fixture();snap=h/'inputs.json';snap.write_bytes(W.canon(entries(m,['source'])));out=h/'out';r=subprocess.run([sys.executable,str(ROOT/'studio/capability_record.py'),'--inputs',str(snap),'--source','source','--mode','typed-text','--output',str(out),'--diagnostic'],cwd=ROOT,capture_output=True,text=True,timeout=90)
        self.assertEqual(r.returncode,0,r.stderr+r.stdout);p=out/'capability.json';m.register('cap',C.KIND,str(p.relative_to(h)),parents=['source'],draft=True)
        self.assertEqual(GS.run_gates(m,'cap',PL.POLICY,GS.Ctx(ROOT,{},p,m=m,id='cap'))['inventory'],'NEEDS REVIEW')
        self.assertTrue(any(x['verdict']=='PASS' for x in m.verdict('cap','inventory')['evidence']))
    def test_foreign_or_tampered(self):
        m,h=self.fixture();d=C.derive(entries(m,['source']),'source','typed-text');p=h/'cap.json';d['report']['production_ready']=True;p.write_bytes(W.canon(d));m.register('cap',C.KIND,p.name,parents=['source'],draft=True)
        self.assertEqual(GS.run_gates(m,'cap',PL.POLICY,GS.Ctx(ROOT,{},p,m=m,id='cap'))['inventory'],'FAIL')
        d=C.derive(entries(m,['source']),'source','typed-text');p.write_bytes(W.canon(d));m.register('cap',C.KIND,p.name,guard_parents=['source'],draft=True)
        self.assertEqual(GS.run_gates(m,'cap',PL.POLICY,GS.Ctx(ROOT,{},p,m=m,id='cap'))['inventory'],'FAIL')
    def test_registered_action_envelope_exact_stage_and_edited_report(self):
        from plan import planner,story
        from motion import approved_native as AN
        m,h=self.fixture();text='A clerk waits in a room.';m.file('source').write_text(text);m.register('source','data',m.file('source').name)
        P=planner.make(story.text_source(text),delivery_rates=(24,48,60));who=P['characters'][0]['id'];surf=P['places'][0]['surfaces'][0]['id'];a=P['actions'][0];i,j=[x*10 for x in P['timing']['actions'][a['id']]['f']]
        L=dict(people={who:dict(skeleton='numeric',at=[0,0],surface=surf,facing=0)},surfaces={surf:dict(object='surface',friction=dict(value=.8,source='synthetic fixture'),local=[[-5,0,-5],[-5,0,5],[5,0,5],[5,0,-5]])},objects=[dict(id='surface',static=True,p=[0,0,0],q=[1,0,0,0])],requests={a['id']:dict(motion_phases=dict(breathe=[i,j]))})
        S=AN.stage_scope(P,dict(layout=L))
        for i,k,d,parents in [('plan','plan-2',P,['source']),('stage','stage',S,['plan'])]:
            path=h/(i+'.json');path.write_bytes(W.canon(d));m.register(i,k,path.name,parents=parents,draft=True)
        ids=['source','plan','stage'];d=C.derive(entries(m,ids),'source','typed-text','plan','stage');report=d['report']['ordinary_action_envelope'];self.assertTrue(any(x['ordinary_status']=='CONDITIONAL_EXACT_REQUEST' for x in report['actions']));self.assertFalse(report['production_ready'])
        p=h/'cap.json';p.write_bytes(W.canon(d));m.register('cap',C.KIND,p.name,parents=ids,draft=True);ctx=GS.Ctx(ROOT,{},p,m=m,id='cap')
        self.assertEqual(GS.run_gates(m,'cap',PL.POLICY,ctx)['inventory'],'NEEDS REVIEW')
        d['report']['ordinary_action_envelope']['physical_motion_verified']=True;p.write_bytes(W.canon(d));m.register('cap',C.KIND,p.name,parents=ids,draft=True)
        self.assertEqual(GS.run_gates(m,'cap',PL.POLICY,ctx)['inventory'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
