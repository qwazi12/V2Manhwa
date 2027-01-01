"""Exact-rate independent full audiovisual playback and owner review preparation.
No media invocation, generic film conversion or release. Reviewer watches the
actual mixed master, not earlier visual-only clips or separately listened PCM.
Signed source-clock questions are not proof of attention; real independent
attestation is separately required and currently no reviewer is enrolled.
"""
from pathlib import Path
from fractions import Fraction
from types import MappingProxyType
from finish import production_cels as PC,production_cel_worker as CW
from render import ordinary_prop_scene_bridge as B,ordinary_prop_visual_story_review as VS,raster_provenance as RPV
from film import ordinary_prop_master as PM,finished_review as FR
from plan import schema as PLAN
from motion import worker as W
from grey3d.motion3_clock import MotionClock
from studio import media_authority as MA,signer as SG
from assets import historical_character_archive as HA
JOB='ordinary-prop-playback-jobs';REVIEW='ordinary-prop-playback-review';OWNER_JOB='ordinary-prop-owner-review-work-order'
MODES=(JOB,REVIEW,OWNER_JOB);RULES='ordinary-prop-playback-3';WORKER='film/ordinary_prop_playback.py'
HUMAN='ordinary-prop-audiovisual-review';HUMAN_RULE=HUMAN+'-3'
GATES={JOB:'playback-jobs',REVIEW:'playback-review',OWNER_JOB:'owner-review-preparation'}
RULE={JOB:'OPAV-01',REVIEW:'OPAV-02',OWNER_JOB:'OPAV-03'}
METHOD='ACTUAL_COMPLETE_MIXED_MASTER_AUDIOVISUAL_PLAYBACK_AGAINST_APPROVED_SOURCE'
REVIEWERS=MappingProxyType({})
BASE={'master':PM.MASTER,'decoded':PM.DECODED,'intent':PM.INTENT,'visual':B.RENDERED,'visual_review':VS.REVIEW,'plan':'plan-2','audio_intent':'audio-intent','sound_plan':'sound-plan','motion':'motion','shots':'shot-plan'}
CHECKS=('identity-anatomy-attachments','prop-world-continuity','source-story-camera-exposure','narration-speech-sync','causal-effects-sync','audibility-quality-levels','unintended-silence-or-music','composite-continuity')
MAX_UNITS=120000;MAX_FRAMES=60000
need=PC.need;wait=PC.wait

def declaration(mode,id,rate):
    need(mode in MODES and PC.AD.ident(id) and type(rate) is int and rate in (24,48,60),'exact prop playback mode/id/rate')
    return dict(id=id,kind=mode,path=id+'/'+mode+'.json',fps=rate)

def roles(rec,selected,mode):
    g={}
    for i in selected:
        k=rec[i][1]['kind']
        if k!='code':g.setdefault(k,[]).append(i)
    need(all(len(v)==1 for v in g.values()),'duplicate direct playback source')
    if mode==JOB:
        extra=set(g)-set(BASE.values());snd=[k for k in (PM.PROCEDURAL['sound_master'],PM.LOCAL['sound_master']) if k in extra]
        need(set(BASE.values())<=set(g) and len(snd)==1 and extra in ({snd[0]},{snd[0],'narration'}),'exact mixed master, decoded, visual/source and one complete sound profile required')
        out={k:g[v][0] for k,v in BASE.items()};out['sound_master']=g[snd[0]][0]
        if 'narration' in g:out['narration']=g['narration'][0]
        return out
    want={JOB,PM.MASTER,PM.DECODED}|({REVIEW} if mode==OWNER_JOB else set())
    need(set(g)==want,'exact playback job/current mixed master/decoded/review roles, no legacy film alias')
    out={ 'job':g[JOB][0],'master':g[PM.MASTER][0],'decoded':g[PM.DECODED][0]}
    if mode==OWNER_JOB:out['review']=g[REVIEW][0]
    return out

def sample_at(C,i):
    x=C.time(i)*48000;need(x.denominator==1,'nonintegral native PCM clock');return int(x)
