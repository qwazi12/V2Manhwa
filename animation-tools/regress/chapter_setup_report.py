"""Report per-scene status in JSON through the chapter advance entry."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from contextlib import nullcontext,redirect_stdout
from io import StringIO
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import chapter_advance as A,chapter_advance_entry as E,chapter_registered_continuation as Q
from series import chapter_scene_asset_source as C
from motion import worker as W
from studio import studio_app as APP

class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.home=Path(self.t.name).resolve()
        self.path=self.home/'chapter.json';self.out=self.home/'out';self.out.mkdir()
        self.o=C.declaration(C.WORK,'source-work')
        self.P=dict(name='chapter-test',fps=[24,48,60],stages=[dict(id='source',run=['{py}',C.WORKER,C.WORK],makes=[self.o])])
        self.raw=W.canon(self.P);self.path.write_text(self.raw.decode('utf-8'),encoding='utf-8');self.sha=A.digest(self.raw)
        self.next=copy.deepcopy(self.P);self.next['stages'].append(dict(id='next',run=['{py}',C.WORKER,C.WORK],inputs=['source-work'],needs=['source'],makes=[C.declaration(C.WORK,'next-work')]))
        self.row=[dict(stage='source',state='CURRENT',makes=['source-work'])]
    def test_entry_reports_held_and_declared_scene_work_without_pins_or_execution(self):
        auth=self.home/'auth.json';auth.write_text('{}')
        scene='first'
        light=dict(status='CURRENT_REGISTERED_LIGHT',signed_request={'private':'fixture'},production_release=False)
        prop=dict(status='DECLARED_NOT_APPROVED',roles={'work':'next-work'},declaration_count=1,reused=0,production_release=False)
        env=dict(status='DECLARED_NOT_APPROVED',production_release=False,declaration_count=5,reused=1,
                 roles=dict(environment_observations=['obs'],background_plates=['plate'],environment_props=['isolated'],
                            background_catalog='catalog',background_requests='requests',background_observation='seen'))
        out=dict(environment_return_setup={scene:env},project=self.next,requests=[{'id':'next'}],holds=[],production_release=False,can_execute=False,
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
            self.assertEqual(rep['environment_return_setup'][scene]['environment_props'],1)
            self.assertNotIn('roles',rep['environment_return_setup'][scene])
            bad=copy.deepcopy(out)
            bad['environment_return_setup'][scene]['roles']['background_plates']=['isolated']
            self.assertRaises(ValueError,A.setup_status,bad)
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

if __name__=='__main__':unittest.main(verbosity=2)
