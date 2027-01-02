"""One ordinary provider lane per independently approved environment partition.

These bindings are for provider validation only. Nothing here issues evidence,
reserves a position, invokes a provider, or accepts an environment delivery.
"""
from studio import chapter_environment_returns as C, typed_component_evidence as E
from studio import provider_tool_inputs as PTI

PC,TD,PS,need = E.PC,E.TD,E.PS,E.need
PRQ = TD.PRQ
ROLE = 'environment-provider-request'
JOB = 'environment-art-jobs'
AUTH = 'environment-authorization'
TOOLS = PRQ.profile(ROLE).tools


def jobs(graph):
    """Recover the order of C._parts from selected intent outputs, never job names."""
    by,out,_,anc,selected,guards = graph
    found,work,intents = {},set(),set()
    for sid,stage in by.items():
        if not any(o['kind']==C.DD.JOB_KIND for o in out[sid]):
            continue
        parents = list(selected[sid].items())
        if not any(o['kind'] in (C.EJ.KIND,C.NEI.INTENT) for _,(_,o) in parents):
            continue
        (wi,(ws,w)),(ii,(owner,intent)),*refs = parents
        part = by[owner]['makes'][0]['partition']
        need(len(out[sid])==1 and w['kind']==C.EJ.KIND and intent['kind']==C.NEI.INTENT
             and by[owner]['makes']==[C.NEI.declaration(C.NEI.INTENT,ii,part)]
             and C.RUN.coordinator_mode(by[owner])==C.NEI.INTENT and not guards[owner]
             and part not in found and ii not in intents and refs
             and sorted(p['kind'] for _,(_,p) in refs)==['data','story-source']
             and all(root in anc[ws] for _,(root,_) in refs)
             and list(selected[sid])==[wi,ii,*sorted(i for i,_ in refs)]
             and not guards[sid] and C.RUN.coordinator_mode(stage)==C.JOBS
             and not stage.get('diagnostic') and stage.get('retries')==0,
             'wrong, repeated or unscoped environment partition')
        found[part] = sid
        work.add(wi)
        intents.add(ii)
    need(len(work)<=1 and intents=={o['id'] for st in by.values() for o in st.get('makes',())
                                    if o['kind']==C.NEI.INTENT},
         'different environment work or unmatched dispatch intent')
    return [found[k] for k in sorted(found)]


def _groups(req,count):
    keys = [*('environment-'+k for k in E.PA.KINDS),'environment-budget','environment-ledger',
            'environment-preflight',*E.RD.roles(ROLE),AUTH,'environment-started',
            *E.PT.roles(ROLE),*E.PBS.roles(ROLE)]
    groups = {}
    for kind,key in zip(E.KINDS,keys,strict=True):
        rule = req[key]
        need(count and rule.kinds==((kind,1),) and rule.many and rule.workers
             and rule.department=='background','wrong environment provider contract '+key)
        if kind in E.PA.KINDS:
            need(rule.per_request==E.PA.request_roles(key,req)==(ROLE,),
                 'wrong environment observation family')
        groups[kind] = [(ROLE,key)]*count
    return groups


def prefix(graph):
    """Validate order only. Declarations alone never prove settlement."""
    by,out,_,_,selected,guards = graph
    roster = jobs(graph)
    requests,owned = [],set()
    done = step = 0
    for sid,st in by.items():
        for o in st.get('makes',()):
            kind = o['kind']
            if kind==PRQ.KIND:
                if o.get('role')!=ROLE:
                    need(not set(roster).intersection(st['needs']),'relabeled environment request')
                    continue
                need(step==0 and done<len(roster),'another environment partition is still open')
                j = roster[done]
                PRQ.validate_stage(st)
                need(o['id']==sid and st['inputs'][0]==j==out[j][0]['id']
                     and st['needs'][0]==j and list(selected[sid])==st['inputs']
                     and st['inputs'][1:-len(TOOLS)]==list(selected[j])
                     and sid=='request-'+PC.digest([ROLE,st['inputs']])[:32],
                     'wrong ordered environment request or job')
                requests.append(sid)
            elif o.get('request_role')==ROLE:
                need(step and kind==E.KINDS[step-1] and len(st['makes'])==1 and sid==o['id']
                     and st['department']=='background' and not st.get('diagnostic')
                     and type(st.get('retries')) is int and st['retries']==0,
                     'missing, repeated or reordered environment evidence')
                rid = requests[-1]
                if kind in (*E.PA.KINDS,*E.PP.KINDS,E.PF.KIND):
                    need(st['inputs'][0]==rid and rid in selected[sid],
                         'environment evidence from another request')
                else:
                    need(o['request_id']==rid,'wrong environment evidence request')
                if kind in E.PA.KINDS:
                    need(sid==E.PA.proposal(by[rid],kind)['id'],'foreign environment observation')
            else:
                if kind in E.KINDS:
                    need(owned.isdisjoint(set(selected[sid])|set(guards[sid])),
                         'relabeled environment evidence')
                continue
            owned.add(sid)
            step += 1
            if step==1+len(E.KINDS):
                done += 1
                step = 0
    return roster,requests,done


