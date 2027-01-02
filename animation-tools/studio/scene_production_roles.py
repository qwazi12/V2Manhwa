"""Exact current source-local ordinary production lane role selection.

Local legacy coverage must reconcile the *selected* ordinary scene, never
arbitrarily choose among all plans or relabel a global source as local.
Whole-source mode keeps the complete canonical scene roster and explicitly
owes aggregate delivery; it cannot return a substitute singleton plan/film.
No media read, approval, worker invocation or aggregate qualification.
"""
from collections import Counter
from pathlib import Path
from studio import native_role_selection as NRS,scene_ordinary_plan as OP,production_contract as PC
from motion import scene_runtime as RT,scene_ordinary_geometry as G,worker as W
from plan import scene_metric_work as MW,story_scene_assembly as SA
from studio import run as RUN
from finish import production_cels as CEL
from studio import chapter_scene_production_roles as CH
from assets import chapter_scene_ordinary_actor_binding as CAB
RULES='scene-production-role-selection-1'
ACTOR='approved-scene-ordinary-actor-binding';MOTION='approved-scene-ordinary-motion';CAMERA='approved-scene-ordinary-camera'
AUDIO='approved-scene-local-audio-intent';MOTION_WORKER='motion/scene_ordinary_motion.py'
need=NRS.need
# Closed whole-source coordinators only; actual RUN declaration and current
# selected roles are independently checked below. A future/unknown mode
# cannot opt itself into whole-source scope by choosing a label.
GLOBAL_SOURCE_MODES={
 'chapter-scene-narration-timing-request':'narration/chapter_scene_narration_record.py',
 'approved-chapter-scene-narration-timing':'narration/chapter_scene_narration_record.py',
 'approved-global-narrator-request':'narration/global_narrator_production.py',
 'approved-global-original-narrator':'narration/global_narrator_production.py',
}
GLOBAL_ADMISSION_MODES={
 'approved-scene-global-audio-admission':'finish/scene_global_audio_production.py',
 'approved-scene-global-audio-pcm':'finish/scene_global_audio_mix.py',
 'approved-scene-global-audio-master':'finish/scene_global_audio_mix.py',
 'approved-scene-global-visual-admission':'film/scene_global_visual_admission.py',
 'approved-scene-global-state-admission':'world/scene_global_state_admission.py',
 'approved-chapter-global-source-scope':'studio/chapter_global_source_scope.py',
 'approved-chapter-global-state-admission':'world/chapter_global_state_admission.py',
 'scene-global-visual-clip':'film/scene_global_visual_master.py',
 'approved-scene-global-visual-master':'film/scene_global_visual_master.py',
 'approved-scene-global-visual-review':'film/scene_global_visual_review.py',
 'approved-scene-global-mux-admission':'film/scene_global_mux.py',
 'approved-scene-global-mux-output':'film/scene_global_mux.py',
 'approved-scene-global-mux-decoded':'film/scene_global_mux.py',
 'approved-scene-global-final-playback-review':'film/scene_global_final_review.py',
 'approved-scene-global-final-playback-complete':'film/scene_global_final_review.py',
}
GLOBAL_DIAGNOSTIC_MODES={'chapter-global-audio-work':'finish/chapter_global_audio_work.py'}
GLOBAL_WHOLE_MODES=GLOBAL_ADMISSION_MODES|GLOBAL_DIAGNOSTIC_MODES
CHAPTER_LOCAL_AUDIO_MODES={'chapter-local-audio-work':'finish/chapter_local_audio_work.py','approved-chapter-local-audio-intent':'finish/chapter_local_audio_intent.py'}
def mode(st):return RUN.coordinator_mode(st)
def global_mode(st):
    q=mode(st)
    if q not in GLOBAL_SOURCE_MODES and q not in GLOBAL_WHOLE_MODES:return None
    worker=(GLOBAL_SOURCE_MODES|GLOBAL_WHOLE_MODES)[q]
    from studio import chapter_sound_requests as sound
    need((st.get('diagnostic') is True if q in GLOBAL_DIAGNOSTIC_MODES else not st.get('diagnostic')) and st.get('run')==['{py}',worker,q] and len(st.get('makes',[]))==1 and st['makes'][0]['kind']==q and (not st.get('guard_inputs') or sound.pcm_guard_shape(st)),'foreign explicit whole-source constructor declaration')
    u=global_module(q);o=st['makes'][0]
    if worker in ('film/scene_global_visual_master.py','film/scene_global_mux.py','film/scene_global_final_review.py'):want=u.declaration(q,o['id'],o.get('fps'))
    elif worker=='film/scene_global_visual_review.py':want=u.declaration(o['id'],o.get('fps'))
    else:want=u.declaration(q,o['id']) if q in GLOBAL_SOURCE_MODES or worker=='finish/scene_global_audio_mix.py' else u.declaration(o['id'])
    need(o==want,'foreign exact whole-source output declaration')
    return q
def global_module(q):
    import importlib
    return importlib.import_module((GLOBAL_SOURCE_MODES|GLOBAL_WHOLE_MODES)[q][:-3].replace('/','.'))
def global_roles(q,m,si):
    u=global_module(q);ks=[m.d['artifacts'][i]['kind'] for i in si]
    need((u.roles(q,ks) if q in GLOBAL_SOURCE_MODES or (GLOBAL_ADMISSION_MODES.get(q) in ('finish/scene_global_audio_mix.py','film/scene_global_visual_master.py','film/scene_global_mux.py','film/scene_global_final_review.py')) else u.roles(ks)),'foreign exact whole-source constructor selected roles')


def semantic(m,i,guard=False):
    a=m.d['artifacts'][i];A=m.d['artifacts']
    rows=a.get('guard_parents' if guard else 'parents',[])
    need(len(rows)==len({q['id'] for q in rows}),'ambiguous actual selected ancestry')
    for q in rows:
        b=A[q['id']];need((q['version'],q['fp'],q['sha256'])==(b['version'],b['fp'],b['sha256']),'stale actual selected source ancestor')
    return {q['id'] for q in rows if A[q['id']]['kind']!='code'}
def declaration_ancestors(D,i,*,local=False):
    seen=set();active=set()
    def walk(j):
        if j not in D or j in seen:return
        need(j not in active,'declared selected scene graph cycle')
        active.add(j)
        for k in D[j][0].get('inputs',[]):
            if local and D[j][0].get('run')==['{py}',CHAPTER_LOCAL_AUDIO_MODES['approved-chapter-local-audio-intent'],'approved-chapter-local-audio-intent'] and k in D and D[k][1]['kind']=='approved-chapter-global-source-scope':continue
            walk(k)
        active.remove(j);seen.add(j)
    walk(i);return seen-{i}
def actual_ancestors(m,i,*,guards=False):
    seen=set();active=set()
    def walk(j):
        if j in seen:return
        need(j not in active,'actual selected scene graph cycle')
        active.add(j)
        for k in semantic(m,j)| (semantic(m,j,True) if guards else set()):walk(k)
        active.remove(j);seen.add(j)
    walk(i);return seen-{i}
def scoped_declaration(D,i,workmode,worker,output_kind,declaration=None):
    need(i in D,'exact current declared producer missing '+i);s,o=D[i]
    need(s.get('run')==['{py}',worker,workmode] and s.get('makes')==[o] and not s.get('diagnostic') and o['kind']==output_kind and (declaration is None or o==declaration),'wrong exact current source-local producer '+i)
    return s,o
def exact_current(m,files,D,i,wit,gate=None,require_lineage=True):
    a=NRS.declared_current(m,files,i,D[i],require_lineage=require_lineage)
    need(gate is None or wit(i,gate),'current independent exact scene role witness missing '+i)
    return CEL.pin(m.d['artifacts'][i])
def read(m,i):return NRS.data(m,i)
def pin(m,i):return CEL.pin(m.d['artifacts'][i])
def one_exact(items,label):
    need(len(items)==1,'missing/ambiguous exact '+label);return next(iter(items))

def canonical_work(m,files,D,wi,wit,require_lineage,project=None):
    if m.d['artifacts'][wi]['kind']==CH.MW.KIND:return CH.work_scope(m,files,D,wi,wit,require_lineage,project)[:5]
    scoped_declaration(D,wi,MW.MODE,MW.WORKER,MW.KIND,MW.declaration(wi));wp=exact_current(m,files,D,wi,wit,'local-metric-work',require_lineage)
    d=read(m,wi);need(d['format']==MW.RULES and d['source_event']==m.d['source']['event'],'foreign current source metric work grant')
    si,ri=d['source']['id'],d['reading']['id'];need(d['source']==pin(m,si) and d['reading']==pin(m,ri),'foreign current normalized source/independent reading pins')
    exact_current(m,files,D,si,wit,'normalize-source',require_lineage);exact_current(m,files,D,ri,wit,'normalize-reading',require_lineage)
    need({si,ri}<=actual_ancestors(m,wi),'guard-only original source or independent reading')
    source,reading=read(m,si),read(m,ri);a=SA.compile(source,reading)
    need(a['assembly_sha256']==d['assembly_sha256'] and d['clock']==a['clock'] and [q['scene'] for q in d['scenes']]==[q['id'] for q in a['scenes']],'current source metric work omits or reorders canonical scenes')
    for j,s in zip(d['scenes'],a['scenes']):
        need(j['source_location']==s['location'] and j['source_units']==s['source_units'] and j['source_plan_sha256']==s['plan']['plan_sha256'] and j['global_frames']==s['global_frames'] and j['native_range']==s['window']['native_range'],'foreign canonical source metric scene clock and roster')
    return wp,d,source,reading,a

def runtime_lane(m,files,D,ri,wit,require_lineage,project=None):
    if m.d['artifacts'][ri]['kind']==CH.RT.PLAN:return CH.runtime_lane(m,files,D,ri,wit,require_lineage,project)
    scoped_declaration(D,ri,RT.PLAN,RT.WORKER,RT.PLAN,RT.declaration(RT.PLAN,ri))
    rp=exact_current(m,files,D,ri,wit,'runtime-plan',require_lineage);d=read(m,ri);r=d['scope'];wi=r['work']['id']
    wp,work,source,reading,assembly=canonical_work(m,files,D,wi,wit,require_lineage)
    need(r['work']==wp and r['source']==work['source'] and r['reading']==work['reading'] and wi in actual_ancestors(m,ri),'foreign runtime local source work ancestry')
    P=OP.scope(d,rp,source,reading,m.d['source']['event'])
    return dict(runtime=rp,metric_work=wp,metric_return=r['metric_return'],scene=r['scene'],source=d['scope']['source'],reading=d['scope']['reading'],source_event=r['source_event'],source_units=r['source_units'],source_events=r['source_events'],global_frames=r['global_frames'],global_native_range=r['local_native_range'],projected_source=r['projection_source'],projected_reading=r['projected_reader'],plan_sha256=P['plan_sha256'],plan_raw_sha256=W.sha(W.canon(P)),clock=assembly['clock'])

def plans_in(D,i,plan_decls):return ({i}|declaration_ancestors(D,i,local=True))&set(plan_decls)
def stage_scope(D,inputs,guards,construction=None,stage_id=None):
    """Choose exact declared constructor by all selected and guard IDs, never
    mode alone, artifact order or unrelated sibling. Ambiguous target holds."""
    direct=set(inputs);guard=set(guards)
    candidates=[]
    for i,(s,o) in D.items():
        if stage_id is not None and s['id']!=stage_id:continue
        if (s.get('diagnostic') and construction not in (set(GLOBAL_DIAGNOSTIC_MODES)|{'chapter-local-audio-work'})) or set(s.get('inputs',[]))!=direct or set(s.get('guard_inputs',[]))!=guard:continue
        if construction is not None and mode(s)!=construction:continue
        if s.get('diagnostic') and construction not in (set(GLOBAL_DIAGNOSTIC_MODES)|{'chapter-local-audio-work'}):continue
        if s['id'] not in {x['id'] for x in candidates}:candidates.append(s)
    return one_exact(candidates,'declared stage constructor with current direct and guard roster')

