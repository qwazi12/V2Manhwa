"""A late, signed visibility response on an exact derived frame request.

No raw source is added. The request contains only current requirements.
A signed answer still needs the separate physical and visibility checks.
"""
from pathlib import Path

from finish import production_cels as PC, production_cel_worker as CW
from manifest import Manifest
from motion import worker as W
from render import source_shadow_proof as S
from studio.art_terminal_verifier import signed
from world import native_layout_authoring as NLA

KIND = S.REQUEST
WORKER = 'render/source_shadow_request.py'
BASE = S.NATIVE_ROLES[:-1]
RULES = KIND+'-1'
RULE = 'SSV-REQUEST-01'
OWNER, REVIEW = KIND+'-owner', KIND+'-review'
OWNER_RULE, REVIEW_RULE = OWNER+'-1', REVIEW+'-1'
PACKET = KIND+'-response-1'
need, wait = PC.need, PC.wait


def declaration(id,fps,shot,i):
    proof = S.declaration(dict(id=id,kind=S.KIND,path=f'source-shadow/{id}.json',
                               fps=fps,shot=shot,frames=[i,i],logical='all'))
    return dict(proof,kind=KIND,path=f'source-shadow-request/{id}.json')


def check(o):
    need(PC.same(o,declaration(o['id'],o['fps'],o['shot'],o['frames'][0])),
         'exact native shadow visibility request output required')
    return o


def _pair(stages,ids,o):
    """Bind one request to one declared proof before a response can be recorded."""
    check(o)
    need(len(ids)==3 and len(set([*ids,o['id']]))==4,'exact distinct native shadow source roster')
    def producer(i,worker,kind):
        hits = [s for s in stages if any(a['id']==i for a in s.get('makes',[]))]
        need(len(hits)==1,'missing or duplicate native shadow source')
        s, = hits
        need(s.get('run')==['{py}',worker,kind] and not s.get('diagnostic')
             and len(s['makes'])==1 and s['makes'][0]['kind']==kind,
             'foreign native shadow producer')
        return s
    ask = producer(o['id'],WORKER,KIND)
    need(PC.same(ask['makes'],[o]) and ask['inputs']==list(ids),'changed shadow request')
    consumers = [a for s in stages if o['id'] in s.get('inputs',[])
                 for a in s.get('makes',[]) if a['kind']==S.KIND]
    need(len(consumers)==1,'one visibility proof consumer per request required')
    target = S.declaration(consumers[0])
    proof = producer(target['id'],S.WORKER,S.KIND)
    need(proof['inputs']==[*ids,o['id']],'foreign visibility proof parents')
    depth = producer(ids[1],S.M.WORKER,S.N.KIND)
    light = producer(ids[2],S.L.WORKER,S.L.KIND)
    need(depth['inputs'][0]==ids[0] and light['inputs'][:4]==[*depth['inputs'][:3],ids[1]],
         'different render, receiver or native depth selected by light')
    d,l = depth['makes'][0],light['makes'][0]
    S.M.declaration(S.N.KIND,d)
    S.L.declaration(l)
    need(all(PC.same(row[k],o[k]) for row in (d,l,target)
             for k in ('fps','shot','frames','logical')),'different native shadow frame')
    return target


def context(m,c,rec,ids,guards,o):
    ids = list(ids)
    target = _pair(c.project['stages'],ids,o)
    need([rec[i][1]['kind'] for i in ids]==BASE and all(rec[i][1]['kind']=='code' for i in guards),
         'exact render request, receiver depth and calibrated light only')
    S.Q.no_drafts(rec)
    try:
        grant = NLA.grant(m)
    except NLA.Hold as e:
        raise PC.Hold(str(e)) from e
    PC.approved(c,m,[*ids,*guards])
    qi,ni,li = ids
    parents = PC.selected(rec[li][1])
    pin = lambda i: PC.pin(rec[i][1])
    clock = dict(rate=str(o['fps']),shot=o['shot'],i=o['frames'][0])
    S.L.frame_scope(m,c,rec,li,pin(qi),pin(ni),clock)
    need(rec[parents[-1]][1]['kind']==S.L.REQUEST,'derived calibrated light request required')
    q = S.RPV.jd(rec,qi)
    need(sum((f['shot'],f['i'])==(target['shot'],target['frames'][0])
             for f in q['rates'][str(target['fps'])]['frames'])==1,'missing or repeated shadow frame')
    n = S.RPV.jd(rec,ni)
    S.M.check_scope(n,target)
    need(PC.same([n['request'],n['package'],n['environment_observation']],
                 [pin(j) for j in parents[:3]]),'different shadow receiver or measured scene')
    return dict(format=RULES,request=o,output=target,inputs=[pin(i) for i in ids],
                source_grant=grant,authority='INDEPENDENT_VISIBILITY_REQUIREMENTS_ONLY',
                instrument_enrolled=False,visibility_verified=False,production_release=False)


def owner_evidence(packet):
    need(len(W.canon(packet))<=32*1024*1024,'bounded visibility response required')
    return [dict(rule=OWNER,verdict='PASS',observed='Owner permits this exact visibility response.',
                 packet=packet)]


def reviewer_evidence(packet):
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent review of this response scope.',
                 packet_sha256=W.sha(W.canon(packet)))]


def _intent(packet,request_pin,o,pins):
    PC.keys(packet,'format request output intent','current native shadow response')
    need(packet['format']==PACKET and PC.same(packet['request'],request_pin)
         and PC.same(packet['output'],o),'foreign or stale shadow response')
    d = packet['intent']
    S.intent_shape(d,o,pins)
    need(PC.same(d['inputs'],pins) and PC.same(d['output'],o)
         and d['capability'].strip() and d['observer'] and d['observation'],
         'exact signed visibility observation required')
    return d


