"""Actual numerical local source/rig/pose controls, no artwork or media."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from assets import scene_actor_drawing_work as D
from motion import scene_runtime_motion as N,scene_runtime as RT,scene_local_metric as L,worker as W
from regress import scene_local_metric as F
from regress.scene_intrinsic_binding import pin,fixture
from regress.typed_story_scene_assembly import pair,A,B
from plan import scene_intrinsic_binding as I
from assets import pack as PK

def fixture_scope(text,h,scene_index=0):
    S,R,*_=pair(text);w,wp,actor,ap,prop,prop_pin=fixture(text,S,R);canonical={a['source_entity']:a['asset_actor'] for a in actor['actors']}
    orig=F.metric_fixture
    def exact(p,home):
        k,b,pr,rigs=orig(p,home)
        for actor,key in b['bindings'].items():
            rig=W.exact_json(rigs[key],'numeric synthetic fixture');rig['character']=canonical[actor];rigs[key]=W.canon(rig);b['rig_sha256'][key]=W.sha(rigs[key])
        return k,b,pr,rigs
    if scene_index==0:
        with patch.object(F,'metric_fixture',side_effect=exact):args=F.case(text,h)
    else:
        # Same source-global intrinsic fixture, actual second local scene
        # with its own nonzero editorial offset, not a shifted movie.
        sp=pin('story-source','story-source');rp=pin('story-reading','story-reading');w.update(normalized=sp,reading=rp)
        scene=F.SA.compile(S,R)['scenes'][scene_index];kit,b,pr,rigs=exact(scene['plan'],h);by={x['source_entity']:x for x in actor['actors']}
        for i,k in b['bindings'].items():
            r=rigs[k];by[i]['rig']['sha256']=W.sha(r);by[i]['source_geometry_sha256']=W.sha(r);by[i]['height_m']=F.SK.Skeleton(W.exact_json(r,'fixture')).height
        if prop:
            for row in prop['fields']:
                if row['entity'] in pr['props']:row['intrinsic_sha256']=L.sha(pr['props'][row['entity']])
        z=I.combine(w,wp,actor,ap,prop,prop_pin);work=F.M.compile(S,R,sp,rp,w,wp,z,pin('intrinsic',I.KIND));j=work['scenes'][scene_index]
        intent=L.intent(work,j);packet=dict(format=L.PACKET,intent=intent,kit='kit',binding='binding',claims='claims',calibrations=['cal'])
        fields=[];values={};u=scene['source']['units'][0]
        for role,obj in [('kit',kit),('bindings',b),('props',pr)]:
            for i,v in L.LA.leaves(obj):
                key=role+i;values[key]=v;fields.append(dict(role=role,path=i,calibration='cal',measurement=key))
        cal=dict(format=L.LA.CAL,origin='disposable synthetic numerical control only',basis='rh-yup-m',units=W.UNITS,source_unit=u['id'],quote=u['text'],span=[0,len(u['text'])],method='surveyed-metric',values=values,scene_intent=intent)
        args=[S,R,work,packet,kit,b,pr,rigs,dict(format=L.LA.CLAIMS,fields=fields),{'cal':cal}]
    proof=L.numeric(*args);work=args[2];wp=pin('work',RT.M.KIND);mp=pin('metric',L.RETURN);P0=dict(format=L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=work['source_event'],proof=proof,physical_state_verified=False,physical_support_verified=False,production_release=False)
    p=RT.source_plan(args[0],args[1],work,wp,P0,mp);pp=pin('rt-plan',RT.PLAN);sp=pin('rt-stage',RT.STAGE);cp=pin('motion',N.KIND)
    P=dict(format=RT.rules(RT.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=p)
    stage=RT.numeric_stage(P,pp,P0,mp)
    C=N.scope(P,pp,stage,sp,P0,mp,args[7],W.MODEL.read_bytes());assert C['status']=='NUMERIC_CANDIDATE',C['refusals']
    # Rebuild test-only identity and pack metadata from actual source and
    # numerical rig. No file named as artwork is ever created or read.
    by={q['source_entity']:q for q in actor['actors']}
    work0=work['scenes'][scene_index];assets={}
    for a in work0['actor_intrinsics']:
        i=a['source_entity'];src=by[i];key=args[5]['bindings'][i];rig=W.exact_json(args[7][key],'numeric fixture');src.update(rig=a['rig'],source_geometry_sha256=a['source_geometry_sha256'],height_m=a['height_m'])
        # The fixture pack head and per-part descriptors are dummy hashes
        # only, not approved images. Bind exact numerical live rig geometry.
        def art(k):return dict(file='unread-fixture-'+k+'.png',sha256=W.sha((i+k).encode()))
        def ref(k):return dict(id='design:'+i+k,**art(k),size=[128,128])
        mats={'skin':dict(palette_key='skin',rgb_by_light={'neutral':[10,20,30]})}
        body=[dict(actor=src['asset_actor'],part=k,side=PK.side_of(k),socket=v['frame'],geometry=v,material='skin',art=art(k)) for k,v in rig['parts'].items()]
        feet=[dict(side=s,view=v,part=s+'foot',socket=rig['parts'][s+'foot']['frame'],art=art(s+v)) for s in 'LR' for v in ('sole','profile')]
        sv=dict(turnarounds={k:ref(k) for k in ('front','side','back','threequarter')},expressions={'neutral':ref('neutral')},hands=[dict(side=s,face=v,pose='open',**ref(s+v)) for s in 'LR' for v in ('palm','back')])
        pack=dict(format=PK.PACK,actor=src['asset_actor'],active_state=src['state'],sheet={'sha256':src['sheet']['sha256']},skeleton={'sha256':src['rig']['sha256']},body=body,feet=feet,states=[dict(id=src['state'],costume=[],hair=dict(status='absent',anchor='head',material=None,art=None))],materials=mats,source_views=sv,props=[])
        assets[i]=dict(pack_pin=src['pack'],rig_pin=src['rig'],pack=pack,rig=rig)
    intrinsic=I.combine(w,pin('source-work',F.I.S.WORK),actor,ap,prop,prop_pin)
    return [P,pp,stage,sp,C,cp,work,wp,intrinsic,work['intrinsic'],assets]

class Tests(unittest.TestCase):
    def test_two_real_numeric_sources(self):
        with tempfile.TemporaryDirectory() as t:
            for n,text in enumerate((A,B)):
                h=Path(t)/str(n);h.mkdir();a=fixture_scope(text,h)
                d=D.prepare(*a);self.assertFalse(d['provider_authorized']);self.assertFalse(d['motion_approved']);self.assertFalse(d['camera_verified']);self.assertFalse(d['production_ready'])
                for row in d['actors']:
                    self.assertEqual(len(row['pose_ticks']),d['clock']['terminal_i']+1);self.assertIsNone(row['drawing_exposures'])
                self.assertEqual(set(d['clock']['export_frames']),{'24','48','60'})
                if text==B:
                    later=h/'later';later.mkdir();q=D.prepare(*fixture_scope(text,later,1))
                    self.assertGreater(q['global_frames'][0],0)
                    self.assertNotEqual(q['scene'],d['scene']);self.assertEqual(q['actors'][0]['appearance_sha256'],d['actors'][0]['appearance_sha256'])
                    self.assertEqual(q['actors'][0]['pose_ticks'][0]['global_native'],q['native_range'][0])
                    for rate in ('24','48','60'):
                        self.assertEqual(d['clock']['export_frames'][rate][-1]['frame']+1,q['clock']['export_frames'][rate][0]['frame'])
                for fault in ('actor','state','part','socket','rig','clock','shot','pose','approval','source'):
                    b=copy.deepcopy(a);x=next(iter(b[10].values()))
                    if fault=='actor':x['pack']['actor']='foreign'
                    elif fault=='state':x['pack']['active_state']='foreign-wardrobe'
                    elif fault=='part':x['pack']['body'].pop()
                    elif fault=='socket':x['pack']['body'][0]['socket']='foreign'
                    elif fault=='rig':x['rig']['character']='foreign'
                    elif fault=='clock':b[4]['native_range'][1]+=1
                    elif fault=='shot':b[0]['scope']['plan']['shots'][0]['f'][1]+=1
                    elif fault=='pose':b[4]['motion']['samples'][0]['actors'].pop(next(iter(b[10])))
                    elif fault=='approval':b[4]['production_ready']=True
                    elif fault=='source':b[8]['source_event']='foreign'
                    with self.subTest(fault=fault):self.assertRaises(ValueError,D.prepare,*b)
    def test_ordinary_scoped_route_and_receipt(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,gateset as GS,policy as POL,lineage as LN
        from studio import active_gate_audit as AUD,registry as REG
        self.assertEqual(RUN.SCENE_ACTOR_DRAWING_WORK_MODE,D.MODE)
        self.assertEqual(POL.POLICY['gates'][D.KIND],{'actor-drawing-work':D.RULES})
        fn,code=GS.routed(D.KIND,'actor-drawing-work');self.assertIs(fn,D.gate);self.assertIn(D.WORKER,code);self.assertTrue(all((ROOT/f).is_file() for f in code))
        self.assertEqual(REG.SUITES['scene_actor_drawing_work'],'regress/scene_actor_drawing_work.py')
        for n in (1,2):
            o=D.declaration('actor-work-'+str(n));kinds=[RT.PLAN,RT.STAGE,N.KIND,I.KIND]+['asset-pack','skeleton']*n;ids=['input-'+str(i) for i in range(len(kinds))]
            st=dict(id='actor-work-'+str(n),run=['{py}',D.WORKER,D.MODE],inputs=ids,makes=[o],diagnostic=True)
            self.assertEqual(DG.declaration(D.MODE,st['id'],dict(output_id=o['id'])),(D.WORKER,'character-design',[o]))
            self.assertEqual(RUN.coordinator_mode(st),D.MODE);self.assertEqual(RUN.coordinator_execution(D.MODE),'in-process-metadata')
            self.assertTrue(RUN.media_stage(st));self.assertIn(D.MODE,RUN.CODE_GUARD_MODES);self.assertIn(D.MODE,RUN.PRIVATE_GATE_READ_MODES)
            self.assertEqual(D.MA.roster({'stages':[st]},[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],D.MODE)
            for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['extra']),dict(st,inputs=ids[:-1]),dict(st,inputs=ids[:-1]+ids[:1])):
                with self.assertRaises(ValueError):RUN.coordinator_mode(bad)
            bad=dict(st,run=['{py}','other.py','anything']);self.assertTrue(RUN.media_stage(bad))
            with tempfile.TemporaryDirectory() as t:
                p=Path(t)/'project.json';forged=dict(bad,inputs=[],needs=[])
                p.write_bytes(W.canon(dict(name='forged-actor-work',stages=[forged])))
                with self.assertRaisesRegex(RUN.Invalid,'exact private diagnostic source-local actor drawing worker required'):RUN.load(p,Path(t)/'out')

            with patch.object(D.TREE,'selected_tree',side_effect=AssertionError('unexpected private read')) as read:
                with self.assertRaisesRegex(ValueError,'code-only'):RUN.coordinator_call(D.MODE,None,{'stages':[st]},ids,[],None,declared=o)
                with self.assertRaises(ValueError):RUN.coordinator_call(D.MODE,None,{'stages':[st]},ids,[],None,declared=o,approved_media=True)
                with self.assertRaisesRegex(ValueError,'actor drawing ancestry'):APP.verify_data_graph({'stages':[st]})
                read.assert_not_called()
            rows=[pin(i,k) for i,k in zip(ids,kinds)];guards=[pin('code:worker','code')];files={o['path']:dict(sha256='a'*64,bytes=20)}
            proof=dict(format=D.RULES,mode=D.MODE,diagnostic=True,output=dict(o,sha256='a'*64),selected=rows,guards=guards,provider_authorized=False,production_release=False)
            self.assertTrue(LN.scene_actor_drawing_work_matches(st,proof,files,rows,guards))
            for fault in ('draft','source','guard','provider','release','mode','path','foreign'):
                bad=copy.deepcopy(proof);q=copy.deepcopy(st)
                if fault=='draft':bad['diagnostic']=False
                elif fault=='source':bad['selected'][0]['sha256']='e'*64
                elif fault=='guard':bad['guards']=[]
                elif fault=='provider':bad['provider_authorized']=True
                elif fault=='release':bad['production_release']=True
                elif fault=='mode':q['diagnostic']=False
                elif fault=='path':bad['output']['path']='foreign.json'
                elif fault=='foreign':bad['selected'][2]['kind']='motion'
                self.assertFalse(LN.scene_actor_drawing_work_matches(q,bad,files,rows,guards))
    def test_private_read_refused(self):
        self.assertTrue(D.roles([RT.PLAN,RT.STAGE,N.KIND,I.KIND,'asset-pack','skeleton']))
        self.assertFalse(D.roles([RT.PLAN,RT.STAGE,N.KIND,I.KIND,'asset-pack']))
        with patch.object(D.MA,'active',side_effect=D.MA.Refused('no owner scope')),patch.object(D.PC,'exact') as read,patch.object(D.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=D.KIND,draft=True,version=1,fp='a'*64,sha256='b'*64)}}),id='x')
            self.assertEqual(D.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):D.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
