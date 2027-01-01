"""Actual ordinary stage/motion registration of two target-turn stories."""
import json,sys,tempfile,subprocess,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from motion import worker as W,grounded_turn as GT
from regress.f6_grounded_turn import fixture
from regress.f6_motion_worker import write,layout_doc,row,artifact,ENV
def project(root,k):
    p,L,st,rigs,a=fixture(root,k);key,rig=next(iter(rigs.items()));rig=Path(rig)
    pp=write(root/'plan.json',p);lp=write(root/'layout.json',layout_doc(p,pp.read_bytes(),L))
    copier=root/'copy_fixture.py';copier.write_text('import sys\nfrom pathlib import Path\np=Path(sys.argv[2]);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(Path(sys.argv[1]).read_bytes())\n')
    def typed(id,kind,file,needs,inputs):return dict(id=id,needs=needs,inputs=inputs,diagnostic=True,run=['{py}',str(copier),str(file),'{stage}/'+id+'/value.json'],makes=[dict(id=id,kind=kind,path=id+'/value.json')])
    mid='src:world/anatomical_segment_model_v1.json';rid='src:'+rig.name
    stages=[dict(id='sources',files=[str(v) for v in (pp,lp,rig,W.MODEL)],kind='data'),typed('typed-plan','plan-2',pp,['sources'],['src:plan.json']),typed('typed-layout','metric-layout',lp,['sources','typed-plan'],['src:layout.json','typed-plan']),typed('typed-rig','skeleton',rig,['sources'],[rid])]
    base=['{py}','motion/worker.py','--inputs','{inputs}'];args=['--plan','typed-plan','--layout','typed-layout']
    stages.extend([dict(id='stage',needs=['typed-plan','typed-layout'],inputs=['typed-plan','typed-layout'],diagnostic=True,timeout=900,run=base+['--mode','stage']+args+['--output','{stage}/stage','--diagnostic'],makes=[dict(id='solved-stage',kind='stage',path='stage/stage.json'),dict(id='stage-report',kind='report',path='stage/receipt.json')]),dict(id='motion',needs=['sources','typed-plan','typed-layout','typed-rig','stage'],inputs=['typed-plan','typed-layout','typed-rig','solved-stage',mid],diagnostic=True,timeout=900,run=base+['--mode','motion','--stage','solved-stage']+args+['--model',mid,'--skeleton',key+'=typed-rig','--output','{stage}/motion','--diagnostic'],makes=[dict(id='solved-motion',kind='motion',path='motion/motion.json'),dict(id='motion-report',kind='report',path='motion/receipt.json')])])
    return write(root/'project.json',dict(name='grounded-turn-'+str(k),fps=[24,48,60],source=dict(origin='independent synthetic target/rig metric calibration only'),stages=stages)),root/'out',a
class Tests(unittest.TestCase):
    def test_actual_ordinary_registered_source_stage_motion(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                h=Path(d).resolve()/str(k);h.mkdir();p,o,a=project(h,k)
                r=subprocess.run([sys.executable,str(R/'studio/run.py'),str(p),'--out',str(o)],cwd=R,env=ENV,capture_output=True,text=True,timeout=1200)
                rep=json.loads((o/'gate-report.json').read_text());m=json.loads((o/'manifest.json').read_text());print('actual ordinary turn',k,[(v['stage'],v['state'],v['gates']) for v in rep['stages']],flush=True)
                s=row(rep,'motion');self.assertIn(s['state'],('RAN','CURRENT'),(r.stdout[-1200:],r.stderr[-1200:],s));self.assertTrue(rep['release']['blocked']);self.assertTrue(m['artifacts']['solved-motion']['draft'])
                M=artifact(o,m,'solved-motion');self.assertEqual(M['solver']['independent_native_checks']['failed'],0);w=M['solver']['grounded_target_turn_witness'][a['id']]
                self.assertFalse(w['production_eligible']);self.assertEqual(w['source_effect_i'],390);self.assertLess(w['effect_target_error_deg'],2)
                self.assertTrue(any(v['verdict']=='PASS' for v in w['material_foot_witness']))
                self.assertNotEqual(s['gates']['solved-motion']['support'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
