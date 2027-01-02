"""Private signed responses for the exact original one-scene world and wind.

This stage checks the existing native source proof before publication. Only
the ordinary WSP adoption worker and its gate can admit the registered packet.
"""
from pathlib import Path

from studio import typed_continuity_intake as C
from world import source_proof as SP

CEL,CW,MA,PC,W,need = C.CEL,C.CW,C.MA,C.PC,C.W,C.need
MODE = KIND = GATE = 'typed-directive-review-intake'
RULES = MODE+'-1'
WORKER = 'studio/typed_directive_intake.py'
DEPARTMENT = 'world'
KINDS = ('story-source','story-reading','plan-2','stage','motion','data')
WORLD = 'world-directive-source'
WIND = 'wind-authoring-source'
TARGETS = {WORLD:('world-directive-support','world-directive-review-packet','world-directives-1'),
           WIND:('wind-transition-support','wind-transition-review-packet','wind-authoring-1')}


def identity(scope_sha256,packet_sha256):
    need(PC.hash_ok(scope_sha256) and PC.hash_ok(packet_sha256),'missing exact source response digests')
    return 'tdi-'+PC.digest([MODE,scope_sha256,packet_sha256])[:40]


def declaration(sid,scope_sha256,packet_sha256):
    need(sid==identity(scope_sha256,packet_sha256),'wrong source response identity')
    return dict(id=sid,kind=KIND,path=scope_sha256+'-'+packet_sha256+'.json')


def validate_declaration(o):
    match = C._PATTERN.fullmatch(o['path'])
    need(match and o==declaration(o['id'],*match.groups()),'wrong signed source response path or scope')
    return match.groups()


def roles(kinds):
    kinds = tuple(kinds)
    return kinds[:6]==KINDS and all(k=='data' for k in kinds[6:])


def dependencies(needs,inputs):
    """Validate the fixed source groups. Resolve all actual owners in _needs."""
    if (not isinstance(needs,(list,tuple)) or not isinstance(inputs,(list,tuple))
            or len(needs)<6 or len(needs)!=len(inputs)
            or not all(type(i) is str and i for i in [*needs,*inputs])
            or len(set(needs))!=len(needs) or len(set(inputs))!=len(inputs)):
        return False
    key = needs[5].removeprefix('src-')
    return (key in TARGETS and needs[5]=='src-'+key
            and tuple(needs[:2])==('source-normalization','reading-normalization')
            and tuple(inputs[:2])==KINDS[:2]
            and list(needs[6:])==['src-'+TARGETS[key][0]+'-%04d'%(j+1) for j in range(len(needs)-6)])


def _needs(graph,inputs):
    from studio import typed_wind_requests as TW
    by,out,_,_,selected,guards = graph
    owners = [(sid,o) for sid,rows in out.items() for o in rows if o['id'] in inputs]
    lookup = {o['id']:(sid,o) for sid,o in owners}
    need(len(owners)==len(inputs) and set(lookup)==set(inputs),'ambiguous or missing directive input')
    deps = [lookup[i][0] for i in inputs]
    need(dependencies(deps,inputs) and roles(lookup[i][1]['kind'] for i in inputs)
         and all(len(out[s])==1 and not by[s].get('diagnostic') for s in deps)
         and all(not out[s][0].get('source') for s in deps[:5]),
         'exact normalized source, reading, plan, stage, motion and original document group required')
    key = deps[5][4:]
    support,review,_ = TARGETS[key]
    roots = TW.roots(graph,None)
    need(roots.get(key)==deps[5:6] and roots.get(support,[])==deps[6:] and review not in roots
         and not any(str(a.get('is','')).startswith('exact caller-pinned '+review)
                     for st in by.values() for a in st.get('assets',{}).values())
         and all(not selected[s] and not guards[s] for s in deps[5:]),
         'missing, repeated or competing directive review source')
    need(inputs[0] in selected[deps[1]] and inputs[2] in selected[deps[3]]
         and inputs[3] in selected[deps[4]],'disconnected local directive inputs')
    return deps


