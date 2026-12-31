"""Shipped-runner dry-run: narrative through generated metric regions and native
motion/camera, finishing department plans. Synthetic unapproved numeric assets;
no artwork/network/render/owner decision. Consumer always remains blocked.
"""
import json, os, sys, tempfile, unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'motion'),str(R/'plan')]
from f6_metric_layout import contract_fixture
from f6_motion_worker import runner,row,artifact,write,MODEL,SKEL,STAGE,MOTION
from f6_motion import STORIES
import worker as W

def make_project(h,k):
    P,_,contract,ss,paths=contract_fixture(k,h); key=next(iter(ss)); raw=h/'story.txt';raw.write_text(STORIES[k])
    constraint=write(h/'contract-template.json',contract); intent=write(h/'audio-intent.json',dict(format='audio-intent-1',narration='wordless',effects=True,reason='explicit diagnostic text-only fixture'))
    src_rig=Path(paths[key])
    helper=h/'helper.py'
    helper.write_text("""import sys,json,hashlib
from pathlib import Path
mode=sys.argv[1]
def rd(p):return json.loads(Path(p).read_text())
def wr(p,d):Path(p).write_text(json.dumps(d,sort_keys=True)+'\\n')
if mode=='source':
 sys.path.insert(0,sys.argv[2]);import story
 wr(sys.argv[4],story.text_source(Path(sys.argv[3]).read_text(),'typed story'))
elif mode=='constraints':
 p=Path(sys.argv[2]);c=rd(sys.argv[3]);c['plan_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();c['plan_semantic_sha256']=rd(p)['plan_sha256'];wr(sys.argv[4],c)
elif mode=='copy':Path(sys.argv[3]).write_bytes(Path(sys.argv[2]).read_bytes())
""")
    o=lambda i,k,p:dict(id=i,kind=k,path=p)
    source=dict(id='sources',files=[str(raw),str(constraint),str(src_rig),str(W.MODEL),str(R/'grey3d/run_table.json')],kind='data')
    H=['{py}',str(helper)]
    worker=['{py}','motion/worker.py','--inputs','{inputs}','--diagnostic']
    s=[
      source,dict(id='audio-intent',files=[str(intent)],kind='audio-intent'),
      dict(id='source',needs=['sources'],diagnostic=True,run=H+['source',str(R/'plan'),str(raw),'{stage}/story-source.json'],makes=[o('story-source','data','story-source.json')]),
      dict(id='plan',needs=['source'],diagnostic=True,run=['{py}','plan/planner.py','text',str(raw),'3','{stage}/plan.json'],makes=[o('plan','plan-2','plan.json'),o('reading-note','report','plan.json.reading.txt')]),
      dict(id='rig',needs=['sources'],diagnostic=True,run=H+['copy',str(src_rig),'{stage}/rig.json'],makes=[o(SKEL,'skeleton','rig.json')]),
      dict(id='constraints',needs=['plan','sources'],diagnostic=True,run=H+['constraints','{out}/plan.json',str(constraint),'{stage}/metric-constraints.json'],makes=[o('metric-constraints','data','metric-constraints.json')]),
      dict(id='layout',needs=['plan','rig','constraints'],diagnostic=True,run=['{py}','motion/layout.py','--inputs','{inputs}','--plan','plan','--constraints','metric-constraints','--skeleton',key+'='+SKEL,'--output','{stage}/layout','--diagnostic'],makes=[o('metric-layout','metric-layout','layout/layout.json'),o('layout-evidence','report','layout/receipt.json')]),
      dict(id='stage',needs=['plan','layout'],diagnostic=True,run=worker+['--mode','stage','--plan','plan','--layout','metric-layout','--output','{stage}/stage'],makes=[o(STAGE,'stage','stage/stage.json'),o('stage-evidence','report','stage/receipt.json')]),
      dict(id='motion',needs=['sources','plan','rig','layout','stage'],diagnostic=True,run=worker+['--mode','motion','--plan','plan','--layout','metric-layout','--stage',STAGE,'--skeleton',key+'='+SKEL,'--model',MODEL,'--output','{stage}/motion'],makes=[o(MOTION,'motion','motion/motion.json'),o('motion-evidence','report','motion/receipt.json')]),
      dict(id='camera',needs=['plan','stage','motion'],diagnostic=True,run=worker+['--mode','camera','--stage',STAGE,'--motion',MOTION,'--output','{stage}/camera','--width','160','--height','120'],makes=[o('solved-camera','camera','camera/camera.json'),o('camera-evidence','report','camera/receipt.json')]),
      dict(id='shots',needs=['plan','stage','motion','audio-intent'],diagnostic=True,run=['{py}','finish/shot_plan.py','--inputs','{inputs}','--output','{stage}/shot-plan'],makes=[o('shots','shot-plan','shot-plan/shots.json')]),
      dict(id='exposure',needs=['motion','shots'],diagnostic=True,run=['{py}','finish/xsheet.py','build','{out}/motion/motion.json','{out}/shot-plan/shots.json','{stage}/xsheet.json'],makes=[o('xsheet','xsheet','xsheet.json')]),
      dict(id='picture',needs=['motion','camera','exposure','rig'],diagnostic=True,run=['{py}','finish/layerplan.py','build','{out}/motion/motion.json','{out}/camera/camera.json','{out}/xsheet.json','{stage}/layerplan.json','160','120','{out}/rig.json'],makes=[o('layerplan','picture-plan','layerplan.json')]),
      dict(id='sound',needs=['motion','shots','rig'],diagnostic=True,run=['{py}','finish/soundplan.py','build','{out}/motion/motion.json','{out}/shot-plan/shots.json','{stage}/soundplan.json','{out}/rig.json'],makes=[o('soundplan','sound-plan','soundplan.json')]),
      dict(id='production',needs=['picture','sound'],run=H+['copy',str(raw),'{stage}/never.txt'],makes=[o('never','data','never.txt')])
    ]
    p=write(h/'project.json',dict(name='generic-story-diagnostic-'+str(k),fps=[24,48,60],source=dict(origin='synthetic regions and fixture skeleton, NOT production-approved'),stages=s))
    return p,h/'out'