def whole_source_origin(m,files,D,roots,wit,require_lineage):
    A=m.d['artifacts'];full=set(roots)
    for i in list(full):full|=actual_ancestors(m,i,guards=True)
    si=one_exact({i for i in full if A[i]['kind']=='story-source'},'current whole-source normalized story')
    ri=one_exact({i for i in full if A[i]['kind']=='story-reading'},'current whole-source independent reading')
    sp=exact_current(m,files,D,si,wit,'normalize-source',require_lineage);rp=exact_current(m,files,D,ri,wit,'normalize-reading',require_lineage)
    need(si in actual_ancestors(m,ri),'foreign whole-source independent reader ancestry')
    a=SA.compile(read(m,si),read(m,ri))
    return dict(source=sp,reading=rp,source_event=m.d['source']['event'],canonical_scenes=[q['id'] for q in a['scenes']],clock=a['clock'],assembly_sha256=a['assembly_sha256'],native_range=[0,a['clock']['native_samples']-1])

def chapter_narrator_source(m,project,files,D,q,si,gi,wit,require_lineage):
    """Source-only canonical panel narration scope, before metric/runtime
    plans. Never substitute typed-story location partition or measured PCM."""
    from narration import chapter_scene_narration_record as N
    from studio import media_authority as MA,signer as SG
    from contextlib import nullcontext
    A=m.d['artifacts'];need(q in N.MODES and not gi and N.roles(q,(A[i]['kind'] for i in si)),'exact canonical chapter narrator source-only roles')
    if q==N.REQUEST:
        by={A[i]['kind']:i for i in si};roots=si
    else:
        qi=one_exact([i for i in si if A[i]['kind']==N.REQUEST],'current exact chapter narrator timing request')
        scoped_declaration(D,qi,N.REQUEST,N.WORKER,N.REQUEST,N.declaration(N.REQUEST,qi))
        with (MA.stage_scope(m,project,N.REQUEST,D[qi][1]) if require_lineage else nullcontext()):
            qp=exact_current(m,files,D,qi,wit,'chapter-narration-timing-request',require_lineage);requested=read(m,qi)
        roots=semantic(m,qi);need(not semantic(m,qi,True) and N.roles(N.REQUEST,(A[i]['kind'] for i in roots)),'foreign exact selected chapter timing request source roles')
        by={A[i]['kind']:i for i in roots}
        ai=one_exact([i for i in si if A[i]['kind']==N.AUDIO],'given exact original chapter narrator audio')
        need(not semantic(m,ai) and not semantic(m,ai,True) and {i for i,a in A.items() if a['kind']==N.AUDIO}=={ai},'foreign or ambiguous original narrator audio source')
    co=CH.prelocal_scope(m,files,D,roots,wit,require_lineage,project);wi=by[N.C.WORK]
    need(co['source_work']==pin(m,wi),'foreign exact canonical chapter narrator documentary source work')
    with (MA.stage_scope(m,project,N.C.WORK,N.C.declaration(N.C.WORK,wi)) if require_lineage else nullcontext()):
        w=read(m,wi);package=read(m,co['chapter_source']['id']);src=read(m,co['normalized']['id']);rd=read(m,co['reading']['id'])
        request=package['request'];scope=N.C.source_scope(request,src,rd)
        need(w['scene_scope']==scope and w['jobs']==N.C.jobs(scope),'current chapter narrator panel and design source roster differs')
        natural,timing=N.T.request(request,src,rd)
    original=by['audio-intent'];need({i for i,a in A.items() if a['kind']=='audio-intent'}=={original} and not semantic(m,original) and not semantic(m,original,True) and wit(original,'audio-intent'),'exact current given original chapter audio intent')
    intent=read(m,original);need(intent.get('narration')=='spoken' and intent.get('effects') is True and intent.get('source_speech','narrator_only')=='narrator_only','exact chapter narrator-only original source intent')
    mi=by[N.R.SOURCE];need(not semantic(m,mi) and not semantic(m,mi,True),'foreign chapter original narration metadata source')
    if q==N.NARRATOR:
        need(requested['format']==N.rules(N.REQUEST) and requested['work']==co['source_work'] and requested['source']==co['chapter_source'] and requested['reading']==co['reading'] and requested['source_event']==co['source_event'] and requested['global_audio_intent']==pin(m,original) and requested['original_metadata']==pin(m,mi) and requested['timing']['request']==timing and requested['actual_pcm_verified'] is False and requested['independent_review_verified'] is False and requested['production_release'] is False,'stale or foreign current original canonical chapter narration timing request')
        if require_lineage:need(requested['source_scope_sha256']==SG.digest(m.source_scope()),'foreign original narrator owner source grant')
    ordered=[x['scene'] for x in natural['scenes']]
    need(ordered==[x['scene'] for x in scope['scenes']],'canonical chapter narrator scene roster differs')
    clock=dict(plan_fps=24,native_hz=[240,1],new_plan_frames=natural['new_frames'],exports=natural['exports'],authority='NEW_NATURAL_LOCAL_PROPOSAL_NOT_MEASURED_NARRATION')
    return dict(**co,source=co['normalized'],canonical_scenes=ordered,clock=clock,schedule_sha256=natural['schedule_sha256'],native_range=natural['native_range'],original_audio_intent=pin(m,original),original_metadata=pin(m,mi),measured_narration_verified=False,production_release=False)

def current_pcm_package(m,files,D,st,si,gi,wit,require_lineage):
    """Only unselected siblings of a selected, current effects track may guard a mix."""
    from studio import chapter_sound_requests as sound
    need(global_mode(st)==sound.MIX.PCM and sound.pcm_guard_shape(st)
         and set(st['inputs'])==si and set(st['guard_inputs'])==gi,
         'exact selected and guarded effects package required')
    stages={}
    for stage,_ in D.values():
        need(stages.setdefault(stage['id'],stage)==stage,'conflicting sound producer IDs')
    need(sound.pcm_siblings(stages.values(),st['inputs'],gi),'unrelated sound guard')
    artifacts=m.d['artifacts']
    selected=[pin(m,i) for i in st['inputs']]
    guards=[pin(m,i) for i in st['guard_inputs']]
    need(sound.pcm_receipt_siblings(selected,guards,artifacts),'unrelated sound generation')
    for i in gi|{p['id'] for p in selected if p['kind']==sound.SC.STEMS[sound.EFFECTS]}:
        need(i in D and i in files and artifacts[i]['id']==i,'missing declared sound sibling')
        exact_current(m,files,D,i,wit,require_lineage=require_lineage)
        actual_ancestors(m,i,guards=True)
    return True


def whole_source_admission(m,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage,plan_decls,*,profile=None):
    """Selected whole-source constructor must bind all canonical scene
    lanes, not a subset or a local plan hidden in a guard. Actual global
    admission/physical/visual/audio approval remains each real gate's job."""
    q=global_mode(st);need(q in GLOBAL_ADMISSION_MODES,'not a current explicit whole-source admission constructor')
    ordered=[s['id'] for s in assembly['scenes']];need(set(lanes)==set(ordered),'whole-source constructor missing current canonical source scene lane')
    expected={lanes[s]['plan_id'] for s in ordered};need(pd==expected and all(lanes[s]['plan'] is not None for s in ordered),'whole-source constructor must select all exact current ordinary local plans (one or many)')
    if q=='approved-scene-global-audio-pcm':
        current_pcm_package(m,files,D,st,si,gi,wit,require_lineage)
    else:
        need(not gi,'whole-source local proof is guard-only')
    global_roles(q,m,si)
    ancestry=set(si)|set(gi)
    for j in list(ancestry):ancestry|=actual_ancestors(m,j,guards=True)
    need(not any(m.d['artifacts'][j]['kind'] in (CH.MW.KIND,CH.RT.PLAN,CH.RT.STAGE,CAB.KIND,'approved-chapter-global-source-scope') for j in ancestry),'canonical chapter source cannot be relabeled as typed-original whole-source admission')
    origin=whole_source_origin(m,files,D,si,wit,require_lineage)
    need(origin['source']==work['source'] and origin['reading']==work['reading'] and origin['source_event']==work['source_event'] and origin['canonical_scenes']==ordered and origin['clock']==assembly['clock'],'foreign whole-source selected source/reader/canonical clock')
    from film import scene_global_visual_admission as VA
    visual,video=(VA.PROP_RENDERED,VA.PROP_VIDEO) if profile=='ordinary-prop' else ('rendered','video')
    selected_by_scene={s:[] for s in ordered};shared=[]
    for i in sorted(si):
        scope=({i}|actual_ancestors(m,i))&expected
        need((({i}|actual_ancestors(m,i,guards=True))&set(plan_decls))<=expected,'foreign local source plan hidden in whole-source selected ancestry')
        k=m.d['artifacts'][i]['kind']
        if k in GLOBAL_ADMISSION_MODES or k in GLOBAL_SOURCE_MODES:
            need(i in D and global_mode(D[i][0])==k,'foreign exact shared whole-source predecessor declaration '+i)
            NRS.declared_current(m,files,i,D[i],require_lineage=require_lineage)
            global_roles(k,m,semantic(m,i))
            if k in GLOBAL_ADMISSION_MODES:need(scope==expected,'shared whole-source predecessor omitted an exact current canonical scene '+i)
            else:need(not scope,'source-only original narrator carries foreign ordinary scene ancestry')
            shared.append(pin(m,i));continue
        # A same-scene local audio intent has RT.PLAN ancestry but no
        # ordinary plan ancestor. Assign it using exact current runtime pin,
        # not a guessed actor/location or first scene.
        if not scope:
            rs=({i}|actual_ancestors(m,i))&{lanes[s]['runtime']['id'] for s in ordered}
            if len(rs)==1:scope={lanes[s]['plan_id'] for s in ordered if lanes[s]['runtime']['id'] in rs}
        if len(scope)==1:
            pi=next(iter(scope));sid=one_exact([s for s in ordered if lanes[s]['plan_id']==pi],'canonical scene of exact selected whole-source frontier')
            exact_lane_ancestry(m,[i],lanes[sid]);selected_by_scene[sid].append(pin(m,i))
        else:shared.append(pin(m,i))
    if q=='approved-scene-global-audio-admission':
        for s in ordered:need(Counter(x['kind'] for x in selected_by_scene[s])==Counter({'approved-scene-local-audio-intent':1,'approved-scene-local-effects-master':1}),'missing/mixed exact same-scene local approved audio role pair '+s)
    elif q=='approved-scene-global-audio-pcm':
        for s in ordered:need(Counter(x['kind'] for x in selected_by_scene[s])==Counter({'sound-worker-pcm':1}),'missing/mixed exact local effects PCM source '+s)
    elif q=='approved-scene-global-state-admission':
        from world import approved_native_state_join as J
        for s in ordered:need(Counter(x['kind'] for x in selected_by_scene[s])==Counter({J.KIND:1}),'missing/mixed exact source-local approved state join '+s)
        need(Counter(x['kind'] for x in shared)==Counter({MW.KIND:1}),'foreign whole-source state metric work role')
    elif q=='approved-scene-global-visual-admission':
        for s in ordered:
            local=selected_by_scene[s];want=Counter({'plan-2':1,'motion':1,'camera':1,'shot-plan':1,'native-obligation-intent':1,visual:1,video:3})
            need(Counter(x['kind'] for x in local)==want,'missing/mixed exact canonical local all-rate visual scope '+s)
            need({D[x['id']][1].get('fps') for x in local if x['kind']==video}=={24,48,60},'missing or duplicate exact local delivery rate '+s)

    elif q in ('scene-global-visual-clip','approved-scene-global-visual-master','approved-scene-global-visual-review'):
        from film import scene_global_visual_master as VM,scene_global_visual_review as VR,scene_global_visual_admission as VA
        rate=st['makes'][0]['fps']
        need(rate in (24,48,60),'invalid exact whole-source visual delivery rate')
        # All shared predecessors from the same exact canonical source;
        # rate-bearing records must use this exact requested rate.
        for x in shared:
            if x['kind'] in (VM.CLIP,VM.MASTER,VR.KIND):
                need(x['id'] in D and D[x['id']][1].get('fps')==rate,'foreign shared whole-source visual delivery rate')
        if q==VM.CLIP:
            for s in ordered:
                local=selected_by_scene[s]
                need(Counter(x['kind'] for x in local)==Counter({video:1}) and D[local[0]['id']][1].get('fps')==rate,'missing/mixed exact local scene video at requested global rate '+s)
        else:need(not any(selected_by_scene.values()),'whole-source visual master/review must select shared exact predecessors only')
    elif q in ('approved-scene-global-mux-admission','approved-scene-global-mux-output','approved-scene-global-mux-decoded'):
        from film import scene_global_mux as GM
        rate=st['makes'][0]['fps'];need(rate in (24,48,60),'invalid exact global mux rate')
        need(not any(selected_by_scene.values()),'whole-source mux requires shared exact global predecessors, never local clip/master substitutes')
        want=Counter(GM.BASE.values())
        if q in (GM.OUTPUT,GM.DECODED):want[GM.ADMISSION]=1
        if q==GM.DECODED:want[GM.OUTPUT]=1
        need(Counter(x['kind'] for x in shared)==want and want.get('approved-scene-global-state-admission')==1,'exact approved global state, visual and audio scope mandatory for mux')
        for x in shared:
            o=D[x['id']][1]
            if x['kind'] in ('scene-global-visual-clip','approved-scene-global-visual-master','approved-scene-global-visual-review',GM.ADMISSION,GM.OUTPUT):
                need(o.get('fps')==rate,'foreign shared whole-source mux delivery rate')
    elif q in ('approved-scene-global-final-playback-review','approved-scene-global-final-playback-complete'):
        from film import scene_global_final_review as F
        need(not any(selected_by_scene.values()),'whole-source final mixed review requires only exact shared global predecessor roles')
        if q==F.REVIEW:
            rate=st['makes'][0]['fps'];need(rate in (24,48,60) and all(D[x['id']][1].get('fps')==rate for x in shared),'foreign exact shared final mixed delivery rate')
        else:
            need({D[x['id']][1].get('fps') for x in shared}=={24,48,60} and len(shared)==3,'missing/duplicate exact independently reviewed final delivery rates')
    # Prior global admission/combined artifact may carry all lanes as
    # selected ancestry; keep it explicit shared rather than invent a
    # scene-local role. Every plan must exist in selected ancestry.
    return dict(mode=q,constructor=st['id'],source=origin,selected=sorted(si),guards=sorted(gi),scenes=[dict(scene=s,plan=lanes[s]['plan'],source_units=lanes[s]['source_units'],source_events=lanes[s]['source_events'],global_frames=lanes[s]['global_frames'],global_native_range=lanes[s]['global_native_range'],direct_selected=selected_by_scene[s]) for s in ordered],shared=shared,global_composition_verified=False,production_release=False)

