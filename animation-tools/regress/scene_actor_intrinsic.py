"""Two independent source actor work rosters and actual numerical rigs only.
No actual private art, owner/reviewer keys, approved art or provider invocation.
"""
import sys,copy,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'character')]
from assets import scene_actor_intrinsic as A,design_adoption as DA,original_provenance as OP
from f_scene_design_adoption import fixture
from regress.typed_story_scene_assembly import A as TEXT_A,B as TEXT_B
from f_component_jobs import data,pin
from character import skeleton as SK,fixture as FX
from studio.native_character_contract import pose_slots
from motion import worker as W
from finish import production_cels as PC

def package(text,shape):
    work,wp,author,ip,sp,I,_,rp=fixture(text);j=next(x for x in work['jobs'] if x['subject']['kind']=='character');q=j['subject'];au=next(x for x in author['subjects'] if x['canonical_entity']==q['canonical_entity']);act=q['asset_actor'];state=au['state'];S,*_=data();b=FX.BODIES[shape];S.update(character=act,height=b['height'],offsets=FX.offsets(b),widths=FX.widths(b),path_scope='registered-project-root');au['metric']['height_m']=b['height'];au['palette']=S['palette']['neutral'];ps={k:pin(k,v,('%064x'%(20+i))) for i,(k,v) in enumerate(A.ROLES.items())};K=SK.build(S,ps['sheet']['sha256'],1)
    P=dict(actor=act,active_state=state,sheet=dict(sha256=ps['sheet']['sha256']),skeleton=dict(sha256=ps['rig']['sha256']))
    d=dict(format=DA.ADOPT,authority='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS',actor=act,canonical_entity=q['canonical_entity'],state=state,sheet=ps['sheet'],skeleton=ps['rig'],asset_pack=ps['pack'],renderer_multiview_verified=False,provider_authorized=False,production_release=False)
    T=dict(format=A.AP.FMT,sheet=ps['sheet'],skeleton=ps['rig'],production_release=False,poses=[dict(item=i,job='pose-'+str(n),picture=dict(sha256='%064x'%(100+n)),evidence=dict(id='ev-'+str(n))) for n,i in enumerate(pose_slots())]);docs=dict(sheet=S,rig=K,pack=P,adoption=d,articulation=T)
    context=dict(source_record=A.auth(rp),source=A.auth(sp),intent=A.auth(ip),subjects=[au]);raw={'sha256':'9'*64};prov=OP.role_ref(context,'turnaround:front',raw,q['canonical_entity']);art=dict(authored=prov,sources=[],inferred=False)
    recipe=dict(format=DA.RECIPE,canonical_entity=q['canonical_entity'],actor=act,state=state,holds=[],art_approved=False,design_set=dict(assets=[art]),character_sheet=dict(hands=[art]))
    js=dict(work_order=wp,references=[sp,ip],authority='DESIGN_CANDIDATE_WORK_ORDER_ONLY',provider_authorized=False,art_approved=False,production_release=False,jobs=[dict(work_job=j['job_id'],subject=dict(plan_subject=q['source_entity'],kind='character',canonical_entity=q['canonical_entity']),state=state)])
    return j,au,ps,docs,sp,rp,ip,wp,recipe,js
class Tests(unittest.TestCase):
    def test_two_source_actor_contracts(self):
        for text,shape in ((TEXT_A,'tall'),(TEXT_B,'small')):
            d=package(text,shape);out=A.contract(*d);self.assertEqual(out['source_entity'],d[0]['subject']['source_entity']);self.assertEqual(out['asset_actor'],d[3]['rig']['character']);self.assertEqual(out['pose_count'],45)
            for mode in ('draft','same-rig-wrong-actor','pin','pose','source','job','height'):
                x=copy.deepcopy(d)
                if mode=='draft':x[3]['rig']['fixture']=True
                elif mode=='same-rig-wrong-actor':x[3]['pack']['actor']='foreign-same-shape'
                elif mode=='pin':x[3]['adoption']['asset_pack']=dict(x[3]['adoption']['asset_pack'],sha256='d'*64)
                elif mode=='pose':x[3]['articulation']['poses'].pop()
                elif mode=='source':x[8]['design_set']['assets'][0]['authored']['source_record']['id']='foreign'
                elif mode=='job':x[9]['jobs'][0]['work_job']='foreign'
                elif mode=='height':x[1]['metric']['height_m']+=.1
                with self.subTest(mode=mode):
                    with self.assertRaises(ValueError):A.contract(*x)
    def test_no_private_read_without_scope(self):
        self.assertFalse(A.roles([A.S.SOURCE,A.S.WORK,A.OA.KIND,'skeleton']))
        with patch.object(A.MA,'active',side_effect=A.MA.Refused('no current owner scope')),patch.object(A.PC,'exact') as read:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=A.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x');self.assertEqual(A.gate(c)[0]['verdict'],'NEEDS REVIEW');read.assert_not_called()
            with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called()
if __name__=='__main__':unittest.main()
