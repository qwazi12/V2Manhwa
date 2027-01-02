"""Join the signed typed scene's native visual, physical and effects records.

The local record and the independently listened full-source master have
different authority. Neither is a film or a release decision.
"""
from pathlib import Path

from studio import chapter_scene_completion as CSCO, typed_scene_clip_requests as V
from studio import typed_sound_requests as S, typed_scene_discovery as SD

A,PC,RUN,need,SB = V.A,V.PC,V.RUN,V.need,V.SB
TP = V.FP.TP


def _visual(graph,scene,ids,frames,outputs,shots):
    """Recover one complete ordinary-prop result, never a generic video."""
    by,out,_,_,selected,guards = graph
    owners = {o['id']:(s,o) for s,items in out.items() for o in items}
    proofs = V.proofs(graph,scene,ids,frames,outputs)
    def find(kind):
        return [i for i,(_,o) in owners.items() if o['kind']==kind]
    rendered, = find(SB.RENDERED)
    sequence, = find(V.AS.SEQUENCE)
    review, = find(V.VS.REVIEW)
    clips = find(V.VV.MODE)
    need(len(clips)==len(CSCO.RATES) and not any(find(k) for k in ('rendered','video','film')),
         'one distinct ordinary visual result and every native clip required')
    for i,r in zip(clips,CSCO.RATES):
        sid,o = owners[i]
        V.VV.declaration(o)
        need(o['fps']==r and RUN.coordinator_mode(by[sid])==V.VV.MODE
             and list(selected[sid])==[ids[6],ids[1],shots,ids[7]] and not guards[sid],
             'foreign clip, rate, motion, shot or complete prop proof')
    sid,o = owners[rendered]
    need(by[sid]['makes']==[SB.declaration(SB.RENDERED,rendered)]
         and RUN.coordinator_mode(by[sid])==SB.RENDERED
         and list(selected[sid])==[*ids[:-1],*proofs,*clips]
         and set(guards[sid])=={sequence,review},'wrong scene frame roster or independent review guards')
    return dict(rendered=rendered,clips=dict(zip(map(str,CSCO.RATES),clips)),
                proofs=proofs,sequence=sequence,review=review)


def _receipt(visual,ids,pins,grant,doc):
    source = dict(actor_sequence=pins[visual['sequence']],story_review=pins[visual['review']],
                  frames=[pins[i] for i in visual['proofs']],
                  visuals={int(r):pins[i] for r,i in visual['clips'].items()},production_release=False)
    expected = SB.visual_receipt({k:pins[i] for k,i in zip(V.FR.KINDS,ids[:-1])},source,grant)
    need(SB.same(doc,expected),'different signed visual scene, source grant, reviews, clips or frame pins')


def _request(owners,selected,guards,local,visual):
    """Let the ordinary scene join recover cel jobs and every preview guard."""
    requests = []
    def add(scene,label,mode,inputs):
        need(scene==local['scene'] and label=='scene-completion' and mode==CSCO.MODE,
             'wrong local scene record')
        sid = 'typed-record-'+PC.digest([scene,mode,inputs])[:36]
        parents = [owners[i][0] for i in inputs]
        need(len(set(parents))==len(parents) and sid not in inputs,'aliased scene producer')
        requests.append(dict(id=sid,mode=mode,needs=parents,inputs=inputs,params=dict(output_id=sid)))
        return sid
    result = CSCO.extend_local_requests(add,dict(local,rendered=visual['rendered']),owners,selected,guards)
    need(not result['holds'] and result['can_execute'] is result['production_release'] is False,
         'incomplete local scene record')
    q, = requests
    roles = result['roles']
    clips = CSCO.check_links(roles,owners,lambda i:list(selected[owners[i][0]]),
                             lambda i:list(guards[owners[i][0]]))
    need(clips==list(visual['clips'].values()),'different selected or out-of-order scene clips')
    need(all(owners[roles[k]][1]['kind']==kind for k,kind in CSCO.TYPED_PROP.items())
         and roles['scene_completion']==q['id'],'foreign chapter or legacy visual role')
    return q,dict(roles,scene=local['scene'],clips=visual['clips'])


def _local(graph,scope,row,z,roles,sound):
    bound = TP._geometry(row,graph,scope['bindings'])
    def cast(label):
        return [graph[1][bound[label+'@'+a][0]][0]['id'] for a in row['actors']]
    guide, = A.V.guide_ids(graph,[row])
    audio = sound['local']
    need(sound['can_execute'] is sound['production_release'] is False
         and all(audio[k]==row[k] for k in ('scene','runtime_plan','plan','stage','motion'))
         and all(z[k]==row[k] for k in ('scene','plan','stage','motion','camera'))
         and z['background_observation']==roles['background_observation']
         and z['render_request']==roles['render_request'],'foreign sound, picture or local scene plan')
    local = {k:row[k] for k in ('scene','runtime_plan',*TP.LOCAL)}
    local.update({k:z[k] for k in ('state_join','xsheet','picture','native_obligation_intent',
                  'background_layout','light','background_observation','cel_returns','render_request')})
    local.update({k:audio[k] for k in ('audio_intent','shot_plan','sound_plan','effects_master')})
    return dict(local,guide=guide,rigs=cast('skeleton'),articulations=cast('articulation'))


