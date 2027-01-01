"""Resume the native pose planner from current source-first actor receipts.

Roles are reconstructed inside the existing signed advance only. No project
field can nominate an actor, a pose slot, an external packet or an approval.
"""
from pathlib import Path

from studio import typed_actor_requests as TA, character_raster_scope as CRS
from studio import typed_layout_discovery as D

P, PC, RUN, need = TA.poses, TA.PC, TA.RUN, TA.need


def _index(work,graph):
    """Group only actual native pose products and independent given roots."""
    by,out = graph[:2]
    # Registry order is topological. Serialized role keys are alphabetical.
    contract = PC.requirements(source_mode=work['source_mode'],cast=sorted(work['actors']),
                               rates=work['rates'],**work['profile'])
    rules = {k:work['roles'][k] for k in contract if k.startswith(('pose-','articulation@'))
             and k in work['roles']}
    kinds = {}
    for k,rule in rules.items():
        (kind,count), = rule['kinds']
        stem = k.partition('@')[0]
        need(count==1 and kinds.setdefault(kind,stem)==stem,'ambiguous native pose kind')
    index = {}
    for sid,items in out.items():
        if any(o['kind'] in kinds for o in items):
            o, = items
            st = by[sid]
            need(not st.get('diagnostic') and st['department']==TA.TD.DEPT,'draft or foreign pose stage')
            if o['kind']==P.AMI.PACKET:
                need(o.get('source') and 'files' in st and PC.hash_ok(o['hash']),
                     'independently supplied, pinned amodal packet required')
            else:
                need(o['id']==sid and 'run' in st,'aliased pose output')
            index[sid] = kinds[o['kind']]
    return rules,index


def _bindings(work,graph,actors,index,suites,packets):
    """A plan belongs to its actual assembly job. Follow selected plan
    descendants only. Independently supplied packets name an observer pin.
    """
    by,out,_,_,selected,guards = graph
    bound = dict(actors)
    slots,assemblies = {},{}
    for who in work['actors']:
        sid, = actors['assembly-jobs@'+who]
        need(sid not in assemblies and tuple(suites[who])==P.NC.pose_slots(),
             'aliased assembly or incomplete pose suite')
        assemblies[sid] = who
    for sid,stem in index.items():
        if stem=='pose-amodal-packet':
            continue
        st = by[sid]
        if stem in ('pose-calibration','pose-plan','articulation'):
            who, = [assemblies[s] for s,_ in selected[sid].values() if s in assemblies]
            suffix = who
            if stem=='pose-plan':
                n, = [n for n,(q,_) in enumerate(suites[who].values())
                      if st['makes']==[P.PR.declaration(P.PR.PLAN,sid,q['job'])]]
                suffix += f':{n:02d}'
                slots[sid] = suffix
        else:
            suffix, = {slots[s] for s,_ in selected[sid].values() if s in slots}
            slots[sid] = suffix
        key = stem+'@'+suffix
        rule = work['roles'][key]
        need(RUN.coordinator_mode(st)==rule['coordinator'] and (rule['many'] or key not in bound),
             'wrong or repeated native pose producer')
        bound.setdefault(key,[]).append(sid)
    need(packets.keys()=={s for s,k in index.items() if k=='pose-amodal-packet'},
         'unassigned external packet')
    for sid,observer in packets.items():
        need(index.get(observer)=='pose-observer-job','packet does not name a current observer')
        bound.setdefault('pose-amodal-packet@'+slots[observer],[]).append(sid)

    owners = {s:k for k,ids in bound.items() for s in ids}
    need(len(owners)==sum(map(len,bound.values())),'reused character producer')
    for sid in index:
        rule = work['roles'][owners[sid]]
        if rule['mode']=='source':
            continue
        parents,protected = CRS._edges(rule,sid,work['roles'],bound,owners,out,selected,guards)
        o, = out[sid]
        if o['kind'] in (P.AP.LAYER,P.PR.RENDER_MASK):
            who = rule['actor']
            CRS._declaration(rule,work['actors'][who],by[sid],o,parents,protected,True)
            d = o['draws']
            need(suites[who][rule['pose']][1][P._unit(d)]['job']==d['item'],
                 'raster belongs to another assembly group')
            if o['kind']==P.PR.RENDER_MASK:
                layer, = [v for _,v in selected[sid].values() if v['kind']==P.AP.LAYER]
                need(layer['draws']==d,'renderer mask belongs to another layer')
    return bound


