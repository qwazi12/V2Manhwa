"""Ordinary data-only global narration review requirements.

Only the exact original metadata supplied under current owner source scope is
read. The original audio SHA is an obligation, not a verified PCM measurement.
Actual independent global listening/source review is not implemented by this
diagnostic route and there is no approval or release consumer.
"""
from pathlib import Path
from manifest import Manifest
from finish import source_scene_sound_record as S,production_cels as PC,production_cel_worker as CW
from narration import scene_narration_projection as P,plan_timing as PT,source_dialogue_work as SD
from motion import worker as W
from world import precipitation_coordinator as TREE
from studio import role_output as RO
WORKER='narration/scene_narration_record.py'
SOURCE='scene-narration-alignment-metadata'
KIND=MODE='scene-narration-review-requirements'
RULES=KIND+'-3'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid scene narrator review identity')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return list(kinds)==[S.KIND,SOURCE]
def source_doc(c,m,rec,i):
    p,a=rec[i]
    need(a['kind']==SOURCE and not a.get('draft') and not a['parents'] and not a.get('guard_parents') and a.get('draws') is None,'exact original metadata-only narrator source required')
    need([j for j,q in m.d['artifacts'].items() if q['kind']==SOURCE]==[i],'exactly one global metadata source required')
    need(m.source_ok() and len([x for x in m.source_scope()['inputs'] if x['id']==i and all(x[k]==a[k] for k in ('kind','version','fp','sha256'))])==1,'original narrator metadata outside current owner source grant')
    stages=[x for x in c.project['stages'] if x.get('kind')==SOURCE and not x.get('diagnostic') and not set(x)&{'run','makes','inputs','guard_inputs'} and not x.get('needs')]
    need(len(stages)==1 and len(stages[0].get('files',[]))==1,'one explicit metadata-only narrator source declaration required')
    f=Path(stages[0]['files'][0]);need(i==SOURCE+':'+f.stem and (Path(c.root)/f).resolve()==p,'narrator metadata source declaration differs')
    d=W.exact_json(p.read_bytes(),'supplied original narrator metadata')
    need(type(d) is dict and set(d)=={'format','text','alignment'} and d['format']==SOURCE+'-1','wrong original narrator metadata schema')
    need(type(d['text']) is str and W.sha(d['text'].encode())==d['alignment']['input_sha256']['text'],'original transcript metadata hash differs')
    C,_,_=PT.intervals(d['alignment']);need(C.hz==240,'wrong native global narration metadata clock')
    return d

