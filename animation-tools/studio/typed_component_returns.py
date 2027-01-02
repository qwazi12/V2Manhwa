"""Per-actor typed component returns using the existing design return workers.

One shared full-cast C2 dispatch feeds disjoint C3 requests. The approved
C3 jobs, attempts, raw identities and candidate packs stay per actor. Only
signed continuation can advance the live graph. This module never fetches,
decodes, launches, approves, reserves or settles anything.
"""
from copy import deepcopy
from pathlib import Path

from studio import typed_component_evidence as E

PC,TR,TD,TA,TCT,need = E.PC,E.TR,E.TD,E.TA,E.TCT,E.need
CB,DR = TCT.TC.CB,TR.DR
SOURCE,RAW,BATCH,PACK = ('component-return-bytes','component-raw','component-batch','component-pack')
STEMS = dict(zip((TR.SOURCE,TR.RAW,TR.BATCH,TR.PACK),(SOURCE,RAW,BATCH,PACK)))


def raw_id(job_id):
    need(PC.hash_ok(job_id),'component job identity required')
    return RAW+'-'+job_id[:32]


def batch_id(who,job_sid):
    return BATCH+'-'+PC.digest([who,job_sid])[:32]


def pack_id(who,job_sid):
    return PACK+'-'+PC.digest([who,job_sid])[:32]


def _selection(graph,plan):
    """Only the existing provider continuation can supply this role roster."""
    return _selection_for(graph,[t['source_entity'] for t in plan['measurements']],plan['actor_stages'])


def _selection_for(graph,names,bound):
    by,out,_,_,selected,guards = graph
    result,used = {},set()
    for who in names:
        role = TCT.ROLE+who
        def one(key):
            return CB._one(bound[key])
        rid = one(role)
        auth = one('component-authorization@'+who)
        start = one('component-started@'+who)
        content,terminal = map(one,E.PT.roles(role))
        _,_,charge,settled = map(one,E.PBS.roles(role))
        ji = one(TCT.TC.BATCH+who)
        ids = dict(job_set=ji,authorization=auth,terminal_evidence=content,
                   terminal_attestation=terminal,settlement_attestation=settled,charge_evidence=charge)
        stages = {rid,start,*ids.values()}
        need(who not in result and len(stages)==len(DR.EVIDENCE)+2 and stages.isdisjoint(used)
             and all(CB._one(out[i])['id']==i and CB._one(out[i])['kind']==DR.EVIDENCE[k]
                     for k,i in ids.items())
             and by[rid]['makes'][0]['role']==role and by[rid]['inputs'][0]==ji
             and list(selected[auth])[:2]==[ji,rid] and set(guards[terminal])==set(guards[content])=={start}
             and list(selected[settled])==[auth,terminal,charge,content]
             and E.PBS.validate_inputs(by[settled],by,selected[settled],TD._home(by)),
             'incomplete or exchanged actor settlement')
        used.update(stages)
        result[who] = rid,ids
    need(result,'empty component roster')
    return result


def _declared(graph,selection):
    """Do not let renamed, unselected or extra actor returns escape replay."""
    by,out,_,_,selected,guards = graph
    anchors = {i for _,ids in selection.values() for i in ids.values()}
    shared = TR._declared(graph)
    return {sid for sid,s in by.items() if sid.startswith(tuple(k+'-' for k in STEMS.values()))
            or (any(o['kind'] in TR.KINDS for o in out[sid])
                and ((s['department']==TD.DEPT and sid not in shared) or
                     anchors.intersection(set(selected[sid])|set(guards[sid]))))}


