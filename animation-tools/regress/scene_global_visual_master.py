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
    def test_registered_per_rate_modes_and_exact_clip_receipt(self):
        from studio import run as RUN,department_graph as DG,scene_runtime_receipts as RR,policy as PL,studio_app as APP,lineage as LN
        from film import scene_global_visual_review as Q,mux_coordinator as MC
        import gateset as GS
        for rate in V.RATES:
            for mode,keys,gate,ver in [(M.CLIP,[V.KIND,'video','video'],'global-visual-clip',M.CLIP_RULE),(M.MASTER,[V.KIND,M.CLIP],'global-visual-master',M.MASTER_RULE),(Q.MODE,[V.KIND,M.CLIP,M.MASTER],'global-visual-review',Q.RULES)]:
                worker=Q.WORKER if mode==Q.MODE else M.WORKER;o=Q.declaration('global',rate) if mode==Q.MODE else M.declaration(mode,'global',rate);ids=['in'+str(i) for i in range(len(keys))];st=dict(id='global',run=['{py}',worker,mode],makes=[o],inputs=ids)
                self.assertEqual(RUN.coordinator_mode(st),mode);self.assertTrue(RUN.media_stage(st));self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(mode,RUN.CODE_GUARD_MODES);self.assertIn(mode,M.MA.ORDINARY_SCENE_PRIVATE)
                self.assertEqual(DG.declaration(mode,'global',{'output_id':'global','fps':rate})[2],[o]);self.assertIs(GS.ROUTES[mode][gate][0],Q.gate if mode==Q.MODE else M.gate);self.assertEqual(PL.POLICY['gates'][mode][gate],ver);self.assertRaises(APP.Held,APP.verify_data_graph,{'stages':[st]})
                self.assertEqual(M.MA.roster({'stages':[st]},['global'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],mode)
                for bad in (dict(st,diagnostic=True),dict(st,guard_inputs=['foreign']),dict(st,inputs=[ids[0]]*len(ids)),dict(st,makes=[dict(o,path='foreign.json')])):
                    self.assertRaises(ValueError,RUN.coordinator_mode,bad)
                guards=['src:'+worker,'src:studio/scene_runtime_receipts.py'];rec={i:(None,dict(pin(i,k),draft=False)) for i,k in [*zip(ids,keys),*[(i,'code') for i in guards]]}
                # Receipt only: inert metadata file identity; no media file
                # produced or registered and no approval/decoder implied.
                raw=b'inert receipt-only bytes';f=dict(sha256=M.W.sha(raw),bytes=len(raw));files={o['path']:f};S=MC.selected_pins(rec,ids);G=MC.selected_pins(rec,guards)
                if mode==M.CLIP:
                    w=MC.result(mode,rec,ids,guards,o,f);self.assertTrue(LN.visual_finish_matches(st,w,files,S,G));self.assertFalse(LN.visual_finish_matches(st,dict(w,mode='visual-video'),files,S,G));self.assertFalse(LN.visual_finish_matches(st,w,{o['path']:dict(f,bytes=1)},S,G))
                else:
                    w=RR.build(mode,False,o,raw,rec,ids,guards);self.assertTrue(RR.matches(st,w,files,S,G,{i:z[1] for i,z in rec.items()}));self.assertFalse(RR.matches(st,dict(w,rules='wrong'),files,S,G,{i:z[1] for i,z in rec.items()}))
        self.assertEqual(PL.POLICY['human'][Q.HUMAN],'reviewer')
        # Actual static producer/rate binding (no execution): alternative
        # valid declaration of another rate must fail the selected successor.
        oa=V.declaration('admission');a=dict(id='admission',run=['{py}',V.WORKER,V.MODE],makes=[oa],inputs=['x'+str(i) for i in range(10)])
        def local(i,r):
            from studio import role_output as RO
            return dict(id='local'+str(i),run=['{py}','film/visual_video.py','visual-video'],makes=[dict(id='clip'+str(i),kind='video',path=RO.scoped('clip'+str(i),f'visual-{r}.mov'),fps=r)],inputs=['candidate','motion','shots'])
        clips=[local(0,24),local(1,24)];out=M.declaration(M.CLIP,'global',24);st=dict(id='global',run=['{py}',M.WORKER,M.CLIP],makes=[out],inputs=['admission','clip0','clip1'],needs=['admission','local0','local1'])
        self.assertTrue(RUN.global_visual_successor_inputs(st,[a,*clips],st['inputs']))
        self.assertRaises(ValueError,RUN.global_visual_successor_inputs,st,[a,clips[0],local(1,48)],st['inputs'])
    def test_no_private_scope(self):
        for mode in M.MODES:
            c=NS(m=NS(d={'artifacts':{'test':dict(kind=mode,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='test')
            with patch.object(M.MA,'active',side_effect=M.MA.Refused('no independently signed private scope')),patch.object(M.PC,'exact',side_effect=AssertionError('private source read')) as read,patch.object(M.TREE,'selected_tree',side_effect=AssertionError('private selected scope read')) as tree,patch.object(M.VV,'isolated',side_effect=AssertionError('codec must not be invoked')) as codec,patch.object(M.VV,'readback',side_effect=AssertionError('decoder must not be invoked')) as dec:
                self.assertEqual(M.gate(c)[0]['verdict'],'NEEDS REVIEW');fn=M.stage_clip if mode==M.CLIP else M.stage_metadata
                self.assertRaises(ValueError,fn,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called();codec.assert_not_called();dec.assert_not_called()
        self.assertTrue(M.roles(M.CLIP,[V.KIND,'video','video']));self.assertFalse(M.roles(M.CLIP,[V.KIND,M.CLIP]));self.assertTrue(M.roles(M.MASTER,[V.KIND,M.CLIP]));self.assertFalse(M.roles(M.MASTER,[V.KIND,'video']))
if __name__=='__main__':unittest.main(verbosity=2)
