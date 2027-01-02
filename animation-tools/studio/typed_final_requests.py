"""Current original, wordless scene to all-rate mixed playback declarations.

Only selected metadata is read. No mux, decode, review or release is
performed by this planner. The actual workers retain their own gates.
"""
from pathlib import Path

from studio import chapter_final_requests as FR, chapter_scene_completion as CSCO
from studio import scene_global_publication as PUB, typed_performance_requests as P
from studio import typed_preview_acceptance as A, typed_scene_discovery as SD
from studio import typed_sound_requests as S, typed_state_requests as ST
from world import scene_global_state_admission as GS

M,F = FR.M,FR.F
PC,RUN,DG,need = S.PC,S.RUN,S.DG,S.need
FINAL = (*M.MODES,*F.MODES)
CHECKS = {M.ADMISSION:('global-av-mux-admission','GMUX-01'),
          M.OUTPUT:('global-av-mux-output','GMUX-02'),
          M.DECODED:('global-av-mux-decoded','GMUX-03'),
          F.REVIEW:('global-final-playback-review','TSGF-01'),
          F.COMPLETE:('global-final-playback-complete','TSGF-02')}


def _inputs(graph,row,local,sound,visual):
    """Bind the exact selected original metric, scene and audio cohort."""
    by,out,_,_,selected,guards = graph
    owners = {o['id']:(sid,o) for sid,items in out.items() for o in items}
    need(len(owners)==sum(map(len,out.values())) and not any(o['kind'] in
         (M.CHAPTER_STATE,FR.CG.KIND,'film','rendered','video') for _,o in owners.values()),
         'duplicate output or mixed chapter and ordinary scene authority')
    def one(kind):
        i, = [i for i,(_,o) in owners.items() if o['kind']==kind]
        return i
    metric,state = one(GS.MW.KIND),one(GS.KIND)
    audio,global_audio = sound['local'],sound['global_roles']
    rates = {str(r) for r in FR.RATES}
    need(set(visual)=={'rates','visual_admission'} and set(visual['rates'])==set(local['clips'])==rates
         and set(global_audio)=={'audio_admission','audio_master','audio_pcm'}
         and sound['production_release'] is sound['can_execute'] is False
         and metric==row['metric_work'] and local['state_join']==one(GS.J.KIND)
         and local['scene_completion']==one(CSCO.KIND)
         and all(local[k]==row[k] for k in ('scene','runtime_plan','plan','motion','camera','stage'))
         and all(local[k]==audio[k] for k in ('scene','runtime_plan','plan','stage','motion',
                 'audio_intent','shot_plan','sound_plan','effects_master')),
         'incomplete or foreign original scene, audio or global video roster')
    for k in ('runtime_plan','plan','stage','motion','camera','shot_plan','native_obligation_intent',
              'rendered','audio_intent','sound_plan','effects_master'):
        need(owners[local[k]][1]['kind']==CSCO.TYPED_PROP[k],'wrong native scene role '+k)
    source,reading,original = [out[s][0]['id'] for s in
        ('source-normalization','reading-normalization',S.TS.TAI.ROOTS[0])]
    need([owners[i][1]['kind'] for i in (source,reading,original)]
         ==['story-source','story-reading','audio-intent'],'foreign original sound basis')
    seen = set()
    def bind(i,kind,ids,rate=None,siblings=()):
        sid,o = owners[i]
        st = by[sid]
        params = dict(output_id=i)
        if rate is not None:
            params['fps'] = rate
        worker,dept,makes = DG.declaration(kind,sid,params)
        deps = list(dict.fromkeys(owners[j][0] for j in ids))
        need(i not in seen and o['kind']==kind and o.get('fps')==rate
             and st['department']==dept and st['run']==['{py}',worker,kind] and st['makes']==makes
             and not st.get('diagnostic') and st.get('cwd','.')=='.' and RUN.coordinator_mode(st)==kind
             and len(ids)==len(set(ids)) and st['needs']==deps and st['inputs']==list(selected[sid])==ids
             and set(guards[sid])==set(siblings) and st.get('guard_inputs',[])==sorted(siblings),
             'missing, stale or crossed current '+kind)
        seen.add(i)
        return i
    bind(state,GS.KIND,[metric,local['state_join']])
    clips = [local['clips'][str(r)] for r in FR.RATES]
    need(len(set(clips))==len(FR.RATES) and all(owners[i][1]['kind']=='ordinary-prop-visual-video'
         and owners[i][1]['fps']==r for r,i in zip(FR.RATES,clips)), 'foreign native clip rate')
    v = bind(visual['visual_admission'],M.V_ADMISSION,[metric,local['plan'],local['motion'],
             local['camera'],local['shot_plan'],local['native_obligation_intent'],local['rendered'],*clips])
    a = bind(global_audio['audio_admission'],M.A.KIND,
             [source,reading,local['audio_intent'],local['effects_master'],original])
    stems = audio['sound_stems']
    fx = stems[S.CS.EFFECTS]
    need(stems==S.CS._package(by[owners[fx][0]]['makes']),'foreign effects package')
    siblings = set(stems.values())-{fx}
    pcm = bind(global_audio['audio_pcm'],M.AM.PCM,[a,fx],siblings=siblings)
    need(S.CS.pcm_siblings(by.values(),[a,fx],guards[owners[pcm][0]]),'unproven co-produced PCM guards')
    bind(global_audio['audio_master'],M.AM.MASTER,[a,pcm])
    ordered = {}
    for rate,clip in zip(FR.RATES,clips):
        rate_roles = visual['rates'][str(rate)]
        need(set(rate_roles)==set(FR.VISUAL),'unknown global visual role')
        c = bind(rate_roles['clip'],M.V_CLIP,[v,clip],rate)
        master = bind(rate_roles['master'],M.V_MASTER,[v,c],rate)
        review = bind(rate_roles['review'],M.V_REVIEW,[v,c,master],rate)
        roles = dict(global_audio,state_admission=state,visual_admission=v,visual_master=master,
                     visual_clip=c,visual_review=review)
        ordered[rate] = [roles[k] for k in M.BASE]
    need(seen=={i for i,(_,o) in owners.items() if o['kind'] in M.BASE.values()},
         'additional unselected whole-source producer')
    return ordered


