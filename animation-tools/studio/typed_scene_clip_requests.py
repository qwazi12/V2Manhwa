"""One-scene visual-only continuation. No media, approval or final film.

Each clock is checked against the current motion, shots, render request,
candidate receipt and independent scene frame metadata before proposals.
"""
from pathlib import Path

from studio import typed_frame_proof_requests as FP, typed_audio_intent as TAI
from render import ordinary_prop_actor_semantics as AS, ordinary_prop_visual_story_review as VS
from film import ordinary_prop_visual_video as VV

A,PC,RUN,need,FR,SB = FP.A,FP.PC,FP.RUN,FP.need,FP.FR,FP.SB
RATES = (24,48,60)
CHECKS = {VV.MODE:('delivered','PVV-01'),AS.FRAME:('actor-frame-semantics','OPAS-01'),
          AS.SEQUENCE:('actor-sequence-semantics','OPAS-02'),VS.JOB:('visual-story-jobs','OVS-01'),
          VS.REVIEW:('visual-story-review','OVS-02'),SB.RENDERED:('scene-rendered','OPS-03')}
COMMON = ('render-request','motion','camera','picture',SB.LED.KIND,SB.PR.KIND,SB.PP.CANDIDATE,SB.OPA.ALL)


def _clock(f):
    return dict(shot=f['shot'],i=f['i'],frame=f['n'],fps=[int(f['rate']),1])


def proofs(graph,scene,ids,frames,outputs):
    by,out,_,_,selected,guards = graph
    owners = {o['id']:(s,o) for s,items in out.items() for o in items}
    need(tuple(owners[i][1]['kind'] for i in ids)==tuple(FR.KINDS)
         and PC.canon(frames)==PC.canon([f for group in FR.clocks(scene).values() for f in group])
         and frames and len(frames)==len(outputs)==len(set(outputs)),
         'wrong native clocks or scene sources')
    found = {k:[] for k in (SB.FRAME,SB.ACQ)}
    for i,(s,o) in owners.items():
        if o['kind'] in found:
            found[o['kind']].append(i)
    need(found[SB.ACQ]==outputs and len(found[SB.FRAME])==len(frames),'scene frame coverage incomplete')
    for f,ai,fi in zip(frames,outputs,found[SB.FRAME]):
        for mode,i in ((SB.ACQ,ai),(SB.FRAME,fi)):
            s = owners[i][0]
            st = by[s]
            need(st['makes']==[SB.declaration(mode,i,f)] and not st.get('diagnostic')
                 and RUN.coordinator_mode(st)==mode and not guards[s],'wrong independent frame producer')
            parents = list(selected[s])
            if mode==SB.ACQ:
                need(parents==ids,'changed frame acquisition source')
            else:
                g = SB.groups(owners,parents,mode)
                need(parents[:len(ids)]==[*ids[:-1],ai] and len(g.get(SB.PLATE,[]))==1,
                     'missing independent frame, wrong candidate or plate')
    return found[SB.FRAME]


def _sources(graph,scope,row,z):
    by,out,_,_,selected,_ = graph
    owners = {o['id']:s for s,items in out.items() for o in items}
    geometry = FP.TP._geometry(row,graph,scope['bindings'])
    rigids = [out[geometry['skeleton@'+a][0]][0]['id'] for a in row['actors']]
    packs = [i for i,(_,o) in selected[row['stages']['actor_binding']].items() if o['kind']=='asset-pack']
    shots, = [i for i,(_,o) in selected[owners[z['xsheet']]].items() if o['kind']=='shot-plan']
    shot_inputs = list(selected[owners[shots]])
    intent, = out[TAI.ROOTS[0]]
    audio = owners[shot_inputs[-1]]
    need(all(row[k]==z[k] for k in ('scene','plan','motion','camera','stage'))
         and shot_inputs[:3]==[z['plan'],z['stage'],z['motion']] and len(shot_inputs)==4
         and intent['kind']==TAI.INTENT and intent.get('source')
         and list(selected[audio])==[row['runtime_plan'],intent['id']]
         and RUN.coordinator_mode(by[audio])==RUN.SCENE_LOCAL_AUDIO_INTENT_MODE
         and len(row['actors'])==len(packs)>0 and packs==z['packs']
         and all(r in selected[owners[p]] for r,p in zip(rigids,packs)),
         'wrong local plan, exposure, original audio intent or actor pack')
    src = {'plan':z['plan'],'stage':z['stage'],'shots':shots,TAI.INTENT:intent['id']}
    for a,p,r in zip(row['actors'],packs,rigids):
        src['asset-pack@'+a] = p
        src['skeleton@'+a] = r
    return src


