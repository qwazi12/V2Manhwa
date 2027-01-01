"""Current production art authorization guard. Does not invoke a provider.

The dry-run request is never a live authorization. This boundary rederives
current work orders, all selected/guarded ancestry, owner and source scope,
and independently pinned provider budget, availability and billing before a
durable live reservation may even be considered. It cannot create art.
"""
import json,sys
from types import MappingProxyType
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'finish')]
from finish import art_dispatch as AD,production_cels as PC,art_authority_shape as AS
from studio import provider_guard as GUARD
from manifest import Manifest,dependency_refs
RULES='art-execution-authorization-1'
OPERATION='generate-image'
# An eligible budget is not a live provider or a transport. No enrolled
# executor is asserted until a separate approved and isolated adapter exists.
EXECUTOR_ENROLLED=MappingProxyType({})

def blocked(code,detail):
    return dict(format='art-execution-result-1',status='BLOCKED',code=code,detail=str(detail)[:300],authorization=None,
                may_launch=False,provider_invoked=False)
def check(ok,code,detail):
    if not ok:raise AD.Refused(code,detail)
def prepare_live(m,job_set_id,job_ids,*,root,project,adapter,attempt,guard,now_ns,code_only=True):
    """A future approved reservation can consume this exact authorization.
    There is no caller-supplied production witness or eligibility flag.
    """
    if code_only is not False:return blocked('CODE_ONLY','owner has not authorized live drawing or a provider call')
    try:
        from gateset import witness
        from assets import design_dispatch as DD
        from policy import POLICY
        m=Manifest(m.path,project=m.project,trust=m.trust);A=m.d['artifacts'];q=AD._loose(guard.get('request'))
        check(isinstance(q,dict) and isinstance(q.get('scope'),dict),'BAD_PROVIDER','exact signed provider request missing')
        a=A.get(job_set_id);check(a and a['kind'] in AS.JOB_KINDS and a.get('draft') is False,'DRAFT','live authorization requires a typed nondiagnostic art work order')
        is_design=a['kind']==DD.JOB_KIND;WOR=DD if is_design else PC
        s=q['scope'];check(s.get('operation')==OPERATION and s.get('project')==m.project and
            s.get('role')==(DD.ROLE if is_design else AD.ROLE) and s.get('stage')==(DD.STAGE if is_design else AD.STAGE),'BAD_SCOPE','provider scope is not the exact current work-order drawing role')
        check(adapter not in ('dry_run','not_enrolled') and AD.ident(adapter),'BAD_ADAPTER','dry-run or unenrolled plan cannot authorize a live reservation')
        want=dict(provider=s['provider'],model=s['model'],version=s['executable_version'],adapter=adapter,
            scope_sha256=GUARD.digest(s),ceiling_micro=q['quote_micro'],attempt=attempt,executable_sha256=s['executable_sha256'])
        reasons,F=WOR.standing(m,job_set_id,root,project,job_ids,want)
        check(not reasons,'ART_SCOPE','; '.join(x['code']+': '+x['detail'] for x in reasons))
        claim=None
        if is_design:
            from world import environment_art_partition as EPART
            claim=EPART.claim_current(m,job_set_id,job_ids,F['jobs'])
        check(not a.get('draft'),'DRAFT','diagnostic work order cannot become production authorization')
        check(m.source_ok(),'SOURCE_NOT_PERMITTED','current exact source permission required')
        # All independent ancestors, including guard-only dependencies, must
        # have their full applicable current verdicts, not just be intact.
        deps=[p['id'] for p in dependency_refs(a)]
        problems=m.problems(deps,POLICY)+m.unwitnessed(deps,POLICY,witness(m))
        check(not problems,'UPSTREAM_BLOCKED','; '.join(p['code']+': '+p['detail'] for p in problems))
        # The work-order technical approval itself must run in this process.
        # Owner art-dispatch approval is a separate exact scope checked by AD.
        job_gate=DD.GATE if is_design else 'cel-jobs';job_rule='DAJ-01' if is_design else 'CELR-01'
        rv=POLICY['gates'].get(a['kind'],{}).get(job_gate)
        from gateset import witness_rows
        live=witness_rows(m,job_set_id,a['version'],a['fp'],job_gate,rv) if rv else None
        check(bool(live) and not any(f['verdict']=='FAIL' for f in live) and
              any(f['rule']==job_rule and f['verdict']=='PASS' and f.get('evidence',{}).get('kind')=='measured' for f in live),
              'WORK_ORDER_UNCHECKED','exact current independently derived technical job-set witness required')
        # No silent bypass of future/unknown job-set gates. Only the explicit
        # owner authorization and technical work-order checks may govern this
        # pre-art stage; artistic return checks belong to downstream artifacts.
        if is_design:
            check(POLICY['gates'][a['kind']].get(AD.AUTH_GATE)==AD.AUTH_RULES and POLICY['human'].get(AD.AUTH_GATE)=='owner','ART_GATE_MISSING','exact design owner authorization policy is not connected')
        else:
            check(PC.dispatch_policy(POLICY) and F['jobs'] and all(j['disposition']=='PAINT_CANDIDATE' for j in F['jobs']) and any(f['rule']=='PCR-06' and f['verdict']=='PASS' and f.get('evidence',{}).get('kind')=='measured' for f in live),'ART_GATE_MISSING','exact current conditional paint-owner dispatch proof required; no transparent-only provider action')
            owner=PC.dispatch_scope(m,a,PC.CEL.read(m.file(job_set_id)))
            check(owner is not None and owner['event']==F['auth']['event'],'ART_SCOPE','current signed paint owner dispatch decision changed')
        check(not m.problems([job_set_id],POLICY),'WORK_ORDER_BLOCKED','job set still has unresolved or diagnostic-only gates')
        direct=sorted([F['job_set']['id']]+[p['id'] for p in F['inputs']])
        check(sorted(r['id'] for r in s['source_refs'])==direct,'PROVIDER_SCOPE','provider may see only exact approved selected job/source scope')
        key=AD.work_key(m.project,F['job_set'],job_ids,F['closure_sha256'],want['scope_sha256'],adapter)
        check(q['attempt_id']==AD.attempt_id(key,attempt),'REPLAY','provider request belongs to another work or attempt')
        docs=[AD._loose(guard.get(k)) for k in ('budget','preflight','readiness','ledger')]
        ids=AD._refs_named(q,*docs)|set(F['records'])
        current=[AD.ref(A[i]) for i in sorted(ids) if i in A and not AD.identity(m,i)]
        dec=GUARD.evaluate(*[guard[k] for k in ('request','budget','preflight','readiness','ledger')],guard['pins'],current,
                           now_ns=now_ns,code_only=False)
        check(dec.get('status')=='ELIGIBLE_TO_RESERVE' and dec.get('may_reserve') is True and dec.get('fixture') is False and
              dec.get('provider_invoked') is False,'PROVIDER_GUARD',str(dec.get('detail',dec.get('status'))))
        check(dec['request_sha256']==guard['pins']['request'] and dec['scope_sha256']==GUARD.digest(s) and
              dec['reservation']['reserved_micro']==q['quote_micro'],'BUDGET','provider decision was for another exact attempt')
        # Independent byte readback of the exact signed executable and fixed
        # declarative command, not a CLI-help/login assertion. This is also
        # rerun by the durable store before reservation and BEGIN.
        from studio.provider_executor_preflight import verify as executor_preflight
        EP=executor_preflight(m,s,adapter=adapter)
        check(EP['verified'] is True and EP['scope_sha256']==dec['scope_sha256'] and EP['may_launch'] is False,
              'EXECUTOR_PREFLIGHT','actual executable/command readback did not match the signed scope')
        auth=dict(format=RULES,version=RULES,project=m.project,issued_ns=now_ns,job_set=F['job_set'],jobs=sorted(job_ids),inputs=F['inputs'],
              closure_sha256=F['closure_sha256'],provider_request_sha256=guard['pins']['request'],scope_sha256=dec['scope_sha256'],
              budget={'id':dec['budget_id'],'version':dec['budget_version'],'sha256':dec['budget_sha256'],
                      'preflight_sha256':dec['preflight_sha256'],'readiness_sha256':dec['readiness_sha256'],
                      'signed_events':dec['signed_events'],'trust_sha256':dec['trust_sha256']},
              reservation=dec['reservation'],owner_art_event=F['auth']['event'],source_event=F['source']['event'],
              executable_sha256=s['executable_sha256'],command_sha256=s['command_sha256'],adapter=adapter,
              may_launch=False,provider_invoked=False)
        if claim is not None:auth['work_claims']=claim
        auth['authorization_sha256']=AD.digest(auth)
        # Re-read at the boundary. Actual store performs CAS and repeats the
        # exact guard under lock; an authorization alone never starts work.
        current_manifest=Manifest(m.path,project=m.project,trust=m.trust)
        check(current_manifest.source_ok() and PC.closure_digest(current_manifest,job_set_id)==F['closure_sha256'],
              'STALE_INPUT','source or work order changed during preparation')
        return dict(format='art-execution-result-1',status='ELIGIBLE_TO_RESERVE',code=None,detail='exact current authority; durable reservation still required',
                    authorization=auth,may_launch=False,provider_invoked=False)
    except AD.Refused as e:return blocked(e.code,e)
    except (ValueError,KeyError,TypeError,AttributeError,OSError,SystemExit) as e:return blocked('INVALID',e)

