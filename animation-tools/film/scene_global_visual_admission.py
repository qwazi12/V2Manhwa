"""Whole-source visual-only composition admission for ordinary source-local
scenes. All selected inputs must already have current independent local
visual and native clock witnesses. This stage reads metadata under a
separately authorized scope; it neither decodes nor produces a film, approves
a cross-cut, changes source timing, mixes audio, or grants release.
"""
from collections import Counter
from fractions import Fraction
from pathlib import Path
from manifest import Manifest
from plan import scene_metric_work as M,story_scene_assembly as SA,story_scene_jobs as J,story_scene_join as JOIN,schema as X
from studio import media_authority as MA,role_output as RO,native_obligation_intent as NOI,scene_ordinary_plan as OP
from motion import worker as W,scene_runtime as RT
from assets import scene_ordinary_actor_binding as AB,chapter_scene_ordinary_actor_binding as CAB,design_adoption as DA
from motion import chapter_scene_runtime as CRT
from studio import chapter_global_source_scope as CG
from finish import production_cels as PC,production_cel_worker as CW
from film import visual_video as VV
from render import proof_on_record as RPO
from world import precipitation_coordinator as TREE
from grey3d.motion3_clock import MotionClock
WORKER='film/scene_global_visual_admission.py';MODE=KIND='approved-scene-global-visual-admission';RULES=MODE+'-2'
RATES=(24,48,60);LOCAL=('plan-2','motion','camera','shot-plan',NOI.KIND,'rendered')
LEGACY_PROFILE='bloodshot'
PROP_RENDERED='ordinary-prop-rendered'
PROP_VIDEO='ordinary-prop-visual-video'
PROP_CANDIDATE='ordinary-prop-render-candidate'
PROP_LOCAL=(*LOCAL[:-1],PROP_RENDERED)
need=PC.need;hold=PC.wait
def declaration(i):
    need(PC.AD.ident(i),'invalid whole-source visual output ID');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds,profile=None):
    q=Counter(kinds);n=q.pop('plan-2',0)
    if n<1:return False
    if profile in (None,'ordinary-prop') and q==Counter({M.KIND:1,**{k:n for k in PROP_LOCAL[1:]},PROP_VIDEO:3*n}):return True
    return profile in (None,LEGACY_PROFILE) and any(q==Counter({origin:1,**{k:n for k in LOCAL[1:]},'video':3*n}) for origin in (M.KIND,CG.KIND))
def fullpin(p,k=None):
    need(type(p) is dict and set(p)=={'id','kind','version','fp','sha256'} and type(p['id']) is str and p['id'] and type(p['version']) is int and p['version']>=1 and W.ishex(p['fp']) and W.ishex(p['sha256']) and (k is None or p['kind']==k),'invalid exact registered visual role pin');return p
def hashrows(rows):return W.sha(W.canon(rows))
def pins(rec,i):return fullpin(PC.pin(rec[i][1]))
def selected(rec,i,k):return [x['id'] for x in rec[i][1]['parents'] if rec[x['id']][1]['kind']==k]
def only(rec,i,k):
    rows=selected(rec,i,k);need(len(rows)==1,'exact selected '+k+' required');return rows[0]
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact whole-source visual metadata role')
def exact_parents(rec,i,k,wanted):
    a=selected(rec,i,k);need(len(a)==len(set(a)) and set(a)==set(wanted),'foreign/guard-only exact local '+k+' lineage')

def scope(source,reading,sourcepin,readingpin,metric,mp,locals,*,profile='bloodshot'):
    """Independent pure metadata and exact ordered-frame assembly kernel.
    Actual local witnessed authority belongs to derive(), never this utility.
    Every rate carries its own contiguous source-native export addresses;
    the terminal physical sample is not an additional delivered frame.
    """
    fullpin(sourcepin,'story-source');fullpin(readingpin,'story-reading');fullpin(mp,M.KIND)
    A=SA.compile(source,reading);jobs=J.compile(source,reading,A);join=JOIN.compile(source,reading,A,jobs)
    need(metric['format']==M.RULES and metric['authority']=='EXACT_SOURCE_INTRINSIC_TO_LOCAL_METRIC_PROCUREMENT_ONLY' and metric['production_release'] is False and metric['source']==sourcepin and metric['reading']==readingpin and metric['assembly_sha256']==A['assembly_sha256'] and metric['clock']==A['clock'],'foreign current original source/metric scene clock')
    need([r['scene'] for r in metric['scenes']]==[s['id'] for s in A['scenes']]==[r['scene'] for r in locals],'missing, reordered, duplicate or foreign local visual scene')
    clock=A['clock'];native_end=clock['native_samples']-1;need(clock['native_hz']==240 and native_end==clock['plan_frames']*10,'unsupported original source global clock')
    need(set(clock['exports'])=={str(r) for r in RATES} and all(type(clock['exports'][str(r)]) is int and 0<clock['exports'][str(r)]<=VV.MAX_FRAMES for r in RATES),'wrong bounded complete global delivery rates')
    result=_assemble(source,reading,sourcepin,readingpin,metric,mp,locals,A,jobs,join,clock,native_end,profile=profile)
    if profile=='ordinary-prop':
        result['visual_profile']=profile
        for rate in RATES:verify_prop_frames(result,rate)
    return result

