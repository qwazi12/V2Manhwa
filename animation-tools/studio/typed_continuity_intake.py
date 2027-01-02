"""Private signed response to original symbolic authoring and local scene pins.
The ordinary authoring worker and gates own durable signature event recording.
"""
from pathlib import Path
import re

from finish import production_cel_worker as CW, production_cels as CEL
from motion import worker as W
from studio import media_authority as MA, production_contract as PC
from world import continuity_authority as CA, source_proof as SP

need = PC.need
KIND = MODE = GATE = 'typed-continuity-review-intake'
RULES = MODE+'-1'
WORKER = 'studio/typed_continuity_intake.py'
DEPARTMENT = 'world'
KINDS = ('plan-2','stage',CA.CR.APPROVED_LEDGER,'data')
RAW = 'src-continuity-author-source'
REVIEW = 'src-continuity-author-review'
_PATTERN = re.compile(r'([0-9a-f]{64})-([0-9a-f]{64})\.json')


def identity(scope_sha256,packet_sha256):
    need(PC.hash_ok(scope_sha256) and PC.hash_ok(packet_sha256),'exact continuity subject and packet digests required')
    return 'tci-'+PC.digest([MODE,scope_sha256,packet_sha256])[:40]


def declaration(sid,scope_sha256,packet_sha256):
    need(sid==identity(scope_sha256,packet_sha256),'noncanonical continuity intake identity')
    return dict(id=sid,kind=KIND,path=scope_sha256+'-'+packet_sha256+'.json')


def validate_declaration(o):
    match = _PATTERN.fullmatch(o['path'])
    need(match and o==declaration(o['id'],*match.groups()),'wrong derived continuity packet path or scope')
    return match.groups()


def _needs(graph,inputs):
    by,out,_,_,selected,guards = graph
    need(len(inputs)==len(set(inputs))==4 and all(isinstance(i,str) and i for i in inputs),
         'four distinct continuity inputs required')
    owners = [(s,o) for s,items in out.items() for o in items if o['id'] in inputs]
    lookup = {o['id']:(s,o) for s,o in owners}
    need(len(owners)==4 and set(lookup)==set(inputs),'missing or ambiguous continuity input')
    deps = [lookup[i][0] for i in inputs]
    need(len(set(deps))==4 and all(len(out[s])==1 and not by[s].get('diagnostic') for s in deps)
         and tuple(lookup[i][1]['kind'] for i in inputs)==KINDS,'wrong continuity source roles')
    raw = out[deps[-1]][0]
    need(deps==[*inputs[:3],RAW] and raw.get('source') is True and PC.hash_ok(raw['hash'])
         and by[RAW]==dict(id=RAW,department=DEPARTMENT,kind='data',files=[raw['path']],
             assets={raw['path']:{'sha256':raw['hash'],'is':'exact caller-pinned '+RAW[4:]}})
         and not selected[RAW] and not guards[RAW]
         and not any(s==REVIEW or s.startswith(REVIEW+'-') for s in by)
         and not any(str(a.get('is','')).startswith('exact caller-pinned '+REVIEW[4:])
                     for st in by.values() for a in st.get('assets',{}).values()),
         'original authored source without a competing review root required')
    plan,stage,ledger = deps[:3]
    need(inputs[0] in selected[stage] and list(selected[ledger])[:1]==[inputs[0]]
         and len(selected[ledger])==2 and not guards[ledger]
         and list(selected[ledger].values())[1][1]['kind']==CA.CR.SOURCE_REQUIREMENTS
         and all(not out[s][0].get('source') for s in (plan,stage,ledger)),
         'wrong local plan, stage or source ledger')
    return deps


def proposal(scope_sha256,packet_sha256,inputs,graph):
    sid = identity(scope_sha256,packet_sha256)
    return dict(id=sid,mode=MODE,needs=_needs(graph,inputs),inputs=list(inputs),
                params=dict(output_id=sid,scope_sha256=scope_sha256,packet_sha256=packet_sha256))


def replay(graph,inputs):
    """Reconstruct the declaration. Live evidence is checked separately."""
    by,out,_,_,selected,guards = graph
    matches = [s for s,st in by.items() if s.startswith('tci-') or WORKER in st.get('run',[])
               or MODE in st.get('run',[]) or any(o['id'].startswith('tci-') or o['kind']==KIND for o in out[s])]
    if not matches:
        return None
    need(len(matches)==1,'ambiguous continuity intake')
    sid, = matches
    st = by[sid]
    o, = st['makes']
    q = proposal(*validate_declaration(o),inputs,graph)
    expected = dict(id=sid,department=DEPARTMENT,run=['{py}',WORKER,MODE],retries=0,
                    makes=[o],inputs=q['inputs'],needs=q['needs'],guard_inputs=[])
    need(q['id']==sid and PC.canon(st)==PC.canon(expected) and out[sid]==[dict(o,fps=None)]
         and list(selected[sid])==list(inputs) and not guards[sid]
         and all(selected[sid][i]==(s,out[s][0]) for i,s in zip(inputs,q['needs'],strict=True)),
         'wrong continuity packet producer or selection')
    return q


