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
