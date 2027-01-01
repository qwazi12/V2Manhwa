"""Private durable art reservation journal; never invokes a provider or renders.

Actual authority is the current signed provider guard PLUS the independent
art_execution.prepare_live boundary; this module only owns atomic recording.
An external durable head pin is required for writes. A same-user replacement
of both journal and the external pin cannot be detected by this file alone.
A reservation is an uncertain external outcome until verified settlement, even
if the process crashed before launch. Never infer a zero charge from a timeout.
"""
import copy,contextlib,fcntl,json,os,stat,tempfile,time
from pathlib import Path
from finish import art_dispatch as AD
from studio import provider_guard as G,manager as M,signer as SG,art_executor_runtime as RT
from studio.manifest import Manifest
FORMAT='private-art-store-1'; AUTH='art-execution-authorization-1'
class Refused(ValueError):pass
def need(x,msg):
    if not x:raise Refused(msg)
def sha(x):return AD.digest(x)
def fields(x,keys):need(type(x) is dict and set(x)==set(keys.split()),'unexpected/missing durable record fields')
def strict(raw):return json.loads(raw,object_pairs_hook=_pairs,parse_constant=lambda x:(_ for _ in ()).throw(Refused('invalid constant')))
def _pairs(rows):
    d={}
    for k,v in rows:
        need(k not in d,'duplicate JSON key');d[k]=v
    return d
def identity(m):
    root=m.root.resolve();rs=root.stat();nonce=m.d.get('scope_id');name=m.d.get('project')
    need(m.path.is_file() and not m.path.is_symlink() and type(nonce) is str and len(nonce)==32 and all(c in '0123456789abcdef' for c in nonce) and AD.ident(name),'invalid persisted manifest identity')
    return dict(project=name,scope_id=nonce,manifest=str(m.path.resolve()),root=str(root),root_dev=rs.st_dev,root_ino=rs.st_ino)
def init_head(identity,mode):return sha([FORMAT,identity,mode])
def live_manifest(m):
    x=Manifest(m.path,project=m.project,trust=m.trust)
    need(identity(x)==identity(m),'foreign/replaced manifest identity');return x
def budget_key(l):return sha({k:l[k] for k in ('project','budget_id','budget_version','budget_sha256','scope_sha256')})
def base_ledger(b,s):return dict(format='provider-ledger-1',project=b['project'],budget_id=b['id'],budget_version=b['version'],budget_sha256=G.digest(b),scope_sha256=G.digest(s),rows=[])
def pending(r):return r['status'] in ('reserved','running')
def digest_terminal(t):return t['receipt_sha256']
def terminal_status(t):return t['outcome'] if t['outcome'] in ('completed','failed','refused') else 'failed'
def work_key(a):
    return sha({k:a.get(k) for k in ('project','job_set','jobs','closure_sha256','scope_sha256','adapter')})
def checked_auth(a):
    need(type(a) is dict and a.get('format')==AUTH and a.get('may_launch') is False and a.get('provider_invoked') is False,'not a reservation-only execution authorization')
    need(a.get('authorization_sha256')==sha({k:v for k,v in a.items() if k!='authorization_sha256'}),'authorization digest mismatch')
    need(AD.whole(a.get('issued_ns')) and type(a.get('reservation')) is dict and AD.whole(a['reservation'].get('deadline_ns')) and a['reservation']['deadline_ns']>a['issued_ns'],'missing/invalid exact authorization issue time')
    need(a.get('adapter') not in (None,'dry_run','not_enrolled') and not a.get('fixture') and isinstance(a.get('job_set'),dict) and type(a.get('jobs')) is list and bool(a['jobs']) and len(a['jobs'])==len(set(a['jobs'])) and all(AD.ident(j) for j in a['jobs']) and G.hash_ok(a.get('closure_sha256')),'dry-run/fixture not an execution authorization or missing exact job scope')
    if 'work_claims' in a:
        from world import environment_art_partition as EPART
        need(a['job_set'].get('kind')=='design-art-job-set','environment claims wrong art job kind')
        EPART.shape(a['work_claims'],a['jobs'])
    return a

def _claim_scan(a,attempts,ledgers):
    if a.get('work_claims') is not None:
        from world import environment_art_partition as EPART
        EPART.check_history_claims(a,attempts,ledgers)

