"""One typed scene through the ordinary registered environment continuation.

Use the exact original tool roots, approved partition, receipts and observed
returns. Only bounded current JSON is opened by this adapter. No image is
opened, drawn or approved here.
"""
from pathlib import Path

from studio import chapter_environment_returns as E, provider_tool_inputs as PTI
from studio import chapter_registered_continuation as CRC
from studio import typed_composite_requests as C, provider_stage_requests as PS

A,PC,RUN,need = C.A,C.PC,C.RUN,C.need


def _tools(project,home,graph,scope):
    """Resolve by original purpose. Design and environment share some kinds."""
    by,out = graph[:2]
    roles = PTI.bindings(project,by,out,home)
    tools,proofs,pending = {},[],[]
    for kind,role in PTI.environment_roles().items():
        name = role+'-input'
        need(roles.get(name)==[PTI.ROOTS[role]]==scope['bindings'].get(name),
             'missing exact original tool for '+role)
        o, = out[PTI.ROOTS[role]]
        need(o['kind']==kind and o['source'],'wrong environment tool kind')
        tools[kind] = o['id']
        # Typed resume only accepts the ordinary auto-* proof IDs. Request
        # those before letting the common return recipe resolve its guards.
        q = PS._proof(role,roles[name],out)
        sid = q['id']
        found = [s for s,st in by.items() if any(
            x['kind']==PTI.V.KIND and x.get('role')==role for x in st.get('makes',()))]
        if not found:
            need(sid not in by and role not in scope['bindings'],'occupied or stale tool check')
            pending.append(q)
            continue
        need(found==scope['bindings'].get(role)==[sid] and
             by[sid]['makes']==[PTI.V.declaration(sid,role)] and
             PTI.V.validate_inputs(by[sid],by,list(graph[4][sid]),home),
             'substituted or duplicate environment validation')
        proofs.append(sid)
    need(len(set(tools.values()))==len(E.NEI.TOOL),'reused environment tool')
    return tools,proofs,pending


def _layout(project,home,graph,scope,orders):
    row, = scope[C.C.TP.FIELD]
    scene, = orders['scenes']
    profile = orders['profile']
    need(project['environment_mode']==scope['environment_mode']=='native-generated'
         and scope['source_mode']==profile['source_mode']=='typed-text'
         and scope['character_mode']==profile['character_mode']=='native-generated'
         and scope['audio_mode']==profile['audio_mode']=='wordless'
         and scope['rates']==profile['rates']==[24,48,60]
         and PC.digest(project)==scope['project_sha256']
         and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home),
         'current original generated environment required')
    C.C.TP.verify_scope(project,scope,home,graph)
    C.C.TP._match_scene(row,scene,profile)
    proposals,bound,checks,_ = C._orders(graph,row,scene,profile)
    replay,pending,_ = C.ST.TW._replay(project,home,graph,proposals,[])
    need(not pending and replay==project,'complete layout and environmental work required')
    for order,edges in checks:
        C.DS._check_edges(order,edges,bound,graph)
    def output(key):
        sid, = bound[key]
        o, = graph[1][sid]
        return o['id']
    z = dict(scene=row['scene'],background_layout=output('background-layout'),
             motion=row['motion'],camera=row['camera'],picture=output('picture'),
             stage=row['stage'],actor_tracks=output('actor-tracks'),
             background_layout_result=output(E.NEI.NLA.RESULT),
             environment_art_work=output(E.EJ.KIND))
    return z,scene