def approved_cue_dispositions(sound,master,binding=None):
    """Exact actual approved master cue roster. Local omissions are retained
    as reviewable no-added-cue obligations, never called audible effects or
    removed from source coverage. Caller replays master and reviewed binding."""
    plan={c['id']:c for c in sound['cues']};need(len(plan)==len(sound['cues']),'duplicate source plan cue')
    if binding is None:
        active=master['cue_scope'];by={x['id']:x for x in active}
        need(len(active)==len(by) and set(by)==set(plan),'procedural master cue roster differs from exact source plan')
        return [dict(id=i,cause=x['cause'],samples=x['samples'],decision='USE_EXACT_PROCEDURAL_CUE',proof_sha256=PC.digest(x)) for i,x in by.items()]
    need(binding.get('unresolved')==[] and binding.get('authority')=='REVIEWED_LOCAL_SOURCE_EDITORIAL_BINDING_ONLY','unresolved exact local source dispositions')
    full=binding['full_editorial']['cues'];by={x['id']:x for x in full};need(len(by)==len(full) and set(by)==set(plan),'local editorial cue roster differs from exact source plan')
    decisions={x['id'][4:]:x for x in binding['dispositions'] if x['id'].startswith('cue:')}
    need(len(decisions)==sum(x['id'].startswith('cue:') for x in binding['dispositions']) and set(decisions)==set(plan),'missing/duplicate exact local cue disposition')
    active=master['pcm']['cue_scope'];actual={x['id']:x for x in active};use={i for i,d in decisions.items() if d['decision']=='USE_EXACT_LOCAL_CUE'}
    need(len(actual)==len(active) and set(actual)==use and {x['id'] for x in binding['editorial']['cues']}==use,'actual local master cue roster differs from independently approved active binding')
    out=[]
    for i,c in by.items():
        d=decisions[i];decision=d['decision']
        need(decision in ('USE_EXACT_LOCAL_CUE','OMIT_REDUNDANT_AUXILIARY_CONTACT','NO_ADDED_IMPACT_CONTROLLED_CONTACT'),'unknown/incomplete local acoustic disposition')
        need(c['cause']==plan[i]['cause'],'foreign local source cue cause')
        if i in actual:
            a=actual[i];need(a['cause']==c['cause'] and a['film_samples']==c['samples'],'local actual cue time/cause differs')
            proof=dict(decision=d,cue=c,actual=a)
        else:
            need(i not in use,'missing actual approved cue');proof=dict(decision=d,cue=c)
        out.append(dict(id=i,cause=c['cause'],samples=c['samples'],decision=decision,proof_sha256=PC.digest(proof)))
    return out

def actual_sound_review(m,rec,d,mid,sound):
    """Use exact independently rederived current sound-master, report and
    listener, including per-finding resolutions not whole reviewer verdicts."""
    from film import mux_worker as MW
    from finish import sound_master as SM,local_sfx_package as LP,local_sfx_mix as L
    from studio.policy import POLICY
    master=RPV.jd(rec,mid);local=rec[mid][1]['kind']==PM.LOCAL['sound_master']
    rid=d['roles']['report']['id'];mix=d['roles']['mix']['id']
    for k,i in [('report',rid),('mix',mix)]:
        need(d['roles'][k]==PC.pin(rec[i][1]) and master['roles'][k]==SM.pin(i,rec[i][1]),'foreign actual current master '+k)
    need(d['roles']['sound_master']==PC.pin(rec[mid][1]),'foreign actual current sound master')
    _,rows=MW.live_master(m,POLICY,mid,rid)
    if local:
        reviewer=LP.independent_listening(m,rid,replayed_rows=rows)
        need(master['listening']==reviewer,'local master exact prior reviewer differs')
        _,bid,_=LP.exact_plan(m,master['roles']['plan']['id']);binding,_,_=L.live_catalog(m,bid)
    else:
        reviewer=SM.independent_resolution(m,rid,SM.LISTEN_RULES,rows,'SML-01','SML-02');binding=None
    return dict(listener=reviewer,report=d['roles']['report'],mix=d['roles']['mix'],master=d['roles']['sound_master'],cues=approved_cue_dispositions(sound,master,binding))

# What one reviewer must answer for each kind of continuity unit, in the same
# words the ordinary film's continuity gate uses (film/finished_review.py).
CONTINUITY={'finished-state':('planned-state-held',),'finished-cut':('state-across-cut',),'finished-return':('state-on-return',),
 'duty-lighting-change':('planned-light-change',),'duty-effects-weather':('planned-effects-weather',),'duty-occlusion':('planned-occlusion',)}
