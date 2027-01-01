"""Single-attempt isolated art transport supervisor.

No actual backend is enrolled/shipped here; no credential reader, shell or
provider command is run by this module. Future fixed backend integration must
establish actual OS isolation and independently signed runtime attestation. A
durable BEGIN is irreversible launch intent: neither a timeout, process crash
nor a missing started receipt allows another external invocation. All live
routes refuse fixture callbacks and require the pinned enrolled backend.
"""
import contextlib,hashlib,inspect,json,secrets
from pathlib import Path
from studio import provider_guard as G,manager as M,art_executor_runtime as RT,provider_executor_preflight as EP,signer as SG
from finish import art_dispatch as AD,art_dispatch_store as DS
ROOT=Path(__file__).resolve().parents[1]
RULES='art-isolated-transport-2';TICKET='art-transport-ticket-1';HANDSHAKE='art-transport-handshake-1';START_ACK='art-transport-start-ack-1'
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def exact(o,f):need(type(o) is dict and set(o)==set(f.split()),'unexpected transport evidence fields')
def digest(o):return AD.digest(o)
def result(status,detail,*,head=None,attempt=None,lease=None,fixture=False):
    return dict(format='art-transport-result-1',status=status,detail=str(detail)[:300],head=head,attempt_id=attempt,lease_sha256=lease,fixture=fixture,may_launch=False,production_eligible=False,provider_invoked=False if fixture or status=='BLOCKED_BEFORE_BEGIN' else 'NOT_ESTABLISHED')

def selected_code_pins():
    """Exact shipped selected-input packager, independent verifier and
    supervisor; enrolled OS isolation cannot be transferred after changes."""
    files={'selected_packager_sha256':ROOT/'studio/transport_backends/selected_package.py',
           'selected_verifier_sha256':ROOT/'studio/transport_backends/selected_verifier.py',
           'supervisor_sha256':ROOT/'studio/art_transport.py'}
    out={}
    for k,p in files.items():
        need(p.resolve(strict=True)==p and p.is_file() and not p.is_symlink(),'selected-input shipped implementation unavailable')
        out[k]=hashlib.sha256(p.read_bytes()).hexdigest()
    return out

def attestation_shape(att,b,pins):
    exact(att,'format adapter executor_id code_sha256 executable_sha256 command_sha256 isolation_sha256 verifier_code_sha256 selected_packager_sha256 selected_verifier_sha256 supervisor_sha256 verification_scope')
    need(att['format']=='art-isolated-transport-attestation-2' and all(att[k]==b[k] for k in ('adapter','executor_id','code_sha256','executable_sha256','command_sha256','isolation_sha256')) and att['verification_scope']=='INDEPENDENT_SEALED_INPUT_AND_OS_ISOLATION' and G.hash_ok(att['verifier_code_sha256']),'signed independent transport isolation scope differs')
    need(set(pins)=={'selected_packager_sha256','selected_verifier_sha256','supervisor_sha256'} and all(G.hash_ok(v) and att[k]==v for k,v in pins.items()),'signed selected-input implementation changed')
    return att

def backend_source(v,b,m):
    """No arbitrary live backend injected from outside shipped implementation."""
    where=inspect.getsourcefile(type(v));need(isinstance(where,str),'enrolled backend source unavailable');p=Path(where);base=ROOT/'studio'/'transport_backends';need(p.resolve(strict=True)==p and p.is_relative_to(base) and p.is_file() and not p.is_symlink(),'live backend must be fixed shipped transport implementation');need(hashlib.sha256(p.read_bytes()).hexdigest()==b['code_sha256'],'enrolled transport implementation changed')
    for method in ('prepare_fixed','start_fixed','verify_started','verify_terminal'):
        need(callable(getattr(v,method,None)),'fixed isolated transport missing '+method)
    # The launcher cannot certify its own sandbox or sealed input handshake.
    # Independently signed enrollment fixes a DISTINCT shipped verifier.
    ap=RT.registered(m,b['attestation'],'provider-executor-attestation','executor-isolation','executor-isolation-1');att=G.parse(ap.read_bytes(),b['attestation']['sha256'],'transport isolation attestation')
    attestation_shape(att,b,selected_code_pins())
    verifier=getattr(v,'transport_verifier',None);need(verifier is not None and verifier is not v and callable(getattr(verifier,'verify_handshake',None)),'separate independent enrolled handshake verifier missing');loc=inspect.getsourcefile(type(verifier));need(isinstance(loc,str),'independent verifier code unavailable');q=Path(loc);need(q.resolve(strict=True)==q and q.is_relative_to(base) and q!=p and q.is_file() and hashlib.sha256(q.read_bytes()).hexdigest()==att['verifier_code_sha256'],'independent handshake verifier source differs from signed enrollment');return verifier

