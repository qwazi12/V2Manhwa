"""Actual source-derived native cuts, no media, no audio writes."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import local_audio_scope as LA,scene_local_audio_intent as I,shot_plan as SH
from regress.scene_runtime_motion import source_case,N
from regress.typed_story_scene_assembly import A,B,pair
from regress.scene_intrinsic_binding import pin
class Tests(unittest.TestCase):
    def test_two_source_local_native_shot_scopes(self):
        with tempfile.TemporaryDirectory() as td:
            for i,text in enumerate((A,B)):
                h=Path(td)/str(i);h.mkdir();args=source_case(text,h);p,pp,st=args[:3];m=N.scope(*args)['motion'];src,rd,*_=pair(text)
                p.update(production_release=False,physical_state_verified=False)
                for original in ('spoken','wordless'):
                    intent=dict(format='audio-intent-1',narration=original,effects=True,reason='Explicit inert original source')
                    local=I.scope(src,rd,p,pp,intent,pin('global','audio-intent'))
                    d=SH.derive(p['scope']['plan'],st['stage'],m,local)
                    self.assertEqual(d['narration'],[]);self.assertEqual(d['dialogue'],[]);self.assertEqual(d['local_audio_scope'],LA.marker(local));self.assertEqual(d['parents']['intent'],SH.W.sha(SH.canon(local)))
                    self.assertEqual(local['global_narration'],original);self.assertFalse(LA.voice_required(local))
                    for f in ('voice','policy','clock','event','alias','speech'):
                        q=copy.deepcopy(local)
                        if f=='voice':q['local_voice_authorized']=True
                        elif f=='policy':q['narrator_policy']='NO_GLOBAL_NARRATOR'
                        elif f=='clock':q['local_samples'][1]+=200
                        elif f=='event':q['source_events'].reverse()
                        elif f=='alias':q['narration']='wordless'
                        else:q['local_speech_action_hold']=True
                        if q==local:continue
                        with self.subTest(f=f):self.assertRaises(ValueError,SH.derive,p['scope']['plan'],st['stage'],m,q)
                    self.assertRaises(ValueError,SH.derive,p['scope']['plan'],st['stage'],m,local,aligned={})
                    if original=='spoken':self.assertRaises(ValueError,SH.derive,p['scope']['plan'],st['stage'],m,intent)
if __name__=='__main__':unittest.main(verbosity=2)