def _record(doc,local,row,pins,source,scene,reviews):
    """Compare with the independent metric-work projection, including all cuts."""
    roles = {k:pins[local[k]] for k in CSCO.TYPED_PROP}
    roles.update({k:[pins[i] for i in sorted(local[k])] for k in CSCO.MANY})
    need(scene['scene']==local['scene']==row['scene'] and scene['global_native_range']==row['native_range']
         and scene['plan']==roles['plan'] and scene['runtime']==roles['runtime_plan']
         and source['source_work']==pins[row['metric_work']],'wrong original scene projection')
    wanted = dict(format=CSCO.RULES,authority='CURRENT_REVIEWED_TYPED_SCENE_ONLY',
        origin='typed-original',location=row['location'],roles=roles,production_release=False,
        **source,**{k:v for k,v in scene.items() if k not in ('plan','runtime')},
        clips={r:pins[i] for r,i in local['clips'].items()},independent_reviews=reviews)
    need(PC.canon(doc)==PC.canon(wanted),'foreign or stale original scene completion')


def after_rendered(m,project,home,base_sha,stages,graph,scope,orders,roles,z,ids,frames,outputs):
    """Only after the independent visual receipt has passed its full replay."""
    phase = 'Current signed ordinary scene and native visual approval required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
             and scope['project_sha256']==PC.digest(project)
             and project['render_mode']==orders['profile']['render_mode']=='ordinary-prop'
             and orders['profile']['source_mode']=='typed-text' and CSCO.KIND not in scope['bindings'],phase)
        row, = scope[TP.FIELD]
        scene, = orders['scenes']
        TP._match_scene(row,scene,orders['profile'])
        TP.verify_scope(project,scope,home,graph)
        phase = 'The independently listened original sound and the matching local effects record are required.'
        sound = S.current_record(m,project,home,base_sha,stages,graph,scope,orders)
        local = _local(graph,scope,row,z,roles,sound)
        phase = 'All independent native frame proofs, visual clips and exact local departments required.'
        visual = _visual(graph,scene,ids,frames,outputs,local['shot_plan'])
        by,owners,selected,guards = V.FR._graph(project,home)
        q,local = _request(owners,selected,guards,local,visual)
        sid = q['id']
        existing = [i for i,(s,o) in owners.items() if o['kind']==CSCO.KIND]
        need(existing==([sid] if sid in by else []) and
             (not existing or owners[sid][0]==sid and sid in scope['auxiliary']),phase)
        checked = [*q['inputs'],sound['global_roles']['audio_master'],*existing]
        pins = A._current(m,project,base_sha,stages,graph,checked)
        need(all(pins[i]==p for i,p in sound['pins'].items()),phase)

        def read(i):
            s,o = owners[i]
            mode = RUN.coordinator_mode(by[s])
            path = m.file(i)
            need(o['kind']==pins[i]['kind'] and path.resolve()==path and path.is_relative_to(m.root)
                 and path.stat().st_nlink==1 and path.stat().st_size<=64*1024*1024,phase)
            if mode in RUN.MEDIA_MODES:
                with A.MA.stage_scope(m,project,mode,by[s]['makes']):
                    return PC.strict(SD._read(m,i,pins[i],mode)['raw'])
            return PC.strict(SD._read(m,i,pins[i],A.MODE)['raw'])

        ri = local['rendered']
        rendered = m.d['artifacts'][ri]
        need(SB.sequence_guard(m,rendered)==visual['sequence']
             and V.VS.guard_id(m,rendered)==visual['review'],phase)
        for i in (ri,*local['clips'].values()):
            V.FP.C._witness(m,i,*V.CHECKS[pins[i]['kind']])
        _receipt(visual,ids,pins,SB.PC.digest(m.d['source']),read(ri))
        doc,pending,_ = V.FP.TW._replay(project,home,graph,[q],[])
        phase = 'Independent signed review of the complete local scene record required.'
        if not pending:
            from studio import typed_scene_evidence as E
            V.FP.C._witness(m,sid,'chapter-scene-completion','CSCO-01')
            metric,runtime = row['metric_work'],row['runtime_plan']
            source,reading,_ = TP._original(project,home,graph,scope)
            src,projection,_,_ = E._projection(source,reading,read(metric),pins[metric],
                read(runtime),pins[runtime],pins[row['plan']],m.d['source']['event'])
            reviews = []
            for i in sorted(local['preview_accepts']):
                verdict = m.verdict(i,A.T.REVIEW,A.T.REVIEW_RULE)
                need(verdict and verdict['verdict']=='PASS' and A.NRS.witness_default(m,i,'preview-acceptance'),phase)
                reviews.append(dict(acceptance=pins[i],event=verdict['event'],rate=owners[i][1]['fps']))
            _record(read(sid),local,row,pins,src,projection,reviews)
            phase = 'Signed whole-story visual admission, continuity and audiovisual reviews remain required.'
        need(A._current(m,project,base_sha,stages,graph,checked)==pins,phase)
        A.MA.active(A.MODE)
        if not pending:
            from studio import typed_global_visual_requests as global_picture
            return global_picture.after_record(m,project,home,base_sha,stages,graph,scope,orders,
                                               roles,z,ids,frames,outputs,local,sound)
        return doc,pending,[dict(scope=scene['scene'],reason=phase)]
    except (ValueError,TypeError,AttributeError,KeyError,IndexError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-scene-record',reason=phase)]