def enrollment(m,a,mode,fixture_backend=None):
    if mode=='fixture':
        need(isinstance(fixture_backend,MockTransport),'explicit mock transport required');b=fixture_backend.identity;return RT.backend_scope(m,a,b,mode,fixture_backend),b
    need(mode=='live' and fixture_backend is None and m.trust.resolve()==SG.PINNED.resolve(),'fixture trust cannot execute live transport')
    from finish import art_execution as AE
    e=AE.EXECUTOR_ENROLLED.get(a['adapter']);need(type(e) is dict and set(e)=={'identity','backend'},'no enrolled isolated live art transport');b=e['identity'];v=RT.backend_scope(m,a,b,'live');backend_source(v,b,m);return v,b

def guard_current(m,a,l,r,guard,now,*,mode,root,project,test_trust=None):
    """Actual current scope readback, preserving original deadline and exact
    predecessor ledger. Do not evaluate against fake replacement budget rows.
    """
    auth=a['authorization'];need(r==l['rows'][-1] and r['status']=='reserved' and auth['issued_ns']<=now<r['deadline_ns'],'reserved launch deadline/ledger scope no longer current')
    keys=('request','budget','preflight','readiness','ledger');need(set(guard)==set(keys)|{'pins'} and guard['pins']==a['guard_pins'],'guard document identity changed');docs={k:G.parse(guard[k],guard['pins'][k],k) for k in keys};q=docs['request'];scope=q['scope'];need(G.canon(dict(l,rows=l['rows'][:-1]))==guard['ledger'],'reserved predecessor ledger changed')
    ids=AD._refs_named(*docs.values());tree=M.read_tree(m,ids);current=[AD.ref(m.d['artifacts'][i]) for i in sorted(tree)]
    call=G.evaluate_fixture if mode=='fixture' else G.evaluate;kw={'test_trust':test_trust} if mode=='fixture' else {};dec=call(*(guard[k] for k in keys),guard['pins'],current,now_ns=now,code_only=False,**kw);need(dec['status']==('FIXTURE_ELIGIBLE' if mode=='fixture' else 'ELIGIBLE_TO_RESERVE') and dec['provider_invoked'] is False and dec['reservation']['attempt_id']==r['attempt_id'] and dec['reservation']['reserved_micro']==r['reserved_micro'] and dec['scope_sha256']==auth['scope_sha256'],'current provider guard refused: '+str(dec.get('code')))
    need(scope['executable_sha256']==auth['executable_sha256'] and scope['command_sha256']==auth['command_sha256'] and scope['environment']==G.ENV and scope['operation']=='generate-image','foreign command/environment scope')
    if mode=='live':
        from finish import art_execution as AE
        need(Path(root).resolve()==ROOT and type(project) is dict,'foreign code/project context');n=int(r['attempt_id'].rsplit('-',1)[-1]);prepared=AE.prepare_live(m,auth['job_set']['id'],auth['jobs'],root=Path(root),project=project,adapter=auth['adapter'],attempt=n,guard=guard,now_ns=auth['issued_ns'],code_only=False)
        need(prepared.get('status')=='ELIGIBLE_TO_RESERVE' and prepared.get('authorization')==auth,'current source/owner/work authorization changed')
        preflight=EP.verify(m,scope,adapter=auth["adapter"]);need(preflight['verified'] is True and preflight['scope_sha256']==auth['scope_sha256'] and preflight['executable_sha256']==auth['executable_sha256'] and preflight['command_sha256']==auth['command_sha256'] and preflight['may_launch'] is False,'actual binary/command preflight failed')
    else:
        # Fixture data does not establish actual binary or OS isolation.
        preflight=dict(verified=False,scope_sha256=auth['scope_sha256'],executable_sha256=auth['executable_sha256'],command_sha256=auth['command_sha256'],may_launch=False)
    return scope,tree,preflight

def make_ticket(a,b,r,begin,begin_head,scope,preflight,mode):
    auth=a['authorization'];need(begin['authorization_sha256']==auth['authorization_sha256'] and begin['attempt_id']==r['attempt_id'] and begin['backend']==b and begin['reservation_event_sha256']==a['reserve_event'],'durable launch scope differs')
    # Only explicitly selected source refs may be disclosed; guard-only refs
    # are verified locally and remain private. No raw argv or secrets.
    selected=sorted(scope['source_refs'],key=lambda x:x['id']);need(len(selected)==len({x['id'] for x in selected}) and not any(x['draft'] for x in selected),'invalid selected disclosure inventory')
    body=dict(format=TICKET,authorization_sha256=auth['authorization_sha256'],attempt_id=r['attempt_id'],lease_sha256=begin['lease_sha256'],reservation_event_sha256=a['reserve_event'],begin_head_sha256=begin_head,deadline_ns=r['deadline_ns'],backend=b,scope_sha256=auth['scope_sha256'],provider_request_sha256=auth['provider_request_sha256'],command_sha256=auth['command_sha256'],executable_sha256=auth['executable_sha256'],source_refs=selected,source_roster_sha256=digest(selected),guard_pins=a['guard_pins'],environment=G.ENV.copy(),shell=False,fixture=mode=='fixture',actual_binary_verified=preflight['verified'],authority='DURABLE_INTENT_NOT_EXECUTION_PROOF')
    return dict(body,ticket_sha256=digest(body))