def native_groups(work,who,ids,draws):
    """Use the native actor order for each planned C3 source and raw return."""
    order = work['actors'][who]
    need(draws and [d['item'] for d in draws]==sorted({d['item'] for d in draws})
         and len({d['part'] for d in draws})==len(draws)
         and ids.keys()==DR.EVIDENCE.keys() and len(ids)==len(set(ids.values())),
         'incomplete actor job or receipt roster')

    def key(stem):
        return 'component-'+stem+'@'+who

    fields = dict(job_set='art-jobs',authorization='authorization',
                  terminal_evidence='terminal-content',terminal_attestation='terminal',
                  charge_evidence='charge',settlement_attestation='settlement')
    rows = {key(stem):{ids[k]:(ids[k],DR.EVIDENCE[k])} for k,stem in fields.items()}
    def declare(stem,d):
        rule = work['roles'][key(stem)]
        need(rule['actor']==who and set(rows)==set(rule['direct']+rule['any_direct'])
             and not rule['guard_direct'],'different native component return contract')
        choices = {k:list(rows[k]) for k in rule['any_direct']}
        return CB._request(rule,order['order_sha256'],rows,choices,dict(draws=d))

    sources,raw = [],[]
    for d in draws:
        need(TR.RUN.design_draws(d) and d['actor']==order['subject']['canonical_entity']
             and d['part'].startswith(('component-','mouth:')) and PC.hash_ok(d['item']),
             'foreign actor or invalid component job')
        q = declare('return-bytes',d)
        sources.append(q)
        rows[key('return-bytes')] = {q['id']:(q['id'],DR.SOURCE_KIND)}
        raw.append(declare('raw',d))
        del rows[key('return-bytes')]
    ji = ids['job_set']
    def grouped(i,mode,inputs):
        return dict(id=i,mode=mode,inputs=inputs,needs=list(inputs),params=dict(output_id=i,scoped=True))
    batch = grouped(batch_id(who,ji),'design-candidate-batch',
                    [*(ids[k] for k in DR.EVIDENCE),*(q['id'] for q in raw)])
    pack = grouped(pack_id(who,ji),'design-candidate-pack',[ji,batch['id']])
    return {TR.SOURCE:sources,TR.RAW:raw,TR.BATCH:[batch],TR.PACK:[pack]}


def _groups(project,graph,plan,selection,jobs,pins,*,scope=None):
    """Rebuild every job and actor edge before accepting any prior return."""
    by,out = graph[:2]
    expected = {t['source_entity']:t for t in plan['measurements']}
    need(set(expected)==set(jobs)==set(selection)==set(TD._cast(project)),
         'missing or foreign C3 job set')
    from studio import typed_component_inputs as inputs
    work = None
    if inputs.planned(by):
        if scope is None:
            scope = TA.runtime_scope(project,TD._home(by))
        work = TA.CSR._current(scope,project['character_order_scope'])
    groups = {k:[] for k in STEMS}
    roles,used = {},set()
    for who,(rid,ids) in selection.items():
        ji = ids['job_set']
        doc = jobs[who]
        units = [j['id'] for j in doc['jobs']]
        TCT.complete(TCT.ROLE+who,project,doc,units,by[rid]['inputs'],pins)
        source = by[ji]['needs'][3]
        intent = TCT.TC.CJ.validate_intent(PC.strict(TCT.TC.DWI._root(by,out,TD._home(by),source)))
        need(doc['component_basis']['state']==expected[who]['state']==intent['active_state']
             and doc['model']==intent['model'] and all(j['canvas']==intent['canvas'] for j in doc['jobs'])
             and used.isdisjoint(units) and len({j['role'] for j in doc['jobs']})==len(units),
             'foreign state, model, dimensions or repeated component job')
        used.update(units)
        if work is not None:
            rows = native_groups(work,who,ids,[DR.draws(j) for j in doc['jobs']])
        else:
            rows = TR.return_groups(doc,ids,{i:i for i in ids.values()},source=SOURCE,
                                    raw_name=raw_id,batch_id=batch_id(who,ji),pack_id=pack_id(who,ji))
        for key,stem in STEMS.items():
            groups[key].extend(rows[key])
            roles[stem+'@'+who] = [q['id'] for q in rows[key]]
    ids = [q['id'] for row in groups.values() for q in row]
    need(len(set(ids))==len(ids),'aliased component return identity')
    return groups,roles


def _project(project,home,scope,plan,graph,selection,jobs,pins,limit):
    need(type(limit) is int and 1<=limit<=len(STEMS)
         and project==plan['project'] and not plan['requests'],'current component evidence required')
    groups,roles = _groups(project,graph,plan,selection,jobs,pins,scope=scope)
    current = _declared(graph,selection)
    need(current<=set(scope['auxiliary']),'component returns cannot replace canonical roles')
    ordered = [q['id'] for rows in groups.values() for q in rows]
    need([sid for sid in graph[0] if sid in current]==ordered[:len(current)],
         'extra or reordered component return roster')
    batch = []
    phase,rows = TR.next_group(graph,groups,current)
    for _ in range(limit):
        if not phase:
            break
        batch.extend(rows)
        current.update(q['id'] for q in rows)
        project = TR._extend(project,home,rows)
        graph = TR._graph(project,home)
        need(current==_declared(graph,selection),'changed return identities')
        phase,rows = TR.next_group(graph,groups,current)
    actors = deepcopy(plan['actor_stages'])
    actors.update({k:v for k,v in roles.items() if set(v)<=current})
    return dict(plan,project=project,requests=batch,actor_stages=actors,component_jobs=jobs,
                holds=['Each return requires its exact current approval and signed private run. '
                       'Independent C3 measurements and component review remain mandatory.'])


