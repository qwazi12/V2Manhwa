"""One typed scene's ordinary paint request and existing provider declarations.

Only pending() consumes live work. Structural helpers cannot approve, issue,
reserve, execute, settle, or replace a signed job or evidence record.
"""
from contextvars import ContextVar

from studio import typed_cel_returns as R, typed_component_evidence as E
from studio import provider_tool_inputs as PTI

TD,PC,PS,need = E.TD,E.PC,E.PS,E.need
PRQ,A,P,C = TD.PRQ,R.A,R.P,R.C
ROLE = 'art-provider-request'
AUTH = 'art-authorization'
TOOLS = PRQ.profile(ROLE).tools
_FIRST = ContextVar('typed_paint_first_request',default=None)


def _groups(req):
    keys = [*('art-'+k for k in E.PA.KINDS),'art-budget','art-ledger','art-preflight',
            *E.RD.roles(ROLE),AUTH,'art-started',*E.PT.roles(ROLE),*E.PBS.roles(ROLE)]
    groups = {}
    for kind,key in zip(E.KINDS,keys,strict=True):
        r = req[key]
        need(r.kinds==((kind,1),) and r.department=='drawing' and r.workers and r.many,
             'wrong ordinary paint role '+key)
        if kind in E.PA.KINDS:
            need(r.per_request==E.PA.request_roles(key,req)==(ROLE,),
                 'drawing observations must bind the actual drawing request')
        groups[kind] = [(ROLE,key)]
    return groups


def _job(graph,scope):
    by,out = graph[:2]
    jid, = [s for s,items in out.items() if any(o['kind']==P.JOB_KIND for o in items)]
    o, = out[jid]
    need(jid==o['id'] and jid in scope['auxiliary'] and not by[jid].get('diagnostic')
         and by[jid]['department']=='drawing' and R.RUN.coordinator_mode(by[jid])=='jobs',
         'wrong ordinary production paint job')
    return jid


def _profile(project,scope):
    # TD.context also runs during the actor replay, before local plans are
    # attached. Keep that validation on the same paint profile as pending().
    need(scope['source_mode']=='typed-text' and scope['audio_mode']=='wordless'
         and scope['character_mode']=='native-generated'
         and scope['render_mode']==project['render_mode']=='ordinary-prop'
         and scope['rates']==PC.rates_of(project)==[24,48,60]
         and (C.TP.FIELD not in scope or len(scope[C.TP.FIELD])==1),
         'one original wordless drawing scene and the full ordinary-prop profile required')


def _tools(project,scope,req,graph,home):
    by,out,_,_,selected,guards = graph
    _profile(project,scope)
    PTI.verify(project,scope,by,out,home,req)
    for _,why in PS.tool_faults(req,scope['bindings'],by,out,selected,home):
        raise PC.ContractError(why)
    pending = []
    for key in TOOLS:
        src = PTI.ROOTS[key]
        need(scope['bindings'].get(key+'-input')==[src] and src not in scope['auxiliary'],
             'missing or aliased original '+key)
        q = PS._proof(key,[src],out)
        found = [s for s,st in by.items() if any(
            o['kind']==PTI.V.KIND and o.get('role')==key for o in st.get('makes',()))]
        sid = q['id']
        if not found:
            need(sid not in by and key not in scope['bindings'],'stale or hidden tool validation')
            pending.append(q)
        else:
            need(found==scope['bindings'].get(key)==[sid] and not guards[sid]
                 and sid not in scope['auxiliary']
                 and by[sid]['makes']==[PTI.V.declaration(sid,key)]
                 and type(by[sid].get('retries')) is int and by[sid]['retries']==0,
                 'duplicate or changed drawing tool proof')
    return pending