def context(project,scope,req,graph,home,mapped):
    """Expose every actual declaration including the one active partition."""
    by,out,_,_,selected,_ = graph
    if not any(o.get('role')==ROLE or o.get('request_role')==ROLE
               for st in by.values() for o in st.get('makes',())):
        return mapped
    roster,requests,_ = prefix(graph)
    groups = _groups(req,1)
    evidence = [(o['kind'],sid) for sid,st in by.items() for o in st.get('makes',())
                if o.get('request_role')==ROLE]
    keys = {pairs[0][1] for pairs in groups.values()}
    need(project['environment_mode']==scope['environment_mode']=='native-generated'
         and {ROLE,JOB,*keys}.isdisjoint(mapped) and requests
         and {*roster,*requests,*(s for _,s in evidence)}<=set(scope['auxiliary']),
         'aliased, missing or foreign environment declaration')
    for _,why in PS.tool_faults(req,mapped,by,out,selected,home):
        raise PC.ContractError(why)
    proofs = []
    for key in TOOLS:
        root = PTI.ROOTS[key]
        q = PS._proof(key,[root],out)
        need(mapped[key+'-input']==[root] and mapped[key]==[q['id']],
             'different original environment tool or proof')
        proofs.append(q['id'])
    bound = dict(mapped)
    bound[JOB] = roster[:len(requests)]
    for rid,jid in zip(requests,bound[JOB],strict=True):
        st = by[rid]
        q = PRQ.proposal(ROLE,req,bound,graph,job_stage=jid)
        need([s for s,o in selected[jid].values() if o['kind']=='data']==mapped['source']
             and rid==q['id'] and st==dict(id=rid,department='background',needs=q['needs'],
             inputs=q['inputs'],guard_inputs=sorted(proofs),run=['{py}',PRQ.WORKER,PRQ.MODE],
             makes=[PRQ.declaration(**q['params'])],retries=0)
             and PRQ.validate_binding(ROLE,st,req,bound,graph,home),
             'wrong environment request, partition order or original tool guards')
    bound[ROLE] = requests
    for kind,sid in evidence:
        bound.setdefault(groups[kind][0][1],[]).append(sid)
    return bound


def _next(project,home,graph,scope,req,bound,roster,*,manifest,pins=None,documents=None):
    """One declaration for one open partition. None is structural inspection only."""
    from studio import typed_provider_partitions as partitions
    all_jobs,requests,done = prefix(graph)
    need(roster and roster==all_jobs and set(roster)<=set(scope['auxiliary'])
         and all([s for s,o in graph[4][j].values() if o['kind']=='data']==bound['source']
                 for j in roster) and bound.get(ROLE,[])==requests
         and bound.get(JOB,[])==roster[:len(requests)],
         'exact ordered environment job declarations required')
    if done==len(roster):
        return []
    active = roster[done]
    if manifest is not None:
        need(pins and documents and set(documents)==set(roster),
             'current independent partition records required before a live offer')
        before = _decision(manifest,project,graph,req,bound,pins,documents)
    if done==len(requests):
        item = dict(role=ROLE,blocker='CURRENT_ENVIRONMENT_REQUEST_REQUIRED')
        PS._requests(item,project,dict(scope,bindings={**bound,JOB:[active]}),req,graph,home,manifest)
        batch = item['proposals']
        need(item['status']=='DECLARATION_SET_READY_NOT_APPROVED' and not item.get('blocker')
             and [q['inputs'][0] for q in batch]==[active]
             and batch[0]['params']['role']==ROLE,'foreign environment request')
    else:
        for kind,pairs in _groups(req,1).items():
            if len(bound.get(pairs[0][1],[]))==done:
                batch = partitions.batch(project,scope,req,bound,graph,home,kind,pairs,manifest)
                break
        else:
            raise PC.ContractError('incomplete environment provider declaration')
    if manifest is None:
        return batch
    need(len(batch)==1 and before==_decision(manifest,project,graph,req,bound,pins,documents),
         'changed current environment issuance or delivery missing')
    return batch,before[0]


