"""A parallel stage coordinator for studio/run.py, not a second runner.

The runner remains the only manifest, policy, gate, signing and publication
authority. This module schedules independent attempts and holds resource leases.
Adapter contract (all callbacks execute on the coordinator thread):
  snapshot(stage, dependencies) -> Snapshot (exact current closure + code)
  current(stage, snapshot, cached_receipt) -> bool (re-witness real gates/files)
  start(attempt) -> one nonblocking process handle (private stage and inputs);
      only LaunchRejected guarantees no spawned process remains
  poll(handle) -> Completed | None (only terminal after process has been reaped)
  cancel(handle) -> None (must synchronously stop/kill AND reap, else fatal)
  publish(attempt, completed) -> Published (existing manifest transaction;
      revalidate snapshot and deadline/cancellation inside lock, seal atomic outputs,
      run actual gates; only PublishRejected guarantees no record was changed)
  discard(attempt, completed_or_none) -> None (delete unpublished attempt only)
No mutable shared input.json, no OUT-link reads in concurrent workers, no worker
may write manifest or publish. Runner must supply actual snapshot input paths.
A receipt never authorizes spending, media generation, gate waiver or release.
The scheduler cannot infer resource use or enforce a worker's OS sandbox:
a worker is one process handle; adapter must enforce its process-group boundary.
"""
from dataclasses import dataclass, asdict
from pathlib import PurePosixPath
from typing import Any
import hashlib,json,math,re,time,unicodedata,uuid

FORMAT='stage-attempt-1';RECEIPT_FORMAT='stage-schedule-receipt-1'
HEX=re.compile(r'^[0-9a-f]{64}$')
TOKEN=re.compile(r'^[A-Za-z0-9][A-Za-z0-9._ :/-]{0,191}$')

class ScheduleError(ValueError):pass
class LaunchRejected(ScheduleError):
    """Adapter guarantees no process was left running after launch refusal."""
class PublishRejected(ScheduleError):
    """Adapter guarantees rejected before any publication/record change."""
def need(ok,msg):
    if not ok:raise ScheduleError(msg)
def token(x):return isinstance(x,str) and bool(TOKEN.fullmatch(x)) and not any(c in x for c in ('/../','/./','//'))
def sha(x):return isinstance(x,str) and bool(HEX.fullmatch(x))
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def positive(n):return type(n) is int and n>0
def finite_time(n):return type(n) in (float,int) and math.isfinite(n)
def pathkey(p):
    need(isinstance(p,str) and bool(p) and '\\' not in p and ':' not in p,'invalid portable output path')
    q=PurePosixPath(p);need(not q.is_absolute() and p==q.as_posix() and q.parts and all(x not in ('.','..') for x in q.parts),'output path must be canonical relative')
    norm=tuple(unicodedata.normalize('NFKC',x).casefold() for x in q.parts)
    need(all(x not in ('','.','..') and '/' not in x and '\\' not in x and ':' not in x for x in norm),'unsafe normalized output path')
    return norm

@dataclass(frozen=True,order=True)
class Ref:
    id:str
    version:int
    fingerprint:str
    sha256:str
    def __post_init__(self):
        need(token(self.id) and positive(self.version) and sha(self.fingerprint) and sha(self.sha256),'invalid registered artifact reference')
    @classmethod
    def from_dict(cls,d):
        need(isinstance(d,dict) and set(d)=={'id','version','fingerprint','sha256'},'invalid ref fields')
        return cls(**d)

@dataclass(frozen=True)
class Snapshot:
    refs:tuple[Ref,...]
    policy_key:str
    def __post_init__(self):
        need(isinstance(self.refs,tuple) and all(isinstance(x,Ref) for x in self.refs),'snapshot must contain immutable typed refs')
        need(len({x.id for x in self.refs})==len(self.refs),'duplicate snapshot ref')
        need(sha(self.policy_key),'snapshot policy/config/command/code key required')
        object.__setattr__(self,'refs',tuple(sorted(self.refs,key=lambda x:x.id)))
    def by_id(self):return {x.id:x for x in self.refs}
    def record(self):return {'refs':[asdict(x) for x in self.refs],'policy_key':self.policy_key}

