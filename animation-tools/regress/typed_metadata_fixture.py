"""Reusable text and JSON source declarations, without a narrator or motion test dependency."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from studio import scene_pipeline_requests as X,policy as PL
from plan import readings as RD,story
from regress.f5_source_plan_effects import entity,event
from regress.source_fixture_helpers import pin,write_text
from series import scene_asset_source as SAS
from assets import scene_actor_intrinsic as AI
from motion import worker as W
from studio.native_character_contract import pose_slots

def fixture(text,source,reading):
    from world import scene_prop_intrinsic as P
    sp=pin('raw','data',W.sha(text.encode()));sa=pin('source-authority',SAS.SOURCE);wp=pin('source-work',SAS.WORK);ap=pin('actor-intrinsic',AI.KIND);pp=pin('prop-intrinsic',P.BIND)
    scope=SAS.source_scope(source,reading,sp['sha256']);work=dict(format=SAS.WORK_RULE,source=sp,source_authority=sa,source_event='fixture-source-event',jobs=SAS.design_jobs(scope),art_approved=False,provider_authorized=False,metric_calibrated=False)
    rows=[];fields=[]
    for n,j in enumerate(work['jobs']):
        q=j['subject'];i=q['source_entity']
        if q['kind']=='character':
            rows.append(dict(source_entity=i,canonical_entity=q['canonical_entity'],asset_actor=q['asset_actor'],source_work_job=j['job_id'],state='fixture-state',height_m=1.4+n*.1,source_geometry_sha256='%064x'%(n+21),pose_count=len(pose_slots()),**{r:pin(i+'-'+r,k,'%064x'%(n+100)) for r,k in AI.ROLES.items()}))
        elif q['kind']=='prop':fields.append(dict(entity=i,canonical_entity=q['canonical_entity'],source_work_job=j['job_id'],intrinsic_sha256='%064x'%(n+40)))
    actor=dict(format=AI.RULES,source_work=wp,source_authority=sa,source=sp,source_event=work['source_event'],owner_intent=pin('intent','original-design-intent'),actors=rows,authority='APPROVED_CURRENT_SOURCE_ACTOR_INTRINSIC_IDENTITY_AND_RIG_ONLY_NO_PLACEMENT_OR_PHYSICAL_STATE',metric_placement=False,physical_state_verified=False,provider_authorized=False,production_release=False)
    prop=dict(format=P.BIND_RULE,work=wp,source=sp,source_event=work['source_event'],fields=fields,authority='CURRENT_SIGNED_DOCUMENTARY_INTRINSIC_PROP_SCOPE_ONLY',documentary_metric_approved=True,art_approved=False,physical_support_verified=False,production_release=False) if fields else None
    return work,wp,actor,ap,prop,pp if fields else None

def source(k,single=False):
    a,b,c,d=('Nia','Sol','gallery','workshop') if k==0 else ('Ivo','Uma','station','library')
    text=f'In a {c}, {a} waits.' if single else f'In a {c}, {a} waits. In a {d}, {b} waits.'
    def rows(p):
        return [entity(p+'room',1,'a '+c,'place',c),entity(p+'actor',1,a,'person',a),event(p+'wait',1,'waits','wait',p+'actor',places=[['in',p+'room']]),entity(p+'otherroom',2,'a '+d,'place',d),entity(p+'otheractor',2,b,'person',b),event(p+'otherwait',2,'waits','wait',p+'otheractor',places=[['in',p+'otherroom']])][:3 if single else 6]
    t='2027-01-01T06:00:00Z';reg=RD.new_register(text)
    raw=[W.canon(dict(format=RD.FORMAT,reader='fixture-'+p,kind='person',recorded_as='live',made_at=t,source_sha256=W.sha(text.encode()),records=rows(p))) for p in ('a','b')]
    for x in raw:RD.register(reg,x,text,t)
    return text,story.text_source(text,'typed story'),RD.compare(text,raw,reg)['reading']
def base(h,k,spoken=False,with_narrator=False,single=False,*,narrator_source=None):
    text,src,rd=source(k,single);current={};stages=[];owners={}
    def remember(p):current[p['id']]=p;return p
    def env(i,kind,d):
        raw=W.canon(d)+b'\n';p=remember(pin(i,kind,W.sha(raw)));return dict(pin=p,raw=raw)
    def root(id,raw,kind='data',path=None):
        f=path or h/(id+'.json')
        if path is None:write_text(f,raw)
        st=dict(id=id,department='intake',kind=kind,files=[str(f)],assets={str(f):{'sha256':W.sha(f.read_bytes()),'is':'inert static fixture'}})
        # actual ordinary source output IDs, no source registration/read
        o=X.PC.source_outputs(st,h,PL.POLICY,ROOT)[0];p=remember(pin(o['id'],o['kind'],W.sha(f.read_bytes())));owners[p['id']]=id;stages.append(st);return p
    def command(o,run,ids,department='planning',diagnostic=False):
        sid=o['id'];st=dict(id=sid,department=department,run=run,needs=list(dict.fromkeys(owners[i] for i in ids)),inputs=ids,makes=[o],diagnostic=diagnostic)
        stages.append(st);owners[sid]=sid;return sid
    def mod(module,mode,i,ids,diagnostic=False):
        o=module.declaration(mode,i) if module in (SAS,X.LM,X.RT) else module.declaration(i)
        return command(o,['{py}',module.WORKER,mode],ids,diagnostic=diagnostic)
    def placeholder(p):
        remember(p);i=p['id'];command(dict(id=i,kind=p['kind'],path=i+'/'+i+'.json'),['{py}','regress/scene_pipeline_requests.py'],[],department='character-design')
        # Inert non-draft role declaration; no selected untrusted worker
        # input and no actual approvals or producer execution.
        stages[-1].pop('inputs')
    raw=root('raw-story',text.encode());aux=[root('reader-'+str(i),b'{}')['id'] for i in range(3)]
    sp=env('story-source','story-source',src)['pin'];rp=env('story-reading','story-reading',rd)['pin']
    command(dict(id=sp['id'],kind=sp['kind'],path='story-source.json'),['{py}','studio/source_normalization.py','normalize-source'],[raw['id']])
    command(dict(id=rp['id'],kind=rp['kind'],path='story-reading.json'),['{py}','studio/source_normalization.py','normalize-reading'],[raw['id'],sp['id'],*aux])
    wk,wp,act,ap,prop,pp=fixture(text,src,rd);need=lambda q:(_ for _ in ()).throw(ValueError('unexpected prop fixture')) if not q else None
    need(prop is None);wk['normalized']=sp;wk['reading']=rp;wk['source']=raw;act['source']=raw
    aup=wk['source_authority'];remember(aup);remember(wp);remember(ap)
    mod(SAS,SAS.SOURCE,aup['id'],[raw['id'],sp['id'],rp['id']]);mod(SAS,SAS.WORK,wp['id'],[aup['id']])
    arts=[]
    for z in act['actors']:
        for role in AI.ROLES:
            p=z[role];placeholder(p);arts.append(p['id'])
    ip=act['owner_intent'];placeholder(ip);mod(AI,AI.MODE,ap['id'],[aup['id'],wp['id'],ip['id'],*arts])
    intr=X.I.combine(wk,wp,act,ap,prop,pp);ie=env('intrinsic',X.I.KIND,intr);mod(X.I,X.I.MODE,ie['pin']['id'],[wp['id'],ap['id']])
    work=X.M.compile(src,rd,sp,rp,wk,wp,intr,ie['pin']);we=env('metric-work',X.M.KIND,work);mod(X.M,X.M.MODE,we['pin']['id'],[ie['pin']['id'],sp['id'],rp['id']])
    model=root('segment-model',b'',path=W.MODEL.resolve())
    intent=dict(format='audio-intent-1',narration='spoken' if spoken else 'wordless',effects=True,reason='Static source test fixture; no audio')
    raw_intent=W.canon(intent)+b'\n';aip=root('audio-intent',raw_intent,'audio-intent');ae=dict(pin=aip,raw=raw_intent)
    A=X.SA.compile(src,rd);rets=[];by={r['source_entity']:r for r in intr['actors']}
    for n,j in enumerate(work['scenes']):
        docs=[root(f'metric-{n}-doc-{x}',b'{}')['id'] for x in range(5)]
        rigs=[x['rig']['id'] for x in j['actor_intrinsics']];arts=[by[x['source_entity']]['articulation']['id'] for x in j['actor_intrinsics']]
        review=remember(pin(f'metric-review-{n}',X.LM.REVIEW));mod(X.LM,X.LM.REVIEW,review['id'],[we['pin']['id'],*docs,*rigs,*arts])
        # Static approved-shaped metadata only: no actual signed gate fixture.
        p=A['scenes'][n]['plan'];ret=dict(format=X.LM.AR,review=review,source_event=work['source_event'],work=we['pin'],proof=dict(scene=j['scene'],intent=X.LM.intent(work,j),source_plan=p,stage=dict(samples_n=j['native_range'][1]-j['native_range'][0]+1)),authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',physical_state_verified=False,physical_support_verified=False,production_release=False)
        re=env('metric-return-'+str(n),X.LM.RETURN,ret);mod(X.LM,X.LM.RETURN,re['pin']['id'],[review['id']]);rets.append(dict(scene=j['scene'],record=re))
    narrator=None
    if spoken and with_narrator:
        from plan import story_scene_record as AA,story_scene_jobs_record as JJ,story_scene_join_record as JO
        from narration import scene_narration_pre_native as PN,scene_narration_review as G
        if narrator_source is None:raise ValueError('separate approved-shaped narrator fixture required')
        ar=remember(pin('source-assembly',AA.KIND));mod(AA,AA.MODE,ar['id'],[sp['id'],rp['id']],True)
        jr=remember(pin('source-jobs',JJ.KIND));mod(JJ,JJ.MODE,jr['id'],[ar['id']],True)
        jo=remember(pin('source-join',JO.KIND));mod(JO,JO.MODE,jo['id'],[jr['id']],True)
        align=root('alignment-metadata',b'{}',PN.R.SOURCE)
        # Declare a non-existing source-audio fixture path, never create/read
        # audio. Static-only; RUN is poisoned before ordinary source access.
        f=h/'private-canonical-narrator.wav';ast=dict(id='original-narrator',department='sound',kind=G.AUDIO,files=[str(f)],assets={str(f):{'sha256':'f'*64,'is':'not present static fixture'}})
        o=X.PC.source_outputs(ast,h,PL.POLICY,ROOT)[0];ap=remember(pin(o['id'],o['kind'],'f'*64));owners[ap['id']]=ast['id'];stages.append(ast)
        pre=remember(pin('narrator-pre-native',PN.KIND));mod(PN,PN.MODE,pre['id'],[jo['id'],align['id'],aip['id']],True)
        g=remember(pin('reviewed-global',G.KIND));mod(G,G.MODE,g['id'],[pre['id'],ap['id']],True)
        t=narrator_source(src,rd,intent,work['source_event']);t.update(local_source_jobs=jr,reviewed_global=g)
        narrator=env('local-timing',X.L.KIND,t);mod(X.L,X.L.MODE,narrator['pin']['id'],[g['id'],jr['id']],True)
    project=dict(name='fixture-source-pipeline-'+str(k),stages=stages,fps=[24,48,60])
    return project,dict(metric_work=we,intrinsic=ie,metric_returns=rets,segment_model=model,audio_intent=ae,narrator_timing=narrator),current
