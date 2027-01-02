"""Pure/mock production-cel contract controls. NO bitmap, provider, execution,
actual owner approval, or fake live delivery. Positive cases test schema only."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'finish')]
from finish import production_cels as P,cel_on_record as C,art_dispatch as AD
from assets.component_jobs import DISPOSITION
from manifest import Manifest
from gateset import Ctx
H='1'*64;H2='2'*64;H3='3'*64

def pin(id,kind='data',sha=H):
    return dict(id=id,kind=kind,version=1,fp=H2,sha256=sha)
def data():
    j=dict(actor='person',side='L',part='hand',layer='hand',i=0,shot='S',drawn_i=0,drawing='D',
           state='visible',expected={},geometry={},camera=[],canvas=[16,16],design=pin('pack','asset-pack'),
           part_art={},material={},source_views_sha256=H,painter_model=pin('model'),disposition=DISPOSITION)
    j['id']=P.digest(j);j['uses']=[dict(rate='24',frame=0,i=0,shot='S')]
    numeric=dict(format=C.JOBS,version=C.RULES,inputs={x:pin(x,x) for x in ('motion','camera','xsheet','plan')},
        shots=pin('shots'),painter_model=pin('model'),packs={'person':pin('pack','asset-pack')},jobs=[j],
        authority='DIAGNOSTIC_NUMERIC_GUIDE_ONLY',production_eligible=False,provider_authorized=False,
        limitations=['native motion/camera artistic and physical approval not asserted','source shot reference and unseen material must be independently reviewed','legacy whole-actor art_worker request is not a native part-cel adapter'])
    selected=[pin('motion','motion'),pin('camera','camera'),pin('xsheet','xsheet'),pin('plan','picture-plan'),pin('shots'),pin('model'),pin('pack','asset-pack')]
    guard=[pin('guide','native-guides')]
    order=P.recipe(numeric,selected,guard);jobpin=pin('jobs',P.JOB_KIND)
    x=dict(format=P.AUTH_FORMAT,version=P.AUTH_FORMAT,project='original-test',issued_ns=5,job_set=jobpin,jobs=[j['id']],inputs=selected,closure_sha256=H,provider_request_sha256=H2,scope_sha256=H3,
           budget=dict(id='budget',version=1,sha256=H,preflight_sha256=H,readiness_sha256=H,signed_events=['a'],trust_sha256=H),
           reservation=dict(attempt_id='attempt-1',ordinal=1,reserved_micro=100,quota_units=1,credit_units=0,deadline_ns=10),
           owner_art_event='fixture-only',source_event='fixture-only',executable_sha256=H,command_sha256=H2,adapter='future-adapter',
           may_launch=False,provider_invoked=False)
    x['authorization_sha256']=AD.digest(x)
    files=[dict(job=j['id'],raw=pin('raw',P.RAW_KIND),canvas=[16,16],sha256=H,bytes=20)]
    d=dict(format=P.DELIVERY_FORMAT,version=P.RULES,job_set=jobpin,authorization=pin('auth'),authorization_sha256=x['authorization_sha256'],attempt_id='attempt-1',scope_sha256=H3,
           reservation_event_sha256=H,terminal_event_sha256=H2,store_head_sha256=H2,terminal_evidence=pin('terminal'),terminal_attestation=pin('attestation','provider-terminal-attestation',H3),settlement_attestation=pin('settlement','provider-settlement-attestation'),charge_evidence=pin('charge','provider-charge-attestation'),charged_micro=20,
           files=files,fixture=False,art_approved=False)
    term=dict(format=P.RECEIPT_EVIDENCE,project=x['project'],authorization_sha256=x['authorization_sha256'],provider_request_sha256=x['provider_request_sha256'],
              attempt_id=x['reservation']['attempt_id'],status='completed',adapter=x['adapter'],executable_sha256=x['executable_sha256'],command_sha256=x['command_sha256'],
              files=[{k:v for k,v in files[0].items() if k!='raw'}])
    charge=dict(format='provider-art-charge-1',project=x['project'],budget_key='fixture-budget',authorization_sha256=x['authorization_sha256'],provider_request_sha256=x['provider_request_sha256'],
                attempt_id='attempt-1',status='completed',charged_micro=20,charge_basis='provider-ledger',terminal_evidence_sha256=d['terminal_attestation']['sha256'])
    return numeric,selected,guard,order,x,d,term,charge
class Tests(unittest.TestCase):
    def test_recipe(self):
        n,i,g,o,x,d,t,c=data()
        self.assertFalse(o['provider_authorized']);self.assertFalse(o['production_release']);self.assertFalse(o['art_approved'])
        self.assertEqual(P.numeric_view(o),n)
        self.assertEqual(o['guard_inputs'],g)
    def test_diagnostic_parent(self):
        n,i,g,*_=data()
        for kind in ('cel-job-set','cel-candidate','cel-return-set'):
            with self.assertRaisesRegex(P.Invalid,'diagnostic art ancestry'):P.recipe(n,i+[pin('old',kind)],g)
    def test_guard_scope(self):
        n,i,g,o,*_=data()
        with self.assertRaisesRegex(P.Invalid,'duplicate selected/guard'):P.recipe(n,i,g+[i[0]])
        bad=copy.deepcopy(n);bad['jobs'][0]['actor']='other'
        with self.assertRaisesRegex(P.Invalid,'job ID invalid'):P.recipe(bad,i,g)
    def test_delivery_schema(self):
        n,i,g,o,x,d,t,c=data()
        self.assertEqual(P.delivery_shape(d,x,o),d)
        P.terminal_claim(d,x,t,c)
        self.assertFalse(d['art_approved']);self.assertFalse(x['provider_invoked'])
    def test_settlement_attestation_scope(self):
        _,_,_,o,x,d,t,c=data()
        s=dict(format='provider-art-settlement-witness-1',project=x['project'],identity={'project':x['project']},authorization_sha256=x['authorization_sha256'],**{k:d[k] for k in ('attempt_id','reservation_event_sha256','terminal_event_sha256','terminal_attestation','charge_evidence','terminal_evidence')})
        P.settlement_shape(s,d,x)
        for k in ('reservation_event_sha256','terminal_event_sha256','authorization_sha256'):
            b=dict(s);b[k]='0'*64
            with self.assertRaises(ValueError):P.settlement_shape(b,d,x)
    def test_author_issued(self):
        _,_,_,o,x,d,t,c=data()
        for q in (0,11,True,None):
            b=copy.deepcopy(x);b['issued_ns']=q;b['authorization_sha256']=AD.digest({k:v for k,v in b.items() if k!='authorization_sha256'})
            with self.assertRaisesRegex(P.Invalid,'issued'):P.auth_shape(b)
    def test_raw_binding(self):
        _,_,_,o,x,d,t,c=data();j=o['jobs'][0]
        a=dict(kind=P.RAW_KIND,draft=False,draws=dict(actor=j['actor'],side=j['side'],part=j['part'],item=j['id']),shot=j['shot'],frames=[j['i'],j['i']+1],sha256=H)
        self.assertEqual(P.raw_binding(a,o,x,t,c,20),j)
    def test_raw_wrong_role(self):
        _,_,_,o,x,d,t,c=data();j=o['jobs'][0]
        a=dict(kind=P.RAW_KIND,draft=False,draws=dict(actor=j['actor'],side=j['side'],part=j['part'],item=j['id']),shot=j['shot'],frames=[j['i'],j['i']+1],sha256=H)
        for bad in (dict(a,kind='data'),dict(a,sha256=H2),dict(a,draft=True),dict(a,frames=[1,2]),dict(a,draws=dict(a['draws'],actor='another'))):
            with self.assertRaises(ValueError):P.raw_binding(bad,o,x,t,c,20)
        d['files'][0]['raw']['kind']='data'
        with self.assertRaisesRegex(P.Invalid,'raw return'):P.delivery_shape(d,x,o)
    def test_wrong_job(self):
        _,_,_,o,x,d,t,c=data()
        d['files'][0]['job']='0'*64
        with self.assertRaisesRegex(P.Invalid,'omitted/extra'):P.delivery_shape(d,x,o)
    def test_missing_job(self):
        _,_,_,o,x,d,t,c=data();d['files']=[]
        with self.assertRaisesRegex(P.Invalid,'omitted/extra'):P.delivery_shape(d,x,o)
    def test_stale_authorization(self):
        _,_,_,o,x,d,t,c=data();x['source_event']='changed'
        with self.assertRaisesRegex(P.Invalid,'seal differs'):P.delivery_shape(d,x,o)
    def test_bad_charge(self):
        _,_,_,o,x,d,t,c=data();d['charged_micro']=101
        with self.assertRaisesRegex(P.Invalid,'over ceiling'):P.delivery_shape(d,x,o)
        _,_,_,o,x,d,t,c=data();c['terminal_evidence_sha256']='0'*64
        with self.assertRaisesRegex(P.Invalid,'terminal linkage'):P.terminal_claim(d,x,t,c)
    def test_no_enrollment(self):
        _,_,_,o,x,d,t,c=data()
        with self.assertRaisesRegex(P.Hold,'no enrolled live executor'):P.verify_live_receipt(None,None,d,x,{})
    def test_fixture_receipt(self):
        _,_,_,o,x,d,t,c=data();d['fixture']=True
        with self.assertRaisesRegex(P.Invalid,'fixture'):P.delivery_shape(d,x,o)
        _,_,_,o,x,d,t,c=data();d['art_approved']=True
        with self.assertRaisesRegex(P.Invalid,'approved'):P.delivery_shape(d,x,o)
    def test_terminal_bytes(self):
        _,_,_,o,x,d,t,c=data();t['files'][0]['sha256']='0'*64
        with self.assertRaisesRegex(P.Invalid,'file/job roster'):P.terminal_claim(d,x,t,c)
    def test_no_approved_upstream(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=Manifest(p/'manifest.json',project='original-test')
            (p/'input.json').write_text('{}')
            m.register('in','data','input.json')
            with self.assertRaisesRegex(P.Hold,'upstream production approval'):P.prepare(m,['in'],p,{})
            (p/'old.json').write_text('{}')
            m.register('old','cel-job-set','old.json',parents=['in'],draft=True)
            reasons,facts=P.standing(m,'old',p,{},[H])
            self.assertTrue(reasons);self.assertIn('non-draft production',reasons[0]['detail'])
    def test_durable_fixture_not_live(self):
        _,_,_,o,x,d,t,c=data()
        r=dict(format='private-art-reservation-record-1',identity=dict(project=x['project']),mode='fixture',head=H,event_sha256=H,
               authorization=x,attempt={},may_launch=False,provider_invoked=False)
        with self.assertRaisesRegex(P.Invalid,'fixture/dry-run'):P.durable_reservation(d,x,r)

    def test_settlement_wrong_terminal(self):
        _,_,_,o,x,d,t,c=data()
        r=dict(format='private-art-settlement-record-1',identity=dict(project=x['project']),mode='live',head=H,event_sha256=H2,authorization=x,attempt={},
            proof=dict(attempt_id='attempt-1',status='completed',charged_micro=20,charge_basis='provider-ledger',charge_evidence=dict(id='charge',version=1,fingerprint=H2,sha256=H,kind='provider-charge-attestation',draft=False),terminal_evidence_sha256='0'*64,budget_key='fixture-only'),
            terminal={},may_launch=False,provider_invoked=False)
        with self.assertRaisesRegex(P.Invalid,"terminal scope/charge mismatch"):P.settlement_binding(d,x,r)
    def test_registered_production_work_order_gate_blocks(self):
        import gateset as GS,policy as PL
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=Manifest(p/'manifest.json',project='original-test')
            (p/'input.json').write_text('{}');m.register('in','data','input.json')
            (p/'jobs.json').write_text('{}');m.register('prod',P.JOB_KIND,'jobs.json',parents=['in'],draft=False)
            old=GS.ROUTES.get(P.JOB_KIND);op=PL.POLICY['gates'].get(P.JOB_KIND)
            try:
                GS.ROUTES[P.JOB_KIND]={'cel-jobs':(P.jobs_gate,['finish/production_cels.py','finish/cel_on_record.py'])}
                PL.POLICY['gates'][P.JOB_KIND]={'cel-jobs':P.RULES,'dispatch':'not-built'}
                ctx=GS.Ctx(p,{},p/'jobs.json',m=m,id='prod')
                result=GS.run_gates(m,'prod',PL.POLICY,ctx);v=m.verdict('prod','cel-jobs',P.RULES)
                self.assertEqual(v['verdict'],'NEEDS REVIEW',v);self.assertIn('NOT RUN',result['dispatch'])
                # Even an unselected guard-only draft prevents eligibility.
                (p/'guard.json').write_text('{}');m.register('unknown','data','guard.json',draft=True)
                m.register('prod',P.JOB_KIND,'jobs.json',parents=['in'],guard_parents=['unknown'],draft=False)
                v=P.jobs_gate(GS.Ctx(p,{},p/'jobs.json',m=m,id='prod'))[0]
                self.assertEqual(v['verdict'],'FAIL');self.assertIn('draft',v['observed'])
            finally:
                if old is None:GS.ROUTES.pop(P.JOB_KIND,None)
                else:GS.ROUTES[P.JOB_KIND]=old
                if op is None:PL.POLICY['gates'].pop(P.JOB_KIND,None)
                else:PL.POLICY['gates'][P.JOB_KIND]=op
if __name__=='__main__':unittest.main()
