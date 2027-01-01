"""Non-draft source-root narrator request + actual independent original proof.

No reuse of diagnostic narration authority or relabelled scene drafts. A new
review must be signed over the exact current request, original audio and
source grant. Actual PCM reads are future signed private scope only. No audio
generation, editing, slicing, playback, ASR, mix or release.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from narration import chapter_scene_timing as T,scene_narration_record as R,scene_narration_review as G,source_review as SR
from series import chapter_scene_asset_source as C,chapter_coverage_record as CV
from plan import chapter_scene_intrinsic_metric_work as M
from finish import production_cels as PC,production_cel_worker as CW,sound_master as SM
from studio import signer as SG,media_authority as MA,role_output as RO
from studio.reader_attestation import principal_identity
from studio.source_review_identity import apart
from motion import worker as W
from world import precipitation_coordinator as TREE
WORKER='narration/chapter_scene_narration_record.py'
REQUEST='chapter-scene-narration-timing-request';NARRATOR='approved-chapter-scene-narration-timing';MODES=(REQUEST,NARRATOR)
REVIEW='chapter-scene-narration-independent-review';REVIEW_RULES=REVIEW+'-1';AUDIO=G.AUDIO
VERSION='chapter-scene-narration-timing-review-1'
need=PC.need
def rules(mode):
    need(mode in MODES,'unknown global original narrator mode')
    return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid global narrator mode/identity')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def roles(mode,kinds):
    if mode==REQUEST:return Counter(kinds)==Counter({C.WORK:1,'audio-intent':1,R.SOURCE:1})
    return mode==NARRATOR and Counter(kinds)==Counter({REQUEST:1,AUDIO:1})
def pin_shape(p,k):
    need(type(p) is dict and set(p)=={'id','kind','version','fp','sha256'} and p['kind']==k and PC.AD.ident(p['id']) and type(p['version']) is int and p['version']>0 and W.ishex(p['fp']) and W.ishex(p['sha256']),'invalid exact current global narrator role pin')
    return p

def source_scope(q,S,RD,work,wp,intent,md,ip,mp,event,source_scope_sha,crosswalk):
    for p,k in ((wp,C.WORK),(ip,'audio-intent'),(mp,R.SOURCE)):pin_shape(p,k)
    need(type(event) is str and event and W.ishex(source_scope_sha),'current source grant required')
    need(work['scene_scope']==C.source_scope(q,S,RD) and work['jobs']==C.jobs(work['scene_scope']) and work['source_event']==event,'foreign canonical chapter source work')
    need(intent.get('format')=='audio-intent-1' and intent.get('narration')=='spoken' and intent.get('effects') is True and intent.get('source_speech','narrator_only')=='narrator_only','exact narrator-only chapter audio intent required')
    # Do not let narration treatment stand in for unresolved source character speech.
    need(not any(e.get('verb')=='speak' for e in RD['events']),'chapter source character speech needs separate exact quote/speaker disposition')
    d=T.fit(q,S,RD,md['text'],md['alignment'])
    need(crosswalk['source_plan_sha256']==T.request(q,S,RD)[0]['source_plan_sha256'],'foreign canonical chapter source coverage plan')
    return dict(format=rules(REQUEST),authority='CANONICAL_CHAPTER_TIMING_REQUEST_NO_AUDIO_OR_READER_APPROVAL',work=wp,source=work['source'],reading=work['reading'],global_audio_intent=ip,original_metadata=mp,source_event=event,source_scope_sha256=source_scope_sha,source_panel_crosswalk_sha256=W.sha(W.canon(crosswalk)),timing=d,source_metadata=md,review_scope=d['independent_review_scope'],actual_pcm_verified=False,independent_review_verified=False,production_release=False)

def reviewer_row(req,reqpin,audiopin,text,pcm,review,speaker):
    pin_shape(reqpin,REQUEST);pin_shape(audiopin,AUDIO)
    need(req['format']==rules(REQUEST) and req['actual_pcm_verified'] is False and req['independent_review_verified'] is False,'current chapter timing review request only')
    G.measurement(req['review_scope'],pcm)
    need(req['review_scope']==req['timing']['independent_review_scope'] and audiopin['sha256']==req['review_scope']['input_sha256']['audio'] and W.sha(text.encode())==req['review_scope']['input_sha256']['text'],'stale exact narrator source/clock')
    need(type(speaker) is dict and set(speaker)=={'decision','observed'} and speaker['decision']=='INDEPENDENTLY_CONFIRMED_NON_DIEGETIC_NARRATOR_ONLY','explicit independent narrator treatment required')
    SR.statement(speaker['observed']);w=T.validate_review(req['timing'],text,review)
    return dict(rule='CHAPTER-NARRATOR-WITNESS-01',verdict='PASS',observed='Independent original narrator listening, exact source meaning and word-gap clock; no metric, visual, physical or mix approval.',witness=dict(format=REVIEW_RULES,request=reqpin,original_audio=audiopin,source_event=req['source_event'],source_scope_sha256=req['source_scope_sha256'],timing_sha256=req['timing']['timing_sha256'],source_panel_crosswalk_sha256=req['source_panel_crosswalk_sha256'],original_pcm=pcm,word_gap_source_meaning=w,speaker_treatment=speaker))

def independent(m,i,expected):
    v=m.verdict(i,REVIEW,REVIEW_RULES)
    need(v is not None and v['verdict']=='PASS' and v['evidence']==[expected],'missing exact independent current original narrator review')
    need(Path(m.trust).resolve()==Path(SG.PINNED).resolve(),'live original narrator review requires enrolled pinned trust')
    owner=m.d['source'];need(principal_identity(v.get('by')) and principal_identity(owner.get('by')) and principal_identity(v['by'])!=principal_identity(owner['by']),'source owner cannot independently review own original narrator')
    apart(v.get('key_id'),owner.get('key_id'))
    args=dict(action='verdict',i=i,gate=REVIEW,rule_version=REVIEW_RULES,finding='',decision='PASS',evidence=v['evidence'])
    need(not m._signed(v,'reviewer',**args),'invalid/stale independent original narrator signature')
    facts=m._facts(who=v['by'],key=v['key_id'],event=v['event'],time=v['time'],**args)
    need(SG.verify(facts,v['sig'],m.trust,'reviewer')=='reviewer','current enrolled independent reviewer required')
    live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d and live.source_ok(),'source/reviewer changed during exact narrator review')
    return v

def proof(req,reqpin,audiopin,text,pcm,review,speaker,identity):
    expected=reviewer_row(req,reqpin,audiopin,text,pcm,review,speaker)
    need(type(identity) is dict and set(identity)=={'event','by','key_id','evidence_sha256'} and identity['evidence_sha256']==W.sha(W.canon(expected)) and all(type(v) is str and v for v in identity.values()),'foreign independent chapter timing evidence')
    return dict(format=rules(NARRATOR),authority='CURRENT_CHAPTER_ORIGINAL_NARRATOR_CLOCK_ONLY_NO_METRIC_OR_RELEASE',request=reqpin,original_audio=audiopin,work=req['work'],source=req['source'],reading=req['reading'],source_event=req['source_event'],source_scope_sha256=req['source_scope_sha256'],original_metadata=req['original_metadata'],global_audio_intent=req['global_audio_intent'],source_panel_crosswalk_sha256=req['source_panel_crosswalk_sha256'],timing=req['timing'],source_metadata=req['source_metadata'],original_pcm=pcm,independent_review=identity,reviewed_global_original_clock=True,actual_pcm_identity_replayed=True,visual_carry=[x for x in review['source_dispositions'] if x['decision']=='VISUAL_CARRY_REQUIRED'],metric_geometry_reapproval_required=True,actual_mix_verified=False,production_release=False)

def declared_scope(project,mode,o,s,g,rec):
    need(RO.matches(o,declaration(mode,o['id'])),'wrong exact original narrator production declaration')
    ids=[i for i in s if rec[i][1]['kind']!='code']
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,mode] and st.get('makes')==[o]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['inputs']==ids and not hits[0].get('guard_inputs') and not any(rec[i][1]['kind']!='code' for i in g) and roles(mode,[rec[i][1]['kind'] for i in ids]),'exact nondraft global narrator selected roles required')
    if mode==NARRATOR:need([rec[i][1]['kind'] for i in ids]==[REQUEST,AUDIO],'original narrator request must precede exact given audio in selected stage')
    return hits[0]
def derive(m,c,rec,s,g,mode,declared):
    from gateset import Ctx
    MA.active(mode);MA.require(m,c.project,mode,declared);declared_scope(c.project,mode,declared,s,g,rec)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(m.source_ok() and all(not a['draft'] for _,a in rec.values()),'current source-only nondraft ancestry required')
    pin=lambda i:PC.pin(rec[i][1]);read=lambda i:W.exact_json(rec[i][0].read_bytes(),'current source metadata')
    PC.approved(c,m,ids)
    if mode==REQUEST:
        by={rec[i][1]['kind']:i for i in ids};wi,ai,mi=[by[k] for k in (C.WORK,'audio-intent',R.SOURCE)]
        with MA.stage_scope(m,c.project,C.WORK,C.declaration(C.WORK,wi)):
            PC.wait([x['verdict'] for x in C.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi))]==['PASS'],'current canonical chapter source and independently compared work held')
        MA.active(mode);work=read(wi)
        need(work['source_event']==m.d['source']['event'],'stale chapter source grant')
        for k in ('source','chapter_record','normalized','reading','research'):
            p=work[k];need(p['id'] in m._upstream(wi) and pin(p['id'])==p,'foreign exact chapter source ancestry '+k)
        q,ctx=CV.registered_context(m,c.root,c.project,work['chapter_record']['id'],work['source']['id'])
        S=read(work['normalized']['id']);rd=read(work['reading']['id']);crosswalk=M.coverage(q,ctx,S,rd)
        need([i for i,a in m.d['artifacts'].items() if a['kind']=='audio-intent']==[ai] and not PC.selected(rec[ai][1]) and not PC.guarded(rec[ai][1]),'exact given global narrator intent required')
        from gates import voice
        F=voice.intent(Ctx(c.root,c.project,rec[ai][0],m=m,id=ai));need(F and F[0]['rule']=='NAR-01' and F[0]['verdict']=='PASS','original audio intent refused')
        md=R.source_doc(c,m,rec,mi)
        # Actual registered source may not use the legacy diagnostic alignment
        # metadata-only request hash. Require the full allocation/source/word
        # original bytes, independently matching this canonical chapter.
        T.verify_alignment_plan(T.request(q,S,rd)[1],md['alignment'],md['text'],require_actual=True)
        return source_scope(q,S,rd,work,pin(wi),read(ai),md,pin(ai),pin(mi),m.d['source']['event'],W.sha(W.canon(m.source_scope())),crosswalk)
    qi,ai=ids;Q=read(qi);need(Q['source_event']==m.d['source']['event'] and Q['source_scope_sha256']==W.sha(W.canon(m.source_scope())),'stale current chapter source grant')
    with MA.stage_scope(m,c.project,REQUEST,declaration(REQUEST,qi)):
        F=gate(Ctx(c.root,c.project,rec[qi][0],m=m,id=qi));PC.wait([(x['rule'],x['verdict']) for x in F]==[('CNTR-01','PASS')],'canonical timing request replay held')
    MA.active(mode)
    for k in ('work','global_audio_intent','original_metadata'):
        need(Q[k]==pin(Q[k]['id']) and Q[k]['id'] in PC.selected(rec[qi][1]),'foreign chapter timing request ancestry')
    md=R.source_doc(c,m,rec,Q['original_metadata']['id']);v=m.verdict(qi,REVIEW,REVIEW_RULES)
    need(v is not None and v['verdict']=='PASS' and len(v['evidence'])==1,'current independent narrator review missing')
    w=v['evidence'][0]['witness'];expected=reviewer_row(Q,pin(qi),pin(ai),md['text'],w['original_pcm'],w['word_gap_source_meaning']['review'],w['speaker_treatment'])
    v=independent(m,qi,expected)
    a=rec[ai][1];need(a['kind']==AUDIO and not a['draft'] and not PC.selected(a) and not PC.guarded(a) and a.get('draws') is None and [i for i,b in m.d['artifacts'].items() if b['kind']==AUDIO]==[ai],'exact one given original narrator audio only')
    hits=[st for st in c.project['stages'] if st.get('kind')==AUDIO and not st.get('diagnostic') and not set(st)&{'run','makes','inputs','guard_inputs'} and not st.get('needs')]
    need(len(hits)==1 and len(hits[0].get('files',[]))==1,'one declared original audio source required')
    f=Path(hits[0]['files'][0]);need(ai==AUDIO+':'+f.stem and (Path(c.root)/f).resolve()==rec[ai][0] and any(x['id']==ai and all(x[k]==a[k] for k in ('kind','version','fp','sha256')) for x in m.source_scope()['inputs']),'original narrator outside exact approved given source')
    MA.active(mode);pcm=G.measurement(Q['review_scope'],SR.pcm_proof(SM.read(rec[ai][0],a['sha256'])));need(pcm==w['original_pcm'],'actual original PCM differs from independent review')
    ev={k:v[k] for k in ('event','by','key_id')}|{'evidence_sha256':W.sha(W.canon(expected))}
    MA.active(mode);return proof(Q,pin(qi),pin(ai),md['text'],pcm,w['word_gap_source_meaning']['review'],w['speaker_treatment'],ev)

def preflight(m,project,mode,declared,selected):
    MA.active(mode);MA.require(m,project,mode,declared)
    A=m.d['artifacts'];ids=[i for i in selected if A[i]['kind']!='code']
    need(roles(mode,[A[i]['kind'] for i in ids]) and all(not A[i]['draft'] for i in ids),'wrong non-draft current global narrator roles')
    if mode==NARRATOR:
        need([A[i]['kind'] for i in ids]==[REQUEST,AUDIO],'original narrator requires request first, given audio second')
        qi,ai=ids;q=m.verdict(qi,REVIEW,REVIEW_RULES)
        PC.wait(q is not None and q['verdict']=='PASS' and len(q['evidence'])==1,'independent original narrator review is required before original audio access')
        # Validate current signature and reconstruct reviewer scope from immutable
        # metadata before selected_tree can open/hash the original audio.
        req=W.exact_json(SM.read(m.file(qi),A[qi]['sha256']),'current chapter narration request')
        mi=req['original_metadata']['id'];need(mi in PC.selected(A[qi]) and A[mi]['kind']==R.SOURCE and PC.pin(A[mi])==req['original_metadata'],'foreign selected narrator metadata')
        md=W.exact_json(SM.read(m.file(mi),A[mi]['sha256']),'current original narrator metadata')
        w=q['evidence'][0]['witness'];expected=reviewer_row(req,PC.pin(A[qi]),PC.pin(A[ai]),md['text'],w['original_pcm'],w['word_gap_source_meaning']['review'],w['speaker_treatment'])
        independent(m,qi,expected)
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'separate signed private original narrator source read scope required')
    preflight(m,project,mode,declared,selected)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards)
    d=derive(live,c,rec,selected,guards,mode,declared);raw=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d==live.d,'original narrator source/review ancestry changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'original narrator metadata bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(mode,False,declared,raw,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='CNTR-01' if mode==REQUEST else 'CNTR-02'
    def row(v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current source-bound original narrator scope, new independent actual audio review and no mix/release',evidence=dict(kind='measured',source='current original source and exact independently signed original narrator replay',checker=WORKER,checker_version=rules(mode),artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(mode in MODES and not a['draft'],'new approved original narrator role required, not diagnostic relabel')
        o=declaration(mode,c.id);s=PC.selected(a);g=PC.guarded(a);preflight(c.m,c.project,mode,o,s)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale original narrator metadata')
        st=declared_scope(c.project,mode,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign original narrator metadata path')
        d=derive(m,c,rec,s,g,mode,o);need(c.file.read_bytes()==W.canon(d)+b'\n','original narrator differs from independent current replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'original narrator ancestry/review changed')
        return [row('PASS','exact canonical chapter local retime candidate only; separate independent listening and source review required' if mode==REQUEST else 'actual independent chapter narrator review and exact PCM identity; current retimed metric/visual proof still owed')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id=i,family='scene-narration',department='sound',purpose=p,applies_to=['studio'],inputs=[REQUEST,AUDIO,'story-source','story-reading','audio-intent',R.SOURCE],unit='artifact',tolerance='exact canonical source, same current grant and complete word/gap source identity',tolerance_source='independent source reader, actual original PCM and separately enrolled independent narrator reviewer',severity='blocking',checker=WORKER+':gate',token='rule',controls=[],no_control_reason='live source/PCM and enrolled independent reviewer unavailable; pure metadata/control checks only',faults=['global_narrator_production:test_two_source_requests','global_narrator_production:test_no_scope']) for i,p in [('GNR-01','current original source-scope narrator request'),('GNR-02','exact independently approved original narrator identity only')]]

REGISTRY=[dict(id=i,family='chapter-scene-narration',department='sound',purpose=purpose,applies_to=['studio'],inputs=kinds,unit='artifact',tolerance='exact current canonical chapter source, independently aligned original narrator and scene-local clock; no physical or mix authority',tolerance_source='current canonical source gate, independent original PCM/source review and actual word-gap measured clock',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual authorized original PCM and enrolled independent listening reviewer not available; inert metadata controls do not prove actual audio',faults=['chapter_scene_narration_record:test_no_private_scope','chapter_scene_narration_record:test_exact_review_scope_rejects_foreign_word_or_audio','chapter_scene_timing:test_actual_alignment_adapter_canonical_continuation_and_silence','chapter_scene_timing:test_independent_explicit_visual_timing_review_required']) for i,purpose,kinds in [('CNTR-01','canonical chapter local timing candidate before metric staging',[C.WORK,'audio-intent',R.SOURCE,REQUEST]),('CNTR-02','exact independent original narrator review and PCM clock only',[REQUEST,AUDIO,NARRATOR])]]

def live_schedule(m,c,rec,i,workpin,q,S,RD):
    """Current exact registered timing admission. Replays original audio only
    under its separately authorized private stage scope."""
    from gateset import Ctx
    need(i in rec and rec[i][1]['kind']==NARRATOR and rec[i][1]['draft'] is False,'exact nondraft approved chapter timing only')
    with MA.stage_scope(m,c.project,NARRATOR,declaration(NARRATOR,i)):
        PC.wait([(x['rule'],x['verdict']) for x in gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i))]==[('CNTR-02','PASS')],'current independently reviewed original measured chapter narrator gate refused')
        d=W.exact_json(rec[i][0].read_bytes(),'current approved chapter timing')
        need(d['work']==workpin and d['source_event']==m.d['source']['event'] and PC.pin(rec[i][1])['sha256']==W.sha(rec[i][0].read_bytes()),'foreign approved chapter timing scope')
        return d,T.schedule_from_reviewed(q,S,RD,d)