@dataclass(frozen=True)
class Output:
    id:str
    path:str
    def __post_init__(self):need(token(self.id),'invalid output id');pathkey(self.path)

@dataclass(frozen=True)
class Stage:
    id:str
    needs:tuple[str,...]
    outputs:tuple[Output,...]
    resources:tuple[tuple[str,int],...]
    definition_sha256:str
    max_attempts:int=2
    timeout:float=3600.
    diagnostic:bool=False
    def __post_init__(self):
        need(token(self.id) and '/' not in self.id and ':' not in self.id,'invalid stage id')
        need(isinstance(self.needs,tuple) and all(token(x) for x in self.needs) and len(set(self.needs))==len(self.needs),'invalid/duplicate dependency')
        need(isinstance(self.outputs,tuple) and self.outputs and all(isinstance(x,Output) for x in self.outputs),'at least one declared output required')
        need(isinstance(self.resources,tuple) and all(isinstance(x,tuple) and len(x)==2 and token(x[0]) and x[0]!='workers' and positive(x[1]) for x in self.resources),'invalid typed resource demand')
        need(len(dict(self.resources))==len(self.resources),'duplicate resource demand')
        need(sha(self.definition_sha256) and positive(self.max_attempts) and self.max_attempts<=16 and finite_time(self.timeout) and self.timeout>0 and type(self.diagnostic) is bool,'bad stage policy')
        object.__setattr__(self,'resources',tuple(sorted(self.resources)))
    def demand(self):return {'workers':1,**dict(self.resources)}
    def record(self):
        return dict(id=self.id,needs=list(self.needs),outputs=[asdict(x) for x in self.outputs],resources=dict(self.resources),definition_sha256=self.definition_sha256,max_attempts=self.max_attempts,timeout=self.timeout,diagnostic=self.diagnostic)

@dataclass(frozen=True)
class Attempt:
    stage:Stage
    id:str
    number:int
    key:str
    snapshot:Snapshot
    started:float
    deadline:float
    def record(self):
        return dict(format=FORMAT,stage=self.stage.id,id=self.id,number=self.number,key=self.key,snapshot=self.snapshot.record(),started=self.started,deadline=self.deadline)

@dataclass(frozen=True)
class Completed:
    ok:bool
    payload:Any=None
    detail:str=''
    def __post_init__(self):need(type(self.ok) is bool and isinstance(self.detail,str),'bad worker completion')

@dataclass(frozen=True)
class Published:
    outputs:tuple[Ref,...]
    blocked:bool=False
    def __post_init__(self):
        need(isinstance(self.outputs,tuple) and all(isinstance(x,Ref) for x in self.outputs) and len({x.id for x in self.outputs})==len(self.outputs),'invalid publisher outputs')
        need(type(self.blocked) is bool,'publisher must declare gate blocking status')
        object.__setattr__(self,'outputs',tuple(sorted(self.outputs,key=lambda x:x.id)))

@dataclass(frozen=True)
class Receipt:
    stage:str
    key:str
    attempt:str
    number:int
    snapshot:Snapshot
    outputs:tuple[Ref,...]
    blocked:bool
    def __post_init__(self):
        need(token(self.stage) and token(self.attempt) and sha(self.key) and positive(self.number) and isinstance(self.snapshot,Snapshot),'invalid schedule receipt')
        p=Published(self.outputs,self.blocked);object.__setattr__(self,'outputs',p.outputs)
    def record(self):
        return dict(format=RECEIPT_FORMAT,stage=self.stage,key=self.key,attempt=self.attempt,number=self.number,snapshot=self.snapshot.record(),outputs=[asdict(x) for x in self.outputs],blocked=self.blocked)
    @classmethod
    def from_dict(cls,d):
        need(isinstance(d,dict) and set(d)=={'format','stage','key','attempt','number','snapshot','outputs','blocked'} and d['format']==RECEIPT_FORMAT,'bad receipt schema')
        s=d['snapshot'];need(isinstance(s,dict) and set(s)=={'refs','policy_key'},'bad receipt snapshot')
        return cls(d['stage'],d['key'],d['attempt'],d['number'],Snapshot(tuple(Ref.from_dict(x) for x in s['refs']),s['policy_key']),tuple(Ref.from_dict(x) for x in d['outputs']),d['blocked'])

