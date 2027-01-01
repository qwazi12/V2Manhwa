"""Old direct image call must fail before write or process creation."""
import sys, tempfile, subprocess, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'gate')]
import common
from finish import art_worker
class Boundary(unittest.TestCase):
    def test_common_fails_pre_io(self):
        with tempfile.TemporaryDirectory() as d, patch('subprocess.run') as proc:
            p=Path(d)/'missing'
            for draw in (False,True):
                with self.assertRaisesRegex(RuntimeError,'legacy provider route disabled'):
                    common.ask(p,'job',{},'input',draw=draw)
            proc.assert_not_called();self.assertFalse(p.exists())
    def test_art_worker_preserves_existing_file(self):
        with tempfile.TemporaryDirectory() as d, patch('subprocess.run') as proc:
            p=Path(d); marker=p/'drawn.png';marker.write_bytes(b'fixture-not-media')
            with self.assertRaisesRegex(RuntimeError,'legacy provider route disabled'):
                art_worker.codex(p,p/'guide',[],'unused',(1,1))
            self.assertEqual(marker.read_bytes(),b'fixture-not-media');proc.assert_not_called()
            with self.assertRaisesRegex(RuntimeError,'legacy provider route disabled'):
                art_worker.run([],p/'new')
            self.assertFalse((p/'new').exists())
    def test_direct_scripts_stop_before_parsing(self):
        for file in ('gate/draw.py','gate/image_gate.py','analyse_chapter.py','research_series.py'):
            p=subprocess.run([sys.executable,str(ROOT/file)],capture_output=True,text=True)
            self.assertNotEqual(p.returncode,0);self.assertIn('legacy provider route disabled',p.stderr)
if __name__=='__main__':unittest.main()
