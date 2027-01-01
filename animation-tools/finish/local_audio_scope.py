"""Distinct registered scene-local effects-only intent, not a wordless alias.

Numeric methods validate the literal typed scope; the registered wrapper must
verify the original independently approved source grant and local plan ancestry.
No source media processing or authorization is performed here.
"""
from fractions import Fraction
from motion import worker as W
from finish import speech_performance as SP
KIND='approved-scene-local-audio-intent';FORMAT=KIND+'-1'
CHAPTER_KIND='approved-chapter-local-audio-intent';CHAPTER_FORMAT=CHAPTER_KIND+'-1';KINDS={KIND,CHAPTER_KIND};FORMATS={FORMAT,CHAPTER_FORMAT}
def kind_for(intent):return {FORMAT:KIND,CHAPTER_FORMAT:CHAPTER_KIND}.get(intent.get('format'))
def runtime_kind(kind):
    if kind==KIND:
        from motion import scene_runtime as RT
        return RT.PLAN
    if kind==CHAPTER_KIND:
        from motion import chapter_scene_runtime as RT
        return RT.PLAN
    raise ValueError('foreign local audio intent kind')
def runtime_format(kind):return runtime_kind(kind)+'-1'
def intent_format(kind):return {KIND:FORMAT,CHAPTER_KIND:CHAPTER_FORMAT}[kind]
def need(ok,msg):
    if not ok:raise ValueError(msg)
def local(intent):
    return isinstance(intent,dict) and intent.get('format') in FORMATS
def voice_required(intent,*,samples=None):
    if not local(intent):
        need(isinstance(intent,dict) and intent.get('format')=='audio-intent-1' and intent.get('source_speech')!='diegetic_dialogue' and intent.get('narration') in ('spoken','wordless') and intent.get('effects') is True and str(intent.get('reason','')).strip(),'explicit original audio intent required')
        return intent['narration']=='spoken'
    chapter=intent['format']==CHAPTER_FORMAT
    authority='CURRENT_CANONICAL_CHAPTER_LOCAL_EFFECTS_DOCUMENTARY_SCOPE_ONLY_NO_AUDIO_ADMISSION' if chapter else 'CURRENT_SOURCE_DOCUMENTARY_LOCAL_AUDIO_SCOPE_ONLY_NOT_AUDIO_INTENT_ALIAS'
    need(intent.get('authority')==authority and intent.get('local_voice_authorized') is False and intent.get('local_effects_scope')=='LOCAL_SOURCE_EFFECTS_ONLY_NOT_A_SCHEDULE' and intent.get('local_speech_action_hold') is False and intent.get('actual_sound_approved') is False and intent.get('production_release') is False and intent.get('actual_narration_verified') is False,'invalid or held local effects-only source intent')
    original=intent.get('global_narration');need(original in ('spoken','wordless') and intent.get('narrator_policy')==('GLOBAL_ORIGINAL_NARRATOR_EXACT_ONCE_NOT_LOCAL_VOICE' if original=='spoken' else 'NO_GLOBAL_NARRATOR_NOT_SCENE_SILENCE'),'original global narrator policy changed')
    if chapter:
        need(intent.get('origin')=='canonical-chapter-panels' and intent['chapter_scope']==intent['source_work'] and intent['chapter_scope_sha256']==intent['join_sha256'] and intent['ordinary_plan']['kind']=='plan-2' and intent['plan']['kind']==runtime_kind(CHAPTER_KIND) and bool(intent['source_panels']),'foreign chapter-local source identity')
        n0=intent['reviewed_original_narrator']
        need((n0 is not None)==(original=='spoken') and (n0 is None or n0['narrator']['kind']=='approved-chapter-scene-narration-timing' and n0['local_voice_copy_authorized'] is False),'missing or foreign reviewed original chapter narrator')
    a,b=intent['global_samples'];n=intent['local_samples'][1];lo,hi=intent['global_native_range']
    need(type(a) is type(b) is type(n) is type(lo) is type(hi) is int and 0<=a<b<=intent['original_global_samples'][1] and intent['original_global_samples'][0]==0 and b-a==n>0 and intent['local_samples']==[0,n] and [a,b]==[lo*200,hi*200] and intent['local_native_range']==[0,hi-lo] and intent['sample_rate']==48000 and intent['rates']==[24,48,60],'foreign local effects-only sample clock')
    if samples is not None:need(samples==n,'foreign local effects-only native duration')
    need('narration' not in intent and 'mix_requirements' not in intent and 'source_speech' not in intent,'local scope cannot restate original global intent or invent local mix')
    return False
def speech(plan,intent,*,samples):
    voice_required(intent,samples=samples)
    if not local(intent):return SP.treatment(plan,intent)
    p=intent['source_speech_treatment'];rows=SP.roster(plan)
    need(p['events']==rows and p['mode'] in ('no_source_speech','narrator_only') and (not rows or p['mode']=='narrator_only') and (p['mode']!='narrator_only' or intent['global_narration']=='spoken') and p['audio_authority']=='NONE','foreign local source speech coverage')
    need(intent['source_events']==[x['event'] for x in plan['actions'] if x['role']=='told'],'foreign local source event ownership')
    return p