class Pipeline(unittest.TestCase):
    def test_generic_story_through_finishing(self):
        with tempfile.TemporaryDirectory(prefix='f-pipeline-') as d:
            p,out=make_project(Path(d),0);r,rep,m=runner(p,out)
            print('STAGES',[(x['stage'],x['state'],x.get('gates')) for x in rep['stages']],flush=True)
            print('GATE FINDINGS',[(v['artifact'],v['gate'],[(f.get('rule'),f.get('observed')) for f in v['evidence'] if f.get('verdict') not in ('PASS','NOT APPLICABLE')][:4]) for v in m['verdicts'] if v['artifact'] in ('plan','metric-layout',STAGE,MOTION,'solved-camera','xsheet','layerplan','soundplan','shots')],flush=True)
            self.assertTrue(rep['release']['blocked']);self.assertNotIn('never',m['artifacts'])
            for sid in ('source','plan','rig','constraints','layout','stage','motion','camera','shots','exposure','picture','sound'):
                log=out/'logs'/(sid+'.log');self.assertIn(row(rep,sid)['state'],('RAN','CURRENT'),(sid,row(rep,sid),log.read_text()[-4000:] if log.exists() else '',r.stdout[-4000:],r.stderr[-2000:]))
            for sid,aid,g in [('plan','plan','plan'),('layout','metric-layout','layout'),('motion',MOTION,'temporal'),('motion',MOTION,'export'),('shots','shots','shots'),('exposure','xsheet','xsheet'),('picture','layerplan','layerplan')]:self.assertEqual(row(rep,sid)['gates'][aid][g],'PASS',(sid,g))
            self.assertEqual(row(rep,'sound')['gates']['soundplan']['soundplan'],'NEEDS REVIEW')
            self.assertTrue(all(m['artifacts'][i]['draft'] for i in ('plan','metric-layout',STAGE,MOTION,'solved-camera','xsheet','layerplan','soundplan')))
            self.assertEqual(artifact(out,m,MOTION)['samples_n'],721)
            self.assertEqual(row(rep,'production')['state'],'BLOCKED')
if __name__=='__main__':unittest.main(verbosity=2)
