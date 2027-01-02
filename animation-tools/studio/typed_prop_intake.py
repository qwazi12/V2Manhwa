"""Private prop review for a single original scene proven to have no props.

The native analyzer, independent author, physical reviewer and downstream
production gate all remain mandatory even for an empty roster.
"""
from pathlib import Path

from studio import typed_continuity_intake as C
from world import prop_production as PP

CEL,CW,MA,PC,W,need = C.CEL,C.CW,C.MA,C.PC,C.W,C.need
MODE = KIND = GATE = 'typed-prop-review-intake'
RULES = MODE+'-1'
PREFIX = 'tpri-'
WORKER = 'studio/typed_prop_intake.py'
DEPARTMENT = 'world'
KINDS = tuple(PP.ROLES.values())
REVIEW = 'prop-production-review'


def identity(scope_sha256,packet_sha256):
    need(PC.hash_ok(scope_sha256) and PC.hash_ok(packet_sha256),'exact prop scope and packet digests required')
    return PREFIX+PC.digest([MODE,scope_sha256,packet_sha256])[:40]


def declaration(sid,scope_sha256,packet_sha256):
    need(sid==identity(scope_sha256,packet_sha256),'wrong prop review identity')
    return dict(id=sid,kind=KIND,path=scope_sha256+'-'+packet_sha256+'.json')


def validate_declaration(o):
    match = C._PATTERN.fullmatch(o['path'])
    need(match and o==declaration(o['id'],*match.groups()),'wrong prop packet path or scope')
    return match.groups()


def identity_from_file(entry):
    match = C._PATTERN.fullmatch(Path(entry['path']).name)
    need(match and entry['sha256']==match.group(2),'changed private prop response')
    return identity(*match.groups())


def roles(kinds):
    return tuple(kinds)==KINDS


def dependencies(needs,inputs):
    return (isinstance(needs,(list,tuple)) and isinstance(inputs,(list,tuple))
            and all(type(i) is str and i for i in [*needs,*inputs])
            and len(needs)==len(set(needs))==len(inputs)==len(set(inputs))==len(KINDS))


def stages(graph):
    return {s for s,st in graph[0].items() if s.startswith(PREFIX) or WORKER in st.get('run',[])
            or MODE in st.get('run',[]) or any(o['id'].startswith(PREFIX) or o['kind']==KIND for o in graph[1][s])}


def _needs(graph,ids):
    by,out,_,_,selected,_ = graph
    owners = [(s,o) for s,items in out.items() for o in items if o['id'] in ids]
    lookup = {o['id']:(s,o) for s,o in owners}
    need(len(owners)==len(ids) and set(lookup)==set(ids),'ambiguous or missing prop input')
    deps = [lookup[i][0] for i in ids]
    need(dependencies(deps,ids) and roles(lookup[i][1]['kind'] for i in ids)
         and all(len(out[s])==1 and not by[s].get('diagnostic') and not out[s][0].get('source') for s in deps),
         'exact eleven current native prop producer roles required')
    root = 'src-'+REVIEW
    need(not any(s==root or s.startswith(root+'-') for s in by)
         and not any(str(a.get('is','')).startswith('exact caller-pinned '+REVIEW)
                     for st in by.values() for a in st.get('assets',{}).values()),
         'competing original prop review')
    p,s,m,c,ap,at,v,ar,spec,air,wd = ids
    expected = [[],[p],[p,s],[p,s,m],[p,s,m,wd],[p,s,m,ap,v],[m,c],
                [p,s,m,wd],[p,s,m,wd,ar],[m,s,spec,ar],[p,s,m]]
    for sid,want in zip(deps,expected,strict=True):
        local = [i for i,(_,o) in selected[sid].items() if o['kind'] in KINDS]
        need(local==want,'different scene, order or selected prop ancestry')
    return deps