def proposal(scope_sha256,packet_sha256,inputs,graph):
    sid = identity(scope_sha256,packet_sha256)
    return dict(id=sid,mode=MODE,inputs=list(inputs),needs=_needs(graph,inputs),
                params=dict(output_id=sid,scope_sha256=scope_sha256,packet_sha256=packet_sha256))


def replay(graph,inputs):
    """A different original target has its own disjoint response, never a fallback."""
    by,out,_,_,selected,guards = graph
    matches = [s for s,st in by.items() if s.startswith('tdi-') or WORKER in st.get('run',[])
               or MODE in st.get('run',[]) or any(o['kind']==KIND or o['id'].startswith('tdi-') for o in out[s])]
    if not matches:
        return None
    target = _needs(graph,inputs)[5]
    seen = {}
    for sid in matches:
        st = by[sid]
        o, = st['makes']
        ids = st['inputs']
        q = proposal(*validate_declaration(o),ids,graph)
        key = q['needs'][5]
        expected = dict(id=sid,department=DEPARTMENT,run=['{py}',WORKER,MODE],retries=0,
                        makes=[o],inputs=ids,needs=q['needs'],guard_inputs=[])
        need(q['id']==sid and PC.canon(st)==PC.canon(expected) and out[sid]==[dict(o,fps=None)]
             and key not in seen and ids[:5]==list(inputs[:5])
             and list(selected[sid])==ids and not guards[sid]
             and all(selected[sid][i]==(s,out[s][0]) for i,s in zip(ids,q['needs'],strict=True)),
             'duplicate or substituted directive intake or scene')
        seen[key] = q
    current = seen.get(target)
    need(not current or current['inputs']==list(inputs),'different directive evidence parents')
    return current


def _context(m,project,inputs):
    from studio import typed_plan_bindings as TP, typed_design_requests as TD
    C._folder(m)
    need(m.source_ok(),'current original grant required')
    SP.require_local_scope(m,project,inputs)
    home = TD._home({s['id']:s for s in project['stages']})
    graph = PC.project_structure(project,TP.RUN.PL.POLICY,PC.ROOT,home)
    deps = _needs(graph,inputs)
    TP.TS._current(m,project,graph,list(inputs))
    _,_,assembly = TP._original(project,home,graph)
    row, = TP._rows(graph,assembly,project)
    need(list(inputs[2:5])==[row[k] for k in ('plan','stage','motion')]
         and row['native_range'][0]==0 and all(not CEL.selected(m.d['artifacts'][i])
         and not CEL.guarded(m.d['artifacts'][i]) for i in inputs[5:]),
         'wrong one-scene producer or derived source substitution')
    return graph,deps[5][4:]


def _subject(m,rec,inputs,key):
    SP.exact_wsp_guards(m,rec,inputs,[])
    pins = [CEL.pin(rec[i][1]) for i in inputs]
    need(roles(p['kind'] for p in pins)
         and SP.CEL.read(rec[inputs[5]][0]).get('format')==TARGETS[key][2],
         'foreign world or wind source format')
    source = m.d['source']
    need(m.source_ok() and source['event'] and source['scope']==m.source_scope(),
         'changed original directive grant')
    return dict(mode=MODE,target=key,source_event=source['event'],source_scope_sha256=PC.digest(source['scope']),
                project_identity=source['scope']['identity'],inputs=pins)


