"""One source-local typed lighting request. Never synthesize a light response.

The chapter recipe already selects the exact layout and world evidence.
For original text the native worker replays the ordinary scene projection,
without chapter records, panel IDs or a substitute design-plan authority.
"""
from pathlib import Path

from finish import cel_review_identity as RI
from render import environment_light_calibration as calibration, request_production as RP
from studio import chapter_light_requests as L, typed_plate_requests as B
from studio import typed_plan_bindings as TP, typed_directive_intake as I

A,PC,RUN,need = B.A,B.PC,B.RUN,B.need
KINDS = {L.NL.REQUEST,L.E.LIGHT}


def _orders(batch,row,z,*,graph=None):
    """Extend only the precise layout and world command chain already replayed."""
    by,owners,selected,guards = batch.by,batch.owners,batch.selected,batch.guards
    def one(kind):
        i, = [j for j,(_,o) in owners.items() if o['kind']==kind]
        return i
    source,reading,authority = one('story-source'),one('story-reading'),one(TP.SAS.SOURCE)
    need(owners[source][0]=='source-normalization' and owners[reading][0]=='reading-normalization'
         and all(z[k]==row[k] for k in ('scene','stage','motion','camera')),
         'foreign source roots or local geometry')
    work = dict(normalized=owners[source][1],reading=owners[reading][1],
                source_authority=owners[authority][1])
    directive = one('world-directives')
    private = {i for i,(sid,o) in owners.items() if o['kind']==I.KIND or sid.startswith('tdi-') or i.startswith('tdi-')
               or I.WORKER in by[sid].get('run',()) or I.MODE in by[sid].get('run',())}
    if private:
        need(batch.project.get('source',{}).get('origin')==TP.SAS.OS.ORIGIN,'original typed source required')
        if graph is None:
            graph = PC.project_structure(batch.project,RUN.PL.POLICY,PC.ROOT,batch.home)
        need(graph[0]==by and graph[4:]==(selected,guards),'changed typed lighting inputs')
    def proof(raw,review):
        roles = B.C.ST.TW.ROLES
        i, = [i for i,(sid,o) in owners.items() if o['kind']==L.WSP.KIND
              and [parent for parent,_ in selected[sid].values()][5:6]==['src-'+roles[raw]]]
        sid = owners[i][0]
        ids = list(selected[sid])
        need(len(ids)>=7 and ids[:5]==[source,reading,row['plan'],row['stage'],row['motion']]
             and RUN.coordinator_mode(by[sid])==L.WSP.MODE and not by[sid].get('diagnostic'),
             'wrong scene or producer for typed lighting evidence')
        parent,packet = selected[sid][ids[6]]
        if packet['kind']==I.KIND:
            need(ids[6] in private,'missing or reused private directive review')
            L._typed_packet(graph,ids,roles[raw])
            private.remove(ids[6])
        else:
            need(packet['kind']=='data' and parent=='src-'+roles[review],
                 'foreign original directive review')
        return i
    local = dict(z,plan=row['plan'],background_layout_request=one(L.NLA.REQUEST),
                 continuity_compile=one('approved-continuity-compile'),
                 world_evidence=proof('world_directive_source','world_directive_review'),
                 wind_evidence=proof('wind_authoring_source','wind_review'))
    need(not private,'unselected private lighting review')
    env = {'world-directives':directive,'picture-plan':z['picture']}
    def add(scene,suffix,mode,ids,params):
        need(scene==row['scene'] and mode in KINDS,'foreign lighting scope')
        return batch.add(mode,ids,**params)
    report = L.extend_local_requests(add,local,work,env,by,owners,selected,guards,batch.pending,
                                     typed_graph=graph)
    roles = report['roles']
    need(report['can_execute'] is report['production_release'] is False
         and roles['light_world_evidence']==local['world_evidence']
         and {i for i,(_,o) in owners.items() if o['kind'] in KINDS}
             =={roles['light_request'],roles['light']},'foreign or hidden local lighting')
    return dict(local,**roles),work


def _prompt(req,z,work,row,origin,pins,grant):
    """Original text uses the exact local_projection of the signed runtime."""
    source,reading = [pins[work[k]['id']] for k in ('normalized','reading')]
    projection = dict(runtime=pins[row['runtime_plan']],source=source,reading=reading,
        source_event=grant['event'],scene=origin['id'],source_units=origin['source_units'],
        global_frames=origin['global_frames'],global_native_range=origin['window']['native_range'])
    refs = sorted([source,pins[z['light_world_evidence']]],key=lambda p:p['id'])
    need(grant['origin']==TP.SAS.OS.ORIGIN and origin['id']==row['scene']==z['scene']
         and projection['global_frames']==row['global_frames']
         and projection['global_native_range']==row['native_range']
         and req['format']==L.NL.RULES and req['layout']==pins[z['background_layout']]
         and req['sources']==refs and req['source_grant']==grant
         and PC.canon(req['source_projection'])==PC.canon(projection)
         and req['authority']=='CURRENT_LAYOUT_AUTHORING_REQUIREMENTS_ONLY'
         and req['physical_light_verified'] is req['production_release'] is False
         and type(req['source_claim_count']) is int and req['source_claim_count']>0
         and PC.hash_ok(req['source_claims_sha256']),'different typed lighting prompt or source projection')