def compile_scope(rate,motion,shots,sound,audio,narration,actual_cues,plan):
    """Complete frame/audio clock batches, plus explicit cue and speech units.
    Source slots/cues are not inferred from renderer timing or user silence.
    """
    C=MotionClock.from_motion(motion);N=sample_at(C,C.terminal_i);step=C.export_step(rate);frames=list(C.full_export(rate));need(0<len(frames)<=MAX_FRAMES,'bounded exact playback frame roster')
    need(audio.get('format')=='audio-intent-1' and audio['narration'] in ('spoken','wordless') and audio['effects'] is True and bool(narration)==(audio['narration']=='spoken'),'exact original narration mode; no invented dialogue')
    if narration:need(narration.get('format')=='narration-set-1','wrong actual approved original narration set')
    need(shots.get('format')=='shots-1' and sound.get('format')=='sound-plan-2' and sound['sample_rate']==48000 and sound['seconds_exact']==[C.duration.numerator,C.duration.denominator] and sound['rates']==[24,48,60],'foreign actual sound/shot/native clock')
    parts=shots['shots'];at=0;out=[];ids=set()
    def add(kind,entity,lo,hi,checks,source,shot=None):
        need(type(lo) is type(hi) is int and 0<=lo<hi<=N and len(out)<MAX_UNITS,'invalid exact full playback sample unit')
        f0=lo*rate//48000;f1=(hi*rate+47999)//48000;f1=min(f1,len(frames))
        need(0<=f0<f1<=len(frames),'playback review frame coverage differs')
        id=f'{kind}:{entity}';need(id not in ids,'duplicate playback unit');ids.add(id)
        x=dict(id=id,kind=kind,entity=entity,shot=shot,rate=rate,frames=[f0,f1],samples=[lo,hi],checks=list(checks),source=source)
        x['scope_sha256']=PC.digest(x);out.append(x)
    # Complete chronological actual playback at normal speed, in short
    # bounded contiguous windows; include every sample, even intended silence.
    for sh in parts:
        a,b=sh['i'];need(type(a) is type(b) is int and a==at and a<b<=C.terminal_i and a%step==b%step==0,'source shot partition/cut differs')
        lo,hi=sample_at(C,a),sample_at(C,b)
        for j in range(lo,hi,48000*2):add('playback',f"{sh['id']}:{j}",j,min(j+48000*2,hi),CHECKS,dict(shot=sh['id'],native=sh['i']),sh['id'])
        if a: # separately review actual prior+next cut and audio discontinuity
            add('cut',sh['id'],sample_at(C,a-step),sample_at(C,a+step),('composite-continuity','source-story-camera-exposure','causal-effects-sync','audibility-quality-levels'),dict(native_cut=a),sh['id'])
        at=b
    need(at==C.terminal_i,'incomplete shot/native playback clock')
    last=0;slots=sound['slots'];need(bool(slots)==bool(narration),'missing/foreign speech coverage')
    for s in slots:
        a,b=(sample_at(C,i) for i in s['i']);need(s['kind'] in ('narration','dialogue') and a>=last and b>a,'overlapping/unsupported speech slot');last=b
        if s['kind']=='dialogue':wait(audio.get('source_speech')=='diegetic_dialogue','no source diegetic speech authority')
        add('speech',s['id'],a,b,('narration-speech-sync','source-story-camera-exposure','audibility-quality-levels'),s)
    actual={x['id']:x for x in actual_cues};need(len(actual)==len(actual_cues) and set(actual)=={c['id'] for c in sound['cues']},'missing/foreign exact approved cue dispositions')
    for c in sound['cues']:
        i=c['i'];a=sample_at(C,i);need(c['cause']['i']==i and c['event']==c['cause']['id'] and c['t_exact']==[C.time(i).numerator,C.time(i).denominator],'foreign actual cue onset/source')
        if c.get('bed_i'):b=sample_at(C,c['bed_i'][1])
        else:
            z=Fraction(str(c['source']['seconds_min']))*48000;b=a+(z.numerator+z.denominator-1)//z.denominator
        x=actual[c['id']];need(x['cause']==c['cause'] and x['samples']==[a,b] and PC.hx(x['proof_sha256']),'foreign exact approved cue scope')
        if x['decision'] in ('USE_EXACT_PROCEDURAL_CUE','USE_EXACT_LOCAL_CUE'):
            add('cue',c['id'],a,b,('causal-effects-sync','prop-world-continuity','audibility-quality-levels'),dict(plan_cue=c,approved=x))
        else:
            need(x['decision'] in ('OMIT_REDUNDANT_AUXILIARY_CONTACT','NO_ADDED_IMPACT_CONTROLLED_CONTACT'),'unsupported local no-added-effect decision')
            # A deliberately omitted candidate has no played duration. Retain
            # its source interval and inspect the actual in-film intersection
            # for no duplicate/added impulse; never call the interval silence.
            add('no-added-cue',c['id'],a,min(b,N),('causal-effects-sync','prop-world-continuity','unintended-silence-or-music'),dict(plan_cue=c,approved=x))
    # An event the plan leaves without sound is a claim to check, not a gap.
    V=PLAN.View(plan).T;per=C.terminal_i//plan['timing']['frames']
    for u in sound['unheard']:
        f=V.get(u['event'],{}).get('f');lo,hi=(sample_at(C,f[0]*per),sample_at(C,f[1]*per)) if f else (0,N)
        add('unheard',u['event'],lo,hi,('unintended-silence-or-music',),u)
    # State across the whole story, plus the duties only some stories owe.
    owed,held=FR.continuity_over(plan,FR.native_spans(plan,shots,motion,rate),rate)
    wait(not held,'the plan does not settle whether this is owed: '+'; '.join(x['id'] for x in held))
    for x in owed:
        a,b=x['frames'];add(x['kind'],x['shot']+':'+x['entity'],sample_at(C,a*step),sample_at(C,b*step),CONTINUITY[x['kind']],dict(why=x['why'],frame_ids=x.get('frame_ids'),native=x['native'],plan_records=x.get('plan_records')),x['shot'])
    return dict(rate=[rate,1],seconds_exact=[C.duration.numerator,C.duration.denominator],frames=len(frames),samples_per_channel=N,units=out,narration_mode=audio['narration'],source_unheard_sha256=PC.digest(sound['unheard']))

