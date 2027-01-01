"""Exact source-local timing handoff from one original reviewed global clock.

The global route is narrator-only. A local source utterance remains a separate
speaker/event/word/phoneme/native-action obligation even when the narrator
reads those identical words. No synthesized voice, media or retiming.
"""
from pathlib import Path
from manifest import Manifest
from narration import scene_narration_projection as P,scene_narration_review as G,source_dialogue_work as SD,scene_gap_scope as GAP
from plan import story_scene_jobs_record as JR,story_scene_jobs as JOBS,story_scene_join as JOIN
from finish import speech_performance as SP,production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA,role_output as RO
from motion import worker as W
from world import precipitation_coordinator as TREE

WORKER='narration/scene_local_timing.py'
KIND=MODE='scene-local-narration-timing'
RULES=KIND+'-4'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid scene-local narration timing identity')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return list(kinds)==[G.KIND,JR.KIND]

def source_projection(source,reading,assembly,roster,join,Q,aligned,text,witness,intent):
    """Pre-native pure source/clock handoff. A supplied reviewer-shaped
    witness is metadata only; current independent authority belongs to
    actual future registered wrapper, never to this function."""
    JOBS.verify(source,reading,assembly,roster);need(JOIN.compile(source,reading,assembly,roster)==join,'stale exact global scene source join')
    need(Q==P.request(source,reading,assembly,roster,join,aligned,text),'stale exact original narrator review scope')
    need(Q['format']==P.FORMAT+'-review-scope' and Q['source_sha256']==source['sha256'] and Q['reading_sha256']==join['reading_sha256'] and Q['join_sha256']==join['join_sha256'] and Q['shots']==join['narration']['shots'] and Q['sample_rate']==48000 and Q['total_samples']==join['clock']['plan_frames']*2000,'foreign global original narration scope')
    need(W.sha(text.encode())==Q['input_sha256']['text'] and witness==P.review_scope(Q,text,witness['review']),'foreign global original narrator word/gap/source metadata')
    need(intent['format']=='audio-intent-1' and intent['narration']=='spoken','exact global spoken original narrator intent required')
    dialogue=SD.derive(source,reading,assembly=assembly,roster=roster,join=join);dialogue_rows={x['event']:x for x in dialogue['speech_events']}
    out=[];all_words=[];all_gaps=[]
    for s,j in zip(assembly['scenes'],roster['scenes']):
        p=s['plan'];sid=s['id'];a,b=[i*200 for i in j['window']['native_range']]
        shots=[x for x in Q['shots'] if x['scene']==sid];lookup={x['id']:x for x in shots}
        need(len(shots)==len(p['shots']) and all(x['local_shot']==y['id'] and x['id']==sid+':'+y['id'] and x['source_ids']==y['units'] and x['native_range']==[a//200+y['f'][0]*10,a//200+y['f'][1]*10] for x,y in zip(shots,p['shots'])),'foreign source-local shot/clock')
        need(p['timing']['hz']==[24,1] and p['timing']['samples_n']==(b-a)//2000+1 and j['local_native_samples']==(b-a)//200+1,'local scene source clock differs')
        fr=[]
        def part(z,key,kind):
            q=z[key];x,y=z['samples'];sh=lookup[q['shot_id']];lo,hi=[i*200 for i in sh['native_range']]
            need(z['samples']==P.sample_span(q) and a<=lo<=x<y<=hi<=b,'original interval/source-local camera cut mismatch')
            refs=sh['source_ids'];f=dict(kind=kind,original=q,original_samples=[x,y],local_samples=[x-a,y-a],global_shot=sh['id'],local_shot=sh['local_shot'],source_ids=refs if kind=='NARRATOR_WORD' else [u for u in q['source_ids'] if u in refs],speaker=None,actor_mouth_authorized=False)
            if kind=='NO_NARRATOR_SPEECH_GAP':f['gap_source_ownership']=GAP.fragment(Q['gap_ownership'],q['id'],q['shot_id'])
            return f
        for w in Q['words']:
            if w['word']['shot_id'] not in lookup:continue
            fr.append(part(w,'word','NARRATOR_WORD'));all_words.append(w['word']['i'])
        for g in Q['gaps']:
            if g['gap']['shot_id'] not in lookup:continue
            fr.append(part(g,'gap','NO_NARRATOR_SPEECH_GAP'));all_gaps.append((g['gap']['id'],g['gap']['shot_id']))
        fr.sort(key=lambda q:q['original_samples']);cursor=a
        for x in fr:need(x['original_samples'][0]==cursor,'original narrator scene coverage gap or overlap');cursor=x['original_samples'][1]
        need(cursor==b,'original narrator scene tail missing')
        # Preserve original global claim/disposition identity. A claim can
        # contain narrator words on both sides only if nonassertive; retain
        # the original word range and the exact local intersection.
        tasks=[x for x in Q['source_tasks'] if x['unit'] in j['source_units']]
        dispositions=[x for x in witness['review']['source_dispositions'] if x['task_id'] in {t['id'] for t in tasks}]
        wordids={x['original']['i'] for x in fr if x['kind']=='NARRATOR_WORD'};claims=[]
        for c in witness['review']['claims']:
            lo,hi=c['word_range'];ids=sorted(wordids&set(range(lo,hi)))
            if ids:
                need(ids==list(range(ids[0],ids[-1]+1)),'noncontiguous local narrator assertion fragment')
                claims.append(dict(original_claim=c,original_word_range=[lo,hi],local_global_word_ids=ids,source_tasks_local=[k for k in c['task_ids'] if k in {t['id'] for t in tasks}],speaker=None,narrator_only=True))
        treatment=SP.treatment(p,intent);utterances=[]
        for e in treatment['events']:
            sh=next(x for x in shots if x['local_shot']==e['shot']);lo,hi=[v*2000 for v in e['frame_window']]
            need(0<=lo<hi<=b-a and sh['native_range'][0]*200<=a+lo<a+hi<=sh['native_range'][1]*200,'source speaker action outside exact local shot window')
            disposition=next((q for q in dispositions if q['task_id']=='event:'+e['event']),None);need(disposition is not None,'missing source dialogue meaning disposition')
            # A narrator assertion, even an exact quotation of the source
            # line, cannot be transferred into diegetic speaker timing.
            source_dialogue=dialogue_rows[e['event']];need(source_dialogue['unit']==e['unit'] and source_dialogue['editorial']['scene']==sid and source_dialogue['editorial']['local_editorial_action_samples']==[lo,hi],'foreign exact source dialogue timing obligation')
            identity_hold=source_dialogue['exact_quote'] is None or source_dialogue['source_speaker']!=e['actor'] or source_dialogue['source_addressee'] is None
            utterances.append(dict(scene=sid,global_shot=sh['id'],local_shot=e['shot'],source_event=e['event'],actor=e['actor'],source_unit=e['unit'],source_action=e['action'],source_utterance=e['words'],source_anchor=e['source'],
              local_source_action_window=[lo,hi],global_editorial_action_window=[a+lo,a+hi],source_disposition=disposition,treatment=treatment['mode'],source_dialogue=source_dialogue,
              actual_diegetic_word_range=None,actual_diegetic_local_samples=None,actual_diegetic_phones=None,actual_voice_asset=None,actor_mouth_authorized=False,
              narrator_words_reused_as_actor_voice=False,status='HOLD_SOURCE_QUOTE_SPEAKER_OR_ADDRESSEE_OWNERSHIP_UNRESOLVED' if identity_hold else 'NARRATOR_ONLY_NO_ACTOR_VOICE_REQUEST' if treatment['mode']=='narrator_only' else 'HOLD_SEPARATE_INDEPENDENT_LOCAL_SPEAKER_WORD_PHONE_ALIGNMENT_REQUIRED'))
        out.append(dict(scene=sid,location=j['location'],job_sha256=j['job_sha256'],scene_sha256=s['scene_sha256'],source_plan_sha256=p['plan_sha256'],source_units=j['source_units'],original_samples=[a,b],local_samples=[0,b-a],original_narrator_fragments=fr,original_narrator_claims=claims,source_tasks=tasks,source_dispositions=dispositions,
          source_speech_treatment=treatment['mode'],source_speaker_obligations=utterances,missing_local_gap_source_fragments=[x for x in Q['gap_ownership']['missing_local_source_fragments'] if x['scene']==sid],actual_scene_silence=None,acoustic_carry_authorized=False,sfx_authorized=False,local_native_motion_verified=False,global_physical_location=None,narrator_world_position=None,narrator_pcm_slice_written=False,art_or_audio_authorized=False))
    need(all_words==[x['word']['i'] for x in Q['words']] and len(all_gaps)==len(set(all_gaps)) and set(all_gaps)=={(x['gap']['id'],x['gap']['shot_id']) for x in Q['gaps']},'missing/reused original narrator interval')
    return dict(format=RULES,source_sha256=source['sha256'],reading_sha256=join['reading_sha256'],join_sha256=join['join_sha256'],review_scope_sha256=P.digest(Q),original_narrator_witness_sha256=P.digest(witness),original_global_samples=[0,Q['total_samples']],scenes=out,gap_ownership=Q['gap_ownership'],source_dialogue_work=dialogue,source_dialogue_review_scope=SD.review_scope(dialogue),independent_review_verified=False,retimed=False,production_eligible=False)

def authorized(m,project,declared,selected=None):
    MA.active(MODE);MA.require(m,project,MODE,declared)
    hits=[x for x in project['stages'] if x.get('run')==['{py}',WORKER,MODE] and x.get('makes')==[declared]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and not hits[0].get('guard_inputs'),'exact diagnostic local narrator stage')
    if selected is not None:need(hits[0]['inputs']==selected,'wrong exact local narrator selected roles')
    return hits[0]

def derive(m,c,rec,selected,guards,declared):
    MA.active(MODE)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];authorized(m,c.project,declared,ids)
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in guards if rec[i][1]['kind']!='code'],'exact reviewed global and same local source jobs selected')
    gi,ji=ids;read=lambda i:W.exact_json(rec[i][0].read_bytes(),'exact registered source narration metadata');pin=lambda i:PC.pin(rec[i][1])
    G.R.S.gate_rows(c,m,rec,ji,JR.gate,[('TSJ-01','PASS'),('TSJ-02','NEEDS REVIEW')])
    # The global reviewer and PCM identity can only be independently
    # replayed under its own exact separately authorized private stage.
    decls=[x for st in c.project['stages'] if st.get('run')==['{py}',G.WORKER,G.MODE] for x in st.get('makes',[]) if x['id']==gi]
    need(len(decls)==1 and decls[0]==G.declaration(gi),'exact global reviewed narrator producer required')
    with MA.stage_scope(m,c.project,G.MODE,decls[0]):
        G.R.S.gate_rows(c,m,rec,gi,G.gate,[('SNRG-01','PASS'),('SNRG-02','NEEDS REVIEW')])
    MA.active(MODE)
    glob=read(gi);ri=glob['requirements']['id'];req=read(ri)
    need(rec[gi][1]['draft'] and glob['format']==G.RULES and glob['production_blocking'] is True and glob['production_release'] is False and glob['reviewed_global_original_clock'] is True and glob['actual_pcm_identity_replayed'] is True,'foreign/relabelled global reviewer successor')
    need(glob['source_event']==req['source_event']==m.d['source']['event'] and glob['source_scope_sha256']==req['source_scope_sha256']==W.sha(W.canon(m.source_scope())),'stale global source approval')
    mod=G.requirement_module(rec[ri][1]['kind'])
    if mod is G.R:
        need('source_mode' not in glob,'foreign global review branch')
        sw=read(req['scene_sound']['id']);link=read(sw['join']['id']);intent=read(sw['global_audio_intent']['id'])
    else:
        need(glob['source_mode']=='PRE_NATIVE_SOURCE_ONLY' and glob['source_join']==req['join'] and glob['source_jobs']==req['jobs']==pin(ji) and glob['native_motion_verified'] is False and glob['scene_sound_work_verified'] is False,'foreign pre-native source review branch')
        link=read(req['join']['id']);intent=read(req['global_audio_intent']['id'])
    j=read(ji);need(link['jobs']==pin(ji) and j['source_event']==glob['source_event'] and all(link[k]==j[k] for k in ('source','reading','assembly')),'foreign selected local source jobs')

    assembly=read(j['assembly']['id'])['assembly'];src=read(j['source']['id']);reading=read(j['reading']['id']);Q=req['review_scope'];md=read(req['original_metadata']['id'])
    need(Q==P.request(src,reading,assembly,j['roster'],link['join'],md['alignment'],md['text']),'foreign current exact global source/narration scope')
    v=m.verdict(ri,G.REVIEW,G.RULES);need(v and v['verdict']=='PASS' and glob['independent_review']['event']==v['event'] and glob['independent_review']['evidence_sha256']==W.sha(W.canon(v['evidence'][0])),'stale reviewed global independent evidence')
    witness=v['evidence'][0]['witness']['word_gap_source_meaning']
    local=source_projection(src,reading,assembly,j['roster'],link['join'],Q,md['alignment'],md['text'],witness,intent)
    need(glob['gap_ownership']==local['gap_ownership'],'global/local original narrator gap ownership or cut scope changed')
    need(glob['source_dialogue_review_scope']==local['source_dialogue_review_scope'] and local['source_dialogue_review_scope']['source_identity_complete'] is True and local['source_dialogue_review_scope']['source_timing_relation_identity_complete'] is True,'global narrator review cannot bypass source dialogue OWNERSHIP HOLD')
    # Exact correspondence to already independently replayed global projection,
    # not arbitrary derived local word timings or a second narrator.
    if mod is not G.R:need(glob['projection']==local,'pre-native source-local original review projection changed')
    else:
        prior=glob['projection']['scenes'];need(len(prior)==len(local['scenes']),'missing prior reviewed global local projection')
        for a,b in zip(prior,local['scenes']):
            need(all(a[k]==b[k] for k in ('scene','location','job_sha256','original_samples','local_samples','source_tasks','source_dispositions')) and len(a['fragments'])==len(b['original_narrator_fragments']),'local projection differs from current global narrator')
            for x,y in zip(a['fragments'],b['original_narrator_fragments']):
                need(all(x[k]==y[k] for k in ('original','original_samples','local_samples')) and x['shot']==y['global_shot'] and x['local_source_ids']==y['source_ids'] and x.get('gap_source_ownership')==y.get('gap_source_ownership'),'local narrator interval changed')
    return dict(format=RULES,reviewed_global=pin(gi),local_source_jobs=pin(ji),source_event=glob['source_event'],source_scope_sha256=glob['source_scope_sha256'],source_timing=local,independent_global_narrator_review_replayed=True,
       holds=(['HOLD_NO_LOCAL_SOURCE_REFERENCE_FOR_GAP_FRAGMENT'] if local['gap_ownership']['missing_local_source_fragments'] else [])+['NARRATOR_NO_SPEECH_GAP_NOT_SCENE_SILENCE_OR_AMBIENCE','DRAFT_NATIVE_AND_SOURCE_JOIN_ANCESTRY_NOT_ADOPTED','ORIGINAL_GLOBAL_NARRATOR_NOT_DIEGETIC_SPEAKER','NO_ACTUAL_LOCAL_PCM_SLICE_WRITTEN','SEPARATE_SOURCE_SPEAKER_WORD_PHONE_NATIVE_ACTION_AND_VISUAL_APPROVAL_REQUIRED','SOURCE_SPEECH_NATIVE_ACTION_APPROVAL_STILL_REQUIRED'],production_blocking=True,production_release=False)

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=MODE,diagnostic=True,code_only=True):
    need(mode==MODE and diagnostic is True and type(code_only) is bool,'only diagnostic scene-local narrator metadata allowed')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    MA.active(MODE);ids=[i for i in selected if m.d['artifacts'][i]['kind']!='code'];authorized(m,project,declared,ids)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards,declared);b=W.canon(d)+b'\n'
    def fresh():
        MA.active(MODE);n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d==live.d,'local narrator source/review changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'local narrator staged metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return receipt(declared,W.sha(b),[PC.pin(rec[i][1]) for i in selected],[PC.pin(rec[i][1]) for i in guards])

