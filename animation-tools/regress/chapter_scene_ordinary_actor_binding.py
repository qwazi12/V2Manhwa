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
    def test_actual_common_motion_solver_holds_unreviewed_source_material_and_phys(self):
        # Numerical synthetic source geometry only. Exercise actual AN solver
        # retaining all physical/default/unknown gates; no source or artwork
        # approval asserted by the test-only private input mocks.
        from motion import scene_ordinary_motion as S,approved_native as AN,solve as SOL
        from finish import cel_on_record as CEL,scene_ordinary_visual_scope as OVS
        from world import chapter_environment_native_material as ENV
        with tempfile.TemporaryDirectory() as t:
            for label,who,place,prop in [('fir','Mira','hall','clock'),('pine','Niko','garden','pail')]:
                h=Path(t).resolve()/label;h.mkdir()
                src=next(cases(h,label,who,[place],[prop],explicit=True,production_shaped_rig=True));v=actor_case(src);d=B.scope(*v);stage=v[4];layout=v[2];rigkey=next(iter(src[8]));raw=src[8][rigkey];rec={}
                def put(i,kind,b,parents=()):
                    f=h/(i+'.json');f.write_bytes(b if isinstance(b,bytes) else W.canon(b));a=dict(id=i,kind=kind,sha256=W.sha(f.read_bytes()),version=1,fp='a'*64,draft=False,parents=[{'id':j} for j in parents],guard_parents=[]);rec[i]=(f,a)
                put('runtime',R.PLAN,v[6]);put('plan','plan-2',W.canon(v[0]),['runtime']);put('layout','metric-layout',layout,['plan']);put('stage','stage',stage,['plan','layout'])
                put('binding',B.KIND,d);put('rig','skeleton',raw);put('sheet','character-sheet',{});put('art','articulation',{})
                rec['model']=(W.MODEL,dict(id='model',kind='data',sha256=W.sha(W.MODEL.read_bytes()),version=1,fp='a'*64,draft=False,parents=[],guard_parents=[]))
                chosen=['plan','layout','stage','binding','rig','sheet','art','model'];m=NS(d={'artifacts':{i:a for i,(_,a) in rec.items()}});c=NS(id='local-motion-'+label)
                self.assertEqual(S.origin(rec,'plan'),'chapter');self.assertEqual(S.actor_kind(rec,'plan'),B.KIND)
                self.assertTrue(S.roles(S.MOTION,[rec[i][1]['kind'] for i in chosen]));self.assertFalse(S.roles(S.MOTION,[rec[i][1]['kind'] for i in chosen]+[S.ACTOR]))
                with patch.object(S.MA,'active'),patch.object(AN.AAG,'approved_inputs'),patch.object(S,'actor_scope',return_value=('binding',{rigkey:'rig'})),patch.object(AN,'stage_context',return_value=stage),patch.object(W,'skeleton_inputs',return_value={rigkey:('rig',W.exact_json(raw,'synthetic exact numerical fixture'),raw)}):
                    self.assertRaisesRegex(ValueError,'unknown/default/independently unreviewed',S.derive,m,c,rec,chosen,[],S.MOTION)
                # Direct numerical source-only solve, same approved-material
                # stage bytes, retains the explicit inert authority flag.
                f=h/(rigkey+'.json');f.write_bytes(raw);motion,errors=SOL.solve(stage,{rigkey:str(f)})
                self.assertIsNotNone(motion,errors);self.assertTrue(motion['solver']['diagnostic_only'])
                proof=ENV.motion_material_scope(stage,motion,v[8]['proof']['environment_scope']);self.assertFalse(proof['physical_verified']);self.assertEqual(proof['named_set_surfaces'],v[8]['proof']['environment_scope']['named_set_surfaces'])
                rec['binding'][1]['kind']=S.ACTOR
                with patch.object(S.MA,'active'),patch.object(AN,'derive') as actual:
                    self.assertRaisesRegex(ValueError,'foreign source-origin',S.derive,m,c,rec,chosen,[],S.MOTION);actual.assert_not_called()
                # CEL cannot fall back to source-name identity when the
                # ordinary chapter plan is bound to an original actor role.
                put('motion','motion',motion,chosen);m._upstream=lambda _:set(rec)-{'motion'}
                self.assertRaisesRegex(ValueError,'foreign source origin',CEL.actor_scope,None,m,rec,'motion',motion)
                self.assertRaisesRegex(ValueError,'mixed ordinary',OVS.origin,rec,'motion')
                rec['binding'][1]['kind']=B.KIND;self.assertEqual(OVS.origin(rec,'motion'),1)
    def test_actual_registered_actor_route(self):
        from studio import run as RUN,department_graph as DG,policy as POL,scene_runtime_receipts as RR
        import gateset as GS
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();o=B.declaration('x');st=dict(run=['{py}',B.WORKER,B.MODE],inputs=['i'+str(n) for n in range(9)],makes=[o])
            self.assertEqual(RUN.coordinator_mode(st),B.MODE);self.assertIn(B.MODE,RUN.MEDIA_MODES);self.assertIn(B.MODE,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(B.MODE,RUN.CODE_GUARD_MODES);self.assertEqual(DG.declaration(B.MODE,'x',{'output_id':'x'})[2],[o]);self.assertIs(GS.ROUTES[B.KIND]['chapter-ordinary-local-actor-binding'][0],B.gate);self.assertEqual(POL.POLICY['gates'][B.KIND]['chapter-ordinary-local-actor-binding'],B.RULES)
            p=h/'project.json';p.write_bytes(W.canon(dict(name='chapter-local-actor',stages=[dict(st,id='actor')])))
            with patch.object(RUN,'load',side_effect=AssertionError('private actor source read before scope')) as read:
                for a in (False,True):
                    r,c=RUN.run(p,h/'out',approved_media=a);self.assertEqual(c,3);self.assertEqual(r['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
                read.assert_not_called()
    def test_common_motion_static_origin_routes(self):
        from studio import run as RUN
        from motion import scene_ordinary_motion as S0
        from assets import c2_metadata as CM,rig_successors as RS,articulation_pipeline as AP
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            def st(i,worker,mode,out,n=1):return dict(id=i,run=['{py}',worker,mode],inputs=['dummy'+str(j) for j in range(n)],makes=[out])
            P=st('plan',G.WORKER,G.PLAN,G.declaration(G.PLAN,'plan'))
            L=st('layout',G.WORKER,G.LAYOUT,G.declaration(G.LAYOUT,'layout'),2)
            T=st('stage',G.WORKER,G.STAGE,G.declaration(G.STAGE,'stage'),3)
            actor=st('actor',B.WORKER,B.MODE,B.declaration('actor'),9)
            rig=st('rig',RUN.RIG_SUCCESSOR_WORKER,'canonical-skeleton',RS.declaration('canonical-skeleton','rig'))
            sheet=st('sheet',RUN.C2_METADATA_WORKER,'c2-sheet-approved',CM.declaration('c2-sheet-approved','sheet'))
            art=st('art',RUN.ARTICULATION_WORKER,'articulation-adopt',AP.declaration('articulation-adopt','art'))
            model=dict(id='model',kind='data',files=[str(W.MODEL)]);mid=RUN.stage_artifact_ids(model,h)[0]
            preds=[P,L,T,actor,rig,sheet,art,model];ids=[p['id'] for p in preds[:-1]]+[mid]
            m=dict(id='motion',needs=[p['id'] for p in preds],run=['{py}',S0.WORKER,S0.MOTION],inputs=ids,guard_inputs=[],makes=[S0.declaration(S0.MOTION,'motion')])
            self.assertTrue(RUN.chapter_ordinary_motion_inputs(m,preds,ids,h))
            wrong=copy.deepcopy(preds);from studio import scene_ordinary_plan as O
            wrong[0].update(run=['{py}',O.WORKER,O.MODE],makes=[O.declaration('plan')]);self.assertRaises(ValueError,RUN.chapter_ordinary_motion_inputs,m,wrong,ids,h)
            wrong=copy.deepcopy(preds);wrong[3]['diagnostic']=True;self.assertRaises(ValueError,RUN.chapter_ordinary_motion_inputs,m,wrong,ids,h)
            from assets import scene_ordinary_actor_binding as OA
            wrong=copy.deepcopy(preds);wrong[3].update(run=['{py}',OA.WORKER,OA.MODE],makes=[OA.declaration('actor')]);self.assertRaises(ValueError,RUN.chapter_ordinary_motion_inputs,m,wrong,ids,h)
            cam=dict(id='cam',needs=['plan','stage','actor','rig','motion','art'],run=['{py}',S0.WORKER,S0.CAMERA],inputs=['plan','stage','actor','rig','motion'],guard_inputs=['art'],makes=[S0.declaration(S0.CAMERA,'cam')])
            self.assertTrue(RUN.chapter_ordinary_motion_inputs(cam,preds+[m],cam['inputs'],h))
if __name__=='__main__':unittest.main(verbosity=2)
