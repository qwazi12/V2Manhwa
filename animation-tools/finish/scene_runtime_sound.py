"""Source-local runtime sound work: documentary/native clock only, no media."""
from pathlib import Path
from manifest import Manifest
from motion import scene_runtime as RT,worker as W
from narration import scene_local_timing as L
from plan import story_scene_assembly as SA,story_scene_jobs as J,story_scene_join as JOIN
from finish import sound_editorial as E,production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA,role_output as RO
from world import precipitation_coordinator as TREE
from gates import voice
WORKER='finish/scene_runtime_sound.py';KIND=MODE='typed-scene-runtime-sound-work';RULES=KIND+'-1'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid runtime sound work id')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    return list(kinds) in ([RT.PLAN,RT.STAGE,'audio-intent'],[RT.PLAN,RT.STAGE,'audio-intent',L.KIND])

def scope(source,reading,plan,pp,stage,sp,metric,mp,intent,timing=None):
    """Pure numerical source scope; registered wrapper verifies authority."""
    need(stage==RT.numeric_stage(plan,pp,metric,mp),'exact current runtime stage replay required')
    r=plan['scope'];sid=r['scene'];A=SA.compile(source,reading);jobs=J.compile(source,reading,A);join=JOIN.compile(source,reading,A,jobs)
    s=next(x for x in A['scenes'] if x['id']==sid);j=next(x for x in jobs['scenes'] if x['scene']==sid)
    P=s['plan'];st=stage['stage'];a,b=j['window']['native_range']
    need(r['plan']==P and r['source_projection_sha256']==s['scene_sha256'] and r['source_units']==j['source_units'] and r['source_events']==j['source_events'] and r['location']==j['location'] and r['local_native_range']==[a,b] and r['global_frames']==s['global_frames'],'foreign runtime/source scene scope')
    need(st['samples_n']==b-a+1 and st['source']['plan_sha256']==P['plan_sha256'],'wrong runtime sound native clock')
    need(intent.get('format')=='audio-intent-1' and intent.get('narration') in ('wordless','spoken') and intent.get('effects') is True and isinstance(intent.get('reason'),str) and intent['reason'].strip(),'explicit global sound intent required')
    need('mix_requirements' not in intent,'unprojected global mix requirements')
    need((intent['narration']=='spoken')==(timing is not None),'spoken original narrator handoff required; no wordless override')
    shots=[]
    for x,y,z in zip(P['shots'],st['shots'],[x for x in join['narration']['shots'] if x['scene']==sid]):
        i,k=y['i'];need(x['id']==y['id']==z['local_shot'] and z['native_range']==[a+i,a+k] and z['source_ids']==x['units'],'foreign runtime shot clock')
        shots.append(dict(global_shot=z['id'],local_shot=x['id'],local_native_range=[i,k],global_samples=[(a+i)*200,(a+k)*200],source_units=x['units']))
    need(len(shots)==len(st['shots'])==len(P['shots']),'missing local runtime shot')
    units,events,acts,independent=E.SSE.event_map(s['source'],P,s['reading'])
    need(independent and list(units)==j['source_units'] and set(events)==set(j['source_events']),'missing exact local source sound event')
    obligations=E.SSE.compile_obligations(s['source'],P,s['reading'])['obligations']
    rows=[]
    for i,e in events.items():
        f=P['timing']['actions'][acts[i]['id']]['f'];lo,hi=[2000*x for x in f]
        need(0<=lo<hi<=(b-a)*200,'source action beyond runtime scene')
        rows.append(dict(event=i,actor=e['actor'],verb=e['verb'],target=e.get('target'),source=acts[i]['prov'],local_editorial_samples=[lo,hi],global_editorial_samples=[a*200+lo,a*200+hi],actual_acoustic_onset=None,actual_sound_asset=None,scheduled=False))
    place=P['places'][0];need(place['id']==j['location'] and len(P['places'])==1,'foreign runtime room')
    local=None
    if timing:
        need(timing['format']==L.RULES and timing['independent_global_narrator_review_replayed'] is True and timing['production_blocking'] is True and timing['production_release'] is False and timing['source_event']==r['source_event'],'foreign or unreviewed original narrator clock')
        v=timing['source_timing'];need(v['source_sha256']==source['sha256'] and v['reading_sha256']==join['reading_sha256'] and v['join_sha256']==join['join_sha256'] and v['original_global_samples']==[0,A['clock']['plan_frames']*2000] and v['retimed'] is False,'wrong exact original global narrator/source clock')
        matches=[x for x in v['scenes'] if x['scene']==sid];need(len(matches)==1,'missing or duplicate local original narrator clock');local=matches[0]
        need(local['job_sha256']==j['job_sha256'] and local['source_plan_sha256']==P['plan_sha256'] and local['source_units']==j['source_units'] and local['location']==j['location'] and local['original_samples']==[a*200,b*200] and local['local_samples']==[0,(b-a)*200],'local original narrator/runtime scene mismatch')
        cursor=a*200
        for q in local['original_narrator_fragments']:
            x,y=q['original_samples'];z=next(w for w in shots if w['global_shot']==q['global_shot'])
            need(x==cursor and x<y<=b*200 and q['local_samples']==[x-a*200,y-a*200] and z['global_samples'][0]<=x<y<=z['global_samples'][1] and q['local_shot']==z['local_shot'] and q['speaker'] is None and q['actor_mouth_authorized'] is False,'wrong immutable narrator interval or actor voice')
            cursor=y
        need(cursor==b*200,'incomplete original narrator scene interval')
    from finish import speech_performance as SP
    return dict(format=RULES,source_event=r['source_event'],scene=sid,location=j['location'],plan=pp,stage=sp,metric_return=mp,source_sha256=source['sha256'],reading_sha256=join['reading_sha256'],scene_job_sha256=j['job_sha256'],join_sha256=join['join_sha256'],source_units=j['source_units'],source_events=rows,source_constraints=obligations,source_speech_treatment=SP.treatment(P,intent),
        local_native_range=[0,b-a],global_editorial_native_range=[a,b],local_samples=[0,(b-a)*200],global_samples=[a*200,b*200],original_global_samples=[0,A['clock']['plan_frames']*2000],shot_context=shots,global_audio_intent=intent,
        room_source=place['prov'],surface_material_source_claims=[dict(surface=x['id'],material=x.get('material'),source=x['prov'],actual_acoustic_material_verified=False) for x in place['surfaces']],original_narrator_local=local,
        holds=['INDEPENDENT_LOCAL_MOTION_CONTACT_WIND_AND_ACOUSTIC_RECEIVER_SOURCE_REQUIRED','INDEPENDENT_LOCAL_ACOUSTIC_MATERIAL_AND_ASSET_RIGHTS_REQUIRED','INDEPENDENT_LISTENING_AND_CROSS_CUT_ACOUSTIC_CONTINUITY_REQUIRED','NO_NATIVE_SFX_SCHEDULE_OR_MIX_AUTHORITY']+(['INDEPENDENT_ORIGINAL_NARRATOR_ONLY_NO_DIEGETIC_VOICE_AUTHORITY'] if local else [])+(['HOLD_NO_LOCAL_SOURCE_REFERENCE_FOR_GAP_FRAGMENT'] if local and local['missing_local_gap_source_fragments'] else []),
        native_motion_verified=False,actual_audio_verified=False,actual_room_response=None,global_physical_location=None,actual_silence=None,acoustic_carry_authorized=False,retimed=False,production_blocking=True,production_release=False)

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact runtime sound declaration')
    ids=[i for i in s if rec[i][1]['kind']!='code']
    hits=[x for x in project['stages'] if x.get('makes')==[o] and x.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0]['inputs']==ids and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact ordered runtime sound source roles required')
    return hits[0]

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'],'exact selected runtime sound roles')
    pi,si,ai,*rest=ids
    need(all(not rec[i][1]['draft'] for i in (pi,si,ai)) and m.source_ok(),'current source-approved runtime and global audio intent required')
    PC.approved(c,m,[pi,si,ai])
    RT.prior_gate(c,m,rec,pi,RT,RT.PLAN);RT.prior_gate(c,m,rec,si,RT,RT.STAGE);MA.active(MODE)
    read=lambda i:RT.read(rec,i);pin=lambda i:RT.pin(rec,i)
    P=read(pi);S=read(si);mi=S['metric_return']['id'];need(pi in PC.selected(rec[si][1]) and mi in PC.selected(rec[si][1]) and pin(rec,mi)==S['metric_return'],'foreign current runtime metric/stage input')
    metric=read(mi);r=P['scope'];need(r['source_event']==m.d['source']['event'] and r['source']==pin(rec,r['source']['id']) and r['reading']==pin(rec,r['reading']['id']),'foreign current original source')
    need([i for i,a in m.d['artifacts'].items() if a['kind']=='audio-intent']==[ai] and not PC.selected(rec[ai][1]) and not PC.guarded(rec[ai][1]),'one original global audio intent root required')
    from gateset import Ctx
    F=voice.intent(Ctx(c.root,c.project,rec[ai][0],m=m,id=ai));need(F and F[0]['rule']=='NAR-01' and F[0]['verdict']=='PASS','explicit global audio intent refused')
    t=None
    if rest:
        i=rest[0];need(rec[i][1]['draft'],'distinct reviewed global metadata handoff required')
        ds=[o for st in c.project['stages'] if st.get('run')==['{py}',L.WORKER,L.MODE] for o in st.get('makes',[]) if o['id']==i]
        need(ds==[L.declaration(i)],'exact local narrator producer required')
        with MA.stage_scope(m,c.project,L.MODE,ds[0]):
            F=L.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));PC.wait([(x['rule'],x['verdict']) for x in F]==[('SNL-01','PASS'),('SNL-02','NEEDS REVIEW')],'current original narrator timing held')
        MA.active(MODE);t=read(i)
        glob=read(t['reviewed_global']['id']);req=read(glob['requirements']['id'])
        need(t['reviewed_global']==pin(t['reviewed_global']['id']) and glob['requirements']==pin(glob['requirements']['id']),'stale original narrator review ancestry')
        if 'scene_sound' in req: prior=read(req['scene_sound']['id'])['global_audio_intent']
        else: prior=req['global_audio_intent']
        need(prior==pin(ai),'foreign global narrator audio intent pin')
        jobs=read(t['local_source_jobs']['id'])
        need(t['local_source_jobs']==pin(t['local_source_jobs']['id']) and all(jobs[k]==r[k] for k in ('source','reading')),'foreign original narrator source/reading pin')
    d=scope(read(r['source']['id']),read(r['reading']['id']),P,pin(pi),S,pin(si),metric,pin(mi),read(ai),t)
    return dict(d,global_audio_intent_pin=pin(ai),local_narrator_timing_pin=pin(rest[0]) if rest else None)

