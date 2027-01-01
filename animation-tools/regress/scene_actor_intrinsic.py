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
    def test_registered_private_actor_route(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,policy as POL,gateset as GS,lineage as LN,registry as REG
        from assets import scene_actor_intrinsic as A
        self.assertEqual(RUN.SCENE_ACTOR_INTRINSIC_MODE,A.MODE)
        self.assertIn(A.MODE,RUN.MEDIA_MODES);self.assertIn(A.MODE,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(A.MODE,RUN.CODE_GUARD_MODES)
        self.assertNotIn(A.MODE,RUN.SUPPLIED_BACKGROUND_MEDIA_MODES)
        self.assertEqual(POL.POLICY['gates'][A.KIND],{'actor-intrinsic-binding':A.RULES})
        g,code=GS.routed(A.KIND,'actor-intrinsic-binding');self.assertIs(g,A.gate);self.assertIn(A.WORKER,code);self.assertTrue(all((ROOT/p).is_file() for p in code))
        for n in (1,2):
            kinds=[A.S.SOURCE,A.S.WORK,A.OA.KIND]+list(A.ROLES.values())*n
            names=['input-'+str(i) for i in range(len(kinds))]
            o=A.declaration('bound-'+str(n));st=dict(id='actor-stage',run=['{py}',A.WORKER,A.MODE],inputs=names,makes=[o])
            self.assertEqual(DG.declaration(A.MODE,'actor-stage',dict(output_id=o['id'])),(A.WORKER,'character-design',[o]))
            self.assertEqual(RUN.coordinator_mode(st),A.MODE)
            self.assertEqual(A.MA.roster({'stages':[st]},['actor-stage'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],A.MODE)
            with patch.object(A.PC,'exact',side_effect=AssertionError('unexpected private read')) as read:
                with self.assertRaisesRegex(ValueError,'code-only'):
                    RUN.coordinator_call(A.MODE,None,{'stages':[st]},names,[],None,declared=o)
                with self.assertRaises(ValueError):
                    RUN.coordinator_call(A.MODE,None,{'stages':[st]},names,[],None,declared=o,approved_media=True)
                with self.assertRaisesRegex(ValueError,'private actor ancestry'):
                    APP.verify_data_graph({'stages':[st]})
                read.assert_not_called()
            rows=[pin(i,k,'a'*64) for i,k in zip(names,kinds)]
            files={o['path']:{'sha256':'b'*64}}
            proof=dict(format=A.RULES,mode=A.MODE,output=dict(o,sha256='b'*64),selected=rows,guards=[],authority='APPROVED_CURRENT_SOURCE_ACTOR_INTRINSIC_IDENTITY_AND_RIG_ONLY_NO_PLACEMENT_OR_PHYSICAL_STATE',production_release=False)
            self.assertTrue(LN.scene_actor_intrinsic_matches(st,proof,files,rows,[]))
            for bad in ('foreign','missing','draft','guard','claim'):
                b=copy.deepcopy(st);w=copy.deepcopy(proof)
                if bad=='foreign':w['selected'][0]['sha256']='c'*64
                elif bad=='missing':w['selected'].pop()
                elif bad=='draft':b['diagnostic']=True
                elif bad=='guard':w['guards']=[w['selected'].pop()]
                else:w['production_release']=True
                self.assertFalse(LN.scene_actor_intrinsic_matches(b,w,files,rows,[]))
            for bad in (dict(diagnostic=True),dict(guard_inputs=['foreign']),dict(inputs=names[:-1]),dict(inputs=names[:-1]+[names[0]])):
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,**bad))
if __name__=='__main__':unittest.main()
