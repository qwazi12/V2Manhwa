"""Original source numeric and exact inert clip/master contract controls.
No video/images, codec process, actual signature, asset or provider access."""
import sys,tempfile,unittest,copy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from film import scene_global_visual_master as M,scene_global_visual_admission as V
from regress.scene_global_visual_admission import fixture,docpin,pin
from regress.typed_story_scene_assembly import A,B
class Tests(unittest.TestCase):
    def test_exact_two_source_clip_descriptor(self):
        with tempfile.TemporaryDirectory() as t:
            for i,text in enumerate((A,B)):
                p=Path(t)/str(i);p.mkdir();a=V.scope(*fixture(text,p));ap=docpin('visual-admission',V.KIND,a)
                for rate in V.RATES:
                    k=str(rate);o=M.declaration(M.CLIP,'global-'+k,rate);cp=pin(o['id'],M.CLIP,M.W.sha(('inert-'+text+k).encode()));identity=dict(sha256=cp['sha256'],bytes=100)
                    size,rows=M.expected_rows(a,rate);self.assertEqual(len(rows),a['clock']['exports'][k]);self.assertEqual(size,a['canvas'])
                    m=M.descriptor(a,ap,cp,rate,identity,{'ffmpeg':'inert','ffprobe':'inert'},'a'*64)
                    self.assertEqual(m['frames_sha256'],a['rates'][k]['ordered_frame_roster_sha256']);self.assertEqual(m['measurement']['ordered_decoded_bgr_sha256'],V.hashrows([x['decoded_bgr_sha256'] for x in rows]));self.assertTrue(m['actual_video_decoded']);self.assertFalse(m['visual_reviewed']);self.assertFalse(m['production_release']);self.assertEqual(m['cut_review'],a['cut_review'])
                    self.assertRaises(ValueError,M.descriptor,a,ap,cp,rate,dict(identity,sha256='f'*64),{},'a'*64)
                    cmd=M.concat_command('/private/tools/ffmpeg',rate,Path('/private/whole.mov'));self.assertIn('-an',cmd);self.assertIn('-safe',cmd);self.assertIn(f'settb=1/24000,setpts=N*{24000//rate}',cmd);self.assertNotIn('-r',cmd)
                    self.assertEqual(M.concat_list(len(a['scenes'])),('ffconcat version 1.0\n'+''.join(f'file s{i}.mov\n' for i in range(len(a['scenes'])))).encode())
                for fault in ('missing','duplicate','gap','wrong-tick','foreign-clip','bad-hash','wrong-clock','authority'):
                    b=copy.deepcopy(a);r=b['scenes'][-1]['rates']['24']
                    if fault=='missing':b['scenes'].pop()
                    elif fault=='duplicate':b['scenes'].append(b['scenes'][0])
                    elif fault=='gap':r['destination_frames'][0]+=1
                    elif fault=='wrong-tick':r['native_step']-=1
                    elif fault=='foreign-clip':r['clip']['id']=b['scenes'][0]['rates']['24']['clip']['id']
                    elif fault=='bad-hash':r['ordered_bgr_sha256'][0]='f'*64
                    elif fault=='wrong-clock':b['global_samples'][1]+=1
                    else:b['whole_visual_reviewed']=True
                    with self.subTest(fault=fault):self.assertRaises(ValueError,M.expected_rows,b,24)
    def test_no_private_scope(self):
        for mode in M.MODES:
            c=NS(m=NS(d={'artifacts':{'test':dict(kind=mode,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='test')
            with patch.object(M.MA,'active',side_effect=M.MA.Refused('no independently signed private scope')),patch.object(M.PC,'exact',side_effect=AssertionError('private source read')) as read,patch.object(M.TREE,'selected_tree',side_effect=AssertionError('private selected scope read')) as tree,patch.object(M.VV,'isolated',side_effect=AssertionError('codec must not be invoked')) as codec,patch.object(M.VV,'readback',side_effect=AssertionError('decoder must not be invoked')) as dec:
                self.assertEqual(M.gate(c)[0]['verdict'],'NEEDS REVIEW');fn=M.stage_clip if mode==M.CLIP else M.stage_metadata
                self.assertRaises(ValueError,fn,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called();codec.assert_not_called();dec.assert_not_called()
        self.assertTrue(M.roles(M.CLIP,[V.KIND,'video','video']));self.assertFalse(M.roles(M.CLIP,[V.KIND,M.CLIP]));self.assertTrue(M.roles(M.MASTER,[V.KIND,M.CLIP]));self.assertFalse(M.roles(M.MASTER,[V.KIND,'video']))
if __name__=='__main__':unittest.main(verbosity=2)