def batch(project,home,graph,row,local,sound,visual):
    """Append a closed prefix or replay every original declaration unchanged."""
    need(project['render_mode']=='ordinary-prop' and PC.rates_of(project)==list(FR.RATES),
         'ordinary scene and mandatory delivery clocks required')
    ordered = _inputs(graph,row,local,sound,visual)
    by,out = graph[:2]
    owners = {o['id']:sid for sid,items in out.items() for o in items}
    requests = []
    def add(scope,label,mode,ids,params):
        need(scope=='global' and mode in FINAL,'foreign final producer')
        sid = 'tgf-'+PC.digest([label,mode,ids,params])[:36]
        deps = [owners[i] for i in ids]
        need(len(set(deps))==len(ids) and owners.get(sid,sid)==sid,'aliased final producer')
        owners[sid] = sid
        requests.append(dict(id=sid,mode=mode,inputs=ids,needs=deps,params=dict(params,output_id=sid)))
        return sid
    result = FR._extend(add,ordered,[],[row['metric_work'],local['scene_completion']])
    existing = [sid for sid,st in by.items() if any(o['kind'] in FINAL for o in out[sid])
                or set(st.get('run',())).intersection((M.WORKER,F.WORKER))]
    need(existing==[q['id'] for q in requests[:len(existing)]] and
         existing==[q['id'] for q in requests if q['id'] in by],'out-of-order or foreign final stage')
    doc,pending,_ = S.TW._replay(project,home,graph,requests,[])
    declared = PUB.declaration_scope(doc)
    common = dict(zip(M.BASE,ordered[FR.RATES[0]]))
    need(declared==dict(complete=result['roles']['final_complete'],
         rates={int(k):v for k,v in result['roles']['final_rates'].items()},
         common_roles={k:common[k] for k in FR.COMMON},owner_release_required=True,
         production_release=False),'foreign final playback graph')
    return doc,pending,ordered,declared,existing


def _next(project,doc,pending):
    """Only expose the next job. Each successor owes its predecessor's witness."""
    at = len(project['stages'])
    need(doc['stages'][:at]==project['stages'] and
         [s['id'] for s in doc['stages'][at:]]==[q['id'] for q in pending],
         'changed final playback prefix')
    return dict(doc,stages=doc['stages'][:at+1]),pending[:1]


