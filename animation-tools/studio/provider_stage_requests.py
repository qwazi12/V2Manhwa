"""Declare validation of pinned tool roots. No execution, signing or lifecycle evidence."""
import os
import stat
from pathlib import Path

from studio import production_contract as PC, provider_doc_record as PDR, provider_tool_validation as V

REQUEST = 'provider-request'
# Only these scopes are shared by the existing character, environment and cel
# contracts. Unknown lifecycle evidence must never become an automatic stage.
HOLDS = {
    REQUEST: ('PROVIDER_REQUEST_PRODUCER_REQUIRED',
              'The request needs the current job, each selected parent and four original tools with validation guards.'),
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
    kinds={key:k for key,r in req.items() for k,n in r.kinds
           if len(r.kinds)==1 and n==1 and k in HOLDS}
    kinds.update({k:v[1] for k,v in V.ROLES.items() if k in req})
    return kinds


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


def _proof(role, original, out):
    sid='auto-'+role
    source,=original
    o,=out[source]
    return dict(id=sid,mode=V.MODE,needs=[source],inputs=[o['id']],
                params=dict(output_id=sid,role=role))


def tool_faults(req,bound,by,out,selected,home):
    """No generated placeholder, guard substitution or cross-department reuse."""
    for key in sorted(V.ROLES.keys() & req.keys()):
        original=key+'-input'
        if original not in bound and key not in bound:continue
        try:
            src,=bound[original]
            dept,kind=V.ROLES[key]
            o,=out[src]
            PC.need(o.get('source') and o['kind']==kind and by[src]['department']==dept
                    and PC.hash_ok(o['hash']) and not selected[src], 'wrong provider input '+original)
            q=_proof(key,[src],out)
            worker,department,makes=V.dg_declaration(V.MODE,q['id'],q['params'])
            if key in bound:
                sid,=bound[key]
                st=by[sid]
                PC.need(st['makes'][0]['role']==key and st['needs']==[src]
                        and st['inputs']==q['inputs'],'foreign provider validation '+key)
                V.validate_inputs(st,by,selected[sid],home)
            else:
                # Check against the declared inputs even before proposing the proof.
                st=dict(id=q['id'],department=department,run=['{py}',worker,V.MODE],
                        needs=[src],inputs=q['inputs'],makes=makes)
                V.validate_inputs(st,by,q['inputs'],home)
        except (KeyError,AttributeError,ValueError,TypeError,IndexError):
            yield key,'missing, aliased or substituted original input or validation '+key


def attestation_faults(req,bound,graph,home):
    from studio import provider_attestation as PA
    by=graph[0]
    used=set()
    for key in sorted(bound.keys() & PA.ROLE_KEYS.keys()):
        try:
            rule=req[key]
            PC.need(rule.per_request and rule.per_request==PA.request_roles(key,req),'missing exact request roles')
            pairs=[(k,sid) for k in rule.per_request for sid in bound[k]]
            ids=bound[key]
            PC.need(pairs and len(pairs)==len(ids)==len(set(ids)),'wrong observation count')
            for (k,sid),i in zip(pairs,ids):
                st=by[i]
                o,=st['makes']
                PC.need(i not in used and st['needs']==[sid] and o['request_role']==k
                        and rule.kinds==((o['kind'],1),) and PA.validate_inputs(st,by,graph[4][i],home),
                        'wrong observation role or request')
                used.add(i)
        except (KeyError,AttributeError,ValueError,TypeError,IndexError):
            yield key,'missing or substituted observation for '+key
    for sid,st in by.items():
        if sid not in used and (st.get('kind') in PA.KINDS or any(o['kind'] in PA.KINDS for o in st.get('makes',[]))):
            yield PA.MODE,'unbound provider observation '+sid


def _attestations(item,project,scope,req,graph,home,manifest):
    from studio import provider_attestation as PA, provider_request_stage as PRQ, department_graph as DG, run as RUN
    key=item['role']
    rule=req[key]
    kind=rule.kinds[0][0]
    pairs=[(k,sid) for k in rule.per_request for sid in scope['bindings'][k]]
    PC.need(pairs and rule.per_request==PA.request_roles(key,req),'missing request roster')
    batch=[]
    for k,sid in pairs:
        st=graph[0][sid]
        o,=st['makes']
        PC.need(o['role']==k,'wrong request family')
        if manifest is not None:
            pre=PRQ.verified(manifest,project,o['id'])
            PA._issued(manifest,manifest.d['artifacts'][o['id']],k,pre)
        batch.append(PA.proposal(st,kind))
    result=DG.extend(project,batch,home,render_mode=scope.get('render_mode'))['project']
    added=result['stages'][len(project['stages']):]
    PC.need([s['id'] for s in added]==[q['id'] for q in batch]
            and all(not RUN.media_stage(s) and RUN.coordinator_mode(s)==PA.MODE for s in added),
            'provider observation declaration mismatch')
    item.update(status='DECLARATION_SET_READY_NOT_APPROVED',proposals=batch,
                binding_stage_ids=[q['id'] for q in batch],detail='Signed issuance and separate current review required.')
    del item['blocker']


def request_faults(req,bound,graph,home):
    """Exactly one request for each current job, in bound order, with no hidden jobs."""
    from studio import provider_request_stage as PRQ
    by=graph[0]
    mapped={}
    for key in sorted(bound.keys() & req.keys()):
        if req[key].kinds!=((REQUEST,1),):continue
        try:
            jobs=bound[PRQ.profile(key).job]
            ids=bound[key]
            PC.need(jobs and len(ids)==len(set(ids))==len(jobs),'request roster differs')
            for sid,job in zip(ids,jobs):
                st=by[sid]
                PC.need(sid not in mapped and graph[4][sid][st['inputs'][0]][0]==job
                        and PRQ.validate_binding(key,st,req,bound,graph,home),'wrong provider request binding')
                mapped[sid]=key
        except (KeyError,AttributeError,ValueError,TypeError,IndexError):
            yield key,'missing or substituted job, selected inputs or validation proofs for '+key
    for sid,st in by.items():
        if sid not in mapped and (st.get('kind')==REQUEST or any(o['kind']==REQUEST for o in st.get('makes',[]))):
            yield REQUEST,'unbound or foreign provider request stage '+sid


def _requests(item,project,scope,req,graph,home,manifest):
    from studio import department_graph as DG,provider_request_stage as PRQ,run as RUN
    role=item['role']
    bound=scope['bindings']
    p=PRQ.profile(role)
    if not bound.get(p.job) or any(k not in bound for t in p.tools for k in (t,t+'-input')):
        return
    batch=[PRQ.proposal(role,req,bound,graph,job_stage=s) for s in bound[p.job]]
    successor=DG.extend(project,batch,home,render_mode=scope.get('render_mode'))['project']
    added=successor['stages'][len(project['stages']):]
    PC.need([s['id'] for s in added]==[q['id'] for q in batch]
            and all(not RUN.media_stage(s) and RUN.coordinator_mode(s)==PRQ.MODE for s in added),
            'request declaration mismatch')
    if manifest is not None:
        # Live setup must not infer a decision from the job or a declared proof.
        for st in added:
            from finish import production_cels as CEL
            from studio import lineage as LN
            PRQ.I.verified(manifest,project,st['inputs'][0],st['inputs'])
            from studio import typed_design_requests as TD
            if role==TD.ROLE:TD.require_source_cast(manifest,project)
            CEL.approved(None,manifest,st['guard_inputs'])
            PC.need(not LN.unproven(manifest,st['guard_inputs'],project['stages']),
                    'unproven provider tool guards')
    item.update(status='DECLARATION_SET_READY_NOT_APPROVED',proposals=batch,
                binding_stage_ids=[q['id'] for q in batch],
                detail='Declaration only. Current approved job, independent decision and verified tool guards required.')
    del item['blocker']


def _positions(item,project,scope,req,graph,home,manifest):
    from studio import provider_position as PP, department_graph as DG
    key,bound,by=item['role'],scope['bindings'],graph[0]
    batch=PP.planned(key,req,bound,by)
    DG.extend(project,batch,home or PC.ROOT,render_mode=scope.get('render_mode'))
    if manifest is not None:
        for q in batch:
            PP.available(q,manifest,project)
    item.update(status='DECLARATION_SET_READY_NOT_APPROVED',proposals=batch,
                binding_stage_ids=[q['id'] for q in batch],
                detail='Signed job budget and the same live ledger position required.')
    del item['blocker']


def enrich(project,scope,req,graph,rows,*,manifest=None,home=None):
    """Plan validation only. All execution and lifecycle authority remains separate."""
    from studio import department_graph as DG,run as RUN
    by,out,_,_,selected,_=graph
    kinds = role_kinds(req)
    bound = scope['bindings']
    tools = V.ROLES.keys() & req.keys()
    for key,why in tool_faults(req,bound,by,out,selected,home):
        raise PC.ContractError(why)
    from studio import typed_design_requests as TD
    checked_req,checked_bound=TD.context(project,scope,req,graph,home)
    for key,why in request_faults(checked_req,checked_bound,graph,home):
        raise PC.ContractError(why)
    requests={key for key,kind in kinds.items() if kind==REQUEST}
    for key,why in attestation_faults(checked_req,checked_bound,graph,home):
        raise PC.ContractError(why)
    observations={key for key,kind in kinds.items() if kind in PDR.EVIDENCE[:3]}
    from studio import provider_position as PP
    for key,why in PP.faults(checked_req,checked_bound,graph,home):
        raise PC.ContractError(why)
    positions={key for key,kind in kinds.items() if kind in PP.KINDS}
    from studio import provider_preflight_stage as PF
    for key,why in PF.faults(checked_req,checked_bound,graph,home):
        raise PC.ContractError(why)
    preflights={key for key,kind in kinds.items() if kind==PF.KIND}
    from studio import provider_readiness_stage as RD
    readiness={key for key,kind in kinds.items() if kind in RD.KINDS}
    from finish import art_execution as AE
    eligibility={key for key,kind in kinds.items() if kind==AE.KIND}
    from studio import art_executor_runtime as RT
    start={key for key,kind in kinds.items() if kind in ['provider-process-start-attestation']}
    from studio import provider_terminal_stage as PT
    terminal={key for key,kind in kinds.items() if kind in ['provider-terminal-delivery-evidence','provider-terminal-attestation']}
    from studio import provider_settlement_stage as PBS
    settlement={key for key,kind in kinds.items() if kind in ['provider-billing-record','provider-charge-source','provider-charge-attestation','provider-settlement-attestation']}
    supplied=sorted((kinds.keys() & bound.keys())-tools-requests-observations-positions-preflights-readiness-eligibility-settlement-terminal-start)
    if supplied:
        raise PC.ContractError('No supported provider binding in automatic setup for '+', '.join(supplied))
    result = []
    for row in rows:
        key = row['role']
        if key not in kinds:
            result.append(row)
            continue
        r,kind = req[key],kinds[key]
        missing = [x for x in dict.fromkeys(r.direct+r.any_direct+r.guard_direct+r.ancestors+r.any_ancestors+r.per_request)
                   if x not in bound and not req[x].optional]
        item = dict(role=key,department=r.department,status='EXACT_DECLARATION_HELD',missing=missing,
                    proposal=None,provider_authorized=False,media_authorized=False,execution_authorized=False,
                    production_release=False)
        if kind in PDR.TOOL:
            original=key+'-input'
            if original not in bound:
                item.update(blocker='NO_EXECUTABLE_STAGE',
                            detail='An explicit original tool pin is required before its validation can be declared.',
                            source_state=_source_state(manifest,project,scope,graph,r,kind))
            else:
                q=_proof(key,bound[original],out)
                if manifest is not None:
                    _signed_pin(manifest,project,scope,graph,out[q['needs'][0]][0])
                actual=DG.extend(project,[q],home or PC.ROOT,render_mode=scope.get('render_mode'))['project']['stages'][-1]
                PC.need(not RUN.media_stage(actual) and RUN.coordinator_mode(actual)==V.MODE,
                        'provider validation must be metadata only')
                item.update(status='DECLARATION_READY_NOT_APPROVED',proposal=q,
                            source_state='SIGNED_DECLARATION_ONLY' if manifest is not None else 'UNVERIFIED_DECLARATION')
        else:
            item['blocker'],item['detail'] = HOLDS[kind]
            if key in preflights and not missing:
                try:
                    PF.enrich_item(item,project,scope,req,graph,home or PC.ROOT,manifest)
                except (ValueError,KeyError,TypeError,AttributeError,IndexError,OSError,RUN.Invalid):
                    item.update(blocker='CURRENT_PREFLIGHT_REQUIRED',
                                detail='Exact signed preflight and three current observations required.')
            if key in positions and not missing:
                try:
                    _positions(item,project,scope,req,graph,home,manifest)
                except (ValueError,KeyError,IndexError,TypeError,AttributeError,OSError,RUN.Invalid):
                    item.update(blocker='CURRENT_PROVIDER_POSITION_REQUIRED',
                                detail='Current quote, approved request and original ledger required.')
            if key in observations:
                missing.extend(k for k in r.per_request if k not in bound and k not in missing)
                if not missing:
                    try:_attestations(item,project,scope,req,graph,home or PC.ROOT,manifest)
                    except (ValueError,KeyError,TypeError,AttributeError,IndexError,OSError,RUN.Invalid):
                        item.update(blocker='CURRENT_OBSERVATIONS_REQUIRED',detail='Independent current issuance for the exact request required.')
            if kind==REQUEST and not missing:
                try:
                    _requests(item,project,scope,req,graph,home or PC.ROOT,manifest)
                except (ValueError,KeyError,IndexError,TypeError,AttributeError,OSError,RUN.Invalid):
                    item.update(blocker='PROVIDER_REQUEST_SCOPE_REQUIRED',
                                detail='Current exact approved job, ordered parents and independently verified tools required.')
        result.append(item)
    result.extend(TD.offers(project,scope,checked_req,checked_bound,graph,home,manifest=manifest))
    result=RD.enrich(project,scope,checked_req,checked_bound,graph,home,result,manifest=manifest)
    result=AE.enrich(project,scope,checked_req,checked_bound,graph,home,result,manifest=manifest)
    result=RT.enrich(project,scope,checked_req,checked_bound,graph,home,result,manifest=manifest)
    result=PT.enrich(project,scope,checked_req,checked_bound,graph,home,result,manifest=manifest)
    result = PBS.enrich(project,scope,checked_req,checked_bound,graph,home,result,manifest=manifest)
    from studio import typed_component_evidence as TCE
    return TCE.hold_rows(scope,checked_req,checked_bound,result)
