"""Private independent AIR response to the one-scene model request.

The immutable field and material references stay original sources. This stage
checks the native packet on a separate manifest snapshot. Only calibration
itself records the signed event and can authorize subsequent track checks.
"""
from pathlib import Path

from studio import typed_continuity_intake as C
from world import air_model_qualification as AQ

CEL,CW,MA,PC,W,need = C.CEL,C.CW,C.MA,C.PC,C.W,C.need
MODE = KIND = GATE = 'typed-air-review-intake'
RULES = MODE+'-1'
WORKER = 'studio/typed_air_intake.py'
DEPARTMENT = 'world'
KINDS = (AQ.REQUEST,'data','data')
FIELD = 'air-model-field-reference'
MATERIAL = 'air-model-material-reference'


def identity(scope_sha256,packet_sha256):
    need(PC.hash_ok(scope_sha256) and PC.hash_ok(packet_sha256),'exact AIR response digests required')
    return 'tai-'+PC.digest([MODE,scope_sha256,packet_sha256])[:40]


def declaration(sid,scope_sha256,packet_sha256):
    need(sid==identity(scope_sha256,packet_sha256),'wrong AIR response identity')
    return dict(id=sid,kind=KIND,path=scope_sha256+'-'+packet_sha256+'.json')


def validate_declaration(o):
    match = C._PATTERN.fullmatch(o['path'])
    need(match and o==declaration(o['id'],*match.groups()),'wrong signed AIR response path or scope')
    return match.groups()


def roles(kinds):
    kinds = tuple(kinds)
    return kinds[:3]==KINDS and all(k=='data' for k in kinds[3:])


def dependencies(needs,inputs):
    """One request, one field and every original material in source order."""
    return (isinstance(needs,(list,tuple)) and isinstance(inputs,(list,tuple))
            and len(needs)==len(inputs)>=3 and all(type(i) is str and i for i in [*needs,*inputs])
            and len(set(needs))==len(set(inputs))==len(inputs)
            and inputs[0]==needs[0] and needs[0].startswith('tw-')
            and needs[1]=='src-'+FIELD
            and list(needs[2:])==['src-'+MATERIAL+'-%04d'%(j+1) for j in range(len(needs)-2)])


def _needs(graph,inputs):
    from studio import typed_wind_requests as TW
    by,out,_,_,selected,guards = graph
    owners = [(sid,o) for sid,rows in out.items() for o in rows if o['id'] in inputs]
    lookup = {o['id']:(sid,o) for sid,o in owners}
    need(len(owners)==len(inputs) and set(lookup)==set(inputs),'missing or ambiguous AIR input')
    deps = [lookup[i][0] for i in inputs]
    need(dependencies(deps,inputs) and roles(lookup[i][1]['kind'] for i in inputs)
         and all(len(out[s])==1 and not by[s].get('diagnostic') and not guards[s] for s in deps),
         'exact independent AIR source groups required')
    req = deps[0]
    need(not out[req][0].get('source') and by[req]['run']==['{py}',AQ.WORKER,AQ.REQUEST]
         and tuple(o['kind'] for _,o in selected[req].values())==tuple(AQ.ROLES.values()),
         'untrusted or incomplete native AIR request')
    roots = TW.roots(graph,None)
    need(roots.get(FIELD)==deps[1:2] and roots.get(MATERIAL)==deps[2:] and TW.AIR not in roots
         and not any(str(a.get('is','')).startswith('exact caller-pinned '+TW.AIR)
                     for st in by.values() for a in st.get('assets',{}).values())
         and all(not selected[s] for s in deps[1:]),
         'missing, derived or competing AIR source')
    return deps


def proposal(scope_sha256,packet_sha256,inputs,graph):
    sid = identity(scope_sha256,packet_sha256)
    return dict(id=sid,mode=MODE,inputs=list(inputs),needs=_needs(graph,inputs),
                params=dict(output_id=sid,scope_sha256=scope_sha256,packet_sha256=packet_sha256))


def replay(graph,inputs):
    by,out,_,_,selected,guards = graph
    matches = [s for s,st in by.items() if s.startswith('tai-') or WORKER in st.get('run',[])
               or MODE in st.get('run',[]) or any(o['kind']==KIND or o['id'].startswith('tai-') for o in out[s])]
    if not matches:
        return None
    need(len(matches)==1,'duplicate AIR review intake')
    sid, = matches
    st = by[sid]
    o, = st['makes']
    q = proposal(*validate_declaration(o),inputs,graph)
    expected = dict(id=sid,department=DEPARTMENT,run=['{py}',WORKER,MODE],retries=0,
                    makes=[o],inputs=q['inputs'],needs=q['needs'],guard_inputs=[])
    need(q['id']==sid and PC.canon(st)==PC.canon(expected) and out[sid]==[dict(o,fps=None)]
         and list(selected[sid])==list(inputs) and not guards[sid]
         and all(selected[sid][i]==(s,out[s][0]) for i,s in zip(inputs,q['needs'],strict=True)),
         'substituted AIR intake, request or references')
    return q