def coverage(graph,z,scene,work,roles,pins,plan,observed):
    """Recheck each original shot, native tick and rate against current pins."""
    by,owners,selected,guards = graph
    _,jobs,expected,props = E._scope(scene,work)
    plates = roles['background_plates']
    need(len(plates)==len(set(plates))==len(expected) and
         len(roles['environment_props'])==len(props),'missing or repeated approved native views')
    current = []
    for i,(key,use) in zip(plates,expected):
        sid,o = owners[i]
        stage = by[sid]
        decl, = stage['makes']
        obs, = [j for j,(_,v) in selected[sid].items() if v['kind']==E.EAR.OBS]
        need(o['kind']=='plate' and RUN.coordinator_mode(stage)==E.EAR.PLATE
             and not stage.get('diagnostic') and not guards[sid]
             and decl==E.EAR.declaration(E.EAR.PLATE,i,decl['job'],use)
             and obs in roles['environment_observations'],'wrong approved environment use')
        current.append(dict(shot=use['shot'],i=use['i'],use=use,plate=pins[i],
            observation=pins[obs],scope=jobs[key]['scope'],uses=jobs[key]['uses']))
    rows = E.BG.roster(work,current)
    inputs = {owners[i][1]['kind']:pins[i] for i in
              [*(z[k] for k in E.GEO),roles['background_catalog'],z['environment_art_work']]}
    need(plan==dict(format=E.BG.PLAN+'-1',inputs=inputs,rows=rows,rates=work['rates'],
              authority='EXACT_CURRENT_SOURCE_VIEW_ROSTER_NO_FINAL_FILM_AUTHORITY'),
         'stale native plate plan, shot order or observations')
    expected_frames = [(u,r['plate'],r['observation']) for r in rows for u in r['uses']]
    need(observed['format']==E.BG.OBS+'-2' and observed['inputs']==inputs
         and observed['authority']=='EXACT_BACKGROUND_SOURCE_ART_PIXELS_ONLY_NOT_FINAL_COMPOSITE'
         and observed['production_release'] is False and observed['rates']==work['rates']
         and observed['plan']==pins[roles['background_requests']]
         and [(f['use'],f['plate'],f['observation']) for f in observed['frames']]==expected_frames
         and all(type(f['known']) is int and f['known']>0 and type(f['unknown']) is int
                 and f['unknown']==0 and E.W.ishex(f['rgba_sha256']) for f in observed['frames']),
         'incomplete, unknown or foreign background measurement scope')
    # Each repeated view uses a single measured source raster. Its registered
    # coverage must cover the full canvas each time, across all export clocks.
    from world import set_landmark_continuity as landmarks
    claims = observed.get('landmark_continuity')
    clocks = E.FR.clocks(scene)
    need(type(claims) is dict and claims['format']==landmarks.RULES
         and claims['authority']=='INDEPENDENT_SOURCE_LANDMARK_CORRESPONDENCE_NOT_FINAL_COMPOSITE'
         and E.W.ishex(claims['source_scope_sha256']) and claims['rates'].keys()==clocks.keys()
         and all(claims['rates'][k]['uses']==len(v) for k,v in clocks.items()),
         'missing all-rate landmark observations')
    frames = iter(observed['frames'])
    seen = {}
    for row in rows:
        key = row['job']
        width,height = jobs[key]['scope']['canvas']
        for _ in row['uses']:
            f = next(frames)
            measurement = (f['rgba_sha256'],f['surface_ids'])
            need(f['known']==width*height and seen.setdefault(key,measurement)==measurement,
                 'partial or changed measured source view')