def _first_id(graph,jobs,pin,approved,rows):
    """Only the first exact batch of this entire original approved roster."""
    from studio import typed_paint_sequence as TPS
    expected = TPS.sequence(jobs,pin,approved)
    rid = expected[0]['request_id']
    need(P.same(rows,expected) and
         [sid for sid,st in graph[0].items() for o in st.get('makes',())
          if o['kind']==PRQ.KIND and o.get('role')==ROLE]==[rid]
         and graph[0][rid]['inputs'][0]==pin['id'],
         'Expected the first exact batch of the original paint roster.')
    return rid


def _checked_context(m,project,scope,req,graph,home,base_sha,stages,jid,jobs,rows):
    """Only a current signed job can supply the serial ID to TD.context."""
    if rows is None or not any(o.get('role')==ROLE for st in project['stages'] for o in st.get('makes',())):
        return TD.context(project,scope,req,graph,home)
    pins = A._current(m,project,base_sha,stages,graph,[jid])
    a = R.RI.current(m,jid,P.JOB_KIND)
    need(P.same(jobs,R.RI.metadata(m,a)),'Changed signed drawing roster.')
    R.job_inputs(jobs,a,m.d['artifacts'])
    owner = P.dispatch_scope(m,a,jobs)
    token = _FIRST.set((project,graph,jobs,pins[jid],owner['evidence'][0]['scope']['jobs'],rows))
    try:
        return TD.context(project,scope,req,graph,home)
    finally:
        _FIRST.reset(token)


def context(project,scope,req,graph,home,mapped):
    """Validation only. Never bind these local declarations to global roles."""
    by,out = graph[:2]
    requests,seen = [],{}
    for sid,st in by.items():
        for o in st.get('makes',()):
            if o['kind']==PRQ.KIND:
                if o.get('role')==ROLE:
                    requests.append(sid)
                else:
                    need(not any(x['kind']==P.JOB_KIND for _,x in graph[4][sid].values()),
                         'relabelled drawing request')
            elif o.get('request_role')==ROLE:
                kind = o['kind']
                need(kind in E.KINDS and kind not in seen and sid==o['id']
                     and sid in scope['auxiliary'] and len(st['makes'])==1
                     and st['department']=='drawing' and not st.get('diagnostic')
                     and type(st.get('retries')) is int and st['retries']==0,
                     'foreign or repeated drawing evidence')
                seen[kind] = sid
    if not requests and not seen:
        return mapped
    rid, = requests
    jid = _job(graph,scope)
    groups = _groups(req)
    keys = {key for pairs in groups.values() for _,key in pairs}
    need({ROLE,C.JOBS,*keys}.isdisjoint(mapped) and rid in scope['auxiliary']
         and not _tools(project,scope,req,graph,home),'hidden or aliased drawing inputs')
    bound = dict(mapped)
    bound[C.JOBS] = [jid]
    first = _FIRST.get()
    if first is None:
        q = PRQ.proposal(ROLE,req,bound,graph)
    else:
        original,exact,jobs,pin,approved,rows = first
        need(original is project and exact is graph and pin['id']==jid
             and _first_id(graph,jobs,pin,approved,rows)==rid,
             'Foreign first paint request context.')
        q = PRQ.proposal(ROLE,req,bound,graph,job_stage=jid,output_id=rid)
    proofs = sorted(out[bound[t][0]][0]['id'] for t in TOOLS)
    st = by[rid]
    need(rid==q['id'] and st==dict(id=rid,department='drawing',needs=q['needs'],
         inputs=q['inputs'],guard_inputs=proofs,run=['{py}',PRQ.WORKER,PRQ.MODE],
         makes=[PRQ.declaration(**q['params'])],retries=0)
         and PRQ.validate_binding(ROLE,st,req,bound,graph,home),
         'changed paint request, selected parent or guard')
    bound[ROLE] = [rid]
    need(list(seen)==list(groups)[:len(seen)],'missing or reordered provider evidence')
    for kind,sid in seen.items():
        (_,key), = groups[kind]
        if kind in E.PA.KINDS:
            need(sid==E.PA.proposal(st,kind)['id'],'different drawing observation')
        bound[key] = [sid]
    return bound


