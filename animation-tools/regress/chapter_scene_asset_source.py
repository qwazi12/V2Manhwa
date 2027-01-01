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
    def test_exact_registered_chapter_source_roles_and_early_graph_refusal(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,gateset as GS,policy as POL,scene_runtime_receipts as REC,registry as REG
        from regress.scene_intrinsic_binding import pin
        self.assertEqual(tuple(RUN.CHAPTER_SCENE_ASSET_MODES),C.MODES)
        self.assertEqual(REG.SUITES['chapter_scene_asset_source'],'regress/chapter_scene_asset_source.py')
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();p=h/'package.json';p.write_text('{}')
            pkg=dict(id='package',kind='data',files=[str(p)])
            rid='chapter-source-record';raw=RUN.stage_artifact_ids(pkg,h)[0]
            src=dict(id='replay',run=['{py}',RUN.CHAPTER_SCENE_WORKER,'chapter-current-source-replay'],inputs=[raw,'spec'],makes=[dict(id=rid,kind=C.CSR_KIND,path='chapter-source-record.json')])
            res=dict(id='research',run=['{py}',RUN.SERIES_RESEARCH_WORKER,RUN.SERIES_RESEARCH_MODE],inputs=[raw,rid],makes=[dict(id='research',kind=C.RR.KIND,path='series-research.json')])
            sw,sd,so=DG.declaration('normalize-source','normalize',{'output_id':'normalized'})
            rw,rd,ro=DG.declaration('normalize-reading','reader',{'output_id':'reading'})
            norm=dict(id='normalize',run=['{py}',sw,'normalize-source'],inputs=[raw,rid],makes=so)
            reading=dict(id='reader',run=['{py}',rw,'normalize-reading'],inputs=[raw,so[0]['id'],'a','b','reg','review','attest'],makes=ro)
            ids=[raw,rid,'research',so[0]['id'],ro[0]['id']];source=dict(id='source-scene',needs=['package','replay','research','normalize','reader'],inputs=ids,run=['{py}',C.WORKER,C.SOURCE],makes=[C.declaration(C.SOURCE,'source-scene')])
            work=dict(id='work-scene',needs=['source-scene'],inputs=['source-scene'],run=['{py}',C.WORKER,C.WORK],makes=[C.declaration(C.WORK,'work-scene')])
            self.assertTrue(RUN.chapter_scene_asset_inputs(source,[pkg,src,res,norm,reading],ids,h));self.assertTrue(RUN.chapter_scene_asset_inputs(work,[source],['source-scene'],h))
            for bad in (dict(src,diagnostic=True),dict(src,run=['{py}','other.py','fake']),dict(src,makes=[dict(id=rid,kind='original-story-source-record',path='original.json')])):
                with self.assertRaises(ValueError):RUN.chapter_scene_asset_inputs(source,[pkg,bad,res,norm,reading],ids,h)
            for st,kinds,gk in ((source,['data',C.CSR_KIND,C.RR.KIND,C.SN.SOURCE,C.SN.READING],'chapter-scene-source-context'),(work,[C.SOURCE],'chapter-scene-design-work')):
                mode=st['run'][2];o=st['makes'][0];fn,code=GS.routed(mode,gk)
                self.assertIs(fn,C.gate);self.assertIn(C.WORKER,code);self.assertTrue(all((ROOT/f).is_file() for f in code))
                self.assertEqual(POL.POLICY['gates'][mode][gk],C.rules(mode));self.assertEqual(RUN.coordinator_mode(st),mode);self.assertTrue(RUN.media_stage(st));self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(mode,RUN.CODE_GUARD_MODES);self.assertEqual(RUN.coordinator_execution(mode),'in-process-metadata')
                self.assertEqual(DG.declaration(mode,st['id'],{'output_id':o['id']}),(C.WORKER,'character-design',[o]))
                self.assertEqual(C.MA.roster({'stages':[st]},[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],mode)
                for bad in (dict(st,diagnostic=True),dict(st,guard_inputs=['extra']),dict(st,inputs=st['inputs']+['foreign'])):
                    with self.assertRaises(ValueError):RUN.coordinator_mode(bad)
                with patch.object(C.TREE,'selected_tree',side_effect=AssertionError('unexpected private source read')) as read:
                    with self.assertRaisesRegex(ValueError,'code-only'):RUN.coordinator_call(mode,None,{'stages':[st]},st['inputs'],[],None,declared=o)
                    with self.assertRaises(ValueError):RUN.coordinator_call(mode,None,{'stages':[st]},st['inputs'],[],None,declared=o,approved_media=True)
                    with self.assertRaisesRegex(ValueError,'canonical chapter source/cast ancestry'):APP.verify_data_graph({'stages':[st]})
                    read.assert_not_called()
                # Real registered receipt shape: only metadata fixture pins
                # and two code guards, never an actual owner approval.
                ps=[pin(i,k) for i,k in zip(st['inputs'],kinds)];gs=[pin('src:'+C.WORKER,'code'),pin('src:studio/scene_runtime_receipts.py','code')]
                A={x['id']:dict(x,draft=False) for x in ps+gs};rec={i:(h/i,a) for i,a in A.items()};b=b'fixture metadata only'
                w=REC.build(mode,False,o,b,rec,[q['id'] for q in ps],[q['id'] for q in gs]);files={o['path']:{'sha256':W.sha(b),'bytes':len(b)}}
                self.assertTrue(REC.matches(st,w,files,w['selected'],w['guards'],A))
                for fault in ('source','kind','guard','draft','mode','release'):
                    bad=copy.deepcopy(w);arts=copy.deepcopy(A)
                    if fault=='source':bad['selected'][0]['sha256']='e'*64
                    elif fault=='kind':bad['selected'][0]['kind']='original-story-source-record'
                    elif fault=='guard':bad['guards'].pop()
                    elif fault=='draft':arts[bad['selected'][0]['id']]['draft']=True
                    elif fault=='mode':bad['diagnostic']=True
                    else:bad['production_release']=True
                    self.assertFalse(REC.matches(st,bad,files,w['selected'],w['guards'],arts))
            # Inspect only project JSON, not even a source path, before a
            # signed stage grant. The actual ordinary runner rejects both
            # no-media and bare approved_media requests before load.
            project=h/'project.json'
            forged=dict(source,run=['{py}','fake.py','anything'],inputs=[],needs=[])
            project.write_bytes(W.canon(dict(name='forged-chapter',stages=[forged])))
            with self.assertRaisesRegex(RUN.Invalid,'exact private canonical chapter scene asset source/work producer required'):RUN.load(project,h/'out')
            project.write_bytes(W.canon(dict(name='canonical-chapter',stages=[source,work])))
            with patch.object(RUN,'load',side_effect=AssertionError('private source graph load before authorization')) as load:
                for approved in (False,True):
                    r,status=RUN.run(project,h/'out',approved_media=approved)
                    self.assertEqual(status,3);self.assertEqual(r['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
                load.assert_not_called()
    def test_no_private_scope(self):
        self.assertTrue(C.roles(C.SOURCE,['data',C.CSR_KIND,C.RR.KIND,C.SN.SOURCE,C.SN.READING]))
        self.assertFalse(C.roles(C.SOURCE,['data','original-story-source-record',C.RR.KIND,C.SN.SOURCE,C.SN.READING]))
        self.assertTrue(C.roles(C.WORK,[C.SOURCE]));self.assertFalse(C.roles(C.WORK,['typed-scene-asset-source-authority']))
        for mode in C.MODES:
            with patch.object(C.MA,'active',side_effect=C.MA.Refused('no signed scope')),patch.object(C.PC,'exact') as read,patch.object(C.TREE,'selected_tree') as tree:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,fp='a'*64,sha256='b'*64)}}),id='x')
                self.assertEqual(C.gate(c)[0]['verdict'],'NEEDS REVIEW')
                with self.assertRaises(ValueError):C.stage_metadata(None,None,None,[],[],None,{},mode=mode,approved_media=True)
                read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
