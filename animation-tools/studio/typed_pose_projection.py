"""Reference current typed pose intake evidence in a one-scene contract audit.

Only checked() may return live references. Keep the exact replayed worker
declarations separate from independently verified packet references.
Neither a serialized role map nor a completed graph proves a packet.
"""
from collections import Counter
from copy import deepcopy
from pathlib import Path

from studio import typed_pose_requests as TP

TA, PC, I, need = TP.TA, TP.PC, TP.I, TP.need
AMI = I.AMI
PREFIX = 'pose-amodal-packet@'


def _policy(policy):
    gate = AMI.PACKET_REVIEW
    need(AMI.PACKET not in policy.get('raw',()) and PC.GATE_FLOOR[AMI.PACKET]=={gate}
         and policy['gates'].get(AMI.PACKET)=={gate:AMI.PACKET_REVIEW_RULE}
         and policy['human'].get(gate)=='reviewer',
         'exact independent amodal packet review required')


def _inventory(name,event,scope,rules,graph,bound,pins):
    """Index identities only. Never infer any approval from these inputs."""
    by,out,_,_,selected,guards = graph
    slots = {PREFIX+who+f':{n:02d}':(who,pose)
             for who in scope['cast'] for n,pose in enumerate(TP.P.NC.pose_slots())}
    need(slots and all({k for k in rows if k.startswith(PREFIX)}==slots.keys()
                       for rows in (rules,bound)) and not slots.keys() & scope['bindings'].keys(),
         'missing, extra or manually bound pose packet role')
    used = {s for ids in scope['bindings'].values() for s in ids}
    auxiliary = Counter(scope['auxiliary'])
    roles,producers,evidence = {},{},{}
    for key,(who,pose) in slots.items():
        need(rules[key]==PC.Role(key,TA.TD.DEPT,((AMI.PACKET,1),),mode='source',many=True),
             'changed independent packet obligation')
        suffix = key[len(PREFIX)-1:]
        observer, = bound['pose-observer-job'+suffix]
        picture, = bound['pose-picture'+suffix]
        layers = bound['pose-layer'+suffix]
        packets = bound[key]
        need(layers and len(set(layers))==len(layers)==len(packets)
             and set(layers)<=selected[picture].keys()
             and {*layers,picture}<=selected[observer].keys(),
             'incomplete observed layer set')
        remaining = set(layers)
        for sid in packets:
            need(sid not in used and sid not in producers and auxiliary[sid]==1
                 and sid in pins and TA.SP.pin_shape(pins[sid],AMI.PACKET)['id']==sid,
                 'unregistered, repeated or rebound packet')
            st = by[sid]
            inputs = st.get('inputs',[])
            need(len(inputs)==3 and inputs[0]==observer and inputs[1] in remaining
                 and inputs[2]==picture and list(selected[sid])==inputs and not guards[sid]
                 and all(selected[sid][i]==(i,out[i][0]) and pins[i]['id']==i for i in inputs),
                 'foreign pose job, repeated layer, picture or guard')
            remaining.remove(inputs[1])
            digest = I.scope_digest(name,event,*(pins[i] for i in inputs))
            expected = I.declaration(sid,digest,pins[sid]['sha256'])
            need(TP.RUN.coordinator_mode(st)==I.MODE and not out[sid][0].get('source')
                 and out[sid][0]['id']==sid and out[sid][0]['kind']==AMI.PACKET
                 and st==dict(id=sid,department=TA.TD.DEPT,run=['{py}',I.WORKER,I.MODE],
                              inputs=inputs,needs=inputs,guard_inputs=[],makes=[expected],retries=0),
                 'wrong typed packet declaration or producer')
            producers[sid] = key
            evidence[sid] = pins[sid]
        # Each independently observed layer must feed the corresponding
        # source and mask in this same slot. No guard can substitute for it.
        sources = {}
        for stem in ('pose-amodal-source','pose-amodal-mask'):
            children = bound[stem+suffix]
            seen = set()
            for child in children:
                packet, = set(packets).intersection(selected[child])
                layer = by[packet]['inputs'][1]
                parents = {observer,layer,packet}
                if stem=='pose-amodal-source':
                    sources[packet] = child
                else:
                    parents.add(sources[packet])
                need(packet not in seen and set(selected[child])==parents and not guards[child],
                     'missing, repeated or substituted independent intake consumer')
                seen.add(packet)
            need(seen==set(packets),'unconsumed independent packet')
        roles[key] = dict(view=who,pose=pose,evidence=packets)
    need(producers.keys()=={s for s,items in out.items() if any(o['kind']==AMI.PACKET for o in items)},
         'unclaimed or mixed independent packet producer')
    return deepcopy(dict(roles=roles,evidence=evidence,shared_producers=producers,
                         execution_authorized=False,provider_authorized=False,production_release=False))


