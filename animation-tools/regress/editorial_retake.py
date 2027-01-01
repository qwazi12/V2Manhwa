"""Ordinary runner retake: move a shared-grid cut, source/timing held fixed.
Synthetic word/audio-identity metadata only; no actual audio, media or approval.
"""
import copy,json,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from motion import worker as W
from narration import align as AL
from plan import schema as X
from f5_narration_plan_timing import fixture,compile,rat,span
from f6_motion import fixture as native_fixture
from f6_motion_worker import runner,row,layout_doc
from manifest import Manifest
def moved_cut(a):
    b=copy.deepcopy(a);f=500;t=Fraction(f,240);end=1200
    for n,(x,y) in enumerate(((0,f),(f,end))):
        s=b['shots'][n];s['native_range']=[x,y];s['time']=span(Fraction(x,240),Fraction(y,240));s['duration']=rat(Fraction(y-x,240));b['beats'][n]['native_range']=[x,y]
        for r in (24,48,60):
            step=240//r;z=s['exposure_requests'][str(r)];z['frame_range']=[x//step,y//step];z['frames']=(y-x)//step
    b['silence_obligations'][1]['time'][1]=rat(t);b['silence_obligations'][2]['time'][0]=rat(t)
    return b
class Tests(unittest.TestCase):
    def test_actual_two_cut_retake_and_source_reuse(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();out=root/'out';p,a=fixture();b=moved_cut(a)
            self.assertEqual(a['words'],b['words']);self.assertEqual(a['input_sha256'],b['input_sha256']);self.assertEqual(a['duration'],b['duration'])
            stable=root/'audio-clock.json';stable.write_bytes(W.canon({'source_audio_sha256':a['input_sha256']['audio'],'duration':a['duration'],'words':a['words'],'authority':'synthetic metadata only, no audio exists'}))
            raw=root/'original-plan.json';raw.write_bytes(X.canon(p).encode());source=root/'story-source.json';source.write_bytes(W.canon(p['source']))
            align=root/'alignment.json';layout=root/'layout.json';project=root/'project.json'
            _,L,_=native_fixture(0,'In a shop, a clerk walks. The clerk stops.')
            # Exact same authored numeric geometry across both cut revisions.
            g0=W.sha(W.canon(L))
            static_stage=dict(id='static',kind='data',files=[str(raw),str(source),str(stable)])
            stable_stage=dict(id='source-identity',needs=['static'],diagnostic=True,retries=0,run=['{py}','-c','import pathlib,sys;pathlib.Path(sys.argv[2]).write_bytes(pathlib.Path(sys.argv[1]).read_bytes())',str(stable),'{stage}/identity.json'],makes=[dict(id='identity-proof',kind='data',path='identity.json')])
            def run_one(timing):
                align.write_bytes(AL.canonical(timing));q,receipt=compile(p,timing)
                layout.write_bytes(W.canon(layout_doc(q,X.canon(q).encode(),L))+b'\n')
                retime=dict(id='retime',needs=['static','edit'],diagnostic=True,retries=0,run=['{py}','narration/plan_timing.py','--plan',str(raw),'--alignment',str(align),'--plan-sha',W.sha(raw.read_bytes()),'--alignment-sha',W.sha(align.read_bytes()),'--source-sha',p['source']['sha256'],'--out','{stage}/retimed.json','--receipt','{stage}/retime-receipt.json'],makes=[dict(id='retimed',kind='plan-2',path='retimed.json'),dict(id='retime-receipt',kind='report',path='retime-receipt.json')])
                stage=dict(id='layout-stage',needs=['retime','edit'],diagnostic=True,retries=0,run=['{py}','motion/worker.py','--inputs','{inputs}','--mode','stage','--plan','retimed','--layout','src:layout.json','--output','{stage}/stage','--diagnostic'],makes=[dict(id='native-stage',kind='stage',path='stage/stage.json'),dict(id='native-stage-receipt',kind='report',path='stage/receipt.json')])
                project.write_bytes(W.canon(dict(name='editorial retake fixture',fps=[24,48,60],stages=[static_stage,stable_stage,dict(id='edit',kind='data',files=[str(align),str(layout)]),retime,stage]))+b'\n')
                r,rep,m=runner(project,out);self.assertTrue(rep['release']['blocked'])
                self.assertIn(row(rep,'retime')['state'],('RAN','CURRENT'),row(rep,'retime'))
                self.assertIn(row(rep,'layout-stage')['state'],('RAN','CURRENT'),(row(rep,'layout-stage'),r.stderr[-500:]))
                return rep,m,json.loads((out/m['artifacts']['native-stage']['path']).read_bytes())
            first,m0,s0=run_one(a);self.assertEqual(s0['shots'][0]['i'],[0,480])
            second,m1,s1=run_one(b);self.assertEqual(s1['shots'][0]['i'],[0,500]);self.assertEqual(s0['samples_n'],s1['samples_n'])
            self.assertEqual(W.sha(W.canon(L)),g0)
            self.assertEqual(row(second,'source-identity')['state'],'CURRENT')
            for i in ('src:audio-clock.json','src:story-source.json','identity-proof'):
                self.assertEqual(m0['artifacts'][i]['fp'],m1['artifacts'][i]['fp'])
            for i in ('retimed','retime-receipt','native-stage','native-stage-receipt'):
                self.assertGreater(m1['artifacts'][i]['version'],m0['artifacts'][i]['version'])
                self.assertNotEqual(m0['artifacts'][i]['fp'],m1['artifacts'][i]['fp'])
            m=Manifest(out/'manifest.json',project='editorial retake fixture')
            # Old draft rows cannot authorize the new retimed plan; actual
            # current artifact carries a new version and remains blocked.
            self.assertTrue(m.d['artifacts']['retimed']['draft'])
            current=m.verdict('retimed','plan')
            if current:self.assertEqual(current['version'],m1['artifacts']['retimed']['version'])
            self.assertTrue(second['release']['blocked'])
            from studio import retake_report as RET
            report=RET.delta(m0,m1,first,second)
            by={x['stage']:x for x in report['stages']}
            self.assertEqual(by['source-identity']['classification'],'REUSED_CURRENT_RECEIPT')
            self.assertEqual(by['retime']['classification'],'RECOMPUTED')
            self.assertEqual(by['layout-stage']['classification'],'RECOMPUTED')
            self.assertTrue(any(x['artifact']=='retimed' for x in report['stale_prior_reviews']))
            self.assertFalse(report['release_authorized'])
if __name__=='__main__':unittest.main()
