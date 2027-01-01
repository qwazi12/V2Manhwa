"""Future private exact global narration review successor.

Current typed scene requirements and their successor stay diagnostic drafts.
No signature creation, reviewer enrollment, ASR, synthesis, playback, mixer,
or audio output. Original audio inspection exists only inside a future
separately signed and currently active private source-read stage.
"""
from pathlib import Path
from fractions import Fraction
from manifest import Manifest
from narration import scene_narration_record as R,scene_narration_projection as P,source_review as SR,source_dialogue_work as SD
from finish import production_cels as PC,production_cel_worker as CW,sound_master as SM
from world import precipitation_coordinator as TREE
from studio import signer as SG,media_authority as MA,role_output as RO
from studio.reader_attestation import principal_identity
from studio.source_review_identity import apart
from motion import worker as W

WORKER='narration/scene_narration_review.py'
MODE=KIND='scene-narration-reviewed-global'
RULES=KIND+'-3'
REVIEW='scene-narration-independent-review'
AUDIO='narration-source-audio'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid reviewed global narrator identity')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    from narration import scene_narration_pre_native as PN
    return list(kinds) in ([R.KIND,AUDIO],[PN.KIND,AUDIO])
def requirement_module(kind):
    from narration import scene_narration_pre_native as PN
    need(kind in (R.KIND,PN.KIND),'foreign global narration requirements kind')
    return R if kind==R.KIND else PN

def measurement(Q,pcm):
    """Pure numeric contract. Supplied numbers do not prove original PCM."""
    need(type(pcm) is dict and set(pcm)=={'raw_sha256','pcm_sha256','channels','rate','width','samples_per_channel','duration'},'wrong original PCM measurement shape')
    need(pcm['raw_sha256']==Q['input_sha256']['audio'] and W.ishex(pcm['pcm_sha256']),'foreign original PCM digest')
    need(type(pcm['channels']) is int and pcm['channels'] in (1,2) and type(pcm['rate']) is int and pcm['rate']==48000 and type(pcm['width']) is int and pcm['width']==2,'expected native 48k PCM16 mono/stereo')
    n=pcm['samples_per_channel'];need(type(n) is int and 0<n<=SM.MAX_N and n==Q['total_samples'],'wrong exact original PCM sample count')
    d=pcm['duration'];need(type(d) is list and len(d)==2 and all(type(v) is int for v in d) and d[1]>0 and Fraction(*d)==Fraction(n,48000),'wrong original PCM duration')
    need(pcm['duration']==[Fraction(n,48000).numerator,Fraction(n,48000).denominator],'noncanonical original duration')
    return pcm

def current_dialogue_scope(requirements,kind):
    """Global complete source meaning review cannot cure quote ownership.
    Actual requirements gate independently replays these exact source bytes;
    this helper also refuses incomplete or contradictory metadata directly."""
    mod=requirement_module(kind);Q=requirements['review_scope']
    d=requirements if mod is R else requirements['source_only']
    scope=SD.review_scope(d['source_dialogue_work'])
    need(d['source_dialogue_review_scope']==scope and all(scope[k]==Q[k] for k in ('source_sha256','reading_sha256','join_sha256')),'foreign or altered source dialogue ownership scope')
    if mod is not R:need(d['source_quote_ownership_complete'] is scope['source_identity_complete'],'contradictory source quote ownership completeness')
    need(scope['source_identity_complete'] is True and scope['source_timing_relation_identity_complete'] is True,'source dialogue quote/speaker/addressee or timing relation OWNERSHIP HOLD; resolve independent source before complete narrator meaning review')
    return scope

