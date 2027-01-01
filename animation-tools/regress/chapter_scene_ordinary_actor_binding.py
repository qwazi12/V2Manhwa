"""Inert but exact numerical chapter actor/asset identity tests, no image bytes."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from assets import chapter_scene_ordinary_actor_binding as B,pack as PK,design_adoption as DA
from motion import worker as W,chapter_scene_runtime as R
from regress.chapter_scene_local_metric import cases
from regress.chapter_scene_runtime import case
from regress.scene_intrinsic_binding import pin
from studio.native_character_contract import pose_slots
from series import chapter_scene_asset_source as C
from studio import chapter_scene_ordinary as G

def actor_case(raw):
    a,b=case(raw);q,S,rd,work,wp,met,mp=a;rt,rp,met,mp,kit=b;stage_doc=R.numeric_stage(*b);P=rt['scope']['plan'];L=met['proof']['layout'];stage=G.stage_scope(W.canon(P),rt,rp,met,mp,kit,L,stage_doc)
    cs=C.source_scope(q,S,rd);jobs={j['subject']['source_entity']:j for j in C.jobs(cs) if j['subject']['kind']=='character'};rows={}
    for j in work['scenes']:
        for x in j['actor_intrinsics']:rows[x['source_entity']]=copy.deepcopy(x)
    for i,x in rows.items():
        job=jobs[i];x.update(state=job['source_state_candidate']['state'],state_evidence=job['source_state_candidate'],pose_count=len(pose_slots()),recipe=pin(i+'recipe',DA.RECIPE_KIND),design_source=work['chapter_record'])
    ip=work['actor_binding'];intrinsic=dict(format=B.I.rules(B.I.BIND),authority='APPROVED_CURRENT_CHAPTER_ACTOR_INTRINSIC_ONLY_NO_PLACEMENT_OR_PHYSICAL_STATE',source_work=work['source_work'],source=work['source'],chapter_record=work['chapter_record'],series=work['series'],chapter=work['chapter'],source_event=work['source_event'],physical_state_verified=False,provider_authorized=False,production_release=False,actors=list(rows.values()))
    assets={}
    for x in next(j for j in work['scenes'] if j['scene']==rt['scope']['scene'])['actor_intrinsics']:
        i=x['source_entity'];src=rows[i];rig=W.exact_json(raw[8][raw[6]['bindings'][i]],'inert numeric geometry');pins={k:src[k] for k in B.ROLES};actor=src['asset_actor'];state=src['state']
        def art(k):return dict(file='unread-fixture-'+k+'.png',sha256=W.sha((i+k).encode()))
        def ref(k):return dict(id='ref-'+k,**art(k),size=[128,128])
        body=[dict(actor=actor,part=k,side=PK.side_of(k),socket=v['frame'],geometry=v,material='skin',art=art(k)) for k,v in rig['parts'].items()]
        feet=[dict(side=s,view=v,part=s+'foot',socket=rig['parts'][s+'foot']['frame'],art=art(s+v)) for s in 'LR' for v in ('sole','profile')]
        sv=dict(turnarounds={k:ref(k) for k in ('front','side','back','threequarter')},expressions={'neutral':ref('neutral')},hands=[dict(side=s,face=v,pose='open',**ref(s+v)) for s in 'LR' for v in ('palm','back')])
        pack=dict(format=PK.PACK,actor=actor,active_state=state,sheet={'sha256':pins['sheet']['sha256']},skeleton={'sha256':pins['rig']['sha256']},body=body,feet=feet,states=[dict(id=state,costume=[],hair=dict(status='absent',anchor='head',material=None,art=None))],materials={'skin':dict(palette_key='skin',rgb_by_light={'neutral':[10,20,30]})},source_views=sv,props=[])
        recipe=src['recipe'];source_job=pin(i+'jobs','design-art-job-set');recipe_doc=dict(job_set=source_job,canonical_entity=src['canonical_entity'],actor=actor,state=state,holds=[])
        adoption=dict(format=DA.ADOPT,canonical_entity=src['canonical_entity'],actor=actor,state=state,sheet=pins['sheet'],skeleton=pins['rig'],asset_pack=pins['pack'],authority='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS',recipe=recipe,production_release=False)
        sheet=dict(character=actor,fixture=False,height=src['height_m']);ar=dict(format=B.A.AP.FMT,sheet=pins['sheet'],skeleton=pins['rig'],production_release=False,poses=[dict(item=k,evidence=dict(id='fixture-pose-'+str(z))) for z,k in enumerate(pose_slots())])
        assets[i]=dict(pins=pins,docs=dict(rig=rig,sheet=sheet,pack=pack,adoption=adoption,articulation=ar),recipe=recipe,recipe_doc=recipe_doc,source_job=source_job)
    return [P,pin('plan','plan-2',W.sha(W.canon(P))),L,pin('layout','metric-layout',W.sha(W.canon(L)+b'\n')),stage,pin('stage','stage',W.sha(W.canon(stage)+b'\n')),rt,rp,met,mp,stage_doc,pin('rt-stage',R.STAGE,W.sha(W.canon(stage_doc)+b'\n')),work,wp,intrinsic,ip,assets,kit]

class Tests(unittest.TestCase):
    def test_actual_two_local_numeric_actor_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('stone','Mira',['hall'],['lamp']),('ash','Ivo',['yard','gallery'],['cup','clock'])]:
                h=Path(t).resolve()/label;h.mkdir()
                for src in cases(h,label,who,places,props,explicit=True,production_shaped_rig=True):
                    v=actor_case(src);d=B.scope(*v);self.assertEqual(d['origin'],'canonical-chapter-panels');self.assertFalse(d['motion_approved']);self.assertFalse(d['shot_art_approved']);self.assertFalse(d['production_release'])
                    self.assertEqual({a['plan_actor'] for a in d['actors']},{a['id'] for a in v[0]['characters']})
                    self.assertTrue(all(x['panel'] in d['source_panels'] for a in d['actors'] for x in a['source_panel_occurrences']))
                    for fault in ('actor','state','wrong-panel','foreign-chapter','wrong-pose','wrong-rig','wrong-pack','recipe','foreign-layout','missing-actor'):
                        q=copy.deepcopy(v);asset=next(iter(q[-2].values()));actor=q[14]['actors'][0]
                        if fault=='actor':actor['canonical_entity']='foreign:actor'
                        elif fault=='state':asset['docs']['pack']['active_state']='foreign'
                        elif fault=='wrong-panel':actor['source_panel_occurrences'][0]['panel']='foreign'
                        elif fault=='foreign-chapter':q[14]['chapter']+=1
                        elif fault=='wrong-pose':asset['docs']['articulation']['poses'].pop()
                        elif fault=='wrong-rig':asset['docs']['rig']['character']='foreign'
                        elif fault=='wrong-pack':asset['docs']['pack']['actor']='foreign'
                        elif fault=='recipe':asset['recipe_doc']['job_set']=dict(asset['source_job'],id='foreign')
                        elif fault=='foreign-layout':q[2]['layout']['people'][next(iter(q[2]['layout']['people']))]['character_id']='foreign'
                        else:q[-2].clear()
                        self.assertRaises(ValueError,B.scope,*q)
    def test_no_private_source_or_generic_identity_fallback(self):
        c=NS(m=NS(d={'artifacts':{'x':dict(kind=B.KIND,draft=False,version=1,fp='a'*64,sha256='b'*64)}}),id='x')
        with patch.object(B.MA,'active',side_effect=B.MA.Refused('no current source scope')),patch.object(B.PC,'exact') as read,patch.object(B.TREE,'selected_tree') as tree:
            self.assertEqual(B.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,B.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called()
        self.assertTrue(B.roles(['plan-2','metric-layout','stage',B.I.BIND,*B.ROLES.values()]));self.assertFalse(B.roles(['plan-2','metric-layout','stage','approved-typed-scene-intrinsic-asset-binding',*B.ROLES.values()]))
if __name__=='__main__':unittest.main(verbosity=2)
