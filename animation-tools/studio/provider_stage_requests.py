"""Report the actual provider holds in an ordinary setup proposal.

The current production roles cannot be filled by a given tool. A pre-existing
owner-signed source declaration can be identified for diagnostics only. No
provider file, request, historical document, config or ledger is opened here.
This module has no producer, registration, signing or execution entry point.
"""
import os
import stat
from pathlib import Path

from studio import production_contract as PC, provider_doc_record as PDR

REQUEST = 'provider-request'
# Only these scopes are shared by the existing character, environment and cel
# contracts. Unknown lifecycle evidence must never become an automatic stage.
HOLDS = {
    REQUEST: ('PROVIDER_REQUEST_PRODUCER_REQUIRED',
              'The request checker requires an existing job and its exact selected inputs. No request producer is registered.'),
    **{kind: ('PROVIDER_ATTESTATION_PRODUCER_REQUIRED',
              'A current independent attestation and review are required. The source checker cannot produce them.')
       for kind in PDR.EVIDENCE[:3]},
    'provider-budget': ('PROVIDER_BUDGET_REQUIRED',
                        'An existing owner-signed budget must cover the exact request. Historical import is unsupported.'),
    'provider-preflight': ('PROVIDER_PREFLIGHT_REQUIRED',
                           'Independent current authentication, billing and quota evidence is required. Historical import is unsupported.'),
    'studio-readiness': ('INDEPENDENT_READINESS_REQUIRED',
                         'Independent evidence of the enrolled executor and current studio readiness is required.'),
    'provider-readiness': ('PROVIDER_READINESS_REQUIRED',
                           'Current signed readiness must cover the exact request and independent readiness evidence.'),
    'provider-ledger': ('PROVIDER_LEDGER_REQUIRED',
                        'Only the current durable budget ledger can supply actual attempt history.'),
    'provider-executor-attestation': ('EXECUTOR_EVIDENCE_REQUIRED',
                                      'The independent isolated executor must already be enrolled and verified.'),
    'art-execution-authorization': ('PROVIDER_AUTHORIZATION_REQUIRED',
                                    'Live authorization requires approved jobs, exact controls and a durable reservation.'),
    'provider-process-start-attestation': ('PROCESS_EVIDENCE_REQUIRED',
                                           'A real authorized process start needs an independent witness.'),
    **{kind: ('TERMINAL_EVIDENCE_REQUIRED','Independent delivery and terminal observations are required.')
       for kind in ('provider-terminal-delivery-evidence','provider-terminal-attestation')},
    **{kind: ('BILLING_EVIDENCE_REQUIRED','Actual billing and charge records require independent verification.')
       for kind in ('provider-billing-record','provider-charge-source','provider-charge-attestation')},
    'provider-settlement-attestation': ('SETTLEMENT_EVIDENCE_REQUIRED',
                                        'The actual delivery and charge must be independently reconciled.'),
}


def role_kinds(req):
    """Use only currently applicable canonical role output kinds."""
    return {key:k for key,r in req.items() for k,n in r.kinds
            if len(r.kinds)==1 and n==1 and (k in HOLDS or k in PDR.TOOL)}


def _candidate(scope,graph,rule,kind):
    """Look at declarations only. No basename guessing or cross-department fallback."""
    by,out,_,_,selected,guards = graph
    candidates = [sid for sid,st in by.items() if st['department']==rule.department
                  and any(o['kind']==kind for o in out[sid])]
    if not candidates:
        return None
    PC.need(len(candidates)==1,'ambiguous provider source')
    sid, = candidates
    st = by[sid]
    o, = out[sid]
    PC.need(sid in scope['auxiliary'] and not st.get('diagnostic') and st.get('kind')==kind
            and 'run' not in st and o.get('source') and not selected[sid] and not guards[sid]
            and len(st['files'])==1 and PC.hash_ok(o.get('hash')), 'wrong provider source declaration')
    f = st['files'][0]
    path = os.path.abspath(PC.ROOT/f)
    PC.need(o['path']==path and o['id']==kind+':'+Path(path).stem and st['assets'][f]['sha256']==o['hash']
            and sum(row.get('path')==path for group in out.values() for row in group)==1,
            'aliased or unpinned provider source')
    return o


