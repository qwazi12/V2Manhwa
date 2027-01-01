"""Actual ordinary registered diagnostic world source→native state graph.
No images/audio/models; two unrelated hand-authored metric/source fixtures.
"""
import copy,json,sys,tempfile,unittest,math,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from studio import project_factory as F
from f6_motion_worker import ENV,row,artifact
from f5_generality import contract
from f6_motion import numeric_skeleton
from f6_continuity_directives import CASES
from plan import planner,story,continuity_obligations as CO
from world import continuity_adoption as AD,continuity_directives as CD,plan_world as PW
def make(base,k):
    case=copy.deepcopy(CASES[k]);
    if k==1:case['text']=case['text'].replace('The cook waits.','The cook nods. The cook waits.')
    p=planner.make(story.text_source(case['text']),delivery_rates=(24,48,60))
    paths={key:numeric_skeleton(base,key) for key in ('tall','small')};raw,ct,ss=contract(p,case,paths)
    def put(name,d):
        q=base/name;q.write_bytes(d if type(d) is bytes else F.canon(d));return dict(path=str(q),sha256=F.sha(q.read_bytes()))
    pf=put('semantic-plan.json',raw);src=put('story.txt',case['text'].encode());met=put('constraints.json',ct)
    sk={k:dict(rig=dict(path=str(Path(v).resolve()),sha256=F.sha(Path(v).read_bytes()))) for k,v in paths.items()}
    spec=dict(format=F.FORMAT,name='world-continuity-'+str(k),source=dict(format='typed-text',ref=src),plan=pf,metric_constraints=met,skeletons=sk,fps=[24,48,60],width=160,height=120,sensor_width_mm=36.)
    plan_doc=json.loads(raw);layout=F.ML.generate(raw,json.loads(F.canon(ct)),ss);stage=F.ST.from_plan(plan_doc,layout['layout']);end=stage['samples_n']-1
    U=dict(format=CD.FORMAT,plan_sha256=pf['sha256'],stage_sha256=F.sha(F.W.canon(stage)+b'\n'),ledger_sha256=F.sha(CO.canon(CO.derive(plan_doc))),actors={},props={},air=None)
    for a,(_,x,z,yaw) in case['actors'].items():
        point=[x+5*math.sin(math.radians(yaw)),1.45,z+5*math.cos(math.radians(yaw))]
        U['actors'][a]=[dict(i=[0,end],condition='healthy',breathing=True,source='independent synthetic actor-state scope',
            fallback_attention=dict(kind='point',point_m=point),idle_intent='stands quietly in same world location',still_reason='quiet individual native stillness; breathing measured separately')]
    for a in case['props']:U['props'][a]=dict(source='independent finite test fixture',max_speed_mps=2.,attachments=[])
    au=put('authored-world.json',U)
    specbytes=F.canon(spec);proj=F.create(specbytes,F.sha(specbytes),base)['project']
    cut=next(i for i,s in enumerate(proj['stages']) if s['id']=='camera');proj['stages']=proj['stages'][:cut+1]
    rigs=[s for s in proj['stages'] if any(q['kind']=='skeleton' for q in s.get('makes',[]))]
    ra=[next(q['id'] for q in s['makes'] if q['kind']=='skeleton') for s in rigs]
    proj['stages'].append(dict(id='src-continuity-author',files=[au['path']],kind='data',assets={au['path']:{'sha256':au['sha256'],'is':'exact independent diagnostic actor-state authoring'}}))
    proj['stages']+=AD.graph(author_stage='src-continuity-author',author_id='src:authored-world.json',rig_stages=[s['id'] for s in rigs],rig_ids=ra)
    q=base/'project.json';q.write_bytes(F.canon(proj));return q,base/'out',au,proj