class _Replay(P._Actor):
    def existing(self,rule,requests):
        super().existing(rule,requests)
        # The shared planner can replay renamed manual declarations. Here
        # require the exact automatic IDs, inputs, guards and jobs as well.
        self.replayed.extend(requests)


def checked(m,project,home,scope,stages,grant):
    """Return an append-only proposal. Only fully replayed finals fall through."""
    from manifest import Manifest
    from studio import signer as SG
    from studio.art_terminal_verifier import signed

    home = Path(home).resolve()
    plan = TA.adoption(m,project,home,scope,stages,grant)
    if plan['requests']:
        return plan
    graph = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
    by,out,_,anc,selected,guards = graph
    work = TA.CSR._current(scope,project['character_order_scope'])
    CRS._subjects(work)
    rules,index = _index(work,graph)
    actors = plan['actor_stages']
    targets = set(index) | {s for k,ids in actors.items() if k.startswith('assembly-jobs@') for s in ids}
    ancestry = targets.union(*(anc[s] for s in targets))
    ids = [out[s][0]['id'] for s in targets]
    stamp = SG.stamp(m.trust)

    def current():
        need(m.source_ok() and Manifest(m.path,project=m.project,trust=m.trust).d==m.d
             and SG.stamp(m.trust)==stamp,'changed pose authority')
        for who in work['actors']:
            co, = actors['component-observation@'+who]
            need(D.MA.require(m,project,TA.GO.C3,by[co]['makes'])==grant,
                 'different private actor scope')
        D._roster(graph,ancestry,stages,grant)

    current()
    pins,_,_ = D._records_for(graph,ancestry,ids,m.d['artifacts'],m.d['source'])
    TA.CEL.approved(None,m,ids)
    records = m.d['artifacts']
    suites,packets = {},{}
    for target in plan['measurements']:
        who = target['source_entity']
        ai, = actors['design-adoption@'+who]
        ji, = actors['assembly-jobs@'+who]
        need(set(guards[ji])=={ai} and TA.DA.approved_live(m,ai,'design-adoption')
             and TA.DA.approved_live(m,ji,'assembly-jobs') and D.LN.proven(m,ji,by[ji])
             and D.LN.proven(m,ai,by[ai]),'approved adoption guard and current assembly required')
        adoption = TA.RI.metadata(m,records[ai])
        need(all(adoption[k]==target[k] for k in ('actor','canonical_entity','state')),
             'wrong adopted source actor or state')
        suites[who] = P._suite(TA.RI.metadata(m,records[ji]),target['actor'])
    for sid,stem in index.items():
        if stem!='pose-amodal-packet':
            continue
        i = out[sid][0]['id']
        need(P.AMI.EVALUATORS and P.AMI.registered_packet(m,m.file(i))==i,
             'enrolled independent evaluator and registered private packet required')
        signed(m,records[i],P.AMI.PACKET_REVIEW,P.AMI.PACKET_REVIEW_RULE,'reviewer')
        packets[sid] = TA.SP.exact_pin(pins,TA.RI.metadata(m,records[i])['job'])

    bound = _bindings(work,graph,actors,index,suites,packets)
    need(not bound.keys() & scope['bindings'].keys() and
         {i for row in bound.values() for i in row}<=set(scope['auxiliary']),
         'manual or aliased source-first actor binding')
    local = dict(scope,bindings={**scope['bindings'],**bound})
    declarations,pending = [],{}
    snapshots = []
    for who in work['actors']:
        live = _Replay(m,project,local,work,who,by,out,selected,guards)
        live.replayed = []
        ordered = [r for r in rules.values() if r['actor']==who]
        need(tuple(r['pose'] for r in ordered if r['coordinator']==P.PR.PLAN)==P.NC.pose_slots(),
             'incomplete native pose order')
        blocked,offers = P._propose(who,ordered,bound,live,'Current approved assembly required.')
        need(not blocked.keys() & bound.keys(),'unverified or foreign bound pose evidence')
        snapshots.append(live)
        declarations.extend(live.replayed)
        for key,rows in offers.items():
            declarations.extend(rows)
            bound[key] = [r['id'] for r in rows]
        pending.update(blocked)
    doc,missing = TA._extend(project,home,declarations)
    current()
    for live in snapshots:
        live.fresh()
    TA.CEL.approved(None,m,ids)
    need(missing or (not pending and rules.keys()<=bound.keys()),
         'independent calibration, observer and complete amodal evidence required')
    return dict(plan,project=doc,requests=missing,actor_stages=bound,
                holds=['Current signed pose checks and independent visible and amodal evidence required.']
                      if missing else [])