def validate(stages,quotas):
    need(isinstance(stages,(list,tuple)) and len(stages)>0 and all(isinstance(s,Stage) for s in stages),'typed stage list required')
    need(isinstance(quotas,dict) and positive(quotas.get('workers')) and all(token(k) and positive(v) for k,v in quotas.items()),'positive explicit resource quotas required')
    by={s.id:s for s in stages};need(len(by)==len(stages) and len({unicodedata.normalize('NFKC',s.id).casefold() for s in stages})==len(stages),'duplicate/colliding stage id')
    seenids=set();paths={}
    for s in stages:
        need(all(x in by and x!=s.id for x in s.needs),'unknown or self dependency of '+s.id)
        for k,v in s.demand().items():need(k in quotas and v<=quotas[k],f'{s.id}: resource {k} exceeds quota or has no authorized quota')
        for o in s.outputs:
            oid=unicodedata.normalize('NFKC',o.id).casefold();need(oid not in seenids,'conflicting output artifact '+o.id);seenids.add(oid)
            p=pathkey(o.path);need(not any(p[:len(q)]==q or q[:len(p)]==p for q in paths),'conflicting output path '+o.path);paths[p]=s.id
    closure={};visiting=set()
    def visit(i):
        if i in closure:return closure[i]
        need(i not in visiting,'dependency cycle at '+i);visiting.add(i);out=set()
        for d in by[i].needs:out.add(d);out.update(visit(d))
        visiting.remove(i);closure[i]=frozenset(out);return closure[i]
    for i in by:visit(i)
    return by,closure

def key(s,snap):return digest({'stage':s.record(),'snapshot':snap.record()})
def check_snapshot(s,snap,dependencies):
    need(isinstance(snap,Snapshot),'adapter must supply exact typed snapshot')
    got=snap.by_id()
    for d in dependencies.values():
        need(isinstance(d,Receipt),'dependency lacks exact receipt')
        for r in d.outputs:need(got.get(r.id)==r,'dependency changed or absent in closure: '+r.id)
        for r in d.snapshot.refs:need(got.get(r.id)==r,'transitive dependency changed or absent: '+r.id)
    return snap