def reviewer_row(requirements,req_pin,audio_pin,text,pcm,review,speaker):
    """Unsigned exact review template; no authority or key access.

    Confirmation of words and gaps must come from actual listening and
    source/meaning review of these original bytes. Non-diegetic narrator
    only; source character speech/viseme/native acting remains separate.
    """
    Q=requirements['review_scope'];measurement(Q,pcm)
    need(type(text) is str and W.sha(text.encode())==Q['input_sha256']['text'],'foreign original transcript text')
    for pin in (req_pin,audio_pin):
        need(type(pin) is dict and set(pin)=={'id','kind','version','fp','sha256'} and PC.AD.ident(pin['id']) and type(pin['version']) is int and pin['version']>0 and W.ishex(pin['fp']) and W.ishex(pin['sha256']),'wrong exact global review input pin')
    mod=requirement_module(req_pin['kind'])
    need(audio_pin['kind']==AUDIO and audio_pin['sha256']==Q['input_sha256']['audio'],'foreign exact review artifact/source pin')
    need(requirements['format']==mod.RULES and requirements['production_blocking'] is True,'wrong original review requirements; cannot use previously approved/relabelled descriptor')
    if mod is R:need(requirements['projection']['independent_review_verified'] is False and 'source_only' not in requirements,'wrong native-dependent reviewer scope')
    else:
        need('scene_sound' not in requirements and 'projection' not in requirements and requirements['source_only']['format']==mod.RULES+'-source-scope' and requirements['source_only']['review_scope']==Q and requirements['source_only']['actual_pcm_verified'] is False and requirements['source_only']['native_scene_results_required'] is False and requirements['source_only']['production_blocking'] is True,'wrong pre-native source-only reviewer scope')

    dialogue_scope=current_dialogue_scope(requirements,req_pin['kind'])
    need(type(speaker) is dict and set(speaker)=={'decision','observed'} and speaker['decision']=='INDEPENDENTLY_CONFIRMED_NON_DIEGETIC_NARRATOR_ONLY','actual narrator versus diegetic speech requires explicit independent treatment')
    SR.statement(speaker['observed'])
    witness=P.review_scope(Q,text,review)
    scope=dict(format=RULES+'-review',requirements=req_pin,original_audio=audio_pin,source_event=requirements['source_event'],source_scope_sha256=requirements['source_scope_sha256'],
      original_metadata=requirements['original_metadata'],original_pcm=pcm,word_gap_source_meaning=witness,speaker_treatment=speaker,source_dialogue_review_scope=dialogue_scope)
    return dict(rule='SNR-WITNESS-01',verdict='PASS',observed='Independent reviewer attests this exact original narrator audio, word/gap timing, non-diegetic treatment and source meaning; visual carry and mix remain outstanding',witness=scope)

def independent(m,ri,expected):
    """Require current enrolled reviewer distinct from source owner, not
    just a self-reported witness or an owner's alternate signing key."""
    v=m.verdict(ri,REVIEW,RULES);need(v is not None and v['verdict']=='PASS' and v['evidence']==[expected],'missing or wrong exact current independently signed global narration witness')
    from studio.signer import PINNED
    need(Path(m.trust).resolve()==Path(PINNED).resolve(),'actual reviewer requires pinned enrolled production trust')
    owner=m.d['source'];need(principal_identity(v.get('by')) and principal_identity(owner.get('by')) and principal_identity(v['by'])!=principal_identity(owner['by']),'source owner principal cannot serve as independent narrator reviewer')
    apart(v.get('key_id'),owner.get('key_id'))
    args=dict(action='verdict',i=ri,gate=REVIEW,rule_version=RULES,finding='',decision='PASS',evidence=v['evidence'])
    need(not m._signed(v,'reviewer',**args),'invalid/stale global narration reviewer signature')
    facts=m._facts(who=v['by'],key=v['key_id'],event=v['event'],time=v['time'],**args)
    need(SG.verify(facts,v['sig'],m.trust,'reviewer')=='reviewer','global narration witness requires enrolled reviewer, not owner')
    live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d and live.source_ok(),'source/review changed during independent verification')
    return v

def authorized(m,project,declared,selected=None):
    MA.active(MODE)
    MA.require(m,project,MODE,declared)
    hit=[x for x in project['stages'] if x.get('run')==['{py}',WORKER,MODE] and x.get('makes')==[declared]]
    need(len(hit)==1 and hit[0].get('diagnostic') is True and not hit[0].get('guard_inputs'),'wrong exact authorized private original narrator stage')
    if selected is not None:need(hit[0]['inputs']==selected,'authorized private narrator selected inputs differ')
    return hit[0]

def metadata_ownership_preflight(m,ri):
    """Deny-only exact current review metadata read before selected audio
    tree or PCM access. Actual source gate still replays independently.
    Caller must already have the current private media stage token."""
    MA.active(MODE)
    a=m.d['artifacts'][ri];mod=requirement_module(a['kind'])
    need(a.get('draft') is True,'exact current draft narrator requirements required')
    q=W.exact_json(SM.read(m.file(ri),a['sha256']),'exact current narrator requirement metadata')
    need(q['format']==mod.RULES and q['production_blocking'] is True,'foreign narrator requirements metadata')
    return current_dialogue_scope(q,a['kind'])