def build_job(rate,refs,d,intent,visual,review,plan,motion,shots,sound,audio,narration,grant,excluded,actual_sound):
    need(d['format']==PM.RULES and d['kind']==PM.DECODED and d['authority']=='ACTUAL_INDEPENDENT_DECODED_PROP_MIXED_MASTER_TECHNICAL_ONLY' and d['production_release'] is d['owner_release'] is False,'actual OPM03 scope required')
    need(d['master']==refs['master'] and d['intent']==refs['intent'] and d['roles']==intent['roles'],'foreign exact mixed-master decoded lineage')
    for a,b in [('visual','visual'),('sound_master','sound_master'),('sound_plan','plan'),('motion','motion'),('shots','shots')]:need(refs[a]==d['roles'][b],'foreign approved mixed-master source '+a)
    need(visual['story_review']==refs['visual_review'] and visual['source_grant_sha256']==review['source_grant_sha256']==grant and visual['visual_only'] is True and review['audio_verified'] is False,'foreign current whole-visual and source review')
    need(plan.get('format')=='plan-2' and PC.hx(plan.get('plan_sha256','')),'current original source plan seal required')
    need(actual_sound['master']==refs['sound_master'] and actual_sound['report']==d['roles']['report'] and actual_sound['mix']==d['roles']['mix'],'foreign exact actual audio review source')
    listener=actual_sound['listener'];need({'principal':listener['signer'],'key_id':listener['key_id']} in excluded,'prior actual independent sound listener not excluded')
    choices={x['decision'] for x in actual_sound['cues']};need(choices<=({'USE_EXACT_PROCEDURAL_CUE'} if refs['sound_master']['kind']==PM.PROCEDURAL['sound_master'] else {'USE_EXACT_LOCAL_CUE','OMIT_REDUNDANT_AUXILIARY_CONTACT','NO_ADDED_IMPACT_CONTROLLED_CONTACT'}),'mixed/foreign actual sound cue disposition profile')
    scope=compile_scope(rate,motion,shots,sound,audio,narration,actual_sound['cues'],plan);q=d['measurement']
    need(q['rate']==scope['rate']==intent['rate'] and q['seconds_exact']==scope['seconds_exact']==intent['seconds_exact'] and q['frames']==scope['frames']==intent['frames_n'] and q['samples_per_channel']==scope['samples_per_channel']==intent['samples_per_channel'] and q['pcm_sha256']==intent['pcm_sha256'] and q['exact_sync'] is True and q['master_identity']['sha256']==refs['master']['sha256'],'wrong current mixed-master bytes/sample/frame/rate')
    need(PC.hx(q['video_pts_sha256']) and PC.hx(q['audio_pts_sha256']) and PC.hx(q['frame_hashes_sha256']),'actual independently decoded evidence missing')
    return dict(format=RULES,kind=JOB,inputs=refs,source_grant_sha256=grant,source_seal=plan['plan_sha256'],scope=scope,excluded_reviewers=excluded,actual_sound_review_sha256=PC.digest(actual_sound),decode_sha256=PC.digest(q),authority='CURRENT_EXACT_ACTUAL_AV_PLAYBACK_WORK_ORDER_ONLY',production_release=False,owner_release=False)