def inputs(graph,row):
    """Extract only the world chain selected by this projected scene."""
    out,selected = graph[1],graph[4]
    ids = [row[k] for k in ('plan','stage','motion','camera')]
    for kind in KINDS[4:]:
        i, = [o['id'] for sid,items in out.items() for o in items
              if o['kind']==kind and row['motion'] in selected[sid]]
        ids.append(i)
    _needs(graph,ids)
    return ids


def proposal(scope_sha256,packet_sha256,inputs,graph):
    sid = identity(scope_sha256,packet_sha256)
    return dict(id=sid,mode=MODE,needs=_needs(graph,inputs),inputs=list(inputs),
                params=dict(output_id=sid,scope_sha256=scope_sha256,packet_sha256=packet_sha256))


def replay(graph,inputs):
    by,out,_,_,selected,guards = graph
    found = stages(graph)
    if not found:
        return None
    need(len(found)==1,'duplicate prop review intake')
    sid, = found
    st = by[sid]
    o, = st['makes']
    q = proposal(*validate_declaration(o),inputs,graph)
    expected = dict(id=sid,department=DEPARTMENT,run=['{py}',WORKER,MODE],retries=0,
                    makes=[o],inputs=q['inputs'],needs=q['needs'],guard_inputs=[])
    need(q['id']==sid and PC.canon(st)==PC.canon(expected) and out[sid]==[dict(o,fps=None)]
         and list(selected[sid])==list(inputs) and not guards[sid]
         and all(selected[sid][i]==(s,out[s][0]) for i,s in zip(inputs,q['needs'],strict=True)),
         'wrong prop review producer or selection')
    return q


def _context(m,project,ids):
    from studio import typed_plan_bindings as TP, typed_design_requests as TD
    C._folder(m)
    need(m.source_ok(),'current signed original grant required')
    PP.SP.require_local_scope(m,project,ids)
    home = TD._home({s['id']:s for s in project['stages']})
    graph = PC.project_structure(project,TP.RUN.PL.POLICY,PC.ROOT,home)
    _needs(graph,ids)
    TP.TS._current(m,project,graph,list(ids))
    _,_,assembly = TP._original(project,home,graph)
    scene, = assembly['scenes']
    row, = TP._rows(graph,assembly,project)
    need(scene['plan']['props']==[] and row['native_range'][0]==0
         and inputs(graph,row)==list(ids),'one original empty prop scene required')
    return graph,row['native_range']


def empty_clock(plan,stage,frames):
    need(plan['props']==[] and plan['opening']['things']=={} and stage['things']==[]
         and type(stage['samples_n']) is int and type(frames) is list
         and all(type(i) is int for i in frames) and frames==[0,stage['samples_n']-1] and frames[1]>0,
         'empty source and native prop rosters on the same clock required')


def _subject(m,rec,ids,frames):
    plan,stage = [PP.CEL.read(rec[i][0]) for i in ids[:2]]
    empty_clock(plan,stage,frames)
    source = m.d['source']
    need(m.source_ok() and source['event'] and source['scope']==m.source_scope(),'changed original grant')
    return dict(mode=MODE,source_event=source['event'],source_scope_sha256=PC.digest(source['scope']),
                project_identity=source['scope']['identity'],frames=frames,
                roles={k:CEL.pin(rec[i][1]) for k,i in zip(PP.ROLES,ids,strict=True)})


def pending(m,project,inputs):
    """Select a filename only. The future owner grant must name the full intake."""
    from studio import typed_preview_acceptance as A
    MA.active(A.MODE)
    _,target = A.D._target(project)
    grant = MA.require(m,project,A.MODE,target)
    graph,frames = _context(m,project,inputs)
    need(replay(graph,inputs) is None,'prop review already declared')
    live,c,rec = CW.selected_tree(m,PC.ROOT,project,inputs,[])
    scope = PC.digest(_subject(live,rec,inputs,frames))
    p = C._match(live,scope)
    fresh = CW.snapshot_same(live,c,rec,inputs,[])
    MA.active(A.MODE)
    need(fresh.d==live.d==m.d and MA.require(fresh,project,A.MODE,target)==grant,
         'changed prop scope during review discovery')
    return scope,proposal(scope,C._PATTERN.fullmatch(p.name).group(2),inputs,graph) if p else None


