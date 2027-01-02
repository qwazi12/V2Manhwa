"""Numerical per-scene actor, stage and camera descriptors. Not a suite."""
from assets import scene_actor_drawing_work as D,scene_actor_view_work as V,pack as PK
from motion import scene_runtime as RT,scene_runtime_motion as N,scene_runtime_camera as C,scene_local_metric as L,worker as W
from plan import scene_intrinsic_binding as I,scene_metric_work as M,story_scene_assembly as SA
from regress.source_fixture_helpers import pin
from regress.typed_metadata_fixture import fixture
from regress.typed_scene_fixture import pair,metric_fixture
from character import skeleton as SK

def source_cases(text,root,*,include_departments=False,source_pair=None):
    S,R=pair(text)[:2] if source_pair is None else source_pair
    work0,work0pin,actors,actorpin,prop,proppin=fixture(text,S,R);raw=SA.compile(S,R);sp=pin('source','story-source');rp=pin('reading','story-reading');work0.update(normalized=sp,reading=rp)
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
        st=RT.numeric_stage(p,pp,met,mp);n=N.scope(p,pp,st,stp,met,mp,rigs,W.MODEL.read_bytes());assert n['status']==N.NUMERIC_CANDIDATE,n['refusals']
        local={i:assets[i] for i in b['bindings']};d=D.prepare(p,pp,st,stp,n,npin,work,wp,z,ip,local)
        c=C.scope(p,pp,st,stp,n,npin,{i:rigs[k] for i,k in b['bindings'].items()},[160,120])
        v=V.prepare(d,dp,c,cp,n,npin,p,pp,st,stp,{i:q['rig'] for i,q in local.items()},z,{i:q['pack'] for i,q in local.items()})
        scenes.append((vp,v,dp,d))
        if include_departments:
            departments.append(dict(scene=scene,plan=p,plan_pin=pp,stage=st,stage_pin=stp,motion=n,motion_pin=npin,camera=c,camera_pin=cp,drawing=d,drawing_pin=dp,view=v,view_pin=vp,metric=met,metric_pin=mp,rig_bytes={i:rigs[k] for i,k in b['bindings'].items()},assets=local,kit=kit,bindings=b,props=pr,calibration=cal))
    result=[work,wp,z,ip,scenes]
    return (result,dict(source=S,reading=R,source_work=work0,source_work_pin=work0pin,normalized_source_pin=sp,reading_pin=rp,departments=departments)) if include_departments else result