def after_layout(m,project,home,base_sha,stages,graph,scope,orders):
    """Called only after layout and drawing gates in the signed typed session."""
    phase = 'Signed current typed scene and approved local layout required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha),phase)
        stamp = A.MA.SG.stamp(m.trust)
        z,scene = _layout(project,home,graph,scope,orders)
        phase = 'Original environment command and model, executable and configuration required.'
        tool_ids,proofs,pending = _tools(project,home,graph,scope)
        local = E.FR._graph(project,home)
        by,owners,_,_ = local
        wi = z['environment_art_work']
        ws = owners[wi][0]
        ids = sorted({*tool_ids.values(),*proofs,wi,*[i for i,(s,o) in owners.items()
                      if ws in graph[3][s] or o['kind'] in (C.P.RETURN_KIND,C.ST.GLOBAL)]})
        phase = 'Every current layout, tool and environment return needs its independent witnesses.'
        pins = A._current(m,project,base_sha,stages,graph,ids)
        if pending:
            need(not any(ws in lineage for lineage in graph[3].values()),
                 'unverified tool behind existing environment stages')
            doc = E.DG.extend(project,pending,home)['project']
            need(A._current(m,project,base_sha,stages,graph,ids)==pins
                 and A.MA.SG.stamp(m.trust)==stamp,phase)
            return doc,pending,[dict(scope=scene['scene'],reason='Current independent checks '
                                    'of the original environment tools required.')]
        from studio import typed_plate_provider as provider
        phase = 'Current independent settlement evidence for every environment partition required.'
        settled = provider.settled(m,project,home,graph,scope,pins)
        documents = {}
        def envelope(i,kind,mode):
            sid,o = owners[i]
            p = pins[i]
            f = m.file(i)
            need(p['kind']==kind==o['kind'] and RUN.coordinator_mode(by[sid])==mode
                 and f.suffix.lower()=='.json' and f.is_relative_to(Path(m.root).resolve())
                 and f.stat().st_nlink==1 and f.stat().st_size<=CRC.MAX_JSON,
                 'exact registered environment JSON required')
            digest,raw = E.W.regular(str(f),'environment metadata',capture=True)
            need(digest==p['sha256'],'changed registered environment metadata')
            doc = E.W.exact_json(raw,'environment metadata')
            if mode==E.JOBS and kind==E.DD.JOB_KIND:
                need(documents.setdefault(i,doc)==doc,'changed registered environment job')
            return dict(pin=p,raw=raw),doc
        batch = E._Batch(project,home)
        phase = 'Approved layout, signed environment partition and current delivery evidence required.'
        deferred = False
        try:
            roles = E._registered_scene(batch,m,project,local,z,scene,pins,envelope,
                                        lambda kind:pins[tool_ids[kind]],defer_transport=not settled)
            deferred = not settled
        except E.SP.Missing as error:
            roles = None
            phase = str(error)[:200]
            # An envelope may have been opened before a later partition failed.
            # Only the completed ordinary replay may expose a provider offer.
            need(settled or not documents,phase)
        proposals = []
        if deferred:
            phase = ('Each environment partition needs an exact signed job decision, original tools, '
                     'current spending position and independent provider evidence.')
            need(roles is None and documents and not batch.pending,
                 'environment delivery without settlement replay')
            if len(documents)>1:
                _,_,done = provider.prefix(graph)
                phase = (f'Background partition {done+1} of {len(documents)} requires confirmed prior '
                         'settlements and its own independent quote at the current spending position.')
            proposals,head = provider.pending(m,project,home,graph,scope,pins,batch,documents)
            batch.pending.extend(proposals)
            phase = 'Independent checks required for the current environment partition at '+proposals[0]['mode']+'.'
        ready = False
        if roles:
            need(settled,'registered environment settlement required')
            phase = 'Owner-approved plates and all-rate independent background observation required.'
            obs = roles['background_observation']
            req = roles['background_requests']
            if obs in pins:
                need(not batch.pending,'observation cannot predate its exact declared inputs')
                required = [wi,req,obs,*roles['environment_props']]
                docs = E.FR._authorized(m,project,local,pins,required,
                                        [owners[i][0] for i in (req,obs)],envelope)
                _,work = envelope(wi,E.EJ.KIND,E.EJ.KIND)
                need(A.NRS.witness_default(m,req,'visual')
                     and A.NRS.witness_default(m,obs,'production-visual'),phase)
                coverage(local,z,scene,work,roles,pins,docs[0],docs[1])
                ready = True
                phase = 'Current performance, reaction and guarded render request required.'
        doc = batch.finish()
        if proposals:
            added = doc['stages'][len(project['stages']):]
            need(len(added)==len(proposals) and all(st['id']==q['id'] and
                 st['department']=='background' and RUN.coordinator_mode(st)==q['mode']
                 and not RUN.media_stage(st) and not st.get('diagnostic')
                 for st,q in zip(added,proposals)),'unexpected environment provider producer')
        need(A._current(m,project,base_sha,stages,graph,ids)==pins
             and A.MA.SG.stamp(m.trust)==stamp
             and (not proposals or provider.PRQ.I._journal(m,head)['head']==head)
             and doc['stages'][:len(project['stages'])]==project['stages'],
             'changed live environment evidence or existing declaration')
        A.MA.active(A.MODE)
        if ready:
            from studio import typed_performance_requests as performance
            return performance.after_plates(m,project,home,base_sha,stages,graph,scope,orders,roles)
        return doc,batch.pending,[dict(scope=scene['scene'],reason=phase)]
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-plates',reason=phase)]