def _declarations(scope,rules,graph,bound,index,packets):
    """Partition an already replayed native roster. No evidence or approval here."""
    by,out,_,_,selected,guards = graph
    def names(rows):
        return {k for k in rows if k.startswith(('pose-','articulation@'))}
    expected = names(rules)
    references = {k for k in expected if k.startswith(PREFIX)}
    need(expected and names(bound)==expected and not expected & scope['bindings'].keys()
         and references==packets['roles'].keys(),'missing, extra or pre-bound pose role')
    owners = {sid:k for k in expected for sid in bound[k]}
    used = {s for ids in scope['bindings'].values() for s in ids}
    aux = Counter(scope['auxiliary'])
    need(owners.keys()==index.keys() and list(index)==[sid for sid in by if sid in owners]
         and len(owners)==sum(len(bound[k]) for k in expected)
         and used.isdisjoint(owners) and all(aux[i]==1 for i in owners),
         'hidden, missing or reused native pose producer')
    ordered = {k:[] for k in expected}
    for sid,stem in index.items():
        key = owners[sid]
        need(stem==key.partition('@')[0] and sid in by,'wrong native pose producer')
        ordered[key].append(sid)
    result = {}
    for key,rule in rules.items():
        if key not in expected:
            continue
        ids = ordered[key]
        need(ids and ids==bound[key] and (rule.many or len(ids)==1)
             and rule.id==key and rule.department==TA.TD.DEPT and not rule.optional,
             'missing, reordered or repeated native pose group')
        if key in references:
            need(rule.mode=='source' and packets['roles'][key]['evidence']==ids
                 and all(by[i].get('run')==['{py}',I.WORKER,I.MODE]
                         and 'files' not in by[i] and not out[i][0].get('source')
                         and packets['shared_producers'].get(i)==key for i in ids),
                 'foreign or supplied packet in native pose replay')
            continue
        need(rule.mode=='production' and rule.workers and not set(ids) & packets['shared_producers'].keys(),
             'packet or source cannot serve as a pose worker')
        direct = [i for k in rule.direct for i in bound[k]]
        protected = [i for k in rule.guard_direct for i in bound[k]]
        for sid in ids:
            st = by[sid]
            # The signed planner chooses the calibrated members. Preserve
            # their selection order within each role, never sort by stage ID.
            parents = list(direct)
            for parent in rule.any_direct:
                members = [i for i in selected[sid] if i in bound[parent]]
                need(members,'missing pose member')
                parents.extend(members)
            need(st.get('department')==rule.department and not st.get('diagnostic')
                 and type(st.get('retries')) is int and st['retries']==0
                 and st['run'][1] in rule.workers and TP.RUN.coordinator_mode(st)==TP.P.NC.MODES[index[sid]]
                 and len(out[sid])==1 and out[sid][0]['id']==sid
                 and rule.kinds==((out[sid][0]['kind'],1),)
                 and list(selected[sid])==st['inputs']==parents
                 and list(guards[sid])==protected and st['guard_inputs']==sorted(protected)
                 and st['needs']==parents+protected,
                 'different native pose stage, selected parent order or renderer guard')
        result[key] = ids
    return result


def _project_pins(project,scope,raw,grant):
    """Compare identities only, after MA.require verifies the live grant.

    The runner pins the selected file, including store_next's final newline.
    The one-scene contract pins the canonical graph rebuilt by TP.bind.
    """
    from studio import project_factory as PF
    canonical = PC.canon(project)
    need(type(raw) is bytes and raw in (canonical,PF.canon(project))
         and grant['project']==scope['project']==project['name']
         and grant['project_sha256']==PC.sha(raw)
         and grant['graph_sha256']==I.MA.SG.digest(project)
         and scope['project_sha256']==PC.sha(canonical),
         'Different saved project bytes, signed graph or canonical production scope.')