def chapter_whole_source(m,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage):
    from studio import chapter_global_source_scope as GS
    need(global_mode(st)==GS.MODE and assembly.get('origin')==CH.ORIGIN,'exact canonical chapter source-only whole-source constructor required')
    global_roles(GS.MODE,m,si)
    ordered=[x['id'] for x in assembly['scenes']]
    need(set(ordered)==set(lanes) and all(lanes[s]['origin']==CH.ORIGIN and lanes[s]['plan'] for s in ordered),'missing/foreign canonical chapter local source lanes')
    current={lanes[s]['plan_id'] for s in ordered};need(pd==current and not gi,'whole canonical chapter source cannot use guard-only local role')
    wi=one_exact({i for i in si if m.d['artifacts'][i]['kind']==CH.MW.KIND},'current canonical chapter whole metric work')
    want={wi}|current|{lanes[s]['runtime']['id'] for s in ordered}
    need(si==want and all(lanes[s]['metric_work']['id']==wi for s in ordered),'exact ordinary chapter plan/runtime pairs and same source metric work required')
    rows=[]
    for s in ordered:
        lane=lanes[s];pi,ri=lane['plan_id'],lane['runtime']['id'];need(semantic(m,pi)=={ri},'foreign current chapter ordinary plan runtime selected ancestor')
        exact_lane_ancestry(m,[pi,ri],lane)
        rows.append(dict(scene=s,plan=lane['plan'],source_units=lane['source_units'],source_events=lane['source_events'],source_panels=lane['source_panels'],global_frames=lane['global_frames'],global_native_range=lane['global_native_range'],direct_selected=[pin(m,i) for i in (pi,ri)]))
    source=dict(origin=CH.ORIGIN,source=work['normalized'],reading=work['reading'],chapter_source=work['source'],chapter_record=work['chapter_record'],source_event=work['source_event'],canonical_scenes=ordered,clock=assembly['clock'],schedule_sha256=assembly['schedule_sha256'],native_range=[0,assembly['clock']['new_plan_frames']*10],**({'narration_timing':work['narration_timing']} if 'narration_timing' in work else {}))
    return dict(mode=GS.MODE,constructor=st['id'],source=source,selected=sorted(si),guards=[],scenes=rows,shared=[pin(m,wi)],global_composition_verified=False,production_release=False)

def chapter_current_source_predecessor(m,project,files,D,ci,pd,lanes,work,assembly,wit,require_lineage):
    from studio import chapter_global_source_scope as C,media_authority as MA
    from contextlib import nullcontext
    need(ci in D and global_mode(D[ci][0])==C.MODE,'foreign exact canonical chapter global source predecessor')
    st,o=D[ci]
    with (MA.stage_scope(m,project,C.MODE,o) if require_lineage else nullcontext()):
        cp=exact_current(m,files,D,ci,wit,'chapter-global-source-scope',require_lineage)
        base=chapter_whole_source(m,files,D,st,semantic(m,ci),semantic(m,ci,True),pd,lanes,work,assembly,wit,require_lineage)
        doc=read(m,ci)
        need(doc['format']==C.RULES and doc['origin']==CH.ORIGIN and doc['scope_sha256']==C.X.sha({k:v for k,v in doc.items() if k!='scope_sha256'}) and doc['current_source_scope_verified'] is True and doc['source_panel_coverage_verified'] is True and doc['production_release'] is False,'current actual canonical chapter global source proof required')
        need(doc['source_work']==next(iter(lanes.values()))['metric_work'] and doc['source']==work['source'] and doc['normalized']==work['normalized'] and doc['reading']==work['reading'] and doc['chapter_record']==work['chapter_record'] and doc['source_event']==work['source_event']==m.d['source']['event'] and doc['schedule_sha256']==assembly['schedule_sha256'] and doc['clock']==assembly['clock'] and doc['global_native_range']==base['source']['native_range'],'foreign current canonical chapter source/clock')
        need([r['scene'] for r in doc['scenes']]==[r['scene'] for r in base['scenes']],'canonical chapter global source scope omitted/reordered local scene')
        if 'narration_record' in work:
            need(doc.get('narration_timing')==work['narration_timing'] and doc.get('original_narrator_clock_verified') is True and doc['narration_timing_verified'] is False,'current timed chapter source must bind independently verified original narrator clock, not actual delivered audio')
        else:need('narration_timing' not in doc and not doc.get('original_narrator_clock_verified'),'natural chapter source cannot claim measured narrator clock')
        for d,row in zip(doc['scenes'],base['scenes']):
            lane=lanes[row['scene']]
            need(d['plan']==lane['plan'] and d['runtime']==lane['runtime'] and d['metric_return']==lane['metric_return'] and d['source_panels']==row['source_panels'] and d['source_units']==row['source_units'] and d['source_events']==row['source_events'] and d['global_frames']==row['global_frames'] and d['global_native_range']==row['global_native_range'],'foreign current exact canonical chapter global source local row')
        return cp,doc,base

def chapter_global_audio_diagnostic(m,project,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage):
    from finish import chapter_global_audio_work as A
    need(global_mode(st)==A.MODE and not gi and assembly.get('origin')==CH.ORIGIN,'exact diagnostic canonical chapter global audio constructor only')
    global_roles(A.MODE,m,si)
    ci=one_exact({i for i in si if m.d['artifacts'][i]['kind']==A.C.KIND},'current global canonical chapter source')
    ai=one_exact({i for i in si if m.d['artifacts'][i]['kind']=='audio-intent'},'exact original given chapter audio intent')
    need({i for i,x in m.d['artifacts'].items() if x['kind']=='audio-intent'}=={ai} and not semantic(m,ai) and not semantic(m,ai,True),'foreign/ambiguous original source-wide chapter audio intent')
    need(wit(ai,'audio-intent'),'current independent original audio intent gate held')
    cp,doc,base=chapter_current_source_predecessor(m,project,files,D,ci,pd,lanes,work,assembly,wit,require_lineage)
    need(doc['clock']['authority']=='NEW_NATURAL_LOCAL_PROPOSAL_NOT_MEASURED_NARRATION' and doc['narration_timing_verified'] is False and doc['physical_verified'] is False and doc['visual_verified'] is False,'chapter audio diagnostic requires natural source clock, not synthesized measured timing')
    rows=[dict(r,direct_selected=[]) for r in base['scenes']]
    source=dict(base['source'],chapter_scope=cp,join_sha256=doc['scope_sha256'])
    return dict(mode=A.MODE,constructor=st['id'],source=source,selected=sorted(si),guards=[],scenes=rows,shared=[cp,pin(m,ai)],diagnostic=True,actual_audio_verified=False,actual_narrator_verified=False,global_composition_verified=False,production_release=False)

def chapter_whole_state(m,project,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage,chapter_audio=None):
    from world import chapter_global_state_admission as G,approved_native_state_join as J
    from studio import chapter_global_source_scope as C
    need(global_mode(st)==G.MODE and not gi and assembly.get('origin')==CH.ORIGIN,'exact canonical chapter whole-source state constructor required')
    global_roles(G.MODE,m,si)
    A=m.d['artifacts'];ci=one_exact({i for i in si if A[i]['kind']==C.KIND},'direct current canonical chapter global source')
    cp,doc,base=chapter_current_source_predecessor(m,project,files,D,ci,pd,lanes,work,assembly,wit,require_lineage)
    ordered=[r['scene'] for r in base['scenes']];current={lanes[s]['plan_id'] for s in ordered};local={}
    for i in si-{ci}:
        need(A[i]['kind']==J.KIND and i in D and mode(D[i][0])==J.KIND,'exact current chapter local native state join producer required')
        exact_current(m,files,D,i,wit,'native-state-join',require_lineage)
        scope=lane_ancestors(m,[i],chapter_audio=chapter_audio,guards=False)&current
        pi=one_exact(scope,'exact ordinary chapter plan of local state join')
        sid=one_exact([s for s in ordered if lanes[s]['plan_id']==pi],'canonical chapter state scene')
        need(sid not in local and pi in semantic(m,i),'duplicate scene or guard-only local state ordinary plan')
        exact_lane_ancestry(m,[i],lanes[sid],lambda j:need(j==ci,'foreign shared chapter global source guard'),chapter_audio)
        local[sid]=pin(m,i)
    need(set(local)==set(ordered),'missing independent current chapter local state joins')
    rows=[dict(r,direct_selected=[local[r['scene']]]) for r in base['scenes']]
    source=dict(base['source'],chapter_scope=cp,join_sha256=doc['scope_sha256'])
    return dict(mode=G.MODE,constructor=st['id'],source=source,selected=sorted(si),guards=[],scenes=rows,shared=[cp],global_composition_verified=False,production_release=False)

