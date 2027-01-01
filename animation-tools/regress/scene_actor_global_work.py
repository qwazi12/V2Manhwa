"""Complete real numerical source scene pair, fixture art descriptors only."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from assets import scene_actor_global_work as G,scene_actor_drawing_work as D,scene_actor_view_work as V,pack as PK
from motion import scene_runtime as RT,scene_runtime_motion as N,scene_runtime_camera as C,scene_local_metric as L,worker as W
from plan import scene_intrinsic_binding as I,scene_metric_work as M,story_scene_assembly as SA
from regress.scene_intrinsic_binding import pin,fixture
from regress.typed_story_scene_assembly import pair,A,B
from regress.scene_local_metric import metric_fixture
from character import skeleton as SK

def source_cases(text,root,*,include_departments=False):
    S,R,*_=pair(text);work0,work0pin,actors,actorpin,prop,proppin=fixture(text,S,R);raw=SA.compile(S,R);sp=pin('source','story-source');rp=pin('reading','story-reading');work0.update(normalized=sp,reading=rp)
    by={a['source_entity']:a for a in actors['actors']};props={p['entity']:p for p in prop['fields']} if prop else {};saved={};intr={}
    # Prepare one shared exact actor identity and intrinsic geometry before
    # any local source solve. All fixture picture hashes are inert metadata.
    for ix,scene in enumerate(raw['scenes']):
        h=root/str(ix);h.mkdir();kit,b,pr,rigs=metric_fixture(scene['plan'],h)
        for i,k in b['bindings'].items():
            src=by[i]
            if i not in intr:
                rig=W.exact_json(rigs[k],'numeric fixture');rig['character']=src['asset_actor'];rigs[k]=W.canon(rig);intr[i]=rigs[k]
            else:rigs[k]=intr[i]
            b['rig_sha256'][k]=W.sha(rigs[k]);src['rig']['sha256']=W.sha(rigs[k]);src['source_geometry_sha256']=W.sha(rigs[k]);src['height_m']=SK.Skeleton(W.exact_json(rigs[k],'numeric fixture')).height
        for i,p in pr['props'].items():props[i]['intrinsic_sha256']=L.sha(p)
        saved[scene['id']]=(scene,kit,b,pr,rigs)
    z=I.combine(work0,work0pin,actors,actorpin,prop,proppin);ip=pin('intrinsic',I.KIND);wp=pin('global-work',M.KIND);work=M.compile(S,R,sp,rp,work0,work0pin,z,ip)
    assets={}
    for i,src in by.items():
        rig=W.exact_json(intr[i],'numeric fixture')
        def art(k):return dict(file='unread-fixture-'+i+k+'.png',sha256=W.sha((i+k).encode()))
        def ref(k):return dict(id='design:'+i+k,**art(k),size=[128,128])
        mats={'skin':dict(palette_key='skin',rgb_by_light={'neutral':[10,20,30]})}
        body=[dict(actor=src['asset_actor'],part=k,side=PK.side_of(k),socket=v['frame'],geometry=v,material='skin',art=art(k)) for k,v in rig['parts'].items()]
        feet=[dict(side=s,view=v,part=s+'foot',socket=rig['parts'][s+'foot']['frame'],art=art(s+v)) for s in 'LR' for v in ('sole','profile')]
        sv=dict(turnarounds={k:ref(k) for k in ('front','side','back','threequarter')},expressions={'neutral':ref('neutral')},hands=[dict(side=s,face=v,pose='open',**ref(s+v)) for s in 'LR' for v in ('palm','back')])
        pack=dict(format=PK.PACK,actor=src['asset_actor'],active_state=src['state'],sheet={'sha256':src['sheet']['sha256']},skeleton={'sha256':src['rig']['sha256']},body=body,feet=feet,states=[dict(id=src['state'],costume=[],hair=dict(status='absent',anchor='head',material=None,art=None))],materials=mats,source_views=sv,props=[])
        assets[i]=dict(pack_pin=src['pack'],rig_pin=src['rig'],pack=pack,rig=rig)
    scenes=[];departments=[]
    for ix,j in enumerate(work['scenes']):
        scene,kit,b,pr,rigs=saved[j['scene']];intent=L.intent(work,j);packet=dict(format=L.PACKET,intent=intent,kit='kit',binding='binding',claims='claims',calibrations=['cal'])
        fields=[];values={};u=scene['source']['units'][0]
        for role,obj in [('kit',kit),('bindings',b),('props',pr)]:
            for i,v in L.LA.leaves(obj):
                key=role+i;values[key]=v;fields.append(dict(role=role,path=i,calibration='cal',measurement=key))
        cal=dict(format=L.LA.CAL,origin='disposable numerical fixture',basis='rh-yup-m',units=W.UNITS,source_unit=u['id'],quote=u['text'],span=[0,len(u['text'])],method='surveyed-metric',values=values,scene_intent=intent)
        proof=L.numeric(S,R,work,packet,kit,b,pr,rigs,dict(format=L.LA.CLAIMS,fields=fields),{'cal':cal})
        met=dict(format=L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=work['source_event'],proof=proof,physical_state_verified=False,physical_support_verified=False,production_release=False)
        mp=pin('metric'+str(ix),L.RETURN);pp=pin('plan'+str(ix),RT.PLAN);stp=pin('stage'+str(ix),RT.STAGE);npin=pin('motion'+str(ix),N.KIND);dp=pin('drawing'+str(ix),D.KIND);cp=pin('camera'+str(ix),C.KIND);vp=pin('view'+str(ix),V.KIND)
        p=dict(format=RT.rules(RT.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=RT.source_plan(S,R,work,wp,met,mp))
        st=RT.numeric_stage(p,pp,met,mp);n=N.scope(p,pp,st,stp,met,mp,rigs,W.MODEL.read_bytes());assert n['status']=='NUMERIC_CANDIDATE',n['refusals']
        local={i:assets[i] for i in b['bindings']};d=D.prepare(p,pp,st,stp,n,npin,work,wp,z,ip,local)
        c=C.scope(p,pp,st,stp,n,npin,{i:rigs[k] for i,k in b['bindings'].items()},[160,120])
        v=V.prepare(d,dp,c,cp,n,npin,p,pp,st,stp,{i:q['rig'] for i,q in local.items()},z,{i:q['pack'] for i,q in local.items()})
        scenes.append((vp,v,dp,d))
        if include_departments:
            departments.append(dict(scene=scene,plan=p,plan_pin=pp,stage=st,stage_pin=stp,motion=n,motion_pin=npin,camera=c,camera_pin=cp,drawing=d,drawing_pin=dp,view=v,view_pin=vp,metric=met,metric_pin=mp,rig_bytes={i:rigs[k] for i,k in b['bindings'].items()},assets=local,kit=kit,bindings=b,props=pr,calibration=cal))
    result=[work,wp,z,ip,scenes]
    return (result,dict(source=S,reading=R,source_work=work0,source_work_pin=work0pin,normalized_source_pin=sp,reading_pin=rp,departments=departments)) if include_departments else result

class Tests(unittest.TestCase):
    def test_two_complete_source_contexts(self):
        with tempfile.TemporaryDirectory() as t:
            for ix,text in enumerate((A,B)):
                h=Path(t)/str(ix);h.mkdir();a=source_cases(text,h);d=G.prepare(*a)
                self.assertEqual(len(d['scenes']),len(a[0]['scenes']));self.assertFalse(d['asset_reuse_authorized']);self.assertFalse(d['provider_authorized']);self.assertFalse(d['production_release'])
                self.assertEqual(len(d['assets']),len(a[2]['actors']))
                self.assertEqual(sum(len(x['uses']) for x in d['assets']),sum(len(x['actor_intrinsics']) for x in a[0]['scenes']))
                # Input order cannot reorder source scenes. One repeated actor
                # from B retains one reusable identity, distinct scene uses.
                b=list(a);b[-1]=list(reversed(a[-1]));self.assertEqual(G.prepare(*b),d)
                if text==B:self.assertEqual(len(d['assets']),1);self.assertEqual(len(d['assets'][0]['uses']),2)
                for fault in ('missing','duplicate','foreign-scene','source','state','rig','frame','shot','pose','visibility','exposure','promotion'):
                    b=list(a);b[-1]=copy.deepcopy(a[-1]);v=b[-1][0][1];dr=b[-1][0][3]
                    if fault=='missing':b[-1].pop()
                    elif fault=='duplicate':b[-1].append(b[-1][0])
                    elif fault=='foreign-scene':v['scene']='foreign'
                    elif fault=='source':dr['work']['id']='foreign'
                    elif fault=='state':dr['actors'][0]['state']='foreign-wardrobe'
                    elif fault=='rig':v['guide_rows'][0]['actors'][0]['rig']['sha256']='f'*64
                    elif fault=='frame':v['guide_rows'][0]['export_uses'][0]['frame']+=1
                    elif fault=='shot':v['guide_rows'][0]['shot']='foreign'
                    elif fault=='pose':v['guide_rows'][0]['actors'][0]['pose_sha256']='f'*64
                    elif fault=='visibility':v['guide_rows'][0]['actors'][0]['geometry']['actual_visibility']=True
                    elif fault=='exposure':next(iter(v['exposure_review'].values()))['actual_exposure_holds']=[]
                    elif fault=='promotion':v['provider_authorized']=True
                    with self.subTest(fault=fault):
                        with self.assertRaises((ValueError,KeyError)):G.prepare(*b)
    def test_registered_global_actor_ordinary_route(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,gateset as GS,policy as POL,lineage as LN,registry as REG
        self.assertEqual(RUN.SCENE_GLOBAL_ACTOR_WORK_MODE,G.MODE);self.assertEqual(POL.POLICY['gates'][G.KIND],{'global-actor-work':G.RULES})
        fn,code=GS.routed(G.KIND,'global-actor-work');self.assertIs(fn,G.gate);self.assertIn(G.WORKER,code);self.assertTrue(all((ROOT/f).is_file() for f in code))
        self.assertEqual(REG.SUITES['scene_actor_global_work'],'regress/scene_actor_global_work.py')
        for count in (2,3):
            o=G.declaration('global-actor-'+str(count));ids=['work']+['view'+str(j) for j in range(count)]
            work=dict(id='metric',run=['{py}',M.WORKER,M.MODE],inputs=['a','b','c'],makes=[M.declaration('work')])
            views=[dict(id='scene'+str(j),run=['{py}',V.WORKER,V.MODE],inputs=['drawing'+str(j),'camera'+str(j)],makes=[V.declaration('view'+str(j))],diagnostic=True) for j in range(count)]
            st=dict(id='global',needs=['metric']+[q['id'] for q in views],run=['{py}',G.WORKER,G.MODE],inputs=ids,makes=[o],diagnostic=True)
            self.assertEqual(DG.declaration(G.MODE,st['id'],{'output_id':o['id']}),(G.WORKER,'character-design',[o]))
            self.assertEqual(RUN.coordinator_mode(st),G.MODE);self.assertEqual(RUN.coordinator_execution(G.MODE),'in-process-metadata');self.assertTrue(RUN.media_stage(st));self.assertIn(G.MODE,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(G.MODE,RUN.CODE_GUARD_MODES)
            self.assertEqual(G.MA.roster({'stages':[st]},[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],G.MODE)
            self.assertTrue(RUN.global_actor_work_inputs(st,[work,*views],ids))
            for wrong in (dict(views[0],run=['{py}','fake.py','anything']),dict(views[0],diagnostic=False),dict(views[0],makes=[D.declaration(ids[1])])):
                with self.assertRaises(ValueError):RUN.global_actor_work_inputs(st,[work,wrong,*views[1:]],ids)
            with self.assertRaises(ValueError):RUN.global_actor_work_inputs(st,[dict(work,diagnostic=True),*views],ids)
            with self.assertRaises(ValueError):RUN.global_actor_work_inputs(st,[work,*views],ids[:-1])
            for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['extra']),dict(st,inputs=ids[:1]),dict(st,inputs=ids[:1]*2)):
                with self.assertRaises(ValueError):RUN.coordinator_mode(bad)
            bad=dict(st,run=['{py}','other.py','anything']);self.assertTrue(RUN.media_stage(bad))
            with tempfile.TemporaryDirectory() as t:
                p=Path(t)/'project.json';forged=dict(bad,inputs=[],needs=[]);p.write_bytes(W.canon(dict(name='forged-global-actor',stages=[forged])))
                with self.assertRaisesRegex(RUN.Invalid,'exact private diagnostic source-global actor work worker required'):RUN.load(p,Path(t)/'out')
            with patch.object(G.TREE,'selected_tree',side_effect=AssertionError('unexpected private read')) as read:
                with self.assertRaisesRegex(ValueError,'code-only'):RUN.coordinator_call(G.MODE,None,{'stages':[st]},ids,[],None,declared=o)
                with self.assertRaises(ValueError):RUN.coordinator_call(G.MODE,None,{'stages':[st]},ids,[],None,declared=o,approved_media=True)
                with self.assertRaisesRegex(ValueError,'global actor work ancestry'):APP.verify_data_graph({'stages':[st]})
                read.assert_not_called()
            selected=[pin('work',M.KIND)]+[pin(i,V.KIND) for i in ids[1:]];guards=[pin('code:worker','code')];files={o['path']:dict(sha256='b'*64,bytes=20)}
            proof=dict(format=G.RULES,mode=G.MODE,diagnostic=True,output=dict(o,sha256='b'*64),selected=selected,guards=guards,provider_authorized=False,production_release=False)
            self.assertTrue(LN.scene_actor_global_work_matches(st,proof,files,selected,guards))
            for fault in ('draft','source','guard','provider','release','mode','path','foreign','guard-only'):
                b=copy.deepcopy(proof);q=copy.deepcopy(st)
                if fault=='draft':b['diagnostic']=False
                elif fault=='source':b['selected'][0]['sha256']='e'*64
                elif fault=='guard':b['guards']=[]
                elif fault=='provider':b['provider_authorized']=True
                elif fault=='release':b['production_release']=True
                elif fault=='mode':q['diagnostic']=False
                elif fault=='path':b['output']['path']='foreign.json'
                elif fault=='foreign':b['selected'][1]['kind']='camera'
                else:b['guards'].append(b['selected'].pop())
                self.assertFalse(LN.scene_actor_global_work_matches(q,b,files,selected,guards))
    def test_private_scope_refusal(self):
        self.assertTrue(G.roles([M.KIND,V.KIND,V.KIND]));self.assertFalse(G.roles([M.KIND,D.KIND,V.KIND]))
        with patch.object(G.MA,'active',side_effect=G.MA.Refused('no owner scope')),patch.object(G.PC,'exact') as read,patch.object(G.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=G.KIND,draft=True,version=1,fp='a'*64,sha256='b'*64)}}),id='x')
            self.assertEqual(G.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):G.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