def _admissions(m,project,graph,pins,ordered,declared,local,row):
    """Rebuild each proposed mux intent from current JSON, never from media."""
    by,out = graph[:2]
    owners = {o['id']:sid for sid,items in out.items() for o in items}
    cache = {}
    def read(i):
        if i not in cache:
            st = by[owners[i]]
            mode = RUN.coordinator_mode(st)
            with A.MA.stage_scope(m,project,mode,st['makes']):
                path = m.file(i)
                need(path.resolve()==path and path.is_relative_to(m.root) and path.stat().st_nlink==1
                     and path.stat().st_size<=64*1024*1024,'unbounded or redirected final metadata')
                cache[i] = PC.strict(SD._read(m,i,pins[i],mode)['raw'])
        return cache[i]
    state = declared['common_roles']['state_admission']
    P._witness(m,state,'global-state-admission',GS.RULES,['SGSA-01','SGSA-02'])
    for rate,ids in ordered.items():
        refs = {k:pins[i] for k,i in zip(M.BASE,ids)}
        v,vm,vr,st,a,am = [read(refs[k]['id']) for k in ('visual_admission','visual_master',
                             'visual_review','state_admission','audio_admission','audio_master')]
        need(all(x.get('visual_profile')=='ordinary-prop' for x in (v,vm,vr))
             and v['source_work']==st['metric_work']==pins[row['metric_work']]
             and v['source_event']==m.d['source']['event']
             and a['source_scope_sha256']==M.dsha(m.source_scope()),'wrong current original source')
        intent = M.scope(rate,refs,v,vm,vr,st,a,am)
        intent.update(source_work=v['source_work'],assembly_sha256=v['assembly_sha256'])
        intent['scene_records'] = CSCO.current_delivery(m,project,intent)
        need(intent['scene_records']==[pins[local['scene_completion']]],'different current scene record')
        i = declared['rates'][rate]['admission']
        if i in owners:
            need(PC.canon(read(i))==PC.canon(intent),'changed mixed playback admission')


def after_visual(m,project,home,base_sha,stages,graph,scope,orders,local,sound,visual):
    """Only after the signed native scene, audio and global visual replay."""
    phase = 'Current signed original scene and all-rate global picture and sound reviews required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
             and scope['project_sha256']==PC.digest(project)
             and project['render_mode']==orders['profile']['render_mode']=='ordinary-prop'
             and scope['source_mode']==orders['profile']['source_mode']=='typed-text'
             and scope['audio_mode']==orders['profile']['audio_mode']=='wordless'
             and scope['sound_mode']=='procedural' and not set(FINAL).intersection(scope['bindings']),phase)
        row, = scope[S.TP.FIELD]
        scene, = orders['scenes']
        S.TP._match_scene(row,scene,orders['profile'])
        S.TP.verify_scope(project,scope,home,graph)
        need(ST.global_batch(project,home,graph,scope,orders)==(project,[],[])
             and S.current_record(m,project,home,base_sha,stages,graph,scope,orders)==sound,phase)
        phase = 'Exact current state, visual and audio admissions at 24, 48 and 60 fps required.'
        doc,pending,ordered,declared,existing = batch(project,home,graph,row,local,sound,visual)
        need(set(existing)<=set(scope['auxiliary']),phase)
        checked = list(dict.fromkeys(i for ids in ordered.values() for i in ids))
        checked.extend([local['scene_completion'],*existing])
        pins = A._current(m,project,base_sha,stages,graph,checked)
        need(all(pins[i]==p for i,p in sound['pins'].items()),phase)
        _admissions(m,project,graph,pins,ordered,declared,local,row)
        phase = ('Qualified private mux and decode, independent mixed playback at every rate '
                 'and separate owner approval required.')
        for i in existing:
            mode = pins[i]['kind']
            gate,rule = CHECKS[mode]
            version = M.rules(mode) if mode in M.MODES else F.rules(mode)
            P._witness(m,i,gate,version,[rule])
            need(A.NRS.witness_default(m,i,gate) and not m.findings(i,gate,rule_version=version),phase)
        if pending:
            doc,pending = _next(project,doc,pending)
            if pending[0]['mode']==F.REVIEW:
                from studio import typed_review_handoff as H
                phase = H.pending(doc,home,pending[0])['reason']
        else:
            import gateset
            target = F.declaration(F.COMPLETE,declared['complete'])
            with A.MA.stage_scope(m,project,F.COMPLETE,target):
                need(PUB.current_scope(m,project,gateset.witness(m),RUN.PL.POLICY)==declared,phase)
        need(A._current(m,project,base_sha,stages,graph,checked)==pins,
             'changed final source, stage or witness')
        A.MA.active(A.MODE)
        if not pending:
            phase = 'Separate owner approval of the reviewed finished film is required. Release is blocked.'
        return doc,pending,[dict(scope=scene['scene'],reason=phase)]
    except (ValueError,TypeError,AttributeError,KeyError,IndexError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-final',reason=phase)]