def envelope(d):
    """A structural check for the metadata worker. Signatures are checked live."""
    need(type(d) is dict and set(d)==PP.PRIVATE_FIELDS
         and type(d['source_event']) is str and d['source_event'] and PC.hash_ok(d['source_scope_sha256'])
         and d['format']==PP.FORMAT and type(d['roles']) is dict and set(d['roles'])==set(PP.ROLES)
         and d['measurements']=={} and d['art']=={},'exact empty prop response required')
    need(all(type(d[k]) is dict and d[k].get('sig') for k in ('author_statement','approval')),
         'independent signed prop author and reviewer required')
    for key,facts in (('author_statement',PP.author_facts),('approval',PP.facts)):
        need(d[key].get('evidence')==facts(d,d['project_identity']['project'],d['roles']['motion'])['evidence'],
             'stale prop '+key+' evidence digest')


def _decode(body,o,raw):
    need(validate_declaration(o)==(PC.digest(body),W.sha(raw)),'changed prop subject or packet')
    d = W.exact_json(raw,'private prop review')
    envelope(d)
    keys = ('project_identity','source_event','source_scope_sha256','roles')
    need(PC.canon([d[k] for k in keys])==PC.canon([body[k] for k in keys]),
         'foreign prop grant, identity or native role pin')
    return d


def _checked(live,c,rec,ids,guards,o,body,raw):
    d = _decode(body,o,raw)
    a = dict(id=o['id'],kind=KIND,draft=False,frames=body['frames'],
             parents=[{'id':i} for i in ids],guard_parents=[{'id':g} for g in guards])
    need(PP._review(c,live,rec,a,d)=={},'prop production evidence still required')
    return d


def _private(m,project,o):
    MA.active(MODE)
    MA.require(m,project,MODE,o)
    scope,digest = validate_declaration(o)
    p = C._match(m,scope)
    need(p and p.name==o['path'],'missing exact private prop response')
    actual,raw = W.regular(p,'private prop response',capture=True)
    need(actual==digest,'changed private prop response')
    return raw


def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'signed private prop intake required')
    MA.active(MODE)
    grant = MA.require(m,project,MODE,declared)
    need(Path(root).resolve()==PC.ROOT and guards and all(m.d['artifacts'][g]['kind']=='code' for g in guards),
         'exact prop implementation guards required')
    p = CW.attempt_folder(m,output)
    graph,frames = _context(m,project,selected)
    q = replay(graph,selected)
    need(q and graph[0][q['id']]['makes']==[declared],'wrong prop intake')
    live,c,rec = CW.selected_tree(m,root,project,selected,guards)
    CEL.approved(c,live,[*selected,*guards])
    body = _subject(live,rec,selected,frames)
    scope,digest = validate_declaration(declared)
    need(scope==PC.digest(body),'stale prop review subject')
    raw = _private(live,project,declared)
    _checked(live,c,rec,selected,guards,declared,body,raw)

    def fresh():
        current = CW.snapshot_same(live,c,rec,selected,guards)
        need(current.d==live.d==m.d and MA.require(current,project,MODE,declared)==grant
             and _private(current,project,declared)==raw,'changed prop review inputs or grant')
    fresh()
    CW.attempt_folder(live,p)
    W.atomic_output(p,{declared['path']:raw})
    f = p/declared['path']
    try:
        fresh()
        need(W.regular(f,'staged prop response')[0]==digest,'changed staged prop packet')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.regular(f,'staged prop response')[0]==digest:
            f.unlink()
        raise
    return dict(mode=MODE,output=dict(declared,sha256=digest),provider_authorized=False,production_release=False)


