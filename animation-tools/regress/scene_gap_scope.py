"""Original gap identity and cross-cut narrator-only ownership controls.
No actual PCM, source audio, SFX, media, keys or mixer."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress.scene_narration_projection import source,SA,J,JOIN,alignment,review
from narration import scene_narration_projection as P,scene_local_timing as L,scene_narration_pre_native as PN,scene_narration_record as R,scene_gap_scope as G
from narration import plan_timing as PT

class Tests(unittest.TestCase):
    def test_original_gap_prior_only_refs_never_authorize_next_scene(self):
        for k in (0,1):
            src,r=source(k);a=SA.compile(src,r);j=J.compile(src,r,a);join=JOIN.compile(src,r,a,j);u=[x['id'] for x in src['units']]
            intent=dict(format='audio-intent-1',narration='spoken',effects=True,reason='Original metadata-only narrator timing')
            for only in (False,True):
                text,al=alignment(src,join,cross_refs=u[:1] if only else u)
                Q=P.request(src,r,a,j,join,al,text);scope=Q['gap_ownership'];w=review(Q,text)
                # Real AL metadata and source-first request, no fake native
                # motion or source audio. Original gap duration identical.
                source_req=PN.requirements(src,r,a,j,join,dict(format=R.SOURCE+'-1',text=text,alignment=al),intent)
                self.assertEqual(source_req['review_scope'],Q)
                proj=L.source_projection(src,r,a,j,join,Q,al,text,w,intent)
                self.assertEqual(proj['gap_ownership'],scope)
                self.assertEqual(len(scope['cross_cut_obligations']),1)
                cut=scope['cross_cut_obligations'][0];self.assertEqual(cut['global_sample'],120000);self.assertEqual(cut['original_gap_samples'],[108000,132000])
                self.assertEqual(cut['prior_local_source_ids'],u[:1]);self.assertEqual(cut['next_local_source_ids'],[] if only else u[1:])
                self.assertTrue(cut['same_original_narrator_no_speech_interval']);self.assertFalse(cut['prior_tail_carry_authorized']);self.assertFalse(cut['next_bed_inherited']);self.assertIsNone(cut['actual_acoustic_continuity'])
                self.assertEqual(len(scope['missing_local_source_fragments']),1 if only else 0)
                f=next(z for z in proj['scenes'][1]['original_narrator_fragments'] if z['kind']=='NO_NARRATOR_SPEECH_GAP' and z['original_samples'][0]==120000)
                self.assertEqual(f['original_samples'],[120000,132000]);self.assertEqual(f['local_samples'],[0,12000]);self.assertEqual(f['gap_source_ownership']['local_source_ids'],[] if only else u[1:])
                self.assertEqual(f['gap_source_ownership']['local_source_reference_status'],'HOLD_NO_LOCAL_SOURCE_REFERENCE_FOR_GAP_FRAGMENT' if only else 'ORIGINAL_LOCAL_SOURCE_REFERENCES_PRESENT_NOT_VISUAL_APPROVAL')
                self.assertIsNone(f['gap_source_ownership']['actual_scene_silence']);self.assertIsNone(f['gap_source_ownership']['actual_zero_pcm']);self.assertFalse(f['gap_source_ownership']['ambient_bed_authorized']);self.assertFalse(f['gap_source_ownership']['sfx_authorized'])
                self.assertEqual(len(proj['scenes'][1]['missing_local_gap_source_fragments']),1 if only else 0)
                self.assertFalse(proj['production_eligible']);self.assertFalse(scope['actual_scene_silence_verified']);self.assertFalse(scope['acoustic_carry_authorized'])
    def test_actual_old_numeric_gap_identity_false_passes_refused(self):
        for k in (0,1):
            src,r=source(k);a=SA.compile(src,r);j=J.compile(src,r,a);join=JOIN.compile(src,r,a,j);text,al=alignment(src,join)
            for f in ('intent','kind','reused-id','wrong-gap-id','changed-fragment','native-gap-clock','native-word-clock'):
                q=copy.deepcopy(al);intervals=q['silence_obligations']
                if f=='intent':intervals[2]['intent']='Invented sound carry'
                elif f=='kind':intervals[2]['kind']='ambient'
                elif f=='reused-id':
                    # Reuse start gap identity for separated final gap, with
                    # equal source refs to satisfy the old PT union check.
                    intervals[-1]['id']=intervals[0]['id'];intervals[-1]['source_ids']=intervals[0]['source_ids']
                elif f=='wrong-gap-id':intervals[0]['id']='invented-original-gap'
                elif f=='native-gap-clock':intervals[0]['native_exact'][1]=[999,1]
                elif f=='native-word-clock':q['words'][0]['native_exact'][0]=[999,1]
                else:
                    # Two adjacent fragments in one shot; old PT checks
                    # only exact partition, not original single gap/shot.
                    g=copy.deepcopy(intervals[0]);mid=[1,8];intervals[0]['time'][1]=mid;g['time'][0]=mid
                    intervals.insert(1,g)
                # Current PT only checks whole timeline and source-ref union.
                # All seven metadata mutations pass its structural partition.
                PT.intervals(q)
                with self.subTest(source=k,fault=f),self.assertRaises(ValueError):P.request(src,r,a,j,join,q,text)
if __name__=='__main__':unittest.main(verbosity=2)
