"""Actual ordinary project factory and typed BINDING2 seat-down run (no media)."""
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'motion')]
from f6_seat_down_source import fixture
from studio import project_factory as F
from motion import worker as W
from f6_motion_worker import row,artifact,ENV
def make(root):
    p,L,path,a=fixture(root,0)
    def put(name,b):
        f=root/name;f.write_bytes(b if isinstance(b,bytes) else W.canon(b));return dict(path=str(f),sha256=W.sha(f.read_bytes()))
    source=put('story.txt',' '.join(u['text'] for u in p['source']['units']).encode())
    plan=put('plan.json',W.canon(p));layout=put('layout.json',dict(format=W.LAYOUT,basis='rh-yup-m',unit='m',units=W.UNITS,source='authored independent numeric chair/seat/floor geometry',plan_sha256=plan['sha256'],plan_semantic_sha256=p['plan_sha256'],layout=L))
    spec=dict(format=F.FORMAT,name='seat-down-source-diagnostic',source=dict(format='typed-text',ref=source),plan=plan,metric_layout=layout,skeletons={'tall':dict(rig=dict(path=str(path),sha256=W.sha(path.read_bytes())))},fps=[24,48,60],width=160,height=120,sensor_width_mm=36.)
    b=F.canon(spec);P=F.create(b,F.sha(b),root)['project']
    cut=next(i for i,x in enumerate(P['stages']) if x['id']=='camera');P['stages']=P['stages'][:cut+1]
    project=root/'project.json';project.write_bytes(F.canon(P));return project,root/'out'
def run(project,out):
    proc=subprocess.run([sys.executable,str(R/'studio/run.py'),str(project),'--out',str(out)],cwd=R,env=ENV,capture_output=True,text=True,timeout=1200)
    assert (out/'gate-report.json').is_file(),proc.stdout[-2000:]+proc.stderr[-2000:]
    return proc,json.loads((out/'gate-report.json').read_text()),json.loads((out/'manifest.json').read_text())
class Tests(unittest.TestCase):
    def test_registered_binding2_source_seat_down(self):
        with tempfile.TemporaryDirectory() as t:
            p,out=make(Path(t).resolve());proc,rep,m=run(p,out)
            for sid in ('metric-layout','stage','motion','camera'):
                sr=row(rep,sid);self.assertIn(sr['state'],('RAN','CURRENT'),(sr,proc.stdout[-1000:],proc.stderr[-1000:],((out/'logs'/f'{sid}.log').read_text()[-2000:] if (out/'logs'/f'{sid}.log').is_file() else '')))
            print('registered seat-down',[(x['stage'],x['state'],x['gates']) for x in rep['stages']],flush=True)
            M=artifact(out,m,'motion');report=M['solver']['supported_posture_report'];self.assertTrue(report['usable']);self.assertEqual(report['seat_bearing_start_i'],610)
            self.assertFalse(report['strict_f3_failures']);self.assertTrue(M['solver']['diagnostic_only']);self.assertTrue(rep['release']['blocked'])
            for g in ('temporal','support','grasp'):self.assertNotEqual(row(rep,'motion')['gates']['motion'][g],'FAIL')
            self.assertTrue(m['artifacts']['motion']['draft'])
if __name__=='__main__':unittest.main(verbosity=2)
