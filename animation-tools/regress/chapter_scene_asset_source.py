"""Inert canonical panel metadata; no actual image bytes, keys or live grants."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from series import chapter_scene_asset_source as C
from regress.chapter_actor_global_boundary import F,header_only
from plan import story,readings as RD,schema as X
from assets import design_adoption as DA
from motion import worker as W
class Tests(unittest.TestCase):
    def test_two_chapter_control_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            cases=[('copper','Mira','walks',['workshop','yard','workshop'],['cup','crate','lamp']),('cedar','Niko','runs',['orchard','station'],['basket','bench']),('amber','Tari','waits',['hall','hall'],['box','pail'])]
            for name,who,verb,places,props in cases:
                with patch.object(F,'png',side_effect=header_only):q=F.fixture(h,name,who,verb,places,props)
                self.assertTrue(all(f.stat().st_size==24 for f in (h/name/'crops').iterdir()))
                files,reg=F.envelopes(q,who,verb,places,props);r=RD.compare(q['text'],files,reg,chapter_request=q)['reading'];s=story.text_source(q['text'],'typed story')
                scope=C.source_scope(q,s,r);work=C.jobs(scope);self.assertEqual(scope['reader_recorded_as'],'fixture')
                self.assertFalse(scope['source_artwork_approved']);self.assertFalse(scope['metric_calibrated']);self.assertEqual(set(b['subject']['canonical_entity'] for b in work),set(q['chapter_context']['registry_context']))
                canonical=name+':'+who.lower();a=next(x for x in work if x['subject']['canonical_entity']==canonical)
                self.assertEqual(a['subject']['asset_actor'],DA.stable_actor(canonical));self.assertEqual([p['panel'] for p in a['source_panels']],q['chapter_context']['ordered_panels'])
                self.assertEqual(len(scope['scenes']),3 if name=='copper' else 2 if name=='cedar' else 1)
                self.assertEqual(len(a['scene_uses']),len(scope['scenes']));self.assertIsNone(a['source_state_candidate']);self.assertTrue(any('STATE_OR_AUTHORIZED_PACK_UNKNOWN' in h for h in a['holds']))
                self.assertTrue(all(not x['state_verified'] and not x['reuse_authorized'] for x in a['scene_uses']));self.assertFalse(a['design_approved']);self.assertFalse(a['provider_authorized'])
                self.assertEqual([p for r in scope['scenes'] for p in r['panel_ids']],q['chapter_context']['ordered_panels'])
                for fault in ('source','reader','panel','actor','duplicate','future'):
                    bad=copy.deepcopy(q);rr=copy.deepcopy(r);ss=copy.deepcopy(s);ctx=bad['chapter_context']
                    if fault=='source':ss['sha256']='f'*64
                    elif fault=='reader':rr['source_sha256']='f'*64
                    elif fault=='panel':ctx['panels'][0]['crop_sha256']='f'*64
                    elif fault=='actor':ctx['panels'][0]['figures'][0]['entity']=name+':foreign'
                    elif fault=='duplicate':ctx['panels'][0]['figures'].append(copy.deepcopy(ctx['panels'][0]['figures'][0]))
                    elif fault=='future':ctx['registry_context'][canonical]['first_seen']=2
                    if fault in ('panel','actor','duplicate','future'):
                        # Re-seal forged package metadata but do not rewrite
                        # the actual independent source response context.
                        ctx['context_sha256']=X.sha({k:v for k,v in ctx.items() if k!='context_sha256'});bad['request_sha256']=X.sha({k:v for k,v in bad.items() if k!='request_sha256'})
                    with self.subTest(fault=fault):self.assertRaises(ValueError,C.source_scope,bad,ss,rr)
    def test_no_private_scope(self):
        self.assertTrue(C.roles(C.SOURCE,['data',C.CSR.KIND,C.RR.KIND,C.SN.SOURCE,C.SN.READING]))
        self.assertFalse(C.roles(C.SOURCE,['data','original-story-source-record',C.RR.KIND,C.SN.SOURCE,C.SN.READING]))
        self.assertTrue(C.roles(C.WORK,[C.SOURCE]));self.assertFalse(C.roles(C.WORK,['typed-scene-asset-source-authority']))
        for mode in C.MODES:
            with patch.object(C.MA,'active',side_effect=C.MA.Refused('no signed scope')),patch.object(C.PC,'exact') as read,patch.object(C.TREE,'selected_tree') as tree:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,fp='a'*64,sha256='b'*64)}}),id='x')
                self.assertEqual(C.gate(c)[0]['verdict'],'NEEDS REVIEW')
                with self.assertRaises(ValueError):C.stage_metadata(None,None,None,[],[],None,{},mode=mode,approved_media=True)
                read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
