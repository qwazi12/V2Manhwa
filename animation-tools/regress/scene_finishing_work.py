"""Actual complete scene source numerical exposure/finishing controls.
No layer depth picture, media, artwork or provider invocation."""
import sys,tempfile,unittest,copy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import scene_finishing_work as F
from studio import scene_global_department_join as G
from regress.scene_global_department_join import fixture,docpin
from regress import scene_global_department_join as FIX
from regress.typed_story_scene_assembly import A,B
class Tests(unittest.TestCase):
    def test_two_actual_scene_exposure_proposals(self):
        with tempfile.TemporaryDirectory() as t:
            for i,text in enumerate((A,B)):
                h=Path(t)/str(i);h.mkdir();captured=[];real=G.J.scope
                def remember(*args):
                    q=real(*args);captured.append(args);return q
                rigsets=[];original=FIX.source_cases
                def capture(*args,**kwargs):
                    z=original(*args,**kwargs);rigsets.extend({i:a['rig'] for i,a in d['assets'].items()} for d in z[1]['departments']);return z
                with patch.object(G.J,'scope',side_effect=remember),patch.object(FIX,'source_cases',side_effect=capture):args=fixture(text,h)
                global_doc=G.scope(*args);gp=docpin('global',G.KIND,global_doc)
                # Select actual source scene 0 or later scene 1, no hard-coded
                # shot/story-specific numerical tuning.
                jp,j,_,_=args[2][i];ds,ps=captured[i]
                # Exact rig bytes can be recovered from the actual structural
                # asset scope fixture used to prepare views. Capture actual
                # actor-global fixture input in a separate hook below if needed.
                # The native rig fixture builder is deterministic per source;
                # use exact original rig metadata from actor view helper.
                rigmap=rigsets[i];q=[global_doc,gp,j,jp,ds['plan'],ds['stage'],ds['motion'],ds['camera_world'],ds['actor_drawing'],ds['actor_view'],ds['sound'],rigmap]
                d=F.scope(*q);self.assertFalse(d['production_ready']);self.assertFalse(d['actual_picture_plan_built']);self.assertFalse(d['provider_authorized']);self.assertTrue(d['canonical_contract_target']['required_roles'])
                self.assertEqual(d['exposure_status'],'NUMERIC_EXPOSURE_CANDIDATE',d['holds']);self.assertTrue(d['proposed_drawing_uses']);self.assertFalse(any(x['verdict']=='FAIL' for x in d['exposure_checks']))
                self.assertEqual(set(d['exposure_candidate']['rates']),{'24','48','60'})
                for fault in ('scene','global','motion','rig','promotion'):
                    z=copy.copy(q)
                    if fault=='scene':z[2]={**z[2],'scene':'foreign'}
                    elif fault=='global':z[1]={**z[1],'sha256':'f'*64}
                    elif fault=='motion':z[7]={**z[7],'native':dict(z[7]['native'],id='foreign')}
                    elif fault=='rig':z[-1]={}
                    elif fault=='promotion':z[9]={**z[9],'chosen_exposures':True}
                    with self.subTest(fault=fault):self.assertRaises(ValueError,F.scope,*z)
                intent=dict(format='audio-intent-1',narration='spoken',effects=True,reason='Test-only source narration intent')
                _,clock,ordinary,holds=F.visual_shot_scope(ds['plan']['scope']['plan'],ds['stage']['stage'],ds['motion']['motion'],intent)
                self.assertIsNone(ordinary);self.assertIsNone(clock['narration']);self.assertTrue(any('NARRATOR_ALIGNMENT' in h for h in holds))
    def test_private_read_refused(self):
        with patch.object(F.MA,'active',side_effect=F.MA.Refused('no current owner scope')),patch.object(F.PC,'exact') as read,patch.object(F.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=F.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(F.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):F.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        from studio import run as RUN,department_graph as DG,studio_app as APP,media_authority as MA,scene_runtime_receipts as RR
        st=dict(id='finish',run=['{py}',F.WORKER,F.MODE],inputs=['global','local'],makes=[F.declaration('o')],diagnostic=True)
        self.assertEqual(RUN.coordinator_mode(st),F.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(F.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(DG.declaration(F.MODE,'stage',{'output_id':'o'})[2],st['makes'])
        self.assertEqual(MA.roster({'stages':[st]},['finish'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],F.MODE)
        with self.assertRaisesRegex(ValueError,'exact signed private source read scope'):APP.verify_data_graph({'stages':[st]})
        for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['extra']),dict(st,inputs=['global'])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
if __name__=='__main__':unittest.main(verbosity=2)
