"""Exact chapter-local acoustic and original narrator metadata work.

Chapter plans use local zero, and a natural source clock cannot be promoted to
a reviewed narration-fitted clock. No local voice copy, no PCM/output/mixing.
The future registered worker uses current private source scope and current
independent narrator proof before accepting any narrator ancestry.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from studio import chapter_global_source_scope as C,media_authority as MA,role_output as RO
from motion import worker as W
from finish import chapter_global_audio_work as G,production_cels as PC,production_cel_worker as CW
from narration import chapter_scene_narration_record as N
from world import precipitation_coordinator as TREE
KIND=MODE='chapter-local-audio-work';RULES=KIND+'-1';WORKER='finish/chapter_local_audio_work.py'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid exact chapter-local acoustic scope ID')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))

def roles(kinds):
    c=Counter(kinds);n=c.pop(N.NARRATOR,0)
    return n in (0,1) and c==Counter({C.KIND:1,'plan-2':1,'audio-intent':1})

def scope(source,sourcepin,metric,metricpin,work,localpin,intentpin,narrator=None,np=None):
    """Numerical metadata only. The registered gate authenticates all inputs."""
    C.docpin(source,sourcepin,C.KIND);C.docpin(metric,metricpin,C.M.KIND)
    need(source['source_work']==metricpin and source['scope_sha256']==C.X.sha({k:v for k,v in source.items() if k!='scope_sha256'}) and work['format']==G.RULES and work['chapter_scope']==sourcepin and work['join_sha256']==source['scope_sha256'] and work['global_audio_intent']==intentpin and work['source_event']==source['source_event'] and work['actual_global_audio_verified'] is False and work['production_release'] is False,'foreign chapter source acoustic cohort')
    need([x['scene'] for x in work['scenes']]==[x['scene'] for x in source['scenes']],'incomplete canonical chapter local acoustic work')
    for z0,z1 in zip(source['scenes'],work['scenes']):
        need(all(z0[k]==z1[k] for k in ('scene','canonical_location','source_units','source_events','source_panels')) and z0['plan']==z1['ordinary_plan'] and z0['global_samples']==z1['global_natural_samples'],'foreign canonical chapter acoustic source roster')
    z=[(s,w) for s,w in zip(source['scenes'],work['scenes']) if s['plan']==localpin]
    need(len(z)==1,'missing/foreign exact chapter ordinary local plan')
    s,w=z[0];need(w['ordinary_plan']==localpin and w['source_panels']==s['source_panels'] and w['source_events']==s['source_events'] and w['global_natural_samples']==s['global_samples'],'foreign local source panel/event/audio window')
    spoken=work['global_narration']=='spoken'
    need((narrator is None)==(np is None) and (spoken or narrator is None),'wordless chapter cannot alias actual narrator')
    reviewed=None;refit=None;holds=list(work['holds'])
    if narrator is not None:
        C.docpin(narrator,np,N.NARRATOR)
        need(narrator['format']==N.rules(N.NARRATOR) and narrator['authority']=='CURRENT_CHAPTER_ORIGINAL_NARRATOR_CLOCK_ONLY_NO_METRIC_OR_RELEASE' and narrator['source']==source['source'] and narrator['reading']==source['reading'] and narrator['source_event']==source['source_event'] and narrator['global_audio_intent']==intentpin and narrator['work']==metric['source_work'] and narrator['reviewed_global_original_clock'] is True and narrator['actual_pcm_identity_replayed'] is True and narrator['metric_geometry_reapproval_required'] is True and narrator['actual_mix_verified'] is False and narrator['production_release'] is False,'foreign or unreviewed exact current chapter original narrator')
        N.pin_shape(narrator['request'],N.REQUEST);N.pin_shape(narrator['original_audio'],N.AUDIO)
        ev=narrator['independent_review'];need(type(ev) is dict and set(ev)=={'event','by','key_id','evidence_sha256'} and all(type(x) is str and x for x in ev.values()) and W.ishex(ev['evidence_sha256']),'missing exact original narrator reviewer')
        t=narrator['timing'];need(t['format']==N.T.FORMAT and t['timing_sha256']==C.X.sha({k:v for k,v in t.items() if k!='timing_sha256'}) and t['source_schedule_sha256']==source['schedule_sha256'] and t['request']['request_sha256']==source['request_sha256'] and t['actual_pcm_verified'] is False and t['independent_narrator_review_verified'] is False and t['production_release'] is False and t['sample_rate']==48000,'foreign measured chapter timing proposal')
        pcm=narrator['original_pcm'];need(pcm['raw_sha256']==narrator['original_audio']['sha256'] and W.ishex(pcm['pcm_sha256']) and pcm['rate']==48000 and pcm['width']==2 and pcm['channels'] in (1,2) and pcm['samples_per_channel']==t['global_pcm_samples'][1] and t['global_pcm_samples']==[0,t['global_native_range'][1]*200],'foreign original narrator immutable PCM clock')
        need([x['scene'] for x in t['scenes']]==[x['scene'] for x in source['scenes']],'missing canonical chapter narrator partition')
        at=0;all_words=[];all_gaps=set()
        for old,new in zip(source['scenes'],t['scenes']):
            a,b=new['global_pcm_samples'];need(a==at<b and new['source_panels']==old['source_panels'] and new['natural_plan_sha256']==old['local_plan_sha256'] and [x['event'] for x in new['retimed_plan']['actions'] if x['role']=='told']==old['source_events'] and new['global_native_range']==[a//200,b//200] and a%200==b%200==0 and new['local_native_range']==[0,(b-a)//200],'foreign reviewed original local chapter source clock/panels')
            at=b
            words=[x['original']['i'] for x in new['fragments'] if x['kind']=='NARRATOR_WORD'];need(words==list(range(*new['original_word_range'])),'missing duplicate or foreign local narrator word')
            all_words+=words
            for x in new['fragments']:
                if x['kind']=='NARRATOR_WORD':continue
                need(x['kind']=='NO_NARRATOR_SPEECH_GAP','unknown original narrator fragment')
                key=(x['original']['id'],x['original']['shot_id']);need(key not in all_gaps,'duplicate original narrator gap ownership');all_gaps.add(key)
        need(at==pcm['samples_per_channel'] and all_words==list(range(len(t['independent_review_scope']['words']))) and all_gaps=={(x['gap']['id'],x['gap']['shot_id']) for x in t['independent_review_scope']['gaps']},'incomplete canonical original narrator word/gap/clock ownership')
        r=next(x for x in t['scenes'] if x['scene']==s['scene'])
        refit=not(r['global_pcm_samples']==s['global_samples'] and r['local_native_range']==s['local_native_range'] and r['retimed_plan']['plan_sha256']==s['local_plan_sha256'])
        reviewed=dict(narrator=np,request=narrator['request'],original_audio=narrator['original_audio'],original_pcm_sha256=pcm['pcm_sha256'],original_global_samples=t['global_pcm_samples'],scene_measured_samples=r['global_pcm_samples'],original_word_range=r['original_word_range'],original_fragments_sha256=W.sha(W.canon(r['fragments'])),proposed_retimed_plan_sha256=r['retimed_plan']['plan_sha256'],timing_sha256=t['timing_sha256'],independent_review=ev,source_scope_sha256=narrator['source_scope_sha256'],original_global_voice_once_only=True,local_copy_authorized=False)
        if refit:holds.append('CURRENT_LOCAL_PLAN_AND_NATIVE_CLOCK_MUST_BE_REFITTED_FROM_APPROVED_NARRATION_BEFORE_ANY_LOCAL_EFFECTS_ADMISSION')
    elif spoken:holds.append('CURRENT_INDEPENDENT_ORIGINAL_CHAPTER_NARRATOR_TIMING_REQUIRED')
    return dict(format=RULES,authority='CANONICAL_CHAPTER_LOCAL_AUDIO_WORK_ONLY_NO_AUDIO_ADMISSION',origin='canonical-chapter-panels',chapter_scope=sourcepin,source_work=sourcepin,metric_work=metricpin,join_sha256=source['scope_sha256'],source=source['source'],normalized=source['normalized'],reading=source['reading'],chapter_record=source['chapter_record'],source_event=source['source_event'],scene=s['scene'],canonical_location=s['canonical_location'],source_panels=s['source_panels'],source_units=s['source_units'],source_events=s['source_events'],ordinary_plan=localpin,runtime=s['runtime'],global_audio_intent=intentpin,global_narration=work['global_narration'],local_natural_samples=s['local_samples'],global_natural_samples=s['global_samples'],source_speech=w['source_speech'],event_acoustic_work=w['event_acoustic_work'],reviewed_original_narrator=reviewed,requires_current_local_refit=refit,local_voice_authorized=False,actual_local_effects_master=None,actual_local_audio_verified=False,production_release=False,holds=holds)

def declared_scope(project,o,s,g,rec):
    ids=[i for i in s if rec[i][1]['kind']!='code']
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(o==declaration(o['id']) and len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])==set(ids) and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact diagnostic chapter local selected source/plan/original intent and optional approved narrator')
    return hits[0]

def preflight(m,project,ids):
    # Original audio lies in the approved narrator's transitive tree. The
    # upstream exact source-review signature is independently checked first,
    # before TREE or PC.exact can hash any private source media.
    a=m.d['artifacts'];ni=[i for i in ids if a[i]['kind']==N.NARRATOR]
    need(len(ni)<=1,'duplicate original chapter narrator')
    if ni:
        i=ni[0];o=N.declaration(N.NARRATOR,i)
        with MA.stage_scope(m,project,N.NARRATOR,o):N.preflight(m,project,N.NARRATOR,o,PC.selected(a[i]))
        MA.active(MODE)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()),'exact non-draft current chapter source acoustic roles')
    by={rec[i][1]['kind']:i for i in ids};ci,pi,ai=[by[k] for k in (C.KIND,'plan-2','audio-intent')]
    # Replay exactly the independently authorized global documentary source
    # scope and original audio intent; never select an earlier draft roster.
    w=G.derive(m,c,rec,[ci,ai],g,mode=MODE);source=C.read(rec,ci);mi=source['source_work']['id'];need(mi in m._upstream(ci) and pi in PC.selected(rec[ci][1]),'foreign/guard-only local source plan or metric')
    PC.approved(c,m,ids)
    n=np=None
    if N.NARRATOR in by:
        ni=by[N.NARRATOR];np=C.pin(rec,ni)
        from gateset import Ctx
        with MA.stage_scope(m,c.project,N.NARRATOR,N.declaration(N.NARRATOR,ni)):
            f=N.gate(Ctx(c.root,c.project,rec[ni][0],m=m,id=ni));PC.wait([(x['rule'],x['verdict']) for x in f]==[('CNTR-02','PASS')],'current independently reviewed original chapter narrator held')
        MA.active(MODE);n=C.read(rec,ni);need(n['source_scope_sha256']==W.sha(W.canon(m.source_scope())),'foreign current original chapter narrator consent')
    return scope(source,C.pin(rec,ci),C.read(rec,mi),C.pin(rec,mi),w,C.pin(rec,pi),C.pin(rec,ai),n,np)

def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit private chapter-local sound source scope required');MA.active(MODE);MA.require(m,project,MODE,declared);preflight(m,project,s)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec)
    d=derive(live,c,rec,s,g);raw=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.d==live.d,'chapter-local source acoustic work changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'chapter-local audio work bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,True,declared,raw,rec,s,g)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact source-local chapter acoustic/narrator work only; actual native local effects, refit, audio and listening remain held',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current canonical chapter and independent reviewed timing when supplied',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is True,'distinct draft chapter-local audio work required');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);s=PC.selected(a);g=PC.guarded(a);preflight(m,c.project,s);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale chapter-local acoustic scope')
        st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);need(rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==Path(o['path']).parts and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign chapter-local output path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'chapter-local acoustic work differs from exact replay')
        return [row('CLAW-01','PASS','exact chapter-local documentary/clock work'),row('CLAW-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('CLAW-01','NEEDS REVIEW',e)]
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:return [row('CLAW-01','FAIL',e)]
REGISTRY=[dict(id=i,family=KIND,department='sound',purpose=p,applies_to=['studio'],inputs=[C.KIND,'plan-2','audio-intent',N.NARRATOR],unit='artifact',tolerance='exact canonical chapter source/scene/narrator ownership and natural vs proposed local sample clock',tolerance_source='current canonical chapter source and actual approved independent global narrator where selected',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='current physical/metric refit, actual independently reviewed audio and local effects not enrolled; pure numeric control is not output approval',faults=['chapter_local_audio_work:test_two_source_local_narrator_clock','chapter_local_audio_work:test_no_scope']) for i,p in [('CLAW-01','exact independently current chapter-local acoustic work'),('CLAW-02','actual local effects/clock and original narrator independent audio still held')]]
