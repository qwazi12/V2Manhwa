"""Data-only manual capability/sequence review work order and intake controls.
Actual disposable metadata/signatures. Original media receipt and signed scope
are explicitly mocked in fixture only. No observer or images/audio/video.
"""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace as NS
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress')]
from regress import f_cel_review_identity as Fixture,f_cel_independent_observer as F
from regress.production_cels import data
from studio import cel_independent_review_work_order as Q
from finish import production_cels as PC,cel_independent_observer as IO
from motion import worker as W

class Tests(unittest.TestCase):
    def setUp(self):
        self.fx=Fixture.Tests();self.fx.setUp();self.m=self.fx.m;self.root=self.fx.root;self.people=self.fx.people;self.project=self.root/'project.json';self.policy=copy.deepcopy(Q.PL.POLICY);self.policy['gates'][IO.CAP][IO.REVIEW]=IO.REVIEW_RULE;self.policy['gates'][IO.SEQ]={ 'cel-sequence-observation':IO.SEQ_RULE };self.policy['gates'][PC.JOB_KIND]={'cel-jobs':PC.RULES}
    def tearDown(self):self.fx.tearDown()
    def set_machine(self,i,machine,rule,version):
        a=self.m.d['artifacts'][i];r=Q.GS.routed(a['kind'],machine);rows=IO.row(NS(m=self.m,id=i),rule,'PASS','explicit synthetic metadata gate stand-in; no actual media or enrollment',version)
        if i==getattr(self,'i',None) and a['kind']==IO.SEQ:rows+=IO.row(NS(m=self.m,id=i),'CCO-06','NEEDS REVIEW','current exact independent painted review required',version)
        self.m.record(i,machine,'NEEDS REVIEW' if a['kind']==IO.SEQ else 'PASS',rows,rule_version=version,tool=machine+'@'+Q.GS.ident(r[1]))
    def capability(self):
        tests={'code':'1'*64,'visible-region':{'controls':[{'id':'control-a','picture':'2'*64,'answer':'3'*64,'right':True},{'id':'control-b','picture':'4'*64,'answer':'5'*64,'right':True}],'faults':[{'id':'fault-a','picture':'6'*64,'answer':'7'*64,'right':True},{'id':'fault-b','picture':'8'*64,'answer':'9'*64,'right':True}]}}
        self.entry={'cel_tested':tests};self.cap=dict(format=IO.CAP_RULE,name='test-no-observer',version='1',code='1'*64,capabilities=['visible-region'],tested_sha256=W.sha(W.canon(tests)),protocol=IO.ANSWER,interpreter={'fixture':'metadata-only'},resources=[],sandbox_sha256='2'*64,host={'fixture':'metadata-only'})
        self.i='cap';self.fx.put(self.i,IO.CAP,self.cap);a=self.m.d['artifacts'][self.i];f=self.m.file(self.i);self.s=dict(id='cap-source',kind=IO.CAP,files=[str(f)],assets={str(f):{'sha256':a['sha256'],'is':'inert synthetic capability metadata'}});self.P=dict(name=self.m.project,stages=[self.s]);self.project.write_bytes(W.canon(self.P));self.sha=W.sha(self.project.read_bytes());self.expected={self.i:dict(kind=IO.CAP,stage=self.s['id'],file=f,asset={'sha256':a['sha256']})}
        self.m.source('disposable exact source fixture',True,self.people['source-owner']);self.set_machine(self.i,'cel-observer-capability','CCO-03',IO.CAP_RULE)
    def sequence(self):
        self.i='sequence-actual';m=self.m;A=m.d['artifacts'];packs={a:PC.pin(A[a+'-pack']) for a in ('visitor','clerk')};n,*_=data();n['packs']=packs;jobs=[]
        for actor in packs:
            for i in (0,10):
                j=F.j();j.update(actor=actor,design=packs[actor],i=i,drawn_i=i);j['uses']=[dict(rate='24',frame=i//10,i=i,shot=j['shot'])];j['id']=PC.digest({k:v for k,v in j.items() if k not in ('id','uses')});jobs.append(j)
        n['jobs']=jobs;order=PC.recipe(n,list(packs.values()),[]);self.fx.put('jobs',PC.JOB_KIND,order,['visitor-pack','clerk-pack']);m.record('jobs',PC.AD.AUTH_GATE,'PASS',[dict(rule='fixture-dispatch',verdict='PASS',observed='disposable owner metadata control')],rule_version=PC.AD.AUTH_RULES,by=self.people['art-owner'])
        oids=[];cids=[]
        for ix,j in enumerate(jobs):
            ci='cel-'+str(ix);oi='observation-'+str(ix);dummy={'fixture':'nonplayable metadata only','job':j['id']};h=W.sha(W.canon(dummy)+b'\n');d=F.doc(j,F.a(j));d['bound']['inputs']={PC.RAW_KIND:{'sha256':h}};self.fx.put(oi,IO.OBS,d,['jobs']);f=self.root/(ci+'.json');f.write_bytes(W.canon(dummy)+b'\n');m.register(ci,PC.CEL_KIND,f.name,parents=['jobs',oi],draws=dict(actor=j['actor'],side=j['side'],part=j['part'],item=j['id']),shot=j['shot'],frames=[j['i'],j['i']+1]);oids.append(oi);cids.append(ci)
        inputs=['jobs',*oids,*cids];rec={i:(m.file(i),m.d['artifacts'][i]) for i in inputs};self.seq=IO.sequence_content(m,rec,inputs);o=IO.declaration(IO.SEQ,self.i);f=self.root/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(W.canon(self.seq)+b'\n');self.s=dict(id='sequence-stage',run=['{py}',IO.WORKER,IO.SEQ],inputs=inputs,needs=inputs,makes=[o]);m.register(self.i,IO.SEQ,o['path'],parents=inputs);a=m.d['artifacts'][self.i]
        with patch.object(Q.PL,'POLICY',self.policy):key=Q.LN.key_of(self.s,a)
        m.register(self.i,IO.SEQ,o['path'],parents=inputs,note='fixture key '+key);self.P=dict(name=m.project,stages=[self.s]);self.project.write_bytes(W.canon(self.P));self.sha=W.sha(self.project.read_bytes());self.expected={self.i:dict(kind=IO.SEQ,st=self.s,inputs=set(inputs),guards=set())};m.source('disposable exact source fixture',True,self.people['source-owner']);self.set_machine(self.i,'cel-sequence-observation','CCO-05',IO.SEQ_RULE)
    def call(self,fn,*args,qualified=True):
        caps=patch.object(IO,'capability',return_value=getattr(self,'entry',{})) if qualified else patch.object(IO,'capability',side_effect=IO.Hold('no real enrollment'))
        # Actual numeric sequence_content replay, exact metadata/signature
        # and current source owner. Fixture-only machine upstream scope,
        # prior private receipt and signed media authorization mocked.
        with patch.object(Q.RUN,'load',return_value=(self.P,self.root,self.root)),patch.object(Q.LN,'required',return_value=(self.P,self.root,self.root,self.expected,[])),patch.object(Q.LN,'proven',return_value=True),patch.object(Q.MA,'active'),patch.object(Q.MA,'require'),patch.object(Q.PL,'POLICY',self.policy),patch.object(self.m,'problems',return_value=[]),caps:
            return fn(self.m,self.project,self.sha,self.i,*args)
    def observations(self,r):return [dict(unit=u['unit'],scope_sha256=u['scope_sha256'],verdict='PASS',observed='explicit disposable independent metadata-only observation') for u in r['units']]
    def test_capability_exact_manual_review_and_consumer(self):
        self.capability();r=self.call(Q.request);self.assertEqual({u['unit'] for u in r['units']},{'blind-acquisition-isolation','visible-region'});self.assertFalse(r['release_authorized']);out=self.call(Q.submit,r,self.observations(r),self.people['independent-reviewer']);self.assertFalse(out['machine_gate_approved_by_this_command'])
        rec={self.i:(self.m.file(self.i),self.m.d['artifacts'][self.i])}
        with patch.object(IO,'capability',return_value=self.entry):self.assertEqual(IO.cap_scope(self.m,rec,self.i),self.cap)
        self.assertFalse(self.call(Q.request)['signature_required'])
    def test_capability_no_enrollment_or_incomplete_scope_no_signature(self):
        self.capability()
        with self.assertRaisesRegex(ValueError,'no real enrollment'):self.call(Q.request,qualified=False)
        r=self.call(Q.request)
        with self.assertRaises(ValueError):self.call(Q.submit,r,self.observations(r)[:1],self.people['independent-reviewer'])
        self.assertIsNone(self.m.verdict(self.i,IO.REVIEW,IO.REVIEW_RULE))
    def test_capability_old_generic_signed_pass_does_not_authorize_use(self):
        self.capability();self.m.record(self.i,IO.REVIEW,'PASS',[dict(rule='generic',verdict='PASS',observed='a generic fixture reviewer statement')],rule_version=IO.REVIEW_RULE,by=self.people['independent-reviewer']);rec={self.i:(self.m.file(self.i),self.m.d['artifacts'][self.i])}
        with patch.object(IO,'capability',return_value=self.entry),self.assertRaises((ValueError,KeyError)):IO.cap_scope(self.m,rec,self.i)
        self.assertTrue(self.call(Q.request)['signature_required'])
    def test_sequence_current_numeric_metadata_and_manual_review(self):
        self.sequence();r=self.call(Q.request);self.assertEqual(len(r['units']),2);self.assertEqual(self.seq['comparison']['sequence_links'],2);out=self.call(Q.submit,r,self.observations(r),self.people['independent-reviewer']);self.assertFalse(out['release_authorized']);self.assertTrue(IO.sequence_review(self.m,self.m.d['artifacts'][self.i],self.seq));self.assertFalse(self.call(Q.request)['signature_required'])
    def test_sequence_stale_or_owner_alias_or_missing_scope_refused(self):
        self.sequence();r=self.call(Q.request);bad=copy.deepcopy(r);bad['units'][0]['scope_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'stale/foreign'):self.call(Q.submit,bad,self.observations(r),self.people['independent-reviewer'])
        with self.assertRaises(ValueError):self.call(Q.submit,r,self.observations(r),self.people['art-owner'])
        self.assertIsNone(self.m.verdict(self.i,IO.SEQ_REVIEW,IO.SEQ_REVIEW_RULE))
        with patch.object(Q.RUN,'load',return_value=(self.P,self.root,self.root)),patch.object(Q.MA,'active',side_effect=Q.MA.Refused('no scope')),patch.object(Q.LN,'required',side_effect=AssertionError('private receipt read')):
            with self.assertRaisesRegex(ValueError,'no scope'):Q.request(self.m,self.project,self.sha,self.i)
if __name__=='__main__':unittest.main(verbosity=2)