def launch(authorization,*,m=None,head=None,attempt_id=None,guard=None,root=None,project=None,code_only=True):
    """Invoke only the shipped enrolled fixed supervisor on an already durable
    exact reservation; default code-only never calls any provider. The registry
    is intentionally empty until the owner approves a real isolated executor.
    """
    adapter=authorization.get('adapter') if isinstance(authorization,dict) else None
    if adapter not in EXECUTOR_ENROLLED:return blocked('EXECUTOR_NOT_ENROLLED','no approved isolated live art executor is enrolled; no provider call occurred')
    if code_only is not False:return blocked('CODE_ONLY','owner has not authorized live drawing or a provider call')
    if m is None or not GUARD.hash_ok(head) or not AD.ident(attempt_id) or type(guard) is not dict or root is None or type(project) is not dict:
        return blocked('RESERVATION_REQUIRED','exact persisted manifest, head, attempt, guard and project required')
    from studio.art_transport import dispatch
    return dispatch(m,head,attempt_id,authorization,guard,root=root,project=project,code_only=False)

# Independent actual signed/durable runtime evidence, not an executor. Calls
# remain fail-closed until a real isolated backend is explicitly enrolled.
def verify_terminal_charge(m,authorization,proof,*,runtime=None):
    from studio.art_terminal_verifier import verify_terminal_charge as verify
    return verify(m,authorization,proof,runtime=runtime)

