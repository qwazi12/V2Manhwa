"""Project-level profile selection only. No scene data or production invocation."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'studio')]
from render import prop_raster_requests as PR
from studio import optical_profile as profiles
from studio import department_graph as DG, run as RUN


class ProjectProfile(unittest.TestCase):
    def test_scoped_project_request(self):
        stage = 'prop-request'
        worker, department, outputs = DG.declaration(PR.MODE, stage, dict(output_id=stage))
        project = dict(render_mode='ordinary-prop', stages=[
            dict(id=stage,run=['{py}',worker,PR.MODE],department=department,
                 needs=['request','work','layers'],inputs=['request','work','layers'],makes=outputs)])
        frozen = copy.deepcopy(project)
        profile = PR.request_profile(project)
        self.assertEqual(outputs,[PR.declaration(stage)])
        self.assertEqual(RUN.coordinator_mode(project['stages'][0]), PR.MODE)
        self.assertEqual(worker, PR.WORKER)
        self.assertEqual(profile,profiles.MODES[0])
        self.assertEqual(PR.request_profile(dict(project,render_mode='optical')),'optical')
        self.assertEqual(project,frozen)
        self.assertTrue(RUN.media_stage(project['stages'][0]))
        with self.assertRaises(ValueError):
            PR.project_plan(project, {}, {}, {}, {}, {})

    def test_cross_profile_is_never_a_fallback(self):
        for marker in (None,True,'unknown'):
            with self.assertRaises(ValueError):
                PR.request_profile(dict(render_mode=marker,stages=[]))
        for kind in profiles.forbidden('ordinary-prop'):
            bad = dict(render_mode='ordinary-prop', stages=[dict(id='foreign',makes=[dict(kind=kind)])])
            with self.assertRaises(ValueError):
                PR.request_profile(bad)
        with self.assertRaises(ValueError):
            PR.request_profile(dict(render_mode='ordinary-prop',environment_mode='supplied-source',stages=[]))


if __name__=='__main__':
    unittest.main()