def scan(doc,ident,mode,head=None):
    fields(doc,'format identity mode events head');need(doc['format']==FORMAT and doc['identity']==ident and doc['mode']==mode and type(doc['events']) is list,'foreign store or mode')
    h=init_head(ident,mode);last=-1;ledgers={};attempts={};dry=AD.new_ledger(ident['project'])
    for n,e in enumerate(doc['events'],1):
        fields(e,'seq prev kind time_ns body hash');body=e['body'];need(e['seq']==n and e['prev']==h and AD.whole(e['time_ns']) and e['time_ns']>=last and e['hash']==sha({k:v for k,v in e.items() if k!='hash'}),'journal chain/time mismatch');h=e['hash'];last=e['time_ns']
        if e['kind']=='DRY_RUN':
            need(mode=='dry-run','dry run cannot enter live/fixture store');fields(body,'ledger request audit');q=body['request'];need(q.get('format')==AD.REQUEST and q.get('may_dispatch') is False and q.get('provider_invoked') is False and q.get('provider',{}).get('adapter')=='dry_run','not a dry-run request');new=AD.check_ledger(body['ledger'],ident['project'],body['ledger']['head']);need(new['rows'][:-1]==dry['rows'] and len(new['rows'])==len(dry['rows'])+1,'nonappend dry-run ledger');row=new['rows'][-1];need(row['kind']=='dispatched' and row['adapter']=='dry_run' and row['request_sha256']==sha(q),'dry-run ledger row/request mismatch');dry=new
        elif e['kind']=='RESERVE':
            need(mode in ('live','fixture'),'live reservation cannot enter dry run');fields(body,'authorization provider_ledger budget_key provider_decision issued_decision guard_pins');a=checked_auth(body['authorization']);l=body['provider_ledger'];k=body['budget_key'];d=body['provider_decision'];need(k==budget_key(l) and l['project']==ident['project'] and a['project']==ident['project'] and d['status']==('ELIGIBLE_TO_RESERVE' if mode=='live' else 'FIXTURE_ELIGIBLE') and d['fixture']==(mode=='fixture') and d['may_reserve']==(mode=='live') and d['may_launch'] is False,'invalid provider decision/scope');r=l['rows'][-1];aid=r['attempt_id'];prev=ledgers.get(k,dict(l,rows=[]));need(l['rows'][:-1]==prev['rows'] and aid not in attempts and r['status']=='reserved' and r['charged_micro'] is None and r['charge_basis']=='pending' and r['charge_evidence'] is None and all(r[x]==d['reservation'][x] for x in ('attempt_id','reserved_micro','quota_units','credit_units','ordinal')) and r['deadline_ns']==a['reservation']['deadline_ns']==body['issued_decision']['reservation']['deadline_ns']<=d['reservation']['deadline_ns'] and a['issued_ns']<=r['started_ns']<r['deadline_ns'] and a['reservation']==body['issued_decision']['reservation'] and r['ordinal']==len(l['rows']) and r['started_ns']==e['time_ns'],'reservation transition mismatch');_claim_scan(a,attempts,ledgers);attempts[aid]=dict(key=k,authorization=a,request_sha256=d['request_sha256'],reserve_event=e['hash'],guard_pins=body['guard_pins'],begin=None,started=None,terminal=None,uncertain=False);ledgers[k]=l
        elif e['kind'] in ('BEGIN','STARTED','TERMINAL'):
            need(mode in ('live','fixture'),'runtime transition outside reservation store');fields(body,'attempt_id evidence provider_ledger budget_key');aid=body['attempt_id'];k=body['budget_key'];need(aid in attempts and attempts[aid]['key']==k,'unknown runtime attempt');a=attempts[aid];l=body['provider_ledger'];prev=ledgers[k];need(budget_key(l)==k and len(l['rows'])==len(prev['rows']),'changed runtime ledger scope');rows=copy.deepcopy(prev['rows']);r=next(x for x in rows if x['attempt_id']==aid);need(pending(r) and a['terminal'] is None,'runtime attempt already terminal/settled');x=body['evidence']
            if e['kind']=='BEGIN':
                need(a['begin'] is None and x==RT.begin_scope(a['authorization'],x['backend'],a['reserve_event'],r,e['time_ns'],x['lease_sha256']),'duplicate/invalid begin');a['begin']=x
            elif e['kind']=='STARTED':
                need(a['begin'] is not None and a['started'] is None and not a['uncertain'],'unclaimed or uncertain process start');RT.process_scope(a['authorization'],a['begin'],x,e['time_ns']);need(not any(v['started'] and (v['started']['process_id'],v['started']['boot_sha256'],v['started']['process_start_ns'])==(x['process_id'],x['boot_sha256'],x['process_start_ns']) for v in attempts.values()),'process identity reused');a['started']=x;r['status']='running'
            else:
                need(a['begin'] is not None,'terminal without begin evidence');done=RT.terminal_scope(a['authorization'],a['begin'],a['started'],x,e['time_ns'])
                if done:
                    need(not a['uncertain'] or x['independent_reconciliation'],'uncertain prior observation needs independent reconciliation');a['terminal']=x
                else:a['uncertain']=True
            need(rows==l['rows'],'runtime transition alters another budget row');ledgers[k]=l
        elif e['kind']=='SETTLE':
            need(mode in ('live','fixture'),'dry run cannot settle charges');fields(body,'attempt_id status charge_basis charged_micro charge_evidence provider_ledger budget_key terminal_evidence_sha256');aid=body['attempt_id'];k=body['budget_key'];need(aid in attempts and attempts[aid]['key']==k and k in ledgers,'unknown reservation');l=body['provider_ledger'];prev=ledgers[k];need(budget_key(l)==k and len(l['rows'])==len(prev['rows']),'budget history changed');rows=copy.deepcopy(prev['rows']);r=next(x for x in rows if x['attempt_id']==aid);need(pending(r) and attempts[aid]['terminal'] is not None and body['terminal_evidence_sha256']==digest_terminal(attempts[aid]['terminal']) and terminal_status(attempts[aid]['terminal'])==body['status'] and body['status'] in ('completed','failed','refused') and AD.whole(body['charged_micro']) and body['charged_micro']<=r['reserved_micro'] and body['charge_basis'] in ('provider-ledger','observed-subscription-no-paid') and G.hash_ok(body['terminal_evidence_sha256']),'invalid/nonterminal/unknown settlement');r.update(status=body['status'],charged_micro=body['charged_micro'],charge_basis=body['charge_basis'],charge_evidence=body['charge_evidence']);need(rows==l['rows'],'settlement alters other history');ledgers[k]=l
        else:raise Refused('unknown durable art event')
    need(doc['head']==h and (head is None or head==h),'stale/corrupt journal head');return dict(head=h,last=last,ledgers=ledgers,attempts=attempts,dry=dry)

