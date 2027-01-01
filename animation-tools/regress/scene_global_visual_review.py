"""Actual global source review unit/response contract data-only controls.
No media, real reviewer key/signature, provider, codec or image."""
import copy,sys,tempfile,unittest,json
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from film import scene_global_visual_review as R,scene_global_visual_master as M,scene_global_visual_admission as V
from regress.scene_global_visual_admission import fixture,docpin,pin
from regress.typed_story_scene_assembly import A,B
class Tests(unittest.TestCase):
    def test_review_scope_and_observation_faults(self):
        with tempfile.TemporaryDirectory() as t:
            for n,text in enumerate((A,B)):
                h=Path(t)/str(n);h.mkdir();a=V.scope(*fixture(text,h));ap=docpin('admission',V.KIND,a);key=h/'trust';key.mkdir();(key/'roles.json').write_text(json.dumps({'actual-reviewer':'reviewer','owner-alias':'owner','reviewer-alias':'reviewer'}))
                for rate in V.RATES:
                    cp=pin('clip'+str(rate),M.CLIP);d=M.descriptor(a,ap,cp,rate,dict(sha256=cp['sha256'],bytes=100),{},'a'*64);mp=docpin('master'+str(rate),M.MASTER,d);units=R.units(a,d,ap,mp,cp)
                    covered=[i for q in units if q['scope']['kind']=='whole-visual-scene' for i in q['scope']['frame_ids']];self.assertEqual(covered,list(range(d['frames_n'])))
                    self.assertEqual(len([q for q in units if q['scope']['kind']!='whole-visual-scene']),len(a['cut_review']))
                    req=dict(format=R.HUMAN_RULE,project='fixture',source_scope_sha256=d['source_scope_sha256'],source_event=d['source_event'],source=d['source'],reading=d['reading'],join_sha256=d['join_sha256'],source_work=d['source_work'],global_native_range=d['global_native_range'],global_samples=d['global_samples'],size=d['size'],cut_review_sha256=R.SEM.sha(d['cut_review']),admission=ap,clip=cp,master=mp,rate=rate,frames_n=d['frames_n'],frames_sha256=d['frames_sha256'],decoded_witness_sha256='b'*64,units=units,excluded_owners=[dict(principal='owner-alias',key_id='owner-key')],authority='EXACT_ACTUAL_GLOBAL_VISUAL_REVIEW_WORK_ORDER_ONLY',approved=False,release=False)
                    obs=[dict(id=z['id'],scope_sha256=z['scope_sha256'],frames=z['frames'],frame_ids_sha256=z['frame_ids_sha256'],rate=rate,examined=True,verdict='PASS',observed='Inert fixture response shape only; no actual artwork or viewer.',defects=[]) for z in units]
                    E=R.SEM.validate_observations(req,obs);v=dict(by='actual-reviewer',key_id='inert-independent-key',event='fixture-only',verdict='PASS',evidence=E);m=NS(trust=key,d={'verdicts':[]},verdict=lambda *args:v,_signed=lambda *args,**kw:'')
                    # This mock explicitly tests normalized signed evidence
                    # structure only; no cryptographic approval occurred.
                    result=R.consume(m,mp,req);self.assertTrue(result['actual_global_visual_reviewed']);self.assertFalse(result['production_release']);self.assertFalse(result['audio_verified']);self.assertEqual(result['reviewed_units'],len(obs))
                    for bad in (dict(v,by='owner-alias'),dict(v,key_id='owner-key'),dict(v,evidence=E[:-1]),dict(v,verdict='NEEDS REVIEW'),dict(v,evidence=[dict(E[0],request_sha256='f'*64),*E[1:]])):
                        with patch.object(m,'verdict',return_value=bad):self.assertRaises(ValueError,R.consume,m,mp,req)
                    wrong=copy.deepcopy(obs);wrong[0]['examined']=False;self.assertRaises(ValueError,R.SEM.validate_observations,req,wrong)
                    wrong=copy.deepcopy(obs);wrong[0]['rate']=48 if rate!=48 else 24;self.assertRaises(ValueError,R.SEM.validate_observations,req,wrong)
                    wrong=copy.deepcopy(obs);wrong[0]['defects']=[dict(frame=wrong[0]['frames'][0],observed='inert defect')];self.assertRaises(ValueError,R.SEM.validate_observations,req,wrong)
                    bad=copy.deepcopy(d);bad['clip']['id']='foreign';self.assertRaises(ValueError,R.units,a,bad,ap,mp,cp)
    def test_no_private_scope(self):
        c=NS(m=NS(d={'artifacts':{'x':dict(kind=R.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
        with patch.object(R.MA,'active',side_effect=R.MA.Refused('no exact private source scope')),patch.object(R.PC,'exact',side_effect=AssertionError('private source read')) as read,patch.object(R.TREE,'selected_tree',side_effect=AssertionError('private selected read')) as tree:
            self.assertEqual(R.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,R.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
