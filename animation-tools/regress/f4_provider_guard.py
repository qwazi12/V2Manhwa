"""Pure provider scheduling policy controls; throwaway SSH test keys only."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(R))
from studio import provider_guard as G,signer as SG

NOW=1_800_000_000_000_000_000
def ref(i,kind,h=None,draft=False):
    return dict(id=i,version=1,fingerprint=G.digest([i,'fp']),sha256=h or G.digest(i),kind=kind,draft=draft)
class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=tempfile.TemporaryDirectory();cls.root=Path(cls.t.name);cls.trust=cls.root/'trust';cls.trust.mkdir()
        cls.keys={}
        lines=[]
        for who,role in [('owner-test','owner'),('reviewer-test','reviewer')]:
            key=cls.root/who
            subprocess.run(['/usr/bin/ssh-keygen','-q','-t','ed25519','-N','','-f',str(key)],check=True,capture_output=True)
            cls.keys[role]=SG.Signer(key,who)
            pub=Path(str(key)+'.pub').read_text().split()[:2]
            lines.append(who+' namespaces="'+SG.NS+'" '+' '.join(pub))
        (cls.trust/'allowed_signers').write_text('\n'.join(lines)+'\n')
        (cls.trust/'roles.json').write_text(json.dumps({'owner-test':'owner','reviewer-test':'reviewer'}))
        (cls.trust/'revoked').write_text('')
    @classmethod
    def tearDownClass(cls):cls.t.cleanup()
    def sign(self,kind,body,role):
        k=self.keys[role];event=kind+'-'+G.digest(body)[:16]
        F=G.signing_facts(kind,body,k.principal,k.id,event)
        return dict(body=body,signer=k.principal,key_id=k.id,event=event,signature=k.sign(SG.canon(F)))
    def fixture(self,provider='codex'):
        ex={'codex':'/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex','claude-code':'/Users/test/.local/share/claude/versions/fixture','gemini-api':'/tmp/approved-gemini-broker'}[provider]
        model={'codex':'test-codex','claude-code':'test-claude','gemini-api':'test-gemini'}[provider]
        er=[ref(kind,kind) for kind in ('provider-executable','provider-config','provider-command','provider-model')]
        source=[ref('story','source')]
        proof=[ref(kind,kind) for kind in ('provider-auth-attestation','provider-billing-attestation','provider-quota-attestation')]
        ready=[ref('readiness-proof','studio-readiness')]
        charge=ref('charge-proof','provider-charge-attestation')
        current=source+er+proof+ready+[charge]
        s=dict(project='test-project',stage='story-reader',role='independent-reader',provider=provider,operation='read-story',model=model,executable=ex,
               executable_sha256=er[0]['sha256'],executable_version='fixture version only',config_sha256=er[1]['sha256'],command_sha256=er[2]['sha256'],
               auth_channel=G.PROVIDERS[provider],source_refs=source,execution_refs=er,environment=G.ENV.copy())
        scope=G.digest(s);quote=100 if provider=='gemini-api' else 0
        q=dict(format='provider-request-1',scope=s,attempt_id='attempt-1',ordinal=1,timeout_ms=1000,quote_micro=quote,quota_units=1,credit_units=0)
        def doc(fmt,i,**kw):return dict(format=fmt,id=i,version=1,project='test-project',issued_ns=NOW-10**9,expires_ns=NOW+60*10**9,**kw)
        b=doc('provider-budget-1','budget-fixture',scope=copy.deepcopy(s),currency='USD',max_total_micro=quote*2,max_attempt_micro=quote,max_attempts=3,max_parallel=2,max_timeout_ms=10000,quota_unit='requests',max_quota_units=3,allow_credits=False,max_credit_units=0)
        p=doc('provider-preflight-1','preflight-fixture',scope_sha256=scope,provider=provider,auth='verified-approved-broker' if provider=='gemini-api' else 'verified-subscription',
              billing='broker-exact-charge-cap' if provider=='gemini-api' else 'subscription-no-additional-charge',overage_disabled=True,credits_disabled=True,quota_unit='requests',remaining_units=3,remaining_credits=0,max_charge_micro=quote,availability='available',evidence_refs=proof)
        r=doc('provider-readiness-1','ready-fixture',scope_sha256=scope,status='ready',evidence_refs=ready)
        l=dict(format='provider-ledger-1',project='test-project',budget_id=b['id'],budget_version=b['version'],budget_sha256=G.digest(b),scope_sha256=scope,rows=[])
        return q,b,p,r,l,current
    def run_case(self,q,b,p,r,l,current,*,code_only=False,actual=False,owner_role='owner',tamper=None,now=NOW):
        envs=[q,self.sign('provider-budget',b,owner_role),self.sign('provider-preflight',p,'reviewer'),self.sign('provider-readiness',r,'reviewer'),l]
        if tamper:tamper(envs)
        raw=[G.canon(x) for x in envs];pins={k:G.sha(v) for k,v in zip(('request','budget','preflight','readiness','ledger'),raw)}
        if actual:return G.evaluate(*raw,pins,current,now_ns=now,code_only=code_only)
        return G.evaluate_fixture(*raw,pins,current,now_ns=now,code_only=code_only,test_trust=self.trust)
    def test_01_good_subscription_fixtures_never_real_eligibility(self):
        for provider in ('claude-code','codex'):
            x=self.run_case(*self.fixture(provider))
            self.assertEqual(x['status'],'FIXTURE_ELIGIBLE',x)
            self.assertFalse(x['may_reserve']);self.assertFalse(x['may_launch']);self.assertFalse(x['provider_invoked'])
            self.assertEqual(x['reservation']['reserved_micro'],0)
    def test_02_code_only_and_shipped_trust_block(self):
        args=self.fixture();x=self.run_case(*args,code_only=True)
        self.assertEqual(x['code'],'CODE_ONLY',x)
        x=self.run_case(*args,actual=True);self.assertEqual(x['status'],'BLOCKED');self.assertEqual(x['code'],'BAD_SIGNATURE',x)
    def test_03_unknown_billing_and_overage(self):
        for field,value in [('billing','unknown'),('overage_disabled',None),('max_charge_micro',None),('remaining_units',None),('auth','login-status-only'),('availability','unknown')]:
            q,b,p,r,l,c=self.fixture();p[field]=value
            x=self.run_case(q,b,p,r,l,c);self.assertEqual(x['status'],'BLOCKED',(field,x))
    def test_04_signature_role_and_edit_refusal(self):
        x=self.run_case(*self.fixture(),owner_role='reviewer');self.assertEqual(x['code'],'BAD_SIGNATURE',x)
        x=self.run_case(*self.fixture(),tamper=lambda envs:envs[1]['body'].update(max_total_micro=2));self.assertEqual(x['code'],'BAD_SIGNATURE',x)
    def test_05_expired_stale_and_changed_source(self):
        q,b,p,r,l,c=self.fixture();p['expires_ns']=NOW-1
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'EXPIRED')
        q,b,p,r,l,c=self.fixture();p['issued_ns']=NOW-G.MAX_AGE_NS-1
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'STALE_PREFLIGHT')
        q,b,p,r,l,c=self.fixture();c=copy.deepcopy(c);c[0]['version']+=1
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'STALE_SOURCE')
        q,b,p,r,l,c=self.fixture();q['scope']['model']='different-model'
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'SCOPE_CHANGED')
        q,b,p,r,l,c=self.fixture();q['scope']['environment']['OPENAI_API_KEY']='synthetic-forbidden'
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'SECRET_ENV')
    def test_06_cap_unknown_and_no_credit(self):
        q,b,p,r,l,c=self.fixture();p['availability']='cap'
        x=self.run_case(q,b,p,r,l,c);self.assertEqual(x['code'],'CAP_HANDOFF');self.assertTrue(x['handoff'])
        q,b,p,r,l,c=self.fixture();q['credit_units']=1
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'PAID_OR_CREDIT_RISK')
        q,b,p,r,l,c=self.fixture();p['remaining_units']=0
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'QUOTA_CAP')
        q,b,p,r,l,c=self.fixture();r['status']='not-ready'
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'STUDIO_NOT_READY')
        q,b,p,r,l,c=self.fixture();p['evidence_refs']=p['evidence_refs'][:-1]
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'BILLING_UNKNOWN')
    def attempt(self,status='completed',**kw):
        row=dict(attempt_id='attempt-1',ordinal=1,status=status,started_ns=NOW-2*10**9,deadline_ns=NOW+10**9,reserved_micro=0,
                 charged_micro=0,charge_basis='observed-subscription-no-paid',charge_evidence=ref('charge-proof','provider-charge-attestation'),quota_units=1,credit_units=0)
        if status in ('running','reserved'):row.update(charged_micro=None,charge_basis='pending',charge_evidence=None)
        row.update(kw);return row
    def test_07_attempt_replay_ledger_and_cap_handoff(self):
        q,b,p,r,l,c=self.fixture();l['rows']=[self.attempt()]
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'REPLAY')
        q.update(attempt_id='attempt-2',ordinal=2)
        self.assertEqual(self.run_case(q,b,p,r,l,c)['status'],'FIXTURE_ELIGIBLE')
        l['rows'][0]['charge_evidence']=None
        self.assertEqual(self.run_case(q,b,p,r,l,c)['status'],'BLOCKED')
        for st,code in [('cap','CAP_HANDOFF'),('timeout','TIMEOUT_HANDOFF')]:
            l['rows']=[self.attempt(st,charged_micro=None,charge_basis='unknown',charge_evidence=None)]
            x=self.run_case(q,b,p,r,l,c);self.assertEqual(x['code'],code);self.assertTrue(x['handoff'])
    def test_08_active_quota_and_expired_lease(self):
        q,b,p,r,l,c=self.fixture();q.update(attempt_id='attempt-2',ordinal=2);p['remaining_units']=1
        l['rows']=[self.attempt('running')]
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'QUOTA_CAP')
        l['rows'][0]['deadline_ns']=NOW-1
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'LEASE_EXPIRED')
    def test_09_optional_gemini_exact_broker_caps_no_api_env(self):
        q,b,p,r,l,c=self.fixture('gemini-api')
        x=self.run_case(q,b,p,r,l,c);self.assertEqual(x['status'],'FIXTURE_ELIGIBLE',x)
        self.assertEqual(x['reservation']['reserved_micro'],100)
        p['max_charge_micro']=101
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'BUDGET_CAP')
        p['max_charge_micro']=100;q['credit_units']=1
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'CREDIT_CAP')
        q,b,p,r,l,c=self.fixture('gemini-api');q['scope']['environment']['GEMINI_API_KEY']='fake'
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'SECRET_ENV')
    def test_10_exact_pins_and_stale_ledger(self):
        q,b,p,r,l,c=self.fixture();l['budget_sha256']='0'*64
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'STALE_LEDGER')
        raw=[G.canon(x) for x in (q,self.sign('provider-budget',b,'owner'),self.sign('provider-preflight',p,'reviewer'),self.sign('provider-readiness',r,'reviewer'),l)]
        pins={k:G.sha(v) for k,v in zip(('request','budget','preflight','readiness','ledger'),raw)};pins['request']='0'*64
        x=G.evaluate_fixture(*raw,pins,c,now_ns=NOW,test_trust=self.trust,code_only=False);self.assertEqual(x['code'],'STALE_PIN')
    def test_11_changed_tool_ref_draft_and_remaining_budget(self):
        q,b,p,r,l,c=self.fixture();c=copy.deepcopy(c);next(z for z in c if z['kind']=='provider-config')['sha256']='0'*64
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'STALE_SOURCE')
        q,b,p,r,l,c=self.fixture();q['scope']['source_refs'][0]['draft']=True
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'SOURCE_NOT_APPROVED')
        q,b,p,r,l,c=self.fixture('gemini-api');q.update(attempt_id='attempt-2',ordinal=2);b['max_total_micro']=100;l['budget_sha256']=G.digest(b)
        l['rows']=[self.attempt(reserved_micro=100,charged_micro=100,charge_basis='provider-ledger')]
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'BUDGET_CAP')
    def test_12_expiring_authorization_and_duplicate_lease(self):
        q,b,p,r,l,c=self.fixture();p['expires_ns']=NOW+100
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'EXPIRED')
        q,b,p,r,l,c=self.fixture();q.update(attempt_id='attempt-3',ordinal=3);l['rows']=[self.attempt(),self.attempt(ordinal=2)]
        self.assertEqual(self.run_case(q,b,p,r,l,c)['code'],'REPLAY')
if __name__=='__main__':unittest.main(verbosity=2)