def checked(m,project,home,scope,rules,*,stages=None,policy=None):
    """Inside the runner's signed scope, after its full pose replay only."""
    from manifest import Manifest
    from studio import signer as SG
    need(type(m) is Manifest and m.trust==SG.PINNED.resolve() and m.project==project['name']
         and scope['source_mode']=='typed-text' and scope['character_mode']=='native-generated'
         and scope['render_mode']=='ordinary-prop' and scope['audio_mode']=='wordless'
         and scope['rates']==list(PC.RATES) and len(scope.get('local_plans',()))==1
         and stages and policy==TP.RUN.PL.POLICY,
         'signed one-scene production manifest, policy and current runner rows required')
    _policy(policy)
    need(AMI.EVALUATORS,'independent blind amodal evaluator enrollment required')
    home = Path(home).resolve()
    stamp,before = SG.stamp(m.trust),PC.digest(m.d)
    def current():
        need(m.source_ok() and m.ledger()==m.d.get('events',{}) and PC.digest(m.d)==before
             and Manifest(m.path,m.project,trust=SG.PINNED).d==m.d and SG.stamp(m.trust)==stamp,
             'changed pose source, registry, approvals or ledger')
    current()
    declarations = [s for s in project['stages'] if any(o['kind']==AMI.PACKET for o in s.get('makes',()))]
    need(declarations,'missing derived pose intakes')
    first = declarations[0]['makes']
    # require() checks the signature and scope again. It must only replay
    # an event that the runner has already committed, never record a new one.
    context = I.MA._CTX.get()
    need(context and str(context[0]['event']) in m.d['events'],
         'a previously verified current runner grant is required')
    grant = I.MA.require(m,project,I.MODE,first)
    _project_pins(project,scope,context[1],grant)
    current()
    graph = PC.project_structure(project,policy,PC.ROOT,home)
    by,out,_,anc,_,_ = graph
    cast = scope['local_plans'][0]['actors']
    need(sorted(cast)==sorted(scope['cast'])==sorted(TA.TD._cast(project))
         and out[TA.TD.STORY][0]['hash']==scope['source_sha256'],
         'different scene cast or original source')
    runtime = TA.runtime_scope(project,home)
    work = TA.CSR._current(runtime,project['character_order_scope'])
    pose_rules,index = TP._index(work,graph)
    need(all(by[s].get('run')==['{py}',I.WORKER,I.MODE] for s,k in index.items()
             if k=='pose-amodal-packet'),'independent supplied packets need their original source audit')
    ancestry = set(index).union(*(anc[s] for s in index))
    TP.D._roster(graph,ancestry,stages,grant)
    # Never perform first-time evaluator registration during an audit.
    # TP.checked verifies the exact signed facts against these durable events.
    TA.CEL.approved(None,m,[st['id'] for st in declarations])
    for st in declarations:
        i = I.registered(m,project,st['id'])
        digest,raw = I.W.regular(m.file(i),'registered independent packet',capture=True)
        need(digest==m.d['artifacts'][i]['sha256'] and len(raw)<=AMI.MAX_ENCODED+1024*1024
             and str(I.W.exact_json(raw,'registered independent packet')['receipt']['event'])
                 in m.d.get('events',{}),'prior signed evaluator replay required')
    current()
    plan = TP.checked(m,project,home,runtime,stages,grant)
    need(not plan['requests'] and not plan['holds'] and plan['project']==project
         and pose_rules.keys()<=plan['actor_stages'].keys(),
         'all current approved pose slots and final articulation required')
    bound = plan['actor_stages']
    need(all(bound[k]==scope['bindings'][k] for k in bound.keys() & scope['bindings'].keys()),
         'different role in audit and live actor replay')
    pins = {i:TA.CEL.pin(m.d['artifacts'][i]) for i in index}
    report = _inventory(m.project,m.d['source']['event'],scope,rules,graph,bound,pins)
    from studio import department_stage_requests as DS
    report['declarations'] = _declarations(scope,rules,graph,bound,index,report)
    for key,ids in report['declarations'].items():
        DS._bound_role(key,rules[key],ids,graph,scope)
    TA.CEL.approved(None,m,list(pins))
    need(I.MA.require(m,project,I.MODE,first)==grant,'pose grant changed during replay')
    _project_pins(project,scope,context[1],grant)
    current()
    return report
