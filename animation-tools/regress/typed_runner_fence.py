"""Disposable declaration checks only. No workers or media."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import legacy_fence as fence, run as runner


class Tests(unittest.TestCase):
    def test_path_alias_changes_and_working_directories(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'alias').symlink_to(root/'ordinary.py')
            a = dict(id='first',run=['{py}','alias'])
            b = dict(id='second',run=['{py}','alias'],needs=['first'])
            c = dict(id='third',cwd='other',run=['{py}','alias'])
            doc = dict(stages=[a,b,c])
            self.assertEqual(fence.issues(doc,root),[])
            (root/'alias').unlink()
            (root/'alias').symlink_to(root/'plan'/'chapter34.py')
            self.assertEqual([r.split(':')[0] for r in fence.issues(doc,root)],['first','second'])
            a['diagnostic'] = True
            self.assertEqual([r.split(':')[0] for r in fence.issues(doc,root)],['second'])
            for path in fence.LEGACY:
                self.assertTrue(fence.issues(dict(stages=[dict(id='stage',run=['{py}',path])]),root))
            self.assertTrue(fence.issues(dict(stages=[dict(id='stage',run=['{py}','-m','film.jobs'])]),root))

    def test_coordinator_still_checks_each_declaration(self):
        from studio import chapter_scene_completion as C
        inputs = ['input-'+str(i) for i in range(len(C.ROLES)+8)]
        stage = dict(id='final',run=['{py}',C.WORKER,C.MODE],inputs=inputs,makes=[C.declaration('record')])
        self.assertEqual(runner.coordinator_mode(stage),C.MODE)
        with self.assertRaises((ValueError,runner.Invalid)):
            runner.coordinator_mode(dict(stage,inputs=inputs+inputs[:1]))
        self.assertEqual(runner.coordinator_mode(stage),C.MODE)
        with self.assertRaises(TypeError):
            runner._COORDINATOR_MODES[C.WORKER] = ()


if __name__=='__main__':
    unittest.main()