def _registered(m,project,ids,sid,*,witness):
    from studio import lineage as LN
    st, = [s for s in project['stages'] if s['id']==sid]
    o, = st['makes']
    with MA.stage_scope(m,project,MODE,o):
        MA.active(MODE)
        graph,frames = _context(m,project,ids)
        q = replay(graph,ids)
        need(q and q['id']==sid==o['id'],'wrong registered prop intake')
        a = m.d['artifacts'][sid]
        guards = CEL.guarded(a)
        parts = Path(a['path']).parts
        need(a['kind']==KIND and a['draft'] is False and CEL.selected(a)==list(ids)
             and guards and all(m.d['artifacts'][g]['kind']=='code' for g in guards)
             and parts[:2]==('.store',sid) and '..' not in parts and parts[3:]==(o['path'],)
             and LN.proven(m,sid,st),'unproven or stale prop review')
        live,c,rec = CW.selected_tree(m,PC.ROOT,project,ids,guards)
        CEL.approved(c,live,[*ids,*guards])
        body = _subject(live,rec,ids,frames)
        path,item = CEL.exact(live,c,sid)[sid]
        digest,raw = W.regular(path,'registered prop review',capture=True)
        need(item==a and digest==a['sha256'],'prop packet differs from registered bytes')
        doc = _checked(live,c,rec,ids,guards,o,body,raw)
        fresh = CW.snapshot_same(live,c,rec,ids,guards)
        need(fresh.d==live.d==m.d and LN.proven(fresh,sid,st)
             and W.regular(path,'registered prop review')[0]==digest,
             'prop evidence changed during replay')
        if witness:
            CEL.approved(c,fresh,[sid])
        MA.active(MODE)
        return doc


def verify_derived(m,project,inputs,sid):
    _registered(m,project,inputs,sid,witness=True)
    return sid


def require_packet(m,c,rec,a,sid,d):
    ids = CEL.noncode(a,rec)
    need(len(ids)==len(KINDS)+1 and ids[-1]==sid and rec[sid][1]==m.d['artifacts'][sid]
         and Path(rec[sid][0])==m.file(sid).resolve()
         and all(rec[g][1]['kind']=='code' for g in CEL.guarded(a)),
         'foreign prop review, substitution or extra calibration role')
    doc = _registered(m,c.project,ids[:-1],sid,witness=True)
    need(PC.canon(doc)==PC.canon(d),'prop proof differs from registered signed review')


def gate(c):
    def result(v,msg):
        r = C.CA.CR.row(c,'TPI-01',v,msg,'measured' if v=='PASS' else 'declared')
        r['expected'] = 'current exact native empty prop review only, no final visibility approval'
        r['evidence'].update(checker=WORKER,checker_version=RULES)
        return [r]
    try:
        MA.active(MODE)
        need(Path(c.file).resolve()==c.m.file(c.id).resolve(),'wrong prop review path')
        ids = CEL.selected(c.m.d['artifacts'][c.id])
        _registered(c.m,c.project,ids,c.id,witness=False)
        return result('PASS','Current empty prop evidence and both signed decisions verified.')
    except (PP.Hold,CEL.Hold,MA.Refused):
        return result('NEEDS REVIEW','Current independent signed prop evidence required.')
    except (Exception,SystemExit):
        return result('FAIL','Invalid prop response, native scope or receipt.')


REGISTRY = [dict(id='TPI-01',gate=GATE,family='world',department=DEPARTMENT,
    purpose='verify a private signed empty prop review on the original scene',
    applies_to=['studio'],inputs=list(KINDS),unit='item',severity='blocking',checker=WORKER+':gate',
    tolerance='all native role pins, empty source and native rosters, exact timing and both signatures',
    tolerance_source='current original plan and native prop production evidence',
    controls=[],no_control_reason='no enrolled signer or live private prop evidence in metadata tests',
    faults=['typed_prop_intake:test_replay','typed_prop_intake:test_empty_only'])]
