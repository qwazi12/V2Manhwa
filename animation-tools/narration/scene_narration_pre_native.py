"""Source-only global original narrator review requirements before native solve.
No invented TSN, scene sound plan/cues, actual PCM, signed review or art.
"""
from pathlib import Path
from manifest import Manifest
from narration import scene_narration_record as R,scene_narration_projection as P,source_dialogue_work as SD
from plan import story_scene_join_record as J
from finish import production_cels as PC,production_cel_worker as CW,speech_performance as SP
from world import precipitation_coordinator as TREE
from studio import role_output as RO
from motion import worker as W
from gates import voice
WORKER='narration/scene_narration_pre_native.py'
KIND=MODE='scene-narration-pre-native-requirements'
RULES=KIND+'-4'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid pre-native narration requirement ID')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return list(kinds)==[J.KIND,R.SOURCE,'audio-intent']
def requirements(src,reading,assembly,roster,join,md,intent):
    need(type(md) is dict and set(md)=={'format','text','alignment'} and md['format']==R.SOURCE+'-1','exact original metadata-only narrator packet required')
    need(intent.get('format')=='audio-intent-1' and intent.get('narration')=='spoken' and intent.get('effects') is True and isinstance(intent.get('reason'),str) and intent['reason'].strip(),'exact global original narrator intent required')
    # Speech treatment must be explicitly chosen where source contains
    # dialogue. Source-only claims do not imply an actor says narrator words.
    Q=P.request(src,reading,assembly,roster,join,md['alignment'],md['text']);dialogue=SD.derive(src,reading,assembly=assembly,roster=roster,join=join);scenes=[]
    for s,j in zip(assembly['scenes'],roster['scenes']):
        p=s['plan'];t=SP.treatment(p,intent);a,b=[v*200 for v in j['window']['native_range']]
        scenes.append(dict(scene=s['id'],job_sha256=j['job_sha256'],source_plan_sha256=p['plan_sha256'],source_units=j['source_units'],source_events=j['source_events'],original_samples=[a,b],local_samples=[0,b-a],source_speech=t,source_dialogue_events=[x for x in dialogue['speech_events'] if x['unit'] in j['source_units']],
          native_motion=None,scene_sound_plan=None,diegetic_word_alignment=None,original_narrator_pcm_verified=False))
    return dict(format=RULES+'-source-scope',join_sha256=join['join_sha256'],source_sha256=src['sha256'],reading_sha256=join['reading_sha256'],review_scope=Q,scenes=scenes,source_dialogue_work=dialogue,source_dialogue_review_scope=SD.review_scope(dialogue),source_quote_ownership_complete=SD.review_scope(dialogue)['source_identity_complete'],
      independent_global_review_required=True,native_scene_results_required=False,actual_pcm_verified=False,retimed=False,production_blocking=True)