def handshake_scope(v,t,h,m,mode):
    exact(h,'format ticket_sha256 attempt_id lease_sha256 source_roster_sha256 backend_sha256 command_sha256 executable_sha256 isolation_sha256 sealed_inputs_sha256 isolated fixture provider_invoked shell')
    need(h['format']==HANDSHAKE and all(h[k]==t[k] for k in ('ticket_sha256','attempt_id','lease_sha256','source_roster_sha256','command_sha256','executable_sha256','fixture')) and h['backend_sha256']==digest(t['backend']) and h['isolation_sha256']==t['backend']['isolation_sha256'] and h['isolated'] is True and h['provider_invoked'] is False and h['shell'] is False and G.hash_ok(h['sealed_inputs_sha256']),'fixed transport handshake differs from exact approved lease/source/command')
    if mode=='fixture':ok=v.verify_handshake(t,h)
    else:ok=backend_source(v,t['backend'],m).verify_handshake(m,t,h)
    need(ok is True,'independent enrolled isolated input/transport witness absent')

def ack_scope(t,ack):
    exact(ack,'format ticket_sha256 attempt_id lease_sha256 fixture state started_evidence')
    need(ack['format']==START_ACK and all(ack[k]==t[k] for k in ('ticket_sha256','attempt_id','lease_sha256','fixture')) and ack['state'] in ('ACKNOWLEDGED','UNKNOWN'),'wrong transport start acknowledgement')
    need(ack['started_evidence'] is None or type(ack['started_evidence']) is dict,'invalid process evidence envelope')

class MockTransport(RT.FixtureBackend):
    """Data-only fixture; reaching start_fixed does not create a process."""
    def __init__(self,identity,*,mode='normal',after_handshake=None):super().__init__(identity);self.mode=mode;self.after_handshake=after_handshake;self.starts=0
    def prepare_fixed(self,t):
        h=dict(format=HANDSHAKE,**{k:t[k] for k in ('ticket_sha256','attempt_id','lease_sha256','source_roster_sha256','command_sha256','executable_sha256','fixture')},backend_sha256=digest(t['backend']),isolation_sha256=t['backend']['isolation_sha256'],sealed_inputs_sha256=digest(t['source_refs']),isolated=True,provider_invoked=False,shell=False)
        if self.mode=='bad-handshake':h['source_roster_sha256']='0'*64
        if self.after_handshake:self.after_handshake()
        return h
    def verify_handshake(self,t,h):return h['sealed_inputs_sha256']==digest(t['source_refs'])
    def start_fixed(self,t,h):
        self.starts+=1
        if self.mode=='crash':raise RuntimeError('synthetic launch response lost')
        e=None
        if self.mode=='normal':
            # Simulated independent process receipt; never used in live mode.
            n=self.now();e=dict(format=RT.START,authorization_sha256=t['authorization_sha256'],attempt_id=t['attempt_id'],lease_sha256=t['lease_sha256'],backend_sha256=digest(t['backend']),process_id=123,process_group=123,boot_sha256='d'*64,process_start_ns=n,observed_ns=n,receipt_sha256='e'*64,receipt=None,isolation_verified=True)
        return dict(format=START_ACK,**{k:t[k] for k in ('ticket_sha256','attempt_id','lease_sha256','fixture')},state='ACKNOWLEDGED' if e else 'UNKNOWN',started_evidence=e)

