"""Actual ordinary typed source->motion->independent elevated-step proof.
No media, only synthetic calibrated contact. Current proof cannot authorize
production or replace real independent owner material calibration.
"""
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'motion')]
from f6_stair_descent import fixture
from studio import project_factory as F
from motion import worker as W,elevated_step_record as E
from f6_motion_worker import row,artifact,ENV
from manifest import Manifest
import gateset as GS,policy as PL
def make(root):
    p,L,rig,A=fixture(root,0);who=A[0]['actor']
    def put(name,b):
        f=root/name;f.write_bytes(b if isinstance(b,bytes) else W.canon(b));return dict(path=str(f),sha256=W.sha(f.read_bytes()))
    source=put('story.txt',' '.join(u['text'] for u in p['source']['units']).encode())
    plan=put('plan.json',W.canon(p));layout=put('layout.json',dict(format=W.LAYOUT,basis='rh-yup-m',unit='m',units=W.UNITS,source='exact authored synthetic finite material step geometry',plan_sha256=plan['sha256'],plan_semantic_sha256=p['plan_sha256'],layout=L))
    path=Path(rig);spec=dict(format=F.FORMAT,name='descending-stair-source-diagnostic',source=dict(format='typed-text',ref=source),plan=plan,metric_layout=layout,skeletons={'tall':dict(rig=dict(path=str(path),sha256=W.sha(path.read_bytes())))},fps=[24,48,60],width=160,height=120,sensor_width_mm=36.)
    b=F.canon(spec);P=F.create(b,F.sha(b),root)['project'];cut=next(i for i,x in enumerate(P['stages']) if x['id']=='camera');P['stages']=P['stages'][:cut+1]
    project=root/'project.json';project.write_bytes(F.canon(P));return project,root/'out',P
def run(project,out):
    proc=subprocess.run([sys.executable,str(R/'studio/run.py'),str(project),'--out',str(out)],cwd=R,env=ENV,capture_output=True,text=True,timeout=1800)
    assert (out/'gate-report.json').is_file(),proc.stdout[-2000:]+proc.stderr[-2000:]
    return proc,json.loads((out/'gate-report.json').read_text()),json.loads((out/'manifest.json').read_text())
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name).resolve();c.p,c.out,c.P=make(c.root);c.proc,c.rep,c.m=run(c.p,c.out)
        print('ordinary stair descent heel-off',[(v['stage'],v['state'],v['gates']) for v in c.rep['stages']],flush=True)
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_registered_descending_proof(self):
        for sid in ('metric-layout','stage','motion','elevated-step-proof','camera'):
            sr=row(self.rep,sid);self.assertIn(sr['state'],('RAN','CURRENT'),(sr,self.proc.stdout[-1000:],self.proc.stderr[-1000:],((self.out/'logs'/f'{sid}.log').read_text()[-2000:] if (self.out/'logs'/f'{sid}.log').is_file() else '')))
        a=artifact(self.out,self.m,E.KIND);self.assertEqual(row(self.rep,E.KIND)['gates'][E.KIND]['elevated-step'],'PASS');self.assertFalse(a['production_eligible']);self.assertEqual(a['source_authority'],'UNVERIFIED')
        self.assertEqual(a['original_failures'],0);self.assertEqual(a['motion_sha256'],self.m['artifacts']['motion']['sha256']);self.assertEqual(a['actual_landings']['a02']['landing'],400);self.assertEqual(a['actual_landings']['a03']['landing'],780);self.assertTrue(all(v['heel_roll']['max_toe_load_N']>0 and v['direction']=='down' for v in a['wrench'].values()));self.assertGreater(a['wrench']['a03']['loads'][-1]['terminal_toe_N'],0.)
        self.assertTrue(self.m['artifacts']['motion']['draft']);self.assertTrue(self.rep['release']['blocked']);self.assertIn(E.KIND,{p['id'] for p in self.m['artifacts']['camera']['parents']})
    def test_guard_only_descent_proof_refused(self):
        m=Manifest(self.out/'manifest.json',project=self.P['name'])
        first=E.production_hold(m,['motion'],['native-guides']);self.assertTrue(first);self.assertIn('no current exact',first[0]['detail'])
        second=E.production_hold(m,['motion',E.KIND],['native-guides']);self.assertTrue(second);self.assertIn('owner',second[0]['detail'])
        a=m.d['artifacts'][E.KIND];ids=[p['id'] for p in a['parents']];rig=next(i for i in ids if m.d['artifacts'][i]['kind']=='skeleton')
        m.register(E.KIND,E.KIND,a['path'],parents=[i for i in ids if i!=rig],guard_parents=[rig,*[p['id'] for p in a.get('guard_parents',[])]],draft=True)
        v=GS.run_gates(m,E.KIND,PL.POLICY,GS.Ctx(R,self.P,m.file(E.KIND),m=m,id=E.KIND));self.assertEqual(v['elevated-step'],'FAIL')
        self.assertIn('no current exact',E.production_hold(m,['motion',E.KIND],['native-guides'])[0]['detail'])
if __name__=='__main__':unittest.main(verbosity=2)