def continuation(project,home,scope,jobs,pack,pins,recipes,component_jobs,*,limit=1):
    """Unsigned declaration projection only. No production or private evidence."""
    home = Path(home).resolve()
    plan = E.continuation(project,home,scope,jobs,pack,pins,recipes)
    need(not plan['requests'],'complete actor evidence declarations required first')
    graph = TR._graph(project,home)
    return _project(project,home,scope,plan,graph,_selection(graph,plan),component_jobs,pins,limit)


def _actor_receipts(m,project,graph,who,rid,ids,pins,rec,jobs,existing):
    """Replay approval and delivery from a single already settled attempt."""
    from studio import art_terminal_verifier as AT
    from studio.gateset import Ctx
    by = graph[0]
    ji,aid = ids['job_set'],ids['authorization']
    def read(i):
        return TA.RI.metadata(m,m.d['artifacts'][i])
    auth = read(aid)
    AT.auth_current(m,auth,aid)
    need(AT.same(auth['job_set'],pins[ji]) and auth['provider_request_sha256']==pins[rid]['sha256']
         and 'work_claims' not in auth, 'wrong component job, attempt or request')
    TCT.complete(TCT.ROLE+who,project,jobs,auth['jobs'],by[rid]['inputs'],pins)
    for name,gate in TR.SIGNED.items():
        AT.signed(m,rec[ids[name]][1],gate,gate+'-1')
    def verified(name,worker):
        i = ids[name]
        v = worker.verified(m,project,i)
        need(AT.same(v,read(i)),'different current component '+name)
        return v
    terminal = verified('terminal_attestation',E.PT)
    content = verified('terminal_evidence',E.PT)
    charge = verified('charge_evidence',E.PBS)
    settled = verified('settlement_attestation',E.PBS)
    roster = TR.delivery_rows(jobs,auth,content,charge)
    attempt = auth['reservation']['attempt_id']
    CB._partition([j['id'] for j in jobs['jobs']],{attempt:list(roster)})
    head = TR._journal(m,auth,settled,charge,terminal,pins,ids)
    from studio import typed_settled_replay as TSR, typed_component_inputs as inputs
    if inputs.planned(by):
        with TD.PRQ._published_check(m,project):
            TSR.check_current(m,project,rid,head,actor=True)
    c = Ctx(PC.ROOT,project,m.file(ji),m=m,id=ji)
    DR.original_scope(m,c,rec,list(ids.values()),[],auth['jobs'][0])
    for i in existing:
        path,a = rec[i]
        need(DR.DJ.live(m,i,TR.CHECKS[TR.KINDS.index(a['kind'])]),
             'missing current component return witness')
        if a['kind'] in TR.RUN.DESIGN_MEDIA:
            draws = by[i]['makes'][0]['draws']
            row = roster[draws['item']]
            need(a['draws']==draws and a['sha256']==row['sha256'] and path.stat().st_size==row['bytes'],
                 'registered component bytes differ from delivery')
    batch,pack = batch_id(who,ji),pack_id(who,ji)
    registered = None
    if batch in existing:
        doc = TD.DD.delivery_shape(read(batch),auth,jobs)
        # _project has replayed every declaration. Bind those same raw IDs
        # in delivery order before checking the independently measured pack.
        raw = [i for i in by[batch]['inputs'] if i not in ids.values()]
        need(len(raw)==len(roster) and set(raw)<=existing and
             [by[i]['makes'][0]['draws']['item'] for i in raw]==list(roster)
             and all(by[i]['makes'][0]['kind']==TD.DD.RAW_KIND for i in raw),
             'wrong current actor return order')
        files = [dict(row,raw=pins[i]) for i,row in zip(raw,roster.values(),strict=True)]
        need(all(AT.same(doc[k],pins[i]) for k,i in ids.items())
             and AT.same(doc['files'],files) and doc['charged_micro']==charge['charged_micro']
             and all(doc[k]==settled[k] for k in ('reservation_event_sha256','terminal_event_sha256')),
             'actor return disagrees with settlement or raw units')
        expected = DR.pack_document(m,c,rec,[ji,batch],[])
        if pack in existing:
            registered = read(pack)
            need(AT.same(registered,expected),'incomplete or changed component pack')
    return attempt,head,roster,registered


