"""Actual ordinary source -> native passive support -> independent proof; data only."""
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'motion')]
from regress.f6_passive_support_native import fixture
from studio import project_factory as F,department_graph as DG
from motion import worker as W,passive_support_record as H
from regress.f6_motion_worker import row,artifact,ENV
import gateset as GS,policy as PL,run as RUN
from studio import production_contract as PC,studio_app as APP
from manifest import Manifest

def make(root,k):
    p,raw,C,ss,rig,claim=fixture(root,k);key,path=next(iter(rig.items()));path=Path(path)
    from motion import layout as ML
    layout_data=ML.generate(raw,C,ss)
    def put(name,b):
        f=root/name;f.write_bytes(b if isinstance(b,bytes) else W.canon(b));return dict(path=str(f),sha256=W.sha(f.read_bytes()))
    src=put('story.txt',' '.join(u['text'] for u in p['source']['units']).encode());plan=put('plan.json',raw);layout=put('layout.json',layout_data)
    spec=dict(format=F.FORMAT,name='passive-route-'+str(k),source=dict(format='typed-text',ref=src),plan=plan,metric_layout=layout,skeletons={key:dict(rig=dict(path=str(path),sha256=W.sha(path.read_bytes())))},fps=[24,48,60],width=160,height=120,sensor_width_mm=36.)
    b=F.canon(spec);P=F.create(b,F.sha(b),root)['project'];cut=next(i for i,x in enumerate(P['stages']) if x['id']==H.KIND);P['stages']=P['stages'][:cut+1]
    # A real non-diagnostic data consumer must never run: point physics is
    # intentionally unapproved. The command, if reached erroneously, would
    # produce only inert JSON, not media.
    worker=root/'consumer.py';worker.write_text('import sys\nfrom pathlib import Path\nPath(sys.argv[1]).write_text("{}")\n')
    P['stages'].append(dict(id='blocked-consumer',department='motion',needs=['motion',H.KIND],run=['{py}',str(worker),'{stage}/forbidden.json'],makes=[dict(id='forbidden',kind='data',path='forbidden.json')]))
    project=root/'project.json';project.write_bytes(F.canon(P));return project,root/'out',P
class Tests(unittest.TestCase):
    def test_actual_ordinary_two_passive_routes_and_holds(self):
        with tempfile.TemporaryDirectory() as td:
            for k in (0,1):
                root=Path(td).resolve()/str(k);root.mkdir();project,out,P=make(root,k)
                proc=subprocess.run([sys.executable,str(R/'studio/run.py'),str(project),'--out',str(out)],cwd=R,env=ENV,capture_output=True,text=True,timeout=1800)
                self.assertTrue((out/'gate-report.json').is_file(),proc.stdout[-3000:]+proc.stderr[-3000:]);rep=json.loads((out/'gate-report.json').read_text());m=json.loads((out/'manifest.json').read_text())
                for sid in ('metric-layout','stage','motion',H.KIND):
                    sr=row(rep,sid);self.assertIn(sr['state'],('RAN','CURRENT'),(sr,proc.stderr[-1000:],((out/'logs'/f'{sid}.log').read_text()[-2000:] if (out/'logs'/f'{sid}.log').is_file() else '')))
                self.assertEqual(row(rep,H.KIND)['gates'][H.KIND]['passive-support'],'PASS');q=artifact(out,m,H.KIND);self.assertFalse(q['production_eligible']);self.assertTrue(m['artifacts'][H.KIND]['draft']);self.assertEqual(q['original_F3_failures'],0)
                measured=next(iter(q['measurements'].values()));self.assertTrue(measured['actor_free']);self.assertFalse(measured['production_eligible']);self.assertEqual(measured['native_i'][0],0)
                self.assertTrue(rep['release']['blocked']);self.assertEqual(row(rep,'blocked-consumer')['state'],'BLOCKED');self.assertTrue(any('PASSIVE SUPPORT SOURCE HOLD' in s for s in row(rep,'blocked-consumer')['why']));self.assertNotIn('forbidden',m['artifacts'])
                print('ordinary exact source passive support',k,measured['source_support'],measured['surface'],row(rep,H.KIND)['gates'][H.KIND],flush=True)
    def test_exact_department_graph_and_policy(self):
        self.assertEqual(PL.POLICY['gates'][H.KIND]['passive-support'],H.RULES);self.assertEqual(GS.ROUTES[H.KIND]['passive-support'][0],H.gate);self.assertNotIn(H.KIND,RUN.MEDIA_MODES)
        for source in ('typed-text','chapter-package'):
            q=PC.requirements(source,'wordless',['first','second'],[24,48,60],character_mode='native-generated');self.assertEqual(q[H.KIND].mode,'diagnostic');self.assertNotIn(H.KIND,q['motion'].direct)
        with tempfile.TemporaryDirectory() as td:
            home=Path(td).resolve();p={'name':'diagnostic-passive-graph','fps':[24,48,60],'stages':[]}
            for i,k in [('plan','plan-2'),('layout','metric-layout'),('stage','stage'),('motion','motion'),('rig','skeleton')]:p['stages'].append(dict(id=i,department='motion',needs=[],run=['{py}','motion/worker.py','{inputs}','{stage}'],makes=[dict(id=i,kind=k,path=i+'.json')],diagnostic=True))
            p['stages'].append(dict(id='model',department='motion',files=[str(home/'model.json')],kind='data'));q=dict(id='proof',mode=H.KIND,needs=['plan','layout','stage','motion','rig','model'],inputs=['plan','layout','stage','motion','rig','src:model.json'],params={'output_id':'proof'})
            z=DG.extend(p,[q],home)['project']['stages'][-1];self.assertTrue(z['diagnostic']);self.assertEqual(z['run'],['{py}','motion/passive_support_record.py','--inputs','{inputs}','--output','{stage}/proof','--diagnostic']);self.assertEqual(z['makes'][0]['kind'],H.KIND)
            with self.assertRaises(ValueError):DG.extend(p,[dict(q,inputs=[i for i in q['inputs'] if i!='rig'])],home)
            # Exact source/operator command, malformed path/kind/diagnostic refused.
            self.assertTrue(APP.verify_data_graph({'stages':[z]}))
            for changed in (dict(z,diagnostic=False),dict(z,run=z['run']+['--foreign']),dict(z,makes=[dict(z['makes'][0],kind='data')])):
                with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[changed]})
if __name__=='__main__':unittest.main(verbosity=2)