def _paint(jobs,jid,approved):
    """A single request cannot silently drop, split, or add any jobs."""
    parts = R.cel_work_orders.partition(jobs,jid,jid)
    ids = sorted(i for group in parts['paint_work_orders'] for i in group['jobs'])
    need(0<len(ids)<=128 and ids==approved
         and P.same(P.recipe(P.numeric_view(jobs),jobs['selected_inputs'],jobs['guard_inputs']),jobs),
         'one complete authorized paint batch required')
    return ids


def _partition_exposures(scene,jobs,picture):
    """Check the signed caller's exact numeric roster against all picture exposures."""
    clock,shots = scene['clock'],scene['shots']
    rates = [24,48,60]
    need(P.same(clock['rates'],rates) and type(clock['native_samples']) is int
         and type(clock['editorial_offset_native']) is int and clock['editorial_offset_native']==0
         and len(set(scene['actors']))==len(scene['actors'])
         and shots and len({s['id'] for s in shots})==len(shots)
         and all(type(s['id']) is str and s['id'] and
                 all(type(t) is int for t in s['native_range']+s['editorial_native_range'])
                 and set(s['exports'])==set(map(str,rates)) and
                 all(type(n) is int for span in s['exports'].values() for n in span) for s in shots),
         'one exact typed scene, actor roster and native cut clock required')
    numeric = R.coverage(scene,jobs,picture)
    inputs = numeric['inputs']
    need(set(inputs)==set(P.CEL.ROLES) and picture['format']==P.CEL.LP.FORMAT
         and P.same(picture['shots'],[dict(id=s['id'],i=s['native_range']) for s in shots])
         and P.same(picture['fps'],[[r,1] for r in rates])
         and set(picture['expected'])==set(map(str,rates))
         and len({p['id'] for a in picture['actors'].values() for p in a['parts']})==
             sum(len(a['parts']) for a in picture['actors'].values())
         and all(inputs[k]['kind']==kind for k,kind in P.CEL.ROLES.items())
         and inputs['plan']['sha256']==C.W.sha(C.W.canon(picture)+b'\n')
         and all(picture[k]['sha256']==inputs[k]['sha256'] for k in ('motion','camera','xsheet')),
         'changed typed shot picture or numeric production inputs')
    direct = [*inputs.values(),numeric['shots'],numeric['painter_model'],*numeric['packs'].values()]
    for pin in jobs['selected_inputs']+jobs['guard_inputs']:
        C.TP.SP.pin_shape(pin)
    need(numeric['shots']['kind']=='shot-plan' and numeric['painter_model']['kind']=='data'
         and all(p['kind']=='asset-pack' for p in numeric['packs'].values())
         and P.same(sorted(direct,key=lambda p:p['id']),[p for p in jobs['selected_inputs'] if p['kind']!='code']),
         'different current drawing jobs, packs or shot inputs')

    # Native recipes coalesce rates only for an identical layer at the same tick.
    frames = {}
    for r in rates:
        rows = picture['expected'][str(r)]
        need(len(rows)*(240//r)==clock['native_samples']-1,'incomplete native picture clock')
        for n,row in enumerate(rows):
            parts = {p['layer']:p for p in row['parts']}
            need(len(parts)==len(row['parts']) and all(p['id']==p['layer'] for p in row['parts'])
                 and type(row['n']) is type(row['i']) is int
                 and row['n']==n and row['i']==n*(240//r),'duplicate layer or foreign picture frame')
            frames[str(r),n] = row['shot'],parts
    roster = numeric['jobs']
    need(roster==sorted(roster,key=lambda j:(j['i'],j['actor'],j['part'])),
         'changed numeric paint job order')
    for j in roster:
        need(j['uses']==sorted(j['uses'],key=lambda u:u['rate']) and P.same(j['canvas'],picture['size'])
             and P.same(j['design'],numeric['packs'][j['actor']])
             and P.same(j['painter_model'],numeric['painter_model']),
             'wrong drawing canvas or unordered frame uses')
        for u in j['uses']:
            shot,parts = frames[u['rate'],u['frame']]
            part = parts.pop(j['layer'],None)
            need(shot==j['shot'] and P.same(part,j['expected']) and
                 ((part is None and j['state']=='absent') or
                  (part is not None and P.same(
                      [part[k] for k in ('actor','name','side','state','drawn_i')],
                      [j[k] for k in ('actor','part','side','state','drawn_i')]))),
                 'picture exposure differs from the painted or transparent job')
    need(not any(parts for _,parts in frames.values()),'unused native picture exposure')
    return roster


def partition_plan(scene,jid,jobs,picture,job_pin,*,replay=None):
    """Read-only large paint roster. No dispatch, batch approval or settlement.

    The signed caller retains all source, job, blank and grant checks. Never
    treat a decision for one subset as permission for another work order.
    """
    C.TP.SP.pin_shape(job_pin,P.JOB_KIND)
    need(job_pin['id']==jid and job_pin['sha256']==C.W.sha(C.W.canon(jobs)+b'\n')
         and type(scene['scene']) is str and scene['scene'] and PC.hash_ok(scene['source_plan_sha256']),
         'changed registered job set or scene identity')
    roster = _partition_exposures(scene,jobs,picture)
    parts = R.cel_work_orders.partition(jobs,jid,jid,batch_size=128)
    paint = {j['id']:j for j in roster if j['disposition']==R.cel_work_orders.PAINT}
    groups = parts['paint_work_orders']
    need(len(paint)==parts['paint']>128 and parts['total']==len(roster)
         and len(roster)==len(paint)+parts['blank']
         and sorted(i for group in groups for i in group['jobs'])==sorted(paint),
         'large paint plans require every painted job once and every blank separately')
    for q in groups:
        ids = q['jobs']
        need(0<len(ids)<=128 and q['source_job_set']==jid
             and q['provider_authorized'] is q['spend_authorized'] is False
             and all((paint[i]['shot'],paint[i]['actor'])==(q['shot'],q['actor']) for i in ids)
             and q['job_scope_sha256']==P.digest([dict(id=i,uses=paint[i]['uses']) for i in ids]),
             'foreign paint batch, actor, shot or use roster')
    result = dict(parts,status='HELD',authority='UNEXECUTED_DRAWING_PARTITIONS_ONLY',
                  scene=scene['scene'],source_plan_sha256=scene['source_plan_sha256'],
                  clock_sha256=PC.digest([scene['clock'],scene['shots']]),job_set=dict(job_pin),
                  provider_authorized=False,spend_authorized=False,production_release=False,
                  reason='Each paint work order requires separate authorization, settlement and return evidence.')
    need(replay is None or P.same(replay,result),'stale or changed paint partition plan')
    return result


def _next(project,home,graph,scope,req,bound,jid,proofs,*,manifest):
    """Stage builders only. None as manifest is structural inspection, never a live offer."""
    if proofs:
        need(ROLE not in bound,'request precedes its tool proofs')
        return proofs
    if ROLE not in bound:
        item = dict(role=ROLE,blocker='CURRENT_DRAWING_REQUEST_REQUIRED')
        PS._requests(item,project,dict(scope,bindings={**bound,C.JOBS:[jid]}),req,graph,home,manifest)
        q, = item['proposals']
        need(q['inputs'][0]==jid and q['params']['role']==ROLE,'wrong drawing request')
        return [q]
    need(bound[C.JOBS]==[jid],'different native drawing job')
    kind,pairs = E._pending(_groups(req),bound)
    if kind is None:
        return []
    return E._batch(project,scope,req,bound,graph,home,kind,pairs,manifest)


def _decision(m,project,graph,bound,pins,jid,paint):
    """Never ask for fresh issuance against an already consumed ledger."""
    rid, = bound[ROLE]
    if AUTH not in bound:
        body = PRQ.verified(m,project,rid)
        need(body['jobs']==paint and body['job_set']==pins[jid],'different approved paint request')
        return
    from studio import art_terminal_verifier as AT
    aid, = bound[AUTH]
    auth = R.RI.metadata(m,m.d['artifacts'][aid])
    record,job = AT.auth_current(m,auth,aid)
    need(P.pin(record)==pins[aid] and P.pin(job)==pins[jid]==auth['job_set']
         and graph[0][rid]['inputs'][0]==jid and auth['jobs']==paint
         and auth['provider_request_sha256']==pins[rid]['sha256'],
         'different current paint authorization, job or request')


def _large(project,home,graph,scope,req,bound,jobs,pin,approved,rows,pins):
    """Only missing metadata validations may be appended. Never offer a request."""
    from studio import typed_paint_sequence as TPS
    need(ROLE not in bound and C.JOBS not in bound,'Unissued paint roster required.')
    proofs,projection = TPS.projection(project,home,graph,scope,req,jobs,pin,approved,rows,pins)
    if proofs:
        batch = _next(project,home,graph,scope,req,bound,pin['id'],proofs,manifest=None)
        need(batch==proofs and all(q['mode']==PTI.V.MODE for q in batch),
             'Only the original drawing tool validations may be prepared.')
        return batch,None
    return [],projection


def pending(m,project,home,base_sha,stages,graph,scope,orders,jid,jobs,*,paint_rows=None):
    """Called only after native job and blank replay. None continues to settlement replay."""
    phase = 'Current private drawing scope, one original scene and all three rates required.'
    try:
        A.MA.active(A.MODE)
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and PC.digest(project)==scope['project_sha256']
             and graph==E.TR._graph(project,home) and _job(graph,scope)==jid,phase)
        _profile(project,scope)
        row, = scope[C.TP.FIELD]
        scene, = orders['scenes']
        C.TP.verify_scope(project,scope,home,graph)
        C.TP._match_scene(row,scene,orders['profile'])
        stamp = A.MA.SG.stamp(m.trust)
        phase = 'Exact signed drawing job, complete owner paint scope and original provider tools required.'
        profile = {k:scope[k] for k in E.TA.CSR.CO.PROFILE_FIELDS}
        req = PC.requirements('typed-text',cast=scope['cast'],rates=scope['rates'],**profile)
        checks,bound = _checked_context(m,project,scope,req,graph,home,base_sha,stages,jid,jobs,paint_rows)
        need(TD.ROLE in checks and C.JOBS not in scope['bindings'],phase)
        proofs = _tools(project,scope,checks,graph,home)
        E._validate(checks,bound,graph,home,scope)
        targets = [jid]
        for key in TOOLS:
            o, = graph[1][PTI.ROOTS[key]]
            PS._signed_pin(m,project,scope,graph,o)
            PTI.V._witness(m.d['artifacts'][o['id']],R._witness(m,o['id'],'source-record','PDR-01'))
            targets.append(o['id'])
            targets.extend(bound.get(key,()))
        targets.extend(bound.get(ROLE,()))
        for (_,key), in _groups(checks).values():
            targets.extend(bound.get(key,()))
        pins = A._current(m,project,base_sha,stages,graph,targets)
        a = R.RI.current(m,jid,P.JOB_KIND)
        need(P.same(jobs,R.RI.metadata(m,a))
             and pins[jid]['sha256']==C.W.sha(C.W.canon(jobs)+b'\n'),phase)
        R.job_inputs(jobs,a,m.d['artifacts'])
        owner = P.dispatch_scope(m,a,jobs)
        approved = owner['evidence'][0]['scope']['jobs']
        if paint_rows is None:
            paint = _paint(jobs,jid,approved)
        phase = 'Current drawing tool witnesses and a signed pre-request decision for every paint job required.'
        for t in TOOLS:
            if t in bound:
                i, = bound[t]
                witness, = R._witness(m,i,PTI.V.GATE,'PTV-01')
                need(witness['units']==[i] and not witness.get('missing_units'),phase)
        if paint_rows is not None and ROLE in bound:
            from studio import typed_paint_quote as quote
            phase = 'Current first paint settlement and an independent next quote required.'
            rid = _first_id(graph,jobs,pins[jid],approved,paint_rows)
            need(not proofs and bound[ROLE]==[rid] and bound[C.JOBS]==[jid]
                 and E._pending(_groups(checks),bound)==(None,()),phase)
            proposal = quote.replay(m,project,graph,jid,jobs)
            need(P.same(proposal['proposed_batch'],paint_rows[1])
                 and proposal['status']=='HELD' and proposal['issuable'] is False,phase)
            batch = []
            held = dict(scope=scene['scene'],proposed_request=proposal,
                        reason='Next drawing batch proposed only. No issuance or spending authorized.')
        elif paint_rows is not None:
            phase = 'The current whole paint sequence and original tool validations are required.'
            batch,projection = _large(project,home,graph,scope,checks,bound,jobs,pins[jid],
                                      approved,paint_rows,pins)
            need(P.same(batch,proofs),phase)
            if not batch:
                from studio import typed_paint_route as route
                held = dict(scope=scene['scene'],request_projection=projection)
                q = PRQ.proposal(ROLE,checks,{**bound,C.JOBS:[jid]},graph,
                                 job_stage=jid,output_id=paint_rows[0]['request_id'])
                try:
                    proposal = route.pending(m,project,q['inputs'],jobs,pins[jid],owner)
                except (ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,A.D.Blocked,R.RUN.Invalid):
                    held['reason'] = ('A current signed first batch and matching private journal are required. '
                                      'Prior drawing attempts require complete settlement history.')
                else:
                    need(P.same(proposal['proposed_batch'],paint_rows[0]) and proposal['issuable'] is False,
                         'Changed first paint proposal.')
                    held.update(proposed_request=proposal,
                        reason='First drawing batch proposed only. Separate checks and settlement required.')
        else:
            if not proofs and ROLE not in bound:
                q = PRQ.proposal(ROLE,checks,{**bound,C.JOBS:[jid]},graph)
                body = PRQ.I.verified(m,project,jid,q['inputs'])
                need(body['job_set']==pins[jid] and body['jobs']==paint,phase)
            elif ROLE in bound:
                kind,_ = E._pending(_groups(checks),bound)
                phase = 'Current independent paint evidence required for '+(kind or 'settled delivery')+'.'
                _decision(m,project,graph,bound,pins,jid,paint)
            batch = _next(project,home,graph,scope,checks,bound,jid,proofs,manifest=m)
        if batch:
            doc = R.DG.extend(project,batch,home)['project']
            added = doc['stages'][len(project['stages']):]
            need([s['id'] for s in added]==[q['id'] for q in batch] and all(
                s['department']=='drawing' and R.RUN.coordinator_mode(s)==q['mode']
                and not R.RUN.media_stage(s) and not s.get('diagnostic')
                for s,q in zip(added,batch)),phase)
            if batch[0]['mode']==PRQ.MODE:
                need(PRQ.I.verified(m,project,jid,batch[0]['inputs'])==body,phase)
        need(A._current(m,project,base_sha,stages,graph,targets)==pins
             and A.MA.SG.stamp(m.trust)==stamp,'changed authority or drawing chain')
        A.MA.active(A.MODE)
        if batch:
            return doc,batch,[dict(scope=scene['scene'],reason='Current independent checks required for '+
                                   batch[0]['mode']+'. No launch, billing or release authorized.')]
        if paint_rows is not None:
            return project,[],[held]
        need(E.PBS.roles(ROLE)[-1] in bound,'incomplete paint declaration chain')
        return None
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,A.D.Blocked,R.RUN.Invalid):
        return project,[],[dict(scope='typed-cel-provider',reason=phase)]