def original_audio(m,c,rec,i,Q,declared):
    # Crucial: authorization before *any* audio path access or byte/hash
    # replay in this function, even if called independently of coordinator.
    MA.active(MODE)
    st=authorized(m,c.project,declared)
    need(len(st['inputs'])==2 and st['inputs'][1]==i and roles(rec[z][1]['kind'] for z in st['inputs']),'original audio outside exact authorized selected role')
    ri=st['inputs'][0];need(rec[ri][1]==m.d['artifacts'][ri] and rec[ri][0]==m.file(ri).resolve(),'foreign current requirements record before original audio read')
    metadata_ownership_preflight(m,ri)
    p,a=rec[i];need(a['kind']==AUDIO and not a.get('draft') and not a['parents'] and not a.get('guard_parents') and a.get('draws') is None,'current given original narration source required')
    need([j for j,q in m.d['artifacts'].items() if q['kind']==AUDIO]==[i],'exactly one original narration audio source required')
    need(a['sha256']==Q['input_sha256']['audio'],'foreign original narration audio hash')
    hits=[s for s in c.project['stages'] if s.get('kind')==AUDIO and not s.get('diagnostic') and not set(s)&{'run','makes','inputs','guard_inputs'} and not s.get('needs')]
    need(len(hits)==1 and len(hits[0].get('files',[]))==1,'one exact original narration audio source declaration')
    f=Path(hits[0]['files'][0]);need(i==AUDIO+':'+f.stem and (Path(c.root)/f).resolve()==p,'foreign original audio declaration')
    need(m.source_ok() and len([x for x in m.source_scope()['inputs'] if x['id']==i and all(x[k]==a[k] for k in ('kind','version','fp','sha256'))])==1,'original audio outside current owner source grant')
    # Existing strict bounded WAV container and PCM16 byte proof, not ASR or
    # listening. The separate independent reviewer supplies actual meaning
    # and time/silence observations. No codec or output PCM.
    b=SM.read(p,a['sha256']);result=measurement(Q,SR.pcm_proof(b))
    MA.active(MODE);return result