def chapter_whole_visual(m,project,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage,chapter_audio=None):
    from film import scene_global_visual_admission as V,scene_global_visual_master as VM,scene_global_visual_review as VR
    from studio import chapter_global_source_scope as C
    q=global_mode(st);need(q in (V.MODE,VM.CLIP,VM.MASTER,VR.MODE) and not gi and assembly.get('origin')==CH.ORIGIN,'exact canonical chapter global visual constructor required')
    global_roles(q,m,si)
    full=set(si)
    for i in si:full|=actual_ancestors(m,i)
    A=m.d['artifacts']
    need(not any(A[i]['kind'] in (MW.KIND,RT.PLAN,RT.STAGE,ACTOR) for i in full),'typed-original source role cannot be relabeled as canonical chapter global visual scope')
    ci=one_exact({i for i in full if A[i]['kind']==C.KIND},'current independent canonical chapter visual source scope')
    cp,doc,base=chapter_current_source_predecessor(m,project,files,D,ci,pd,lanes,work,assembly,wit,require_lineage)
    ordered=[r['scene'] for r in base['scenes']];current={lanes[s]['plan_id'] for s in ordered}
    local={s:[] for s in ordered};shared=[]
    for i in sorted(si):
        k=A[i]['kind'];anc={i}|actual_ancestors(m,i);scope=anc&current
        if i==ci or k in (V.KIND,VM.CLIP,VM.MASTER,VR.KIND):
            need(i in D and global_mode(D[i][0])==k,'foreign exact canonical chapter shared visual predecessor')
            NRS.declared_current(m,files,i,D[i],require_lineage=require_lineage)
            global_roles(k,m,semantic(m,i))
            need(ci in anc and scope==current,'shared whole chapter visual predecessor omits canonical current source/scene')
            if k==V.KIND:need(ci in semantic(m,i) and not any(A[j]['kind']==MW.KIND for j in semantic(m,i)),'chapter global visual admission must directly select current CGSS')
            shared.append(pin(m,i));continue
        scope=lane_ancestors(m,[i],chapter_audio=chapter_audio,guards=False)&current
        need(len(scope)==1,'whole chapter local visual role has no unique exact local ordinary plan')
        sid=one_exact([s for s in ordered if lanes[s]['plan_id'] in scope],'current exact chapter local visual scene')
        exact_lane_ancestry(m,[i],lanes[sid],lambda j:need(j==ci,'foreign shared chapter global source guard'),chapter_audio);local[sid].append(pin(m,i))
    if q==V.MODE:
        need([x['id'] for x in shared]==[ci],'chapter global visual admission requires directly selected canonical chapter source scope')
        for sid in ordered:
            want=Counter({'plan-2':1,'motion':1,'camera':1,'shot-plan':1,'native-obligation-intent':1,'rendered':1,'video':3})
            r=local[sid];need(Counter(x['kind'] for x in r)==want,'missing/mixed exact canonical chapter all-rate local visual roles '+sid)
            need({D[x['id']][1].get('fps') for x in r if x['kind']=='video'}=={24,48,60},'missing or duplicate exact chapter local visual delivery rate '+sid)
    else:
        rate=st['makes'][0]['fps'];need(rate in (24,48,60),'wrong exact chapter global visual rate')
        for x in shared:
            if x['kind'] in (VM.CLIP,VM.MASTER,VR.KIND):need(D[x['id']][1].get('fps')==rate,'foreign canonical chapter shared visual delivery rate')
        if q==VM.CLIP:
            for sid in ordered:
                r=local[sid];need(Counter(x['kind'] for x in r)==Counter({'video':1}) and D[r[0]['id']][1].get('fps')==rate,'missing/foreign same-scene chapter local video at requested rate '+sid)
        else:need(not any(local.values()),'chapter whole-source visual successor cannot consume local singleton video/master')
    rows=[dict(r,direct_selected=local[r['scene']]) for r in base['scenes']]
    source=dict(base['source'],chapter_scope=cp,join_sha256=doc['scope_sha256'])
    return dict(mode=q,constructor=st['id'],source=source,selected=sorted(si),guards=[],scenes=rows,shared=shared,global_composition_verified=False,production_release=False)

def chapter_whole_delivery(m,project,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage,chapter_audio=None):
    """Exact existing chapter audio, mux and aggregate playback modes.
    Every actual selected local clip is assigned to its canonical scene;
    all shared source roles remain shared, even for a single scene."""
    from finish import scene_global_audio_production as G,scene_global_audio_mix as AM,chapter_local_audio_intent as CI,scene_local_effects_master as LM
    from narration import chapter_scene_narration_record as N
    from studio import chapter_global_source_scope as C
    from film import scene_global_mux as M,scene_global_final_review as F
    from studio import chapter_sound_requests as sound
    q=global_mode(st)
    need(q in (G.KIND,*AM.MODES,*M.MODES,*F.MODES) and set(st.get('guard_inputs',[]))==gi,
         'exact canonical chapter whole-source delivery constructor required')
    if gi:
        need(q==AM.PCM and sound.pcm_siblings(project['stages'],st['inputs'],gi),
             'exact guarded chapter effects siblings required')
        for i in gi:
            exact_current(m,files,D,i,wit,require_lineage=require_lineage)
    global_roles(q,m,si)
    A=m.d['artifacts'];full=set(si)
    for i in si:full|=actual_ancestors(m,i)
    ci=one_exact({i for i in full if A[i]['kind']==C.KIND},'current canonical chapter global source')
    cp,doc,base=chapter_current_source_predecessor(m,project,files,D,ci,pd,lanes,work,assembly,wit,require_lineage)
    ordered=[r['scene'] for r in base['scenes']];current={lanes[s]['plan_id'] for s in ordered};local={s:[] for s in ordered};shared=[]
    need(not any(A[i]['kind'] in (MW.KIND,RT.PLAN,RT.STAGE,ACTOR,'approved-scene-local-audio-intent','approved-scene-global-state-admission','approved-global-original-narrator') for i in full),'typed-original role cannot be relabeled as canonical chapter delivery')
    gates={G.KIND:'global-audio-admission',AM.PCM:'global-audio-pcm',AM.MASTER:'global-audio-master',M.V_ADMISSION:'global-visual-admission',M.V_CLIP:'global-visual-clip',M.V_MASTER:'global-visual-master',M.V_REVIEW:'global-visual-review',M.CHAPTER_STATE:'chapter-global-state-admission',M.ADMISSION:'global-av-mux-admission',M.OUTPUT:'global-av-mux-output',M.DECODED:'global-av-mux-decoded',F.REVIEW:'global-final-playback-review'}
    shared_docs={}
    for i in sorted(si):
        k=A[i]['kind'];anc={i}|actual_ancestors(m,i)
        if i==ci:shared.append(cp);continue
        if k in gates:
            need(i in D and global_mode(D[i][0])==k and ci in anc and anc&current==current,'foreign or incomplete current shared canonical chapter delivery predecessor')
            exact_current(m,files,D,i,wit,gates[k],require_lineage);global_roles(k,m,semantic(m,i))
            if k not in (AM.PCM,M.V_CLIP,M.OUTPUT):
                d=read(m,i);need(d.get('origin')==CH.ORIGIN and d.get('source_work')==cp and d.get('source')==doc['source'] and d.get('reading')==doc['reading'] and d.get('source_event')==doc['source_event'] and d.get('join_sha256')==doc['scope_sha256'] and d.get('global_native_range')==doc['global_native_range'] and d.get('production_release') is False,'foreign shared chapter delivery source/clock metadata')
                shared_docs[k]=d
            shared.append(pin(m,i));continue
        if k=='audio-intent':
            need(q==G.KIND and {j for j,a in A.items() if a['kind']==k}=={i} and not semantic(m,i) and not semantic(m,i,True) and wit(i,'audio-intent'),'foreign exact original given chapter audio intent')
            shared.append(pin(m,i));continue
        if k==N.NARRATOR:
            need(q==G.KIND and doc.get('narration_timing')==pin(m,i) and doc.get('original_narrator_clock_verified') is True and not anc&current and wit(i,'chapter-narration-timing'),'foreign or unadopted original chapter narrator')
            shared.append(pin(m,i));continue
        if k==N.AUDIO:
            need(q==AM.PCM and doc.get('narration_timing') and not anc&current,'foreign original chapter narrator PCM')
            shared.append(pin(m,i));continue
        scope=lane_ancestors(m,[i],chapter_audio=chapter_audio,guards=False)&current
        sid=one_exact([s for s in ordered if lanes[s]['plan_id'] in scope],'exact single canonical chapter delivery scene')
        exact_lane_ancestry(m,[i],lanes[sid],lambda j:need(j==ci,'foreign shared chapter source guard'),chapter_audio)
        if k==CI.KIND:
            need(q==G.KIND and chapter_audio is not None,'foreign chapter local audio intent in global constructor')
            chapter_audio(i,ci)
        elif k==LM.KIND:
            need(q==G.KIND and i in D and mode(D[i][0])==LM.MODE,'foreign exact chapter local effects master')
            exact_current(m,files,D,i,wit,'scene-local-effects-master',require_lineage)
            d=read(m,i);need(d.get('origin')==CH.ORIGIN and d.get('chapter_scope')==cp and d.get('ordinary_plan')==lanes[sid]['plan'] and d.get('scene')==sid and d.get('production_release') is False,'foreign exact local chapter effects approved scope')
        elif k=='sound-worker-pcm':need(q==AM.PCM,'foreign local PCM in global constructor')
        else:raise ValueError('foreign local role in chapter global delivery '+k)
        local[sid].append(pin(m,i))
    if q==G.KIND:
        need(Counter(x['kind'] for x in shared)==Counter({C.KIND:1,'audio-intent':1,**({N.NARRATOR:1} if doc.get('narration_timing') else {})}),'wrong current chapter audio source/narrator roster')
        for sid in ordered:
            r=local[sid];need(Counter(x['kind'] for x in r)==Counter({CI.KIND:1,LM.KIND:1}),'missing exact chapter local intent/effects pair '+sid)
            ii=one_exact([x['id'] for x in r if x['kind']==CI.KIND],'local audio intent');mi=one_exact([x['id'] for x in r if x['kind']==LM.KIND],'local effects master')
            need(ii in semantic(m,mi),'foreign or guard-only local effects intent')
    elif q==AM.PCM:
        a=shared_docs[G.KIND];expected=AM.selected_pcm(a)
        need([i for i in st['inputs'] if A[i]['kind']!=G.KIND]==[p['id'] for p in expected],
             'wrong current chapter effects order')
        want={p['id'] for p in expected};need(want==si-{x['id'] for x in shared if x['kind']==G.KIND} and all(pin(m,p['id'])==p for p in expected),'foreign, missing or stale chapter local effects or original PCM role')
        need([r['scene'] for r in a['scenes']]==ordered,'foreign chapter audio scene roster')
        for s,r in zip(ordered,a['scenes']):need(local[s]==[r['effects']],'foreign exact canonical source scene effect PCM')
    else:
        need(not any(local.values()),'chapter whole-source master/mux/review cannot substitute local singleton')
        if q in M.MODES:
            need(any(x['kind']==M.CHAPTER_STATE for x in shared),'exact independently current canonical chapter state admission required')
            rate=st['makes'][0]['fps']
            for x in shared:
                if x['kind'] in (M.V_CLIP,M.V_MASTER,M.V_REVIEW,M.ADMISSION,M.OUTPUT):need(D[x['id']][1].get('fps')==rate,'foreign chapter shared exact mux rate')
        elif q==F.REVIEW:
            rate=st['makes'][0]['fps'];need(all(D[x['id']][1].get('fps')==rate for x in shared),'foreign chapter shared final review rate')
        elif q==F.COMPLETE:
            need(len(shared)==3 and {D[x['id']][1].get('fps') for x in shared}=={24,48,60},'missing/duplicate independently current chapter final playback rates')
            # All three distinct rates must share exact same source/state/audio
            # and visual admission, not just a coincidentally equal duration.
            ds=[read(m,x['id']) for x in shared]
            fields=('source','reading','source_event','source_work','join_sha256','global_samples','global_native_range','pcm_sha256')
            common=('state_admission','visual_admission','audio_admission','audio_master','audio_pcm')
            need(all(all(d[k]==ds[0][k] for k in fields) and all(d['roles'][k]==ds[0]['roles'][k] for k in common) and d['actual_full_mixed_playback_reviewed'] is True and d['actual_final_aggregate_review'] is True and d['owner_release_required'] is True for d in ds),'foreign/mixed independently reviewed chapter final source or common AV scope')
    rows=[dict(r,direct_selected=local[r['scene']]) for r in base['scenes']]
    source=dict(base['source'],chapter_scope=cp,join_sha256=doc['scope_sha256'])
    return dict(mode=q,constructor=st['id'],source=source,selected=sorted(si),guards=sorted(gi),scenes=rows,shared=shared,global_composition_verified=False,production_release=False)