def receipt(declared,sha,selected,guards):
    need(declared==declaration(declared['id']) and W.ishex(sha),'wrong scoped local narrator timing receipt')
    need(roles(x['kind'] for x in selected if x['kind']!='code') and all(x['kind']=='code' for x in guards),'wrong exact local narrator timing receipt roles')
    need(len({x['id'] for x in selected+guards})==len(selected+guards),'duplicate local narrator timing receipt role')
    return dict(format=RULES,mode=MODE,diagnostic=True,output=dict(**declared,sha256=sha),selected=selected,guards=guards,
                authority='PRIVATE_REVIEWED_GLOBAL_TO_SOURCE_LOCAL_NARRATOR_METADATA_ONLY',media_authorized=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(r,v,msg):
        f=G.R.finding(c,r,v,msg);f['evidence'].update(checker=WORKER,checker_version=RULES);return f
    try:MA.active(MODE);o=declaration(c.id);st=authorized(c.m,c.project,o)
    except (Exception,SystemExit):return [row('SNL-01','NEEDS REVIEW','exact signed private source review scope required before original narrator replay')]
    try:
        need(a['kind']==KIND and a['draft'] is True,'distinct private draft local narrator handoff required')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale local narrator output record')
        s=PC.selected(a);g=PC.guarded(a);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign local narrator output path')
        d=derive(m,c,rec,s,g,o);need(c.file.read_bytes()==W.canon(d)+b'\n','registered local narrator timing differs from independent source replay')
        return [row('SNL-01','PASS','exact independently replayed global narrator and source-local timing handoff'),row('SNL-02','NEEDS REVIEW','original narrator gap has unowned local source fragment; no scene silence, SFX or acoustic carry authority' if d['source_timing']['gap_ownership']['missing_local_source_fragments'] else 'actual local speaker evidence, native action, source rights, actual audio/visual and mix/release remain held')]
    except (Exception,SystemExit) as e:return [row('SNL-01','FAIL',e)]

REGISTRY=[dict(id=i,family='scene-narration',department='sound',purpose=p,applies_to=['studio'],inputs=[G.KIND,JR.KIND],unit='artifact',tolerance='exact original global word/gap/source clock and exact local event/scene source; no inferred actor voice',tolerance_source='current independent original narrator review and exact source scene jobs',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independent global original narrator and private source read unavailable; structural metadata tests only',faults=['scene_local_timing:test_no_scope_before_source_access','scene_local_timing:test_source_local_narrator_never_actor_voice']) for i,p in [('SNL-01','exact global-to-local narrator source timing handoff'),('SNL-02','source speaker, local spoken/phoneme and native/visual obligations remain')]]
