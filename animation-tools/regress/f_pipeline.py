"""Shipped-runner dry-run: narrative through generated metric regions and native
motion/camera, finishing department plans. Synthetic unapproved numeric assets;
no artwork/network/render/owner decision. Consumer always remains blocked.
"""
import json, os, sys, tempfile, unittest, subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'motion'),str(R/'plan')]
from f6_metric_layout import contract_fixture
from f6_motion_worker import row,artifact,write,MODEL,SKEL,STAGE,MOTION,ENV
from f6_motion import STORIES
from f6_plan_world import data as world_data
import worker as W

def make_project(h,k,source_text=None):
    # Test author explicitly supplies the setting for the second story; the
    # incomplete original remains a separate negative regression.
    if source_text is None:source_text=STORIES[k] if k==0 else 'A clerk waits by a wooden counter in a room. The clerk looks at a clock.'
    P,_,contract,ss,paths=contract_fixture(k,h,source_text); key=next(iter(ss)); raw=h/'story.txt';raw.write_text(source_text)
    # A real actor-specific numeric fixture, never a production-approved rig.
    # The guide must not be asked to equate fixture-tall with another actor.
    src_rig=Path(paths[key]);rig=json.loads(src_rig.read_text());who=P['characters'][0]['id'];rig['character']=who;src_rig.write_bytes(W.canon(rig)+b'\n')
    contract['actors'][who]['character_id']=who;contract['actors'][who]['skeleton_sha256']=W.sha(src_rig.read_bytes())
    constraint=write(h/'contract-template.json',contract)
    wd=world_data(k,source_text)[2]
    # Source-led named look target, rather than hand-entering coordinates
    # from a previous fixture with different metric prop geometry.
    targets={a['target'] for a in P['actions'] if a['verb'] in ('look','notice') and a['target'] in {p['id'] for p in P['props']}}
    if len(targets)==1:wd['actors'][who][0]['attention']=dict(kind='prop',prop=next(iter(targets)))
    world_template=write(h/'world-template.json',wd); intent=write(h/'audio-intent.json',dict(format='audio-intent-1',narration='wordless',effects=True,reason='explicit diagnostic text-only fixture'))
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
elif mode=='wind-authoring':
 m,s=rd(sys.argv[2]),rd(sys.argv[3])
 def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
 # Explicit calm in the independently authored fixture; no inferred default.
 assert all(x['velocity_mps']==[0,0,0] for x in s['field']['samples'])
 wr(sys.argv[5],dict(format='wind-authoring-1',source='synthetic explicitly authored complete calm field',commit=sys.argv[4],motion_sha256=sha(m),field_sha256=sha(s['field']),events=[],gusts=[],ramps=[]))
