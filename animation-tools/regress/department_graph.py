"""Actual runner declarations from reusable artifact roles. No media."""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from studio import department_graph as D,production_contract as PC,policy as P
import run as R
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.home=Path(self.t.name).resolve()
        self.project=dict(name='generic fixture',fps=[24,48,60],stages=[dict(id='inputs',department='planning',kind='data',files=[str(self.home/'source.json'),str(self.home/'guard.json')])])
        self.req=dict(id='work',mode='design-jobs',needs=['inputs'],inputs=['src:source.json'],params={'output_id':'work-orders'})
    def test_select_exact_typed_stage_roles_not_guessing(self):
        q={k:v for k,v in self.req.items() if k!='inputs'}
        q['selectors']=[{'stage':'inputs','kind':'data','count':2}]
        r=D.extend(self.project,[q],self.home)['project']['stages'][-1]
        self.assertEqual(r['inputs'],['src:guard.json','src:source.json']);self.assertEqual(r['guard_inputs'],[])
        for selectors in ([{'stage':'inputs','kind':'data','count':1}],[{'stage':'foreign','kind':'data','count':2}],[{'stage':'inputs','kind':'code','count':1}],[{'stage':'inputs','kind':'data','count':2}]*2,[{'stage':'inputs','kind':'data','count':2,'fps':24}]):
            with self.assertRaises(ValueError):D.extend(self.project,[dict(q,selectors=selectors)],self.home)
        self.assertEqual(D.selected_roles([{'stage':'r','kind':'rendered','count':1,'fps':48}],['r'],{'r':[{'kind':'rendered','id':'f24','fps':24},{'kind':'rendered','id':'f48','fps':48}]}),['f48'])
    def test_real_exact_selected_and_guard_stage(self):
        r=D.extend(self.project,[self.req],self.home);s=r['project']['stages'][-1]
        self.assertEqual(R.coordinator_mode(s),'design-jobs')
        self.assertEqual(s['inputs'],['src:source.json']);self.assertEqual(s['guard_inputs'],['src:guard.json'])
        self.assertFalse(r['media_authorized']);self.assertFalse(r['release_authorized'])
        self.assertEqual(len(self.project['stages']),1)
    def test_closed_foreign_and_arbitrary_output_refusals(self):
        for patch in ({'inputs':['foreign']},{'needs':['future']},{'params':{'output_id':'good','path':'private.png'}},{'mode':'other'}, {'params':{'output_id':'../outside'}}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):D.extend(self.project,[dict(self.req,**patch)],self.home)
    def test_sound_and_film_exact_declarations(self):
        from finish import sound_coordinator as S
        s=dict(self.req,mode='sound-stems',params={'output_ids':{p:'stem-'+str(i) for i,p in enumerate(S.STEMS)}})
        d=D.extend(self.project,[s],self.home)['project']['stages'][-1]
        self.assertEqual(R.coordinator_mode(d),'sound-stems');self.assertTrue(R.media_stage(d))
        f=dict(self.req,mode='master',params={'output_id':'film-48','fps':48})
        d=D.extend(self.project,[f],self.home)['project']['stages'][-1]
        self.assertEqual(R.coordinator_mode(d),'master')
        with self.assertRaises(ValueError):D.extend(dict(self.project,fps=24),[f],self.home)
    def test_actor_scoped_metadata_can_repeat_without_path_collision(self):
        from studio import role_output as RO
        for mode in ('canonical-skeleton','c2-design-draft','articulation-assembly-jobs','c2-unsigned-package','component-catalog-recipe','character-sheet-recipe','design-candidate-pack','design-jobs','design-art-jobs'):
            requests=[dict(self.req,id='actor-a',mode=mode,params={'output_id':'a-'+mode,'scoped':True}),dict(self.req,id='actor-b',mode=mode,params={'output_id':'b-'+mode,'scoped':True})]
            r=D.extend(self.project,requests,self.home)['project'];a,b=r['stages'][-2:]
            self.assertEqual(R.coordinator_mode(a),mode);self.assertEqual(R.coordinator_mode(b),mode)
            self.assertNotEqual(a['makes'][0]['path'],b['makes'][0]['path'])
            self.assertEqual(a['makes'][0]['path'],RO.scoped(a['makes'][0]['id'],D.SINGLE[mode][3]))
            bad=__import__('copy').deepcopy(a);bad['makes'][0]['path']=b['makes'][0]['path']
            with self.assertRaises(ValueError):R.coordinator_mode(bad)
        with self.assertRaises(ValueError):D.extend(self.project,[dict(self.req,mode='sound-master',params={'output_id':'unsafe','scoped':True})],self.home)
        views=[dict(self.req,id='view-'+a,mode='design-view-materialized',params={'output_id':'front-'+a,'role':'turnaround:front','scoped':True}) for a in ('a','b')]
        out=D.extend(self.project,views,self.home)['project']['stages'][-2:]
        self.assertTrue(all(R.coordinator_mode(x)=='design-view-materialized' and R.media_stage(x) for x in out));self.assertNotEqual(out[0]['makes'][0]['path'],out[1]['makes'][0]['path'])
    def test_incremental_batch_preserves_full_graph_validation(self):
        from unittest.mock import patch
        mode='design-jobs'
        qs=[dict(self.req,id='actor-'+str(i),mode=mode,params=dict(output_id='jobs-'+str(i),scoped=True)) for i in range(48)]
        with patch.object(PC,'project_structure',wraps=PC.project_structure) as check:
            batch=D.extend(self.project,qs,self.home)['project']
            self.assertEqual(check.call_count,2)
        step=self.project
        for q in qs:step=D.extend(step,[q],self.home)['project']
        self.assertEqual(batch,step)
        with self.assertRaises(ValueError):D.extend(self.project,[*qs,dict(qs[-1],id='different-stage')],self.home)
        with self.assertRaises(ValueError):D.extend(self.project,[*qs,dict(qs[-1],id='different-stage',inputs=['foreign'])],self.home)
        self.assertEqual(len(self.project['stages']),1)
    def test_atomic_nested_metadata_is_exact_and_no_traversal(self):
        from motion import worker as W
        from studio import role_output as RO
        out=self.home/'attempt';out.mkdir();path=RO.scoped('actor-a','skeleton.json');W.atomic_output(out,{path:b'{"synthetic":true}'})
        self.assertEqual((out/path).read_bytes(),b'{"synthetic":true}')
        other=self.home/'unsafe';other.mkdir()
        for files in ({'../escape.json':b'no'},{'folder/.secret':b'no'},{'a':b'file','a/b':b'child'},{'a/../b':b'no'}):
            with self.assertRaises((ValueError,OSError)):W.atomic_output(other,files)
            self.assertFalse(list(other.iterdir()));self.assertFalse((self.home/'escape.json').exists())
    def test_general_source_conditioned_metadata_declarations(self):
        from world import source_reaction_scope as REACT
        cases=[('typed-story-native-candidate',['typed-story-scene-jobs','typed-story-scene-asset-binding','data','data','skeleton'],True),('typed-story-scene-asset-binding',['typed-story-scene-jobs','data','skeleton'],True),('background-layout-seed',['background-layout-authoring-request'],True),('adaptive-geometry-claims-generated',['plan-2','story-source','data','data','data','data'],False),('head-action-proof',['plan-2','metric-layout','stage','motion','data','skeleton'],True),('source-reaction-scope',sorted(REACT.ROLES)+['skeleton'],False),('environment-light-authoring-request',['background-layout','world-source-evidence'],False),('environment-light-design',['background-layout','environment-light-authoring-request','world-source-evidence'],False)]
        for mode,kinds,draft in cases:
            with self.subTest(mode=mode):
                # Only exercise declaration shapes. No manufactured source or
                # current witness is supplied, and no worker is executed here.
                ids=['input-'+str(i) for i in range(len(kinds))]
                stages=[dict(id=k,department='intake',needs=[],run=['{py}','fixture.py'],makes=[dict(id=k,kind=t,path=k+'.json')]) for k,t in zip(ids,kinds)]
                doc=dict(name='fixture',fps=[24,48,60],stages=stages)
                q=dict(id='work',mode=mode,needs=ids,inputs=ids,params={'output_id':'work'})
                if mode in ('typed-story-native-candidate','typed-story-scene-asset-binding'):
                    # These routes now require actual declared source/job
                    # producers, rather than a kind-shaped mock graph.
                    with self.assertRaisesRegex(ValueError,'typed scene role requires exact trusted'):D.extend(doc,[q],self.home)
                    continue
                z=D.extend(doc,[q],self.home);st=z['project']['stages'][-1]
                self.assertEqual(bool(st.get('diagnostic')),draft);self.assertFalse(R.media_stage(st));self.assertFalse(z['release_authorized'])
                self.assertEqual(R.coordinator_mode(st),None if mode=='head-action-proof' else mode)
                with self.assertRaises(ValueError):D.extend(doc,[dict(q,inputs=ids[:-1])],self.home)
    def test_physical_measurement_request_declaration_is_metadata_not_media(self):
        from render import optical_physical_light as L,optical_light_request as OLR
        kinds=[*L.BASE,L.CA.REF];ids=['source-'+str(i) for i in range(len(kinds))]
        doc=dict(name='fixture',fps=[24,48,60],stages=[dict(id=j,department='intake',needs=[],run=['{py}','fixture.py'],makes=[dict(id=j,kind=k,path=j+'.json')]) for j,k in zip(ids,kinds)])
        q=dict(id='request',mode=OLR.KIND,needs=ids,inputs=ids,params={'output_id':'measurement','fps':24,'shot':'fixture','i':0});p=dict(id='proof',mode=L.KIND,needs=[*ids,'request'],inputs=[*ids,'measurement'],params={'output_id':'physical-proof','fps':24,'shot':'fixture','i':0})
        z=D.extend(doc,[q,p],self.home);a,b=z['project']['stages'][-2:];self.assertEqual(R.coordinator_mode(a),OLR.KIND);self.assertFalse(R.media_stage(a));self.assertTrue(R.media_stage(b));self.assertFalse(z['release_authorized'])
        with self.assertRaises(ValueError):D.extend(doc,[dict(q,inputs=ids[:-2])],self.home)
    def test_pinned_composition_writes_only_new_json(self):
        from motion import worker as W
        a=self.home/'project.json';b=self.home/'requests.json';c=self.home/'new.json'
        a.write_bytes(W.canon(self.project));b.write_bytes(W.canon(dict(format=D.RULES,requests=[self.req])))
        with self.assertRaises(ValueError):D.write_project(a,'wrong',b,W.sha(b.read_bytes()),c)
        self.assertFalse(c.exists())
        r=D.write_project(a,W.sha(a.read_bytes()),b,W.sha(b.read_bytes()),c)
        self.assertFalse(r['media_authorized']);self.assertEqual(r['project_sha256'],W.sha(c.read_bytes()))
        with self.assertRaises(ValueError):D.write_project(a,W.sha(a.read_bytes()),b,W.sha(b.read_bytes()),c)
if __name__=='__main__':unittest.main()
