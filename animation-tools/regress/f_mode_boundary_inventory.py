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
        private=(*R.PERFORMANCE_REFERENCE_MODES,*R.SCENE_RUNTIME_MODES,R.SCENE_RUNTIME_MOTION_MODE,R.SCENE_NARRATION_REVIEW_MODE,R.SCENE_LOCAL_NARRATION_MODE,
            R.SCENE_ACTOR_INTRINSIC_MODE,R.TYPED_SCENE_INTRINSIC_MODE,R.SCENE_METRIC_WORK_MODE,
            *R.SCENE_LOCAL_METRIC_MODES,R.SCENE_PERFORMANCE_WORK_MODE,
            R.SUPPLIED_FRAME_PROOF,R.SUPPLIED_PROJECTION_PLATE,*R.SUPPLIED_PROJECTION_MEDIA,
            R.SUPPLIED_BACKGROUND_PLATE_MODE,*R.SUPPLIED_BACKGROUND_MEDIA_MODES)
        for mode in private:
            with self.subTest(mode=mode):
                self.assertIn(mode,R.CODE_GUARD_MODES)
                self.assertIn(mode,R.MEDIA_MODES)
                self.assertIn(mode,R.PRIVATE_GATE_READ_MODES)
        source_only=(R.POPULATION_MODE,R.PANEL_STATE_MODE,R.SCENE_NARRATION_PRE_NATIVE_MODE,R.TYPED_STORY_SOUND_MODE,R.SCENE_NARRATION_MODE,
            R.SCENE_DESIGN_INTENT_MODE,*R.TYPED_SCENE_SOURCE_MODES,*R.TYPED_SCENE_PROP_MODES,
            R.SUPPLIED_BACKGROUND_REQUEST_MODE,R.SUPPLIED_PROJECTION_REQUEST)
        for mode in source_only:
            with self.subTest(mode=mode):
                self.assertIn(mode,R.CODE_GUARD_MODES)
                self.assertNotIn(mode,R.MEDIA_MODES)
                self.assertNotIn(mode,R.PRIVATE_GATE_READ_MODES)

if __name__=='__main__':unittest.main()