def batches(graph,scene,profile,ids,frames,frame_ids,sources):
    """Use only exact source-order dependencies, preserving both guard edges."""
    by,out = graph[:2]
    owners = {o['id']:s for s,items in out.items() for o in items}
    rules = FR.DS.contract(scene,profile)
    rows = {r['role']:r for r in scene['orders']}
    need(profile['source_mode']=='typed-text' and profile['render_mode']=='ordinary-prop'
         and profile['audio_mode']=='wordless' and profile['rates']==list(RATES)
         and scene['props']==[] and len(frame_ids)==len(set(frame_ids))==len(frames)>0
         and not set(sources).intersection(COMMON),'foreign or incomplete scene proof roster')
    values = {k:[i] for k,i in sources.items()}
    values.update({k:[i] for k,i in zip(COMMON,ids[:-1])})
    values[SB.FRAME] = list(frame_ids)
    def order(role,clock=None,proof=None):
        row,rule = rows[role],rules[role]
        mode = FR.DS._mode(row)
        need(row['applicable'] and rule.mode=='production' and mode in CHECKS
             and rule.many==(clock is not None),'changed visual-only work order')
        selected = [i for k in rule.direct for i in values[k]]
        if clock is not None:
            need(mode==AS.FRAME and rule.any_direct==(SB.FRAME,) and proof in frame_ids,
                 'wrong exact actor proof')
            selected.append(proof)
        guards = [i for k in rule.guard_direct for i in values[k]]
        parents = [owners[i] for i in selected+guards]
        need(len(set(parents))==len(parents) and all(
             len(out[s])==1 and not by[s].get('diagnostic') for s in parents if s in by),
             'aliased or diagnostic visual input')
        params = FR.DS._params(row,scene)
        if clock is not None:
            params = dict(output_id='actor-'+PC.digest([params,clock,proof])[:36],clock=_clock(clock))
        i = params['output_id']
        need(i not in owners or owners[i]==i,'aliased visual stage')
        owners[i] = i
        values.setdefault(role,[]).append(i)
        return dict(mode=mode,id=i,needs=parents,inputs=selected,params=params)
    clips = [order(VV.MODE+'@'+str(rate)) for rate in RATES]
    actors = [order(AS.FRAME,f,i) for f,i in zip(frames,frame_ids)]
    groups = [clips,actors,*[[order(k)] for k in (AS.SEQUENCE,VS.JOB,VS.REVIEW,SB.RENDERED)]]
    return groups


def replay(project,home,graph,groups):
    by,out = graph[:2]
    roster = [q for group in groups for q in group]
    workers = {VV.WORKER,AS.WORKER,VS.WORKER}
    observed = [s for s,st in by.items() if workers.intersection(st.get('run',())) or any(
                o['kind'] in CHECKS for o in out[s])]
    need(len(set(q['id'] for q in roster))==len(roster)
         and observed==[q['id'] for q in roster[:len(observed)]],
         'missing, repeated or premature visual evidence')
    through = 0
    for group in groups:
        through += len(group)
        if through>len(observed):
            break
    doc,pending,_ = FP.TW._replay(project,home,graph,roster[:through],[])
    return doc,pending,roster[:len(observed)]


def coverage(scene,ids,frames,outputs,proof_ids,pins,documents,folder):
    q,motion,shots,candidate,complete,proofs_by_id = documents
    need(PC.canon(frames)==PC.canon([f for group in FR.clocks(scene).values() for f in group])
         and set(proofs_by_id)==set(proof_ids) and len(proof_ids)==len(frames)==len(outputs)
         and candidate['request']==pins[ids[0]] and candidate['ledger']==pins[ids[4]]
         and candidate['prop_requests']==pins[ids[5]] and q['inputs']['movement']['id']==ids[1]
         and complete['production_release'] is False and complete['units']==[]
         and complete['empty_scope']['frame_counts']=={k:len(v) for k,v in FR.clocks(scene).items()},
         'missing or foreign current native scene')
    for rate in RATES:
        VV.roster(candidate,motion,shots,q,rate)
    entries = []
    for f,ai,fi in zip(frames,outputs,proof_ids):
        d = proofs_by_id[fi]
        c = candidate['rates'][f['rate']][f['n']]
        need(PC.canon(d['clock'])==PC.canon(_clock(f)) and d['acquisition']==pins[ai]
             and d['pixels_sha256']==c['decoded_bgr_sha256']
             and d['image']==dict(path=(folder/c['path']).as_posix(),sha256=c['image_sha256'],
                                   width=c['width'],height=c['height']),
             'foreign frame clock, independent acquisition or decoded pixels')
        entries.append((pins[fi],d))
    need(SB.coverage(pins[ids[6]],pins[ids[7]],q,candidate,complete,entries)==
         [p for p,_ in entries],'out-of-order frame evidence')