def _review_request(m,project,z,work,row,origin,pins):
    """Use the real request replay, both signed decisions and physical gate."""
    request = z['light_request']
    def check(i,gate,fn,rule):
        need(A.NRS.witness_default(m,i,gate),'missing independent '+gate+' witness')
        findings = fn(A.Ctx(PC.ROOT,project,m.file(i),m=m,id=i))
        need([(r['rule'],r['verdict']) for r in findings]==[(rule,'PASS')],
             'current '+gate+' replay required')
    L.WSP.require_local_scope(m,project,[request])
    check(request,'light-authoring-request',L.NL.gate,'NATIVE-LIGHT-REQUEST-01')
    req = RI.metadata(m,RI.current(m,request,L.NL.REQUEST))
    _prompt(req,z,work,row,origin,pins,L.NLA.grant(m))
    packet,owner,reviewer = L._signed_packet(m,req,pins[request])
    def check_design(light):
        d = RI.metadata(m,RI.current(m,light,L.E.LIGHT))
        need(d['format']==L.NL.LOCAL_FORMAT and d['source_request']==pins[request]
             and d['owner']==owner and d['reviewer']==reviewer and d['states']==packet['states']
             and d['physical']==packet['physical'] and isinstance(d['physical'],dict),
             'wrong independent light response or missing calibration')
        check(light,'light-design',L.E.light_gate,L.E.LIGHT_RULE)
        check(light,'physical-light',calibration.gate,calibration.RULE)
    return check_design


def _render_guard(batch,row,z,roles,graph,scope):
    """Match the observation artifact and independently replay its producer."""
    by,owners = batch.by,batch.owners
    rq, = [i for i,(_,o) in owners.items() if o['kind']==RP.KIND]
    sid = owners[rq][0]
    chosen,guards = batch.selected[sid],batch.guards[sid]
    obs,plan = roles['background_observation'],roles['background_requests']
    observed,artifact = owners[obs]
    planned,request = owners[plan]
    base = [*(z[k] for k in B.E.GEO),roles['background_catalog'],z['environment_art_work']]
    need(RUN.coordinator_mode(by[sid])==RP.MODE and sid in scope['auxiliary']
         and roles['render_request']==rq and not by[sid].get('diagnostic')
         and list(chosen)[:2]==[row['motion'],row['camera']] and list(chosen)[3]==z['picture']
         and guards.get(obs)==owners[obs] and artifact['kind']=='background-observation'
         and request['kind']=='background-requests'
         and RUN.coordinator_mode(by[observed])==B.E.BG.OBS
         and RUN.coordinator_mode(by[planned])==B.E.BG.PLAN
         and not any(by[s].get('diagnostic') or batch.guards[s] for s in (planned,observed))
         and list(batch.selected[planned])==base and list(batch.selected[observed])==[*base,plan]
         and owners[z['environment_art_work']][0] in graph[3][observed],
         'current guarded render and matching native background observation required')
    return rq,sid,obs


def after_request(m,project,home,base_sha,stages,graph,scope,orders,roles):
    """Only after signed replay of the guarded native render request."""
    phase = 'Current signed typed scene and approved guarded render request required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha),phase)
        row, = scope[TP.FIELD]
        z,scene = B._layout(project,home,graph,scope,orders)
        need(B.C.ST.global_batch(project,home,graph,scope,orders)==(project,[],[]),phase)
        batch = B.E._Batch(project,home)
        by,owners = batch.by,batch.owners
        rq,sid,obs = _render_guard(batch,row,z,roles,graph,scope)
        phase = 'Exact layout, current typed source authority and local world evidence required.'
        z,work = _orders(batch,row,z,graph=graph)
        request,light = z['light_request'],z['light']
        existing = [i for i in (request,light) if owners[i][0] in by]
        positions = {s:n for n,s in enumerate(by)}
        need(existing==[request,light][:len(existing)]
             and all(owners[i][0] in scope['auxiliary'] for i in existing)
             and positions[sid]<positions.get(owners[request][0],len(by))
                 <=positions.get(owners[light][0],len(by)),phase)
        ids = [rq,obs,z['environment_art_work'],*existing[:1]]
        # A reconstructed declaration cannot substitute for the registered
        # signed response, source proof and current independent witnesses.
        reviews = []
        for role,key in (('world_evidence',I.WORLD),('wind_evidence',I.WIND)):
            proof = z[role]
            evidence = list(batch.selected[owners[proof][0]])
            packet = evidence[6]
            if owners[packet][1]['kind']==I.KIND:
                parents = L._typed_packet(graph,evidence,key)
                reviews.append((parents,packet))
                ids.extend([proof,packet])
        phase = 'Signed render and layout evidence, owner light packet, independent review and calibration required.'
        pins = A._current(m,project,base_sha,stages,graph,ids)
        for parents,packet in reviews:
            need(I.verify_derived(m,project,parents,packet)==packet,phase)
        need(A.NRS.witness_default(m,rq,'request') and A.NRS.witness_default(m,obs,'production-visual')
             and all(work[k]['id'] in pins for k in work),phase)
        if existing:
            _,_,assembly = TP._original(project,home,graph,scope)
            origin, = assembly['scenes']
            check_design = _review_request(m,project,z,work,row,origin,pins)
            if light in existing:
                phase = 'Current independent light design and enrolled physical calibration evidence required.'
                ids.append(light)
                full = A._current(m,project,base_sha,stages,graph,ids)
                need(all(full[i]==p for i,p in pins.items()),phase)
                pins = full
                check_design(light)
        doc = batch.finish()
        need(doc['stages'][:len(project['stages'])]==project['stages']
             and A._current(m,project,base_sha,stages,graph,ids)==pins,phase)
        A.MA.active(A.MODE)
        if not batch.pending:
            from studio import typed_prop_render_requests as props
            return props.after_light(m,project,home,base_sha,stages,graph,scope,orders,
                                     roles,dict(z,render_request=rq))
        return doc,batch.pending,[dict(scope=scene['scene'],reason=phase)]
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-light',reason=phase)]