def chapter_inputs(scope,sp):
    """Separate exact chapter editorial source role; no typed-story alias.
    The CGSS live gate supplies authorization and independently replayed
    source coverage; this pure helper does not approve any media."""
    fullpin(sp,CG.KIND)
    need(scope['format']==CG.RULES and scope['origin']=='canonical-chapter-panels' and scope['authority']=='EXACT_CANONICAL_CHAPTER_EDITORIAL_SOURCE_ONLY_NOT_NARRATOR_OR_AV_APPROVAL' and scope['production_release'] is False and scope['visual_verified'] is False and scope['physical_verified'] is False and scope['narration_timing_verified'] is False and scope['scope_sha256']==X.sha({k:v for k,v in scope.items() if k!='scope_sha256'}) and sp['sha256']==W.sha(W.canon(scope)+b'\n'),'foreign canonical chapter editorial scope identity')
    fullpin(scope['source'],'data');fullpin(scope['normalized'],'story-source');fullpin(scope['reading'],'story-reading');fullpin(scope['chapter_record'],'chapter-source-record')
    n=scope['global_frames'][1];clock=dict(plan_fps=24,native_hz=240,plan_frames=n,native_samples=n*10+1,exports=scope['exports'])
    need(scope['clock']['new_plan_frames']==n and scope['clock']['native_hz']==[240,1] and scope['clock']['exports']==clock['exports'] and scope['global_frames']==[0,n] and scope['global_native_range']==[0,n*10] and scope['global_samples']==[0,n*2000] and all(n*r%24==0 and scope['exports'][str(r)]==n*r//24 for r in RATES),'foreign exact canonical chapter numeric editorial clock')
    if 'narration_timing' in scope:
        from narration import chapter_scene_narration_record as CT
        fullpin(scope['narration_timing'],CT.NARRATOR);b=scope['narration_clock_binding']
        need(b['pin']==scope['narration_timing'] and b['global_frames']==scope['global_frames'] and b['global_native_range']==scope['global_native_range'] and b['global_pcm_samples']==scope['global_samples'] and b['actual_local_audio_verified'] is False,'foreign actual reviewed chapter narrator clock binding')
    rows=scope['scenes'];ids=[x['scene'] for x in rows];need(ids and len(ids)==len(set(ids)) and all(len(x['source_panels'])>=1 for x in rows),'missing or duplicate canonical chapter panel scenes')
    for k in ('source_units','source_events'):
        v=[y for x in rows for y in x[k]];need(v==scope[k] and len(v)==len(set(v)),'missing/duplicate canonical chapter '+k)
    need([y for x in rows for y in x['source_panels']]==scope['canonical_panels'] and not set(scope['canonical_panels'])&set(scope['credit_only_panels']),'missing / credit-only / reordered canonical chapter panel scope')
    cuts=[]
    for i,q in enumerate(scope['cuts']):
        need(i+1<len(rows) and (q['from_scene'],q['to_scene'])==(ids[i],ids[i+1]) and q['global_native_i']==rows[i]['global_native_range'][1]==rows[i+1]['global_native_range'][0] and q['global_sample']==q['global_native_i']*200 and q['diegetic_elapsed'] is None and q['transport'] is None and q['actual_transition_verified'] is False,'foreign chapter editorial cut; actual physical transfer remains unproved')
        cuts.append(dict(q,origin=scope['origin'],id='chapter-cut:'+q['from_scene']+':'+q['to_scene'],native_tick=q['global_native_i']))
    need(len(cuts)==len(rows)-1,'missing chapter source scene cut')
    # Exact canonical identity occurrences. Each recurring entity may need an
    # independent identity review even across a nonadjacent chapter cut.
    recurrences=[];last={}
    for x in rows:
        seen=set()
        for q in x['source_occurrences']:
            k=q['canonical_id'];need(k not in seen,'ambiguous canonical chapter occurrence within a scene');seen.add(k)
            if k in last:
                before,l=last[k]
                recurrences.append(dict(origin=scope['origin'],entity=k,role='canonical-source-identity',from_scene=before['scene'],to_scene=x['scene'],from_occurrence=l,to_occurrence=q,actual_transition_verified=False,diegetic_elapsed=None,transport=None))
            last[k]=(x,q)
    return clock,dict(join_sha256=scope['scope_sha256'],cuts=cuts,recurrences=recurrences)

def chapter_scope(scope,sp,locals):
    """Chapter-specific source and panel geometry joins; actual local visual
    observation and clock kernel is shared, never fake original typed source."""
    clock,join=chapter_inputs(scope,sp);rows=scope['scenes'];need([x['scene'] for x in locals]==[x['scene'] for x in rows],'missing/foreign/reordered canonical chapter local visual scenes')
    a=[];j=[];global_shots=[]
    for x,L in zip(rows,locals):
        p=L['plan'];need(L['pins']['plan']==x['plan'] and L['pins']['runtime']==x['runtime'] and p['plan_sha256']==x['local_plan_sha256'] and p['timing']['frames']==x['local_native_range'][1]//10,'foreign chapter local runtime/plan identity')
        need([q['local_shot'] for q in x['source_shots']]==[q['id'] for q in p['shots']],'missing canonical source chapter shot')
        lo,hi=x['global_native_range']
        a.append(dict(id=x['scene'],global_frames=x['global_frames'],window={'native_range':[lo,hi]},plan=p))
        j.append(dict(location=x['canonical_location'],source_units=x['source_units'],source_events=x['source_events'],window={'exports':x['exports']}))
        for q,k in zip(x['source_shots'],p['shots']):
            need(q['panels'] and set(q['panels'])<=set(x['source_panels']) and q['source_units']==k['units'] and q['local_frames']==k['f'] and q['new_global_frames']==[lo//10+z for z in k['f']],'foreign exact chapter shot panel/source frame scope')
            global_shots.append(dict(scene=x['scene'],local_shot=q['local_shot'],window={'native_range':[10*z for z in q['new_global_frames']]}))
    # Explicit private common kernel descriptors, not registered typed source
    # or original plan identities. Canonical chapter pin and row preserved.
    A=dict(scenes=a,global_shots=global_shots,assembly_sha256=scope['scope_sha256']);jobs=dict(scenes=j)
    return _assemble(None,None,scope['source'],scope['reading'],scope,sp,locals,A,jobs,join,clock,scope['global_native_range'][1],chapter=True)

def _prop_scope(L,ids):
    """Validate metadata only. Signed read scopes and live witnesses are required in derive."""
    from render import ordinary_prop_scene_bridge as SB, ordinary_prop_actor_semantics as AS, ordinary_prop_visual_story_review as VS
    e=L['prop_evidence'];p=L['pins'];Q=L['request'];C=L['candidate'];d=L['rendered']
    need(set(e)=={'frames','complete','folder'} and e['folder'] and not Path(e['folder']).is_absolute() and '..' not in Path(e['folder']).parts,'wrong local prop proof metadata')
    def check(pin,k,doc):
        need(fullpin(pin,k)['sha256']==W.sha(W.canon(doc)+b'\n'),'stale exact local '+k+' metadata')
    check(p['rendered'],PROP_RENDERED,d)
    check(L['candidate_pin'],PROP_CANDIDATE,C)
    inputs=d['inputs']
    for k,v in inputs.items():fullpin(v,k)
    for k,v in [('motion',p['motion']),('camera',p['camera']),('picture-plan',L['intent']['roles']['picture']),
                ('renderrequest',L['request_pin']),(PROP_CANDIDATE,L['candidate_pin']),(SB.LED.KIND,C['ledger']),(SB.PR.KIND,C['prop_requests'])]:
        need(PC.same(inputs[k],v),'foreign current prop receipt role '+k)
    need(C['request']==L['request_pin'] and C['size']==Q['size']==[L['camera']['width'],L['camera']['height']],'foreign prop candidate request or camera')
    for k,role in [('movement','motion'),('camera','camera'),('layerplan','picture-plan')]:
        r=Q['inputs'][k];v=inputs[role]
        need(PC.same(r,dict(id=v['id'],sha256=v['sha256'],kind=role,fingerprint=v['fp'],version=v['version'])),'foreign prop request input '+role)
    complete=e['complete'];op=inputs[SB.OPA.ALL]
    check(op,SB.OPA.ALL,complete)
    need(complete['kind']==SB.OPA.ALL and complete['production_release'] is False and complete['whole_final_semantic_review_required'] is True and complete['holds']==[] and
         complete['authority']=='COMPLETE_INDEPENDENT_PROP_VISUAL_AND_REQUIRED_NATIVE_FORCE_SCOPE_NOT_WHOLE_FILM','unqualified local prop completion')
    seq=fullpin(d['actor_sequence'],AS.SEQUENCE);review=fullpin(d['story_review'],VS.REVIEW)
    ids.extend(v['id'] for v in (seq,review,op,inputs[SB.LED.KIND],inputs[SB.PR.KIND],inputs['picture-plan'],fullpin(complete['force_proof'],SB.OPA.NF.KIND)))
    entries=e['frames'];ordered=SB.coverage(L['candidate_pin'],op,Q,C,complete,entries)
    need(PC.same(ordered,[v for v,_ in entries]),'reordered current native frame proof')
    source=dict(actor_sequence=seq,story_review=review,visuals={r:v['pin'] for r,v in L['clips'].items()},frames=ordered,production_release=False)
    need(PC.same(d,SB.visual_receipt(inputs,source,d['source_grant_sha256'])),'foreign visual-only prop scene source receipt')
    observations={str(r):[] for r in RATES}
    for pin,f in entries:
        check(pin,SB.FRAME,f)
        ids.extend([pin['id'],fullpin(f['acquisition'],SB.ACQ)['id']])
        need(f['authority']=='CURRENT_INDEPENDENT_FULL_SCENE_MASK_AND_SOURCE_SCOPE_ONLY_NOT_FINAL_ACTOR_SEMANTIC_APPROVAL' and f['canvas']==Q['size'],'missing independent scene frame proof')
        observations[str(f['clock']['fps'][0])].append(f)
    return observations

def _assemble(source,reading,sourcepin,readingpin,metric,mp,locals,A,jobs,join,clock,native_end,*,chapter=False,profile='bloodshot'):
    prop=profile=='ordinary-prop'
    need(profile=='bloodshot' or (prop and not chapter),'unsupported whole-source visual profile')
    if prop:from film import ordinary_prop_visual_video as PV
    need(set(clock['exports'])=={str(r) for r in RATES} and all(type(clock['exports'][str(r)]) is int and 0<clock['exports'][str(r)]<=VV.MAX_FRAMES for r in RATES),'wrong bounded complete global delivery rates')
    out=[];used=set();end=0;canvas=None;rate_digests={str(r):[] for r in RATES}
    for a,j,ms,L in zip(A['scenes'],jobs['scenes'],metric['scenes'],locals):
        sid=a['id'];lo,hi=a['window']['native_range'];n=hi-lo;need(lo==end and 0<=lo<hi<=native_end and (True if chapter else ms['scene_job_sha256']==j['job_sha256'] and ms['source_location']==j['location'] and ms['global_frames']==a['global_frames'] and ms['native_range']==[lo,hi] and ms['source_units']==j['source_units'] and ms['source_events']==j['source_events'] and ms['source_plan_sha256']==a['plan']['plan_sha256']),'foreign source scene work partition');end=hi
        keys={'scene','pins','runtime','plan','motion','camera','shots','intent','rendered','candidate','request','clips','candidate_pin','request_pin','binding'}
        if prop:keys.add('prop_evidence')
        need(set(L)==keys and set(L['pins'])=={'runtime','plan','motion','camera','shots','intent','rendered','binding'},'wrong exact local visual record')
        p=L['pins'];kinds={'runtime':CRT.PLAN if chapter else RT.PLAN,'plan':'plan-2','motion':'motion','camera':'camera','shots':'shot-plan','intent':NOI.KIND,'rendered':'rendered','binding':CAB.KIND if chapter else AB.KIND}
        if prop:kinds['rendered']=PROP_RENDERED
        for k,v in kinds.items():fullpin(p[k],v)
        fullpin(L['candidate_pin'],PROP_CANDIDATE if prop else 'bloodshot-render-candidate');fullpin(L['request_pin'],'renderrequest')
        # Source-local plan scope independently replayed, not a local alias
        # or a different clip that happens to have equal duration/pixels.
        P=L['runtime']['scope']['plan'] if chapter else OP.scope(L['runtime'],p['runtime'],source,reading,metric['source_event'])
        workpin=metric['source_work'] if chapter else mp
        need(P==L['plan']==a['plan'] and p['plan']['sha256']==W.sha(W.canon(P)) and L['runtime']['scope']['work']==workpin,'foreign approved runtime plan or metric source')
        if chapter:
            need(p['runtime']['sha256']==W.sha(W.canon(L['runtime'])+b'\n') and L['runtime']['format']==CRT.rules(CRT.PLAN) and L['runtime']['scope']['origin']=='canonical-chapter-panels' and L['runtime']['scope']['source_panels']==ms['source_panels'],'foreign canonical chapter runtime panel scope')
        b=L['binding'];need(b['format']==(CAB.RULES if chapter else AB.RULES) and b['scene']==sid and b['plan']==p['plan'] and b['runtime_plan']==p['runtime'] and b['source_event']==metric['source_event'] and b['work']==workpin and b['global_frames']==a['global_frames'] and b['native_range']==([0,n] if chapter else [lo,hi]) and b['source_units']==j['source_units'] and b['source_events']==j['source_events'] and b['production_release'] is False,'foreign current source actor binding/local scene')
        if chapter:need(b['origin']=='canonical-chapter-panels' and b['series']==metric['series'] and b['chapter']==metric['chapter'] and b['chapter_record']==metric['chapter_record'] and b['source_panels']==ms['source_panels'],'foreign chapter approved local actor identity')
        motion=L['motion'];cam=L['camera'];shots=L['shots'];noi=L['intent'];rend=L['rendered'];candidate=L['candidate'];Q=L['request'];C=MotionClock.from_motion(motion)
        need(motion['format']=='motion-3' and C.hz==240 and C.terminal_i==n and cam['format']=='camera-1' and cam['samples_n']==C.samples_n and cam['hz']==[240,1],'foreign local movement/camera clock')
        expected_shots=[dict(id=x['local_shot'],i=[x['window']['native_range'][0]-lo,x['window']['native_range'][1]-lo]) for x in A['global_shots'] if x['scene']==sid]
        marker=shots.get('local_audio_scope',{});need(marker.get('scene')==sid and marker.get('source_event')==metric['source_event'] and marker.get('local_samples')==[0,n*200] and marker.get('global_samples')==[lo*200,hi*200] and marker.get('global_narration') in ('spoken','wordless') and marker.get('local_voice_authorized') is False and shots['narration']==shots['dialogue']==[],'foreign local visual source/narrator partition')
        need(shots['format']=='shots-1' and shots['shots']==expected_shots and set(cam['samples'])=={x['id'] for x in expected_shots},'foreign shot/camera partition')
        if chapter:
            need(marker['global_narration']==('spoken' if 'narration_timing' in metric else 'wordless'),'chapter visual local source clock differs from reviewed original narrator/wordless scope')
        need(noi['format']==NOI.RULES and noi['authority']=='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT' and noi['production_release'] is False and noi['roles']['plan']==p['plan'] and noi['roles']['motion']==p['motion'],'foreign local native obligation source')
        need((prop or rend['format']=='rendered-2') and set(rend['visuals' if prop else 'rates'])==set(candidate['rates'])==set(noi['rates'])==set(Q['rates'])==set(L['clips'])=={str(r) for r in RATES},'complete distinct independently observed local all-rate visual clips required')
        need(Q['inputs']['movement']['id']==p['motion']['id'] and Q['inputs']['camera']['id']==p['camera']['id'] and Q['inputs']['layerplan']['id']==noi['roles']['picture']['id'],'foreign exact local render request/camera/obligations')
        if not prop:need(candidate['format']==RPO.FORMAT and candidate['authority']==RPO.CA and (candidate['request']['request_id'],candidate['request']['request_sha256'],candidate['request']['request_fp'])==(L['request_pin']['id'],L['request_pin']['sha256'],L['request_pin']['fp']) and candidate['size']==Q['size']==[cam['width'],cam['height']],'foreign actual ordinary Bloodshot candidate request/canvas')
        size=Q['size'];need(len(size)==2 and all(type(x) is int and x>0 for x in size),'invalid local canvas')
        if canvas is None:canvas=size
        need(canvas==size,'whole-source visual assembly cannot resize or add bars')
        ids=[v['id'] for v in p.values()]+[L['candidate_pin']['id'],L['request_pin']['id']]
        if prop:proofs=_prop_scope(L,ids)
        rate_rows={};native_pixels={}
        for rate in RATES:
            r=str(rate);clip=L['clips'][r];need(set(clip)=={'pin','path'},'wrong exact local clip metadata');cp=fullpin(clip['pin'],PROP_VIDEO if prop else 'video');ids.append(cp['id'])
            st=C.export_step(rate);start,stop=j['window']['exports'][r];ticks=list(C.full_export(rate));need(lo%st==hi%st==0 and start==lo//st and stop==hi//st and stop-start==len(ticks),'scene boundary off exact delivery-rate grid')
            count=len(ticks);need(noi['rates'][r]==dict(fps=rate,frames=count,clock_sha256=PC.digest(ticks)),'independent local native obligation export disagrees')
            if prop:
                sz,rows=PV.roster(candidate,motion,shots,Q,rate);frames=proofs[r]
                need(sz==canvas and len(frames)==count and Path(clip['path']).name==f'prop-visual-{r}.mov','foreign prop clip declaration or frame count')
            else:
                sz,rows=VV.roster(candidate,motion,shots,Q,rate);obs=rend['rates'][r];frames=obs['frames'];need(sz==canvas and obs['video']==dict(path=clip['path'],sha256=cp['sha256']) and len(frames)==count,'foreign observed render clip reference or frame count')
            hashes=[];first_last=[]
            for z,f in zip(rows,frames):
                i=z['i'];pix=z['decoded_bgr_sha256'];n0=z['n'];shot=z['shot']
                if prop:
                    image=dict(path=(Path(L['prop_evidence']['folder'])/z['path']).as_posix(),sha256=z['image_sha256'],width=canvas[0],height=canvas[1])
                    need(PC.same(f['clock'],dict(fps=[rate,1],frame=n0,i=i,shot=shot)) and PC.same(f['image'],image) and f['pixels_sha256']==pix,'foreign independent prop frame clock, image or pixels')
                else:need(f['format']=='parts-2' and f['fps']==[rate,1] and f['frame']==n0 and f['i']==i and f['shot']==shot and f['image']['sha256']==z['image_sha256'] and [f['image']['width'],f['image']['height']]==canvas and f['observed']['source']=='observer' and f['observed']['receipt']['picture']==z['image_sha256'] and f['observed']['receipt']['pixels']==pix,'foreign actual independently observed local frame identity')
                need(i not in native_pixels or native_pixels[i]==pix,'same physical source tick differs across delivery rates')
                native_pixels[i]=pix;hashes.append(pix);rate_digests[r].append([sid,start+n0,lo+i,shot,pix])
                if n0 in (0,count-1):first_last.append(dict(local_frame=n0,global_frame=start+n0,global_native_i=lo+i,shot=shot,picture_sha256=z['image_sha256'],pixels_sha256=pix))
            rate_rows[r]=dict(clip=cp,source_frames=[0,count],destination_frames=[start,stop],native_step=st,source_native_range=[0,n],global_native_range=[lo,hi],frame_count=count,ordered_bgr_sha256=hashes,frame_roster_sha256=hashrows(hashes),boundary_frames=first_last)
        need(len(ids)==len(set(ids)) and not used&set(ids),'duplicate or same-byte cross-scene artifact identity substitution');used.update(ids)
        out.append(dict(**({'source_panels':ms['source_panels'],'source_panel_roles':ms['source_panel_roles'],'source_occurrences':ms['source_occurrences'],'source_shots':ms['source_shots'],'source_action_map':ms['source_action_map']} if chapter else {}),scene=sid,location=j['location'],source_units=j['source_units'],source_events=j['source_events'],global_frames=a['global_frames'],global_native_range=[lo,hi],global_samples=[lo*200,hi*200],roles=p,candidate=L['candidate_pin'],request=L['request_pin'],rates=rate_rows))
        if prop:out[-1]['source_shots']=expected_shots
    need(end==native_end,'whole-source scene coverage incomplete')
    rates={}
    for r in RATES:
        k=str(r);rr=rate_digests[k];need(len(rr)==clock['exports'][k] and all(x[1]==i and x[2]==i*240//r for i,x in enumerate(rr)),'missing/duplicated/reordered global native export frame')
        rates[k]=dict(fps=[r,1],frames=len(rr),native_step=240//r,ordered_frame_roster_sha256=hashrows(rr),duration=[Fraction(len(rr),r).numerator,Fraction(len(rr),r).denominator])
    by={x['scene']:x for x in out};reviews=[]
    for c in join['cuts']:
        l,r=by[c['from_scene']],by[c['to_scene']];need(l['global_native_range'][1]==r['global_native_range'][0]==c['native_tick'],'foreign editorial source cut')
        reviews.append(dict(id='cut:'+c['id'],kind='source-cut',source=c,per_rate={str(r0):[l['rates'][str(r0)]['boundary_frames'][-1],r['rates'][str(r0)]['boundary_frames'][0]] for r0 in RATES},actual_cross_cut_reviewed=False,required='INDEPENDENT_VISUAL_BOUNDARY_REVIEW_WITH_EXACT_SOURCE_STATE_NO_INFERRED_TRANSIT'))
    for c in join['recurrences']:
        l,r=by[c['from_scene']],by[c['to_scene']];reviews.append(dict(id='return:'+c['entity']+':'+c['from_scene']+':'+c['to_scene'],kind='source-recurrence',source=c,per_rate={str(r0):[l['rates'][str(r0)]['boundary_frames'][-1],r['rates'][str(r0)]['boundary_frames'][0]] for r0 in RATES},actual_cross_cut_reviewed=False,required='INDEPENDENT_RETURN_IDENTITY_COSTUME_PROP_STATE_AND_GAP_REVIEW'))
    return dict(**({'origin':'canonical-chapter-panels','normalized':metric['normalized'],'chapter_record':metric['chapter_record'],'metric_work':metric['source_work'],'chapter_scope_sha256':metric['scope_sha256'],'canonical_panels':metric['canonical_panels'],'credit_only_panels':metric['credit_only_panels'],**({k:metric[k] for k in ('narration_timing','narration_clock_binding','original_narrator_clock_verified')} if 'narration_timing' in metric else {})} if chapter else {}),format=RULES,authority='EXACT_CURRENT_LOCAL_VISUAL_SOURCE_ASSEMBLY_ADMISSION_ONLY',source_work=mp,source=sourcepin,reading=readingpin,source_event=metric['source_event'],join_sha256=join['join_sha256'],assembly_sha256=A['assembly_sha256'],clock=clock,canvas=canvas,global_native_range=[0,native_end],global_samples=[0,native_end*200],scenes=out,rates=rates,cut_review=reviews,assembly_method='EXACT_LOSSLESS_ORDERED_FRAMES_NO_RESIZE_FADE_DROP_DUPLICATE_OR_RETIME',actual_video_written=False,whole_video_decoded=False,whole_visual_reviewed=False,audio_verified=False,production_release=False)

def chapter_semantic_roster(visual,rate):
    """Exact source panel, shot and source event review duties for chapter
    origin, addressing actual global delivery-grid frames. No source panel
    access, no authored timing changes and no physical/visual approval."""
    need(visual.get('origin')=='canonical-chapter-panels' and visual['format']==RULES and type(rate) is int and rate in RATES,'wrong exact canonical chapter visual review source')
    rows=[];panels=[];events=[];total=visual['rates'][str(rate)]['frames'];need(total>0,'empty canonical chapter visual roster')
    def add(id0,kind,frames,src):
        lo,hi=frames;need(type(lo) is type(hi) is int and 0<=lo<hi<=total,'foreign exact chapter source review frame interval')
        rows.append(dict(id=id0,kind=kind,frames=frames,source=src))
    for x in visual['scenes']:
        ss=x['source_shots'];evmap=x['source_action_map'];sid=x['scene'];a,b=x['rates'][str(rate)]['destination_frames']
        for sh in ss:
            lo,hi=sh['new_global_frames'];need(lo*rate%24==hi*rate%24==0,'chapter shot not on exact delivery-grid boundary');f=[lo*rate//24,hi*rate//24];need(a<=f[0]<f[1]<=b and all(p in x['source_panels'] for p in sh['panels']),'foreign chapter panel/source shot review scope')
            add('chapter-shot/'+sid+'/'+sh['local_shot'],'chapter-shot-source-panel',[*f],dict(scene=sid,shot=sh,source_panel_roles=x['source_panel_roles'],source_occurrences=x['source_occurrences'],chapter_record=visual['chapter_record']))
        for panel in x['source_panels']:
            need(panel not in panels,'duplicate canonical panel in final review');panels.append(panel)
            rr=[q for q in ss if panel in q['panels']];need(rr,'canonical story panel omitted from all mapped source shots')
            fs=[[q['new_global_frames'][0]*rate//24,q['new_global_frames'][1]*rate//24] for q in rr]
            # Panel may carry across shots. Each exact owed shot reviewed;
            # separate intervals never claim unobserved intervening animation.
            for j,(f,sh) in enumerate(zip(fs,rr)):add('chapter-panel/'+panel+'/'+str(j),'chapter-canonical-panel',f,dict(panel=panel,scene=sid,shot=sh,chapter_record=visual['chapter_record'],source_panel_roles=x['source_panel_roles']))
        for e in evmap:
            k=e['event'];need(k in x['source_events'] and k not in events,'foreign/duplicate canonical chapter source event');events.append(k);lo,hi=e['local_timing']['f'];lo+=x['global_frames'][0];hi+=x['global_frames'][0]
            need(lo*rate%24==hi*rate%24==0,'source event omits exact delivery-grid timing')
            add('chapter-event/'+k,'chapter-source-event',[lo*rate//24,hi*rate//24],dict(scene=sid,event=e,source_units=x['source_units'],source_panels=x['source_panels'],source_occurrences=x['source_occurrences']))
    need(panels==visual['canonical_panels'] and not set(panels)&set(visual['credit_only_panels']) and Counter(events)==Counter(e for q in visual['scenes'] for e in q['source_events']) and len({r['id'] for r in rows})==len(rows),'incomplete canonical chapter source panel/event review duties')
    return rows


def verify_chapter_frames(admission, rate):
    """Replay the admission's ordered chapter frame digest from source shots.

    A scene's pixel list and its local hash can change together. The original
    global roster also binds scene, delivery ordinal, native tick and shot.
    Identical pixels at distinct approved addresses are legitimate holds.
    """
    need(admission.get('origin') == 'canonical-chapter-panels' and type(rate) is int
         and rate in RATES, 'expected a canonical chapter delivery rate')
    key = str(rate)
    total = admission['rates'][key]['frames']
    need(type(total) is int and 0 < total <= VV.MAX_FRAMES, 'invalid chapter frame count')
    rows = []
    seen = set()
    for scene in admission['scenes']:
        sid = scene['scene']
        frame = scene['rates'][key]
        start, end = frame['destination_frames']
        hashes = frame['ordered_bgr_sha256']
        need(sid not in seen and type(start) is type(end) is int and
             start == len(rows) < end <= total and len(hashes) == end - start,
             'missing, reordered or repeated chapter scene')
        seen.add(sid)
        for shot in scene['source_shots']:
            lo, hi = shot['new_global_frames']
            need(type(lo) is type(hi) is int and lo * rate == 24 * len(rows) and
                 hi > lo and hi * rate % 24 == 0 and hi * rate // 24 <= end,
                 'missing, reordered or off-grid chapter shot')
            for ordinal in range(len(rows), hi * rate // 24):
                rows.append([sid, ordinal, ordinal * (240 // rate),
                             shot['local_shot'], hashes[ordinal - start]])
        need(len(rows) == end, 'chapter shot roster does not cover its full scene')
    need(len(rows) == total and hashrows(rows) == admission['rates'][key]['ordered_frame_roster_sha256'],
         'chapter frame order, source address or pixel digest changed')


def verify_prop_frames(admission,rate):
    """Reconstruct every typed source address from the admitted local shot spans."""
    need(admission['format']==RULES and admission.get('visual_profile')=='ordinary-prop' and
         'origin' not in admission and type(rate) is int and rate in RATES,'wrong typed prop visual source')
    fullpin(admission['source_work'],M.KIND)
    key=str(rate);step=240//rate;delivery=admission['rates'][key];total=delivery['frames']
    need(type(total) is int and 0<total<=VV.MAX_FRAMES and delivery['fps']==[rate,1] and
         delivery['native_step']==step and total==admission['clock']['exports'][key] and
         admission['global_native_range']==[0,total*step],'wrong global prop delivery clock')
    rows=[];seen=set();used=set()
    for scene in admission['scenes']:
        sid=scene['scene'];frame=scene['rates'][key];start,end=frame['destination_frames']
        hashes=frame['ordered_bgr_sha256'];count=len(hashes)
        pins0=[fullpin(scene['roles']['rendered'],PROP_RENDERED),fullpin(scene['candidate'],PROP_CANDIDATE),
               fullpin(frame['clip'],PROP_VIDEO)]
        ids={p['id'] for p in pins0}
        need(sid not in seen and len(ids)==3 and not used&ids and type(start) is type(end) is int and
             start==len(rows)<end<=total and count==end-start==frame['frame_count'] and
             frame['source_frames']==[0,count] and frame['source_native_range']==[0,count*step] and
             frame['global_native_range']==scene['global_native_range']==[start*step,end*step] and
             frame['native_step']==step and all(W.ishex(p) for p in hashes) and
             frame['frame_roster_sha256']==hashrows(hashes),'missing, aliased or foreign typed prop scene')
        used.update(ids);seen.add(sid)
        for shot in scene['source_shots']:
            lo,hi=shot['i']
            need(type(lo) is type(hi) is int and (len(rows)-start)*step==lo<hi<=count*step and hi%step==0,
                 'non-contiguous or off-grid typed prop shot')
            for i in range(lo,hi,step):
                rows.append([sid,len(rows),start*step+i,shot['id'],hashes[i//step]])
        need(len(rows)==end,'incomplete typed prop shot sequence')
    need(len(rows)==total and hashrows(rows)==delivery['ordered_frame_roster_sha256'],
         'global typed prop frame address or pixel digest changed')

def verify_decoded_rows(intent,rate,rows):
    """Future isolated global decoder must supply its actual framehash list.
    This pure kernel validates every source-derived BGR digest and timestamp.
    It is not a codec invocation, evidence enrollment, or final visual gate."""
    need(intent['format']==RULES and intent['actual_video_written'] is False and rate in RATES,'wrong exact visual assembly source intent/rate')
    if intent.get('origin')=='canonical-chapter-panels':verify_chapter_frames(intent,rate)
    if intent.get('visual_profile')=='ordinary-prop':verify_prop_frames(intent,rate)
    k=str(rate);expect=[pix for s in intent['scenes'] for pix in s['rates'][k]['ordered_bgr_sha256']]
    need(len(rows)==len(expect)==intent['rates'][k]['frames'],'global decoded frame count differs')
    w,h=intent['canvas']
    for n,(row,pix) in enumerate(zip(rows,expect)):
        pts,duration,bytes_n,sha=row
        need(pts==Fraction(n,rate) and duration==Fraction(1,rate) and type(bytes_n) is int and bytes_n==w*h*3 and sha==pix,'global decoded BGR/PTS differs at '+str(n))
    return hashrows(expect)

def _prop_witness(m,rec,i,key,version,*rules):
    from render import ordinary_prop_scene_bridge as SB
    rows=SB.live_gate(m,rec,i,key,version,rules)
    hold(not m.findings(i,key,rule_version=version) and all(x['evidence']['kind']=='measured' for x in rows),
         'current independent measured '+key+' witness missing')

def _prop_evidence(m,c,rec,L):
    """Check actual, separately guarded current observations without decoding private media."""
    from render import ordinary_prop_scene_bridge as SB,ordinary_prop_actor_semantics as AS,ordinary_prop_visual_story_review as VS
    from assets import historical_character_archive as HA
    d=L['rendered'];rei=L['pins']['rendered']['id'];a=rec[rei][1]
    direct=[i for i in PC.selected(a) if rec[i][1]['kind']!='code']
    guards=[i for i in PC.guarded(a) if rec[i][1]['kind']!='code']
    by=SB.groups(rec,direct,PROP_RENDERED)
    seq=SB.sequence_guard(m,a);review=VS.guard_id(m,a)
    need(len(guards)==2 and set(guards)=={seq,review} and d['actor_sequence']==pins(rec,seq) and
         d['story_review']==pins(rec,review) and d['source_grant_sha256']==PC.digest(m.d['source']),
         'foreign actor, visual review or source grant')
    inputs={k:pins(rec,by[k][0]) for k in SB.COMMON}
    need(PC.same(d['inputs'],inputs) and Counter(by[SB.FRAME])==Counter(x['id'] for x in d['frame_proofs']),
         'receipt differs from current selected sources or frames')
    _prop_witness(m,rec,rei,'scene-rendered',SB.RULES,'OPS-03')
    _prop_witness(m,rec,seq,'actor-sequence-semantics',AS.RULES,'OPAS-02')
    _prop_witness(m,rec,review,'visual-story-review',VS.RULES,'OVS-02')
    ci=inputs[PROP_CANDIDATE]['id'];oi=inputs[SB.OPA.ALL]['id'];li=inputs[SB.LED.KIND]['id']
    for k in ('renderrequest',SB.LED.KIND,SB.PR.KIND):exact_parents(rec,ci,k,[inputs[k]['id']])
    exact_parents(rec,oi,PROP_CANDIDATE,[ci]);exact_parents(rec,oi,SB.PR.KIND,[inputs[SB.PR.KIND]['id']])
    fi=only(rec,oi,SB.OPA.NF.KIND)
    HA.require_read_scope(m,c.project,oi,SB.OPA.WORKER,SB.OPA.ALL)
    HA.require_read_scope(m,c.project,li,SB.LED.WORKER,SB.LED.MODE)
    HA.require_read_scope(m,c.project,fi,SB.OPA.NF.WORKER,SB.OPA.NF.MODE)
    _prop_witness(m,rec,ci,'prop-candidate',SB.RT.RULES,'OPRT-02')
    _prop_witness(m,rec,oi,'prop-amodal',SB.OPA.RULES,'OPA-04','OPL-02')
    _prop_witness(m,rec,li,'prop-layer-ledger',SB.LED.RULES,'OPL-01')
    _prop_witness(m,rec,fi,'contact-force',SB.OPA.NF.RULES,'NPCF-01','NPCF-02')
    complete=read(rec,oi)
    need(complete['force_proof']==pins(rec,fi),'foreign current force evidence')
    hold(SB.RT.LIVE.get((str(Path(m.path).resolve()),L['candidate_pin']['sha256']))==PC.digest(L['candidate']),
         'current independent isolated execution witness missing')
    AS.declared_for(c,m,seq,AS.SEQUENCE)
    actor=read(rec,seq);coverage=actor['coverage']
    need(actor['format']==AS.RULES and actor['kind']==AS.SEQUENCE and actor['production_release'] is False and
         coverage['authority']=='EXACT_CURRENT_ACTOR_BODY_FACE_HAND_AND_SOURCE_MOUTH_SEQUENCE_SCOPE_ONLY_NO_WHOLE_FILM_RELEASE' and
         len(coverage['frames'])==coverage['required']==len(d['frame_proofs']) and
         Counter(selected(rec,seq,AS.FRAME))==Counter(p['id'] for p in coverage['frames']),
         'incomplete actual independent actor coverage')
    for k in (PROP_CANDIDATE,SB.OPA.ALL,'motion','camera','picture-plan','plan-2'):
        ref=L['pins']['plan'] if k=='plan-2' else inputs[k]
        exact_parents(rec,seq,k,[ref['id']]);need(actor['inputs'][k]==ref,'foreign actor sequence '+k)
    entries=[]
    for p,ap in zip(d['frame_proofs'],coverage['frames']):
        i=p['id'];j=ap['id']
        need(p==pins(rec,i) and ap==pins(rec,j),'stale actual scene or actor evidence')
        AS.declared_for(c,m,j,AS.FRAME)
        _prop_witness(m,rec,j,'actor-frame-semantics',AS.RULES,'OPAS-01')
        exact_parents(rec,j,SB.FRAME,[i])
        ai=only(rec,i,SB.ACQ)
        for u,k,gate,rule in [(i,SB.FRAME,'scene-frame','OPS-02'),(ai,SB.ACQ,'scene-acquisition','OPS-01')]:
            HA.require_read_scope(m,c.project,u,SB.WORKER,k)
            _prop_witness(m,rec,u,gate,SB.RULES,rule)
            for role,ref in inputs.items():exact_parents(rec,u,role,[ref['id']])
        f=read(rec,i);acq=read(rec,ai);af=read(rec,j)
        clock=dict(rate=str(f['clock']['fps'][0]),n=f['clock']['frame'],i=f['clock']['i'],shot=f['clock']['shot'])
        need(SB.clock(SB.output_decl(c,i,SB.FRAME))==SB.clock(SB.output_decl(c,ai,SB.ACQ))==clock and
             af['inputs'][SB.FRAME]==p and f['acquisition']==pins(rec,ai) and
             all(PC.same(acq[k],f[k]) for k in ('image','clock','canvas','candidate','prop_complete','pixels_sha256','bound_to')) and
             acq['kind']==SB.ACQ and acq['format']==SB.RULES and acq['production_release'] is False and not acq['unknown'] and not acq['faults'],
             'stale or unresolved independent acquisition or actor frame')
        obs=acq['observed']
        hold(SB.NRA.digest(obs) in SB.NRA.LIVE,'current independent observer missing')
        ok,reason=SB.SW.current_trust(obs,dict(picture_sha256=f['image']['sha256'],pixels_sha256=f['pixels_sha256']),
                                     f['clock'],f['bound_to'],acq['owed'])
        hold(ok,reason);entries.append((p,f))
    VS.declared_for(c,m,review,VS.REVIEW)
    job=only(rec,review,VS.JOB);VS.declared_for(c,m,job,VS.JOB)
    source=dict(actor_sequence=pins(rec,seq),visuals={r:v['pin'] for r,v in L['clips'].items()},
                frames=d['frame_proofs'],production_release=False)
    with MA.stage_scope(m,c.project,PROP_RENDERED,SB.output_decl(c,rei,PROP_RENDERED)):
        need(VS.require_guard(c,m,rec,direct,guards,source)==d['story_review'] and
             PC.same(VS.reviewed(m,job,read(rec,job)),read(rec,review)['coverage']),
             'independently signed visual review differs from current source and frames')
    MA.active(MODE)
    return dict(frames=entries,complete=complete,folder=rec[ci][0].parent.relative_to(m.root).as_posix())

def derive(m,c,rec,s,g):
    MA.active(MODE)
    ids=[i for i in s if rec[i][1]['kind']!='code']
    profile=c.project.get('render_mode',LEGACY_PROFILE);prop=profile=='ordinary-prop'
    need(profile in ('bloodshot','ordinary-prop') and roles((rec[i][1]['kind'] for i in ids),profile) and not any(rec[i][1]['kind']!='code' for i in g) and all(a.get('draft') is False for _,a in rec.values()) and m.source_ok(),'exact current non-draft ordinary whole-source visual role roster required')
    PC.approved(c,m,ids)
    if prop:
        from film import ordinary_prop_visual_video as PV
        from render import ordinary_prop_scene_bridge as SB
        from assets import historical_character_archive as HA
    rendered,video,candidate=(PROP_RENDERED,PROP_VIDEO,PROP_CANDIDATE) if prop else ('rendered','video','bloodshot-render-candidate')
    by={k:[i for i in ids if rec[i][1]['kind']==k] for k in (*LOCAL[:-1],rendered,M.KIND,CG.KIND,video)}
    chapter=bool(by[CG.KIND]);mi=(by[CG.KIND] if chapter else by[M.KIND])[0];metric=read(rec,mi);mp=pins(rec,mi);si,ri=(metric[k]['id'] for k in ('source','reading'))
    need(metric['source_event']==m.d['source']['event'] and metric['source']==pins(rec,si) and metric['reading']==pins(rec,ri),'foreign current source grant/pins')
    if chapter:
        from gateset import Ctx
        go=CG.declaration(mi);CG.producer(c,mi,CG.WORKER,CG.MODE,go)
        with MA.stage_scope(m,c.project,CG.MODE,go):hold([x['verdict'] for x in CG.gate(Ctx(c.root,c.project,rec[mi][0],m=m,id=mi))]==['PASS'],'exact current independently replayed canonical chapter source/panels scope missing')
        MA.active(MODE);hold(metric['current_source_scope_verified'] is metric['source_panel_coverage_verified'] is True and ('narration_timing' not in metric or metric['original_narrator_clock_verified'] is True),'unverified canonical chapter source coverage or independently reviewed narrator clock')
        for k in ('source','normalized','reading','chapter_record','source_work'):
            q=metric[k];need(q==pins(rec,q['id']) and q['id'] in m._upstream(mi),'foreign or guard-only exact canonical chapter source role '+k)
        chapter_inputs(metric,mp);expected_scenes=[x['scene'] for x in metric['scenes']];source=reading=None
    else:
        exact_parents(rec,mi,'story-source',[si]);exact_parents(rec,mi,'story-reading',[ri]);source,reading=read(rec,si),read(rec,ri);A=SA.compile(source,reading);expected_scenes=[x['id'] for x in A['scenes']]
    need(set(c.project.get('fps',[]))==set(RATES),'whole-source visual assembly requires exact 24/48/60 production delivery rates')
    if prop:need(c.project['fps']==list(RATES),'exact ordered typed prop delivery rates required')
    docs={};all_used={mi}
    def wants(k,owner,kind):
        q=[i for i in by[k] if owner in selected(rec,i,kind)]
        need(len(q)==1,'missing/ambiguous exact current local '+k+' for '+owner)
        return q[0]
    for pi in by['plan-2']:
        rt=only(rec,pi,CRT.PLAN if chapter else RT.PLAN);runtime=read(rec,rt);sid=runtime['scope']['scene'];need(sid not in docs and runtime['scope']['work']==(metric['source_work'] if chapter else mp),'foreign/duplicate local runtime scene')
        if chapter:
            need(pi in m._upstream(mi) and rt in m._upstream(mi) and any(x['scene']==sid and x['plan']==pins(rec,pi) and x['runtime']==pins(rec,rt) for x in metric['scenes']),'foreign exact chapter selected ordinary local plan/runtimes')
        hold(DA.approved_live(m,pi,'plan'),'current independent local plan witness missing')
        p=read(rec,pi);mid=wants('motion',pi,'plan-2');M0=read(rec,mid);ci=wants('camera',mid,'motion');cam=read(rec,ci);sh=wants('shot-plan',mid,'motion');shots=read(rec,sh);oi=wants(NOI.KIND,mid,'motion');noi=read(rec,oi);rei=wants(rendered,mid,'motion')
        if prop:HA.require_read_scope(m,c.project,rei,SB.WORKER,PROP_RENDERED)
        rend=read(rec,rei)
        exact_parents(rec,ci,'plan-2',[pi]);exact_parents(rec,sh,'plan-2',[pi]);exact_parents(rec,oi,'plan-2',[pi]);exact_parents(rec,rei,'camera',[ci])
        B0=CAB if chapter else AB;bi=only(rec,mid,B0.KIND);b=read(rec,bi);exact_parents(rec,ci,B0.KIND,[bi]);B0.consumer_scope(c,m,rec,mid,M0)
        exact_parents(rec,rei,'picture-plan',[noi['roles']['picture']['id']]);cai=only(rec,rei,candidate)
        if prop:HA.require_read_scope(m,c.project,cai,SB.RT.WORKER,PROP_CANDIDATE)
        cand=read(rec,cai);qi=only(rec,cai,'renderrequest');Q=read(rec,qi)
        exact_parents(rec,qi,'motion',[mid]);exact_parents(rec,qi,'camera',[ci]);exact_parents(rec,qi,'picture-plan',[noi['roles']['picture']['id']])
        # No digest-only or renderer self-certification: complete current
        # signed machine gate (includes independent RND body/scene evidence)
        # and all actual decoded local visual clip witnesses are mandatory.
        hold(DA.approved_live(m,rei,'scene-rendered' if prop else 'rendered'),'current independent locally observed complete rendered gate missing')
        clips={};vids=selected(rec,rei,video);need(len(vids)==3 and len(set(vids))==3 and set(vids)<=set(by[video]),'foreign/incomplete direct observed local visual roster')
        for vi in vids:
            hold(DA.approved_live(m,vi,'delivered'),'current independent decoded local visual video witness missing')
            if prop:
                o=PV.declaration(HA.require_read_scope(m,c.project,vi,PV.WORKER,PROP_VIDEO))
                _prop_witness(m,rec,vi,'delivered',PV.RULES,'PVV-01')
                exact_parents(rec,vi,SB.OPA.ALL,[only(rec,rei,SB.OPA.ALL)])
                need(len([i for i in PC.selected(rec[vi][1]) if rec[i][1]['kind']!='code'])==4,'foreign visual-only clip inputs')
                command=['{py}',PV.WORKER,PV.MODE]
            else:
                o=VV.declaration(RO.declared_output(c.project,vi,'video'));command=['{py}','film/visual_video.py',VV.MODE]
            r=str(o['fps']);need(r not in clips,'duplicate local visual rate')
            hs=[st for st in c.project['stages'] if st.get('makes')==[o] and st.get('run')==command and not st.get('diagnostic')]
            need(len(hs)==1,'actual typed ordinary visual-only producer required')
            exact_parents(rec,vi,'motion',[mid]);exact_parents(rec,vi,'shot-plan',[sh]);exact_parents(rec,vi,candidate,[cai]);clips[r]=dict(pin=pins(rec,vi),path=rec[vi][0].relative_to(m.root).as_posix())
        used={pi,mid,ci,sh,oi,rei,*vids};need(len(used)==9 and not used&all_used,'duplicate/foreign same-source local visual role');all_used|=used
        docs[sid]=dict(scene=sid,pins={k:pins(rec,i) for k,i in dict(runtime=rt,plan=pi,motion=mid,camera=ci,shots=sh,intent=oi,rendered=rei,binding=bi).items()},runtime=runtime,plan=p,motion=M0,camera=cam,shots=shots,intent=noi,rendered=rend,candidate=cand,request=Q,clips=clips,candidate_pin=pins(rec,cai),request_pin=pins(rec,qi),binding=b)
        if prop:docs[sid]['prop_evidence']=_prop_evidence(m,c,rec,docs[sid])
    need(all_used==set(ids) and set(docs)==set(expected_scenes),'whole-source visual scene coverage incomplete; no singleton or scene mixing fallback')
    local=[docs[x] for x in expected_scenes]
    return chapter_scope(metric,mp,local) if chapter else scope(source,reading,pins(rec,si),pins(rec,ri),metric,mp,local,profile=profile)

def declared_scope(project,o,s,g,rec):
    need(o==declaration(o['id']),'wrong exact whole-source visual admission declaration')
    ids=[i for i in s if rec[i][1]['kind']!='code'];hs=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(len(hs)==1 and not hs[0].get('diagnostic') and set(hs[0].get('inputs',[]))==set(ids) and not hs[0].get('guard_inputs') and not any(rec[i][1]['kind']!='code' for i in g) and roles((rec[i][1]['kind'] for i in ids),project.get('render_mode')),'exact non-draft whole-source visual admission scope required')
    return hs[0]
def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'exact separate signed whole-source private visual source read required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec);d=derive(live,c,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.d==live.d and n.source_ok(),'whole-source visual input changed during publication')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'whole-source visual admission bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as R
    return R.build(MODE,False,declared,b,rec,s,g)
def gate(c):
    from assets import historical_character_archive as HA
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):
        return [dict(rule='TSGVA-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact whole-source local independent visual input identities/all-rate frame assembly only, actual global playback and continuity still owed',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current original source and independent local visual/decoded evidence; no assembled media',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(a['kind']==KIND and a['draft'] is False,'wrong whole-source visual admission kind or draft');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign whole-source visual admission path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'stale current source/visual assembly input')
        return row('PASS','all canonical source scene/rate current independent local visual input scope; global decoding, continuity and audio review still owed')
    except (PC.Hold,MA.Refused,HA.Hold) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='TSGVA-01',family='source-global-visual-admission',department='final',purpose='exact complete source-local independently reviewed visuals, original global source native clock and future continuity review obligations',applies_to=['studio'],inputs=[M.KIND,*LOCAL,'video',PROP_RENDERED,PROP_VIDEO],unit='artifact',tolerance='exact all-scene and all-rate ordered native frame/pixel identity; no resize, retiming or actual global decode claim',tolerance_source='current original independently approved source and local visual gate witnesses',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='no actual authorized independently observed local visual or global decoded film enrolled',faults=['typed_prop_visual_admission:test_current_all_rate_receipts','typed_prop_visual_admission:test_no_alias','scene_global_visual_admission:test_two_source_global_visual_scope','chapter_global_visual_admission:test_two_origin_distinct_chapter_numeric_visual_scopes','scene_global_visual_admission:test_no_private_scope'])]
