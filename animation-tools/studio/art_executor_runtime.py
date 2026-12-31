"""Art execution lifecycle contracts; no transport, subprocess or provider call.

BEGIN binds a durable launch intent before an enrolled executor may do anything.
STARTED records independently observed isolated process identity; TERMINAL
requires independent process-group reaping evidence. A crash before either
record leaves the reservation active and unreconciled. No execution authority
is returned by this module; current production executor registry is empty.
"""
from pathlib import Path
from studio import provider_guard as G,manager as M
from finish import art_dispatch as AD
class Refused(ValueError):pass
def need(x,msg):
    if not x:raise Refused(msg)
def exact(o,f):need(type(o) is dict and set(o)==set(f.split()),'inexact runtime evidence schema')
def digest(x):return AD.digest(x)
BACKEND='art-executor-backend-1';BEGIN='art-executor-begin-1';START='art-executor-started-1';TERMINAL='art-executor-terminal-1'
TERMINAL_OUTCOMES=('completed','failed','refused','cap','timeout','unknown')
class FixtureBackend:
    """Explicit simulated evidence verifier. Cannot be selected for live mode."""
    fixture=True
    def __init__(self,identity):self.identity=identity
    def verify_backend(self,m,a,b):return b==self.identity
    def verify_started(self,m,a,b,receipt):return True
    def verify_terminal(self,m,a,b,started,receipt):return True

def registered(m,pin,kind,gate=None,rule=None):
    need(type(pin) is dict and isinstance(pin.get('id'),str),'missing current evidence pin');i=pin['id'];M.read_tree(m,[i]);a=m.d['artifacts'][i];need(AD.ref(a)==pin and a['kind']==kind and not a.get('draft'),'wrong/stale/draft runtime evidence pin')
    if gate:
        v=m.verdict(i,gate,rule);need(v and v['verdict']=='PASS' and v['sha256']==a['sha256'] and not m._signed(v,'reviewer',action='verdict',i=i,gate=gate,rule_version=rule,finding='',decision='PASS',evidence=v['evidence']),'current independent signed reviewer runtime attestation missing')
    return m.file(i)
def backend_scope(m,a,b,mode,fixture_backend=None):
    exact(b,'format adapter executor_id code_sha256 executable_sha256 command_sha256 isolation_sha256 attestation fixture')
    need(b['format']==BACKEND and AD.ident(b['executor_id']) and b['adapter']==a['adapter'] and all(G.hash_ok(b[k]) for k in ('code_sha256','executable_sha256','command_sha256','isolation_sha256')),'foreign executor identity')
    need(b['executable_sha256']==a.get('executable_sha256') and b['command_sha256']==a.get('command_sha256'),'backend executable/command differs from authorization')
    if mode=='fixture':
        need(b['fixture'] is True and isinstance(fixture_backend,FixtureBackend) and b['attestation'] is None and fixture_backend.verify_backend(m,a,b),'not a mock isolated executor');return fixture_backend
    need(mode=='live' and b['fixture'] is False and fixture_backend is None,'fixture/dry-run cannot be a live backend')
    from finish import art_execution as AE
    entry=AE.EXECUTOR_ENROLLED.get(a['adapter']);need(type(entry) is dict and set(entry)=={'identity','backend'} and entry['identity']==b,'no enrolled immutable isolated executor')
    registered(m,b['attestation'],'provider-executor-attestation','executor-isolation','executor-isolation-1')
    # Future explicit enrollment must verify the real current signed isolation
    # proof; presence in the dictionary or a typed claim is never enough.
    verifier=entry['backend'];need(getattr(verifier,'fixture',True) is False and callable(getattr(verifier,'verify_backend',None)) and verifier.verify_backend(m,a,b) is True,'independent enrollment/isolation proof absent');return verifier

def begin_scope(a,b,event,attempt,now,lease):
    need(G.hash_ok(event) and G.hash_ok(lease) and attempt['status']=='reserved' and attempt['started_ns']<=now<attempt['deadline_ns'] and a['reservation']['attempt_id']==attempt['attempt_id'],'reservation expired/not reserved or bad lease')
    return dict(format=BEGIN,authorization_sha256=a['authorization_sha256'],reservation_event_sha256=event,attempt_id=attempt['attempt_id'],backend= b,lease_sha256=lease,started_intent_ns=now,deadline_ns=attempt['deadline_ns'],may_launch=False,provider_invoked=False)

def process_scope(a,begin,p,now):
    exact(p,'format authorization_sha256 attempt_id lease_sha256 backend_sha256 process_id process_group boot_sha256 process_start_ns observed_ns receipt_sha256 receipt isolation_verified')
    need(p['format']==START and p['authorization_sha256']==a['authorization_sha256'] and p['attempt_id']==begin['attempt_id'] and p['lease_sha256']==begin['lease_sha256'] and p['backend_sha256']==digest(begin['backend']) and type(p['process_id']) is int and p['process_id']>0 and type(p['process_group']) is int and p['process_group']>0 and G.hash_ok(p['boot_sha256']) and G.hash_ok(p['receipt_sha256']) and p['isolation_verified'] is True and AD.whole(p['process_start_ns']) and AD.whole(p['observed_ns']) and begin['started_intent_ns']<=p['process_start_ns']<=p['observed_ns']<=now and p['process_start_ns']<begin['deadline_ns'],'process witness wrong attempt/lease/time/isolation')
    return p

def terminal_scope(a,begin,started,p,now):
    exact(p,'format authorization_sha256 attempt_id lease_sha256 backend_sha256 process_sha256 outcome observed_ns receipt_sha256 receipt group_reaped independent_reconciliation')
    need(p['format']==TERMINAL and p['authorization_sha256']==a['authorization_sha256'] and p['attempt_id']==begin['attempt_id'] and p['lease_sha256']==begin['lease_sha256'] and p['backend_sha256']==digest(begin['backend']) and p['process_sha256']==(digest(started) if started else None) and p['outcome'] in TERMINAL_OUTCOMES and G.hash_ok(p['receipt_sha256']) and AD.whole(p['observed_ns']) and (started['observed_ns'] if started else begin['started_intent_ns'])<=p['observed_ns']<=now and type(p['group_reaped']) is bool and type(p['independent_reconciliation']) is bool,'terminal process/receipt scope mismatch')
    # No start witness, timeout or cap needs explicit independent reconciliation.
    # A report of unknown or an unreaped group is never terminal settlement.
    if p['outcome']=='unknown' or not p['group_reaped']:return False
    need(started is not None or p['independent_reconciliation'],'no observed process; exact independent no-launch/reconciliation proof required')
    need(p['outcome'] not in ('cap','timeout') or p['independent_reconciliation'],'cap/timeout must reconcile independently')
    need(p['outcome']!='completed' or started is not None,'cannot complete a process never independently observed')
    return True

def receipt_scope(m,p,mode,kind,gate,rule):
    if mode=='fixture':need(p['receipt'] is None,'fixture cannot masquerade as registered live receipt');return
    need(mode=='live' and type(p['receipt']) is dict and p['receipt']['sha256']==p['receipt_sha256'],'exact current independent process receipt required')
    registered(m,p['receipt'],kind,gate,rule)