def verify_terminal_delivery(m,authorization,delivery,settled):
    from studio.art_terminal_verifier import verify_terminal_delivery as verify
    return verify(m,authorization,delivery,settled)

def verify_raw_delivery(c,job,authorization,terminal,charge,measurement):
    from studio.art_terminal_verifier import verify_raw_delivery as verify
    return verify(c,job,authorization,terminal,charge,measurement)

LIVE_RULE='art-live-authority-1'
GUARD_KINDS={'request':'provider-request','budget':'provider-budget','preflight':'provider-preflight','readiness':'provider-readiness','ledger':'provider-ledger'}

def authorization_gate(c):
    """Independent on-record work-order authorization, not provider activity.
    A valid signed budget alone cannot accept a live auth: exact guard docs,
    actual immutable executable/command and enrolled isolation must all stand.
    Unenrolled/unknown execution is a hard FAIL, not a waivable review.
    """
    a=c.m.d['artifacts'].get(c.id,{})
    def result(v,why):
        return [dict(rule='AEA-01',verdict=v,entity=c.id,unit='authorization',shot='all',frames=None,
            units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:350],
            expected='exact rederived current signed work and isolated enrolled provider authority; no dispatch',
            evidence=dict(kind='measured',source='current selected authorization and independent signed source, guard, executable and isolation',checker='finish/art_execution.py',checker_version=LIVE_RULE,artifact=c.id,sha256=a.get('sha256'),version=a.get('version'),fingerprint=a.get('fp')))]
    try:
        from assets import pack_gate as PG
        from studio import art_executor_runtime as RT
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PG._closure(m,c.id,PG._declared(c));p,a=rec[c.id]
        check(a['kind']=='art-execution-authorization' and a.get('draft') is False and p==Path(c.file).resolve(),'AUTH_SCOPE','not an exact production authorization')
        x=GUARD.parse(p.read_bytes(),a['sha256'],'authorization');AS.check(x)
        check(x['project']==m.project,'AUTH_SCOPE','foreign project')
        parents=[rec[r['id']][1] for r in a['parents'] if rec[r['id']][1]['kind']!='code'];by={z['kind']:z for z in parents}
        check(len(parents)==len(by) and set(by)==set(GUARD_KINDS.values())|{x['job_set']['kind']},'GUARD_SCOPE','exact selected job and five provider guard document roles required')
        check(PC.pin(by[x['job_set']['kind']])==x['job_set'],'AUTH_SCOPE','wrong selected production work order')
        raw={k:rec[by[v]['id']][0].read_bytes() for k,v in GUARD_KINDS.items()};pins={k:by[v]['sha256'] for k,v in GUARD_KINDS.items()}
        check(all(AD.digest(GUARD.parse(raw[k],pins[k],k)) for k in raw),'GUARD_SCOPE','guard document not exact')
        check(pins['request']==x['provider_request_sha256'],'GUARD_SCOPE','original request differs')
        # The shipped boundary rechecks current source, owner, technical
        # work-order and guard docs at their original reserved decision time.
        n=int(x['reservation']['attempt_id'].rsplit('-',1)[-1]);guard=dict(raw,pins=pins)
        prepared=prepare_live(m,x['job_set']['id'],x['jobs'],root=c.root,project=c.project,adapter=x['adapter'],attempt=n,guard=guard,now_ns=x['issued_ns'],code_only=False)
        check(prepared.get('status')=='ELIGIBLE_TO_RESERVE' and prepared.get('authorization')==x,'AUTH_REDERIVE','current exact live work order did not rederive: '+str(prepared.get('code')))
        entry=EXECUTOR_ENROLLED.get(x['adapter']);check(type(entry) is dict and set(entry)=={'identity','backend'},'EXECUTOR_NOT_ENROLLED','no actual independently enrolled isolated live executor')
        RT.backend_scope(m,x,entry['identity'],'live')
        check(PG._closure(Manifest(m.path,project=m.project,trust=m.trust),c.id,PG._declared(c))==rec,'STALE_INPUT','authority dependency changed during check')
        return result('PASS','current exact authorized job and independently enrolled isolated executor; still requires durable reservation/BEGIN')
    except (Exception,SystemExit) as e:return result('FAIL',e)

