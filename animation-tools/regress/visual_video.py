import sys,unittest
from pathlib import Path
from unittest.mock import patch
from fractions import Fraction
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates')]
import run as RUN
from film import visual_video as V
from render import observed_render as O
from studio import department_graph as DG
class Tests(unittest.TestCase):
    def fixture(self):
        size=[2,3];r=24
        stream=dict(codec_type='video',codec_name='h264',pix_fmt='gbrp',width=2,height=3,avg_frame_rate='24/1',r_frame_rate='24/1',start_pts=0,time_base='1/24000',duration_ts=2000)
        rows=[dict(decoded_bgr_sha256=h*64) for h in 'ab']
        hashes=V.parse_framehash(('#tb 0: 1/24\n0,0,0,1,18,'+'a'*64+'\n0,1,1,1,18,'+'b'*64).encode())
        pts=[dict(media_type='video',pts=n*1000,best_effort_timestamp=n*1000,duration=1000) for n in range(2)]
        return size,r,stream,rows,hashes,pts
    def test_stream_hash_clock(self):
        size,r,s,rows,h,pts=self.fixture();V.verify_records([s],h,size,r,rows);V.verify_pts(pts,r,2)
    def test_stream_hash_faults(self):
        size,r,s,rows,h,pts=self.fixture()
        for streams,hs in [([s,dict(codec_type='audio')],h),([dict(s,start_pts=1)],h),([s],h[::-1]),([s],h[:1]),([s],[(Fraction(0),Fraction(1,24),18,'f'*64),h[1]])]:
            with self.assertRaises(ValueError):V.verify_records(streams,hs,size,r,rows)
        pts[1]['pts']=999
        with self.assertRaises(ValueError):V.verify_pts(pts,r,2)
    def test_no_authority(self):
        with patch.object(V.CW,'selected_tree',side_effect=AssertionError('source touched')),patch.object(V.subprocess,'Popen',side_effect=AssertionError('codec touched')):
            with self.assertRaises(ValueError):V.stage(None,None,None,[],[],None,{},approved_media=True)
            with self.assertRaises(ValueError):O.stage(None,None,None,[],[],None,{},approved_media=True)
    def test_forged_observation(self):
        self.assertFalse(O.SW.current_trust({'source':'observer','receipt':{'observer':'forged'}},{'picture_sha256':'a'*64,'pixels_sha256':'b'*64},{},{},[])[0])
    def test_declaration_mode(self):
        s=dict(id='clip',run=['{py}','film/visual_video.py','visual-video'],cwd='.',inputs=['a','b','c'],makes=[dict(id='clip',kind='video',path='visual-24.mov',fps=24)])
        self.assertEqual(RUN.coordinator_mode(s),'visual-video')
        self.assertIn('visual-video',RUN.MEDIA_MODES);self.assertIn('observed-render',RUN.PRIVATE_GATE_READ_MODES)
        with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,diagnostic=True))
        with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,inputs=['a','b']))
if __name__=='__main__': unittest.main()