def _context(m,project,inputs):
    from studio import typed_plan_bindings as TP, typed_design_requests as TD, typed_wind_requests as TW
    C._folder(m)
    need(m.source_ok(),'current original grant required')
    AQ.SP.require_local_scope(m,project,inputs)
    home = TD._home({s['id']:s for s in project['stages']})
    graph = PC.project_structure(project,TP.RUN.PL.POLICY,PC.ROOT,home)
    _needs(graph,inputs)
    TP.TS._current(m,project,graph,list(inputs))
    _,_,assembly = TP._original(project,home,graph)
    row, = TP._rows(graph,assembly,project)
    # Replay the original local stages, actor bindings, source reviews and
    # approved wind chain. No other scene or arbitrary request may stand in.
    batch,_,_ = TW._plan(graph,[row],TW.roots(graph,home))
    request, = [q for q in batch if q['mode']==AQ.REQUEST]
    need(request['id']==inputs[0] and request['inputs'][:2]==[row['motion'],row['stage']]
         and not any(CEL.selected(m.d['artifacts'][i]) or CEL.guarded(m.d['artifacts'][i])
                     for i in inputs[1:]),'foreign model or non-original AIR reference')
    return graph


def _subject(m,rec,inputs):
    pins = [CEL.pin(rec[i][1]) for i in inputs]
    source = m.d['source']
    need(m.source_ok() and type(source['event']) is str and source['event']
         and CEL.same(source['scope'],m.source_scope())
         and roles(p['kind'] for p in pins) and AQ.doc(rec,inputs[1]).get('format')==AQ.FIELD
         and all(AQ.doc(rec,i).get('format')==AQ.REFERENCE for i in inputs[2:]),
         'changed grant or foreign independent AIR references')
    return dict(mode=MODE,source_event=source['event'],source_scope_sha256=PC.digest(source['scope']),
                project_identity=source['scope']['identity'],inputs=pins)


def pending(m,project,inputs):
    from studio import typed_preview_acceptance as A
    MA.active(A.MODE)
    _,target = A.D._target(project)
    grant = MA.require(m,project,A.MODE,target)
    graph = _context(m,project,inputs)
    need(replay(graph,inputs) is None,'AIR intake already declared')
    live,c,rec = CW.selected_tree(m,PC.ROOT,project,inputs,[])
    CEL.approved(c,live,inputs)
    scope = PC.digest(_subject(live,rec,inputs))
    p = C._match(live,scope)
    fresh = CW.snapshot_same(live,c,rec,inputs,[])
    MA.active(A.MODE)
    need(fresh.d==live.d==m.d and MA.require(fresh,project,A.MODE,target)==grant,
         'changed source or grant during AIR discovery')
    return scope,proposal(scope,C._PATTERN.fullmatch(p.name).group(2),inputs,graph) if p else None


def _private(m,project,o):
    MA.active(MODE)
    MA.require(m,project,MODE,o)
    scope,digest = validate_declaration(o)
    p = C._match(m,scope)
    need(p and p.name==o['path'],'missing private AIR packet')
    actual,raw = W.regular(p,'private AIR review',capture=True)
    need(actual==digest,'changed signed AIR packet')
    return raw


def _decode(body,o,raw):
    scope = PC.digest(body)
    need(validate_declaration(o)==(scope,W.sha(raw)),'changed AIR subject or packet')
    d = W.exact_json(raw,'native AIR calibration review')
    request,*refs = body['inputs']
    want = dict(format=AQ.PACKET,project_identity=body['project_identity'],request=request,
                references=sorted(refs,key=lambda p:p['id']))
    need(type(d) is dict and set(d)==set(want)|{'signature'}
         and PC.canon({k:d[k] for k in want})==PC.canon(want),
         'foreign AIR request, independent references or project')
    need(type(d['signature']) is dict and d['signature'].get('sig'),
         'independent signed AIR calibration review required')
    need(d['signature'].get('evidence')==AQ.review_evidence(d,scope),
         'private AIR review evidence differs from current grant or ordered inputs')
    return d


def _checked(live,c,rec,inputs,guards,o,body,raw):
    packet = _decode(body,o,raw)
    req,ra,ids = AQ._current_request(live,c,rec,inputs,guards)
    need(ids==list(inputs) and ra['id']==ids[0],'wrong native AIR request selection')
    AQ._review(live,rec,req,ra,packet,{i:AQ.doc(rec,i) for i in ids[1:]},private=True)
    return packet


