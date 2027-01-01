"""Actual ordinary signed canonical source → separate native scene graph.
All metric constraints and skeleton fixtures are independently supplied data.
No renderer, media generation or provider calls.
"""
import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import f5_scene_assembly_routes as F
from f5_generality import contract,rect
from f6_motion import numeric_skeleton
from plan import chapter_native_record as NR
from studio import project_factory as PF
from motion import worker as W
from manifest import Manifest
import gateset as GS
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.keep=[];cls.cached=None
    @classmethod
    def tearDownClass(cls):
        for f in cls.keep:f.doCleanups()
    def walk_graph(self):
        cls=type(self)
        if cls.cached is None:
            f,h,r,p=self.graph('alder','Mira','walks',['shop','yard'],['cup','crate'],keep=True);out,rep=f.run_entry(h,r);cls.cached=(f,h,r,p,out,rep)
        return cls.cached
    def graph(self,name,who,verb,places,props,*,metric=True,keep=False):
        f=F.Tests('test_actual_factory_two_chapters');f.setUp();(type(self).keep.append(f) if keep else self.addCleanup(f.doCleanups));h,r=f.entry(name,who,verb,places,props)
        proposal=json.loads(Path(r['outputs']['chapter-native-schedule-proposal.json']['path']).read_bytes());self.assertEqual(proposal['status'],'NEEDS REVIEW')
        base=json.loads(Path(r['outputs']['factory-spec.json']['path']).read_bytes());self.assertIn('scene_native_plan',base)
        def ref(p):return dict(path=str(p),sha256=W.sha(p.read_bytes()))
        rig='tall' if verb=='walks' else 'small';path=numeric_skeleton(h,rig);base['skeletons']={rig:dict(rig=ref(Path(path)))};base['scene_native_metrics']={}
        if metric:
            for n,s in enumerate(proposal['scenes']):
                p=s['plan'];a=p['characters'][0]['id'];x=n*2.;case=dict(actors={a:(rig,x,0,0)},props={z['id']:(x+1,2,[.3,.3,.3]) for z in p['props']});_,d,_=contract(p,case,{rig:path})
                if verb=='walks':
                    surface=p['places'][0]['surfaces'][0]['id'];d['anchors']['goal']=dict(surface=surface,polygon_xz=rect(x,.25),role='actor destination',source='synthetic independently authored scene route');d['action_constraints']={a['id']:dict(source='synthetic explicit local walk endpoint',goal_anchor='goal') for a in p['actions']}
                pp=h/(s['scene']+'-metric.json');pp.write_bytes(PF.canon(d));base['scene_native_metrics'][s['scene']]=ref(pp)
        raw=PF.canon(base);report=PF.create(raw,PF.sha(raw),h);p=h/'native-project.json';p.write_bytes(PF.canon(report['project']));r['project']=ref(p)
        return f,h,r,proposal
    def test_actual_registered_native_scenes(self):
        # Actual complete ordinary registered 2-scene source/rig/metric/motion/
        # camera replays. A second unrelated source has intentionally pending
        # metric inputs: only the source-local plan graph may run, never a
        # guessed layout. Pure numerical 5-scene control lives in f5_scene_native.
        f,h,r,proposal,out,rep=self.walk_graph();self.assertTrue(rep['release']['blocked']);states={x['stage']:x for x in rep['stages']};m=Manifest(out/'manifest.json',project='alder',trust=f.trust)
        ids=[NR.SCHEDULE,*[NR.out_id(NR.LOCAL,s['scene']) for s in proposal['scenes']],*[NR.out_id(NR.BUNDLE,s['scene']) for s in proposal['scenes']],NR.PLACEMENT]
        for i in ids:self.assertIn(states[i]['state'],('RAN','CURRENT'),states[i]);self.assertTrue(m.d['artifacts'][i]['draft'])
        for i in (NR.SCHEDULE,NR.PLACEMENT):self.assertEqual([x['verdict'] for x in NR.gate(GS.Ctx(ROOT,{},m.file(i),m=m,id=i))],['PASS','NEEDS REVIEW'])
        d=json.loads(m.file(NR.PLACEMENT).read_bytes());self.assertEqual(d['global_frames'],proposal['new_frames']);self.assertTrue(all(e['transport'] is None for e in d['edits']));self.assertTrue(d['production_blocking'])
        f,h,r,p=self.graph('cedar','Niko','waits',['garden','station'],['basket','bench'],metric=False);out,rep=f.run_entry(h,r);states={x['stage']:x for x in rep['stages']};self.assertTrue(rep['release']['blocked']);m=Manifest(out/'manifest.json',project='cedar',trust=f.trust)
        self.assertIn(states[NR.SCHEDULE]['state'],('RAN','CURRENT'),states[NR.SCHEDULE]);self.assertNotIn(NR.PLACEMENT,m.d['artifacts']);self.assertTrue(all(NR.out_id(NR.LOCAL,s['scene']) in m.d['artifacts'] for s in p['scenes']))
    def test_swapped_metric_or_foreign_scene_held(self):
        f,h,r,p,out,rep=self.walk_graph();m=Manifest(out/'manifest.json',project='alder',trust=f.trust)
        one=NR.out_id(NR.BUNDLE,'scene-001');two=NR.out_id(NR.BUNDLE,'scene-002');a=m.d['artifacts'][one];parents=[q['id'] for q in a['parents']];other=[q['id'] for q in m.d['artifacts'][two]['parents'] if m.d['artifacts'][q['id']]['kind']=='data'];self.assertEqual(len(other),1)
        bad=[i for i in parents if m.d['artifacts'][i]['kind']!='data']+other
        with self.assertRaises(Exception):NR.bundle_inputs(m,ROOT,{},bad,'scene-002')
        # The metric is wrong for this scene's exact semantic/local plan, not
        # just an ordinal mismatch; native solver must refuse actual rebind.
        with self.assertRaises(Exception):NR.bundle_selected(m,ROOT,{},bad,'scene-001')
        wrong=NR.out_id(NR.LOCAL,'scene-002');with_scope=[wrong]+[i for i in parents if m.d['artifacts'][i]['kind']!='chapter-native-local-plan']
        with self.assertRaises(Exception):NR.bundle_inputs(m,ROOT,{},with_scope,'scene-001')
if __name__=='__main__':unittest.main(verbosity=2)