def _folder(m):
    home = Path(m.root).resolve(strict=True)
    need(home.is_dir() and not home.stat().st_mode & 0o077,'owner-private project output required')
    folder = home/'private-continuity-reviews'
    need(not folder.is_symlink() and folder.resolve()==folder,'aliased continuity review folder')
    return folder


def _match(m,scope):
    need(PC.hash_ok(scope),'exact continuity subject required')
    folder = _folder(m)
    if not folder.exists():
        return None
    need(folder.is_dir() and not folder.stat().st_mode & 0o077,'owner-private review directory required')
    hits = [p for p in folder.iterdir() if p.name.casefold().startswith(scope+'-')]
    if not hits:
        return None
    need(len(hits)==1 and _PATTERN.fullmatch(hits[0].name) and hits[0].name.startswith(scope+'-'),
         'ambiguous, malformed or repeated continuity review')
    p, = hits
    need(not p.is_symlink() and p.resolve(strict=True)==p and p.is_file()
         and p.stat().st_nlink==1 and not p.stat().st_mode & 0o077
         and 0<p.stat().st_size<=W.MAX_JSON_BYTES,'exact private continuity review required')
    return p


def _private(m,project,o):
    MA.active(MODE)
    MA.require(m,project,MODE,o)
    scope,digest = validate_declaration(o)
    p = _match(m,scope)
    need(p and p.name==o['path'],'missing exact private continuity review')
    actual,raw = W.regular(p,'private continuity review',capture=True)
    need(actual==digest,'continuity packet changed after declaration')
    return raw


def _context(m,project,inputs):
    """The local plan must be the single registered projection of this story."""
    from studio import typed_plan_bindings as TP, typed_design_requests as TD
    _folder(m)
    need(m.source_ok(),'current original source consent required')
    SP.require_local_scope(m,project,inputs)
    home = TD._home({s['id']:s for s in project['stages']})
    graph = PC.project_structure(project,TP.RUN.PL.POLICY,PC.ROOT,home)
    deps = _needs(graph,inputs)
    TP.TS._current(m,project,graph,list(inputs))
    _,_,assembly = TP._original(project,home,graph)
    row, = TP._rows(graph,assembly,project)
    plan,stage,ledger,raw = inputs
    req = list(graph[4][deps[2]])[1]
    need((plan,stage)==(row['plan'],row['stage']) and row['native_range'][0]==0
         and ledger==deps[2]=='tw-'+PC.digest([plan,row['scene'],'continuity-ledger',[plan,req],[]])[:32]
         and not CEL.selected(m.d['artifacts'][raw]) and not CEL.guarded(m.d['artifacts'][raw]),
         'not the original one-scene continuity projection')
    return graph


def _subject(m,c,rec,inputs):
    raw,body = CA.approved_review_subject(m,c,rec,inputs)
    need(W.sha(raw)==body['roles']['raw']['sha256'] and m.source_ok()
         and m.d['source']['event']==body['source_event'],'changed source or authoring')
    return body


def pending(m,project,inputs):
    """Resolve names only under the approved preview continuation."""
    from studio import typed_preview_acceptance as A
    MA.active(A.MODE)
    _,target = A.D._target(project)
    grant = MA.require(m,project,A.MODE,target)
    graph = _context(m,project,inputs)
    need(replay(graph,inputs) is None,'continuity intake already declared')
    live,c,rec = CW.selected_tree(m,PC.ROOT,project,inputs,[])
    body = _subject(live,c,rec,inputs)
    scope = PC.digest(body)
    p = _match(live,scope)
    fresh = CW.snapshot_same(live,c,rec,inputs,[])
    MA.active(A.MODE)
    need(fresh.d==live.d==m.d and MA.require(fresh,project,A.MODE,target)==grant,
         'changed source, approval or grant during continuity discovery')
    return scope,proposal(scope,_PATTERN.fullmatch(p.name).group(2),inputs,graph) if p else None


def _checked(m,body,o,raw):
    """Dry signature replay never consumes either event on the live manifest."""
    scope,digest = validate_declaration(o)
    need(scope==PC.digest(body) and digest==W.sha(raw),'stale continuity subject or packet')
    doc = W.exact_json(raw,'continuity review')
    need(type(doc) is dict and PC.canon(doc.get('subject'))==PC.canon(body),
         'inexact continuity review subject')
    CA.signatures(doc,body,m.project,m.trust,dict(m.ledger()))
    return doc