# This runner mode checks eligibility only. The store remains the sole
# reservation boundary and the isolated supervisor is the only launcher.
MODE = 'provider-eligibility'
KIND = 'art-execution-authorization'
WORKER = 'finish/art_execution.py'
RECEIPT = MODE+'-1'


def lane(role):
    key,sep,actor = role.partition('@')
    if ((key in ('design-authorization','component-authorization') and sep and actor)
            or (key in ('art-authorization','environment-authorization','scene-design-authorization') and not sep)):
        return key.removesuffix('authorization')+'provider-request'+sep+actor


def dg_declaration(mode,sid,params):
    from studio import provider_request_stage as PR, role_output as RO
    PR.need(mode==MODE and type(params) is dict and set(params)=={'request_role','request_id'}
            and GUARD.ident(params['request_id'])
            and sid==MODE+'-'+GUARD.digest(params)[:24],'one eligibility output per request required')
    o = dict(id=sid,kind=KIND,path=RO.scoped(sid,KIND+'.json'),**params)
    return WORKER,PR.profile(o['request_role']).department,[o]


def proposal(request,docs):
    from studio import provider_request_stage as PR
    PR.validate_stage(request)
    q, = request['makes']
    params = dict(request_role=q['role'],request_id=q['id'])
    sid = MODE+'-'+GUARD.digest(params)[:24]
    PR.need(len(docs)==4 and all(s['makes'][0]['kind']==k and s['makes'][0]['request_role']==q['role']
            and s['inputs'][0]==q['id'] and s['needs'][0]==request['id']
            for s,k in zip(docs,list(GUARD_KINDS.values())[1:])), 'wrong request, document family or order')
    return dict(id=sid,mode=MODE,params=params,
                needs=[request['needs'][0],request['id'],*[s['id'] for s in docs]],
                inputs=[request['inputs'][0],q['id'],*[s['makes'][0]['id'] for s in docs]])