def derive(m,c,rec,selected,guards,declared):
    MA.active(MODE)
    ids=[i for i in selected if rec[i][1]['kind']!='code']
    authorized(m,c.project,declared,ids)
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in guards if rec[i][1]['kind']!='code'] and len(ids)==len(set(ids)),'exact selected global narrator requirements and original audio only')
    ri,ai=ids
    mod=requirement_module(rec[ri][1]['kind']);R.S.gate_rows(c,m,rec,ri,mod.gate,[('SNR-03','PASS'),('SNR-04','NEEDS REVIEW')] if mod is R else [('SNP-01','PASS'),('SNP-02','NEEDS REVIEW')])
    need(len([s for s in c.project['stages'] if s.get('run')==['{py}',WORKER,MODE]])==1,'one exact global original narrator review stage required')
    d=R.S.doc(rec,ri);Q=d['review_scope'];dialogue_scope=current_dialogue_scope(d,rec[ri][1]['kind']);md=R.source_doc(c,m,rec,d['original_metadata']['id'])
    v=m.verdict(ri,REVIEW,RULES)
    need(v is not None and v['verdict']=='PASS' and len(v['evidence'])==1,'missing current independent global narration review; no audio inspection')
    # Authenticate review while holding current source and before reading
    # actual PCM. First rederive its full exact shape and scope from claimed
    # metadata; the later independently measured PCM must equal it.
    w=v['evidence'][0]['witness'];rp=R.S.pin(rec,ri);ap=R.S.pin(rec,ai)
    expected=reviewer_row(d,rp,ap,md['text'],w['original_pcm'],w['word_gap_source_meaning']['review'],w['speaker_treatment'])
    independent(m,ri,expected)
    pcm=original_audio(m,c,rec,ai,Q,declared);need(pcm==w['original_pcm'],'actual original PCM differs from independent reviewed metadata')
    # Reproject the exact approved word/gap/source disposition. Pure
    # projection remains HOLD by itself; this outer sealed successor records
    # only what the actual independent reviewer and PCM check establish.
    extra={}
    if mod is R:
        work=R.S.doc(rec,d['scene_sound']['id']);link=R.S.doc(rec,work['join']['id'])
    else:
        need(d['join']==R.S.pin(rec,d['join']['id']),'foreign pre-native source join pin')
        link=R.S.doc(rec,d['join']['id']);need(d['jobs']==link['jobs'],'foreign pre-native source jobs')
    src=R.S.doc(rec,link['source']['id']);reading=R.S.doc(rec,link['reading']['id']);assembly=R.S.doc(rec,link['assembly']['id'])['assembly'];roster=R.S.doc(rec,link['jobs']['id'])['roster']
    if mod is R:
        projection=P.project(src,reading,assembly,roster,link['join'],md['alignment'],md['text'],work['work'],w['word_gap_source_meaning'])
    else:
        from narration import scene_local_timing as L
        intent=R.S.doc(rec,d['global_audio_intent']['id'])
        need(d['source_only']==mod.requirements(src,reading,assembly,roster,link['join'],md,intent),'stale exact pre-native source scope')
        projection=L.source_projection(src,reading,assembly,roster,link['join'],Q,md['alignment'],md['text'],w['word_gap_source_meaning'],intent)
        extra=dict(source_mode='PRE_NATIVE_SOURCE_ONLY',source_join=d['join'],source_jobs=d['jobs'],native_motion_verified=False,scene_sound_work_verified=False)

    MA.active(MODE)
    return dict(format=RULES,source_event=d['source_event'],source_scope_sha256=d['source_scope_sha256'],requirements=rp,original_audio=ap,original_metadata=d['original_metadata'],
       independent_review=dict(event=v['event'],by=v['by'],key_id=v['key_id'],evidence_sha256=W.sha(W.canon(expected)),original_pcm=pcm,scope='CURRENT_GLOBAL_NARRATION_WORD_GAP_SOURCE_MEANING_AND_NON_DIEGETIC_TREATMENT'),
       projection=projection,gap_ownership=Q['gap_ownership'],source_dialogue_review_scope=dialogue_scope,reviewed_global_original_clock=True,actual_pcm_identity_replayed=True,actual_mix_verified=False,retimed=False,actual_voice_slices_written=False,
       visual_carry=[z for z in w['word_gap_source_meaning']['review']['source_dispositions'] if z['decision']=='VISUAL_CARRY_REQUIRED'],
       holds=(['HOLD_NO_LOCAL_SOURCE_REFERENCE_FOR_GAP_FRAGMENT'] if Q['gap_ownership']['missing_local_source_fragments'] else [])+['NARRATOR_NO_SPEECH_GAP_NOT_SCENE_SILENCE_OR_AMBIENCE','DRAFT_SOURCE_JOIN_AND_NATIVE_SCENE_ANCESTRY_NOT_PRODUCTION_ADOPTED' if mod is R else 'DRAFT_SOURCE_JOIN_AND_NATIVE_SCENE_SOUND_AND_MOTION_NOT_BUILT','EXACT_SOURCE_CHARACTER_DIALOGUE_NATIVE_ACTING_AND_VISUAL_CARRY_SEPARATE','SOURCE_SIMULTANEOUS_OR_INTERRUPTED_EVENTS_DO_NOT_AUTHORIZE_ACTUAL_DIEGETIC_AUDIO_OVERLAP','ACTUAL_PCM_SLICE_STEMS_SOURCE_RIGHTS_MIX_AND_INDEPENDENT_LISTENING_REQUIRED','FINAL_AUDIOVISUAL_SEQUENCE_REVIEW_AND_OWNER_RELEASE_REQUIRED'],
       production_blocking=True,production_release=False,**extra)

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong reviewed narrator output declaration')
    hit=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    ids=[i for i in s if rec[i][1]['kind']!='code']
    need(len(hit)==1 and hit[0].get('diagnostic') is True and hit[0]['inputs']==ids and not hit[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact private diagnostic original narrator review roles')
    from studio import run as RUN
    owners=[z for z in project['stages'] if ids[0] in [v['id'] for v in z.get('makes',[])]]
    need(len(owners)==1 and RUN.coordinator_mode(owners[0])==requirement_module(rec[ids[0]][1]['kind']).MODE,'exact trusted narrator review requirements producer required')
    return hit[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=MODE,diagnostic=True,code_only=True):
    need(mode==MODE and diagnostic is True and type(code_only) is bool,'only diagnostic reviewed global narrator metadata allowed')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    # Must precede selected_tree and attempt_folder; even source hashing
    # cannot be started via this entrypoint without current media scope.
    MA.active(MODE)
    ids=[i for i in selected if m.d['artifacts'][i]['kind']!='code'];authorized(m,project,declared,ids)
    need(roles(m.d['artifacts'][i]['kind'] for i in ids),'wrong exact live review metadata/audio roles')
    metadata_ownership_preflight(m,ids[0])
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards,declared);b=W.canon(d)+b'\n'
    def fresh():
        MA.active(MODE);n,ct,re=TREE.selected_tree(live,root,project,selected,guards)
        need(re==rec and n.d==live.d and n.source_ok(),'exact original narrator input/review/source scope changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'reviewed global narrator metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return receipt(declared,W.sha(b),[R.S.pin(rec,i) for i in selected],[R.S.pin(rec,i) for i in guards])

def receipt(declared,sha,selected,guards):
    need(declared==declaration(declared['id']) and W.ishex(sha),'wrong scoped reviewed narrator receipt')
    need(roles(x['kind'] for x in selected if x['kind']!='code') and all(x['kind']=='code' for x in guards),'wrong exact reviewed narrator receipt roles')
    need(len({x['id'] for x in selected+guards})==len(selected+guards),'duplicate reviewed narrator receipt role')
    return dict(format=RULES,mode=MODE,diagnostic=True,output=dict(**declared,sha256=sha),selected=selected,guards=guards,
                authority='PRIVATE_ORIGINAL_NARRATION_READ_AND_REVIEW_METADATA_ONLY',media_authorized=False,production_release=False)

def gate(c):
    def row(r,v,msg):
        q=R.finding(c,r,v,msg);q['evidence'].update(checker=WORKER,checker_version=RULES);return q
    try:
        MA.active(MODE);authorized(c.m,c.project,declaration(c.id))
    except (Exception,SystemExit):return [row('SNRG-01','NEEDS REVIEW','current signed private narration read scope required before original audio proof')]
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']==KIND and a['draft'] is True,'distinct private diagnostic global narrator successor required')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);noncode=[i for i in PC.selected(a) if m.d['artifacts'][i]['kind']!='code'];need(roles(m.d['artifacts'][i]['kind'] for i in noncode),'wrong exact reviewed narrator source roles');metadata_ownership_preflight(m,noncode[0])
        rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale global narrator successor')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(c.id);st=declared_scope(c.project,o,s,g,rec)
        rel=Path(a['path']);want=Path(o['path']);actual=rec[c.id][0];scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and actual==m.root.resolve()/rel and actual==Path(c.file).resolve(),'foreign exact reviewed narrator output')
        d=derive(m,c,rec,s,g,o);need(c.file.read_bytes()==W.canon(d)+b'\n','registered reviewed narrator differs from independent replay')
        MA.active(MODE);need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'reviewed narrator source changed')
        return [row('SNRG-01','PASS','exact original PCM identity, current independently signed global narrator word/gap/source review and editorial sample projection'),row('SNRG-02','NEEDS REVIEW','original narrator gap has unowned local source fragment; no scene silence, SFX or acoustic carry authority' if d['gap_ownership']['missing_local_source_fragments'] else 'draft native/scene ancestry, actual audio slices, local source material, mix/listening and visual carry remain held')]
    except (Exception,SystemExit) as e:return [row('SNRG-01','FAIL',e)]

REGISTRY=[dict(id=i,family='scene-narration',department='sound',purpose=p,applies_to=['studio'],inputs=[R.KIND,'scene-narration-pre-native-requirements',AUDIO],unit='artifact',tolerance='exact current scoped original PCM identity and separately signed independent narrator witness',tolerance_source='current owner private read scope, original audio, independent enrolled reviewer',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independent reviewer and authorized original PCM read unavailable; metadata-only tests do not prove media',faults=['scene_narration_review:test_no_scope_before_access']) for i,p in [('SNRG-01','exact global independent narrator proof'),('SNRG-02','actual scene-local audio/mix/visual and production review outstanding')]]