def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'signed private AIR intake required')
    MA.active(MODE)
    grant = MA.require(m,project,MODE,declared)
    need(Path(root).resolve()==PC.ROOT and guards and all(m.d['artifacts'][g]['kind']=='code' for g in guards),
         'exact AIR intake implementation guards required')
    p = CW.attempt_folder(m,output)
    graph = _context(m,project,selected)
    q = replay(graph,selected)
    need(q and graph[0][q['id']]['makes']==[declared],'wrong AIR intake')
    live,c,rec = CW.selected_tree(m,root,project,selected,guards)
    CEL.approved(c,live,[*selected,*guards])
    body = _subject(live,rec,selected)
    scope,digest = validate_declaration(declared)
    need(scope==PC.digest(body),'stale AIR grant or references')
    raw = _private(live,project,declared)
    _checked(live,c,rec,selected,guards,declared,body,raw)

    def fresh():
        current = CW.snapshot_same(live,c,rec,selected,guards)
        need(current.d==live.d==m.d and MA.require(current,project,MODE,declared)==grant
             and _private(current,project,declared)==raw,'changed AIR evidence or grant')
    fresh()
    CW.attempt_folder(live,p)
    W.atomic_output(p,{declared['path']:raw})
    f = p/declared['path']
    try:
        fresh()
        need(W.regular(f,'staged AIR review')[0]==digest,'changed staged AIR packet')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.regular(f,'staged AIR review')[0]==digest:
            f.unlink()
        raise
    return dict(mode=MODE,output=dict(declared,sha256=digest),provider_authorized=False,production_release=False)


def _registered(m,project,inputs,sid,*,witness):
    from studio import lineage as LN
    st, = [s for s in project['stages'] if s['id']==sid]
    o, = st['makes']
    with MA.stage_scope(m,project,MODE,o):
        MA.active(MODE)
        graph = _context(m,project,inputs)
        q = replay(graph,inputs)
        need(q and q['id']==sid==o['id'],'wrong registered AIR review')
        a = m.d['artifacts'][sid]
        guards = CEL.guarded(a)
        parts = Path(a['path']).parts
        need(a['kind']==KIND and a['draft'] is False and CEL.selected(a)==list(inputs)
             and guards and all(m.d['artifacts'][g]['kind']=='code' for g in guards)
             and parts[:2]==('.store',sid) and '..' not in parts and parts[3:]==(o['path'],)
             and LN.proven(m,sid,st),'unproven or stale AIR review')
        live,c,rec = CW.selected_tree(m,PC.ROOT,project,inputs,guards)
        CEL.approved(c,live,[*inputs,*guards])
        body = _subject(live,rec,inputs)
        path,item = CEL.exact(live,c,sid)[sid]
        digest,raw = W.regular(path,'registered AIR review',capture=True)
        need(item==a and digest==a['sha256'],'AIR packet differs from registered bytes')
        doc = _checked(live,c,rec,inputs,guards,o,body,raw)
        fresh = CW.snapshot_same(live,c,rec,inputs,guards)
        need(fresh.d==live.d==m.d and LN.proven(fresh,sid,st)
             and W.regular(path,'registered AIR review')[0]==digest,
             'AIR evidence changed during replay')
        if witness:
            CEL.approved(c,fresh,[sid])
        MA.active(MODE)
        return doc


def verify_derived(m,project,inputs,sid):
    _registered(m,project,inputs,sid,witness=True)
    return sid


def require_packet(m,c,rec,selected):
    """Only a directly selected, witnessed response can enter calibration."""
    request,sid,*refs = selected
    need(rec[sid][1]==m.d['artifacts'][sid] and Path(rec[sid][0])==m.file(sid).resolve()
         and rec[sid][1]['kind']==KIND and all(rec[i][1]['kind']=='data' for i in refs),
         'substituted AIR packet or reference')
    doc = _registered(m,c.project,[request,*refs],sid,witness=True)
    need(PC.canon(doc)==PC.canon(AQ.doc(rec,sid)),'calibration differs from signed AIR packet')
    return doc


def gate(c):
    def result(v,msg):
        r = C.CA.CR.row(c,'TAI-01',v,msg,'measured' if v=='PASS' else 'declared')
        r['expected'] = 'exact independent AIR review only, no instrument, visual or release approval'
        r['evidence'].update(checker=WORKER,checker_version=RULES,
                             source='registered model request and independent field and material references')
        return [r]
    try:
        MA.active(MODE)
        need(Path(c.file).resolve()==c.m.file(c.id).resolve(),'wrong AIR review path')
        inputs = CEL.selected(c.m.d['artifacts'][c.id])
        _registered(c.m,c.project,inputs,c.id,witness=False)
        return result('PASS','Original request, references and independent AIR signature verified.')
    except (AQ.SP.Hold,CEL.Hold,MA.Refused):
        return result('NEEDS REVIEW','Current independent signed AIR calibration review required.')
    except (Exception,SystemExit):
        return result('FAIL','Invalid AIR review, scene scope or receipt.')


REGISTRY = [dict(id='TAI-01',gate=GATE,family='world',department=DEPARTMENT,
    purpose='verify private signed response for the original one-scene AIR calibration',
    applies_to=['studio'],inputs=[AQ.REQUEST,'data'],unit='item',severity='blocking',checker=WORKER+':gate',
    tolerance='exact registered references, numerical model fit, independent signer and current grant',
    tolerance_source='native AIR model qualification and original typed source permission',
    controls=[],no_control_reason='no enrolled signer or live private calibration evidence in metadata tests',
    faults=['typed_air_intake:test_stale_subject','typed_air_intake:test_replay'])]