def validate_stage(st):
    from studio import provider_request_stage as PR
    o, = st['makes']
    params = {k:o[k] for k in ('request_role','request_id')}
    worker,dept,outputs = dg_declaration(MODE,st['id'],params)
    PR.need(st['makes']==outputs and st['department']==dept and st['run']==['{py}',worker,MODE]
            and set(st)<={'id','department','run','cwd','diagnostic','needs','inputs','guard_inputs','makes','retries'}
            and st.get('diagnostic',False) is False and st.get('cwd','.')=='.' and st.get('guard_inputs',[])==[]
            and all(type(st[k]) is list and len(st[k])==len(set(st[k]))==6 and st['id'] not in st[k]
                    for k in ('needs','inputs')) and st['inputs'][1]==o['request_id'],
            'one ordinary job and its exact five guard documents required')
    return MODE


def validate_inputs(st,stages,chosen,home,*,signed=None):
    from studio import provider_request_stage as PR, provider_position as PP
    from studio import provider_preflight_stage as PF, provider_readiness_stage as RD
    validate_stage(st)
    seq = list(stages.values()) if isinstance(stages,dict) else stages
    by = {s['id']:s for s in seq}
    PR.need(len(by)==len(seq) and by.get(st['id'],st)==st and list(chosen)==st['inputs']
            and set(st['needs'])<=by.keys(),'foreign eligibility stage or inputs')
    job,request,budget,flight,ready,ledger = [by[i] for i in st['needs']]
    q = proposal(request,[budget,flight,ready,ledger])
    PR.need(all(st[k]==q[k] for k in ('id','needs','inputs'))
            and st['makes']==dg_declaration(MODE,q['id'],q['params'])[2]
            and not any(s['id']!=st['id'] and st['inputs'][1] in s.get('inputs',())
                        and any(z['kind']==KIND for z in s.get('makes',[])) for s in seq),
            'swapped, duplicate or mixed eligibility declaration')
    PR._inspect(request,by,request['inputs'],home,signed=signed)
    PP.check(PP.proposal(request,PP.BUDGET),budget)
    PP.check(PP.proposal(request,PP.LEDGER,budget),ledger)
    PR.need(PF._parents(flight,by,flight['inputs'])==request==RD._chain(ready,by,ready['inputs']),
            'different request behind observations or readiness')
    return True


