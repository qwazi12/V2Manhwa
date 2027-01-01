"""Actual ordinary scene-native world graph with independent author records.
Uses current signed source diagnostic fixture; no media nor provider calls.
"""
import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import f5_scene_native_routes as F
from world import chapter_scene_world_record as WR,continuity_directives as CD,plan_world as PW
from plan import chapter_native_record as NR,continuity_obligations as CO
from motion import worker as W,layout as ML,stage as ST
from studio import project_factory as PF,run as RUN
from manifest import Manifest
import gateset as GS
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.F=F.Tests('test_actual_registered_native_scenes');cls.F.setUpClass();cls.cache=None
    @classmethod
    def tearDownClass(cls):cls.F.tearDownClass();cls.F.doCleanups()
    def fixture(self):
        cls=type(self)
        if cls.cache is not None:return cls.cache
        f,h,r,p=cls.F.graph('rowan','Niko','waits',['garden','station'],['basket','bench'],metric=True,keep=True)
        spec=json.loads(Path(r['outputs']['factory-spec.json']['path']).read_bytes());graph=json.loads(Path(r['project']['path']).read_bytes());stages={s['id']:s for s in graph['stages']}
        def ref(path):p=Path(path).resolve();return dict(path=str(p),sha256=W.sha(p.read_bytes()))
        def given(stage):return ref(stages[stage]['files'][0])
        rig=given('src-rig-small');spec['skeletons']={'small':dict(rig=rig)};spec['scene_native_metrics']={};spec['scene_native_world']={}
        for i,s in enumerate(p['scenes']):
            sid=s['scene'];m=given('src-metric-'+sid);spec['scene_native_metrics'][sid]=m;metric=json.loads(Path(m['path']).read_bytes());P=s['plan'];pb=W.canon(P)+b'\n';L=ML.generate(pb,metric,{'small':Path(rig['path']).read_bytes()});S=ST.from_plan(P,L['layout']);ledger=CO.derive(P);end=S['samples_n']-1
            a=dict(format=CD.FORMAT,plan_sha256=PW.raw_sha(PW.canon(P)),stage_sha256=PW.raw_sha(PW.canon(S)),ledger_sha256=PW.raw_sha(PW.canon(ledger)),actors={},props={},air=None)
            for x in S['people']:a['actors'][x['id']]=[dict(i=[0,end],condition='healthy',breathing=True,source='independent synthetic actor/world authoring',fallback_attention=dict(kind='point',point_m=[2*i,1.45,5.]),idle_intent='continues quiet local standing',still_reason='independent local physiology fixture')]
            for x in S['things']:a['props'][x['id']]=dict(source='independent synthetic prop fixture',max_speed_mps=3.,attachments=[])
            file=h/(sid+'-world-author.json');file.write_bytes(PW.canon(a));spec['scene_native_world'][sid]=dict(author=ref(file))
        raw=PF.canon(spec);report=PF.create(raw,PF.sha(raw),h);file=h/'world-project.json';file.write_bytes(PF.canon(report['project']));r['project']=ref(file);RUN.load(file,None)
        out,rep=f.run_entry(h,r);m=Manifest(out/'manifest.json',project='rowan',trust=f.trust);cls.cache=(f,h,r,p,out,rep,m);return cls.cache
    def test_actual_scene_world_factory_graph(self):
        f,h,r,p,out,rep,m=self.fixture();states={s['stage']:s for s in rep['stages']};self.assertTrue(rep['release']['blocked'])
        for id in [WR.out_id(s['scene']) for s in p['scenes']]+[WR.EPISODE]:self.assertIn(states[id]['state'],('RAN','CURRENT'),states[id]);self.assertTrue(m.d['artifacts'][id]['draft'])
        d=json.loads(m.file(WR.EPISODE).read_bytes());self.assertEqual(d['global_native_range'],[0,10*p['new_frames']]);self.assertTrue(d['production_blocking']);self.assertIn('DIEGETIC_ELAPSED_TIME_UNRESOLVED',d['transitions'][0]['holds']);self.assertIsNone(d['transitions'][0]['transport'])
        for id in [WR.out_id(s['scene']) for s in p['scenes']]:
            w=json.loads(m.file(id).read_bytes())['world'];self.assertIsNotNone(w['actor_with_visibility']);self.assertFalse([q for q in w['actor_visibility_findings'] if q['verdict']=='FAIL']);self.assertTrue(w['production_blocking']);self.assertTrue(any(q['lane']=='air' for q in w['holds']))
        v=[q for q in m.d['verdicts'] if q['artifact']==WR.EPISODE][-1];self.assertEqual([x['verdict'] for x in v['evidence']],['PASS','NEEDS REVIEW'],v)
    def test_foreign_scene_world_or_transition_refused(self):
        f,h,r,p,out,rep,m=self.fixture();id=WR.out_id('scene-001');other=WR.out_id('scene-002');A=m.d['artifacts'];a=[r['id'] for r in A[id]['parents']];b=[r['id'] for r in A[other]['parents'] if A[r['id']]['kind']=='data'];wrong=[i for i in a if A[i]['kind']!='data']+b
        with self.assertRaises(Exception):WR.world_selected(m,ROOT,{},wrong,'scene-001')
        # Resealed self-authored transition/episode claim is not current proof.
        path=out/'forged-world.json';d=json.loads(m.file(WR.EPISODE).read_bytes());d['transitions'][0]['transport']={'invented':True};path.write_bytes(WR.canon(d));parents=[p['id'] for p in A[WR.EPISODE]['parents']];m.register('foreign-episode',WR.EPISODE,path.name,parents=parents,draft=True)
        self.assertEqual(WR.gate(GS.Ctx(ROOT,{},path,m=m,id='foreign-episode'))[0]['verdict'],'FAIL')
        with self.assertRaises(Exception):WR.episode_selected(m,ROOT,{},[i for i in parents if i!=other])
if __name__=='__main__':unittest.main(verbosity=2)