def lane_ancestors(m,roots,*,chapter_guard=None,chapter_audio=None,guards=True):
    """Walk local ancestry, preserving selected edges. Only a verified
    canonical chapter source guard is a shared (not local) boundary."""
    A=m.d['artifacts'];full=set();active=set();walked=set()
    def walk(i):
        need(i not in active,'actual local scene graph cycle')
        if i in walked:return
        active.add(i)
        for j in semantic(m,i):
            if A[j]['kind']=='approved-chapter-global-source-scope' and A[i]['kind']=='approved-chapter-local-audio-intent' and chapter_audio is not None:
                chapter_audio(i,j);actual_ancestors(m,j,guards=True);full.add(j)
            else:walk(j)
        for j in semantic(m,i,True) if guards else ():
            if A[j]['kind']=='approved-chapter-global-source-scope' and chapter_guard is not None:
                chapter_guard(j)
                # Still validate every immutable semantic edge. Do not turn
                # sibling source plan/artifacts into selected local roles.
                actual_ancestors(m,j,guards=True)
                full.add(j)
            else:walk(j)
        active.remove(i);full.add(i);walked.add(i)
    for i in roots:walk(i)
    return full

def exact_lane_ancestry(m,roots,lane,chapter_guard=None,chapter_audio=None):
    """Check exact selected/guard ancestry; only separately verified full
    chapter source guard may span sibling scenes."""
    A=m.d['artifacts'];full=lane_ancestors(m,roots,chapter_guard=chapter_guard,chapter_audio=chapter_audio)
    expected={RT.PLAN:lane['runtime']['id'],G.LM.RETURN:lane['metric_return']['id'],MW.KIND:lane['metric_work']['id'],'story-source':lane['source']['id'],'story-reading':lane['reading']['id']}
    if lane.get('origin')==CH.ORIGIN:
        expected={CH.RT.PLAN:lane['runtime']['id'],CH.LM.RETURN:lane['metric_return']['id'],CH.MW.KIND:lane['metric_work']['id'],'story-source':lane['source']['id'],'story-reading':lane['reading']['id'],'chapter-source-record':lane['chapter_record']['id']}
        need(lane['chapter_source']['id'] in full,'canonical chapter package missing from local selected ancestry')
        need(not any(A[j]['kind'] in (RT.PLAN,RT.STAGE,G.LM.RETURN,MW.KIND,ACTOR) for j in full),'typed-original role hidden in canonical chapter-local ancestry')
    else:need(not any(A[j]['kind'] in (CH.RT.PLAN,CH.RT.STAGE,CH.LM.RETURN,CH.MW.KIND,CAB.KIND) for j in full),'chapter-origin role hidden in typed-original local ancestry')
    for k,i in expected.items():need({j for j in full if A[j]['kind']==k}<={i},'foreign exact source-local '+k+' in selected or guard ancestry')
    for j in full:
        if A[j]['kind']==RT.STAGE:need(semantic(m,j)=={expected[RT.PLAN],expected[G.LM.RETURN]},'foreign runtime stage scope hidden in local ancestry')
        if A[j]['kind']==CH.RT.STAGE:need(semantic(m,j)=={expected[CH.RT.PLAN],expected[CH.LM.RETURN]},'foreign chapter runtime stage scope hidden in local ancestry')
    return full