def after_frames(m,project,home,base_sha,stages,graph,scope,orders,roles,z,ids,frames,outputs):
    phase = 'Current signed single-scene frame observations, masks and independent proofs required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and PC.digest(project)==scope['project_sha256']
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
             and project['render_mode']=='ordinary-prop' and project['fps']==list(RATES),phase)
        row, = scope[FP.TP.FIELD]
        scene, = orders['scenes']
        FP.TP._match_scene(row,scene,orders['profile'])
        frame_ids = proofs(graph,scene,ids,frames,outputs)
        sources = _sources(graph,scope,row,z)
        groups = batches(graph,scene,orders['profile'],ids,frames,frame_ids,sources)
        doc,pending,existing = replay(project,home,graph,groups)
        used = [r['id'] for r in existing]
        need(set(used+frame_ids+outputs)<=set(scope['auxiliary'])
             and not set(CHECKS).intersection(scope['bindings']),phase)
        checked = [*frame_ids,*sources.values(),*used]
        pins = A._current(m,project,base_sha,stages,graph,checked)
        local = FR._graph(project,home)
        by,owners = local[:2]
        need(FR._parents(local,z,None,pins[ids[-1]],pins,m.d['artifacts'],typed_scene=scene)[0]==ids,phase)
        def metadata(i):
            sid,o = owners[i]
            mode = RUN.coordinator_mode(by[sid])
            a = FP.C.RI.current(m,i,o['kind'])
            need(FP.P.pin(a)==pins[i] and m.file(i).is_relative_to(Path(m.root).resolve())
                 and m.file(i).stat().st_nlink==1,'wrong or linked scene metadata')
            if mode in RUN.MEDIA_MODES:
                with A.MA.stage_scope(m,project,mode,by[sid]['makes']):
                    A.MA.active(mode)
                    return FP.C.RI.metadata(m,a)
            return FP.C.RI.metadata(m,a)
        for i in frame_ids:
            FP.C._witness(m,i,'scene-frame','OPS-02')
        phase = 'Exact approved shot, candidate and observed frame clocks required at 24, 48 and 60 fps.'
        documents = [metadata(i) for i in (ids[0],ids[1],sources['shots'],ids[6],ids[7])]
        folder = m.file(ids[6]).parent.relative_to(m.root)
        coverage(scene,ids,frames,outputs,frame_ids,pins,documents+[{i:metadata(i) for i in frame_ids}],folder)
        for r in existing:
            i,mode = r['id'],r['mode']
            phase = 'Independent current '+mode+' evidence required.'
            FP.C._witness(m,i,*CHECKS[mode])
            if mode==VS.JOB:
                VS.reviewed(m,i,metadata(i))
        if pending:
            phase = 'Independent current '+pending[0]['mode']+' evidence required.'
        else:
            clips,_,sequence,_,review,rendered = groups
            visual = {r['params']['fps']:pins[r['id']] for r in clips}
            source = dict(actor_sequence=pins[sequence[0]['id']],story_review=pins[review[0]['id']],
                          frames=[pins[i] for i in frame_ids],visuals=visual,production_release=False)
            expected = SB.visual_receipt({k:pins[i] for k,i in zip(FR.KINDS,ids[:-1])},
                                         source,SB.PC.digest(m.d['source']))
            need(SB.same(metadata(rendered[0]['id']),expected),'changed visual-only receipt')
            phase = 'Visual scene evidence only. Independent sound, decoded master and release checks remain.'
        need(A._current(m,project,base_sha,stages,graph,checked)==pins,phase)
        A.MA.active(A.MODE)
        if not pending:
            from studio import typed_scene_record_requests as record
            return record.after_rendered(m,project,home,base_sha,stages,graph,scope,
                                         orders,roles,z,ids,frames,outputs)
        return doc,pending,[dict(scope=scene['scene'],reason=phase)]
    except (ValueError,TypeError,AttributeError,KeyError,IndexError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-clips',reason=phase)]