def runner(pf,out):
    # A complete factory graph registers and revalidates hundreds of code
    # ancestors. A short subprocess timeout is not an acceptance criterion.
    cmd=[sys.executable,str(R/'studio/run.py'),str(pf),'--out',str(out)]
    r=subprocess.run(cmd,cwd=R,env=ENV,capture_output=True,text=True,timeout=900)
    if not (out/'gate-report.json').is_file():
        raise AssertionError('runner did not report: '+r.stdout[-1200:]+r.stderr[-2000:])
    return r,json.loads((out/'gate-report.json').read_text()),json.loads((out/'manifest.json').read_text())

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.controls=[]
        for k in (0,1):
            base=Path(cls.tmp.name).resolve()/str(k);base.mkdir();p,o,a,proj=make(base,k);proc,rep,m=runner(p,o)
            print('ordinary world runner',k,[(r['stage'],r['state']) for r in rep['stages']],flush=True)
            cls.controls.append((p,o,a,proj,proc,rep,m))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual_runner_two_source_world_chains(self):
        for p,o,a,proj,proc,r,m in self.controls:
            for sid in ('source-continuity','continuity-authoring','continuity-compile','world-directives','actor-plan','actor-visibility','actor-tracks'):
                self.assertIn(row(r,sid)['state'],('RAN','CURRENT'),(sid,row(r,sid),proc.stdout[-800:],proc.stderr[-800:]))
                self.assertTrue(m['artifacts'][sid]['draft'])
            self.assertTrue(r['release']['blocked'])
            self.assertEqual(row(r,'world-directives')['gates']['world-directives']['source-proof'],'NEEDS REVIEW')
            self.assertEqual(row(r,'actor-plan')['gates']['actor-plan']['source-proof'],'NEEDS REVIEW')
            self.assertEqual(row(r,'actor-visibility')['gates']['actor-visibility']['visibility'],'NEEDS REVIEW')
            self.assertEqual(row(r,'actor-tracks')['gates']['actor-tracks']['actors'],'NEEDS REVIEW')
            world=artifact(o,m,'continuity-compile');self.assertFalse(world['production_eligible']);self.assertEqual(world['holds'],[]);self.assertEqual(world['world']['status'],'BLOCKED') # air not authored
            self.assertIsNone(world['world']['air_spec'])
            plan=artifact(o,m,'plan');stage=artifact(o,m,'metric-stage');motion=artifact(o,m,'motion');actual=artifact(o,m,'actor-tracks');vis=artifact(o,m,'actor-visibility')
            expected={x['id'] for x in plan['characters']};self.assertEqual(set(vis['actors']),expected)
            self.assertEqual({t['id'] for t in actual['tracks']},expected)
            self.assertTrue(all(len(t['samples'])==motion['samples_n'] for t in actual['tracks']))
            for sid,kind,want in [('continuity-authoring','continuity-authoring',{'plan','metric-stage','source-continuity','src:authored-world.json'}),
                                  ('world-directives','world-directives',{'plan','metric-stage','motion','source-continuity','continuity-authoring','continuity-compile'}),
                                  ('actor-plan','actor-state-plan',{'plan','metric-stage','motion','world-directives'}),
                                  ('actor-tracks','actor-state-tracks',{'plan','metric-stage','motion','actor-plan','actor-visibility'})]:
                arow=m['artifacts'][sid];self.assertEqual(arow['kind'],kind);self.assertTrue(want<={q['id'] for q in arow['parents']})
            ledger=artifact(o,m,'source-continuity')
            off={who for who,rows in ledger['actors'].items() if any(not r['in_shot_intent'] and r['present'] for r in rows)}
            self.assertTrue(off)
            for who in off:
                person=next(q for q in stage['people'] if q['id']==who)
                proof=person['source_living']
                self.assertEqual(proof['plan_sha256'],plan['plan_sha256'])
                self.assertEqual(proof['ledger_sha256'],CO.digest(CO.canon(ledger)))
                self.assertTrue(proof['spans'])
                self.assertTrue(any(x['field']==f'people.{who}.living_continuity_basis' and x['value']==proof for x in motion['declared']))
            # Independent pose trajectories: same frame ticks and actor-specific
            # native relative chest positions; no shared copied idle sequence.
            curves={}
            for who in expected:
                curves[who]=[tuple(round(j['chest'][i]-j['pelvis'][i],6) for i in range(3)) for r in motion['samples'] for j in [r['actors'][who]['joints']]]
                if who in off:self.assertGreater(len(set(curves[who])),1)
                poses=[tuple(round(v,6) for j in r['actors'][who]['joints'].values() for v in j) for r in motion['samples']]
                run=best=1
                for a,b in zip(poses,poses[1:]):
                    run=run+1 if a==b else 1;best=max(best,run)
                # Preserve the independently observed 551-tick static tail
                # regression, not just whether an earlier pose once changed.
                self.assertLess((best-1)/motion['hz'][0],.75,(who,best))
            self.assertEqual(len({tuple(v) for v in curves.values()}),len(expected))
    def test_stale_authoring_and_compile_refused(self):
        from studio.manifest import Manifest
        for p,o,a,proj,_,r,M in self.controls:
            m=Manifest(o/'manifest.json',project=proj['name'])
            d=next(s for s in proj['stages'] if s['id']=='world-directives')
            want=AD.directives_selected(m,R,proj,d['inputs'])
            self.assertEqual(want,m.file('world-directives').read_bytes())
            # Missing selected original cannot be replaced by a guard.
            with self.assertRaises(ValueError):AD.directives_selected(m,R,proj,[x for x in d['inputs'] if x!='motion'])
            # Never mutate or chmod the read-only immutable store. A new,
            # current but dishonest compiled version must fail exact replay
            # even with otherwise correct fresh direct and guard parents.
            orig=m.file('continuity-compile');before=orig.read_bytes();z=json.loads(before)
            z['directives']['actors'][next(iter(z['directives']['actors']))][0]['intent']='forged'
            fresh=o/'tampered-continuity.json';fresh.write_bytes(PW.canon(z))
            prior=m.d['artifacts']['continuity-compile']
            m.register('continuity-compile',prior['kind'],fresh.name,parents=[q['id'] for q in prior['parents']],
                guard_parents=[q['id'] for q in prior.get('guard_parents',[])],draft=True)
            with self.assertRaises(ValueError):AD.directives_selected(m,R,proj,d['inputs'])
            self.assertEqual(orig.read_bytes(),before)
if __name__=='__main__':unittest.main(verbosity=2)