def _signed_pin(m,project,scope,graph,o):
    """Identify an existing signed metadata pin only. Never run or replace a source gate."""
    from manifest import Manifest,SOURCE_RULE,dependency_refs,record_fingerprint
    from studio import signer as SG
    import gateset as GS
    from policy import POLICY
    PC.need(type(m) is Manifest and m.project==project['name']==scope['project']
            and m.path==m.root/'manifest.json'==m.path.resolve() and m.path.is_file()
            and m.path.stat().st_nlink==1 and m.trust.resolve()==SG.PINNED.resolve()
            and all(Path(x['path'])!=m.path and not Path(x['path']).is_relative_to(m.trust)
                    for group in graph[1].values() for x in group if x.get('source')),
            'production manifest required')
    live = Manifest(m.path,project=m.project,trust=SG.PINNED)
    PC.need(live.d==m.d and live.d['project']==m.project,'changed manifest')
    grant = live.d['source']
    signed = grant['scope']
    root = live.root.resolve()
    root_info = root.stat()
    PC.need(grant['authorised'] is True and grant['rule_version']==signed['format']==SOURCE_RULE
            and signed['identity']==dict(scope_id=live.d['scope_id'],project=m.project,
                manifest=str(live.path.resolve()),root=str(root),root_dev=root_info.st_dev,root_ino=root_info.st_ino),
            'foreign source identity')
    src, = scope['bindings']['source']
    original, = graph[1][src]
    PC.need(original.get('source') and original['kind']=='data' and original['hash']==scope['source_sha256'],
            'foreign story root')
    for item in (original,o):
        i = item['id']
        a = live.d['artifacts'][i]
        row, = [x for x in signed['inputs'] if x['id']==i]
        path = Path(item['path'])
        info = path.lstat()
        PC.need(path==path.resolve() and stat.S_ISREG(info.st_mode) and info.st_nlink==1
                and row['filesystem']==dict(device=info.st_dev,inode=info.st_ino,size=info.st_size,
                    mtime_ns=info.st_mtime_ns,ctime_ns=info.st_ctime_ns)
                and not dependency_refs(a) and a['draft'] is False and a['fp']==record_fingerprint(a)
                and all(row[k]==a[k] for k in ('id','version','kind','fp','sha256'))
                and a['sha256']==item['hash'] and a['kind']==item['kind']
                and row['path']==item['path']==os.path.abspath(live.root/a['path']),
                'stale owner source pin')
    # A record-only PASS cannot identify a current tool. Consume only the
    # in-process PDR witness already produced by the separately authorized runner.
    kind = o['kind']
    a = live.d['artifacts'][o['id']]
    PC.need(kind in POLICY['given'] and POLICY['gates'][kind]['source-record']==PDR.RULES,
            'unsupported provider source policy')
    rows = GS.witness_rows(live,a['id'],a['version'],a['fp'],'source-record',PDR.RULES)
    PC.need(rows and len(rows)==1 and rows[0]['verdict']=='PASS' and rows[0]['rule']=='PDR-01'
            and rows[0]['evidence']['kind']=='measured'
            and all(rows[0]['evidence'][k]==a[v] for k,v in
                    (('artifact','id'),('version','version'),('fingerprint','fp'),('sha256','sha256')))
            and not live.findings(a['id'],'source-record',rule_version=PDR.RULES),'current source witness required')
    PC.need(live._signed(grant,'owner',action='source',i=None,gate='',rule_version=SOURCE_RULE,
            finding='',decision='authorised',evidence=dict(origin=grant['origin'],note=grant['note'],scope=signed))==''
            and Manifest(m.path,project=m.project,trust=SG.PINNED).d==m.d,'current owner signature missing')


def _source_state(m,project,scope,graph,r,kind):
    try:
        candidate = _candidate(scope,graph,r,kind)
        if candidate is None:
            return 'NO_TYPED_DECLARATION'
        if m is None:
            return 'UNVERIFIED_DECLARATION'
        _signed_pin(m,project,scope,graph,candidate)
        return 'SIGNED_DECLARATION_ONLY'
    except (Exception,SystemExit):
        return 'UNVERIFIED_DECLARATION'


def enrich(project,scope,req,graph,rows,*,manifest=None):
    """Explain actual holds without offering bindings, output proposals or authority."""
    kinds = role_kinds(req)
    bound = scope['bindings']
    # next_metadata omits bound roles. Never let a manually bound file or
    # unknown command satisfy an unimplemented prerequisite by matching its kind.
    # The two live workers (authorization and process start) both require
    # unsupported upstream roles. A matching worker string is insufficient.
    supplied = sorted(kinds.keys() & bound.keys())
    if supplied:
        raise PC.ContractError('No supported provider binding in automatic setup for '+', '.join(supplied))
    result = []
    for row in rows:
        key = row['role']
        if key not in kinds:
            result.append(row)
            continue
        r,kind = req[key],kinds[key]
        missing = [x for x in dict.fromkeys(r.direct+r.any_direct+r.guard_direct+r.ancestors+r.any_ancestors)
                   if x not in bound and not req[x].optional]
        item = dict(role=key,department=r.department,status='EXACT_DECLARATION_HELD',missing=missing,
                    proposal=None,provider_authorized=False,media_authorized=False,execution_authorized=False,
                    production_release=False)
        if kind in PDR.TOOL:
            item.update(blocker='NO_EXECUTABLE_STAGE',
                        detail='A typed tool file can be registered as a source. This production role requires a generated stage and has no registered producer.',
                        source_state=_source_state(manifest,project,scope,graph,r,kind))
        else:
            item['blocker'],item['detail'] = HOLDS[kind]
        result.append(item)
    return result
