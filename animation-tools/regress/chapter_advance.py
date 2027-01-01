"""Code-only front-door tests: no source bytes or media invoked."""
import copy,hashlib,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from contextlib import nullcontext,redirect_stdout
from io import StringIO
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import chapter_advance as A,chapter_advance_entry as E,run as R,chapter_registered_continuation as Q
from series import chapter_scene_asset_source as C
from motion import worker as W
from studio import studio_app as APP

class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.home=Path(self.t.name).resolve()
        self.path=self.home/'chapter.json';self.out=self.home/'out';self.out.mkdir()
        self.o=C.declaration(C.WORK,'source-work')
        self.P=dict(name='chapter-test',fps=[24,48,60],stages=[dict(id='source',run=['{py}',C.WORKER,C.WORK],makes=[self.o])])
        self.raw=W.canon(self.P);self.path.write_bytes(self.raw);self.sha=A.digest(self.raw)
        self.next=copy.deepcopy(self.P);self.next['stages'].append(dict(id='next',run=['{py}',C.WORKER,C.WORK],inputs=['source-work'],needs=['source'],makes=[C.declaration(C.WORK,'next-work')]))
        self.row=[dict(stage='source',state='CURRENT',makes=['source-work'])]
    def test_runner_refuses_before_load_without_explicit_exact_scope(self):
        with patch.object(R,'load',side_effect=AssertionError('no private read')) as read:
            for args in ({},{'approved_media':True},{'approved_media':True,'expected_project_sha':self.sha,'release':('x','x.mov')}):
                r,c=R.run(self.path,self.out,quiet=True,chapter_continuation=True,**args);self.assertEqual(c,3);self.assertEqual(r['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
            read.assert_not_called()
    def test_next_graph_append_only_and_collision_safe(self):
        v=A.store_next(self.path,self.next,self.sha);n=Path(v['path'])
        self.assertTrue(v['requires_fresh_exact_scope']);self.assertEqual(n.parent,self.home);self.assertEqual(json.loads(n.read_bytes()),self.next)
        self.assertEqual(A.store_next(self.path,self.next,self.sha),v)
        bad=copy.deepcopy(self.next);bad['name']='other';self.assertRaises(ValueError,A.store_next,self.path,bad,self.sha)
        bad=copy.deepcopy(self.next);bad['stages'][0]['run']=['{py}','other.py'];self.assertRaises(ValueError,A.store_next,self.path,bad,self.sha)
        n.write_text('foreign');self.assertRaises(ValueError,A.store_next,self.path,self.next,self.sha)
        self.assertEqual(self.path.read_bytes(),self.raw)
    def test_callback_never_executes_next_and_requires_current_source(self):
        # Unit boundary only: the live source scope and independent current
        # metadata are tested in the actual runner/selector's own suite.
        m=NS(source_ok=lambda:True)
        out=dict(project=self.next,requests=[{'id':'next'}],holds=[],production_release=False,can_execute=False)
        with patch.object(A.MA,'stage_scope',side_effect=lambda *args:nullcontext()) as scope,patch.object(Q,'continuation_registered',return_value=out,create=True) as next_plan:
            r=A.after_run(m,self.P,self.home,self.path,self.sha,self.row)
            self.assertEqual(r['status'],'NEXT_EXACT_GRAPH_PREPARED_NOT_EXECUTED');self.assertFalse(r['executed_next_graph']);self.assertFalse(r['production_ready'])
            next_plan.assert_called_once_with(m,self.P,self.home)
            bad=copy.deepcopy(self.row);bad[0]['state']='BLOCKED'
            self.assertEqual(A.after_run(m,self.P,self.home,self.path,self.sha,bad)['status'],'HELD')
            m.source_ok=lambda:False;self.assertEqual(A.after_run(m,self.P,self.home,self.path,self.sha,self.row)['status'],'HELD')
            self.assertEqual(next_plan.call_count,1);self.assertEqual(scope.call_count,1)
    def test_entry_reports_held_and_declared_scene_work_without_pins_or_execution(self):
        auth=self.home/'auth.json';auth.write_text('{}')
        scene='first'
        light=dict(status='CURRENT_REGISTERED_LIGHT',signed_request={'private':'fixture'},production_release=False)
        prop=dict(status='DECLARED_NOT_APPROVED',roles={'work':'next-work'},declaration_count=1,reused=0,production_release=False)
        out=dict(project=self.next,requests=[{'id':'next'}],holds=[],production_release=False,can_execute=False,
                 scenes=[dict(scene=scene)],lighting={scene:light},prop_render_setup={scene:prop})
        def callback(*args,**kwargs):
            self.assertTrue(kwargs['chapter_continuation'])
            self.assertIsNone(kwargs['release'])
            record=A.after_run(NS(source_ok=lambda:True),self.P,self.home,self.path,self.sha,self.row)
            return dict(chapter_continuation=record,released=None),3
        def invoke():
            stream=StringIO()
            with redirect_stdout(stream):
                self.assertEqual(APP.main(['advance-chapter','--project',str(self.path),'--project-sha256',self.sha,
                    '--out',str(self.out),'--authorization',str(auth),'--authorization-sha256',A.digest(auth.read_bytes())]),3)
            self.assertNotIn('signed_request',stream.getvalue())
            return json.loads(stream.getvalue())['continuation']
        with patch.object(A.MA,'stage_scope',return_value=nullcontext()),patch.object(Q,'continuation_registered',return_value=out),patch.object(E.R,'run',side_effect=callback):
            rep=invoke()
            self.assertEqual(rep['lighting'][scene]['status'],light['status'])
            self.assertEqual(rep['prop_render_setup'][scene]['declaration_count'],1)
            self.assertFalse(rep['release_authorized'] or rep['executed_next_graph'])
            out.update(project=self.P,requests=[],holds=[dict(scope=scene,reason='unverified')])
            prop.update(status='HELD',reason='retake')
            self.assertEqual(invoke()['prop_render_setup'][scene]['reason'],'retake')
            out['lighting']={'foreign':light}
            self.assertIn('wrong scene roster',invoke()['holds'][0]['reason'])
        out.update(lighting={scene:light},department_orders={scene:{}},prop_frame_setup={scene:dict(
            status='DECLARED_NOT_APPROVED',declaration_count=1,reused=1,acquisitions=['one','two'],production_release=False)})
        self.assertEqual(A.setup_status(out)['prop_frame_setup'][scene]['reused'],1)
        out['prop_frame_setup'][scene]['acquisitions']=['one','one']
        self.assertRaises(ValueError,A.setup_status,out)

    def test_entry_passes_exact_scope_and_does_not_release(self):
        auth=self.home/'auth.json';auth.write_text('{}')
        with patch.object(E.R,'run',return_value=(dict(released=None,release={'blocked':True},chapter_continuation={'status':'HELD'}),3)) as call:
            r=E.advance(self.path,self.sha,self.out,auth,A.digest(auth.read_bytes()))
            self.assertEqual(r['runner_exit'],3);self.assertFalse(r['release_authorized'])
            self.assertTrue(call.call_args.kwargs['chapter_continuation']);self.assertIsNone(call.call_args.kwargs['release'])
if __name__=='__main__':unittest.main(verbosity=2)
