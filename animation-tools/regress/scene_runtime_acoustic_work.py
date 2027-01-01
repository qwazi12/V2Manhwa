"""Real two-source whole-runtime acoustic work packet metadata; no audio."""
import sys,unittest,tempfile,copy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import scene_runtime_acoustic_work as W
from regress.scene_runtime_sound_roster import records,A,B,pin
class Tests(unittest.TestCase):
    def test_two_source_work_packets(self):
        with tempfile.TemporaryDirectory() as t:
            for n,text in enumerate((A,B)):
                for spoken in (False,True):
                    h=Path(t)/f'{n}-{spoken}';h.mkdir();args=records(text,h,spoken);r=W.R.scope(*args);p=pin('roster',W.R.KIND);d=W.work(args[0],args[1],r,p)
                    self.assertEqual(d['global_samples'],r['global_samples']);self.assertFalse(d['media_authorized']);self.assertFalse(d['production_release'])
                    self.assertEqual(len(d['scenes']),2);self.assertEqual(len(d['cross_cut_review']),1)
                    kinds=[q['kind'] for q in d['packets']];self.assertEqual(kinds.count('scene-ambience'),2);self.assertEqual(kinds.count('source-event'),len(args[1]['events']));self.assertEqual(bool(kinds.count('narrator-gap')),spoken)
                    self.assertTrue(any(q.get('source_family')=='no_intrinsic_sound' for q in d['packets']))
                    for q in d['packets']:
                        self.assertIsNone(q['actual_acoustic_onset_sample']);self.assertIsNone(q['actual_room_response']);self.assertIsNone(q['actual_listener']);self.assertIsNone(q['selected_sound_asset']);self.assertFalse(q['actual_quiet_verified']);self.assertIsNone(q['scheduled_cue']);self.assertTrue(q['required_independent_evidence'])
                    self.assertFalse(d['future_supplied_sound_handoff']['automatic_procurement'])
                    for f in ('clock','location','original-source','event','event-clock','context','sound','carry','scene','cut'):
                        z=copy.deepcopy(r)
                        if f=='clock':z['global_samples'][1]+=1
                        elif f=='location':z['scenes'][0]['location']='foreign'
                        elif f=='original-source':z['source_sha256']='f'*64
                        elif f=='event':z['scenes'][0]['source_events'][0]['actor']='foreign'
                        elif f=='event-clock':z['scenes'][0]['source_events'][0]['global_editorial_samples'][0]+=1
                        elif f=='context':z['scenes'][0]['source_constraints'].append({'invented':True})
                        elif f=='sound':z['scenes'][0]['actual_sounds']=[{'cue':'fake'}]
                        elif f=='carry':z['scenes'][0]['automatic_carry']=True
                        elif f=='scene':z['scenes'].reverse()
                        else:z['cuts'][0]['global_sample']+=1
                        with self.subTest(f=f):self.assertRaises(ValueError,W.work,args[0],args[1],z,p)
                    print(n,spoken,len(d['packets']),{k:kinds.count(k) for k in set(kinds)})
    def test_exact_lexical_questions(self):
        from plan import story
        for text in ('Nia heard a quiet click outside.','A distant hum ceased. Ivo heard silence.'):
            src=story.text_source(text,'typed story');units={x['id']:x for x in src['units']}
            found=[]
            for u,x in units.items():
                for a in W.lexical_anchors(units,u):
                    self.assertEqual(a['unit'],u);self.assertEqual(x['text'][a['span'][0]:a['span'][1]],a['quote']);found.append(a['quote'])
            self.assertTrue(found);print(found)
    def test_no_scope(self):
        with patch.object(W.MA,'active',side_effect=W.MA.Refused('no owner scope')),patch.object(W.PC,'exact') as read,patch.object(W.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=W.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(W.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):W.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