def _batch(requests,keys,mapped,graph):
    from studio import provider_request_stage as PR
    by = graph[0]
    PR.need(requests and len(requests)==len(set(requests)) and all(
        len(mapped[k])==len(requests) for k in keys),'missing or duplicate current signed guard')
    return [proposal(by[sid],[by[mapped[k][n]] for k in keys]) for n,sid in enumerate(requests)]


def _groups(req,bound,graph,scope):
    from studio import provider_readiness_stage as RD, provider_request_stage as PR
    mapped = RD._bindings(req,bound,graph,scope)
    groups = {}
    for name,r in req.items():
        if r.kinds!=((PR.KIND,1),):
            continue
        key = name.replace('-provider-request','-authorization',1)
        docs = [name.replace('-provider-request','-'+k,1) for k in ('budget','preflight','readiness','ledger')]
        pr = PR.profile(name)
        if name==RD.AUX:
            ids = [sid for sid,s in graph[0].items() if any(o['kind']==KIND and o.get('request_role')==name
                   for o in s.get('makes',()))]
            PR.need(key not in mapped and len(ids)<=1 and set(ids)<=set((scope or {}).get('auxiliary',())),
                    'hidden or duplicate shared eligibility declaration')
            if ids:
                mapped[key]=ids
        else:
            rule = req[key]
            PR.need(rule.workers==(WORKER,) and rule.kinds==((KIND,1),) and rule.many
                    and rule.direct==(() if name=='environment-provider-request' else (pr.job,))
                    and set(rule.any_direct)==({name,*docs,pr.job}-set(rule.direct))
                    and rule.any_ancestors==(RD.roles(name)[0],)
                    and dict(rule.exact_parent_kinds)==dict.fromkeys((pr.kind,*GUARD_KINDS.values()),1),
                    'changed authorization contract')
        groups[key]=(pr.job,name,docs)
    return mapped,groups


def faults(req,bound,graph,home,*,scope=None):
    from studio import provider_request_stage as PR, run as RUN
    by,seen = graph[0],set()
    try:
        mapped,groups = _groups(req,bound,graph,scope)
        for key,(job,name,docs) in groups.items():
            if key not in mapped:
                continue
            batch = _batch(mapped[name],docs,mapped,graph)
            PR.need(mapped[key]==[q['id'] for q in batch] and
                    [q['needs'][0] for q in batch]==mapped[job], 'wrong eligibility job order')
            for q in batch:
                i = q['id']
                PR.need(i not in seen and validate_inputs(by[i],by,graph[4][i],home),'reused authorization')
                seen.add(i)
    except (ValueError,IndexError,KeyError,AttributeError,TypeError,RUN.Invalid):
        yield MODE,'missing or substituted job, request, eligibility or signed guard'
    for sid,st in by.items():
        if sid not in seen and (st.get('kind')==KIND or any(o['kind']==KIND for o in st.get('makes',()))):
            yield MODE,'unbound eligibility declaration '+sid