def _checked(project,home,graph,scope):
    from studio import typed_provider_partitions as partitions
    profile = {k:scope[k] for k in E.TA.CSR.CO.PROFILE_FIELDS}
    req = PC.requirements('typed-text',cast=scope['cast'],rates=scope['rates'],**profile)
    checks,bound = TD.context(project,scope,req,graph,home)
    need(TD.ROLE in checks and JOB not in scope['bindings'],'exact original scene profile required')
    partitions.validate(checks,bound,graph,home,scope)
    return checks,bound


def settled(m,project,home,graph,scope,pins):
    """Verify the entire historical chain before the ordinary chapter reads returns."""
    roster,requests,done = prefix(graph)
    if not roster or done<len(roster):
        return False
    from studio import typed_plate_settlement as TPS
    _,bound = _checked(project,home,graph,scope)
    need(bound[JOB]==roster and bound[ROLE]==requests and len(bound[E.PBS.roles(ROLE)[-1]])==done,
         'incomplete environment settlements')
    TPS.current(m,project,graph,roster,pins)
    return True


def _identity(body,pin,doc):
    expected = [v['id'] for v in doc['jobs']]
    need(expected and expected==sorted(set(expected)) and body['job_set']==pin
         and body['jobs']==expected,'partial, repeated or substituted environment job selection')
    PRQ._subject(ROLE,None,doc,expected)
    return expected


def live_partition(roster):
    """Exactly one partition may use a fresh journal position."""
    need(len(roster)==1,'each environment partition needs a fresh journal position')


def _position(body,head):
    """Never carry a pre-reservation quote across a changed journal head."""
    need(PC.hash_ok(head) and body['position']['store_head']==head,
         'new partition quote requires the exact current journal head')


def _decision(m,project,graph,req,bound,pins,documents):
    """Replay the signed prefix before consulting this partition's independent quote."""
    from studio import typed_plate_settlement as TPS, provider_quote_input as Q
    from studio import art_terminal_verifier as AT, typed_cel_returns as R
    R.A.MA.active(R.A.MODE)
    roster,requests,done = prefix(graph)
    need(done<len(roster),'no open environment partition')
    live_partition(roster[done:len(requests)] if done<len(requests) else [roster[done]])
    i = roster[done]
    head = (TPS.prefix_current(m,project,graph,roster,pins) if done
            else PRQ.I._journal(m,None)['head'])
    need(PC.hash_ok(head) and Q.prior(m,i)['gate']==Q.GATE,
         'missing signed prior settlements or independent environment quote')
    if done==len(requests):
        q = PRQ.proposal(ROLE,req,{**bound,JOB:[i]},graph,job_stage=i)
        body = PRQ.I.verified(m,project,i,q['inputs'])
        _position(body,head)
    elif len(bound.get(AUTH,[]))==done:
        body = PRQ.verified(m,project,requests[done])
        _position(body,head)
    else:
        # Only historical replay may use the consumed position of this authorization.
        aid,rid = bound[AUTH][done],requests[done]
        auth = R.RI.metadata(m,m.d['artifacts'][aid])
        a,j = AT.auth_current(m,auth,aid)
        need(R.P.pin(a)==pins[aid] and R.P.pin(j)==pins[i]
             and auth['provider_request_sha256']==pins[rid]['sha256'],
             'foreign current environment authorization')
        _identity(auth,pins[i],documents[i])
        with PRQ._published_check(m,project):
            body = PRQ.verified(m,project,rid)
        need(auth['reservation']['attempt_id']==body['request']['attempt_id'],
             'different current environment reservation')
    _identity(body,pins[i],documents[i])
    need(PRQ.I._journal(m,head)['head']==head,'changed environment journal')
    return head,body


def pending(m,project,home,graph,scope,pins,batch,documents):
    """Only after the ordinary approved work, consent, partition and recipe replay."""
    from studio import typed_cel_returns as R
    req,bound = _checked(project,home,graph,scope)
    roster = jobs(graph)
    need(m is not None and roster and not batch.pending and set(roster)==set(documents)
         and set(roster)<=batch.used and set(roster)<=set(scope['auxiliary'])
         and all(graph[1][j][0]['id']==j for j in roster),
         'missing current registered environment job or recipe')
    for key in TOOLS:
        PS._signed_pin(m,project,scope,graph,graph[1][PTI.ROOTS[key]][0])
        R._witness(m,bound[key][0],PTI.V.GATE,'PTV-01')
    return _next(project,home,graph,scope,req,bound,roster,manifest=m,pins=pins,documents=documents)
