"""Independent numeric source-local actor scope controls; no actual artwork,
media, key, provider, live actor/picture approval or motion execution."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from assets import scene_ordinary_actor_binding as B,pack as PK,design_adoption as DA
from regress.scene_pipeline_requests import source
from regress.scene_ordinary_geometry import docs
from regress.scene_intrinsic_binding import fixture,pin
from regress import scene_local_metric as F
from studio.native_character_contract import pose_slots
from motion import worker as W
from plan import scene_intrinsic_binding as I
from finish import cel_on_record as CEL

def case(n,home):
    text,S,R=source(n);wk,wp,actor,ap,prop,pr=fixture(text,S,R);by={x['source_entity']:x for x in actor['actors']};orig=F.metric_fixture
    def metric(P,h):
        k,b,p,rigs=orig(P,h)
        for i,key in b['bindings'].items():
            x=W.exact_json(rigs[key],'inert numeric rig');x['character']=by[i]['asset_actor']
            # Pure metadata case models production record shape only. No
            # signature/witness or real actor artwork is manufactured.
            x['fixture']=False;rigs[key]=W.canon(x);b['rig_sha256'][key]=W.sha(rigs[key])
        return k,b,p,rigs
    with patch.object(F,'metric_fixture',side_effect=metric):args=F.case(text,home,scene_index=n,source_pair=(S,R))
    raw,rt,rp,met,mp,L,rts=docs(args,explicit=True);P=W.exact_json(raw,'plan');stage=rts['stage'];work=args[2];wp=rt['scope']['work'];ip=work['intrinsic']
    wk.update(normalized=work['source'],reading=work['reading']);j=next(x for x in work['scenes'] if x['scene']==rts['scene']);assets={}
    for local in j['actor_intrinsics']:
        i=local['source_entity'];x=by[i];x.update(rig=local['rig'],height_m=local['height_m'],source_geometry_sha256=local['source_geometry_sha256']);rig=W.exact_json(args[7][args[5]['bindings'][i]],'inert numeric rig');x['sheet']['sha256']=rig['sheet']['sha256'];pins={k:x[k] for k in B.ROLES};a=x['asset_actor'];state=x['state']
        def art(k):return dict(file='unread-fixture-'+k+'.png',sha256=W.sha((i+k).encode()))
        def ref(k):return dict(id='ref-'+k,**art(k),size=[128,128])
        mats={'skin':dict(palette_key='skin',rgb_by_light={'neutral':[10,20,30]})}
        body=[dict(actor=a,part=k,side=PK.side_of(k),socket=v['frame'],geometry=v,material='skin',art=art(k)) for k,v in rig['parts'].items()]
        feet=[dict(side=s,view=v,part=s+'foot',socket=rig['parts'][s+'foot']['frame'],art=art(s+v)) for s in 'LR' for v in ('sole','profile')]
        sv=dict(turnarounds={k:ref(k) for k in ('front','side','back','threequarter')},expressions={'neutral':ref('neutral')},hands=[dict(side=s,face=v,pose='open',**ref(s+v)) for s in 'LR' for v in ('palm','back')])
        pack=dict(format=PK.PACK,actor=a,active_state=state,sheet={'sha256':pins['sheet']['sha256']},skeleton={'sha256':pins['rig']['sha256']},body=body,feet=feet,states=[dict(id=state,costume=[],hair=dict(status='absent',anchor='head',material=None,art=None))],materials=mats,source_views=sv,props=[])
        recipe=pin(i+'recipe',DA.RECIPE_KIND);source_job=pin(i+'jobs','design-art-job-set');recipe_doc=dict(job_set=source_job,canonical_entity=x['canonical_entity'],actor=a,state=state,holds=[])
        adoption=dict(format=DA.ADOPT,canonical_entity=x['canonical_entity'],actor=a,state=state,sheet=pins['sheet'],skeleton=pins['rig'],asset_pack=pins['pack'],authority='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS',recipe=recipe,production_release=False)
        sheet=dict(character=a,fixture=False,height=x['height_m'])
        ar=dict(format=B.A.AP.FMT,sheet=pins['sheet'],skeleton=pins['rig'],production_release=False,poses=[dict(item=k,evidence=dict(id='fixture-pose-'+str(z))) for z,k in enumerate(pose_slots())])
        assets[i]=dict(pins=pins,docs=dict(rig=rig,sheet=sheet,pack=pack,adoption=adoption,articulation=ar),recipe=recipe,recipe_doc=recipe_doc,source_job=source_job)
    intrinsic=I.combine(wk,work['source_work'],actor,ap,prop,pr)
    return P,pin('plan','plan-2',W.sha(raw)),L,pin('layout','metric-layout',W.sha(W.canon(L)+b'\n')),stage,pin('stage','stage',W.sha(W.canon(stage)+b'\n')),rt,rp,met,mp,rts,pin('rt-stage',B.RT.STAGE,W.sha(W.canon(rts)+b'\n')),work,wp,intrinsic,ip,assets

class Tests(unittest.TestCase):
    def test_actual_two_local_numeric_actor_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for n in (0,1):
                h=Path(t)/str(n);h.mkdir();v=case(n,h);r=B.scope(*v);self.assertFalse(r['motion_approved']);self.assertFalse(r['shot_art_approved']);self.assertFalse(r['production_release']);self.assertEqual(r['scene'],v[6]['scope']['scene'])
                self.assertEqual({x['plan_actor'] for x in r['actors']},{x['id'] for x in v[0]['characters']})
                for row in r['actors']:self.assertEqual(row['asset_actor'],v[2]['layout']['people'][row['plan_actor']]['character_id']);self.assertEqual(row['rig_key'],v[4]['people'][0]['skeleton'])
                for fault in ('foreign-pack','wrong-rig','state','foreign-scene','wrong-layout','source-event','missing-pose','recipe','missing-actor','wrong-pin','other-sheet'):
                    q=copy.deepcopy(v);a=next(iter(q[-1].values()))
                    if fault=='foreign-pack':a['docs']['pack']['actor']='foreign'
                    elif fault=='wrong-rig':a['docs']['rig']['character']='foreign'
                    elif fault=='state':a['docs']['pack']['active_state']='foreign'
                    elif fault=='foreign-scene':q[6]['scope']['scene']='foreign'
                    elif fault=='wrong-layout':q[2]['layout']['people'][next(iter(q[2]['layout']['people']))]['character_id']='foreign'
                    elif fault=='source-event':q[14]['source_event']='foreign'
                    elif fault=='missing-pose':a['docs']['articulation']['poses'].pop()
                    elif fault=='recipe':a['recipe_doc']['job_set']=dict(a['source_job'],id='foreign')
                    elif fault=='missing-actor':q[-1].clear()
                    elif fault=='wrong-pin':a['pins']['pack']=dict(a['pins']['pack'],id='foreign')
                    else:a['docs']['sheet']['character']='foreign'
                    with self.subTest(fault=fault):self.assertRaises(ValueError,B.scope,*q)
    def test_registered_private_route_and_source_consumer(self):
        from studio import run as RUN,department_graph as DG,scene_runtime_receipts as RR,policy as PL,studio_app as APP
        import gateset as GS
        o=B.declaration('binding');ids=['in'+str(i) for i in range(9)];st=dict(id='actor',run=['{py}',B.WORKER,B.MODE],makes=[o],inputs=ids)
        self.assertEqual(RUN.coordinator_mode(st),B.MODE);self.assertTrue(RUN.media_stage(st));self.assertEqual(RUN.coordinator_execution(B.MODE),RR.EXECUTION)
        for modes in (RUN.CODE_GUARD_MODES,RUN.MEDIA_MODES,RUN.PRIVATE_GATE_READ_MODES):self.assertIn(B.MODE,modes)
        self.assertEqual(DG.declaration(B.MODE,'actor',{'output_id':'binding'})[2],[o]);self.assertIs(GS.ROUTES[B.KIND]['ordinary-local-actor-binding'][0],B.gate);self.assertEqual(PL.POLICY['gates'][B.KIND]['ordinary-local-actor-binding'],B.RULES)
        self.assertEqual(B.MA.roster({'stages':[st]},['actor'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],B.MODE)
        self.assertRaises(APP.Held,APP.verify_data_graph,{'stages':[st]})
        for wrong in (dict(st,diagnostic=True),dict(st,guard_inputs=['rig']),dict(st,inputs=ids[:-1]),dict(st,inputs=[ids[0]]*9)):
            self.assertRaises(ValueError,RUN.coordinator_mode,wrong)
        with tempfile.TemporaryDirectory() as t:
            for n in (0,1):
                h=Path(t)/str(n);h.mkdir();v=case(n,h);d=B.scope(*v)
                by={r['plan_actor']:r for r in d['actors']};direct=[v[k] for k in (1,3,5,15)]+[r[k] for r in d['actors'] for k in B.ROLES]
                a={p['id']:dict(p,fp=p['fp'],draft=False,parents=[]) for p in direct}
                bpin=pin('binding',B.KIND);a['binding']=dict(bpin,fp=bpin['fp'],draft=False,parents=[{'id':p['id']} for p in direct])
                motion_parents=[v[k]['id'] for k in (1,3,5)]+['binding']+[r[k]['id'] for r in d['actors'] for k in ('rig','sheet','articulation')]
                a['motion']=dict(kind='motion',parents=[{'id':p} for p in motion_parents]);rec={i:(None,x) for i,x in a.items()};m=NS(d={'source':{'event':d['source_event']}})
                motion={'skeletons':{i:{'sha256':r['rig']['sha256'],'character':r['asset_actor']} for i,r in by.items()}}
                with patch.object(B.DA,'approved_live',return_value=True),patch.object(B.PC,'approved'),patch.object(B,'read',return_value=d):
                    self.assertEqual(B.consumer_scope(None,m,rec,'motion',motion),by)
                    wrong=copy.deepcopy(motion);wrong['skeletons'][next(iter(by))]['character']='foreign'
                    self.assertRaises(ValueError,B.consumer_scope,None,m,rec,'motion',wrong)
                    for k in ('rig','pack'):
                        row=next(iter(d['actors']));old=row[k];row[k]=dict(old,id='same-bytes-foreign');self.assertRaises(ValueError,B.consumer_scope,None,m,rec,'motion',motion);row[k]=old
                    m.d['source']['event']='foreign';self.assertRaises(ValueError,B.consumer_scope,None,m,rec,'motion',motion)
    def test_no_private_source_or_generic_identity_fallback(self):
        c=NS(m=NS(d={'artifacts':{'x':dict(kind=B.KIND,draft=False,version=1,fp='a'*64,sha256='b'*64)}}),id='x')
        with patch.object(B.MA,'active',side_effect=B.MA.Refused('no current source scope')),patch.object(B.PC,'exact') as read,patch.object(B.TREE,'selected_tree') as tree:
            self.assertEqual(B.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,B.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called()
        # Actual common CEL consumer cannot fall back to source-name equality
        # on a local plan without the separately required exact binding.
        A={'m':dict(kind='motion',parents=[dict(id='p')]),'p':dict(kind='plan-2',parents=[dict(id='rt')]),'rt':dict(kind=B.RT.PLAN,parents=[])}
        rec={i:(None,a) for i,a in A.items()};m=NS(_upstream=lambda _:set(A)-{'m'})
        self.assertRaises(ValueError,CEL.actor_scope,None,m,rec,'m',dict(skeletons={}))
if __name__=='__main__':unittest.main(verbosity=2)