def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private runtime sound source scope required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);raw=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d==live.d,'current runtime sound source changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'runtime sound metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return receipt(declared,W.sha(raw),[pin for pin in (RT.pin(rec,i) for i in selected)],[pin for pin in (RT.pin(rec,i) for i in guards)])
def receipt(declared,sha,selected,guards):
    need(declared==declaration(declared['id']) and W.ishex(sha),'wrong exact runtime sound receipt')
    need(roles(x['kind'] for x in selected if x['kind']!='code') and all(x['kind']=='code' for x in guards),'wrong runtime sound receipt roles')
    need(len({x['id'] for x in selected+guards})==len(selected+guards),'duplicate runtime sound receipt role')
    return dict(format=RULES,mode=MODE,diagnostic=True,output={**declared,'sha256':sha},selected=selected,guards=guards,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact source-local runtime sound work; no actual audio or physical authority',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='approved source-local plan/stage and original clock independent replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'diagnostic runtime sound work only');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale current sound work')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign runtime sound output path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','runtime sound work differs from exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'runtime sound ancestry changed')
        return [row('TSRS-01','PASS','exact source-local runtime sound work and original clock metadata'),row('TSRS-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSRS-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSRS-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-runtime-sound',department='sound',purpose=p,applies_to=['studio'],inputs=[RT.PLAN,RT.STAGE,'audio-intent',L.KIND],unit='artifact',tolerance='exact source native clock and original narrator source-local intervals',tolerance_source='current independently reviewed source-local runtime metadata and original global clock',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual current signed runtime and independent acoustic source scope unavailable; numerical fixture only',faults=['scene_runtime_sound:test_two_runtime_contexts','scene_runtime_sound:test_no_private_scope']) for i,p in [('TSRS-01','source-local runtime sound work'),('TSRS-02','actual acoustic source and listening remain held')]]