def pending(m,project,inputs):
    from studio import typed_preview_acceptance as A
    MA.active(A.MODE)
    _,target = A.D._target(project)
    grant = MA.require(m,project,A.MODE,target)
    graph,key = _context(m,project,inputs)
    need(replay(graph,inputs) is None,'directive intake already declared')
    live,c,rec = CW.selected_tree(m,PC.ROOT,project,inputs,[])
    scope = PC.digest(_subject(live,rec,inputs,key))
    p = C._match(live,scope)
    fresh = CW.snapshot_same(live,c,rec,inputs,[])
    MA.active(A.MODE)
    need(fresh.d==live.d==m.d and MA.require(fresh,project,A.MODE,target)==grant,
         'changed source or grant during directive discovery')
    return scope,proposal(scope,C._PATTERN.fullmatch(p.name).group(2),inputs,graph) if p else None


def _private(m,project,o):
    MA.active(MODE)
    MA.require(m,project,MODE,o)
    scope,digest = validate_declaration(o)
    p = C._match(m,scope)
    need(p and p.name==o['path'],'missing private directive packet')
    actual,raw = W.regular(p,'private directive review',capture=True)
    need(actual==digest,'changed signed directive packet')
    return raw


def _decode(body,o,raw):
    need(validate_declaration(o)==(PC.digest(body),W.sha(raw)),'changed directive subject or packet')
    d = W.exact_json(raw,'native world source proof')
    story,reading,plan,stage,motion,target = body['inputs'][:6]
    want = dict(format=SP.NATIVE_FORMAT,context=dict(story=story,plan=plan,stage=stage,motion=motion),
                reading=reading,raw=target,project_identity=body['project_identity'])
    need(type(d) is dict and PC.canon({k:d.get(k) for k in want})==PC.canon(want),
         'foreign directive target, reading, clock or source context')
    approval = d.get('approval')
    need(type(approval) is dict,'independent signed native source approval required')
    need(approval.get('evidence')==SP.approval_evidence(d,PC.digest(body)),
         'private review evidence does not bind the current directive subject')
    need(approval.get('sig'),'independent signed native source approval required')
    return d


def _checked(live,c,rec,inputs,o,body,raw):
    d = _decode(body,o,raw)
    # This exact candidate has no signed packet parent yet. Replay the native
    # claim, field coverage, role and signature checks on a private event copy.
    a = dict(id=o['id'],kind=KIND,draft=False,parents=[{'id':i} for i in inputs])
    proof = SP._inspect_fields(c,live,rec,a,d,None,private_scope_sha256=PC.digest(body))
    need(not proof['missing'],'independent directive review incomplete')
    return d


def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'signed private directive intake required')
    MA.active(MODE)
    grant = MA.require(m,project,MODE,declared)
    need(Path(root).resolve()==PC.ROOT and guards and all(m.d['artifacts'][g]['kind']=='code' for g in guards),
         'exact directive implementation guards required')
    p = CW.attempt_folder(m,output)
    graph,key = _context(m,project,selected)
    q = replay(graph,selected)
    need(q and graph[0][q['id']]['makes']==[declared],'wrong directive intake')
    live,c,rec = CW.selected_tree(m,root,project,selected,guards)
    CEL.approved(c,live,[*selected,*guards])
    body = _subject(live,rec,selected,key)
    scope,digest = validate_declaration(declared)
    need(scope==PC.digest(body),'stale directive grant or source')
    raw = _private(live,project,declared)
    _checked(live,c,rec,selected,declared,body,raw)

    def fresh():
        current = CW.snapshot_same(live,c,rec,selected,guards)
        need(current.d==live.d==m.d and MA.require(current,project,MODE,declared)==grant
             and _private(current,project,declared)==raw,'changed directive evidence or grant')
    fresh()
    CW.attempt_folder(live,p)
    W.atomic_output(p,{declared['path']:raw})
    f = p/declared['path']
    try:
        fresh()
        need(W.regular(f,'staged directive review')[0]==digest,'changed staged directive packet')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.regular(f,'staged directive review')[0]==digest:
            f.unlink()
        raise
    return dict(mode=MODE,output=dict(declared,sha256=digest),provider_authorized=False,production_release=False)


