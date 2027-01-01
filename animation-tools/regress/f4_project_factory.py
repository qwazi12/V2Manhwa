"""Generic project factory data-only tests on two unrelated numerical stories."""
import copy,json,sys,tempfile,unittest,os,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent.parent;sys.path[:0]=[str(R),str(R/'studio'),str(R/'motion'),str(R/'regress')]
import project_factory as F
from f6_metric_layout import contract_fixture
from f6_motion import STORIES
from f6_plan_world import data as world_data
from f6_motion_worker import runner,row,artifact

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name).resolve()
    def fixture(self,k,full=False):
        h=self.root/('story-'+str(k));h.mkdir();P,raw,c,ss,paths=contract_fixture(k,h);key=next(iter(paths))
        def put(name,b):
            if not isinstance(b,bytes):b=F.canon(b)
            p=h/name;p.write_bytes(b);return dict(path=str(p),sha256=F.sha(b))
        source=put('story.txt',STORIES[k].encode());plan=put('plan.json',raw);constraints=put('constraints.json',c)
        rig=Path(paths[key]);rs=dict(path=str(rig),sha256=F.sha(rig.read_bytes()))
        intent=put('intent.json',dict(format='audio-intent-1',narration='wordless',effects=True,reason='explicit wordless synthetic diagnostic scene'))
        s=dict(format=F.FORMAT,name='diag-story-'+str(k),source=dict(format='typed-text',ref=source),plan=plan,metric_constraints=constraints,skeletons={key:dict(rig=rs)},audio_intent=intent,fps=[24,48,60],width=160,height=120,sensor_width_mm=36.)
        if full:
            # Independently authored numerical fixture directives, not a real
            # material approval or inferred calm. Bind exactly to independently
            # derived metric stage bytes rather than factory rewriting them.
            layout=F.ML.generate(raw,json.loads(F.canon(c)),ss);stage=F.ST.from_plan(json.loads(raw),layout['layout'])
            d=world_data(k)[2];d['plan_sha256']=plan['sha256'];d['stage_sha256']=F.sha(F.W.canon(stage)+b'\n')
            # Independent numerical fixture measures actual motion before
            # authoring its exact explicit field ledger; never guess a hash.
            from motion import solve
            from world import wind_adapter
            M,refused=solve.solve(stage,{key:str(rig)});self.assertIsNotNone(M,refused)
            for who in M['skeletons']:M['skeletons'][who]['path']='skeleton.json'
            # Author the numerical fixture's initial tether state against the
            # measured native moving anchor; zero world velocity is not a
            # physically valid stationary-relative hair tip in this walk.
            from world import motion3_air as AIR
            clock=AIR.MotionClock.from_motion(M)
            for entity in d['air']['entities']:
                if entity['mode']=='tether':
                    a,b=AIR.anchor_rows(clock,M,entity['anchor'])[:2]
                    entity['initial_tip_velocity_mps']=[float((y-x)*clock.hz) for x,y in zip(a,b)]
            # Prove corrected material state before emitting the graph; the
            # prior zero-velocity fixture is retained as a negative control.
            from world import plan_world as PW
            motion_bytes=F.W.canon(M)
            stage_bytes=F.W.canon(stage)+b'\n'
            def verify_fixture(directives):
                b=F.canon(directives)
                pins=dict(plan=F.sha(raw),stage=F.sha(stage_bytes),directives=F.sha(b),motion=F.sha(motion_bytes))
                return PW.compile_world(raw,stage_bytes,b,pins,motion_bytes=motion_bytes,diagnostic=True)
            initial_zero=copy.deepcopy(d)
            for entity in initial_zero['air']['entities']:
                if entity['mode']=='tether':entity['initial_tip_velocity_mps']=[0,0,0]
            if k==0:
                rejected=verify_fixture(initial_zero)
                self.assertIsNone(rejected['air_spec'])
                self.assertTrue(any('initial velocity violates constraint' in r['why'] for r in rejected['unresolved']))
            if k==1:
                # Original fixture's guessed clock location differs from the
                # generated metric layout; source names the clock, not XYZ.
                # Retain the authored pre-look waiting state, bind the exact
                # source prop only once the native look effect lands.
                with self.assertRaisesRegex(PW.WorldPlanError,'attention point differs'):
                    verify_fixture(d)
                from fractions import Fraction
                look=next(a for a in P['actions'] if a['role']=='told' and a['verb']=='look')
                tick=Fraction(P['timing']['actions'][look['id']]['effect'])*clock.hz/Fraction(*P['timing']['hz'])
                self.assertEqual(tick.denominator,1);i=clock.sample_i(tick.numerator)
                old=d['actors'][look['actor']][0];self.assertGreater(i,old['i'][0])
                d['actors'][look['actor']]=[dict(old,i=[old['i'][0],i-1]),dict(old,i=[i,old['i'][1]],attention=dict(kind='prop',prop=look['target']))]
            measured=verify_fixture(d)
            self.assertIsNotNone(measured['air_spec'],measured['unresolved'])
            self.assertEqual(measured['status'],'NEEDS REVIEW')
            self.assertTrue(measured['production_blocking'])
            s['world_directives']=put('world-directives.json',d)
            s['wind_authoring']=put('wind-authoring.json',dict(format='wind-authoring-1',source='explicit independently authored synthetic field and measured numerical motion',commit='1'*40,motion_sha256=wind_adapter.digest(M),field_sha256=wind_adapter.digest(d['air']['field']),events=[],gusts=[],ramps=[]))
        return h,s
    def build(self,h,s):
        raw=F.canon(s);return F.create(raw,F.sha(raw),h)
    def load(self,h,r):
        p=h/'project.json';p.write_bytes(F.canon(r['project']));P,_,out=F.RUN.load(p,h/'out')
        return p,out
    def test_01_two_unrelated_full_graphs_actual_runner_load(self):
        for k in (0,1):
            h,s=self.fixture(k,full=True);r=self.build(h,s);p,out=self.load(h,r)
            self.assertTrue(r['production_blocking'])
            self.assertEqual(r['status'],'DIAGNOSTIC_GRAPH_ONLY')
            self.assertIn('wind-field',r['stage_ids']);self.assertIn('sound',r['stage_ids']);self.assertIn('picture',r['stage_ids'])
            self.assertNotIn('production',r['stage_ids'])
            editorial=next(x for x in r['project']['stages'] if x['id']=='sound-editorial')
            self.assertTrue(editorial['diagnostic'])
            self.assertEqual(set(editorial['inputs']),{'story-source','plan','metric-stage','motion','shots','audio-intent','soundplan','wind-source','wind-contract','wind-pin','wind-field','rig-'+('tall' if k==0 else 'small')})
            self.assertTrue({'source-normalization','plan','stage','motion','shots','sound','audio-intent'}<=set(editorial['needs']))
            self.assertIn('sound-editorial-review',{x['stage'] for x in r['holds']})

            self.assertEqual(r,F.create(F.canon(s),F.sha(F.canon(s)),h))
            self.assertTrue(all(x['diagnostic'] for x in r['project']['stages'] if 'run' in x))
            args=[a for st in r['project']['stages'] if 'run' in st for a in st['run']]
            self.assertFalse(any('helper.py' in a or 'fixture_copy.py' in a for a in args))
            self.assertTrue(all((R/st['run'][1]).is_file() for st in r['project']['stages'] if 'run' in st))
            spec=next(st for st in r['project']['stages'] if st['id']=='air-spec')
            self.assertIn('air-roster',spec['needs']);self.assertIn('--roster',spec['run'])
            prop=next(x for x in r['project']['stages'] if x['id']=='prop-continuity');self.assertTrue(prop['diagnostic']);self.assertIn('camera',prop['inputs']);self.assertIn('actor-tracks',prop['inputs'])
            self.assertIn('final',{x['stage'] for x in r['holds']})
    def test_two_native_graphs_without_wind_keep_exact_draft_sound(self):
        for k in (0,1):
            h,s=self.fixture(k,full=False);r=self.build(h,s)
            stages={x['id']:x for x in r['project']['stages']}
            self.assertNotIn('wind-field',stages)
            self.assertTrue({'sound','sound-editorial','shots'}<=set(stages))
            for name in ('sound','sound-editorial'):
                q=stages[name];self.assertTrue(q['diagnostic'])
                self.assertFalse(any('wind-' in x for x in q['needs']+q['run']))
            ed=stages['sound-editorial'];self.assertEqual(set(ed['inputs']),{'story-source','plan','metric-stage','motion','shots','audio-intent','soundplan','rig-'+('tall' if k==0 else 'small')})
            self.assertIn('sound-wind-input',{x['stage'] for x in r['holds']})
            self.assertTrue(r['production_blocking'])
            # Actual ordinary runner parses the exact graph, no media/worker
            # invocation; per-artifact independent replay is tested separately.
            self.load(h,r)
    def test_02_missing_authored_inputs_omit_descendants(self):
        h,s=self.fixture(0);s.pop('metric_constraints');s.pop('audio_intent');r=self.build(h,s);self.load(h,r)
        self.assertNotIn('layout',r['stage_ids']);self.assertNotIn('motion',r['stage_ids']);self.assertNotIn('shots',r['stage_ids'])
        self.assertTrue({'layout','world','wind','audio-intent','shots','sound'}<={x['stage'] for x in r['holds']})
    def test_03_stale_plan_and_substituted_contract_refused(self):
        h,s=self.fixture(0);p=Path(s['plan']['path']);p.write_bytes(p.read_bytes()+b' ')
        with self.assertRaises(F.FactoryError):self.build(h,s)
        h,s=self.fixture(1);p=Path(s['metric_constraints']['path']);c=json.loads(p.read_bytes());c['plan_sha256']='0'*64;p.write_bytes(F.canon(c));s['metric_constraints']['sha256']=F.sha(p.read_bytes())
        with self.assertRaisesRegex(F.FactoryError,'never rebinds'):self.build(h,s)
    def test_04_wrong_source_seal_and_world_binding(self):
        h,s=self.fixture(0,full=True);p=Path(s['source']['ref']['path']);p.write_text('A different story sits.');s['source']['ref']['sha256']=F.sha(p.read_bytes())
        with self.assertRaisesRegex(F.FactoryError,'exact frozen source'):self.build(h,s)
        h,s=self.fixture(1,full=True);p=Path(s['world_directives']['path']);d=json.loads(p.read_bytes());d['stage_sha256']='0'*64;p.write_bytes(F.canon(d));s['world_directives']['sha256']=F.sha(p.read_bytes())
        with self.assertRaisesRegex(F.FactoryError,'no rebind'):self.build(h,s)
    def test_05_actual_runner_data_only_without_story_helper(self):
        h,s=self.fixture(0);r=self.build(h,s)
        # Run only the actual data-only chain through native motion. No art,
        # audio/render or provider stage exists or runs. No placeholder final.
        proj=copy.deepcopy(r['project']);n=next(i for i,x in enumerate(proj['stages']) if x['id']=='motion')
        proj['stages']=proj['stages'][:n+1];r['project']=proj
        p,out=self.load(h,r);proc,report,m=runner(p,out)
        for sid in ('plan','rig-tall','constraints','layout','stage','motion'):
            self.assertIn(row(report,sid)['state'],('RAN','CURRENT'),(sid,row(report,sid),proc.stdout[-2000:],proc.stderr[-1500:]))
        self.assertTrue(report['release']['blocked']);self.assertEqual(artifact(out,m,'motion')['samples_n'],721)
        self.assertTrue(all(m['artifacts'][i]['draft'] for i in ('plan','metric-layout','metric-stage','motion')))
    def test_06_spoken_intent_requires_exact_narration(self):
        h,s=self.fixture(0);p=Path(s['audio_intent']['path']);d=dict(format='audio-intent-1',narration='spoken',effects=True,reason='explicit narration needed');p.write_bytes(F.canon(d));s['audio_intent']['sha256']=F.sha(p.read_bytes())
        r=self.build(h,s);self.load(h,r);self.assertNotIn('shots',r['stage_ids']);self.assertIn('narration',{x['stage'] for x in r['holds']});self.assertNotIn('sound-editorial',r['stage_ids'])
if __name__=='__main__':unittest.main(verbosity=2)
