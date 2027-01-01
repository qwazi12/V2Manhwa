"""Data-only mocked receipt shape; no model, process, media or codec."""
import base64,copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'character')]
from assets import articulation_acquisition as A
class Tests(unittest.TestCase):
    def job(self):
        return dict(job='a'*64,observer={'name':'dummy','version':'1','code':'2'*64,'command':['x']},status='CURRENT_ENROLLED_OBSERVER_JOB',picture={'sha256':'3'*64},units=['actor.L.hand','actor.R.hand'],layers=[{'id':'layer'}])
    def observed(self,job):
        p,v=A.answer_parts(job,{'parts':[{'id':'actor.L.hand','visible_png':base64.b64encode(b'NOT MEDIA').decode(),'landmarks':{}},{'id':'actor.R.hand','visible_png':None}]})
        return dict(source='observer',observer={'name':'dummy','version':'1'},parts=p,receipt={}),v
    def test_unapproved(self):
        with patch.object(A.CW,'selected_tree') as read,patch.object(A,'blind') as launch:
            for mode in A.MODES:
                for yes in (False,True):
                    with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,{},mode=mode,approved_media=yes)
            read.assert_not_called();launch.assert_not_called()
        with self.assertRaises(ValueError):A.blind(self.job(),'/absent')
        with self.assertRaises(ValueError):A.blind(self.job(),'/absent')
    def test_receipt(self):
        j=self.job();o,v=self.observed(j);p={'id':'job'};d=A.record(j,p,o,v)
        with self.assertRaises(ValueError):A.exact_record(j,p,d)
        with patch.object(A.AO,'receipt_scope',return_value=True):
            self.assertEqual(A.exact_record(j,p,d),v)
            for key,val in [('base64',base64.b64encode(b'changed').decode()),('ref',{'path':'not exact','sha256':'8'*64})]:
                bad=copy.deepcopy(d);bad['visible']['actor.L.hand'][key]=val
                with self.assertRaises(ValueError):A.exact_record(j,p,bad)
            bad=copy.deepcopy(d);bad['visible']['extra']=bad['visible']['actor.L.hand']
            with self.assertRaises(ValueError):A.exact_record(j,p,bad)
            bad=copy.deepcopy(d);bad['observed']['parts'].append(bad['observed']['parts'][1])
            with self.assertRaises(ValueError):A.exact_record(j,p,bad)
    def test_reply_fails_foreign_duplicates_and_amodal(self):
        j=self.job();p={'id':'actor.L.hand','visible_png':None}
        for rows in ([p,p],[dict(p,id='other')],[dict(p,amodal='renderer')],[dict(p,visible_png='bad?')]):
            with self.assertRaises(ValueError):A.answer_parts(j,{'parts':rows})
        with patch.object(A,'MAX_ENCODED',3):
            with self.assertRaises(ValueError):self.observed(j)
    def test_distinct_visible_and_amodal(self):
        j=self.job();self.assertNotEqual(A.mask_path(j['job'],j['units'][0]),A.mask_path(j['job'],j['units'][1]));req=A.amodal_intake_request(j,{'id':'job'},j['layers'][0],j['units'][0]);self.assertFalse(req['renderer_mask_allowed']);self.assertIn('HELD',req['status'])
        with self.assertRaises(ValueError):A.amodal_intake_request(j,{}, {'id':'other'}, j['units'][0])
    def test_enrollment(self):
        j=self.job()
        with self.assertRaises(ValueError):A.enrolled(j)
        with patch.object(A.AO,'observer_identity',return_value=j['observer']),patch.object(A.OB,'enrollment',return_value=dict(entry={'execution':'local-no-provider'},origin='test',reason='real textual label')):
            with self.assertRaises(ValueError):A.enrolled(j)
if __name__=='__main__':unittest.main()