def derive(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in guards if rec[i][1]['kind']!='code'] and len(ids)==len(set(ids)),'exact selected scene sound work and original narrator source metadata roles')
    si,ai=ids
    S.gate_rows(c,m,rec,si,S.gate,[('TSSW-01','PASS'),('TSSW-02','NEEDS REVIEW')])
    md=source_doc(c,m,rec,ai)
    work=S.doc(rec,si);link=S.doc(rec,work['join']['id']);src=S.doc(rec,link['source']['id']);reading=S.doc(rec,link['reading']['id']);assembly=S.doc(rec,link['assembly']['id'])['assembly'];roster=S.doc(rec,link['jobs']['id'])['roster'];join=link['join']
    Q=P.request(src,reading,assembly,roster,join,md['alignment'],md['text']);projected=P.project(src,reading,assembly,roster,join,md['alignment'],md['text'],work['work'])
    dialogue=SD.derive(src,reading,assembly=assembly,roster=roster,join=join);scope=SD.review_scope(dialogue)
    return dict(format=RULES,source_event=m.d['source']['event'],source_scope_sha256=W.sha(W.canon(m.source_scope())),scene_sound=S.pin(rec,si),original_metadata=S.pin(rec,ai),review_scope=Q,projection=projected,source_dialogue_work=dialogue,source_dialogue_review_scope=scope,
      independent_review=dict(required_role='reviewer',exact_original_audio_sha256=md['alignment']['input_sha256']['audio'],actual_original_pcm_measurement_required=True,complete_word_gap_source_claim_witness_required=True,current_enrolled_reviewer_required=True,
        actual_media_access_authorized=False,status='HOLD_NO_CURRENT_GLOBAL_NARRATION_INDEPENDENT_REVIEW'),
      holds=(['HOLD_NO_LOCAL_SOURCE_REFERENCE_FOR_GAP_FRAGMENT'] if Q['gap_ownership']['missing_local_source_fragments'] else [])+['NARRATOR_NO_SPEECH_GAP_NOT_SCENE_SILENCE_OR_AMBIENCE']+(['SOURCE_DIEGETIC_QUOTE_SPEAKER_OR_TIMING_RELATION_OWNERSHIP_UNRESOLVED_BEFORE_GLOBAL_REVIEW'] if not scope['source_identity_complete'] or not scope['source_timing_relation_identity_complete'] else [])+['ORIGINAL_NARRATION_CURRENT_AUDIO_BYTES_AND_ACTUAL_PCM_CLOCK','INDEPENDENT_NARRATION_WORD_GAP_LISTENING_SOURCE_MEANING_AND_SPEAKER_TREATMENT','SCENE_LOCAL_WIND_ACOUSTIC_MIX_AND_ASSET_RIGHTS','NO_RETIMER_OR_PCM_SLICER_IN_THIS_ROUTE'],production_blocking=True,production_release=False)

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong narrator review requirements declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    ids=[i for i in s if rec[i][1]['kind']!='code']
    need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0]['inputs']==ids and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact diagnostic narrator review requirements selected scope')
    from studio import run as RUN
    owners=[z for z in project['stages'] if ids[0] in [v['id'] for v in z.get('makes',[])]]
    need(len(owners)==1 and RUN.coordinator_mode(owners[0])==S.MODE,'exact trusted scene sound work producer required')
    return hits[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=MODE,diagnostic=True,code_only=True):
    need(mode==MODE and diagnostic is True and type(code_only) is bool,'only diagnostic narrator review requirement metadata allowed')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.source_ok() and n.d['source']==live.d['source'],'narrator metadata/source grant changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'narrator review metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(format=RULES,mode=mode,diagnostic=True,output=dict(**declared,sha256=W.sha(b)),media_authorized=False,production_release=False)

def finding(c,r,v,msg):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=r,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current original metadata; no actual word/time/source review or PCM approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='independent metadata and exact source replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def source_gate(c):
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);source_doc(c,m,rec,c.id)
        return [finding(c,'SNR-01','PASS','exact original supplied metadata structure only'),finding(c,'SNR-02','NEEDS REVIEW','actual PCM, original spoken words and independent source review still unverified')]
    except (Exception,SystemExit) as e:return [finding(c,'SNR-01','FAIL',e)]
def gate(c):
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']==KIND and a['draft'] is True,'distinct diagnostic narrator review requirements required')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale narrator requirements')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(c.id);st=declared_scope(c.project,o,s,g,rec)
        rel=Path(a['path']);want=Path(o['path']);actual=rec[c.id][0];scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and actual==m.root.resolve()/rel and actual==Path(c.file).resolve(),'foreign narrator review artifact path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','registered narrator review requirements differs from exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'narration source changed')
        return [finding(c,'SNR-03','PASS','exact scene-local source and global narration metadata projected without retiming'),finding(c,'SNR-04','NEEDS REVIEW','source dialogue ownership unresolved before complete global review' if not d['source_dialogue_review_scope']['source_identity_complete'] or not d['source_dialogue_review_scope']['source_timing_relation_identity_complete'] else 'original narrator gap has unowned local source fragment; no scene silence, SFX or acoustic carry authority' if d['review_scope']['gap_ownership']['missing_local_source_fragments'] else 'actual enrolled independent global listening/source meaning and original PCM/time proof required; no single-plan NRW substitution')]
    except (Exception,SystemExit) as e:return [finding(c,'SNR-03','FAIL',e)]

REGISTRY=[dict(id=i,family='scene-narration',department='sound',purpose=p,applies_to=['studio'],inputs=[S.KIND,SOURCE],unit='artifact',tolerance='exact original metadata and source editorial sample clock; independent listening not inferred',tolerance_source='current supplied original metadata and exact scene source sound work',severity='blocking',checker=WORKER+':'+fn,controls=['scene_narration_record:test_registered_narrator_requirements'],faults=['scene_narration_record:test_registered_narrator_requirements']) for i,p,fn in [('SNR-01','exact supplied original narrator metadata','source_gate'),('SNR-02','actual original PCM and independently verified source/word timing outstanding','source_gate'),('SNR-03','exact global original narration review requirements','gate'),('SNR-04','independent global listening and source meaning obligation','gate')]]
