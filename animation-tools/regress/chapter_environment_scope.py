"""Actual canonical chapter source/metric documentary scope, inert metadata only."""
import copy,tempfile,unittest,sys
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace as NS
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import chapter_environment_scope as E
from regress import chapter_scene_metric_scope as Fixture
from plan import chapter_native_record as NR
from series import chapter_coverage_record as CC
class Tests(unittest.TestCase):
    def test_one_and_many_actual_scene_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for a in [('ivy','Mira','walks',['workshop','yard','workshop'],['lamp','crate','bell']),('fir','Niko','waits',['orchard','orchard'],['basket','pail'])]:
                d=Fixture.Tests().source(Path(t).resolve(),*a);m=E.B.compile_scope(*d);z=E.scope(*d,m)
                self.assertEqual(z['origin'],'canonical-chapter-panels');self.assertEqual(z['exports'],m['exports']);self.assertTrue(z['production_blocking']);self.assertFalse(z['production_release'])
                self.assertEqual([s['canonical_location'] for s in z['scenes']],[s['canonical_location'] for s in m['scenes']]);self.assertEqual([p['panel'] for s in z['scenes'] for p in s['source_panel_uses']],d[0]['chapter_context']['ordered_panels'])
                for s,q in zip(z['scenes'],m['scenes']):
                    self.assertEqual(s['original_global_frames'],q['original_global_frames']);self.assertEqual(s['new_global_frames'],q['new_global_frames']);self.assertIsNone(s['actual_weather']);self.assertIsNone(s['actual_layout']);self.assertTrue(all(p['local_shot_uses'] and p['actual_lighting'] is None for p in s['source_panel_uses']))
                for k in ('scene','panel','clock','source','state','omit'):
                    b=copy.deepcopy(m)
                    if k=='scene':b['scenes'][0]['canonical_location']='foreign'
                    elif k=='panel':b['scenes'][0]['source_panel_roles'][0]['analysis_sha256']='e'*64
                    elif k=='clock':b['scenes'][0]['new_global_frames'][1]+=2
                    elif k=='source':b['request_sha256']='f'*64
                    elif k=='state':b['scenes'][0]['metric_approved']=True
                    else:b['scenes'].pop()
                    with self.assertRaises(ValueError):E.scope(*d,b)
    def test_registered_private_boundary(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,scene_runtime_receipts as REC,policy as POL,gateset as GS,media_authority as MA
        from regress.scene_intrinsic_binding import pin
        from motion import worker as W
        C,B=E.C,E.B;o=E.declaration('env-work')
        stages=[dict(id='source-work',diagnostic=False,run=['{py}',C.WORKER,C.WORK],inputs=['source-auth'],makes=[C.declaration(C.WORK,'source-work')]),dict(id='metric-work',diagnostic=True,run=['{py}',B.WORKER,B.MODE],inputs=['source-work',NR.SCHEDULE,CC.KIND],makes=[B.declaration('metric-work')])]
        st=dict(id='env-work',diagnostic=True,needs=[x['id'] for x in stages],inputs=['source-work','metric-work'],run=['{py}',E.WORKER,E.MODE],makes=[o]);self.assertEqual(RUN.coordinator_mode(st),E.MODE);self.assertTrue(RUN.chapter_environment_inputs(st,stages,st['inputs']));self.assertEqual(DG.declaration(E.MODE,'env-work',{'output_id':'env-work'}),(E.WORKER,'background',[o]));self.assertEqual(POL.POLICY['gates'][E.KIND][E.KIND],E.RULES);self.assertIs(GS.routed(E.KIND,E.KIND)[0],E.gate)
        self.assertTrue(E.MODE in RUN.MEDIA_MODES and E.MODE in RUN.PRIVATE_GATE_READ_MODES and E.MODE in RUN.CODE_GUARD_MODES);self.assertEqual(MA.roster({'stages':[st]},[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],E.MODE)
        for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['foreign'])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
        for fault in ('source-draft','metric-approved','foreign','generic'):
            bad=copy.deepcopy(stages)
            if fault=='source-draft':bad[0]['diagnostic']=True
            elif fault=='metric-approved':bad[1]['diagnostic']=False
            elif fault=='foreign':bad[1]['inputs'][0]='other-work'
            else:bad[1]['run']=['{py}','fake.py','fake']
            self.assertRaises(ValueError,RUN.chapter_environment_inputs,st,bad,st['inputs'])
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();project=h/'project.json';project.write_bytes(W.canon(dict(name='private-chapter',stages=[st])))
            with patch.object(RUN,'load',side_effect=AssertionError('private source read before permission')) as read:
                for approved in (False,True):
                    r,status=RUN.run(project,h/'out',approved_media=approved);self.assertEqual(status,3);self.assertEqual(r['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
                read.assert_not_called()
            with patch.object(E.TREE,'selected_tree',side_effect=AssertionError('unapproved source read')) as read:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=E.KIND,draft=True,version=1,fp='a'*64,sha256='b'*64)}}),id='x');self.assertEqual(E.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,E.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called()
                for approved in (False,True):
                    self.assertRaises(ValueError,RUN.coordinator_call,E.MODE,None,{'stages':[st]},st['inputs'],[],None,declared=o,approved_media=approved)
                read.assert_not_called()
                with self.assertRaisesRegex(ValueError,'canonical chapter source/cast ancestry'):APP.verify_data_graph({'stages':[st]})
            forged=dict(st,run=['{py}','fake.py','fake'],inputs=[],needs=[]);project.write_bytes(W.canon(dict(name='forged',stages=[forged])))
            with self.assertRaisesRegex(RUN.Invalid,'exact private chapter environment work producer required'):RUN.load(project,h/'out')
            kinds=[C.WORK,B.KIND];ps=[pin(i,k) for i,k in zip(st['inputs'],kinds)];gs=[pin('src:'+E.WORKER,'code'),pin('src:studio/scene_runtime_receipts.py','code')];A={x['id']:dict(x,draft=x['kind']==B.KIND) for x in ps+gs};rec={i:(h/i,a) for i,a in A.items()};b=b'inert source metadata receipt';w=REC.build(E.MODE,True,o,b,rec,[q['id'] for q in ps],[q['id'] for q in gs]);files={o['path']:{'sha256':W.sha(b),'bytes':len(b)}}
            self.assertTrue(REC.matches(st,w,files,w['selected'],w['guards'],A))
            for k in kinds:
                bad=copy.deepcopy(A);i=next(i for i,a in bad.items() if a['kind']==k);bad[i]['draft']=not bad[i]['draft'];self.assertFalse(REC.matches(st,w,files,w['selected'],w['guards'],bad))
if __name__=='__main__':unittest.main(verbosity=2)
