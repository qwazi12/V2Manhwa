"""Actual current trusted mode boundary inventory; no execution/media.

Shared route maps are edited by multiple isolated code lanes. Fail if an
integration drops a required private-read mode, or turns an ordinary source
metadata route into a media operation without an explicit contract change.
"""
import unittest
from studio import run as R

class Tests(unittest.TestCase):
    def test_no_duplicate_mode_and_private_read_is_always_media(self):
        for name in ('CODE_GUARD_MODES','MEDIA_MODES','PRIVATE_GATE_READ_MODES'):
            actual=getattr(R,name)
            self.assertEqual(len(actual),len(set(actual)),name)
        self.assertTrue(set(R.PRIVATE_GATE_READ_MODES)<=set(R.MEDIA_MODES))
        # The historical return transport has its own explicitly scoped
        # worker contract. Every other current media-mode token is guarded.
        self.assertEqual(set(R.MEDIA_MODES)-set(R.CODE_GUARD_MODES),{'returns'})
    def test_exact_new_source_private_read_modes_survive_multi_lane_merges(self):
        private=(R.SCENE_LOCAL_AUDIO_INTENT_MODE,*R.CHAPTER_SCENE_ASSET_MODES,R.SCENE_GLOBAL_PHYSICAL_WORK_MODE,*R.PERFORMANCE_REFERENCE_MODES,*R.SCENE_RUNTIME_MODES,R.SCENE_RUNTIME_ACOUSTIC_WORK_MODE,R.SCENE_RUNTIME_SOUND_ROSTER_MODE,R.SCENE_RUNTIME_SOUND_MODE,R.SCENE_RUNTIME_CALIBRATION_MODE,R.SCENE_RUNTIME_PHYSICAL_MODE,R.SCENE_ACTOR_DRAWING_WORK_MODE,R.SCENE_ACTOR_VIEW_WORK_MODE,R.SCENE_DEPARTMENT_JOIN_MODE,R.SCENE_ENVIRONMENT_VIEW_MODE,R.SCENE_RUNTIME_MOTION_MODE,R.SCENE_RUNTIME_CAMERA_MODE,R.SCENE_ENVIRONMENT_MODE,R.SCENE_NARRATION_REVIEW_MODE,R.SCENE_LOCAL_NARRATION_MODE,
            R.SCENE_ACTOR_INTRINSIC_MODE,R.TYPED_SCENE_INTRINSIC_MODE,R.SCENE_METRIC_WORK_MODE,
            *R.SCENE_LOCAL_METRIC_MODES,R.SCENE_PERFORMANCE_WORK_MODE,
            R.SUPPLIED_FRAME_PROOF,R.SUPPLIED_PROJECTION_PLATE,*R.SUPPLIED_PROJECTION_MEDIA,
            R.SUPPLIED_BACKGROUND_PLATE_MODE,*R.SUPPLIED_BACKGROUND_MEDIA_MODES)
        for mode in private:
            with self.subTest(mode=mode):
                self.assertIn(mode,R.CODE_GUARD_MODES)
                self.assertIn(mode,R.MEDIA_MODES)
                self.assertIn(mode,R.PRIVATE_GATE_READ_MODES)
        source_only=(R.RECURRING_STATE_MODE,R.POPULATION_MODE,R.PANEL_STATE_MODE,R.SCENE_NARRATION_PRE_NATIVE_MODE,R.TYPED_STORY_SOUND_MODE,R.SCENE_NARRATION_MODE,
            R.SCENE_DESIGN_INTENT_MODE,*R.TYPED_SCENE_SOURCE_MODES,*R.TYPED_SCENE_PROP_MODES,
            R.SUPPLIED_BACKGROUND_REQUEST_MODE,R.SUPPLIED_PROJECTION_REQUEST)
        for mode in source_only:
            with self.subTest(mode=mode):
                self.assertIn(mode,R.CODE_GUARD_MODES)
                self.assertNotIn(mode,R.MEDIA_MODES)
                self.assertNotIn(mode,R.PRIVATE_GATE_READ_MODES)

    def test_scene_runtime_diagnostics_have_real_signed_scope_roster(self):
        from studio import media_authority as MA,department_graph as DG
        for mode,n in ((R.SCENE_GLOBAL_PHYSICAL_WORK_MODE,2),(R.SCENE_RUNTIME_CALIBRATION_MODE,2),(R.SCENE_RUNTIME_PHYSICAL_MODE,1),(R.SCENE_ACTOR_DRAWING_WORK_MODE,6),(R.SCENE_ACTOR_VIEW_WORK_MODE,2),(R.SCENE_DEPARTMENT_JOIN_MODE,9),(R.SCENE_ENVIRONMENT_VIEW_MODE,2),(R.SCENE_RUNTIME_SOUND_MODE,3),(R.SCENE_RUNTIME_MOTION_MODE,5),(R.SCENE_RUNTIME_CAMERA_MODE,5),(R.SCENE_ENVIRONMENT_MODE,3)):
            worker,_,outs=DG.declaration(mode,mode,dict(output_id=mode))
            s=dict(id=mode,run=['{py}',worker,mode],inputs=['in'+str(i) for i in range(n)],makes=outs,diagnostic=True)
            self.assertEqual(MA.roster({'stages':[s]},[mode],R.coordinator_mode,R.MEDIA_MODES)[0]['mode'],mode)
            for bad in (dict(s,diagnostic=False),dict(s,inputs=s['inputs'][:-1])):
                with self.assertRaises(ValueError):MA.roster({'stages':[bad]},[mode],R.coordinator_mode,R.MEDIA_MODES)

if __name__=='__main__':unittest.main()
