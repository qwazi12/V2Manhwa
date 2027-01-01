"""Inert chapter identity/state controls and two unrelated numeric rigs.
No actual key, source grant, picture, provider, review or approved actor.
"""
import sys,copy,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'character')]
from assets import chapter_scene_actor_intrinsic as I,design_adoption as DA,character_state_compatibility as ST
from regress.chapter_scene_design_dispatch import fixture,pin
from regress.f_component_jobs import data
from character import skeleton as SK,fixture as FX
from studio.native_character_contract import pose_slots
from motion import worker as W

def package(series,actor,locations,state,shape):
    work,wp,req,rp,packet,refs=fixture(series,actor,locations,state);j=work['jobs'][0];q=j['subject'];entity=q['canonical_entity'];act=DA.stable_actor(entity);q['asset_actor']=act
    S,*_=data();b=FX.BODIES[shape];S.update(character=act,height=b['height'],offsets=FX.offsets(b),widths=FX.widths(b),path_scope='registered-project-root',approval={})
    pins={k:pin(k+series,v) for k,v in I.ROLES.items()};K=SK.build(S,pins['sheet']['sha256'],1)
    palette=S['palette']['neutral'];P=dict(actor=act,active_state=state,sheet=dict(sha256=pins['sheet']['sha256']),skeleton=dict(sha256=pins['rig']['sha256']),materials={k:dict(palette_key=k,rgb_by_light={'neutral':v}) for k,v in palette.items()})
    A=dict(format=DA.ADOPT,authority='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS',actor=act,canonical_entity=entity,state=state,sheet=pins['sheet'],skeleton=pins['rig'],asset_pack=pins['pack'],renderer_multiview_verified=False,provider_authorized=False,production_release=False)
    T=dict(format=I.A.AP.FMT,sheet=pins['sheet'],skeleton=pins['rig'],production_release=False,poses=[dict(item=i,job='pose-'+str(n),picture=dict(sha256='%064x'%(100+n)),evidence=dict(id='ev-'+str(n))) for n,i in enumerate(pose_slots())])
    facts=dict(facts=[dict(id='state',kind='fact',subject=entity,field='state',value=state,spans=[{'chapter':3}]),dict(id='height',kind='fact',subject=entity,field='height_m',value=b['height'],spans=[{'chapter':2}]),dict(id='palette',kind='fact',subject=entity,field='palette',value=dict(state=state,rgb_by_light={'neutral':palette}),spans=[{'chapter':3}])],conflicts=[])
    j['source_state_candidate']=ST.source_state(entity,I.DJ._state_facts(entity,facts),facts);j['job_id']='chapter-scene-design:'+I.C.sha({k:v for k,v in j.items() if k!='job_id'})
    for n,u in enumerate(j['scene_uses']):u['global_frames']=[n*24,(n+1)*24]
    cur=dict(status='SOURCE_REPLAY_MATCH',series_id=series,chapter=3);old=dict(cur)
    R=dict(format=DA.RECIPE,canonical_entity=entity,actor=act,state=state,holds=[],art_approved=False)
    J=dict(authority='CHAPTER_SCENE_DESIGN_CANDIDATE_WORK_ORDER_ONLY',work_order=wp,art_approved=False,provider_authorized=False,jobs=[dict(work_job=j['job_id'],subject=dict(canonical_entity=entity,plan_subject=actor),state=state,source_spans=j['source_panels'])])
    return j,pins,dict(sheet=S,rig=K,pack=P,adoption=A,articulation=T),cur,old,facts,R,J,wp
class Tests(unittest.TestCase):
    def test_two_current_and_prior_actor_contracts(self):
        for a in [('jade','Mira',['library','door'],'winter','tall'),('oak','Niko',['garage','road','shop'],'work','small')]:
            x=package(*a);r=I.contract(*x);self.assertEqual(r['pose_count'],45);self.assertEqual(r['use'],'CURRENT_NEW_APPROVED');self.assertEqual(len(r['source_panel_occurrences']),len(a[2]));old=copy.deepcopy(x);old[4]['chapter']=2;self.assertEqual(I.contract(*old)['use'],'PRIOR_SAME_SERIES_CURRENT_REVIEW_REQUIRED')
            for fault in ('unknown','future','series','same_name','pose','height','state','palette','panel','foreign_job'):
                y=copy.deepcopy(x);j,pins,d,current,prior,asof,R,J,wp=y
                if fault=='unknown':j['source_state_candidate']=None
                elif fault=='future':prior['chapter']=4
                elif fault=='series':prior['series_id']='foreign'
                elif fault=='same_name':d['pack']['actor']='foreign'
                elif fault=='pose':d['articulation']['poses'].pop()
                elif fault=='height':asof['facts'][1]['value']+=.1
                elif fault=='state':d['pack']['active_state']='foreign'
                elif fault=='palette':
                    k=next(iter(d['pack']['materials']));d['pack']['materials'][k]['rgb_by_light']['neutral']=[1,2,3]
                elif fault=='panel':j['scene_uses'][0]['panels']=[]
                else:J['jobs'][0]['work_job']='foreign'
                with self.subTest(fault=fault):self.assertRaises(ValueError,I.contract,*y)
    def test_no_private_read_or_scope(self):
        for mode in I.MODES:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,fp='a'*64,sha256='b'*64)}}),id='x')
            with patch.object(I.MA,'active',side_effect=I.MA.Refused('no exact current scope')),patch.object(I.PC,'exact') as read,patch.object(I.TREE,'selected_tree') as tree:
                self.assertEqual(I.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,I.stage_metadata,None,None,None,[],[],None,{},mode=mode,approved_media=True);read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