def marker(intent):
    return dict(format=intent['format'],scene=intent['scene'],source_event=intent['source_event'],local_samples=intent['local_samples'],global_samples=intent['global_samples'],global_narration=intent['global_narration'],local_voice_authorized=False,**({k:intent[k] for k in ('origin','chapter_scope','join_sha256','ordinary_plan','source_panels','reviewed_original_narrator')} if intent['format']==CHAPTER_FORMAT else {}))

def registered_bind(m,project,plan_id,intent_id):
    """No paths or bytes: check exact selected current local provenance.

    The independently signed source gates are separately mandatory; do not
    treat this metadata lineage match as approval.
    """
    A=m.d['artifacts'];p=A[plan_id];i=A[intent_id]
    need(p['kind']=='plan-2' and not p['draft'] and i['kind'] in KINDS and not i['draft'],'exact approved local ordinary plan and audio intent required')
    from studio import scene_ordinary_plan as OP
    from finish import scene_local_audio_intent as I
    from motion import scene_runtime as RT
    def producer(a,module):
        hit=[st for st in project['stages'] if st.get('run')==['{py}',module.WORKER,module.MODE] and st.get('makes')==[module.declaration(a)] and not st.get('diagnostic')]
        need(len(hit)==1,'wrong exact local approved source producer')
        return hit[0]
    def roots(a):
        rows=[]
        for r in a['parents']:
            v=A[r['id']];need(all(v[k]==r[k] for k in ('version','fp','sha256')),'stale selected local source parent')
            if v['kind']!='code':rows.append(r['id'])
        return rows
    ps=roots(p);ins=roots(i)
    if i['kind']==CHAPTER_KIND:
        from studio import chapter_scene_ordinary as COP,chapter_global_source_scope as CG
        from finish import chapter_local_audio_intent as CI
        from motion import chapter_scene_runtime as CRT
        need(len(ps)==1 and A[ps[0]]['kind']==CRT.PLAN and CI.roles(A[x]['kind'] for x in ins) and plan_id in ins,'foreign chapter-local plan/runtime')
        g=next(x for x in ins if A[x]['kind']==CG.KIND)
        q=[st for st in project['stages'] if st.get('run')==['{py}',COP.WORKER,COP.PLAN] and st.get('makes')==[COP.declaration(COP.PLAN,plan_id)] and not st.get('diagnostic')]
        need(len(q)==1 and q[0]['inputs']==ps and set(producer(intent_id,CI)['inputs'])==set(ins) and {plan_id,ps[0]}<=set(roots(A[g])),'foreign exact selected chapter local source producer')
        need(not any(A[r['id']]['kind']!='code' for a in (p,i,A[g]) for r in a.get('guard_parents',[])),'chapter local source guard cannot substitute selected source')
        return ps[0]
    need(len(ps)==1 and A[ps[0]]['kind']==RT.PLAN and len(ins)==2 and ps[0] in ins and {A[x]['kind'] for x in ins}=={RT.PLAN,'audio-intent'},'foreign same-shape local source plan/intent')
    need(producer(plan_id,OP)['inputs']==ps and set(producer(intent_id,I)['inputs'])==set(ins),'local source declaration differs from current selected parents')
    need(not any(A[r['id']]['kind']!='code' for a in (p,i) for r in a.get('guard_parents',[])),'local source guard cannot stand for selected source')
    return ps[0]

def current_scope(m,root,project,intent_id,plan_id):
    """Require actual separate current source scope before any local media read."""
    from studio import media_authority as MA
    from finish import scene_local_audio_intent as I,production_cels as PC
    from gateset import Ctx
    registered_bind(m,project,plan_id,intent_id)
    if m.d['artifacts'][intent_id]['kind']==CHAPTER_KIND:
        from finish import chapter_local_audio_intent as I
        rule='CLAI-01'
    else:rule='TSLAI-01'
    with MA.stage_scope(m,project,I.MODE,I.declaration(intent_id)):
        c=Ctx(root,project,m.file(intent_id),m=m,id=intent_id)
        PC.approved(c,m,[intent_id,plan_id])
        rows=I.gate(c)
        need([(r['rule'],r['verdict']) for r in rows]==[(rule,'PASS')],'actual current approved source-local audio scope held')

def report_read_scope(c):
    """Existing local stem/report/listening gate requires signed sound-stage
    scope, in addition to the independently verified local source intent.
    Legacy global reports retain the existing route."""
    A=c.m.d['artifacts'];a=A[c.id];direct=[r['id'] for r in a['parents']]
    loc=[i for i in direct if A[i]['kind'] in KINDS]
    if not loc:return
    need(len(loc)==1,'ambiguous local audio source in report')
    shots=[i for i in direct if A[i]['kind']=='shot-plan'];need(len(shots)==1,'missing exact local source shot plan')
    ps=[r['id'] for r in A[shots[0]]['parents'] if A[r['id']]['kind']=='plan-2'];need(len(ps)==1 and loc[0] in [r['id'] for r in A[shots[0]]['parents']],'foreign local source report scope')
    from studio import media_authority as MA
    from finish import sound_coordinator as SC
    hits=[s for s in c.project['stages'] if s.get('run')==['{py}',SC.COMMAND,'sound-stems'] and any(o.get('id')==c.id for o in s.get('makes',[]))]
    need(len(hits)==1,'missing exact source-local sound-stems producer')
    MA.require(c.m,c.project,'sound-stems',hits[0]['makes'])
    current_scope(c.m,c.root,c.project,loc[0],ps[0])
