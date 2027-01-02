"""Read-only private successor replay inside the original disclosure checker.

The caller verifies both seals before entering this module. Nothing here
executes a stage, journals permission or supplies a production witness.
"""
from pathlib import Path

from studio import media_authority as MA, typed_reader_expansion as E
from studio import typed_return_requests as TR

SI,PC,SG,R,need = E.SI,E.PC,E.SG,E.R,E.need
RUN = SI.RUN


def _fence(project,raw,authority):
    need(type(authority) is tuple and len(authority)==2,'Pinned private authorization required.')
    doc,tools = authority
    args = project,raw,doc,tools,RUN.coordinator_mode,RUN.MEDIA_MODES
    grant = MA.ordinary_scene_graph_before_read(*args)
    need(grant is not None,'Missing signed ordinary design return.')
    MA.narrator_graph_before_read(*args)
    MA.chapter_scene_graph_before_read(*args)
    # D._later_records verifies all registered receipts. No private stage
    # may fall outside this grant, including a prior already published one.
    media = [s['id'] for s in project['stages'] if 'run' in s and RUN.media_stage(s)]
    need(grant['stages']==MA.roster(project,media,RUN.coordinator_mode,RUN.MEDIA_MODES),
         'Incomplete private stage coverage.')
    return grant


def _grant(m,project,raw,authority,grant):
    # MA.verify persists accepted events. Preflight uses the same payload
    # and replay check on a copy. Only the real runner may commit the event.
    doc,tools = authority
    want = MA.payload(m,project,raw,[s['id'] for s in grant['stages']],tools,
                      grant['issued_at'],grant['expires_at'],RUN.coordinator_mode,RUN.MEDIA_MODES)
    need(want==grant and m.trust==SG.PINNED.resolve()
         and SG.counts(MA.facts(want,doc),doc['sig'],m.trust,'owner',dict(m.ledger()))=='',
         'Private grant does not match the current source or replay ledger.')


def _inventory(base,current):
    E._metadata(current)
    paths,meta,hashes,physical = base
    need(current[1]==meta and all(current[0].get(i)==paths[i] and current[2].get(i)==hashes[i]
         and current[3].get(i)==physical[i] for i in paths),
         'Private successor replaced a setup input or physical identity.')


def _order(tail,groups,pending):
    # TR._next validates the exact members and shapes. Preserve the order
    # too, with no unrelated worker interleaved in an incomplete return.
    expected = []
    for role,rows in groups.items():
        if role==pending:break
        expected.extend(row['id'] for row in rows)
    actual = [s['id'] for s in tail]
    need(expected and len(actual)==len(set(actual)) and actual[:len(expected)]==expected and
         (pending is None or len(actual)==len(expected)),
         'Different or interleaved original design return order.')


def _returns(m,project,home,tail):
    graph = TR._graph(project,home)
    ids,owners,_ = TR._selection(project,graph)
    TR._start_guard(graph,ids,owners)
    i = TR.TD.JOB
    st = graph[0][i]
    a = m.d['artifacts'].get(i)
    need(a and a['kind']==TR.DD.JOB_KIND and a['draft'] is False,
         'Current shared design job evidence required.')
    path = m.file(i)
    need(path.is_relative_to(m.root/'.store'/i) and path.suffix=='.json'
         and R._local(path)[1]==a['sha256'] and R.LN.proven(m,i,st),
         'Different shared design job or publication.')
    jobs = TR.TD.PRQ.G.parse(path.read_bytes(),a['sha256'],'original design jobs')
    groups = TR._groups(project,jobs,ids,owners)
    pending,_ = TR._next(graph,groups)
    _order(tail,groups,pending)


def rebuild(reviewed,home,record,target,*,project,ref,authority,entry_spec,entry_sha256,report_sha256):
    """Replay the exact original setup and privately signed append-only tail."""
    from studio import typed_story_advance as T
    raw = T.APP.FACTORY.canon(project)
    grant = _fence(project,raw,authority)
    base,start,original,holds = E.rebuild(reviewed,home,record,target,entry_spec=entry_spec,
                     entry_sha256=entry_sha256,report_sha256=report_sha256)
    need(T._append_only(base,project),'Private extension of the exact setup required.')
    tail = project['stages'][len(base['stages']):]
    if not all(RUN.coordinator_mode(s) for s in tail):
        from studio import typed_native_tail as native
        # E.rebuild verified this exact completed report and its original
        # department work orders. Reopen only the same pinned metadata.
        report = home/(T._destination(entry_spec,entry_sha256,base['name'])+'-reviewed-entry-report.json')
        row = PC.strict(T.L.pinned(report,report_sha256,home)[1])
        orders = PC.strict(T.APP.ref(row['outputs']['department-orders.json'],home))
        native.replay(project,home,len(base['stages']),orders)
    saved = T.CA.store_next(start['path'],project,start['sha256'],existing_only=True)
    need(PC.canon(saved)==PC.canon(ref),'Select the exact saved private continuation.')
    path = Path(saved['path'])
    stamp = R._local(path)
    need(stamp[1]==PC.sha(raw)==saved['sha256'],'Changed private graph bytes.')
    loaded,folder,output = RUN.load(path,target,saved['sha256'])
    need(PC.canon(loaded)==PC.canon(project) and (folder,output)==(home,target),
         'Different private project or output identity.')
    live = T._data_manifest(project,home,target)
    _grant(live,project,raw,authority,grant)
    intake = SI.collect(project,home,current=live,typed=True)
    _inventory(original,intake)
    _returns(live,project,home,tail)
    need(R._local(path)==stamp and _fence(project,raw,authority)==grant and live.source_ok(),
         'Private graph, source or authorization changed.')
    return project,saved,intake,holds