def _registered(m,project,inputs,sid,*,witness):
    from studio import lineage as LN
    st, = [s for s in project['stages'] if s['id']==sid]
    o, = st['makes']
    with MA.stage_scope(m,project,MODE,o):
        MA.active(MODE)
        graph,key = _context(m,project,inputs)
        q = replay(graph,inputs)
        need(q and q['id']==sid==o['id'],'wrong registered source review')
        a = m.d['artifacts'][sid]
        guards = CEL.guarded(a)
        parts = Path(a['path']).parts
        need(a['kind']==KIND and a['draft'] is False and CEL.selected(a)==list(inputs)
             and guards and all(m.d['artifacts'][g]['kind']=='code' for g in guards)
             and parts[:2]==('.store',sid) and '..' not in parts and parts[3:]==(o['path'],)
             and LN.proven(m,sid,st),'unproven or stale directive review')
        live,c,rec = CW.selected_tree(m,PC.ROOT,project,inputs,guards)
        CEL.approved(c,live,[*inputs,*guards])
        body = _subject(live,rec,inputs,key)
        path,item = CEL.exact(live,c,sid)[sid]
        digest,raw = W.regular(path,'registered directive review',capture=True)
        need(item==a and digest==a['sha256'],'directive packet differs from registered bytes')
        doc = _checked(live,c,rec,inputs,o,body,raw)
        fresh = CW.snapshot_same(live,c,rec,inputs,guards)
        need(fresh.d==live.d==m.d and LN.proven(fresh,sid,st)
             and W.regular(path,'registered directive review')[0]==digest,
             'directive evidence changed during replay')
        if witness:
            CEL.approved(c,fresh,[sid])
        MA.active(MODE)
        return doc,PC.digest(body)


def verify_derived(m,project,inputs,sid):
    _registered(m,project,inputs,sid,witness=True)
    return sid


def require_packet(m,c,rec,a,sid,d):
    """Adoption still needs a separate registered packet on the exact direct edge."""
    ids = CEL.noncode(a,rec)
    need(len(ids)>=7 and ids[6]==sid and rec[sid][1]==m.d['artifacts'][sid]
         and Path(rec[sid][0])==m.file(sid).resolve(),'substituted directive review')
    doc,scope = _registered(m,c.project,ids[:6]+ids[7:],sid,witness=True)
    need(PC.canon(doc)==PC.canon(d),'adoption differs from the signed private review')
    return scope


def gate(c):
    def result(v,msg):
        r = C.CA.CR.row(c,'TDI-01',v,msg,'measured' if v=='PASS' else 'declared')
        r['expected'] = 'exact world or wind field claims and signature only, no physical or visual approval'
        r['evidence'].update(checker=WORKER,checker_version=RULES)
        return [r]
    try:
        MA.active(MODE)
        need(Path(c.file).resolve()==c.m.file(c.id).resolve(),'wrong directive review path')
        inputs = CEL.selected(c.m.d['artifacts'][c.id])
        _registered(c.m,c.project,inputs,c.id,witness=False)
        return result('PASS','Current original source, native field coverage and signed review verified.')
    except (SP.Hold,CEL.Hold,MA.Refused):
        return result('NEEDS REVIEW','Current independent signed native source review required.')
    except (Exception,SystemExit):
        return result('FAIL','Invalid source review, scene scope or receipt.')


REGISTRY = [dict(id='TDI-01',gate=GATE,family='world-source',department=DEPARTMENT,
    purpose='verify a private signed response for the original one-scene directives or wind',
    applies_to=['studio'],inputs=list(KINDS),unit='item',severity='blocking',checker=WORKER+':gate',
    tolerance='exact registered pins, native field claims, independent role and current grant',
    tolerance_source='native world source proof and original typed source permission',
    controls=[],no_control_reason='no enrolled signer or live private source evidence in metadata tests',
    faults=['typed_directive_intake:test_stale_subject','typed_directive_intake:test_replay'])]