def derive(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code']
    need(m.source_ok() and roles(rec[i][1]['kind'] for i in ids) and len(ids)==len(set(ids)) and not [i for i in guards if rec[i][1]['kind']!='code'],'exact current source join, original global alignment metadata and global voice intent required')
    ji,mi,ai=ids
    R.S.gate_rows(c,m,rec,ji,J.gate,[('TSC-01','PASS'),('TSC-02','NEEDS REVIEW')])
    md=R.source_doc(c,m,rec,mi)
    need([i for i,a in m.d['artifacts'].items() if a['kind']=='audio-intent']==[ai] and not rec[ai][1].get('draft') and not PC.selected(rec[ai][1]) and not PC.guarded(rec[ai][1]),'one exact explicit global voice intent required')
    need(len([s for s in c.project['stages'] if s.get('kind')=='audio-intent' and 'run' not in s and s.get('files') and len(s['files'])==1 and (Path(c.root)/s['files'][0]).resolve()==rec[ai][0]])==1,'global narrator intent not exact declared original')
    from gateset import Ctx
    f=voice.intent(Ctx(c.root,c.project,rec[ai][0],m=m,id=ai));need(f and f[0]['rule']=='NAR-01' and f[0]['verdict']=='PASS','global narrator intent refused')
    intent=R.S.doc(rec,ai);link=R.S.doc(rec,ji);jobs=R.S.doc(rec,link['jobs']['id']);assembly=R.S.doc(rec,link['assembly']['id'])
    src=R.S.doc(rec,link['source']['id']);reading=R.S.doc(rec,link['reading']['id'])
    scope=requirements(src,reading,assembly['assembly'],jobs['roster'],link['join'],md,intent)
    return dict(format=RULES,source_event=m.d['source']['event'],source_scope_sha256=W.sha(W.canon(m.source_scope())),join=R.S.pin(rec,ji),jobs=link['jobs'],
      original_metadata=R.S.pin(rec,mi),global_audio_intent=R.S.pin(rec,ai),review_scope=scope['review_scope'],source_only=scope,
      independent_review=dict(required_role='reviewer',exact_original_audio_sha256=md['alignment']['input_sha256']['audio'],actual_original_pcm_measurement_required=True,
       status='HOLD_NO_CURRENT_GLOBAL_NARRATION_INDEPENDENT_REVIEW'),
      holds=(['HOLD_NO_LOCAL_SOURCE_REFERENCE_FOR_GAP_FRAGMENT'] if scope['review_scope']['gap_ownership']['missing_local_source_fragments'] else [])+['NARRATOR_NO_SPEECH_GAP_NOT_SCENE_SILENCE_OR_AMBIENCE']+(['SOURCE_DIEGETIC_QUOTE_SPEAKER_ADDRESSEE_OWNERSHIP_UNRESOLVED_BEFORE_NATIVE'] if not scope['source_quote_ownership_complete'] or not scope['source_dialogue_review_scope']['source_timing_relation_identity_complete'] else [])+['ORIGINAL_PCM_CURRENT_PRIVATE_READ_AND_INDEPENDENT_WORD_GAP_SOURCE_MEANING','SOURCE_DIALOGUE_DISTINCT_FROM_GLOBAL_NARRATOR','NATIVE_MOTION_AND_SCENE_ACOUSTIC_WORK_NOT_BUILT','NO_AUTOMATIC_RETIMER_OR_AUDIO_MIX'],production_blocking=True,production_release=False)

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact pre-native narrator declaration')
    hits=[x for x in project['stages'] if x.get('run')==['{py}',WORKER,MODE] and x.get('makes')==[o]]
    ids=[i for i in s if rec[i][1]['kind']!='code']
    need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0]['inputs']==ids and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact pre-native source-only review requirements scope')
    from studio import run as RUN
    owners=[z for z in project['stages'] if ids[0] in [x['id'] for x in z.get('makes',[])]]
    need(len(owners)==1 and RUN.coordinator_mode(owners[0])==J.MODE,'exact trusted source join producer required')
    return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=MODE,diagnostic=True,code_only=True):
    need(mode==MODE and diagnostic is True and type(code_only) is bool,'diagnostic pre-native source narrator metadata only')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d==live.d and n.source_ok(),'pre-native narrator source scope changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'pre-native narrator metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(format=RULES,mode=mode,diagnostic=True,output=dict(**declared,sha256=W.sha(b)),media_authorized=False,production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(r,v,msg):
        f=R.finding(c,r,v,msg);f['evidence'].update(checker=WORKER,checker_version=RULES);return f
    try:
        need(a['kind']==KIND and a['draft'] is True,'distinct diagnostic pre-native source narration scope required')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale pre-native narrator record')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(c.id);st=declared_scope(c.project,o,s,g,rec)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign pre-native narrator metadata path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current source-only narrator replay differs')
        return [row('SNP-01','PASS','exact global narrative review scope directly from independently read source scene plans without native solve'),row('SNP-02','NEEDS REVIEW','source diegetic quote/speaker/addressee ownership unresolved before native; no original PCM, native motion or mix approval' if not d['source_only']['source_quote_ownership_complete'] or not d['source_only']['source_dialogue_review_scope']['source_timing_relation_identity_complete'] else 'original narrator gap has unowned local source fragment; no scene silence, SFX or acoustic carry authority' if d['review_scope']['gap_ownership']['missing_local_source_fragments'] else 'no independent current original PCM/narrator listening/source witness, native motion, diegetic voice or mix approval')]
    except (Exception,SystemExit) as e:return [row('SNP-01','FAIL',e)]
REGISTRY=[dict(id=i,family='scene-narration',department='sound',purpose=p,applies_to=['studio'],inputs=[J.KIND,R.SOURCE,'audio-intent'],unit='artifact',tolerance='exact current source-only original narration metadata with original clock and scene source',tolerance_source='exact independently read JOIN/JOBS and declared original global narrator metadata/intent',severity='blocking',checker=WORKER+':gate',controls=['scene_narration_pre_native:test_registered_pre_native_source'],faults=['scene_narration_pre_native:test_registered_pre_native_source','scene_narration_pre_native:test_two_source_speaker_contexts']) for i,p in [('SNP-01','source-only global narration review requirements before native'),('SNP-02','actual independent original source/PCM and native/mix work pending')]]
