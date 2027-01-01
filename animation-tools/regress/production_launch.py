"""Data-only launch preflight regressions; never invoke an actual media worker."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import production_launch as L,production_contract as PC
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.h=Path(self.t.name).resolve()
        self.p=self.h/'project.json';self.s=self.h/'scope.json';self.a=self.h/'auth.json';self.out=self.h/'out';self.out.mkdir()
        self.P=dict(name='fixture',render_mode='bloodshot',stages=[])
        self.p.write_bytes(PC.canon(self.P));self.s.write_bytes(b'{"render_mode":"bloodshot"}');self.a.write_bytes(b'{}')
        self.args=(self.p,PC.sha(self.p.read_bytes()),self.s,PC.sha(self.s.read_bytes()),self.out,self.a,PC.sha(self.a.read_bytes()))
    def test_pins_and_output(self):
        for ix,val in ((1,'0'*64),(3,'0'*64),(6,'0'*64),(4,self.h)):
            args=list(self.args);args[ix]=val
            with patch.object(L.R,'run',side_effect=AssertionError('execution')),self.assertRaises(ValueError):L.launch(*args)
        with self.assertRaises(ValueError):L.preflight(*self.args,tools=self.s)
    def test_missing_render_profile_before_any_stage(self):
        p=dict(self.P);p.pop('render_mode')
        with patch.object(L.R,'load',return_value=(p,self.h,self.out)),patch.object(L.R,'run',side_effect=AssertionError('execution')),self.assertRaisesRegex(ValueError,'explicit exact production render profile'):L.launch(*self.args)
    def test_incomplete_shape_no_run(self):
        with patch.object(L.R,'load',return_value=(self.P,self.h,self.out)),patch.object(PC,'examine',return_value={'shape_complete':False,'contract':None}),patch.object(L.R,'run',side_effect=AssertionError('execution')),self.assertRaisesRegex(ValueError,'incomplete canonical'):L.launch(*self.args)
    def test_complete_shape_cannot_create_authority(self):
        with patch.object(L.R,'load',return_value=(self.P,self.h,self.out)),patch.object(PC,'examine',return_value={'shape_complete':True,'contract':{}}),patch.object(L.R,'run',side_effect=AssertionError('execution')),self.assertRaisesRegex(ValueError,'prepare and independently sign'):L.launch(*self.args)
        (self.out/'manifest.json').write_text('{}')
        with patch.object(L.R,'load',return_value=(self.P,self.h,self.out)),patch.object(PC,'examine',return_value={'shape_complete':True,'contract':{}}),patch.object(L,'Manifest'),patch.object(L.R,'run',side_effect=AssertionError('execution')),self.assertRaisesRegex(ValueError,'separate signed media'):L.launch(*self.args)
    def test_distinct_prop_launch_still_requires_current_source(self):
        P=dict(self.P,render_mode='ordinary-prop');self.p.write_bytes(PC.canon(P));self.s.write_bytes(b'{"render_mode":"ordinary-prop"}')
        args=(self.p,PC.sha(self.p.read_bytes()),self.s,PC.sha(self.s.read_bytes()),self.out,self.a,PC.sha(self.a.read_bytes()))
        with patch.object(L.R,'load',return_value=(P,self.h,self.out)),patch.object(PC,'examine',return_value={'shape_complete':True,'contract':{}}),patch.object(L.R,'run',side_effect=AssertionError('execution')),self.assertRaisesRegex(ValueError,'prepare and independently sign'):L.launch(*args)
    def test_call_contract_no_release_mock_only(self):
        pre=(self.p,self.out,{},None,{'contract_sha256':'a'*64,'holds':['actual review held']},{'stages':['one']})
        with patch.object(L,'preflight',return_value=pre),patch.object(L.R,'run',return_value=({'release':{'blocked':True},'stages':[]},3)) as run:
            v=L.launch(*self.args);self.assertEqual(v['runner_exit'],3);self.assertFalse(v['production_ready']);self.assertEqual(v['structural_holds'],['actual review held'])
            run.assert_called_once_with(self.p,self.out,quiet=True,release=None,dag=None,approved_media=True,mux_tools=None,media_authorization={},expected_project_sha=self.args[1])
if __name__=='__main__':unittest.main(verbosity=2)
