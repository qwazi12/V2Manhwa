"""Non-draft source-root narrator request + actual independent original proof.

No reuse of diagnostic narration authority or relabelled scene drafts. A new
review must be signed over the exact current request, original audio and
source grant. Actual PCM reads are future signed private scope only. No audio
generation, editing, slicing, playback, ASR, mix or release.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from narration import scene_narration_projection as P,scene_narration_pre_native as PN,scene_narration_record as R,scene_narration_review as G,scene_local_timing as L,source_review as SR,source_dialogue_work as SD
from plan import story_scene_assembly as SA,story_scene_jobs as J,story_scene_join as JOIN
from finish import production_cels as PC,production_cel_worker as CW,sound_master as SM
from studio import signer as SG,media_authority as MA,role_output as RO
from studio.reader_attestation import principal_identity
from studio.source_review_identity import apart
from motion import scene_runtime as RT,worker as W
from world import precipitation_coordinator as TREE
WORKER='narration/global_narrator_production.py'
REQUEST='approved-global-narrator-request';NARRATOR='approved-global-original-narrator';MODES=(REQUEST,NARRATOR)
REVIEW='approved-global-narrator-independent-review';REVIEW_RULES=REVIEW+'-1';AUDIO=G.AUDIO
VERSION='global-original-narrator-module-1'
need=PC.need
def rules(mode):
    need(mode in MODES,'unknown global original narrator mode')
    return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid global narrator mode/identity')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def roles(mode,kinds):
    if mode==REQUEST:return Counter(kinds)==Counter({'story-source':1,'story-reading':1,'audio-intent':1,R.SOURCE:1})
    return mode==NARRATOR and Counter(kinds)==Counter({REQUEST:1,AUDIO:1})
def pin_shape(p,k):
    need(type(p) is dict and set(p)=={'id','kind','version','fp','sha256'} and p['kind']==k and PC.AD.ident(p['id']) and type(p['version']) is int and p['version']>0 and W.ishex(p['fp']) and W.ishex(p['sha256']),'invalid exact current global narrator role pin')
    return p

def source_scope(src,rd,intent,metadata,sp,rp,ip,mp,event,source_scope_sha):
    """Pure canonical whole-source projection; no reviewer authority."""
    for p,k in ((sp,'story-source'),(rp,'story-reading'),(ip,'audio-intent'),(mp,R.SOURCE)):pin_shape(p,k)
    need(type(event) is str and event and W.ishex(source_scope_sha),'missing current original source grant identity')
    assembly=SA.compile(src,rd);jobs=J.compile(src,rd,assembly);join=JOIN.compile(src,rd,assembly,jobs)
    source=PN.requirements(src,rd,assembly,jobs,join,metadata,intent);Q=source['review_scope']
    need(source['source_quote_ownership_complete'] is True and source['source_dialogue_review_scope']['source_identity_complete'] is True and source['source_dialogue_review_scope']['source_timing_relation_identity_complete'] is True,'unresolved source speaker/quote/recipient/timing relation identity')
    need(not Q['gap_ownership']['missing_local_source_fragments'],'original narrator gap without explicit source local ownership remains held')
    return dict(format=rules(REQUEST),authority='CURRENT_SOURCE_GLOBAL_NARRATOR_REVIEW_REQUEST_ONLY',source=sp,reading=rp,global_audio_intent=ip,original_metadata=mp,source_event=event,source_scope_sha256=source_scope_sha,source_sha256=src['sha256'],reading_sha256=join['reading_sha256'],join_sha256=join['join_sha256'],global_samples=[0,Q['total_samples']],review_scope=Q,source_dialogue_review_scope=source['source_dialogue_review_scope'],scenes=source['scenes'],review_required=REVIEW,actual_original_pcm_verified=False,independent_review_verified=False,actual_mix_verified=False,production_release=False)

def reviewer_row(req,reqpin,audiopin,text,pcm,review,speaker):
    pin_shape(reqpin,REQUEST);pin_shape(audiopin,AUDIO)
    need(req['format']==rules(REQUEST) and req['authority']=='CURRENT_SOURCE_GLOBAL_NARRATOR_REVIEW_REQUEST_ONLY' and req['independent_review_verified'] is False and req['actual_original_pcm_verified'] is False,'not exact new original narrator request')
    Q=req['review_scope'];G.measurement(Q,pcm)
    need(audiopin['sha256']==Q['input_sha256']['audio'] and W.sha(text.encode())==Q['input_sha256']['text'],'foreign original audio/transcript')
    need(type(speaker) is dict and set(speaker)=={'decision','observed'} and speaker['decision']=='INDEPENDENTLY_CONFIRMED_NON_DIEGETIC_NARRATOR_ONLY','independent original narrator identity and treatment required')
    SR.statement(speaker['observed']);w=P.review_scope(Q,text,review)
    return dict(rule='GLOBAL-NARRATOR-WITNESS-01',verdict='PASS',observed='Independent original byte-bound narrator listening, exact words/gaps, complete source meaning and non-diegetic speaker treatment; no mix or release.',witness=dict(format=REVIEW_RULES,request=reqpin,original_audio=audiopin,source_event=req['source_event'],source_scope_sha256=req['source_scope_sha256'],source=req['source'],reading=req['reading'],global_audio_intent=req['global_audio_intent'],original_metadata=req['original_metadata'],original_pcm=pcm,word_gap_source_meaning=w,speaker_treatment=speaker,source_dialogue_review_scope=req['source_dialogue_review_scope']))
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

def proof(req,reqpin,audiopin,src,rd,intent,metadata,pcm,review,speaker,review_identity):
    """Pure expected output for current approved independent evidence.
    Caller must authenticate review and actual source PCM independently."""
    exact=source_scope(src,rd,intent,metadata,req['source'],req['reading'],req['global_audio_intent'],req['original_metadata'],req['source_event'],req['source_scope_sha256'])
    need(req==exact,'original narrator request differs from canonical whole-source replay')
    expected=reviewer_row(req,reqpin,audiopin,metadata['text'],pcm,review,speaker);w=expected['witness']['word_gap_source_meaning']
    need(type(review_identity) is dict and set(review_identity)=={'event','by','key_id','evidence_sha256'} and review_identity['evidence_sha256']==W.sha(W.canon(expected)),'foreign original narrator review evidence digest')
    for k in ('event','by','key_id'):need(type(review_identity[k]) is str and review_identity[k],'invalid exact review identity')
    a=SA.compile(src,rd);j=J.compile(src,rd,a);join=JOIN.compile(src,rd,a,j)
    projection=L.source_projection(src,rd,a,j,join,req['review_scope'],metadata['alignment'],metadata['text'],w,intent)
    need(projection['gap_ownership']==req['review_scope']['gap_ownership'],'original narrator partition or source gap ownership changed')
    return dict(format=rules(NARRATOR),authority='CURRENT_APPROVED_ORIGINAL_GLOBAL_NARRATOR_ONLY_NO_MIX_OR_RELEASE',request=reqpin,original_audio=audiopin,source=req['source'],reading=req['reading'],global_audio_intent=req['global_audio_intent'],original_metadata=req['original_metadata'],source_event=req['source_event'],source_scope_sha256=req['source_scope_sha256'],join_sha256=req['join_sha256'],global_samples=req['global_samples'],original_pcm=pcm,independent_review=review_identity,projection=projection,source_dialogue_review_scope=req['source_dialogue_review_scope'],retimed=False,actual_mix_verified=False,production_release=False)

def declared_scope(project,mode,o,s,g,rec):
    need(RO.matches(o,declaration(mode,o['id'])),'wrong exact original narrator production declaration')
    ids=[i for i in s if rec[i][1]['kind']!='code']
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,mode] and st.get('makes')==[o]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['inputs']==ids and not hits[0].get('guard_inputs') and not any(rec[i][1]['kind']!='code' for i in g) and roles(mode,[rec[i][1]['kind'] for i in ids]),'exact nondraft global narrator selected roles required')
    if mode==NARRATOR:need([rec[i][1]['kind'] for i in ids]==[REQUEST,AUDIO],'original narrator request must precede exact given audio in selected stage')
    return hits[0]
def derive(m,c,rec,s,g,mode,declared):
    MA.active(mode);MA.require(m,c.project,mode,declared);declared_scope(c.project,mode,declared,s,g,rec)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(m.source_ok() and all(not a['draft'] for _,a in rec.values()),'current approved original source only, no diagnostic ancestor')
    pin=lambda i:RT.pin(rec,i);read=lambda i:RT.read(rec,i)
    PC.approved(c,m,ids)
    if mode==REQUEST:
        by={rec[i][1]['kind']:i for i in ids};si,ri,ai,mi=[by[k] for k in ('story-source','story-reading','audio-intent',R.SOURCE)]
        need([i for i,a in m.d['artifacts'].items() if a['kind']=='audio-intent']==[ai] and not PC.selected(rec[ai][1]) and not PC.guarded(rec[ai][1]),'exact one original global audio-intent required')
        from gateset import Ctx
        from gates import voice
        F=voice.intent(Ctx(c.root,c.project,rec[ai][0],m=m,id=ai));need(F and F[0]['rule']=='NAR-01' and F[0]['verdict']=='PASS','original audio intent refused')
        md=R.source_doc(c,m,rec,mi)
        return source_scope(read(si),read(ri),read(ai),md,pin(si),pin(ri),pin(ai),pin(mi),m.d['source']['event'],W.sha(W.canon(m.source_scope())))
    qi,ai=ids;q=read(qi);need(q['source_event']==m.d['source']['event'] and q['source_scope_sha256']==W.sha(W.canon(m.source_scope())),'foreign current original source grant')
    from gateset import Ctx
    with MA.stage_scope(m,c.project,REQUEST,declaration(REQUEST,qi)):
        F=gate(Ctx(c.root,c.project,rec[qi][0],m=m,id=qi));PC.wait([(x['rule'],x['verdict']) for x in F]==[('GNR-01','PASS')],'exact independent original narrator request replay held')
    MA.active(mode)
    for k in ('source','reading','global_audio_intent','original_metadata'):need(q[k]==pin(q[k]['id']) and q[k]['id'] in PC.selected(rec[qi][1]),'foreign original narrator request selected source ancestry')
    md=R.source_doc(c,m,rec,q['original_metadata']['id']);v=m.verdict(qi,REVIEW,REVIEW_RULES)
    need(v is not None and v['verdict']=='PASS' and len(v['evidence'])==1,'independent current original narrator review missing; no PCM measurement')
    w=v['evidence'][0]['witness'];expected=reviewer_row(q,pin(qi),pin(ai),md['text'],w['original_pcm'],w['word_gap_source_meaning']['review'],w['speaker_treatment'])
    v=independent(m,qi,expected)
    a=rec[ai][1];need(a['kind']==AUDIO and not a['draft'] and not PC.selected(a) and not PC.guarded(a) and a.get('draws') is None and [i for i,b in m.d['artifacts'].items() if b['kind']==AUDIO]==[ai],'exact one given original narrator audio only')
    hits=[st for st in c.project['stages'] if st.get('kind')==AUDIO and not st.get('diagnostic') and not set(st)&{'run','makes','inputs','guard_inputs'} and not st.get('needs')]
    need(len(hits)==1 and len(hits[0].get('files',[]))==1,'one declared original audio source required')
    f=Path(hits[0]['files'][0]);need(ai==AUDIO+':'+f.stem and (Path(c.root)/f).resolve()==rec[ai][0] and any(x['id']==ai and all(x[k]==a[k] for k in ('kind','version','fp','sha256')) for x in m.source_scope()['inputs']),'original narrator outside exact approved given source')
    MA.active(mode);pcm=G.measurement(q['review_scope'],SR.pcm_proof(SM.read(rec[ai][0],a['sha256'])));need(pcm==w['original_pcm'],'actual original PCM differs from independent current review')
    ev={k:v[k] for k in ('event','by','key_id')}|{'evidence_sha256':W.sha(W.canon(expected))}
    MA.active(mode)
    return proof(q,pin(qi),pin(ai),read(q['source']['id']),read(q['reading']['id']),read(q['global_audio_intent']['id']),md,pcm,w['word_gap_source_meaning']['review'],w['speaker_treatment'],ev)

def preflight(m,project,mode,declared,selected):
    MA.active(mode);MA.require(m,project,mode,declared)
    A=m.d['artifacts'];ids=[i for i in selected if A[i]['kind']!='code']
    need(roles(mode,[A[i]['kind'] for i in ids]) and all(not A[i]['draft'] for i in ids),'wrong non-draft current global narrator roles')
    if mode==NARRATOR:
        need([A[i]['kind'] for i in ids]==[REQUEST,AUDIO],'original narrator requires request first, given audio second')
        q=m.verdict(ids[0],REVIEW,REVIEW_RULES)
        PC.wait(q is not None and q['verdict']=='PASS' and len(q['evidence'])==1,'independent original narrator review is required before original audio access')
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
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='GNR-01' if mode==REQUEST else 'GNR-02'
    def row(v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current source-bound original narrator scope, new independent actual audio review and no mix/release',evidence=dict(kind='measured',source='current original source and exact independently signed original narrator replay',checker=WORKER,checker_version=rules(mode),artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(mode in MODES and not a['draft'],'new approved original narrator role required, not diagnostic relabel')
        o=declaration(mode,c.id);s=PC.selected(a);g=PC.guarded(a);preflight(c.m,c.project,mode,o,s)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale original narrator metadata')
        st=declared_scope(c.project,mode,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign original narrator metadata path')
        d=derive(m,c,rec,s,g,mode,o);need(c.file.read_bytes()==W.canon(d)+b'\n','original narrator differs from independent current replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'original narrator ancestry/review changed')
        return [row('PASS','exact original source-only narrator request; separate actual independent review required' if mode==REQUEST else 'exact current independent original narrator review and PCM identity only; actual mix/release separate')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id=i,family='scene-narration',department='sound',purpose=p,applies_to=['studio'],inputs=[REQUEST,AUDIO,'story-source','story-reading','audio-intent',R.SOURCE],unit='artifact',tolerance='exact canonical source, same current grant and complete word/gap source identity',tolerance_source='independent source reader, actual original PCM and separately enrolled independent narrator reviewer',severity='blocking',checker=WORKER+':gate',token='rule',controls=[],no_control_reason='live source/PCM and enrolled independent reviewer unavailable; pure metadata/control checks only',faults=['global_narrator_production:test_two_source_requests','global_narrator_production:test_no_scope']) for i,p in [('GNR-01','current original source-scope narrator request'),('GNR-02','exact independently approved original narrator identity only')]]