class Scheduler:
    """One coordinator; callbacks serial, independent workers may overlap.

    No sleeping for a retry while other stages are ready. Deadline/cancellation
    explicitly stop running workers and never publish results received afterward.
    Receipt cache is advisory and requires exact current adapter verification.
    """
    def __init__(self,stages,quotas,adapter,*,clock=time.monotonic,sleep=time.sleep,poll_interval=.05,retry_base=.2,retry_max=5.):
        self.by,self.closure=validate(stages,quotas);self.quotas=dict(quotas);self.adapter=adapter
        need(finite_time(poll_interval) and poll_interval>0 and finite_time(retry_base) and retry_base>=0 and finite_time(retry_max) and retry_max>=retry_base,'invalid scheduler cadence')
        self.clock=clock;self.sleep=sleep;self.poll_interval=poll_interval;self.retry_base=retry_base;self.retry_max=retry_max
    def run(self,*,resume=(),budget_seconds=None,cancelled=lambda:False):
        need(budget_seconds is None or (finite_time(budget_seconds) and budget_seconds>=0),'invalid schedule budget')
        A=self.adapter;start=self.clock();deadline=math.inf if budget_seconds is None else start+budget_seconds
        cache={}
        for r in resume:
            if isinstance(r,dict):r=Receipt.from_dict(r)
            need(isinstance(r,Receipt) and r.stage in self.by and r.stage not in cache,'invalid/duplicate resumed stage')
            cache[r.stage]=r
        states={i:'PENDING' for i in self.by};reason={};receipts={};attempts={i:0 for i in self.by};due={i:start for i in self.by};live={};used={k:0 for k in self.quotas};events=[];fatal=False
        def log(i,state,why=''):
            events.append(dict(stage=i,state=state,at=self.clock()-start,reason=str(why)[:500]))
        def reserve(s,delta):
            for k,v in s.demand().items():
                used[k]+=delta*v;need(0<=used[k]<=self.quotas[k],'resource lease accounting violated')
        def terminal(i,state,why):
            states[i]=state;reason[i]=str(why)[:500];log(i,state,why)
        def deps(i):return {d:receipts[d] for d in sorted(self.closure[i])}
        def snapshot(i):return check_snapshot(self.by[i],A.snapshot(self.by[i],deps(i)),deps(i))
        def stop(i,why):
            nonlocal fatal
            t,h=live[i]
            try:A.cancel(h)  # synchronous stop/reap, must not throw for normal cancellation
            except Exception as e:
                fatal=True;terminal(i,'CANCEL_FAILED',f'{why}; worker not proven reaped: {e}');return False
            live.pop(i);reserve(t.stage,-1)
            try:A.discard(t,None)
            except Exception as e:log(i,'DISCARD_FAILED',e)
            return True
        def retry(i,t,result,why):
            try:A.discard(t,result)
            except Exception as e:log(i,'DISCARD_FAILED',e)
            if attempts[i]>=self.by[i].max_attempts:terminal(i,'FAILED',why)
            else:
                states[i]='PENDING';due[i]=self.clock()+min(self.retry_max,self.retry_base*2**(attempts[i]-1));log(i,'RETRY',why)
        try:
            while True:
                now=self.clock()
                if cancelled() or now>=deadline or fatal:
                    label='CANCELLED' if cancelled() else 'DEADLINE' if now>=deadline else 'ABORTED'
                    for i in list(live):
                        if states[i]=='CANCEL_FAILED':continue
                        if stop(i,label):terminal(i,label,label+' before publication')
                    for i in self.by:
                        if states[i]=='PENDING':terminal(i,label,label+' before dispatch')
                    break
                progressed=False
                for i in list(live):
                    t,h=live[i]
                    if self.clock()>=t.deadline:
                        stop(i,'attempt timeout')
                        # stop already discarded, avoid duplicate discard call
                        if states[i]=='CANCEL_FAILED':break
                        if attempts[i]>=t.stage.max_attempts:terminal(i,'FAILED','attempt timeout')
                        else:states[i]='PENDING';due[i]=self.clock()+min(self.retry_max,self.retry_base*2**(attempts[i]-1));log(i,'RETRY','attempt timeout')
                        progressed=True;continue
                    try:result=A.poll(h);need(result is None or isinstance(result,Completed),'adapter poll must return typed completion or None')
                    except Exception as e:
                        if stop(i,'poll failure'):
                            if attempts[i]>=t.stage.max_attempts:terminal(i,'FAILED',e)
                            else:states[i]='PENDING';due[i]=self.clock()+self.retry_base;log(i,'RETRY',e)
                        progressed=True;continue
                    if result is None:continue
                    live.pop(i);reserve(t.stage,-1);progressed=True
                    # Process was reaped according to adapter contract; no work
                    # may be published after global/attempt deadline/cancellation.
                    if cancelled() or self.clock()>=deadline or self.clock()>=t.deadline:
                        try:A.discard(t,result)
                        except Exception as e:log(i,'DISCARD_FAILED',e)
                        terminal(i,'CANCELLED' if cancelled() else 'DEADLINE','completion after boundary')
                        continue
                    if not result.ok:retry(i,t,result,result.detail or 'worker failed');continue
                    try:
                        current=snapshot(i);need(current==t.snapshot,'exact input snapshot changed while attempt was running')
                    except Exception as e:retry(i,t,result,str(e));continue
                    if cancelled() or self.clock()>=deadline or self.clock()>=t.deadline:
                        try:A.discard(t,result)
                        except Exception as e:log(i,'DISCARD_FAILED',e)
                        terminal(i,'CANCELLED' if cancelled() else 'DEADLINE','boundary reached before publish');continue
                    try:
                        p=A.publish(t,result);need(isinstance(p,Published),'publisher must return typed publication')
                        need(not cancelled() and self.clock()<t.deadline and self.clock()<deadline,'publication acknowledgement crossed stop/deadline boundary; reconcile actual record')
                        need({x.id for x in p.outputs}=={o.id for o in t.stage.outputs},'publisher output set differs from declared stage')
                        r=Receipt(i,t.key,t.id,t.number,t.snapshot,p.outputs,p.blocked or t.stage.diagnostic)
                        receipts[i]=r;terminal(i,'RAN','gate-blocked/draft' if r.blocked else 'published and gated')
                    except PublishRejected as e:retry(i,t,result,str(e))
                    except Exception as e:
                        # An arbitrary publish error may be after an atomic commit.
                        # Never run the same worker again or discard possibly
                        # published output. Next runner must reconcile the record.
                        terminal(i,'PUBLISH_UNCERTAIN',str(e));fatal=True;break
                if fatal:continue
                for i,s in self.by.items():
                    if states[i]!='PENDING':continue
                    bad=[d for d in s.needs if states[d] not in ('PENDING','RUNNING','RAN','CURRENT')]
                    blocked=[d for d in s.needs if d in receipts and receipts[d].blocked and not s.diagnostic]
                    if bad or blocked:terminal(i,'BLOCKED','dependency failed or gate-blocked: '+', '.join(bad+blocked));progressed=True;continue
                    if any(states[d] not in ('RAN','CURRENT') for d in s.needs) or self.clock()<due[i]:continue
                    if any(used[k]+v>self.quotas[k] for k,v in s.demand().items()):continue
                    if cancelled() or self.clock()>=deadline:break
                    try:snap=snapshot(i);k=key(s,snap)
                    except Exception as e:terminal(i,'BLOCKED',e);progressed=True;continue
                    r=cache.pop(i,None)
                    if r is not None:
                        try:
                            if r.key==k and r.snapshot==snap and {x.id for x in r.outputs}=={o.id for o in s.outputs} and (not s.diagnostic or r.blocked) and A.current(s,snap,r) is True:
                                if cancelled() or self.clock()>=deadline:break
                                receipts[i]=r;terminal(i,'CURRENT','exact cached publication reverified');progressed=True;continue
                        except Exception as e:log(i,'CACHE_INVALID',e)
                    if cancelled() or self.clock()>=deadline:break
                    attempts[i]+=1;now=self.clock();t=Attempt(s,uuid.uuid4().hex,attempts[i],k,snap,now,min(now+s.timeout,deadline));reserve(s,1)
                    try:
                        h=A.start(t);need(h is not None,'adapter failed to start one process')
                        if any(h is hh or (type(h) in (int,str) and type(hh) is type(h) and h==hh) for _,hh in live.values()):
                            # Same process handle is ambiguous. Keep its lease and
                            # abort; do not assume two independent launches.
                            terminal(i,'CANCEL_FAILED','duplicate live handle');fatal=True;break
                        live[i]=(t,h);states[i]='RUNNING';log(i,'RUNNING',t.id)
                    except LaunchRejected as e:
                        reserve(s,-1);retry(i,t,None,str(e))
                    except Exception as e:
                        # The adapter may have launched a process before error.
                        # Retain resources, abort and require reconciliation.
                        terminal(i,'LAUNCH_UNCERTAIN',str(e));fatal=True;break
                    progressed=True
                if not live and all(x!='PENDING' for x in states.values()):break
                if not progressed:
                    next_due=min([due[i] for i in self.by if states[i]=='PENDING' and due[i]>self.clock()]+[deadline])
                    wait=min(self.poll_interval,max(0.,next_due-self.clock()))
                    self.sleep(wait if wait>0 else self.poll_interval)
        except (Exception,KeyboardInterrupt) as e:
            fatal=True
            for i in list(live):
                if states[i]=='CANCEL_FAILED':continue
                if stop(i,'coordinator interrupted'):terminal(i,'ABORTED',e)
            for i in self.by:
                if states[i] in ('PENDING','RUNNING'):terminal(i,'ABORTED',e)
        return dict(states=states,reasons=reason,receipts=receipts,attempts=attempts,events=events,elapsed=self.clock()-start,fatal=fatal,held_resources=dict(used))