def current_delivery(m,files,D,lane,wit,require_lineage,rates,profile,plan_decls,chapter_guard=None,chapter_audio=None):
    """Exact all-rate local expected intent and actual per-rate evidence.
    Never infer the projection rate or let a local film become global."""
    A=m.d['artifacts'];pi=lane['plan_id'];duration=lane['global_frames'][1]-lane['global_frames'][0]
    need(profile in ('bloodshot','optical','ordinary-prop') and duration>0 and all(duration*r%24==0 for r in rates),'foreign source-local delivery profile or nonintegral local output clock')
    slots={str(r):dict(expected_frames=duration*r//24,video=None,film=None) for r in rates}
    result=dict(rates=slots,projection_rate=None,source_roles={},film=None)
    noiids=[i for i,q in D.items() if q[1]['kind']=='native-obligation-intent' and tuple(q[0].get('run',[]))==NRS.NOI_WORKER and not q[0].get('diagnostic') and plans_in(D,i,plan_decls)=={pi}]
    need(len(noiids)<=1,'ambiguous same-source local expected obligation intent')
    if not noiids or noiids[0] not in files:
        lane['pending'].append('native-obligation-intent');lane['pending'] += [f'film@{r}' for r in rates]+([f'video@{r}' for r in rates] if profile=='bloodshot' else []);return result
    i=noiids[0]
    try:
        from studio import native_obligation_intent as NOI
        from studio import role_output as RO
        need(RO.matches(D[i][1],NOI.declaration(i)),'foreign declared local expected intent path')
        ip=exact_current(m,files,D,i,wit,'native-obligations',require_lineage)
        exact_lane_ancestry(m,[i],lane,chapter_guard,chapter_audio)
        d=read(m,i);need(d['format']==NOI.RULES and d['authority']=='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT' and d['production_release'] is False and set(d['roles'])==set(NOI.ROLES) and d['roles']['plan']==lane['plan'],'foreign exact local expected obligation proof')
        need(set(d['rates'])==set(slots) and semantic(m,i)=={q['id'] for q in d['roles'].values()},'same-scene expected intent selected role or rate roster drift')
        for role,q in d['roles'].items():
            j=q['id'];need(q==pin(m,j) and q['kind']==NOI.ROLES[role] and pi in ({j}|actual_ancestors(m,j)) and plans_in(D,j,plan_decls)=={pi},'foreign exact local intent role '+role)
            NRS.exact_pin(m,j,files)
        for r,v in slots.items():
            actual=d['rates'][r];need(actual['fps']==int(r) and actual['frames']==v['expected_frames'],'foreign exact local expected frame count')
        exp=d['coverage']['export'];r=exp['fps'];need(type(r) is int and str(r) in slots and exp['frames']==slots[str(r)]['expected_frames'],'exact independently witnessed local legacy projection rate missing')
        result['projection_rate']=r;result['source_roles']={k:q['id'] for k,q in d['roles'].items()};result['source_roles']['native-obligation-intent']=i
        lane['roles']['native-obligation-intent']=ip
    except Exception as e:
        lane['problems'].append(dict(role='film',id=i,reason=str(e)));return result
    for role,work,kind,gates in [('video',NRS.VIDEO_WORKER,'video',('delivered',)),('film',NRS.FILM_WORKER.get(profile),'film',('timeline','final-decoded'))]:
        if work is None or role=='video' and profile!='bloodshot':continue
        all_kind=[j for j,q in D.items() if q[1]['kind']==kind and not q[0].get('diagnostic') and plans_in(D,j,plan_decls)=={pi}]
        declared=[j for j in all_kind if tuple(D[j][0].get('run',[]))==work]
        if set(all_kind)!=set(declared) or any(str(D[j][1].get('fps')) not in slots or type(D[j][1].get('fps')) is not int for j in declared):
            lane['problems'].append(dict(role='film',id=role,reason='foreign/mixed-profile or extra-rate same-scene declared delivery'))
            continue
        for r,slot in slots.items():
            hits=[j for j in declared if D[j][1].get('fps')==int(r)];need(len(hits)<=1,'duplicate declared local '+role+'@'+r)
            if not hits:lane['pending'].append(role+'@'+r);continue
            j=hits[0];v=dict(id=j,declared=True,current=False,witnessed=False);slot[role]=v
            if j not in files:lane['pending'].append(role+'@'+r);continue
            try:
                path=f'visual-{r}.mov' if role=='video' else f'masters/{r}/master.mov' if profile=='bloodshot' else f'optical-masters/{r}/master.mov'
                if role=='video':
                    from film import visual_video as VV
                    VV.declaration(D[j][1])
                else:need(D[j][1]['path']==path,'foreign declared local per-rate output path')
                exact_current(m,files,D,j,wit,None,require_lineage);v['current']=True
                scope=exact_lane_ancestry(m,[j],lane,chapter_guard,chapter_audio);need({pi,result['source_roles']['motion']}<=scope and (role!='film' or result['source_roles']['sound'] in scope),'foreign exact local delivery source/motion/sound scope')
                need(all(wit(j,g) for g in gates),'current independently witnessed local rate delivery missing')
                v['witnessed']=True
                if role=='film' and int(r)==result['projection_rate']:result['film']=j
            except Exception as e:lane['problems'].append(dict(role='film',id=j,reason=str(e)))
    return result

def role_types(origin=None):
    out={
        'plan':('plan-2','plan',OP.WORKER,OP.MODE),
        'layout':('metric-layout','layout',G.WORKER,G.LAYOUT),
        'stage':('stage','stage',G.WORKER,G.STAGE),
        'actor-binding':(ACTOR,'ordinary-local-actor-binding','assets/scene_ordinary_actor_binding.py',ACTOR),
        'movement':('motion','bound',MOTION_WORKER,MOTION),
        'camera':('camera','camera',MOTION_WORKER,CAMERA),
        # Existing registered native finishing workers; no inferred role by
        # generic kind. Additional exact source-local finishing modes can
        # be added once actual independently reviewed routes are enrolled.
        'soundtrack':('soundtrack','soundtrack','finish/sound_coordinator.py','sound-stems'),
        'pictures':('rendered','rendered','render/observed_render.py','observed-render'),
    }
    if origin==CH.ORIGIN:
        out.update(plan=('plan-2','plan',CH.OP.WORKER,CH.OP.PLAN),layout=('metric-layout','layout',CH.OP.WORKER,CH.OP.LAYOUT),stage=('stage','stage',CH.OP.WORKER,CH.OP.STAGE),**{'actor-binding':(CAB.KIND,'chapter-ordinary-local-actor-binding',CAB.WORKER,CAB.MODE)})
    return out

def typed_design_pair(project):
    """Rebuild the one factory design branch and its distinct source-local plan.

    This checks declarations only. The live selector still requires the exact
    current design producer and separate ordinary runtime witnesses.
    """
    from studio import typed_single_design as SD, typed_plan_bindings as TP
    by={s['id']:s for s in project['stages']}
    home=SD.TD._home(by)
    graph=PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
    # _original reconstructs the reader comparison and calls design_plan,
    # including runtime_scope -> restore -> ready for a one-world source.
    _,_,assembly=TP._original(project,home,graph)
    need(len(assembly['scenes'])==1,'design plan cannot accompany multiple local scenes')
    row,=TP._rows(graph,assembly,project)
    ids=SD._stages(by)
    original,=graph[1][ids['plan']]
    i=original['id']
    need(i!=row['plan'] and original['kind']=='plan-2' and
         by[ids['plan']]['run']==list(NRS.PLAN_WORKERS[0]),
         'distinct original typed design and projected scene plans required')
    selected,guards=graph[4:]
    need(all(i not in guards[s] and (i not in selected[s] or s in ids.values()) for s in by),
         'original design plan used as a scene input or guard')
    return i,row


def select(m,project,files,*,witness=None,inputs=None,guards=None,construction=None,stage_id=None):
    """Current source-local typed role registry. A witness override is only
    for isolated test fixtures; default uses live same-process gate/receipt.
    The local selection never declares source/physical/visual release."""
    A=m.d['artifacts'];D=NRS.declarations(project);require_lineage=witness is None
    wit=witness or (lambda i,g:NRS.witness_default(m,i,g))
    out=dict(format=RULES,applicable=False,scope=None,roles={},source_roles={},rates={},projection_rate=None,pending_roles=[],problems=[],lanes=[],global_composition_verified=False,production_release=False)
    plan_decls={i:p for i,p in D.items() if p[0].get('run') in (['{py}',OP.WORKER,OP.MODE],['{py}',CH.OP.WORKER,CH.OP.PLAN])}
    if not plan_decls and not (inputs is not None and (construction in (GLOBAL_SOURCE_MODES|GLOBAL_WHOLE_MODES) or construction in CH.DOCUMENTARY_MODES)):return out
    out['applicable']=True
    def issue(about,why,role='plan',code='NOT ON RECORD'):
        out['problems'].append(dict(code=code,about=about,detail=str(why)[:300],role={'layout':'plan','stage':'movement','actor-binding':'asset','native-obligation-intent':'film'}.get(role,role)))
    try:
        need(m.source_ok(),'current exact owner source grant required for source-local lane selection')
        origins={CH.ORIGIN if p[0].get('run')==['{py}',CH.OP.WORKER,CH.OP.PLAN] else 'typed-original' for p in plan_decls.values()}
        need(len(origins)<=1,'mixed canonical chapter and original typed plan declarations')
        origin=next(iter(origins),CH.ORIGIN if construction in CH.DOCUMENTARY_MODES else None);out['origin']=origin
        need(all(p[1]==(CH.OP.declaration(CH.OP.PLAN,i) if origin==CH.ORIGIN else OP.declaration(i)) and not p[0].get('diagnostic') for i,p in plan_decls.items()),'foreign ordinary local plan output declaration')
        foreign=[i for i,p in D.items() if p[1]['kind']=='plan-2' and not p[0].get('diagnostic') and i not in plan_decls]
        rates=PC.rates_of(project);out['rates']={str(r):dict(expected_frames=None,film=None,video=None) for r in rates}
        chosen_pi=None;si=set();gi=set();st=None;whole_mode=None;pd=set()
        shared_cache={}
        def shared_chapter_guard(ci):
            need(origin==CH.ORIGIN,'foreign chapter global guard in typed-original local scope')
            if ci in shared_cache:return shared_cache[ci]
            cohort={}
            for pi,(ps,_) in plan_decls.items():
                ri=one_exact(ps['inputs'],'chapter local runtime')
                r=runtime_lane(m,files,D,ri,wit,require_lineage,project)
                pp=exact_current(m,files,D,pi,wit,'plan',require_lineage)
                need(semantic(m,pi)=={ri} and pp['sha256']==r['plan_raw_sha256'] and read(m,pi)['plan_sha256']==r['plan_sha256'],'foreign exact ordinary chapter plan in shared guard')
                need(r['scene'] not in cohort,'ambiguous current chapter guard scene')
                cohort[r['scene']]=dict(r,plan=pp,plan_id=pi)
            wi=one_exact({r['metric_work']['id'] for r in cohort.values()},'current canonical chapter guard metric work')
            _,w,_,_,assembly=canonical_work(m,files,D,wi,wit,require_lineage,project)
            plans={j for j in actual_ancestors(m,ci) if j in plan_decls}
            cp,doc,_=chapter_current_source_predecessor(m,project,files,D,ci,plans,cohort,w,assembly,wit,require_lineage)
            for j in actual_ancestors(m,ci,guards=True):NRS.exact_pin(m,j,files)
            shared_cache[ci]=(cp,doc)
            return cp,doc
        chapter_guard=shared_chapter_guard if origin==CH.ORIGIN else None
        def chapter_audio_scope(st,selected,guard):
            from finish import chapter_local_audio_intent as A0,chapter_local_audio_work as A1
            from narration import chapter_scene_narration_record as N
            from studio import media_authority as MA
            from contextlib import nullcontext
            q=mode(st);u=A0 if q==A0.MODE else A1
            need(q in CHAPTER_LOCAL_AUDIO_MODES and st.get('run')==['{py}',u.WORKER,q] and (st.get('diagnostic') is True if u==A1 else not st.get('diagnostic')) and len(st['makes'])==1 and st['makes'][0]==u.declaration(st['makes'][0]['id']) and not guard and u.roles(A[i]['kind'] for i in selected),'foreign exact chapter-local audio constructor')
            by={A[i]['kind']:i for i in selected};ci,pi,ai=[by[k] for k in ('approved-chapter-global-source-scope','plan-2','audio-intent')]
            cp,doc=shared_chapter_guard(ci)
            need(pi in plan_decls and pi in semantic(m,ci),'foreign or guard-only current chapter local plan')
            row=one_exact([r for r in doc['scenes'] if r['plan']==pin(m,pi)],'current chapter local source/audio scene')
            need({i for i,a in A.items() if a['kind']=='audio-intent'}=={ai} and not semantic(m,ai) and not semantic(m,ai,True) and wit(ai,'audio-intent'),'current exact unique given original chapter audio intent required')
            intent=read(m,ai);need(intent.get('narration') in ('wordless','spoken'),'exact source audio intent missing')
            ni=by.get(N.NARRATOR);np=None;nar=None
            if ni is not None:
                with (MA.stage_scope(m,project,N.NARRATOR,N.declaration(N.NARRATOR,ni)) if require_lineage else nullcontext()):
                    np=exact_current(m,files,D,ni,wit,'chapter-narration-timing',require_lineage);nar=read(m,ni)
                need(nar['global_audio_intent']==pin(m,ai) and all(nar[k]==doc[k] for k in ('source','reading','source_event')),'foreign current original chapter narrator')
            if u==A0:
                mi=doc['source_work']['id'];ri=row['runtime']['id']
                A0.scope(doc,cp,read(m,mi),pin(m,mi),read(m,pi),pin(m,pi),read(m,ri),pin(m,ri),intent,pin(m,ai),nar,np,m.file(ai).read_bytes())
            else:
                need(not doc.get('original_narrator_clock_verified'),'natural chapter-local audio work cannot relabel timed source')
            return pi,ci,row
        def current_chapter_audio(i,ci):
            need(i in D and mode(D[i][0])=='approved-chapter-local-audio-intent','foreign chapter-local selected shared source boundary')
            from studio import media_authority as MA
            from contextlib import nullcontext
            with (MA.stage_scope(m,project,'approved-chapter-local-audio-intent',D[i][1]) if require_lineage else nullcontext()):
                exact_current(m,files,D,i,wit,'chapter-local-audio-intent',require_lineage)
                pi,j,row=chapter_audio_scope(D[i][0],semantic(m,i),semantic(m,i,True))
                need(j==ci,'foreign canonical chapter source edge')
                d=read(m,i);need(d['ordinary_plan']==pin(m,pi) and d['chapter_scope']==pin(m,ci) and d['scene']==row['scene'] and d['production_release'] is False and d['actual_sound_approved'] is False,'foreign current chapter local audio intent scope')
        chapter_audio=current_chapter_audio if origin==CH.ORIGIN else None
        def local_selected(ids):
            return lane_ancestors(m,ids,chapter_audio=chapter_audio,guards=False)

        def guard_scope(ids):
            local=set()
            for i in ids:
                if A[i]['kind']=='approved-chapter-global-source-scope' and chapter_guard is not None:
                    chapter_guard(i);actual_ancestors(m,i,guards=True);local.add(i)
                else:local|=lane_ancestors(m,[i],chapter_guard=chapter_guard,chapter_audio=chapter_audio)
            return local

        if inputs is not None:
            need(type(inputs) in (list,tuple,set) and len(inputs)==len(set(inputs)) and type(guards or []) in (list,tuple,set) and len(guards or [])==len(set(guards or [])),'duplicate or invalid actual constructor selection')
            si={i for i in inputs if A[i]['kind']!='code'};gi={i for i in (guards or []) if A[i]['kind']!='code'};need(not si&gi,'selected and guard-only semantic roles overlap')
            for i in si|gi:NRS.exact_pin(m,i,files)
            st=stage_scope(D,si,gi,construction,stage_id);whole_mode=global_mode(st)
            pd={j for i in si for j in ({i}|actual_ancestors(m,i)) if j in plan_decls}
            if whole_mode in GLOBAL_SOURCE_MODES:
                need(not pd and not any(({i}|actual_ancestors(m,i,guards=True))&set(plan_decls) for i in gi),'whole-source narrator source-only constructor cannot consume local plan/guard')
                full=set(si)|set(gi)
                for i in list(full):full|=actual_ancestors(m,i,guards=True)
                need(not any(A[i]['kind'] in (RT.PLAN,G.LM.RETURN,RT.STAGE,CH.RT.PLAN,CH.LM.RETURN,CH.RT.STAGE,CH.MW.KIND) for i in full),'whole-source narrator source-only constructor cannot consume local scene authority')
                global_roles(whole_mode,m,si)
                chapter_source=whole_mode in ('chapter-scene-narration-timing-request','approved-chapter-scene-narration-timing')
                need(chapter_source or not any(A[i]['kind'] in ('chapter-scene-design-work-orders','chapter-scene-asset-source-authority','chapter-source-record') for i in full),'canonical chapter narrator cannot use original typed source constructor')
                origin=chapter_narrator_source(m,project,files,D,whole_mode,si,gi,wit,require_lineage) if chapter_source else whole_source_origin(m,files,D,si,wit,require_lineage)
                out.update(scope='whole-source-source-construction',constructor=st['id'],global_constructor=dict(mode=whole_mode,source=origin,selected=sorted(si),guards=sorted(gi),production_release=False),canonical_scenes=origin['canonical_scenes'],clock=origin['clock'])
                if chapter_source:out['origin']=CH.ORIGIN;out['chapter_source_cohort']=origin
                return out
            if mode(st) in (OP.MODE,CH.OP.PLAN):
                pd={o['id'] for o in st['makes']};need(len(pd)==len(si)==1 and si==set(st['inputs']),'wrong exact ordinary local plan constructor')
            if not pd and whole_mode not in GLOBAL_WHOLE_MODES:
                need(not any(({i}|actual_ancestors(m,i,guards=True))&set(plan_decls) for i in gi),'ordinary local scope exists only hidden as guard')
                out['scope']='pre-local-construction';out['constructor']=st['id'];out['selected']=sorted(si);out['guards']=sorted(gi)
                local_ids=set(si)|set(gi)
                for i in local_ids.copy():local_ids|=actual_ancestors(m,i,guards=True)
                if origin==CH.ORIGIN:
                    out['chapter_source_cohort']=CH.prelocal_scope(m,files,D,si,wit,require_lineage,project)
                out['file_ids']=sorted(local_ids)
                return out
            if whole_mode not in GLOBAL_WHOLE_MODES:
                if mode(st) in CHAPTER_LOCAL_AUDIO_MODES:
                    need(origin==CH.ORIGIN,'chapter local audio cannot use typed-original source')
                    chosen_pi,local_audio_ci,_=chapter_audio_scope(st,si,gi)
                else:
                    need(not any(A[i]['kind']=='approved-chapter-global-source-scope' for i in si),'canonical chapter global source is guard-only for ordinary local stages')
                    chosen_pi=one_exact(local_selected(si)&set(plan_decls) if mode(st) not in (OP.MODE,CH.OP.PLAN) else pd,'selected ordinary source-local plan lane')
                need(not (guard_scope(gi)&set(plan_decls)-{chosen_pi}),'foreign source-local ordinary plan hidden in guard scope')
                need(not (local_selected(si-({local_audio_ci} if mode(st) in CHAPTER_LOCAL_AUDIO_MODES else set()))&set(plan_decls)-{chosen_pi}),'mixed actual source-local ordinary selected scope')
        if foreign:
            need(origin=='typed-original' and len(plan_decls)==len(foreign)==1,
                 'ordinary local lanes cannot silently mix global/nonlocal ordinary plan declarations')
            design,row=typed_design_pair(project)
            need(foreign==[design] and set(plan_decls)=={row['plan']} and design not in si|gi,
                 'foreign or substituted original design plan in local construction')
            need(design in files and design in A,'current original typed design plan required')
            exact_current(m,files,D,design,wit,'plan',require_lineage)
        need(len({p[0]['inputs'][0] for p in plan_decls.values() if len(p[0].get('inputs',[]))==1})==len(plan_decls),'duplicate declaration for same current runtime source role')
        lanes={};failures={}
        for pi,(plan_stage,o) in plan_decls.items():
            need(len(plan_stage.get('inputs',[]))==1 and not plan_stage.get('guard_inputs'),'ordinary local plan exact selected runtime producer only')
            ri=plan_stage['inputs'][0]
            rt=CH.RT if origin==CH.ORIGIN else RT
            scoped_declaration(D,ri,rt.PLAN,rt.WORKER,rt.PLAN,rt.declaration(rt.PLAN,ri))
            if ri not in files:
                out['pending_roles'].append('runtime:'+ri);continue
            try:ctx=runtime_lane(m,files,D,ri,wit,require_lineage,project)
            except Exception as e:
                failures[pi]=str(e)
                if pi==chosen_pi:raise
                continue
            sid=ctx['scene']
            need(sid not in lanes,'duplicate declared ordinary plan for the same canonical scene')
            if pi in files:
                try:
                    pp=exact_current(m,files,D,pi,wit,'plan',require_lineage)
                    need(semantic(m,pi)=={ri} and pp['sha256']==ctx['plan_raw_sha256'] and read(m,pi)['plan_sha256']==ctx['plan_sha256'],'ordinary local plan is not the same exact source projection')
                    ctx['plan']=pp
                except Exception as e:
                    failures[pi]=str(e);ctx['plan']=None
                    if pi==chosen_pi and mode(st) not in (OP.MODE,CH.OP.PLAN):raise
            else:ctx['plan']=None
            ctx['plan_id']=pi;ctx['roles']={};ctx['pending']=[];ctx['problems']=[]
            for role,(kind,gate,worker,workmode) in role_types(origin).items():
                hits=[i for i,q in D.items() if q[1]['kind']==kind and q[0].get('run')==['{py}',worker,workmode] and not q[0].get('diagnostic') and plans_in(D,i,plan_decls)=={pi}]
                if role=='plan':hits=[pi]
                elif role in ('layout','stage','actor-binding','movement','camera'):
                    all_kind=[i for i,q in D.items() if q[1]['kind']==kind and not q[0].get('diagnostic') and plans_in(D,i,plan_decls)=={pi}]
                    need(set(all_kind)==set(hits),'foreign generic ordinary source-local '+role+' declaration')
                need(len(hits)<=1,'duplicate declared same-scene ordinary '+role)
                if not hits or hits[0] not in files:ctx['pending'].append(role);continue
                j=hits[0]
                if role=='plan' and ctx['plan'] is None:ctx['pending'].append(role);continue
                try:
                    pp=exact_current(m,files,D,j,wit,gate,require_lineage)
                    need(j==pi or (pi in actual_ancestors(m,j) and local_selected([j])&set(plan_decls)=={pi}),'foreign or mixed actual ordinary scene ancestry')
                    exact_lane_ancestry(m,[j],ctx,chapter_guard,chapter_audio)
                    if origin==CH.ORIGIN and role=='actor-binding':
                        selected=semantic(m,j)
                        need({ctx['roles'][k]['id'] for k in ('plan','layout','stage')}<=selected and CAB.roles(A[i]['kind'] for i in selected),'chapter actor binding has foreign or guard-only current ordinary geometry')
                    if origin==CH.ORIGIN and role in ('movement','camera'):
                        selected=semantic(m,j);need(ctx['roles']['actor-binding']['id'] in selected and ctx['roles']['stage']['id'] in selected,'chapter native output missing exact directly selected chapter actor/stage')
                        need(not any(A[i]['kind']==ACTOR for i in selected),'original actor binding cannot substitute for canonical chapter actor')
                        need(ctx['roles']['layout' if role=='movement' else 'movement']['id'] in selected,'chapter native output missing exact local geometry/movement')
                    if origin==CH.ORIGIN and role=='soundtrack':
                        selected=semantic(m,j);local=one_exact([i for i in selected if A[i]['kind']=='approved-chapter-local-audio-intent'],'exact directly selected chapter local effects intent')
                        ci=one_exact([i for i in semantic(m,local) if A[i]['kind']=='approved-chapter-global-source-scope'],'exact current shared chapter source')
                        current_chapter_audio(local,ci)
                        need(not any(A[i]['kind'] in ('audio-intent','approved-scene-local-audio-intent','narration') for i in selected) and ctx['roles']['movement']['id'] in selected,'foreign original narration/intent in chapter local soundtrack')
                    if origin==CH.ORIGIN and role=='pictures':
                        selected=semantic(m,j)
                        need({ctx['roles'][k]['id'] for k in ('movement','camera')}<=selected and ctx['roles']['actor-binding']['id'] in actual_ancestors(m,j),'chapter rendered witness missing exact local motion/camera and approved chapter actor ancestry')
                    ctx['roles'][role]=pp
                except Exception as e:ctx['problems'].append(dict(role=role,id=j,reason=str(e)))
            ctx['delivery']=current_delivery(m,files,D,ctx,wit,require_lineage,rates,project.get('render_mode','bloodshot'),plan_decls,chapter_guard,chapter_audio)
            lanes[sid]=ctx
        out['lanes']=list(lanes.values())
        # One exact current whole-source M scope, independent of caller
        # ordering. Missing canonical lanes remain explicit final blockers.
        workids={q['metric_work']['id'] for q in lanes.values()}
        need(len(workids)<=1,'ordinary local lanes belong to different whole-source scopes')
        if not workids:
            for pi,why in failures.items():issue(pi,why)
            issue('scene-production','no current canonical source-local runtime lane');return out
        wi=next(iter(workids));wp,work,source,reading,assembly=canonical_work(m,files,D,wi,wit,require_lineage,project)
        ordered=[q['id'] for q in assembly['scenes']];need(set(lanes)<=set(ordered),'foreign local plan not present in canonical source')
        out['lanes']=[lanes[i] for i in ordered if i in lanes]
        out['source_work']=wp;out['source_event']=work['source_event'];out['canonical_scenes']=ordered;out['clock']=assembly['clock']
        if whole_mode in GLOBAL_DIAGNOSTIC_MODES:
            need(origin==CH.ORIGIN,'chapter global audio diagnostic cannot use typed-original source alias')
            out['global_constructor']=chapter_global_audio_diagnostic(m,project,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage)
            out.update(scope='whole-source-diagnostic-construction',constructor=st['id'],diagnostic=True,actual_audio_verified=False)
            issue('chapter-global-audio-work','independent actual chapter acoustic/narrator/audio admission remains held; diagnostic natural source only','film')
            return out
        if whole_mode in GLOBAL_ADMISSION_MODES:
            if whole_mode=='approved-chapter-global-source-scope':
                out['global_constructor']=chapter_whole_source(m,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage)
            elif origin==CH.ORIGIN and whole_mode=='approved-chapter-global-state-admission':
                out['global_constructor']=chapter_whole_state(m,project,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage,chapter_audio)
            elif origin==CH.ORIGIN and whole_mode in ('approved-scene-global-visual-admission','scene-global-visual-clip','approved-scene-global-visual-master','approved-scene-global-visual-review'):
                out['global_constructor']=chapter_whole_visual(m,project,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage,chapter_audio)
            elif origin==CH.ORIGIN and whole_mode in ('approved-scene-global-audio-admission','approved-scene-global-audio-pcm','approved-scene-global-audio-master','approved-scene-global-mux-admission','approved-scene-global-mux-output','approved-scene-global-mux-decoded','approved-scene-global-final-playback-review','approved-scene-global-final-playback-complete'):
                out['global_constructor']=chapter_whole_delivery(m,project,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage,chapter_audio)
            else:
                need(origin!=CH.ORIGIN,'whole-source actual chapter-origin admission requires dedicated canonical panel/source verification; no original typed relabel')
                out['global_constructor']=whole_source_admission(m,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage,plan_decls,profile=project.get('render_mode'))
            out['scope']='whole-source-construction';out['constructor']=st['id']
            # Do not waive local legacy obligations or require a fictitious
            # singleton. Separate exact all-lane coverage and actual global
            # constructor/aggregate proof remain owed.
            issue('whole-source-delivery','exact independent all-scene local frontier coverage and actual global composition remain required; no singleton projection','film')
            return out
        if inputs is None:
            out['scope']='whole-source'
            for pi,why in failures.items():issue(pi,why)
            for sid in ordered:
                if sid not in lanes:issue(sid,'canonical source scene has no current ordinary plan/runtime lane')
            if origin in ('canonical-chapter-panels','typed-original'):
                try:
                    final=final_playback_current(m,project,files,D,lanes,work,assembly,wit,require_lineage,plan_decls,chapter_audio)
                    if final is not None:out['global_final_playback']=final
                    else:out['pending_roles'].append('approved-scene-global-final-playback-complete')
                except Exception as e:issue('approved-scene-global-final-playback-complete',e,'film')
            else:out['pending_roles'].append('canonical-chapter-origin-complete-final-playback')
            issue('whole-source-delivery','exact all-scene global composition and independent all-rate final delivery/owner release mandatory; no singleton legacy projection','film')
            return out
        pi=chosen_pi
        lane=one_exact([q for q in lanes.values() if q['plan_id']==pi],'current selected canonical source-local lane')
        local_si=si-({local_audio_ci} if mode(st) in CHAPTER_LOCAL_AUDIO_MODES else set())
        exact_lane_ancestry(m,local_si|(gi-{i for i in gi if A[i]['kind']=='approved-chapter-global-source-scope' and chapter_guard is not None}),lane,chapter_guard,chapter_audio)
        guard_scope(gi)
        if origin==CH.ORIGIN and mode(st) in (MOTION,CAMERA):
            from motion import scene_ordinary_motion as SOM
            need(SOM.roles(mode(st),(A[i]['kind'] for i in si)) and lane['roles']['actor-binding']['id'] in si and lane['roles']['stage']['id'] in si and lane['roles']['layout' if mode(st)==MOTION else 'movement']['id'] in si,'exact current canonical chapter actor/geometry/motion direct scope required')
        out['scope']='local-construction';out['scene']=lane['scene'];out['constructor']=st['id'];out['selected']=sorted(si);out['guards']=sorted(gi)
        out['source_roles']={r:q['id'] for r,q in lane['roles'].items()};out['source_roles'].update(lane['delivery']['source_roles']);out['roles']={r:q['id'] for r,q in lane['roles'].items() if r in ('plan','movement','camera','pictures','soundtrack')}
        out['projection_rate']=lane['delivery']['projection_rate'];out['rates']=lane['delivery']['rates']
        if lane['delivery']['film'] is not None:out['roles']['film']=lane['delivery']['film']
        # Restrict legacy pack to this exact lane plus immutable selected
        # source/rig ancestry; whole-source sibling errors remain visible in
        # the independent global roster and never become another scene's pass.
        local_ids=lane_ancestors(m,local_si|{lane['runtime']['id']},chapter_guard=chapter_guard,chapter_audio=chapter_audio)|guard_scope(gi)|(si-local_si)
        for q in lane['roles'].values():
            i=q['id'];local_ids|=lane_ancestors(m,[i],chapter_guard=chapter_guard,chapter_audio=chapter_audio)
        for r in lane['delivery']['rates'].values():
            for q in (r['video'],r['film']):
                if q and q['current']:
                    i=q['id'];local_ids|=lane_ancestors(m,[i],chapter_guard=chapter_guard,chapter_audio=chapter_audio)
        out['file_ids']=sorted(local_ids)
        out['local_story']=[lane['projected_source'],lane['projected_reading']]
        out['local_story_authority']={'runtime':lane['runtime'],'source':lane['source'],'reading':lane['reading'],'source_event':lane['source_event'],'projection_not_independent_reader':True}
        if origin==CH.ORIGIN:out['local_story_authority'].update(origin=CH.ORIGIN,chapter_source=lane['chapter_source'],chapter_record=lane['chapter_record'],source_panels=lane['source_panels'],source_action_map=lane['source_action_map'],source_panel_roles=lane['source_panel_roles'])
        out['local_global_frames']=lane['global_frames'];out['local_global_native_range']=lane['global_native_range']
        for r in rates:out['rates'][str(r)]['expected_frames']=(lane['global_frames'][1]-lane['global_frames'][0])*r//24
        out['pending_roles']=list(lane['pending'])
        if mode(st)=='chapter-local-audio-work':
            out.update(scope='local-diagnostic-construction',diagnostic=True,actual_audio_verified=False,roles={},source_roles={})
            issue('chapter-local-audio-work','diagnostic source acoustic work never authorizes actual effects or narrator','film')
        for q in lane['problems']:issue(q['id'],q['reason'],q['role'])
        return out
    except Exception as e:
        out.update(scope=None,roles={},source_roles={},projection_rate=None);out.pop('file_ids',None);out.pop('local_story',None)
        issue('scene-production',e);return out

def final_playback_current(m,project,files,D,lanes,work,assembly,wit,require_lineage,plan_decls,chapter_audio=None):
    from film import scene_global_final_review as F
    from studio import media_authority as MA,signer as SG
    from contextlib import nullcontext
    hits=[i for i,(st,o) in D.items() if o['kind']==F.COMPLETE and st.get('run')==['{py}',F.WORKER,F.COMPLETE] and not st.get('diagnostic')]
    need(len(hits)<=1,'ambiguous whole-source all-rate final playback complete declaration')
    if not hits or hits[0] not in files:return None
    i=hits[0];st,o=D[i];need(global_mode(st)==F.COMPLETE,'foreign all-rate final playback complete declaration')
    with (MA.stage_scope(m,project,F.COMPLETE,o) if require_lineage else nullcontext()):
        p=exact_current(m,files,D,i,wit,'global-final-playback-complete',require_lineage)
        si=semantic(m,i);gi=semantic(m,i,True);pd={j for x in si for j in ({x}|actual_ancestors(m,x)) if j in plan_decls}
        chapter=assembly.get('origin')==CH.ORIGIN
        whole=chapter_whole_delivery(m,project,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage,chapter_audio) if chapter else whole_source_admission(m,files,D,st,si,gi,pd,lanes,work,assembly,wit,require_lineage,plan_decls,profile=project.get('render_mode'))
        doc=read(m,i);N=assembly['clock']['new_plan_frames']*10 if chapter else assembly['clock']['native_samples']-1
        need(doc['format']==F.rules(F.COMPLETE) and doc['authority']=='CURRENT_ALL_RATE_INDEPENDENT_WHOLE_SOURCE_AV_PLAYBACK_REVIEW_ONLY_NO_RELEASE' and doc['all_rates_independently_reviewed'] is True and doc['owner_release_required'] is True and doc['production_release'] is False,'foreign final complete playback authority')
        need(doc['source']==work['source'] and doc['reading']==work['reading'] and doc['source_event']==m.d['source']['event'] and doc['source_scope_sha256']==SG.digest(m.source_scope()) and doc['source_work']==(whole['source']['chapter_scope'] if chapter else next(iter(lanes.values()))['metric_work']) and doc['global_native_range']==[0,N] and doc['global_samples']==[0,N*200],'foreign canonical complete source or global clock')
        if chapter:
            need(doc['origin']==CH.ORIGIN and doc['normalized']==work['normalized'] and doc['chapter_record']==work['chapter_record'] and doc['metric_work']==next(iter(lanes.values()))['metric_work'] and doc['chapter_scope_sha256']==whole['source']['join_sha256'],'foreign canonical chapter complete source cohort')
            cg=read(m,whole['source']['chapter_scope']['id'])
            need(all(doc[k]==cg[k] for k in ('canonical_panels','credit_only_panels')) and ('narration_timing' in doc)==('narration_timing' in cg) and all(doc[k]==cg[k] for k in ('narration_timing','narration_clock_binding','original_narrator_clock_verified') if k in cg),'foreign complete chapter panel or measured narrator scope')
            roles=('state_admission','visual_admission','audio_admission','audio_master','audio_pcm')
            need(set(doc['common_roles'])==set(roles) and all(all(read(m,j)['roles'][k]==doc['common_roles'][k] for k in roles) for j in si),'foreign current complete chapter common AV/state role pin')
        need(set(doc['rates'])=={'24','48','60'} and {v['review']['id'] for v in doc['rates'].values()}==si,'foreign complete all-rate reviewed scope')
        for k,v in doc['rates'].items():
            j=v['review']['id'];need(v['review']==exact_current(m,files,D,j,wit,'global-final-playback-review',require_lineage) and D[j][1].get('fps')==int(k) and v['rate']==[int(k),1] and v['frames_n']==assembly['clock']['exports'][k],'stale/foreign independently reviewed exact final rate '+k)
        return dict(complete=p,source=whole['source'],rates={k:v['review'] for k,v in doc['rates'].items()},all_rates_independently_reviewed=True,owner_release_required=True,production_release=False)

def current_finding_artifact(m,f):
    e=f.get('evidence',{}) if isinstance(f,dict) else {};i=e.get('artifact') if isinstance(e,dict) else None;a=m.d['artifacts'].get(i)
    return i if a is not None and (e.get('version'),e.get('fingerprint'),e.get('sha256'))==(a['version'],a['fp'],a['sha256']) else None

def split_findings(m,selection,findings):
    """Separate only exact current named artifact findings of other lanes.
    Unknown, unbound, malformed, stale and shared-source rows stay visible.
    Global/invalid scopes always retain all raw findings.
    """
    if selection.get('scope') not in ('local-construction','pre-local-construction'):return list(findings),[]
    scope=set(selection['file_ids']);local=[];other=[]
    for f in findings:
        i=current_finding_artifact(m,f)
        (other if i is not None and i not in scope else local).append(f)
    return local,other

def constructor_frontiers(m,project,selection,files,*,require_lineage=True):
    """Find independently current local frontiers beneath an actual exact
    whole-source constructor. Every canonical scene is required; shared
    aggregate descendants are traversed, never treated as a local lane even
    when a story contains one scene. Only selected ancestry can select a
    frontier (guards remain obligations, not substitute evidence).
    """
    need(selection.get('scope')=='whole-source-construction','exact whole-source constructor scope required')
    c=selection['global_constructor'];D=NRS.declarations(project);A=m.d['artifacts']
    lanes={r['scene']:r for r in selection['lanes']};ordered=selection['canonical_scenes']
    need(set(lanes)==set(ordered) and [r['scene'] for r in c['scenes']]==ordered,'missing canonical local frontier lane')
    planids={r['plan_id']:r['scene'] for r in lanes.values()};runtimeids={r['runtime']['id']:r['scene'] for r in lanes.values()}
    candidates={s:set() for s in ordered};seen=set()
    chapter_guard=None;chapter_audio=None
    if selection.get('origin')==CH.ORIGIN and c['source'].get('chapter_scope'):
        ci=c['source']['chapter_scope']['id'];wit=lambda i,g:NRS.witness_default(m,i,g)
        if require_lineage:
            wp,w,_,_,assembly=canonical_work(m,files,D,selection['source_work']['id'],wit,True,project)
            cp,_,_=chapter_current_source_predecessor(m,project,files,D,ci,set(planids),lanes,w,assembly,wit,True)
            need(cp==c['source']['chapter_scope'],'stale chapter source frontier')
        chapter_guard=lambda j:need(j==ci,'foreign shared chapter global source guard')
        def chapter_audio(i,j):
            from finish import local_audio_scope as LA
            chapter_guard(j)
            need(i in D and mode(D[i][0])==LA.CHAPTER_KIND,'foreign exact current chapter local audio boundary')
            NRS.declared_current(m,files,i,D[i],require_lineage=require_lineage)
            pi=one_exact(semantic(m,i)&set(planids),'chapter local audio directly selected ordinary plan')
            LA.registered_bind(m,project,pi,i)
            if require_lineage:
                LA.current_scope(m,Path(__file__).resolve().parents[1],project,i,pi)
            need(read(m,i)['ordinary_plan']==pin(m,pi) and read(m,i)['chapter_scope']==pin(m,ci),'foreign current exact chapter local audio source')


    def descend(i):
        if i in seen:return
        seen.add(i);NRS.exact_pin(m,i,files)
        ancestry=lane_ancestors(m,[i],chapter_audio=chapter_audio,guards=False);ps=ancestry&set(planids);rs=ancestry&set(runtimeids)
        isglobal=A[i]['kind'] in GLOBAL_ADMISSION_MODES or A[i]['kind'] in GLOBAL_SOURCE_MODES
        if not isglobal and len(ps)==1:
            sid=planids[next(iter(ps))]
            exact_lane_ancestry(m,[i],lanes[sid],chapter_guard,chapter_audio);need(i in D,'current local frontier missing its exact declared producer '+i)
            NRS.declared_current(m,files,i,D[i],require_lineage=require_lineage)
            candidates[sid].add(i);return
        if not isglobal and not ps and len(rs)==1:
            # Additional runtime-only documentary role is independently
            # checked by its own producer and must not stand in for the
            # required ordinary local plan frontier.
            sid=runtimeids[next(iter(rs))]
            exact_lane_ancestry(m,[i],lanes[sid],chapter_guard,chapter_audio);need(i in D,'runtime-only frontier missing exact declared producer '+i)
            NRS.declared_current(m,files,i,D[i],require_lineage=require_lineage)
            candidates[sid].add(i);return
        for j in sorted(semantic(m,i)):descend(j)
    for i in c['selected']:descend(i)
    out=[]
    for sid in ordered:
        ids=candidates[sid];roots=sorted(i for i in ids if not any(i in actual_ancestors(m,j) for j in ids-{i}))
        need(any(lanes[sid]['plan_id'] in ({i}|actual_ancestors(m,i)) for i in roots),'missing actual ordinary plan frontier '+sid)
        rows=[]
        for i in roots:
            st,_=D[i];q=mode(st);need(q and q not in GLOBAL_ADMISSION_MODES and q not in GLOBAL_SOURCE_MODES,'frontier has no current exact local constructor '+i)
            rows.append(dict(artifact=pin(m,i),constructor=st['id'],mode=q,direct_inputs=list(st['inputs']),direct_guards=list(st.get('guard_inputs',[]))))
        out.append(dict(scene=sid,plan=lanes[sid]['plan'],global_frames=lanes[sid]['global_frames'],global_native_range=lanes[sid]['global_native_range'],frontiers=rows))
    return out