def _signed_intent(m,a,o,pins):
    j = a['id']
    wait(m.verdict(j,OWNER,OWNER_RULE) is not None and m.verdict(j,REVIEW,REVIEW_RULE) is not None,
         'current owner and independent reviewer visibility response required')
    ov = signed(m,a,OWNER,OWNER_RULE,'owner')
    rv = signed(m,a,REVIEW,REVIEW_RULE,'reviewer')
    ev = ov['evidence']
    need(type(ev) is list and len(ev)==1 and 'packet' in ev[0],'missing exact source visibility response')
    packet = ev[0]['packet']
    need(PC.same(ev,owner_evidence(packet)) and PC.same(rv['evidence'],reviewer_evidence(packet)),
         'owner and reviewer must sign the same visibility packet')
    source = m.d['source']
    need(ov['by']==source['by'] and ov['key_id']==source['key_id']
         and ov['by']!=rv['by'] and ov['key_id']!=rv['key_id'],
         'original owner and distinct independent reviewer required')
    d = _intent(packet,PC.pin(a),o,pins)
    S.OP.signatures(m,d,S.facts)
    need(all(d[role]['key_id']==v['key_id'] and d[role]['signer']==v['by']
             for role,v in [('owner',ov),('reviewer',rv)]) and
         len({v['event'] for v in (source,ov,rv,d['owner'],d['reviewer'])})==5,
         'visibility signatures must be independent and match the current response')
    return d


def _registered(m,c,rec,j):
    p,a = rec[j]
    need(a['kind']==KIND and a['id']==j and a==m.d['artifacts'][j] and not a['draft'],
         'current registered visibility request required')
    req = S.RPV.jd(rec,j)
    o = check(req['request'])
    need(o['id']==j and a['shot']==o['shot'] and PC.same(a['frames'],o['frames']),
         'changed native visibility request clock')
    current = context(m,c,rec,PC.selected(a),PC.guarded(a),o)
    need(PC.same(current,req),'stale or foreign visibility request')
    stage, = [s for s in c.project['stages'] if s.get('makes')==[o]]
    rel,want = Path(a['path']),Path(o['path'])
    need((rel==want or (rel.parts[:2]==('.store',stage['id']) and rel.parts[3:]==want.parts))
         and p==m.root.resolve()/rel,'foreign visibility request output path')
    return current


def response(m,c,rec,ids,o):
    j = ids[-1]
    a = rec[j][1]
    need(PC.selected(a)==list(ids[:-1]),'different visibility measurement request parents')
    PC.approved(c,m,[j])
    current = _registered(m,c,rec,j)
    need(PC.same(current['output'],o),'different visibility proof clock or output')
    d = _signed_intent(m,a,o,current['inputs'])
    need(m.source_ok(),'changed original shadow source grant')
    return d


def stage_metadata(m,root,project,ids,guards,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'exact visibility request metadata mode')
    if code_only:
        need(output is None,'code-only shadow request cannot write')
        return dict(format=RULES,production_release=False)
    folder = CW.attempt_folder(m,output)
    live,c,rec = CW.selected_tree(m,root,project,ids,guards)
    d = context(live,c,rec,ids,guards,declared)
    raw = W.canon(d)+b'\n'
    W.atomic_output(folder,{declared['path']:raw})
    p = folder/declared['path']
    try:
        again = CW.snapshot_same(live,c,rec,ids,guards)
        need(again.d['source']==live.d['source'] and p.read_bytes()==raw
             and PC.same(context(again,c,rec,ids,guards,declared),d),
             'visibility request inputs changed during staging')
    except Exception:
        if p.is_file() and not p.is_symlink() and p.read_bytes()==raw:
            p.unlink()
        raise
    return dict(format=RULES,output={**declared,'sha256':W.sha(raw)},selected=d['inputs'],
                guards=[PC.pin(rec[i][1]) for i in guards],source_grant=d['source_grant'],
                production_release=False)


def gate(c):
    a = c.m.d['artifacts'][c.id]
    def row(v,msg):
        return [dict(rule=RULE,verdict=v,entity=c.id,shot=a.get('shot') or 'all',
                     frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],
                     missing=[] if v=='PASS' else [c.id],observed=msg,
                     expected='Current exact request only. Independent visibility remains required.',
                     evidence=dict(kind='measured' if v=='PASS' else 'declared',
                                   source='Approved render, native depth, calibrated light and owner grant',
                                   checker=WORKER,checker_version=RULES,artifact=c.id,
                                   version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m = Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
        rec = PC.exact(m,c,c.id)
        need(rec[c.id]==(Path(c.file).resolve(),a),'stale visibility request registration')
        _registered(m,c,rec,c.id)
        again = Manifest(m.path,project=m.project,trust=m.trust)
        need(m.d==again.d and rec==PC.exact(again,c,c.id),'visibility request evidence changed')
        return row('PASS','Exact request only. No physical visibility observation granted.')
    except PC.Hold:
        return row('NEEDS REVIEW','Current approved receiver, light and source required.')
    except (Exception,SystemExit):
        return row('FAIL','Invalid or changed native shadow visibility request.')


REGISTRY = [dict(id=RULE,family='render',department='lighting',
                 purpose='Current native source visibility request',applies_to=['studio'],
                 checker=WORKER+':gate',inputs=BASE,unit='item',
                 tolerance='Exact frame, parents, consumer and original source grant',
                 tolerance_source='Independent native receiver depth and calibrated light',
                 severity='blocking',controls=['typed_shadow_intent:test_paired_native_orders'],
                 faults=['typed_shadow_intent:test_missing_swapped_repeated_or_stale',
                         'typed_shadow_intent:test_unsigned_response'])]
