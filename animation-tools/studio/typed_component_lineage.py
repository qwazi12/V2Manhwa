"""Read-only C3 lineage for published, original one-scene provider requests.

Resolve one actor from the prepared source and its exact provider graph. A
declaration cannot establish a grant, settlement or successful execution.
The ordinary journal and signed guard checks remain with their callers.
"""
from pathlib import Path

from studio import typed_component_projection as C, typed_component_returns as R
from studio import typed_component_inputs as inputs

E, TD, TA, TR, PC, need = R.E, R.TD, R.TA, R.TR, R.PC, R.need


def scope(project,request_id,*,settled=True):
    """Recover the existing actor's exact declarations at either journal boundary."""
    from studio import typed_evidence_projection as evidence
    home = TD._home({s['id']:s for s in project['stages']})
    graph = TR._graph(project,home)
    by,out,_,_,selected,guards = graph
    need(type(settled) is bool and request_id in by and project['stages']==list(by.values()),
         'unknown component request or changed project')
    current = TA.runtime_scope(project,home)
    need(current['audio_mode']=='wordless' and current['render_mode']=='ordinary-prop'
         and current['rates']==list(PC.RATES) and len(inputs.planned(by))==2
         and inputs.SD.ready(project,current,graph,home),
         'original single-scene design and its independent plan required')
    profile = {k:current[k] for k in TA.CSR.CO.PROFILE_FIELDS}
    req = PC.requirements('typed-text',cast=current['cast'],rates=current['rates'],**profile)
    TD.PTI.verify(project,current,by,out,home,req)
    checks,bound = TD.context(project,current,req,graph,home)
    E._validate(checks,bound,graph,home,current)
    _,names,owners = evidence._roles(checks,current)
    name = R.CB._one([k for k in names if bound.get(k)==[request_id]])
    who = name.removeprefix(R.TCT.ROLE)
    requests = {R.CB._one(bound[k]) for k in names}
    # The provider contract has ordered per-request observations as well
    # as single-owner roles. Never classify a sibling as this actor's input.
    for key,parents in owners.items():
        if key in bound:
            (kind,_), = checks[key].kinds
            for owner,sid in zip(parents,bound[key],strict=True):
                evidence._check_stage(graph,bound,requests,sid,owner,kind)

    job = R.CB._one(bound[C.TC.BATCH+who])
    auth = R.CB._one(bound.get('component-authorization@'+who,[]))
    fixed,views = C._actors(project,current,graph,home)[who]
    stage = by[job]
    need(stage['needs'][:3]==fixed and set(stage['needs'][9:])==views
         and stage['inputs'][7:9]==inputs.targets(by)
         and set(inputs.references(by,stage))=={out[s][0]['id'] for s in views}
         and list(selected[request_id])==by[request_id]['inputs']
         and by[request_id]['inputs'][0]==job and not guards[job]
         and set(guards[request_id])=={out[R.CB._one(bound[k])][0]['id'] for k in TD.TOOLS}
         and auth==E.PBS._ids(name,request_id)[E.PBS.AUTH]
         and list(selected[auth])[:2]==[job,request_id]
         and E.AE.validate_inputs(by[auth],by,by[auth]['inputs'],home),
         'foreign actor, component job, reference, proof or authorization')
    ids = dict(job_set=job,authorization=auth)
    if settled:
        need(all(k in bound for k in E.PBS.roles(name)), 'missing actor settlement declarations')
        rid,complete = R._selection_for(graph,current['cast'],bound)[who]
        need(rid==request_id and all(complete[k]==v for k,v in ids.items()),
             'foreign actor settlement')
        ids = complete
    return graph,ids,{i:i for i in ids.values()}


def _grant(m,project,by,sids):
    from studio import typed_layout_discovery as D
    private = [s for s in by if s in sids and 'run' in by[s] and TR.RUN.media_stage(by[s])]
    need(private,'missing private design ancestry')
    roster = D.MA.roster(project,private,TR.RUN.coordinator_mode,TR.RUN.MEDIA_MODES)
    first = by[private[0]]
    grant = D.MA.require(m,project,TR.RUN.coordinator_mode(first),first['makes'])
    need(all(row in grant['stages'] for row in roster),'incomplete signed actor stage roster')
    return grant


def records(m,project,graph,roots):
    """Require the signed private roster before reading any C2 product."""
    from finish import art_dispatch_store as store
    from studio import art_terminal_verifier as AT, typed_layout_discovery as D
    from studio import manifest as M, signer as SG
    by,out,_,anc,_,_ = graph
    active = TD.PRQ._READBACK.get()
    need(type(m) is M.Manifest and active and active[0]==m.path and active[1] is project
         and m.trust==SG.PINNED.resolve() and not m._held and m.project==project['name']
         and project['stages']==list(by.values()) and roots and len(roots)==len(set(roots))
         and all(len(out[i])==1 and out[i][0]['id']==i for i in roots),
         'current published actor request required')
    sids = set(roots).union(*(anc[i] for i in roots))
    grant = _grant(m,project,by,sids)
    need(store.live_manifest(m).d==m.d and m.source_ok(),'missing or stale actor source')
    registered = m.d['artifacts']
    pins,products,index = D._records_for(graph,sids,roots,registered,m.d['source'])
    refs = AT.refs(m,roots)

    def receipt(i,st):
        a,p = registered[i],m.file(i)
        need(p==p.resolve() and p.is_file() and p.stat().st_nlink==1
             and Path(a['path']).parts[2].startswith(D.LN.key_of(st,a)+'-')
             and D.LN.proven(m,i,st),'unproven registered component ancestry')

    for i in products:
        st = by[index[i][0]]
        if TR.RUN.media_stage(st):
            mode = TR.RUN.coordinator_mode(st)
            need(D.MA.require(m,project,mode,st['makes'])==grant,'changed signed private run')
            with D.MA.stage_scope(m,project,mode,st['makes']):
                D.MA.active(mode)
                receipt(i,st)
        else:
            receipt(i,st)
    need(_grant(m,project,by,sids)==grant
         and AT.refs(m,roots)==refs and store.live_manifest(m).d==m.d and m.source_ok(),
         'changed private scope or component records')
    return pins,refs


def receipts(project,request_id,selected,pins,jobs,auth,content,charge):
    """Use the exact component approval and return partition, never the shared cast job."""
    R.DR.AS.check(auth,expected_kind=TD.DD.JOB_KIND)
    st, = [s for s in project['stages'] if s['id']==request_id]
    o, = st['makes']
    need(o['kind']==TD.PRQ.KIND and o['role'].startswith(R.TCT.ROLE)
         and selected==st['inputs'] and auth['project']==project['name']
         and auth['job_set']==pins[selected[0]] and 'work_claims' not in auth
         and auth['provider_request_sha256']==pins[request_id]['sha256'],
         'wrong component request or authorization')
    R.TCT.complete(o['role'],project,jobs,auth['jobs'],selected,pins)
    rows = TR.delivery_rows(jobs,auth,content,charge)
    R.CB._partition([j['id'] for j in jobs['jobs']],{auth['reservation']['attempt_id']:list(rows)})
    return rows