def observations(job,rows):
    E={u['id']:u for u in job['scope']['units']};seen={};fails=[];holds=[]
    need(type(rows) is list,'invalid actual mixed-master review roster')
    for o in rows:
        PC.keys(o,'id scope_sha256 master decoded method rate frames samples examined verdict observations defects','actual mixed-master review')
        id=o['id'];need(id in E and id not in seen,'foreign/duplicate actual playback review unit');u=E[id]
        need(o['master']==job['inputs']['master'] and o['decoded']==job['inputs']['decoded'] and all(o[k]==u[k] for k in ('scope_sha256','rate','frames','samples')),'foreign mixed-master/decoded/rate/frame/sample review')
        need(o['method']==METHOD and o['examined'] is True and o['verdict'] in ('PASS','FAIL','NEEDS REVIEW') and set(o['observations'])==set(u['checks']) and all(isinstance(x,str) and len(x.strip())>=20 for x in o['observations'].values()),'actual complete audiovisual playback observations required')
        need(isinstance(o['defects'],list) and (o['verdict']!='PASS' or not o['defects']) and (o['verdict']!='FAIL' or o['defects']),'actual audiovisual defect/verdict mismatch')
        for z in o['defects']:
            PC.keys(z,'frame sample category observed','actual audiovisual defect');need(type(z['frame']) is type(z['sample']) is int and u['frames'][0]<=z['frame']<u['frames'][1] and u['samples'][0]<=z['sample']<u['samples'][1] and z['frame']==z['sample']*u['rate']//48000 and z['category'] in u['checks'] and isinstance(z['observed'],str) and z['observed'].strip(),'defect outside exact reviewed audiovisual unit')
        if o['verdict']=='FAIL':fails.append(id)
        elif o['verdict']=='NEEDS REVIEW':holds.append(id)
        seen[id]=o
    return dict(covered=len(seen),required=len(E),failures=sorted(fails),holds=sorted(holds),missing=sorted(set(E)-set(seen)),observations_sha256=PC.digest([seen[k] for k in sorted(seen)]))

def reviewed(m,ji,job):
    need(m.trust.resolve()==SG.PINNED.resolve(),'actual independent audiovisual reviewer requires production pinned trust')
    v=m.verdict(ji,HUMAN,HUMAN_RULE);wait(v is not None,'current independent actual audiovisual playback review missing')
    need(v['verdict'] in ('PASS','FAIL','NEEDS REVIEW') and not m._signed(v,'reviewer',action='verdict',i=ji,gate=HUMAN,rule_version=HUMAN_RULE,finding='',decision=v['verdict'],evidence=v['evidence']),'stale/foreign signed audiovisual reviewer evidence')
    e=REVIEWERS.get(v['by']);wait(e is not None,'actual independently qualified audiovisual reviewer not enrolled')
    need(set(e)=={'key_id','qualification_sha256','method'} and e['key_id']==v['key_id'] and PC.hx(e['qualification_sha256']) and e['method']==METHOD,'foreign actual audiovisual reviewer qualification')
    from studio.art_terminal_verifier import read
    need(read(m.trust/'roles.json').get(v['by'])=='reviewer' and not any(v['by']==x['principal'] or v['key_id']==x['key_id'] for x in job['excluded_reviewers']),'audiovisual reviewer must be independent of source owner and prior actual visual/sound reviewer')
    rows=[]
    for z in v['evidence']:
        keys={'rule','verdict','observed','observation'}|({'finding'} if z['verdict'] in ('FAIL','NEEDS REVIEW') else set())
        need(type(z) is dict and set(z)==keys and z['rule']==HUMAN and z['verdict']==z['observation']['verdict'],'foreign signed audiovisual finding')
        rows.append(z['observation'])
    result=observations(job,rows)
    if result['failures']:raise PC.Invalid('independently observed actual audiovisual playback defects: '+','.join(result['failures'][:5]))
    wait(not result['holds'] and not result['missing'] and v['verdict']=='PASS','actual audiovisual playback review incomplete/uncertain')
    return dict(**result,principal=v['by'],key_id=v['key_id'],event=v['event'],qualification_sha256=e['qualification_sha256'],evidence_sha256=PC.digest(v['evidence']))

def declared_for(c,m,id,mode):
    o=HA.require_read_scope(m,c.project,id,WORKER,mode);need(o==declaration(mode,id,o['fps']),'foreign exact signed playback declaration');return o

def derive_job(c,m,rec,selected,guards,o):
    g=roles(rec,selected,JOB);need(all(rec[i][1]['kind']=='code' for i in guards),'foreign private playback guard')
    # Scope before exact private reads; the caller has already fenced this
    # stage and prior actual master/decoded artifact scope is checked here too.
    for k,mode in [('master',PM.MASTER),('decoded',PM.DECODED),('intent',PM.INTENT)]:need(PM.declared_for(c,m,g[k],mode)['fps']==o['fps'],'foreign actual prior master rate')
    HA.require_read_scope(m,c.project,g['visual'],B.WORKER,B.RENDERED)
    HA.require_read_scope(m,c.project,g['visual_review'],VS.WORKER,VS.REVIEW)
    PC.approved(c,m,[*selected,*guards]);B.live_gate(m,rec,g['decoded'],PM.DECODE_GATE,PM.RULES,['OPM-03']);B.live_gate(m,rec,g['visual'], 'scene-rendered',B.RULES,['OPS-03']);need(VS.guard_id(m,rec[g['visual']][1])==g['visual_review'],'foreign independent whole-visual review')
    d,inte,v,vr,plan,motion,shots,sound,audio=[RPV.jd(rec,g[k]) for k in ('decoded','intent','visual','visual_review','plan','motion','shots','sound_plan','audio_intent')]
    j=vr['job']['id'];need(j in m._upstream(g['visual_review']) and vr['job']==PC.pin(rec[j][1]) and g['plan'] in PC.selected(rec[j][1]),'original source plan not exact independent visual review input')
    need(g['audio_intent'] in m._upstream(g['sound_master']) and g['sound_plan'] in m._upstream(g['sound_master']),'foreign exact current sound plan/audio intent selected lineage')
    nar=RPV.jd(rec,g['narration']) if 'narration' in g else None
    if nar:need(g['narration'] in m._upstream(g['sound_master']),'foreign original spoken narration selected ancestry')
    need(m.source_ok(),'current exact owner source authority missing')
    source=m.d['source'];excluded=[dict(principal=source['by'],key_id=source['key_id']),dict(principal=vr['coverage']['reviewer'],key_id=vr['coverage']['key_id'])]
    # Independent playback cannot be its own original listening reviewer.
    actual_sound=actual_sound_review(m,rec,d,g['sound_master'],sound)
    listener=actual_sound['listener'];excluded.append(dict(principal=listener['signer'],key_id=listener['key_id']))
    ex=[dict(principal=p,key_id=k) for p,k in sorted({(x['principal'],x['key_id']) for x in excluded})]
    refs={k:PC.pin(rec[i][1]) for k,i in g.items()}
    return build_job(o['fps'],refs,d,inte,v,vr,plan,motion,shots,sound,audio,nar,PC.digest(source),ex,actual_sound)

def derive(c,m,rec,selected,guards,o,mode):
    MA.active(mode)
    if mode==JOB:return derive_job(c,m,rec,selected,guards,o)
    g=roles(rec,selected,mode);need(all(rec[i][1]['kind']=='code' for i in guards),'private playback guards must be code only')
    ji=g['job'];a=rec[ji][1];jo=declared_for(c,m,ji,JOB);need(jo['fps']==o['fps'],'foreign playback job rate')
    for k,prior in [('master',PM.MASTER),('decoded',PM.DECODED)]:need(PM.declared_for(c,m,g[k],prior)['fps']==o['fps'],'foreign exact current mixed master rate')
    PC.approved(c,m,[*selected,*guards]);job=derive_job(c,m,rec,PC.selected(a),PC.guarded(a),jo)
    need(PC.same(job,RPV.jd(rec,ji)) and all(job['inputs'][k]==PC.pin(rec[g[k]][1]) for k in ('master','decoded')),'stale or foreign actual playback job/master/decoded')
    review=dict(format=RULES,kind=REVIEW,job=PC.pin(a),master=job['inputs']['master'],decoded=job['inputs']['decoded'],rate=[o['fps'],1],scope_sha256=PC.digest(job['scope']),source_grant_sha256=job['source_grant_sha256'],coverage=reviewed(m,ji,job),authority='CURRENT_INDEPENDENT_ACTUAL_AV_PLAYBACK_ATTESTATION_ONLY',production_release=False,owner_release=False)
    if mode==REVIEW:return review
    ri=g['review'];need(declared_for(c,m,ri,REVIEW)['fps']==o['fps'] and PC.same(review,RPV.jd(rec,ri)),'foreign or stale actual independently reviewed playback')
    B.live_gate(m,rec,ri,GATES[REVIEW],RULES,[RULE[REVIEW]])
    return dict(format=RULES,kind=OWNER_JOB,job=PC.pin(a),master=review['master'],decoded=review['decoded'],review=PC.pin(rec[ri][1]),rate=review['rate'],source_grant_sha256=review['source_grant_sha256'],scope_sha256=review['scope_sha256'],owner_questions=list(CHECKS),requested_decision='WATCH_AND_SIGN_EXACT_CURRENT_INTERNAL_MIXED_MASTER_ONLY',authority='OWNER_REVIEW_WORK_ORDER_NOT_OWNER_APPROVAL',owner_release=False,production_release=False)

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True and mode in MODES,'explicit future signed private actual audiovisual review scope required');MA.active(mode);MA.require(m,project,mode,declared);need(declared==declaration(mode,declared['id'],declared['fps']),'wrong exact playback output')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    d=derive(c,live,rec,selected,guards,declared,mode)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);raw=W.canon(d)+b'\n';need(len(raw)<=128*1024*1024,'bounded actual playback metadata');W.atomic_output(p,{declared['path']:raw});CW.snapshot_same(live,c,rec,selected,guards)
    need(W.sha((p/declared['path']).read_bytes())==W.sha(raw),'current audiovisual playback metadata changed')
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},owner_release=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind']
    def f(v,msg):return [dict(rule=RULE[mode],verdict=v,entity=c.id,unit='actual-audiovisual-playback',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=str(msg)[:300],expected='exact current OPM03 and independently signed actual full source audiovisual playback; owner work order not release',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        MA.active(mode);o=declared_for(c,c.m,c.id,mode);full=PC.exact(c.m,c,c.id);rec={i:r for i,r in full.items() if i!=c.id}
        d=derive(c,c.m,rec,PC.selected(a),PC.guarded(a),o,mode)
        need(not a['draft'] and PC.same(d,RPV.jd(full,c.id)) and PC.exact(c.m,c,c.id)==full,'actual current audiovisual playback record changed')
        return f('PASS','exact work order only' if mode==JOB else 'independent actual complete audiovisual playback review only' if mode==REVIEW else 'exact owner review preparation only, no signature or release')
    except (PC.Hold,HA.Hold,MA.Refused) as e:return f('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return f('FAIL',e)
REGISTRY=[dict(token='RULE',id=RULE[k],family='ordinary-prop-playback',department='final',purpose='exact current distinct internal mixed-master audiovisual playback and owner review preparation',applies_to=['studio'],inputs=list(BASE.values())+list(MODES),unit='actual-audiovisual-playback',tolerance='every native frame and PCM sample exact, source cues and independent reviewer scope; no generic release',tolerance_source='actual OPM03 independent decoded source, current approved visual/material/audio source, enrolled human playback reviewer',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independent mixed-master reviewer and private authorized OPM03 media unavailable',faults=['f_ordinary_prop_playback:test_wrong_roles','f_ordinary_prop_playback:test_coverage_and_fault','f_ordinary_prop_playback:test_no_scope','f_ordinary_prop_playback:test_exact_prior_sound_listener_and_approved_cues','f_ordinary_prop_playback:test_current_signed_listener_resolution_not_generic_owner']) for k in MODES]
