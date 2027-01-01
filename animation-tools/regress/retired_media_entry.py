"""Direct historical media CLIs and private preview refuse before I/O.
Uses only invalid nonexistent paths and subprocess Python command seeking
the explicit refusal; no media or provider operation is executed.
"""
import subprocess,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio')]
class Tests(unittest.TestCase):
    def test_legacy_entry_refuses_early(self):
        for f in ('film/sound.py','grey3d/storyboard.py','grey3d/render.py','shot-test-01/assemble.py','film/plates.py','film/sheets.py','finish/assemble.py','finish/guides.py'):
            with self.subTest(file=f),tempfile.TemporaryDirectory() as t:
                p=subprocess.run([sys.executable,str(R/f),'nonexistent-owner-project'],cwd=t,capture_output=True,text=True,timeout=5)
                self.assertNotEqual(p.returncode,0)
                self.assertIn('RETIRED LEGACY MEDIA',p.stderr+p.stdout)
                self.assertEqual(list(Path(t).iterdir()),[])
    def test_private_callback_cannot_authorize(self):
        from motion import preview_proof as P,blender_preview_worker as B
        class NoRead:
            def __getattribute__(self,name):raise AssertionError('must refuse before touching project or backend')
        with self.assertRaisesRegex(P.Bad,'no current signed media-run route'):
            P.execute(NoRead(),'/no-render',authorize_media=lambda _:True)
        with self.assertRaisesRegex(ValueError,'no current signed media-run route'):
            B.blender_entry(['--approved-grey-preview','nonexistent','anything','x'])
if __name__=='__main__':unittest.main(verbosity=2)
