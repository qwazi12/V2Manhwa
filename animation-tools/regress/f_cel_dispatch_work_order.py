"""Actual disposable source-owner signatures and inert tool/job metadata.
No provider, model, process execution of executable fixture, media or credits.
"""
import copy,sys,tempfile,unittest,os
from pathlib import Path
from types import SimpleNamespace as NS
from contextlib import ExitStack
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress')]
from studio import cel_dispatch_work_order as C,provider_guard as G,provider_executor_preflight as PE,signer as SG
from finish import production_cels as PC,cel_independent_observer as IO,art_dispatch as AD
from manifest import Manifest
from motion import worker as W
from regress import f_cel_independent_observer as F,keys
import run as RUN,lineage as LN,gateset as GS,policy as PL
class Tests(unittest.TestCase):
    def fixture(self,actor='visitor',shot='station',absent=False):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);h=Path(t.name).resolve();self.root=h/'p';self.root.mkdir();trust,self.people=keys.make(h/'keys',{'source-owner':'owner','other-owner':'owner','reviewer':'reviewer'})
        m=self.m=Manifest(self.root/'manifest.json',project='paint-fixture-'+actor,trust=trust);self.project=self.root/'project.json'
        def put(i,k,d,parents=(),path=None):
            p=self.root/(i+'.json') if path is None else path;p.parent.mkdir(parents=True,exist_ok=True)
            if d is not None:p.write_bytes(W.canon(d)+b'\n')
            m.register(i,k,os.path.relpath(p,m.root),parents=parents,draft=False);return m.d['artifacts'][i]
        self.put=put;put('story','data',dict(story='inert source '+actor));model=dict(format='painter-model-1',provider='codex',model='fixture-model',version='fixture-1',adapter='fixture-adapter');pm=put('painter','data',model)
        # Two distinct jobs, one paint and one explicit source-absent. The
        # fully blank case derives the same exact absent rule, no approval.
        j=F.j();j.update(actor=actor,shot=shot,disposition='PAINT_CANDIDATE',state='visible');j['uses']=[dict(rate='24',frame=0,i=j['i'],shot=shot)]
        if absent:j.update(state='absent',disposition='TRANSPARENT_ONLY',expected=None,drawn_i=None,drawing=None,geometry=None)
        j['id']=PC.digest({k:v for k,v in j.items() if k not in ('id','uses')})
        b=copy.deepcopy(j);b.update(actor='other-'+actor,state='absent',disposition='TRANSPARENT_ONLY',expected=None,drawn_i=None,drawing=None,geometry=None);b['id']=PC.digest({k:v for k,v in b.items() if k not in ('id','uses')})
        from regress.production_cels import data
        n,*_=data();n['painter_model']=PC.pin(pm);n['jobs']=[j,b];self.d=PC.recipe(n,[PC.pin(m.d['artifacts'][x]) for x in ('story','painter')],[]);self.job=j['id'];self.blank=b['id']
        a=put('jobs',PC.JOB_KIND,self.d,['story','painter']);exe=h/'.local'/'bin'/'codex';exe.parent.mkdir(parents=True);exe.write_text("fixture binary sentinel, NEVER EXECUTE");exe.chmod(0o700)
        ex=put('tool-executable','provider-executable',None,path=exe);cfg=put('tool-config','provider-config',dict(format='inert-tool-config-fixture'))
        scope=dict(project=m.project,stage=AD.STAGE,role=AD.ROLE,provider='codex',operation=AD.OPERATION,model='fixture-model',executable=str(exe),executable_sha256=ex['sha256'],executable_version='fixture-1',config_sha256=cfg['sha256'],command_sha256='0'*64,auth_channel=G.PROVIDERS['codex'],source_refs=[AD.ref(m.d['artifacts'][i]) for i in ('jobs','story','painter')],execution_refs=[],environment=G.ENV)
        cmd=put('tool-command','provider-command',PE.expected_command(scope));scope['command_sha256']=cmd['sha256'];mo=put('tool-model','provider-model',dict(format=PE.MODEL,provider='codex',model='fixture-model',version='fixture-1',adapter='fixture-adapter',tool='fixture-codex',executable_sha256=ex['sha256']));scope['execution_refs']=[AD.ref(x) for x in (ex,cfg,cmd,mo)]
        self.stage=dict(id='job-producer',department='drawing',run=['{py}','finish/production_cel_worker.py','jobs'],needs=['source'],inputs=['story','painter'],makes=[dict(id='jobs',kind=PC.JOB_KIND,path='production-cel-jobs.json')])
        # Exact current technical receipt identity and actual tool/source
        # metadata fixture. Original producer execution is explicitly mocked;
        # actual tool bytes and owner signatures are verified below.
        m.register('jobs',PC.JOB_KIND,a['path'],parents=['story','painter'],note='key '+LN.key_of(self.stage,a))
        scope['source_refs']=[AD.ref(m.d['artifacts'][i]) for i in ('jobs','story','painter')]
        self.P=dict(name=m.project,stages=[self.stage]);self.project.write_bytes(G.canon(self.P));self.sha=G.sha(self.project.read_bytes());self.expected={'jobs':dict(stage=self.stage['id'],kind=PC.JOB_KIND,st=self.stage,inputs={'story','painter'},guards=set(),file=None)}
        for x in (ex,cfg,cmd,mo):self.expected[x['id']]=dict(kind=x['kind'],file=m.file(x['id']),asset={'sha256':x['sha256']})
        m.source('exact inert independent source authority',True,self.people['source-owner'])
        self.prop=dict(scope=scope,jobs=[self.job],adapter='fixture-adapter',max_ceiling_micro=0,max_attempts=1,currency='USD')
        with patch.object(PC,'make_jobs',return_value=self.d):
            GS.run_gates(m,'jobs',PL.POLICY,GS.Ctx(R,self.P,m.file('jobs'),m=m,id='jobs'))
        return self
    def call(self,fn,*a,**k):
        with ExitStack() as st:
            st.enter_context(patch.object(RUN,'load',return_value=(self.P,self.root,self.root)))
            st.enter_context(patch.object(LN,'required',return_value=(self.P,self.root,self.root,self.expected,[])))
            st.enter_context(patch.object(LN,'proven',return_value=True))
            st.enter_context(patch.object(Manifest,'problems',return_value=[]))
            return fn(self.m,self.project,self.sha,'jobs',self.prop,*a,**k)
    def test_two_unrelated_actual_signed_scopes_and_no_provider(self):
        for actor,shot in [('visitor','station'),('sailor','harbor')]:
            with self.subTest(actor=actor):
                self.fixture(actor,shot);q=self.call(C.request);self.assertEqual(q['units'][0]['actor'],actor);self.assertEqual(q['units'][0]['shot'],shot);self.assertFalse(q['provider_invoked']);self.assertEqual(q['attempt_ceiling_product_micro'],0)
                self.assertIsNone(self.m.verdict('jobs',AD.AUTH_GATE,AD.AUTH_RULES))
                z=self.call(C.submit,q,C.decision_for(q),self.people['source-owner']);self.assertFalse(z['spend_reserved']);self.assertTrue(PC.dispatch_scope(self.m,self.m.d['artifacts']['jobs'],self.d));self.assertFalse(z['release_authorized'])
    def test_operator_selection_derives_scope_not_raw_hash(self):
        self.fixture()
        sel=dict(tools={r['kind']:r['id'] for r in self.prop['scope']['execution_refs']},jobs=[self.job],max_ceiling_micro=250,max_attempts=2,currency='USD')
        old=self.prop
        with patch.object(RUN,'load',return_value=(self.P,self.root,self.root)),patch.object(LN,'required',return_value=(self.P,self.root,self.root,self.expected,[])),patch.object(LN,'proven',return_value=True):
            self.prop=C.proposal_from_selection(self.m,self.project,self.sha,'jobs',sel)
            self.assertEqual({r['id'] for r in self.prop['scope']['source_refs']},{'jobs','story','painter'})
            sel['tools']['provider-model']='painter'
            with self.assertRaises(ValueError):C.proposal_from_selection(self.m,self.project,self.sha,'jobs',sel)
        q=self.call(C.request);self.assertEqual(q['attempt_ceiling_product_micro'],500);self.assertTrue(q['separate_signed_provider_budget_required'])
    def test_blank_foreign_duplicate_unknown_and_wrongs(self):
        self.fixture();old=copy.deepcopy(self.prop)
        for ids in ([],[self.blank],[self.job,self.blank],[self.job,self.job],['1'*64]):
            self.prop['jobs']=ids
            with self.assertRaisesRegex(ValueError,'nonblank'):self.call(C.request)
        self.prop=old;self.prop['scope']['source_refs'].pop()
        with self.assertRaisesRegex(ValueError,'exactly jobset'):self.call(C.request)
        bad=copy.deepcopy(self.d);bad['jobs'][0]['state']='unknown'
        with self.assertRaisesRegex(ValueError,'unknown or transparent state'):PC.dispatch_scope(self.m,self.m.d['artifacts']['jobs'],bad)
        self.fixture(absent=True)
        with self.assertRaisesRegex(ValueError,'all-transparent'):self.call(C.request)
    def test_actual_owner_identity_stale_forged_and_explicit_decision(self):
        self.fixture();q=self.call(C.request);dec=C.decision_for(q)
        for signer in (self.people['other-owner'],self.people['reviewer']):
            with self.assertRaisesRegex(ValueError,'exact current source owner'):self.call(C.submit,q,dec,signer)
        altered=copy.deepcopy(dec);altered['scope']['max_ceiling_micro']=1
        with self.assertRaisesRegex(ValueError,'explicit owner decision'):self.call(C.submit,q,altered,self.people['source-owner'])
        # Same key enrolled under another owner name still cannot authorize.
        alias='owner-alias';roles=self.m.trust/'roles.json'
        import json
        rolemap=json.loads(roles.read_text());rolemap[alias]='owner';roles.write_text(json.dumps(rolemap));person=self.people['source-owner'];pub=Path(str(person.key)+'.pub').read_text().split()[:2]
        with (self.m.trust/'allowed_signers').open('a') as f:f.write(f'{alias} namespaces="{SG.NS}" {pub[0]} {pub[1]}\n')
        with self.assertRaisesRegex(ValueError,'exact current source owner'):self.call(C.submit,q,dec,SG.Signer(person.key,alias))
        self.m.record('jobs',AD.AUTH_GATE,'PASS',q['evidence'],rule_version=AD.AUTH_RULES,by=SG.Signer(person.key,alias))
        with self.assertRaisesRegex(ValueError,'exact current source owner'):PC.dispatch_scope(self.m,self.m.d['artifacts']['jobs'],self.d)
        # Direct generic Manifest signing by the alternate enrolled owner
        # remains refused by the actual native dispatch gate.
        self.m.record('jobs',AD.AUTH_GATE,'PASS',q['evidence'],rule_version=AD.AUTH_RULES,by=self.people['other-owner'])
        with self.assertRaisesRegex(ValueError,'exact current source owner'):PC.dispatch_scope(self.m,self.m.d['artifacts']['jobs'],self.d)
        # Model/tool mutation makes the signed source scope and old request stale.
        self.m.file('tool-model').write_text('{}')
        with self.assertRaises(ValueError):self.call(C.submit,q,dec,person)
    def test_missing_technical_and_source_authority(self):
        self.fixture()
        with patch.object(Manifest,'verdict',return_value=None),self.assertRaisesRegex(ValueError,'recorded exact technical'):self.call(C.request)
        self.m.source('revoked',False)
        with self.assertRaisesRegex(ValueError,'source owner'):self.call(C.request)
if __name__=='__main__':unittest.main(verbosity=2)
