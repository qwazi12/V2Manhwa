"""Actual numerical canonical chapter runtime projection; no real approvals."""
import copy,tempfile,unittest,sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from motion import chapter_scene_runtime as R,chapter_scene_local_metric as L,worker as W
from regress.chapter_scene_local_metric import cases
from regress.scene_intrinsic_binding import pin

def case(args):
    q,S,rd,work=args[:4];metric_proof=L.numeric(*args)
    wp=pin('metric-work',L.M.KIND);metric=dict(format=L.AR,work=wp,source_event=work['source_event'],proof=metric_proof,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',physical_state_verified=False,physical_support_verified=False,production_release=False)
    mp=pin('local-metric',L.RETURN);mp['sha256']=W.sha(W.canon(metric)+b'\n')
    review=R.source_plan(q,S,rd,work,wp,metric,mp)
    plan=dict(format=R.rules(R.PLAN),review=pin('inert-review',R.REVIEW),scope=review,reviews={},authority='CURRENT_SIGNED_CHAPTER_LOCAL_RUNTIME_PLAN_ONLY',production_release=False,physical_state_verified=False)
    pp=pin('local-runtime',R.PLAN);pp['sha256']=W.sha(W.canon(plan)+b'\n')
    return [q,S,rd,work,wp,metric,mp], [plan,pp,metric,mp,args[5]]

class Tests(unittest.TestCase):
    def test_two_source_runtime_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir()
                for args in cases(h,label,who,places,props):
                    a,b=case(args);review=R.source_plan(*a);stage=R.numeric_stage(*b)
                    self.assertEqual(review['origin'],'canonical-chapter-panels');self.assertFalse(review['source_panel_coverage_verified']);self.assertEqual(stage['stage'],a[-2]['proof']['stage']);self.assertEqual(review['projected_reader']['recorded_as'],'fixture');self.assertFalse(stage['physical_transfer_verified']);self.assertEqual(review['source_panels'],stage['source_panels']);self.assertTrue(stage['environment_scope']['named_set_surfaces'])
                    for k in ('source','panel','reading','scene','metric'):
                        x=copy.deepcopy(a)
                        if k=='source':x[0]['request_sha256']='a'*64
                        elif k=='panel':x[3]['scenes'][0]['source_panels'].pop()
                        elif k=='reading':x[2]['events'].pop()
                        elif k=='scene':x[-2]['proof']['scene']='foreign';x[-1]['sha256']=W.sha(W.canon(x[-2])+b'\n')
                        else:x[-2]['proof']['source_plan']['timing']['frames']+=2;x[-1]['sha256']=W.sha(W.canon(x[-2])+b'\n')
                        self.assertRaises(ValueError,R.source_plan,*x)
                    for k in ('plan','clock','material','kit','cross-scene'):
                        x=copy.deepcopy(b)
                        if k=='plan':x[0]['scope']['plan']['timing']['frames']+=2
                        elif k=='clock':x[0]['scope']['local_native_range'][1]+=2
                        elif k=='material':next(iter(x[2]['proof']['environment_material_proof']['environment_surface_materials'].values()))['id']='wrong'
                        elif k=='kit':x[4]['objects'][0]['p'][0]+=1
                        else:x[0]['scope']['scene']='foreign'
                        x[1]['sha256']=W.sha(W.canon(x[0])+b'\n');x[3]['sha256']=W.sha(W.canon(x[2])+b'\n')
                        self.assertRaises(ValueError,R.numeric_stage,*x)
    def test_private_read_and_review_scope(self):
        for mode in R.MODES:
            with patch.object(R.MA,'active',side_effect=R.MA.Refused('no exact source scope')),patch.object(R.PC,'exact') as read,patch.object(R.TREE,'selected_tree') as tree:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
                self.assertEqual(R.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,R.stage_metadata,None,None,None,[],[],None,{},mode=mode,approved_media=True);read.assert_not_called();tree.assert_not_called()
        self.assertTrue(R.roles(R.REVIEW,[L.RETURN]));self.assertFalse(R.roles(R.REVIEW,['approved-typed-scene-local-metric-return']));self.assertTrue(R.roles(R.PLAN,[R.REVIEW]));self.assertTrue(R.roles(R.STAGE,[R.PLAN,L.RETURN]));self.assertFalse(R.roles(R.STAGE,[R.PLAN]))
if __name__=='__main__':unittest.main(verbosity=2)
