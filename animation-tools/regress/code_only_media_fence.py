"""Declaration checks only: no picture, no video, no codec."""
import sys,unittest,tempfile,json
from unittest.mock import patch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import run as R
class Tests(unittest.TestCase):
    def test_legacy_and_hidden_kind_media_declarations_refused(self):
        for k,p in [('film','master.dat'),('environment-layer-rgba','surface.bin'),('data','hidden.wav'),('cel','drawing.json'),('report','guide.png')]:
            s=dict(run=['{py}','legacy.py'],makes=[dict(id='output',kind=k,path=p)])
            self.assertTrue(R.media_stage(s))
        self.assertFalse(R.media_stage(dict(run=['{py}','data.py'],makes=[dict(id='metadata',kind='data',path='metadata.json')])))
    def test_actual_default_runner_blocks_legacy_before_process(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve();project=p/'project.json'
            project.write_text(json.dumps(dict(name='code-only fixture',stages=[dict(id='legacy',run=['{py}','nonexistent.py'],makes=[dict(id='movie',kind='film',path='movie.mov')])])))
            with patch.object(R.subprocess,'run',side_effect=AssertionError('unexpected subprocess')):
                report,code=R.run(project,p/'out',quiet=True)
            self.assertEqual(report['stages'][0]['state'],'BLOCKED')
            self.assertIn('code-only',report['stages'][0]['why'][0]);self.assertFalse((p/'out/movie.mov').exists())
if __name__=='__main__':unittest.main()