def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'signed private continuity intake required')
    MA.active(MODE)
    grant = MA.require(m,project,MODE,declared)
    need(Path(root).resolve()==PC.ROOT and guards and all(m.d['artifacts'][i]['kind']=='code' for i in guards),
         'exact implementation guards required')
    p = CW.attempt_folder(m,output)
    graph = _context(m,project,selected)
    q = replay(graph,selected)
    need(q and graph[0][q['id']]['makes']==[declared],'wrong continuity intake declaration')
    live,c,rec = CW.selected_tree(m,root,project,selected,guards)
    CEL.approved(c,live,[*selected,*guards])
    body = _subject(live,c,rec,selected)
    need(validate_declaration(declared)[0]==PC.digest(body),'stale continuity subject')
    raw = _private(live,project,declared)
    _checked(live,body,declared,raw)
    digest = W.sha(raw)

    def fresh():
        current = CW.snapshot_same(live,c,rec,selected,guards)
        need(current.d==live.d==m.d and MA.require(current,project,MODE,declared)==grant
             and _private(current,project,declared)==raw,'changed continuity inputs or grant')
        _checked(current,body,declared,raw)
    fresh()
    CW.attempt_folder(live,p)
    W.atomic_output(p,{declared['path']:raw})
    f = p/declared['path']
    try:
        fresh()
        need(W.regular(f,'staged continuity packet')[0]==digest,'changed staged continuity packet')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.regular(f,'staged continuity packet')[0]==digest:
            f.unlink()
        raise
    return dict(mode=MODE,output=dict(declared,sha256=digest),provider_authorized=False,production_release=False)


def _registered(m,project,inputs,sid,*,witness):
    """Replay the receipt and signatures. Never use the output as its own witness."""
    from studio import lineage as LN
    st, = [s for s in project['stages'] if s['id']==sid]
    o, = st['makes']
    with MA.stage_scope(m,project,MODE,o):
        MA.active(MODE)
        graph = _context(m,project,inputs)
        q = replay(graph,inputs)
        need(q and q['id']==sid and sid==o['id'],'foreign continuity intake')
        a = m.d['artifacts'][sid]
        guards = CEL.guarded(a)
        parts = Path(a['path']).parts
        need(a['kind']==KIND and a['draft'] is False and CEL.selected(a)==list(inputs)
             and guards and all(m.d['artifacts'][g]['kind']=='code' for g in guards)
             and parts[:2]==('.store',sid) and '..' not in parts and parts[3:]==(o['path'],)
             and LN.proven(m,sid,st),'unproven or stale continuity packet')
        live,c,rec = CW.selected_tree(m,PC.ROOT,project,inputs,guards)
        CEL.approved(c,live,[*inputs,*guards])
        body = _subject(live,c,rec,inputs)
        path,item = CEL.exact(live,c,sid)[sid]
        digest,raw = W.regular(path,'registered continuity packet',capture=True)
        need(item==a and digest==a['sha256'],'continuity packet differs from registered bytes')
        doc = _checked(live,body,o,raw)
        fresh = CW.snapshot_same(live,c,rec,inputs,guards)
        need(fresh.d==live.d==m.d and LN.proven(fresh,sid,st)
             and W.regular(path,'registered continuity packet')[0]==digest,
             'continuity evidence changed during replay')
        if witness:
            CEL.approved(c,fresh,[sid])
        MA.active(MODE)
        return body,doc


def registered(m,project,i):
    return verify_derived(m,project,CEL.selected(m.d['artifacts'][i]),i)


def verify_derived(m,project,inputs,sid):
    _registered(m,project,inputs,sid,witness=True)
    return sid


def review(m,c,rec,selected,i,body):
    """Only the original authoring consumer can commit both signed events."""
    inputs = [j for j in selected if rec[j][1]['kind']!='code']
    need(rec[i][1]==m.d['artifacts'][i] and Path(rec[i][0])==m.file(i).resolve(),
         'substituted registered continuity guard')
    current,doc = _registered(m,c.project,inputs,i,witness=True)
    need(PC.canon(current)==PC.canon(body),'changed authoring subject')
    return doc


def gate(c):
    def result(v,msg):
        r = CA.CR.row(c,'TCI-01',v,msg,'measured' if v=='PASS' else 'declared')
        r['expected'] = 'current signed symbolic review only, no physical or film approval'
        r['evidence'].update(checker=WORKER,checker_version=RULES)
        return [r]
    try:
        MA.active(MODE)
        need(Path(c.file).resolve()==c.m.file(c.id).resolve(),'wrong continuity guard path')
        inputs = CEL.selected(c.m.d['artifacts'][c.id])
        _registered(c.m,c.project,inputs,c.id,witness=False)
        return result('PASS','Current original authoring and separate signed review verified.')
    except (CA.Hold,CEL.Hold,MA.Refused):
        return result('NEEDS REVIEW','Current independent signed continuity review required.')
    except (Exception,SystemExit):
        return result('FAIL','Invalid continuity review, source scope or receipt.')


REGISTRY = [dict(id='TCI-01',gate=GATE,family='continuity-record',department=DEPARTMENT,
    purpose='verify a private derived symbolic review without changing the original authoring',
    applies_to=['studio'],inputs=list(KINDS),unit='item',severity='blocking',checker=WORKER+':gate',
    tolerance='exact subject, current source event and two distinct valid signatures',
    tolerance_source='current signed original plan, stage, obligations and authored source',
    controls=[],no_control_reason='no enrolled signers or live private continuity inputs in metadata tests',
    faults=['typed_continuity_intake:test_unsigned_and_stale','typed_continuity_intake:test_wrong_producer'])]