elif mode=='world-directives':
 p,s,m=[Path(x) for x in sys.argv[2:5]];d=rd(sys.argv[5]);d['plan_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();d['stage_sha256']=hashlib.sha256(s.read_bytes()).hexdigest()
 M=rd(m)
 for e in d['air']['entities']:
  if e.get('mode')=='tether':
   who=e['anchor']['actor'];joint=e['anchor']['joint'];a=M['samples'][0]['actors'][who]['joints'][joint];b=M['samples'][1]['actors'][who]['joints'][joint]
   e['initial_tip_velocity_mps']=[(y-x)*240 for x,y in zip(a,b)]
 wr(sys.argv[6],d)
elif mode=='copy':Path(sys.argv[3]).write_bytes(Path(sys.argv[2]).read_bytes())
""")
    o=lambda i,k,p:dict(id=i,kind=k,path=p)
    source=dict(id='sources',files=[str(raw),str(constraint),str(world_template),str(src_rig),str(W.MODEL),str(R/'grey3d/run_table.json')],kind='data')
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
      dict(id='world-directives',needs=['sources','plan','stage','motion'],diagnostic=True,run=H+['world-directives','{out}/plan.json','{out}/stage/stage.json','{out}/motion/motion.json',str(world_template),'{stage}/world-directives.json'],makes=[o('world-directives','data','world-directives.json')]),
      dict(id='actor-plan',needs=['plan','stage','motion','world-directives'],diagnostic=True,run=['{py}','world/plan_world.py','--inputs','{inputs}','--plan','plan','--stage',STAGE,'--motion',MOTION,'--directives','world-directives','--emit','actor-state-plan','--output','{stage}/actor-plan','--diagnostic'],makes=[o('actor-plan','actor-state-plan','actor-plan/actor-state-plan.json')]),
      dict(id='air-roster',needs=['plan','stage','motion','world-directives'],diagnostic=True,run=['{py}','world/plan_world.py','--inputs','{inputs}','--plan','plan','--stage',STAGE,'--motion',MOTION,'--directives','world-directives','--emit','air-roster','--output','{stage}/air-roster','--diagnostic'],makes=[o('air-roster','air-roster','air-roster/air-roster.json')]),
      dict(id='air-spec',needs=['plan','stage','motion','world-directives','air-roster'],diagnostic=True,run=['{py}','world/plan_world.py','--inputs','{inputs}','--plan','plan','--stage',STAGE,'--motion',MOTION,'--directives','world-directives','--roster','air-roster','--emit','air-spec','--output','{stage}/air-spec','--diagnostic'],makes=[o('air-spec','air-spec','air-spec/air-spec.json')]),
      dict(id='air-tracks',needs=['stage','motion','air-roster','air-spec'],diagnostic=True,run=['{py}','world/track_worker.py','--inputs','{inputs}','--mode','air','--output','{stage}/air-tracks'],makes=[o('air-tracks','air-tracks','air-tracks/air-tracks.json')]),
      dict(id='wind-authoring',needs=['motion','air-spec'],diagnostic=True,run=H+['wind-authoring','{out}/motion/motion.json','{out}/air-spec/air-spec.json',subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'{stage}/wind-authoring.json'],makes=[o('wind-authoring','data','wind-authoring.json')]),
      dict(id='wind-source',needs=['motion','air-spec','wind-authoring'],diagnostic=True,run=['{py}','world/wind_worker.py','--inputs','{inputs}','--emit','wind-source','--output','{stage}/wind-source'],makes=[o('wind-source','wind-source','wind-source/wind.json')]),
      dict(id='wind-contract',needs=['motion','air-spec','wind-authoring','wind-source'],diagnostic=True,run=['{py}','world/wind_worker.py','--inputs','{inputs}','--emit','wind-contract','--output','{stage}/wind-contract'],makes=[o('wind-contract','wind-contract','wind-contract/wind-contract.json')]),
      dict(id='wind-pin',needs=['motion','air-spec','wind-authoring','wind-source','wind-contract'],diagnostic=True,run=['{py}','world/wind_worker.py','--inputs','{inputs}','--emit','wind-pin','--output','{stage}/wind-pin'],makes=[o('wind-pin','wind-pin','wind-pin/wind-pin.json')]),
      dict(id='wind-field',needs=['motion','air-spec','air-tracks','wind-authoring','wind-source','wind-contract','wind-pin'],diagnostic=True,run=['{py}','world/wind_worker.py','--inputs','{inputs}','--emit','wind-field','--output','{stage}/wind-field'],makes=[o('wind-field','wind-field','wind-field/wind-field.json')]),
      dict(id='camera',needs=['plan','stage','motion'],diagnostic=True,run=worker+['--mode','camera','--stage',STAGE,'--motion',MOTION,'--output','{stage}/camera','--width','160','--height','120'],makes=[o('solved-camera','camera','camera/camera.json'),o('camera-evidence','report','camera/receipt.json')]),
      dict(id='camera-intent',needs=['source','plan','layout','stage','motion','camera'],diagnostic=True,run=['{py}','motion/camera_intent_worker.py','--inputs','{inputs}','--output','{stage}/camera-intent','--diagnostic'],makes=[o('camera-intent','camera-intent','camera-intent/camera-intent.json')]),
      dict(id='actor-visibility',needs=['motion','camera','rig'],diagnostic=True,run=['{py}','world/visibility_worker.py','--inputs','{inputs}','--output','{stage}/actor-visibility'],makes=[o('actor-visibility','actor-visibility','actor-visibility/actor-visibility.json')]),
      dict(id='actor-tracks',needs=['plan','stage','motion','actor-plan','actor-visibility'],diagnostic=True,run=['{py}','world/track_worker.py','--inputs','{inputs}','--mode','actors','--output','{stage}/actor-tracks'],makes=[o('actor-tracks','actor-state-tracks','actor-tracks/actor-state-tracks.json')]),
      dict(id='shots',needs=['plan','stage','motion','audio-intent'],diagnostic=True,run=['{py}','finish/shot_plan.py','--inputs','{inputs}','--output','{stage}/shot-plan'],makes=[o('shots','shot-plan','shot-plan/shots.json')]),
      dict(id='exposure',needs=['motion','shots'],diagnostic=True,run=['{py}','finish/xsheet.py','build','{out}/motion/motion.json','{out}/shot-plan/shots.json','{stage}/xsheet.json'],makes=[o('xsheet','xsheet','xsheet.json')]),
      dict(id='picture',needs=['motion','camera','exposure','rig'],diagnostic=True,run=['{py}','finish/layerplan.py','build','{out}/motion/motion.json','{out}/camera/camera.json','{out}/xsheet.json','{stage}/layerplan.json','160','120','{out}/rig.json'],makes=[o('layerplan','picture-plan','layerplan.json')]),
      dict(id='guides',needs=['stage','motion','camera','exposure','picture','rig'],diagnostic=True,run=['{py}','finish/native_guides.py','--inputs','{inputs}','--output','{stage}/guides','--diagnostic'],makes=[o('guides','native-guides','guides/native-guides.json')]),
      dict(id='sound',needs=['motion','shots','rig','wind-source','wind-contract','wind-pin','wind-field'],diagnostic=True,run=['{py}','finish/soundplan.py','build','{out}/motion/motion.json','{out}/shot-plan/shots.json','{stage}/soundplan.json','{out}/wind-source/wind.json','{out}/wind-pin/wind-pin.json','{out}/wind-contract/wind-contract.json','{out}/rig.json'],makes=[o('soundplan','sound-plan','soundplan.json')]),
      dict(id='prop-record',needs=['plan','stage','motion','actor-plan','actor-tracks','air-roster','air-spec','air-tracks','actor-visibility'],diagnostic=True,run=['{py}','world/record_worker.py','--inputs','{inputs}','--mode','props','--output','{stage}/prop-record','--diagnostic'],makes=[o('prop-continuity','prop-continuity','prop-record/prop-continuity.json')]),
      dict(id='source-effect',needs=['source','plan','stage','motion','actor-plan','actor-tracks','air-roster','air-spec','air-tracks','actor-visibility'],diagnostic=True,run=['{py}','world/record_worker.py','--inputs','{inputs}','--mode','source-state','--output','{stage}/source-effect','--diagnostic'],makes=[o('source-state-effects','source-state-effects','source-effect/source-state-effects.json')]),
      dict(id='production',needs=['picture','sound','actor-tracks','air-tracks','guides','prop-record','source-effect','camera-intent'],run=H+['copy',str(raw),'{stage}/never.txt'],makes=[o('never','data','never.txt')])
    ]
    p=write(h/'project.json',dict(name='generic-story-diagnostic-'+str(k),fps=[24,48,60],source=dict(origin='synthetic regions and fixture skeleton, NOT production-approved'),stages=s))
    return p,h/'out'

def runner(p,out):
    # Full code/data path includes independent numerical guide replay and
    # closure checks; unlike media, this is allowed under build-first hold.
    r=subprocess.run([sys.executable,str(R/'studio/run.py'),str(p),'--out',str(out)],cwd=R,env=ENV,capture_output=True,text=True,timeout=360)
    if not (out/'gate-report.json').is_file():raise AssertionError('runner did not report: '+r.stdout[-2000:]+r.stderr[-3000:])
    return r,json.loads((out/'gate-report.json').read_text()),json.loads((out/'manifest.json').read_text())

class Pipeline(unittest.TestCase):
    def test_missing_place_not_inferred_by_planner_cli(self):
        with tempfile.TemporaryDirectory(prefix='unresolved-source-') as d:
            h=Path(d);source=h/'story.txt';source.write_text(STORIES[1])
            r=subprocess.run([sys.executable,str(R/'plan/planner.py'),'text',str(source),'3',str(h/'plan.json')],cwd=R,env=ENV,capture_output=True,text=True,timeout=40)
            self.assertEqual(r.returncode,3,r.stdout+r.stderr)
            self.assertIn('PLN-03',r.stdout)
    def test_generic_story_through_finishing(self):
        with tempfile.TemporaryDirectory(prefix='f-pipeline-') as d:
            p,out=make_project(Path(d).resolve(),int(os.environ.get("MANHWA_PIPELINE_STORY","0")));r,rep,m=runner(p,out)
            print('STAGES',[(x['stage'],x['state'],x.get('gates')) for x in rep['stages']],flush=True)
            print('GATE FINDINGS',[(v['artifact'],v['gate'],[(f.get('rule'),f.get('observed')) for f in v['evidence'] if f.get('verdict') not in ('PASS','NOT APPLICABLE')][:4]) for v in m['verdicts'] if v['artifact'] in ('plan','metric-layout',STAGE,MOTION,'solved-camera','xsheet','layerplan','soundplan','shots')],flush=True)
            self.assertTrue(rep['release']['blocked']);self.assertNotIn('never',m['artifacts'])
            for sid in ('source','plan','rig','constraints','layout','stage','motion','world-directives','actor-plan','air-roster','air-spec','actor-tracks','air-tracks','wind-authoring','wind-source','wind-contract','wind-pin','wind-field','camera','camera-intent','actor-visibility','shots','exposure','picture','guides','sound','prop-record','source-effect'):
                log=out/'logs'/(sid+'.log');self.assertIn(row(rep,sid)['state'],('RAN','CURRENT'),(sid,row(rep,sid),log.read_text()[-4000:] if log.exists() else '',r.stdout[-4000:],r.stderr[-2000:]))
            for sid,aid,g in [('plan','plan','plan'),('layout','metric-layout','layout'),('motion',MOTION,'temporal'),('motion',MOTION,'export'),('shots','shots','shots'),('exposure','xsheet','xsheet'),('picture','layerplan','layerplan')]:self.assertEqual(row(rep,sid)['gates'][aid][g],'PASS',(sid,g))
            self.assertEqual(row(rep,'actor-tracks')['gates']['actor-tracks']['actor-art'],'NEEDS REVIEW')
            self.assertTrue(any(v['artifact']=='actor-tracks' and v['gate']=='actor-art' and any(f['rule']=='ACT-ART01' and f['verdict']=='PASS' for f in v['evidence']) for v in m['verdicts']))
            self.assertEqual(row(rep,'sound')['gates']['soundplan']['soundplan'],'PASS')
            self.assertEqual(row(rep,'actor-visibility')['gates']['actor-visibility']['visibility'],'NEEDS REVIEW');self.assertTrue(any(v['artifact']=='actor-visibility' and v['gate']=='visibility' and any(f['verdict']=='PASS' for f in v['evidence']) for v in m['verdicts']))
            self.assertEqual(row(rep,'guides')['gates']['guides']['native-guides'],'NEEDS REVIEW');self.assertTrue(any(v['artifact']=='guides' and v['gate']=='native-guides' and any(f['verdict']=='PASS' for f in v['evidence']) for v in m['verdicts']))
            for sid in ('wind-source','wind-contract','wind-pin'):
                self.assertEqual(row(rep,sid)['gates'][sid][sid],'NEEDS REVIEW');self.assertTrue(any(v['artifact']==sid and v['gate']==sid and any(f['verdict']=='PASS' for f in v['evidence']) for v in m['verdicts']))
            self.assertEqual(row(rep,'wind-field')['gates']['wind-field']['physical-wind'],'NEEDS REVIEW');self.assertTrue(any(v['artifact']=='wind-field' and v['gate']=='physical-wind' and any(f['verdict']=='PASS' for f in v['evidence']) for v in m['verdicts']))
            for sid,aid,g in [('actor-plan','actor-plan','plan'),('air-roster','air-roster','roster'),('air-spec','air-spec','spec'),('actor-tracks','actor-tracks','actors'),('air-tracks','air-tracks','air')]:self.assertEqual(row(rep,sid)['gates'][aid][g],'NEEDS REVIEW',(sid,g));self.assertTrue(any(v['artifact']==aid and v['gate']==g and any(f['verdict']=='PASS' for f in v['evidence']) for v in m['verdicts']))
            self.assertTrue(all(m['artifacts'][i]['draft'] for i in ('plan','metric-layout',STAGE,MOTION,'solved-camera','xsheet','layerplan','soundplan')))
            self.assertEqual(artifact(out,m,MOTION)['samples_n'],721)
            self.assertEqual(row(rep,'camera-intent')['gates']['camera-intent']['intent'],'NEEDS REVIEW')
            self.assertEqual(row(rep,'prop-record')['gates']['prop-continuity']['prop-continuity'],'NEEDS REVIEW')
            self.assertEqual(row(rep,'source-effect')['gates']['source-state-effects']['source-state-effects'],'NEEDS REVIEW')
            self.assertEqual(row(rep,'production')['state'],'BLOCKED')
if __name__=='__main__':unittest.main(verbosity=2)