def enrich(project,scope,req,bound,graph,home,rows,*,manifest=None):
    from studio import production_contract as C, provider_readiness_stage as RD, run as RUN
    from studio import provider_stage_requests as PS, department_graph as DG
    for _,why in faults(req,bound,graph,home,scope=scope):
        raise C.ContractError(why)
    mapped,groups = _groups(req,bound,graph,scope)
    offered = {r['role']:r for r in rows}
    for key,(job,name,docs) in groups.items():
        if key in mapped or (key not in offered and name!=RD.AUX):
            continue
        if name==RD.AUX:
            blocker,detail=PS.HOLDS[KIND]
            item=dict(role=key,department=req[name].department,auxiliary=True,
                      status='EXACT_DECLARATION_HELD',proposal=None,blocker=blocker,detail=detail,
                      execution_authorized=False,provider_authorized=False,media_authorized=False,
                      production_release=False)
            rows.append(item)
        else:
            item=offered[key]
        missing = [k for k in (job,name,*docs,RD.roles(name)[0]) if k not in mapped]
        item['missing']=missing
        if missing:
            continue
        batch=_batch(mapped[name],docs,mapped,graph)
        C.need([q['needs'][0] for q in batch]==mapped[job],'wrong current job or batch order')
        result=DG.extend(project,batch,home,render_mode=scope.get('render_mode'))['project']
        stages=result['stages'][len(project['stages']):]
        C.need([s['id'] for s in stages]==[q['id'] for q in batch] and all(
            RUN.coordinator_mode(s)==MODE and not RUN.media_stage(s) for s in stages),
            'wrong eligibility producer')
        if manifest is not None:
            try:
                for st in stages:
                    _authority(manifest,project,st)
            except (ValueError,KeyError,IndexError,TypeError,AttributeError,OSError,RUN.Invalid,SystemExit):
                continue
        item.update(status='DECLARATION_SET_READY_NOT_APPROVED',proposals=batch,
                    binding_stage_ids=[q['id'] for q in batch],
                    detail='Eligibility only. Current approvals and a separate durable reservation required.')
        del item['blocker']
    return rows


def _authority(m,project,st,*,issued=None):
    """Replay only approved inputs. Never reserve, enroll, charge or invoke."""
    import time
    from studio import provider_request_stage as PR, provider_preflight_stage as PF
    from studio import provider_readiness_stage as RD, provider_position as PP
    from studio import signer as SG, lineage as LN
    from finish import art_dispatch_store as STORE
    PR.need(EXECUTOR_ENROLLED and type(m) is Manifest and m.trust==SG.PINNED.resolve()
            and m.project==project['name'] and m.source_ok() and STORE.live_manifest(m).d==m.d,
            'current production trust, source permission and enrolled executor required')
    validate_inputs(st,project['stages'],st['inputs'],None,signed=m.d['source']['scope']['inputs'])
    job,rid,bid,fid,ready,lid=st['inputs']
    records=m.d['artifacts']
    PC.approved(None,m,st['inputs'])
    pre=PR.verified(m,project,rid)
    PR.need(PC.pin(records[job])==pre['job_set'],'wrong work order')
    packet=PP.Q.packet_for(m,pre)
    now=time.time_ns()
    issued=now if issued is None else issued
    PR.need(pre['issued_ns']<=issued<=now,'stale or future decision')
    docs=[GUARD.canon(pre['request']),PP.payload(PP.BUDGET,packet,pre,now),
          GUARD.canon(PF.verified(m,project,fid)),GUARD.canon(RD.verified(m,project,ready)),
          PP.payload(PP.LEDGER,packet,pre,now)]
    by={s['id']:s for s in project['stages']}
    guard=dict(pins={})
    for label,i,sid,raw in zip(GUARD_KINDS,st['inputs'][1:],st['needs'][1:],docs):
        a=records[i]
        p=m.file(i)
        PR.need(a['kind']==GUARD_KINDS[label] and a['draft'] is False
                and p==p.resolve() and p.is_file() and p.stat().st_nlink==1
                and p.stat().st_size==len(raw) and p.read_bytes()==raw
                and a['sha256']==GUARD.sha(raw) and LN.proven(m,i,by[sid]),'wrong or stale '+label)
        guard[label]=raw
        guard['pins'][label]=a['sha256']
    result=prepare_live(m,job,pre['jobs'],root=ROOT,project=project,adapter=pre['adapter'],
                        attempt=pre['attempt'],guard=guard,now_ns=issued,code_only=False)
    PR.need(result['status']=='ELIGIBLE_TO_RESERVE' and result['may_launch'] is False
            and result['provider_invoked'] is False,'exact current authorization required')
    auth=result['authorization']
    AS.check(auth,expected_kind=records[job]['kind'])
    PR.need(RD.check_readiness(m,project,GUARD.parse(guard['readiness'],guard['pins']['readiness'],'readiness'),
                               rid,auth)==ready and time.time_ns()<auth['reservation']['deadline_ns']
            and STORE.live_manifest(m).d==m.d and m.source_ok(),'stale eligibility evidence')
    return auth