def _dispatch(store,head,attempt_id,authorization,guard,*,root,project,code_only,fixture_backend=None,test_trust=None):
    mode=store.mode;fixture=mode=='fixture';begun=None;lease=None
    try:
        need(code_only is False and mode in ('live','fixture') and G.hash_ok(head),'code-only/dry-run transport blocked');need(fixture==(test_trust is not None),'fixture/live transport boundary');m=DS.live_manifest(store.m);state=store.snapshot(head);a,l,r=store._runtime_row(state,attempt_id);need(a['authorization']==authorization and a['begin'] is None and a['started'] is None and r['status']=='reserved','stale/already-consumed reservation; never resume a prior BEGIN')
        v,b=enrollment(m,authorization,mode,fixture_backend);lease=secrets.token_hex(32)
        # This exact invocation owns the newly committed BEGIN. If we crash
        # anywhere after it, a subsequent invocation refuses to resume.
        begun=store.begin(head,attempt_id,b,guard,lease_sha256=lease,root=root,project=project,code_only=False,fixture_backend=fixture_backend,test_trust=test_trust)
        with store.lock(),store.m._lock():
            d,s=store._load(begun);m=DS.live_manifest(store.m);a,l,r=store._runtime_row(s,attempt_id);begin=a['begin'];need(begin and begin['lease_sha256']==lease and a['started'] is None and not a['uncertain'],'durable BEGIN changed');now=store.clock();scope,tree,pf=guard_current(m,a,l,r,guard,now,mode=mode,root=root,project=project,test_trust=test_trust);v,b=enrollment(m,authorization,mode,fixture_backend);ticket=make_ticket(a,b,r,begin,begun,scope,pf,mode)
            if fixture:v.now=store.clock
            from studio.transport_backends import selected_package as SP,selected_verifier as SV
            package=contextlib.nullcontext(None) if fixture else SP.live_package(m,store,begun,ticket,guard,root,project)
            with package as sealed:
                hs=v.prepare_fixed(ticket);handshake_scope(v,ticket,hs,m,mode)
                if not fixture:need(hs['sealed_inputs_sha256']==sealed['sealed_inputs_sha256'],'backend handshake does not bind exact independently verified selected bytes')
                # Re-read after handshake. External launch is the *next* action,
                # under both CAS and manifest locks. Actual enrolled backend must
                # verify sealed files/OS isolation and pinned executable on launch.
                fresh=DS.live_manifest(m);t=store.clock();sc2,tr2,pf2=guard_current(fresh,a,l,r,guard,t,mode=mode,root=root,project=project,test_trust=test_trust);need(tree==tr2 and scope==sc2 and pf==pf2 and fresh.d['rev']==m.d['rev'],'selected/guard/executable changed during transport handshake');v2,b2=enrollment(fresh,authorization,mode,fixture_backend);need(v2 is v and b2==b,'enrolled isolation changed before launch');handshake_scope(v2,ticket,hs,fresh,mode);need(store.clock()<r['deadline_ns'],'launch deadline expired')
                if not fixture:
                    path,proof=SP.current_package(ticket);again=SV.verify(fresh,store,begun,ticket,guard,root,project,path)
                    need(proof==sealed==again and hs['sealed_inputs_sha256']==again['sealed_inputs_sha256'],'selected package changed immediately before launch')
                    need(store.clock()<r['deadline_ns'],'launch deadline expired after sealed source replay')
                ack=v.start_fixed(ticket,hs);ack_scope(ticket,ack)
        # Start acknowledgement is not a trusted process witness. Exact
        # independent registered process proof is separately accepted by Store.
        if ack['state']=='ACKNOWLEDGED' and ack['started_evidence'] is not None:
            after=store.record_started(begun,attempt_id,ack['started_evidence'],fixture_backend=fixture_backend)
            return result('STARTED_FIXTURE_ONLY' if fixture else 'STARTED_AWAIT_TERMINAL','exact independent process observation recorded, not return or charge acceptance',head=after,attempt=attempt_id,lease=lease,fixture=fixture)
        return result('START_UNCERTAIN','no independent started witness; retain reservation and reconcile, never retry',head=begun,attempt=attempt_id,lease=lease,fixture=fixture)
    except (Exception,SystemExit) as e:
        return result('START_UNCERTAIN' if begun else 'BLOCKED_BEFORE_BEGIN',e,head=begun or head,attempt=attempt_id,lease=lease,fixture=fixture)

def dispatch(m,head,attempt_id,authorization,guard,*,root,project,code_only=True):
    """Live boundary: no caller-supplied backend, commands or proof callback."""
    if code_only is not False:return result('BLOCKED_BEFORE_BEGIN','owner code-only mode; no provider call',head=head,attempt=attempt_id)
    return _dispatch(DS.Store(m,'live'),head,attempt_id,authorization,guard,root=root,project=project,code_only=False)

def dispatch_fixture(store,head,attempt_id,authorization,guard,*,backend,test_trust):
    """Explicit mock-only test lane; cannot enter live or dry-run journal."""
    need(store.mode=='fixture' and isinstance(backend,MockTransport) and test_trust is not None,'fixture cannot enter live store')
    return _dispatch(store,head,attempt_id,authorization,guard,root=ROOT,project={},code_only=False,fixture_backend=backend,test_trust=test_trust)