class Store:
    def __init__(self,m,mode,*,clock=time.time_ns):
        need(mode in ('dry-run','fixture','live'),'invalid art store mode');self.m=m;self.ident=identity(m);self.mode=mode;self.clock=clock
        self.folder=m.root.resolve()/'.private-art-dispatch';self.path=self.folder/(mode+'.json');self.lock_path=self.folder/(mode+'.lock')
    @contextlib.contextmanager
    def lock(self):
        self.folder.mkdir(mode=0o700,exist_ok=True);need(self.folder.resolve()==self.folder and not self.folder.is_symlink() and stat.S_IMODE(self.folder.stat().st_mode)&0o077==0,'unsafe/nonprivate art store directory')
        fd=os.open(self.lock_path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            need(stat.S_ISREG(os.fstat(fd).st_mode) and stat.S_IMODE(os.fstat(fd).st_mode)&0o077==0,'unsafe lock')
            fcntl.flock(fd,fcntl.LOCK_EX);yield
        finally:fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
    def _load(self,head=None):
        need(self.path.is_file() and not self.path.is_symlink() and stat.S_IMODE(self.path.stat().st_mode)&0o077==0,'missing/unsafe private journal');need(identity(live_manifest(self.m))==self.ident,'manifest scope changed')
        d=strict(self.path.read_bytes());return d,scan(d,self.ident,self.mode,head)
    def _write(self,d,*,new=False):
        fd,tmp=tempfile.mkstemp(dir=self.folder,prefix='.journal-');p=Path(tmp)
        try:
            with os.fdopen(fd,'wb') as f:f.write(AD.canon(d));f.flush();os.fsync(f.fileno())
            if new:os.link(p,self.path)
            else:os.replace(p,self.path)
            dd=os.open(self.folder,os.O_RDONLY)
            try:os.fsync(dd)
            finally:os.close(dd)
        finally:p.unlink(missing_ok=True)
    def initialize(self):
        with self.lock():
            need(not self.path.exists(),'cannot replace existing art journal');need(identity(live_manifest(self.m))==self.ident,'manifest scope changed');d=dict(format=FORMAT,identity=self.ident,mode=self.mode,events=[],head=init_head(self.ident,self.mode));self._write(d,new=True);return d['head']
    def snapshot(self,head=None):
        with self.lock():return copy.deepcopy(self._load(head)[1])
    def _append(self,d,s,kind,body,now):
        need(AD.whole(now) and now>=s['last'],'clock rollback');e=dict(seq=len(d['events'])+1,prev=s['head'],kind=kind,time_ns=now,body=copy.deepcopy(body));e['hash']=sha(e);d['events'].append(e);d['head']=e['hash'];scan(d,self.ident,self.mode,d['head']);self._write(d);return d['head']
    def record_dry_run(self,head,result):
        """Only plan records, never provider reservation or receipt authority."""
        need(self.mode=='dry-run' and G.hash_ok(head) and result.get('status')=='DRY_RUN_PLANNED' and result.get('may_dispatch') is False and result.get('provider_invoked') is False,'not an isolated dry-run plan')
        with self.lock():
            d,s=self._load(head);new=result['ledger'];q=result['request'];need(result['request_sha256']==sha(q) and result['ledger_head']==new['head'] and type(result['audit']) is list and len(result['audit'])==1,'bad dry-run result pins');return self._append(d,s,'DRY_RUN',dict(ledger=new,request=q,audit=result['audit']),self.clock())
    def provider_ledger(self,head,budget,scope):
        """Return complete existing ledger for exact budget version/scope."""
        l=base_ledger(budget,scope);need(l['project']==self.ident['project'],'foreign budget project')
        s=self.snapshot(head);return copy.deepcopy(s['ledgers'].get(budget_key(l),l))
    def reserve(self,head,authorization,guard,*,root=None,project=None,verify_authorization=None,code_only=True,test_trust=None):
        """No provider activity. Live mode directly re-runs the shipped
        art_execution.prepare_live (no caller-pluggable authority); fixture
        mode can inject a disposable test-only recheck. Store separately
        re-runs the actual provider guard with the current durable ledger.
        Fixture keys cannot reserve in live mode; fixture store is never usable
        by an execution adapter. External uncertainty never permits retry.
        """
        need(self.mode in ('live','fixture') and G.hash_ok(head) and code_only is False,'reservation denied in code-only/dry-run mode');need((self.mode=='fixture')==(test_trust is not None),'fixture/live trust boundary');a=checked_auth(authorization)
        with self.lock(), self.m._lock():
            d,s=self._load(head);m=live_manifest(self.m);t=self.clock();issued=a['issued_ns'];need(issued<=t<a['reservation']['deadline_ns'],'authorization expired or issued in future')
            if self.mode=='live':
                need(verify_authorization is None and type(project) is dict and root is not None and Path(root).resolve()==Path(__file__).resolve().parents[1],'live authorization uses shipped boundary, not injected callback')
                from finish import art_execution as AE
                # Root's exact actual guard must return the identical authorization
                # at the same decision time; no test callback or plan is authority.
                q0=G.parse(guard['request'],guard['pins']['request'],'request');attempt=int(q0['attempt_id'].rsplit('-',1)[-1]);check=AE.prepare_live(m,a['job_set']['id'],a['jobs'],root=Path(root),project=project,adapter=a['adapter'],attempt=attempt,guard=guard,now_ns=issued,code_only=False)
                need(check.get('status')=='ELIGIBLE_TO_RESERVE' and AD.canon(check.get('authorization'))==AD.canon(a),'live authorization did not rederive exactly')
            else:need(callable(verify_authorization) and AD.canon(verify_authorization(m,a,guard,issued))==AD.canon(a),'fixture authorization did not rederive exactly')
            # Fresh independent current refs, all guarded closure readback. No
            # blindly accepting provider-supplied current snapshot or ledger.
            keys=('request','budget','preflight','readiness','ledger');need(set(guard)==set(keys)|{'pins'} and set(guard['pins'])==set(keys),'exact guard inputs required');docs={k:G.parse(guard[k],guard['pins'][k],k) for k in keys};q=docs['request'];b=docs['budget']['body'];l=base_ledger(b,q['scope']);k=budget_key(l);cur=s['ledgers'].get(k,l);need(G.canon(cur)==guard['ledger'],'provider ledger must equal durable current complete budget ledger')
            need(not any(x['attempt_id']==q['attempt_id'] for ll in s['ledgers'].values() for x in ll['rows']),'duplicate reserved attempt');need(not any((pending(x) and t>=x['deadline_ns']) or x['status'] in ('timeout','cap') for ll in s['ledgers'].values() for x in ll['rows']),'unknown expired attempt needs independent recovery; no retry')
            if a.get('work_claims') is not None:
                from world import environment_art_partition as EPART
                EPART.check_legacy_history(m,a,s['attempts'])
                EPART.check_history_claims(a,s['attempts'],s['ledgers'])
            # Never permit a new budget/scope to bypass an unresolved reservation.
            need(not any(pending(x) for kk,ll in s['ledgers'].items() if kk!=k for x in ll['rows']),'unsettled attempt in another budget/scope')
            for aid,old in s['attempts'].items():
                if work_key(old['authorization'])!=work_key(a):continue
                oldrow=next(x for x in s['ledgers'][old['key']]['rows'] if x['attempt_id']==aid)
                need(oldrow['status'] in ('failed','refused') and old.get('terminal') and old['terminal']['outcome'] not in ('cap','timeout','unknown'),'same work is already reserved, has uncertain outcome, or completed')
            need(not any(pending(x) and (s['attempts'][x['attempt_id']]['started'] is None or s['attempts'][x['attempt_id']]['uncertain']) for ll in s['ledgers'].values() for x in ll['rows']),'prior reservation has no independent started process or uncertain outcome; reconcile first')
            ids=AD._refs_named(*docs.values());refs=M.read_tree(m,ids);current=[AD.ref(m.d['artifacts'][i]) for i in sorted(refs)];call=G.evaluate_fixture if self.mode=='fixture' else G.evaluate;kw={'test_trust':test_trust} if self.mode=='fixture' else {}
            issued_dec=call(*(guard[x] for x in keys),guard['pins'],current,now_ns=issued,code_only=False,**kw)
            dec=call(*(guard[x] for x in keys),guard['pins'],current,now_ns=t,code_only=False,**kw)
            for decision in (issued_dec,dec):need(decision['status']==('FIXTURE_ELIGIBLE' if self.mode=='fixture' else 'ELIGIBLE_TO_RESERVE') and decision['may_reserve']==(self.mode=='live') and decision['may_launch'] is False,'provider guard refused: '+str(decision.get('code')))
            need(a.get('project')==self.ident['project'] and a.get('provider_request_sha256')==dec['request_sha256'] and a.get('scope_sha256')==dec['scope_sha256'] and a.get('reservation')==issued_dec['reservation'] and all(issued_dec['reservation'][x]==dec['reservation'][x] for x in ('attempt_id','ordinal','reserved_micro','quota_units','credit_units')) and issued_dec['reservation']['deadline_ns']<=dec['reservation']['deadline_ns'],'art authorization reservation/scope mismatch')
            if self.mode=='live':
                # Only at the locked pre-reservation boundary. BEGIN and later
                # operations necessarily have a different journal position.
                from studio import provider_request_input as PRI
                selected=[r['id'] for r in q['scope']['source_refs']+q['scope']['execution_refs']]
                body=PRI.verify_guard(m,project,a['job_set']['id'],selected,head,guard['request'],guard['ledger'],b)
                from studio import provider_attestation as PA
                from studio import provider_spending_envelope as E, provider_request_stage as PS
                request_id=PA.check_preflight(m,project,docs['preflight'],guard['pins']['request'])
                need(G.canon(PS.verified(m,project,request_id))==G.canon(body),'published request differs at reservation')
                from studio import provider_preflight_stage as PF
                PF.check_preflight(m,project,request_id,guard['preflight'])
                from studio import provider_readiness_stage as RD
                RD.check_readiness(m,project,docs['readiness'],request_id,a)
                from studio import provider_quote_input as Q
                dec[E.STAMP]=E.at_reservation(m,project,d,s,head,a,guard,body,packet=Q.packet_for(m,body))
            lm=live_manifest(m);need(M.read_tree(lm,ids)==refs and lm.d['rev']==m.d['rev'],'manifest changed before durable reservation');r=dict(issued_dec['reservation'],ordinal=q['ordinal'],status='reserved',started_ns=t,charged_micro=None,charge_basis='pending',charge_evidence=None);new=dict(cur,rows=copy.deepcopy(cur['rows'])+[r]);return self._append(d,s,'RESERVE',dict(authorization=a,provider_ledger=new,budget_key=k,provider_decision=dec,issued_decision=issued_dec,guard_pins=guard['pins']),t)
    def _runtime_row(self,s,attempt_id):
        need(attempt_id in s['attempts'],'unknown runtime reservation');a=s['attempts'][attempt_id];l=s['ledgers'][a['key']];r=next(x for x in l['rows'] if x['attempt_id']==attempt_id);return a,l,r
    def begin(self,head,attempt_id,backend,guard,*,lease_sha256,root=None,project=None,code_only=True,fixture_backend=None,test_trust=None):
        """Durable isolated launch INTENT only, not execution permission. Live
        requires shipped currently enrolled executor and exact current owner,
        source and signed provider guard. Recheck reservation's complete prefix;
        a later reservation must wait until earlier begin is recorded.
        """
        need(self.mode in ('live','fixture') and code_only is False and G.hash_ok(head),'code-only/dry-run begin refused');need((self.mode=='fixture')==(test_trust is not None),'fixture/live runtime boundary')
        with self.lock(),self.m._lock():
            d,s=self._load(head);m=live_manifest(self.m);a,l,r=self._runtime_row(s,attempt_id);auth=a['authorization'];now=self.clock();need(a['begin'] is None and r==l['rows'][-1] and r['status']=='reserved','begin requires current last reserved attempt; earlier lease cannot start after another reservation')
            RT.backend_scope(m,auth,backend,self.mode,fixture_backend)
            need(guard['pins']==a['guard_pins'],'guard source/approval pins changed since reservation');keys=('request','budget','preflight','readiness','ledger');docs={k:G.parse(guard[k],guard['pins'][k],k) for k in keys};prefix=dict(l,rows=l['rows'][:-1]);need(G.canon(prefix)==guard['ledger'],'reservation predecessor ledger changed')
            ids=AD._refs_named(*docs.values());refs=M.read_tree(m,ids);current=[AD.ref(m.d['artifacts'][i]) for i in sorted(refs)]
            if self.mode=='live':
                from finish import art_execution as AE
                need(root is not None and Path(root).resolve()==Path(__file__).resolve().parents[1] and type(project) is dict,'exact project context required');n=int(attempt_id.rsplit('-',1)[-1]);check=AE.prepare_live(m,auth['job_set']['id'],auth['jobs'],root=Path(root),project=project,adapter=auth['adapter'],attempt=n,guard=guard,now_ns=auth['issued_ns'],code_only=False);need(check.get('status')=='ELIGIBLE_TO_RESERVE' and check.get('authorization')==auth,'current live source/owner/authorization changed')
            call=G.evaluate_fixture if self.mode=='fixture' else G.evaluate;kw={'test_trust':test_trust} if self.mode=='fixture' else {};dec=call(*(guard[k] for k in keys),guard['pins'],current,now_ns=now,code_only=False,**kw);need(dec['status']==('FIXTURE_ELIGIBLE' if self.mode=='fixture' else 'ELIGIBLE_TO_RESERVE'),'current provider guard refused begin: '+str(dec.get('code')))
            if self.mode=='live':
                from studio import provider_spending_envelope as E
                E.at_begin(m,project,d,s,head,auth)
            x=RT.begin_scope(auth,backend,a['reserve_event'],r,now,lease_sha256);lm=live_manifest(m);need(M.read_tree(lm,ids)==refs and lm.d['rev']==m.d['rev'],'guard ancestry changed before begin');return self._append(d,s,'BEGIN',dict(attempt_id=attempt_id,evidence=x,provider_ledger=l,budget_key=a['key']),now)
    def record_started(self,head,attempt_id,evidence,*,fixture_backend=None):
        need(self.mode in ('live','fixture') and G.hash_ok(head),'not a runtime store')
        with self.lock(),self.m._lock():
            d,s=self._load(head);m=live_manifest(self.m);a,l,r=self._runtime_row(s,attempt_id);need(a['begin'] is not None and a['started'] is None and a['terminal'] is None and not a['uncertain'],'no unclaimed started process');now=self.clock();b=a['begin']['backend'];v=RT.backend_scope(m,a['authorization'],b,self.mode,fixture_backend);RT.process_scope(a['authorization'],a['begin'],evidence,now);RT.receipt_scope(m,evidence,self.mode,'provider-process-start-attestation','executor-started','executor-started-1');need(callable(getattr(v,'verify_started',None)) and v.verify_started(m,a['authorization'],b,evidence) is True,'independent isolated process evidence missing')
            rows=copy.deepcopy(l['rows']);next(x for x in rows if x['attempt_id']==attempt_id)['status']='running';return self._append(d,s,'STARTED',dict(attempt_id=attempt_id,evidence=evidence,provider_ledger=dict(l,rows=rows),budget_key=a['key']),now)
    def observe_terminal(self,head,attempt_id,evidence,*,fixture_backend=None):
        """Unknown/unreaped observation persists, never releases a lease. Exact
        independently reaped terminal evidence may permit separate settlement.
        """
        need(self.mode in ('live','fixture') and G.hash_ok(head),'not a runtime store')
        with self.lock(),self.m._lock():
            d,s=self._load(head);m=live_manifest(self.m);a,l,r=self._runtime_row(s,attempt_id);need(a['begin'] is not None and a['terminal'] is None and pending(r),'no unresolved process reservation');now=self.clock();b=a['begin']['backend'];v=RT.backend_scope(m,a['authorization'],b,self.mode,fixture_backend);RT.terminal_scope(a['authorization'],a['begin'],a['started'],evidence,now);RT.receipt_scope(m,evidence,self.mode,'provider-terminal-attestation','executor-terminal','executor-terminal-1');need(callable(getattr(v,'verify_terminal',None)) and v.verify_terminal(m,a['authorization'],b,a['started'],evidence) is True,'independent terminal observation missing');return self._append(d,s,'TERMINAL',dict(attempt_id=attempt_id,evidence=evidence,provider_ledger=l,budget_key=a['key']),now)
    def reservation_record(self,head,attempt_id):
        """Read exact live reservation event; NOT permission to launch/return."""
        need(self.mode=='live' and G.hash_ok(head),'fixture/dry-run has no live reservation record')
        with self.lock():
            d,s=self._load(head);need(attempt_id in s['attempts'],'unknown attempt');a=s['attempts'][attempt_id];row=next(x for x in s['ledgers'][a['key']]['rows'] if x['attempt_id']==attempt_id);ev=[x for x in d['events'] if x['kind']=='RESERVE' and x['body']['provider_decision']['reservation']['attempt_id']==attempt_id];need(len(ev)==1,'missing unique reservation event')
            return dict(format='private-art-reservation-record-1',identity=self.ident,mode=self.mode,head=head,event_sha256=ev[0]['hash'],authorization=copy.deepcopy(a['authorization']),attempt=copy.deepcopy(row),may_launch=False,provider_invoked=False)
    def settlement_record(self,head,attempt_id):
        """Read exact immutable live SETTLE event and current charge pin.
        This is billing/terminal evidence only, not a cel acceptance or launch.
        """
        need(self.mode=='live' and G.hash_ok(head),'fixture/dry-run has no live settlement record')
        with self.lock(), self.m._lock():
            d,s=self._load(head);m=live_manifest(self.m);need(attempt_id in s['attempts'],'unknown attempt');a=s['attempts'][attempt_id];row=next(x for x in s['ledgers'][a['key']]['rows'] if x['attempt_id']==attempt_id)
            ev=[x for x in d['events'] if x['kind']=='SETTLE' and x['body']['attempt_id']==attempt_id];need(len(ev)==1 and not pending(row),'no independently settled terminal event')
            e=ev[0];proof={k:v for k,v in e['body'].items() if k!='provider_ledger'};ce=proof['charge_evidence'];RT.registered(m,ce,'provider-charge-attestation','provider-art-charge','provider-art-charge-1');need(a['terminal'] is not None and proof['terminal_evidence_sha256']==digest_terminal(a['terminal']),'settlement terminal mismatch');RT.receipt_scope(m,a['terminal'],self.mode,'provider-terminal-attestation','executor-terminal','executor-terminal-1')
            from finish import art_execution as AE
            verifier=getattr(AE,'verify_terminal_charge',None);need(callable(verifier) and verifier(m,a['authorization'],{k:v for k,v in proof.items() if k!='budget_key'},runtime={k:a[k] for k in ('begin','started','terminal')}) is True,'independent terminal/charge verifier missing or rejected current record')
            return dict(format='private-art-settlement-record-1',identity=self.ident,mode=self.mode,head=head,event_sha256=e['hash'],authorization=copy.deepcopy(a['authorization']),attempt=copy.deepcopy(row),proof=copy.deepcopy(proof),terminal=copy.deepcopy(a['terminal']),may_launch=False,provider_invoked=False)
    def settle(self,head,attempt_id,*,status,charged_micro,charge_basis,charge_evidence,terminal_evidence_sha256,verify_settlement=None):
        """Only independent terminal and actual billing proof can settle. A
        timeout, unknown/no answer or failed delivery alone is NOT settlement.
        A receipt remains delivery-only/NEEDS REVIEW outside this journal.
        """
        need(self.mode in ('live','fixture') and G.hash_ok(head) and status in ('completed','failed','refused') and AD.whole(charged_micro) and G.hash_ok(terminal_evidence_sha256),'unsettled/unknown outcome must remain reserved')
        with self.lock(), self.m._lock():
            d,s=self._load(head);m=live_manifest(self.m);need(attempt_id in s['attempts'],'unknown attempt');a=s['attempts'][attempt_id];k=a['key'];l=s['ledgers'][k];rows=copy.deepcopy(l['rows']);r=next(x for x in rows if x['attempt_id']==attempt_id);need(pending(r) and charged_micro<=r['reserved_micro'],'nonpending or over-cap charge requires reconciliation');need(charge_basis in ('provider-ledger','observed-subscription-no-paid'),'unknown billing basis');i=charge_evidence.get('id') if type(charge_evidence) is dict else None;tree=M.read_tree(m,[i]);need(charge_evidence==AD.ref(m.d['artifacts'][i]) and charge_evidence['kind']=='provider-charge-attestation' and not charge_evidence['draft'],'noncurrent actual charge evidence');proof=dict(attempt_id=attempt_id,status=status,charged_micro=charged_micro,charge_basis=charge_basis,charge_evidence=charge_evidence,terminal_evidence_sha256=terminal_evidence_sha256)
            expected=dict(format='provider-art-charge-1',project=self.ident['project'],budget_key=k,authorization_sha256=a['authorization']['authorization_sha256'],provider_request_sha256=a['request_sha256'],attempt_id=attempt_id,status=status,charged_micro=charged_micro,charge_basis=charge_basis,terminal_evidence_sha256=terminal_evidence_sha256)
            need(strict(m.file(i).read_bytes())==expected,'charge attestation content is not exact for this reservation')
            need(a['terminal'] is not None and terminal_evidence_sha256==digest_terminal(a['terminal']) and terminal_status(a['terminal'])==status,'exact independently reaped terminal reconciliation required')
            if self.mode=='live':
                need(verify_settlement is None,'live settlement cannot use injected verdict');RT.registered(m,charge_evidence,'provider-charge-attestation','provider-art-charge','provider-art-charge-1');RT.receipt_scope(m,a['terminal'],self.mode,'provider-terminal-attestation','executor-terminal','executor-terminal-1')
                from finish import art_execution as AE
                verifier=getattr(AE,'verify_terminal_charge',None)
                need(callable(verifier) and verifier(m,a['authorization'],proof,runtime={k:a[k] for k in ('begin','started','terminal')}) is True,'live independent terminal/charge verifier not enrolled or rejected')
            else:need(callable(verify_settlement) and verify_settlement(m,a['authorization'],proof) is True,'independent terminal/charge attestation missing')
            lm=live_manifest(m);need(M.read_tree(lm,[i])==tree and lm.d['rev']==m.d['rev'],'charge evidence changed during settlement');r.update(status=status,charged_micro=charged_micro,charge_basis=charge_basis,charge_evidence=charge_evidence);return self._append(d,s,'SETTLE',dict(proof,provider_ledger=dict(l,rows=rows),budget_key=k),self.clock())