def _receipt(o,h,selected,guards):
    return dict(format=RECEIPT,mode=MODE,output=dict(o,sha256=h),selected=selected,
                guards=sorted(guards,key=lambda p:p['id']),may_launch=False,
                provider_invoked=False,production_release=False)


def receipt_matches(st,proof,files,inputs,guards):
    from studio import provider_request_stage as PR
    try:
        validate_stage(st)
        o, = st['makes']
        by={p['id']:p for p in inputs}
        ordered=[by[i] for i in st['inputs']]
        h=files[o['path']]['sha256']
        return (len(inputs)==len(ordered) and [p['kind'] for p in ordered]==[
                PR.profile(o['request_role']).kind,*GUARD_KINDS.values()]
                and len({p['id'] for p in inputs+guards})==len(inputs+guards)
                and all(set(p)==set(PR.V.PIN) and GUARD.integer(p['version'],1)
                        and GUARD.hash_ok(p['fp']) and GUARD.hash_ok(p['sha256']) for p in inputs+guards)
                and all(p['kind']=='code' and p['id'].startswith('src:') for p in guards)
                and 'src:'+WORKER in {p['id'] for p in guards} and GUARD.hash_ok(h) and set(files)=={o['path']}
                and GUARD.canon(proof)==GUARD.canon(_receipt(o,h,ordered,guards)))
    except (ValueError,KeyError,TypeError,AttributeError,IndexError):
        return False


def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    """Publish only the verified decision. There is no call to Store.reserve or launch."""
    from studio import provider_request_stage as PR, character_code_guards as CG, signer as SG
    from finish import production_cel_worker as CW
    from motion import worker as W
    PR.need(mode==MODE and Path(root)==ROOT and type(code_only) is bool,'wrong authorization coordinator')
    o = declared
    st, = [s for s in project['stages'] if s.get('makes')==[o]]
    validate_stage(st)
    PR.need(st['inputs']==list(selected),'different selected eligibility inputs')
    if code_only:
        PR.need(output is None,'dry-run eligibility must not write records')
        return dict(mode=MODE,may_launch=False,provider_invoked=False,production_release=False)
    PR.need(type(m) is Manifest and m.trust==SG.PINNED.resolve(),'pinned manifest required')
    stamp=SG.stamp(m.trust)
    worker=CG._worker(st)
    edges={o['id']:(KIND,worker,selected,set(),{})}
    scan,pins,required=CG._scripts(edges,{})
    PR.need(guards and len(guards)==len(set(guards)) and set(guards)==required[worker],
            'missing or foreign authorization implementation guard')
    records=m.d['artifacts']
    CG._match(records,m.root,{},pins,required)
    PC.approved(None,m,guards)
    tmp=CW.attempt_folder(m,output)
    auth=_authority(m,project,st)
    raw=GUARD.canon(auth)
    W.atomic_output(tmp,{o['path']:raw})
    f=tmp/o['path']
    try:
        PR.need(f.resolve()==f and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw)
                and f.read_bytes()==raw==GUARD.canon(_authority(m,project,st,issued=auth['issued_ns']))
                and SG.stamp(m.trust)==stamp,'eligibility or signing authority changed during staging')
        scan.verify()
    except (Exception,SystemExit):
        if f.resolve()==f and f.is_file() and f.stat().st_nlink==1 and f.read_bytes()==raw:
            f.unlink()
        raise
    return _receipt(o,GUARD.sha(raw),[PC.pin(records[i]) for i in selected],[PC.pin(records[i]) for i in guards])