def _distinct(packs):
    """Reject byte or decoded identity aliases even across actor boundaries."""
    raw,content,decoded = set(),set(),set()
    for pack in packs:
        for item in pack['items']:
            pin,measure = item['raw'],item['measurement']
            need(pin['id'] not in raw and pin['sha256']==measure['sha256'] and pin['sha256'] not in content
                 and measure['decoded_pixel_sha256'] not in decoded,'component candidate reused across roles')
            raw.add(pin['id'])
            content.add(pin['sha256'])
            decoded.add(measure['decoded_pixel_sha256'])


def checked(m,project,home,scope,stages,grant,*,packet=False):
    """Append one exact group. Only a missing measurement intake may precede review."""
    from manifest import Manifest
    from studio import signer as SG, typed_layout_discovery as D
    home = Path(home).resolve()
    need(type(packet) is bool, 'explicit observation phase required')
    plan = E.checked(m,project,home,scope,stages,grant)
    graph = TR._graph(project,home)
    if plan['requests']:
        need(not _declared(graph,{}), 'component returns cannot precede the complete request evidence')
        return plan
    by,_,_,anc,_,_ = graph
    selection = _selection(graph,plan)
    existing = _declared(graph,selection)
    targets = existing.union(*(set(ids.values()) for _,ids in selection.values()))
    ancestry = targets.union(*(anc[i] for i in targets))
    D._roster(graph,ancestry,stages,grant)
    records = m.d['artifacts']
    stamp = SG.stamp(m.trust)
    pins,_,_ = D._records_for(graph,ancestry,sorted(targets),records,m.d['source'])
    rec = {i:(m.file(i),records[i]) for i in pins}
    jobs = {w:TA.RI.metadata(m,records[ids['job_set']]) for w,(_,ids) in selection.items()}
    result = _project(project,home,scope,plan,graph,selection,jobs,pins,1)
    roles = result['actor_stages']
    present = {w:{i for stem in STEMS.values() for i in roles.get(stem+'@'+w,()) if i in existing}
               for w in selection}
    need(existing==set().union(*present.values()),'hidden actor return')
    def receipt(i):
        path,a = rec[i]
        need(path==path.resolve() and path.is_file() and path.stat().st_nlink==1
             and Path(a['path']).parts[2].startswith(D.LN.key_of(by[i],a)+'-')
             and D.LN.proven(m,i,by[i]),'stale or unproven component receipt')
    def replay():
        need(stamp==SG.stamp(m.trust) and Manifest(m.path,m.project,trust=m.trust).d==m.d
             and m.source_ok(),'changed source, trust or manifest')
        for i in existing:
            st = by[i]
            if TR.RUN.media_stage(st):
                mode = TR.RUN.coordinator_mode(st)
                need(D.MA.require(m,project,mode,st['makes'])==grant,'different private return grant')
                with D.MA.stage_scope(m,project,mode,st['makes']):
                    D.MA.active(mode)
                    receipt(i)
            else:
                receipt(i)
        for who,(_,ids) in selection.items():
            TR._approved(m,[*ids.values(),*sorted(present[who])],packet,pack_id=pack_id(who,ids['job_set']))
        TD.require_source_cast(m,project)

    replay()
    attempts,heads,used,packs = set(),set(),set(),{}
    original = TA.RI.metadata(m,records[TR.PACK])
    used.update(x['raw']['sha256'] for x in original['items'])
    for who,(rid,ids) in selection.items():
        attempt,head,roster,pack = _actor_receipts(m,project,graph,who,rid,ids,pins,rec,jobs[who],present[who])
        hashes = {r['sha256'] for r in roster.values()}
        need(attempt not in attempts and len(hashes)==len(roster) and hashes.isdisjoint(used),
             'reused attempt or returned component bytes')
        attempts.add(attempt)
        heads.add(head)
        used.update(hashes)
        if pack is not None:
            packs[who] = pack
    need(len(heads)==1 and (not packs or set(packs)==set(jobs))
         and (result['requests'] or packs), 'incomplete cast returns or mixed journal snapshots')
    _distinct([original,*packs.values()])
    replay()
    TD.PRQ.I._journal(m,CB._one(heads))
    return dict(result,component_packs=packs)
