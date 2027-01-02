"""Resume the one-scene drawing handoff using existing registered producers.

Only the runner can witness actual returned pixels, delivery and joins. This
continuation reads metadata and rechecks those witnesses. It never runs a
worker, settles a charge, signs a review or grants compositing authority.
"""
from gateset import witness_rows
from finish import production_cels as P, production_cel_delivery as CD
from finish import cel_independent_observer as IO, cel_review_identity as RI
from finish import production_cel_join as J
from studio import cel_work_orders, cel_return_work_orders, typed_cel_requests as C, typed_wind_requests as TW

A, PC, DG, RUN, need = C.A, C.PC, C.DG, C.RUN, C.need
KINDS = {P.RAW_KIND,P.DELIVERY_KIND,IO.OBS,P.CEL_KIND,IO.SEQ,P.RETURN_KIND}


def coverage(scene, jobs, picture):
    """Compare each planned layer's exact uses to all local export clocks."""
    numeric = P.numeric_view(jobs)
    need(P.same(P.recipe(numeric,jobs['selected_inputs'],jobs['guard_inputs']),jobs),
         'changed production job recipe')
    parts = {(actor,p['name']):(p['side'],p['id']) for actor,desc in picture['actors'].items()
             for p in desc['parts']}
    need(parts and len(parts)==sum(len(d['parts']) for d in picture['actors'].values())
         and {a for a,_ in parts}==set(scene['actors'])==set(jobs['packs']),
         'foreign or missing drawing layer roster')
    clock = {}
    for q in C.DS.frame_scopes(scene):
        for tick in range(q['start'],q['stop'],q['step']):
            clock.setdefault(tick,[]).append(dict(rate=str(q['fps']),shot=q['shot'],
                                                   i=tick,frame=tick//q['step']))
    seen = set()
    for job in jobs['jobs']:
        a,n,t = job['actor'],job['part'],job['i']
        need((a,n,t) not in seen and (a,n) in parts and parts[a,n]==(job['side'],job['layer'])
             and job['design']==jobs['packs'][a] and job['painter_model']==jobs['painter_model']
             and type(t) is int and t in clock and job['shot']==clock[t][0]['shot']
             and P.same(sorted(job['uses'],key=lambda u:int(u['rate'])),clock[t]),
             'foreign, repeated or incomplete native drawing frame')
        if job['disposition']=='TRANSPARENT_ONLY':
            IO.blank_scope(job)
        else:
            need(job['disposition']=='PAINT_CANDIDATE' and job['state'] in ('visible','partial','occluded'),
                 'invalid native drawing disposition')
        seen.add((a,n,t))
    need(len(seen)==len(clock)*len(parts),'missing drawing layer or frame')
    return numeric


def job_inputs(jobs,record,records):
    """Compare the recipe with all actual direct pins, including runner code."""
    for key,ids in (('selected_inputs',P.selected(record)),('guard_inputs',P.guarded(record))):
        need(P.same(jobs[key],[P.pin(records[i]) for i in sorted(ids)]),
             'changed selected or guarded drawing job inputs')


def blank_batch(project,home,graph,scene,jid,jobs,picture):
    """Declare only explicit transparent jobs. A declaration proves no pixels."""
    by,out,_,_,selected,guards = graph
    owner, = [s for s,items in out.items() for o in items if o['kind']==P.JOB_KIND]
    artifact, = out[owner]
    need(list(by.values())==project['stages'] and artifact['id']==jid
         and not by[owner].get('diagnostic') and RUN.coordinator_mode(by[owner])=='jobs',
         'wrong native job producer')
    for key,parents in (('selected_inputs',selected[owner]),('guard_inputs',guards[owner])):
        need({p['id']:p['kind'] for p in jobs[key] if p['kind']!='code'}==
             {i:o['kind'] for i,(_,o) in parents.items() if o['kind']!='code'},
             'different drawing input or guard roster')
    numeric = coverage(scene,jobs,picture)
    proposals = cel_work_orders.partition(jobs,jid,owner)['transparent_requests']
    planned = [q['id'] for q in proposals]
    existing = [s for s,items in out.items() if any(o['kind']==P.CEL_KIND for o in items)
                and RUN.coordinator_mode(by[s])==CD.TRANSPARENT]
    need(existing==planned or (not existing and not any(
         o['kind'] in KINDS for items in out.values() for o in items)),
         'missing, foreign, premature or reordered transparent drawing returns')
    need([s for s in planned if s in by]==existing,'transparent drawing stage collision')
    doc,requests,_ = TW._replay(project,home,graph,proposals,[])
    for st in doc['stages'][len(project['stages']):]:
        need(RUN.coordinator_mode(st)==CD.TRANSPARENT and RUN.media_stage(st)
             and not st.get('diagnostic') and not st.get('guard_inputs'),
             'wrong transparent drawing stage')
    return doc,requests,numeric


def selection(graph, job_id, numeric):
    """Trace only ordinary selected cel and observation roles, never filename hints."""
    by,out,_,_,chosen,guards = graph
    owners = {o['id']:s for s,items in out.items() for o in items}
    records = {o['id']:(None,o) for items in out.values() for o in items}
    def ids(kind):
        return {i for i,(_,o) in records.items() if o['kind']==kind}
    def stage(i,mode):
        sid = owners[i]
        st = by[sid]
        need(len(out[sid])==1 and not st.get('diagnostic') and not guards[sid]
             and RUN.coordinator_mode(st)==mode and st['department']=='drawing',
             'foreign, guarded or diagnostic cel producer')
        return chosen[sid]
    def parent(parents,kind):
        i, = [p for p,(_,o) in parents.items() if o['kind']==kind]
        return i
    need(ids(P.JOB_KIND)=={job_id},'ambiguous local job set')
    expected = {j['id']:j for j in numeric['jobs']}
    cels, obs, raw, deliveries = {},{},{},{}
    for i in ids(P.CEL_KIND):
        decl, = by[owners[i]]['makes']
        # Coverage already enforced one job per actor/part/tick. Avoid
        # searching the entire chapter for every individual returned layer.
        key = decl['draws']['item']
        need(key in expected,'unplanned native cel')
        j = P.CVR.job_for(decl,dict(numeric,jobs=[expected[key]]))
        paint = j['disposition']=='PAINT_CANDIDATE'
        mode = CD.PAINT if paint else CD.TRANSPARENT
        parents = stage(i,mode)
        need(key not in cels and decl==CD.declaration(mode,i,j) and job_id in parents,
             'wrong or duplicated native return job')
        cels[key] = i
        if not paint:
            IO.blank_scope(j)
            need(list(parents)==[job_id],'blank cannot use a delivery')
            continue
        d,o = parent(parents,P.DELIVERY_KIND),parent(parents,IO.OBS)
        observed = stage(o,IO.OBS)
        r,cap = parent(observed,P.RAW_KIND),parent(observed,IO.CAP)
        need(set(parents)=={job_id,d,o} and set(observed)=={job_id,r,d,cap}
             and records[cap][1].get('source') and by[owners[o]]['makes']==[IO.declaration(IO.OBS,o,key)]
             and by[owners[r]]['makes']==[CD.declaration(CD.RAW,r,j)],'foreign observed job or raw')
        if d not in deliveries:
            evidence, files = CD.scope(None,records,list(stage(d,CD.DELIVERY)),raws=True)
            need(evidence['job_set']==job_id,'different delivery job set')
            deliveries[d] = (evidence,set(files))
        evidence,files = deliveries[d]
        need(r in files and set(stage(r,CD.RAW))==set(evidence.values()),
             'wrong exact receipt or raw ancestry')
        obs[key],raw[key] = o,r
    need(set(cels)==set(expected) and len(cels)==len(numeric['jobs'])
         and set(obs.values())==ids(IO.OBS) and set(raw.values())==ids(P.RAW_KIND)
         and set(deliveries)==ids(P.DELIVERY_KIND)
         and sum(len(files) for _,files in deliveries.values())==len(raw),
         'incomplete, orphaned or reused native return evidence')
    cells = [cels[j] for j in sorted(cels)]
    observations = [obs[j] for j in sorted(obs)]
    sequence = [job_id,*cells,*observations]
    seq,ret = ids(IO.SEQ),ids(P.RETURN_KIND)
    need(len(seq)<=1 and len(ret)<=len(seq),'duplicate or premature drawing aggregate')
    if seq:
        s, = seq
        need(set(stage(s,IO.SEQ))==set(sequence),'missing or foreign sequence evidence')
        if ret:
            i, = ret
            need(set(stage(i,'returns'))=={job_id,*cells,s},'wrong production return set selection')
    return dict(cels=cels,observed=obs,raw=raw,deliveries=deliveries,sequence=next(iter(seq),None),
                returns=next(iter(ret),None),sequence_inputs=sequence)


def observer_source(graph,scope):
    from studio import typed_candidate_requests as CA
    key = 'cel-observer-capability'
    cap = CA._roots(graph,scope).get(key)
    need(cap,'one pinned original independent drawing observer required')
    return cap,CA.PREFIX+key


def painted_batch(project,home,graph,scope,jid,jobs,pins,auth,content,charge,settled):
    """Replay the existing settled-return planner. No authority is inferred here."""
    from studio import typed_cel_settlement as TCS
    ids = TCS.selection(graph,home,jid)
    cap,cp = observer_source(graph,scope)
    by,out = graph[:2]
    owners = {o['id']:s for s,items in out.items() for o in items}
    producers = {k:owners[i] for k,i in ids.items()}
    evidence = {k:pins[i] for k,i in ids.items()}
    paint = sorted(j['id'] for j in jobs['jobs'] if j['disposition']==cel_work_orders.PAINT)
    need(list(by.values())==project['stages'] and ids['job_set']==jid and paint==auth['jobs']
         and project['name']==auth['project'] and P.same(auth['inputs'],jobs['selected_inputs'])
         and all(evidence[k]['id']==i for k,i in ids.items())
         and pins[cap]['id']==cap and pins[cap]['sha256']==out[cp][0]['hash'],
         'foreign job set, observer, selected inputs or incomplete paint scope')
    plan = cel_return_work_orders.propose(jobs,auth,content,charge,settled,evidence,producers,
                                          observer=(pins[cap],cp))
    proposals = plan['requests']
    n = len(paint)
    need(not plan['observer_followup_required'] and not any(plan[k] for k in
         ('execution_authorized','media_authorized','art_approved','release_authorized'))
         and [q['mode'] for q in proposals]==[CD.RAW]*n+[CD.DELIVERY]+[IO.OBS]*n+[CD.PAINT]*n,
         'incomplete or authorized drawing proposal')
    # A prior capture may end at a complete delivery or observation group.
    # Never repair a partial set or replace an existing drawing silently.
    existing = [s for s,items in out.items() if any(o['kind'] in (P.RAW_KIND,P.DELIVERY_KIND,IO.OBS)
                or (o['kind']==P.CEL_KIND and RUN.coordinator_mode(by[s])==CD.PAINT) for o in items)]
    need(len(existing) in (0,n+1,2*n+1,3*n+1) and existing==[q['id'] for q in proposals if q['id'] in by],
         'missing, exchanged or foreign native paint declarations')
    doc,requests,_ = TW._replay(project,home,graph,proposals,[])
    final = PC.project_structure(doc,RUN.PL.POLICY,PC.ROOT,home) if requests else graph
    found = selection(final,jid,P.numeric_view(jobs))
    need(not requests or not found['sequence'],'premature drawing sequence')
    need(all(RUN.media_stage(final[0][q['id']]) for q in proposals),
         'native cel returns require separate private stage permissions')
    return doc,requests,found


def _painted(m,project,home,base_sha,stages,graph,scope,jid,jobs,ids,before):
    from studio import typed_cel_settlement as TCS
    sources = TCS.selection(graph,home,jid)
    cap,_ = observer_source(graph,scope)
    required = [*ids,sources['settlement_attestation'],cap]
    pins = A._current(m,project,base_sha,stages,graph,required)
    need(all(pins[i]==p for i,p in before.items()),'drawing ancestry changed before settlement')
    a = RI.current(m,cap,IO.CAP)
    _witness(m,cap,'cel-observer-capability','CCO-03')
    IO.cap_scope(m,{cap:(m.file(cap),a)},cap)
    need(TCS.current(m,project,graph,jid,jobs)==sources,'foreign current drawing settlement')
    def read(role):
        return RI.metadata(m,RI.current(m,sources[role],CD.EVIDENCE[role]))
    doc,requests,found = painted_batch(project,home,graph,scope,jid,jobs,pins,read('authorization'),
        read('terminal_evidence'),read('charge_evidence'),read('settlement_attestation'))
    if requests and requests[0]['mode']!=CD.RAW:
        _receipts(m,project,jobs,pins,found)
        for i in found['raw'].values():
            _witness(m,i,'raw-delivery','PCR-05')
            need(A.NRS.witness_default(m,i,'live-delivery'),'current raw delivery required')
        if requests[0]['mode']==CD.PAINT:
            for i in found['observed'].values():
                _witness(m,i,'cel-picture-observation','CCO-04')
    need(A._current(m,project,base_sha,stages,graph,required)==pins,'changed drawing settlement or observer')
    A.MA.active(A.MODE)
    return doc,requests,found


def _witness(m,i,gate,rule):
    a = m.d['artifacts'][i]
    version = RUN.PL.POLICY['gates'][a['kind']][gate]
    rows = witness_rows(m,i,a['version'],a['fp'],gate,version)
    need(rows and all(r['verdict']=='PASS' for r in rows)
         and not m.findings(i,gate,rule_version=version)
         and any(r['rule']==rule and r['evidence']['kind']=='measured' for r in rows),
         'independent current drawing evidence required for '+rule)
    return rows


def receipt_metadata(jobs,pins,raw,ids,files,d,x,terminal,charge,settlement):
    """Structural checks only. Live receipt verification remains mandatory."""
    P.delivery_shape(d,x,jobs)
    need(all(d[k]==pins[v] for k,v in ids.items())
         and {r['raw']['id'] for r in d['files']}==files
         and all(r['job'] in raw and r['raw']==pins[raw[r['job']]] for r in d['files']),
         'foreign terminal or raw evidence')
    P.terminal_claim(d,x,terminal,charge)
    P.settlement_shape(settlement,d,x)


def _receipts(m, project, jobs, pins, found):
    def read(i):
        return RI.metadata(m,m.d['artifacts'][i])
    for i,(ids,files) in found['deliveries'].items():
        d = read(i)
        x = read(ids['authorization'])
        receipt_metadata(jobs,pins,found['raw'],ids,files,d,x,read(ids['terminal_evidence']),
                         read(ids['charge_evidence']),read(ids['settlement_attestation']))
        _witness(m,i,'delivery','PCR-02')
        need(A.NRS.witness_default(m,i,'live-delivery') and
             P.verify_live_receipt(A.Ctx(PC.ROOT,project,m.file(i),m=m,id=i),m,d,x,m.d['artifacts']) is True,
             'independent durable delivery verification required')


def _evidence(m,project,jid,jobs,pins,found):
    records = m.d['artifacts']
    _receipts(m,project,jobs,pins,found)
    for j in jobs['jobs']:
        k = j['id']
        i = found['cels'][k]
        rows = _witness(m,i,'visual-art','CELV-01')
        need(any(r['rule']=='CELV-01' and r.get('unit_id')==k for r in rows),'wrong cel witness')
        if k in found['observed']:
            raw = found['raw'][k]
            _witness(m,raw,'raw-delivery','PCR-05')
            _witness(m,found['observed'][k],'cel-picture-observation','CCO-04')
            need(pins[raw]['sha256']==pins[i]['sha256'] and A.NRS.witness_default(m,raw,'live-delivery')
                 and any(r['rule']=='CELV-07' for r in rows),'missing actual independent picture review')
        else:
            IO.witnessed_blank(m,records[i],j)
    s = found['sequence']
    if not s:
        return
    _witness(m,s,'cel-sequence-observation','CCO-05')
    seq = RI.metadata(m,records[s])
    rec = {i:(m.file(i),records[i]) for i in m._all_upstream(s)}
    need(P.same(seq,IO.sequence_content(m,rec,P.selected(records[s]))) and
         IO.sequence_review(m,records[s],seq),'wrong current independent drawing sequence review')
    i = found['returns']
    if i:
        rows = _witness(m,i,'visual-art','PCR-04')
        need(A.NRS.witness_default(m,i,'visual-art') and any(r['rule']=='CELV-05' for r in rows)
             and [r['units'] for r in rows if r['rule']=='PCR-04']==[sorted(found['cels'])],
             'current complete independent native join PASS required')
        J.replay(m,records[i],pins[jid],jobs,[r for r in rows if r['rule']=='CELV-05'])
        exact = dict(format=P.RETURN_FORMAT,version=P.RULES,job_set=pins[jid],
                     returns=[dict(job=k,cel=pins[v]) for k,v in sorted(found['cels'].items())],
                     art_approved=False,production_release=False)
        need(P.same(RI.metadata(m,records[i]),exact),'wrong or incomplete registered drawing returns')


def next_request(graph,scene,found):
    """Prepare only the next aggregate, never its inputs or a verdict."""
    if found['returns']:
        return None
    seq = found['sequence']
    role,mode = ('cel-returns','returns') if seq else ('cel-sequence',IO.SEQ)
    order, = [r for r in scene['orders'] if r['role']==role]
    need(order['applicable'] and C.DS._mode(order)==mode,'wrong drawing order')
    params = C.DS._params(order,scene)
    ids = found['sequence_inputs']
    if seq:
        params['scoped'] = True
        ids = [ids[0],*(found['cels'][k] for k in sorted(found['cels'])),seq]
    owners = {o['id']:s for s,items in graph[1].items() for o in items}
    return dict(id=params['output_id'],mode=mode,inputs=ids,needs=[owners[i] for i in ids],params=params)


def after_jobs(m,project,home,base_sha,stages,graph,scope,orders,batches):
    """Only from the still-signed continuation after typed native job replay."""
    phase = 'Current signed one-scene drawing job set required.'
    try:
        A.MA.active(A.MODE)
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha),phase)
        doc,pending,_ = C.batch(project,home,graph,scope,orders,batches)
        need(doc==project and not pending,phase)
        scene, = orders['scenes']
        outputs = [o for items in graph[1].values() for o in items]
        jid, = [o['id'] for o in outputs if o['kind']==P.JOB_KIND]
        ids = [o['id'] for o in outputs if o['kind'] in KINDS|C.KINDS]
        phase = 'Fresh grants, receipts and independent witnesses required for every drawing.'
        pins = A._current(m,project,base_sha,stages,graph,ids)
        a = RI.current(m,jid,P.JOB_KIND)
        jobs = RI.metadata(m,a)
        rows = _witness(m,jid,'cel-jobs','PCR-01')
        need([r['units'] for r in rows if r['rule']=='PCR-01']==[[j['id'] for j in jobs['jobs']]],phase)
        job_inputs(jobs,a,m.d['artifacts'])
        owner = P.dispatch_scope(m,a,jobs)
        picture = RI.only(m,a,'picture-plan')
        need(jobs['inputs']['plan']==P.pin(picture),phase)
        phase = 'Every native job, frame, layer and exact observation must match the original drawing order.'
        layers = RI.metadata(m,picture)
        doc,requests,numeric = blank_batch(project,home,graph,scene,jid,jobs,layers)
        if requests:
            need(A._current(m,project,base_sha,stages,graph,ids)==pins,'changed current drawing scope')
            A.MA.active(A.MODE)
            return doc,requests,[dict(scope=scene['scene'],reason='Fresh authorization and independent '
                'zero-RGBA evidence required for every transparent drawing.')]
        painted = [j['id'] for j in numeric['jobs'] if j['disposition']==cel_work_orders.PAINT]
        if len(painted)>128:
            from studio import typed_cel_provider as TCP
            phase = 'Every painted job needs a current separate batch, exact coverage and settlement.'
            from studio import typed_paint_sequence as TPS
            plan = TCP.partition_plan(scene,jid,jobs,layers,pins[jid])
            need(plan['status']=='HELD' and plan['paint']==len(painted) and
                 all(plan[key] is False for key in ('execution_authorized','media_authorized',
                     'release_authorized','production_release','provider_authorized','spend_authorized')),
                 'Invalid held paint roster.')
            hold = dict(scope=scene['scene'],paint_plan=plan,
                        reason='More than 128 painted jobs require separate settled batches and complete '
                               'coverage before drawing returns. No provider request was issued.')
            followup = []
            approved = owner['evidence'][0]['scope']['jobs']
            if approved==sorted(painted):
                rows = TPS.sequence(jobs,pins[jid],approved)
                need([(r['work_order'],r['job_scope_sha256'],r['jobs']) for r in rows]==
                     [(q['work_order'],q['job_scope_sha256'],sorted(q['jobs']))
                      for q in plan['paint_work_orders']],phase)
                from studio import typed_paint_charges as TPC
                hold['request_plan'] = rows
                hold['expected_charge_roster'] = TPC.roster(jobs,pins[jid],approved)
                missing = [k+'-input' for k in TCP.TOOLS if k+'-input' not in scope.get('bindings',{})]
                if missing:
                    hold['missing_originals'] = missing
                else:
                    doc,requests,followup = TCP.pending(
                        m,project,home,base_sha,stages,graph,scope,orders,jid,jobs,paint_rows=rows)
                    need(followup and all(q['mode']==TCP.PTI.V.MODE for q in requests),
                         'Only original drawing tool validations may precede held paint batches.')
            else:
                hold['reason'] = 'The signed scope covers only part of this paint roster. No request was issued.'
            need(A._current(m,project,base_sha,stages,graph,ids)==pins and
                 P.same(jobs,RI.metadata(m,a)) and P.same(layers,RI.metadata(m,picture)),
                 'Changed drawing order or layer plan during batch preparation.')
            need(P.same(owner,P.dispatch_scope(m,a,jobs)),phase)
            A.MA.active(A.MODE)
            return doc,requests,[hold,*followup]
        if painted:
            from studio import typed_cel_provider as TCP
            phase = 'Current authorized drawing job and exact provider prerequisites required.'
            pending = TCP.pending(m,project,home,base_sha,stages,graph,scope,orders,jid,jobs)
            if pending is not None:
                return pending
            phase = 'Complete settled drawing delivery and a current independently reviewed cel observer required.'
            doc,requests,found = _painted(m,project,home,base_sha,stages,graph,scope,jid,jobs,ids,pins)
            if requests:
                return doc,requests,[dict(scope=scene['scene'],reason='Fresh private authorization, actual '
                    'returned bytes and independent picture witnesses required before joining drawings.')]
        else:
            found = selection(graph,jid,numeric)
        phase = 'Current independent picture, sequence, delivery and complete drawing join PASS required.'
        _evidence(m,project,jid,jobs,pins,found)
        q = next_request(graph,scene,found)
        if q:
            doc = DG.extend(project,[q],home)['project']
            st = doc['stages'][-1]
            need(doc['stages'][:-1]==project['stages'] and st['id']==q['id']
                 and RUN.coordinator_mode(st)==q['mode'] and RUN.media_stage(st)
                 and not st.get('diagnostic') and not st.get('guard_inputs'),phase)
        need(A._current(m,project,base_sha,stages,graph,ids)==pins,'changed current drawing scope')
        A.MA.active(A.MODE)
        if q:
            return doc,[q],[dict(scope=scene['scene'],reason='Fresh independent authorization and checks required.')]
        from studio import typed_composite_requests as CO
        return CO.after_returns(m,project,home,base_sha,stages,graph,scope,orders,batches)
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,A.D.Blocked,RUN.Invalid):
        return project,[],[dict(scope='typed-cel-returns',reason=phase)]
