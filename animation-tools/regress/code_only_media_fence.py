"""Declaration checks only: no picture, no video, no codec."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import run as R
class Tests(unittest.TestCase):
    def test_legacy_and_hidden_kind_media_declarations_refused(self):
        for k,p in [('film','master.dat'),('environment-layer-rgba','surface.bin'),('data','hidden.wav'),('cel','drawing.json'),('report','guide.png')]:
            s=dict(run=['{py}','legacy.py'],makes=[dict(id='output',kind=k,path=p)])
            self.assertTrue(R.media_stage(s))
        self.assertFalse(R.media_stage(dict(run=['{py}','data.py'],makes=[dict(id='metadata',kind='data',path='metadata.json')])))
if __name__=='__main__':unittest.main()
