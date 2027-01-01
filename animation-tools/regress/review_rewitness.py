"""Disposable signed metadata fixture; actual gates/lineage/Manager, no audio
decoding, codec, rendered media, processes or production approvals."""
import sys,unittest,os
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import manager as MG,dag_scheduler as D,policy as PL,gateset as GS,lineage as LN,run as RUN
from studio import review_rewitness as RW
from narration import reviewed_coordinator as C,source_review as SR
import narration_source_review as NS
from manifest import Manifest
class Tests(unittest.TestCase):
    def setUp(self):
        f=NS.Tests('test_signed_control');f.setUp();self.addCleanup(f.doCleanups);m=f.m;self.f=f;self.m=m
        home=m.root;self.project=(home/'project.json').resolve()
        src=[];roles=[]
        for k in SR.T.ROLES:
            p=m.file(k);i=SR.T.AUDIO+':'+p.stem if k=='audio' else 'src:'+p.name
            src.append(dict(id='src-'+k,department='intake',kind=SR.T.AUDIO if k=='audio' else 'data',files=[str(p)],assets={str(p):{'sha256':m.d['artifacts'][k]['sha256'],'is':'inert source fixture'}}));roles.append(i)
        static=[]
        for j,name in enumerate(('grey3d/run_table.json','plan/actions.json','plan/camera.json','plan/lexicon.json','world/anatomical_segment_model_v1.json')):
            p=ROOT/name;self.assertTrue(p.is_file(),p);i=LN.source_id(p,home)
            src.append(dict(id='static-'+str(j),department='intake',kind='data',files=[str(p)],assets={str(p):{'sha256':MG.AC.sha(p.read_bytes()),'is':'exact imported static source guard'}}));static.append(i)
        self.guard=home/'extra-guard.json';self.guard.write_text('{"test":1}');static.append(LN.source_id(self.guard,home.resolve()))
        src.append(dict(id='static-extra',department='intake',kind='data',files=[str(self.guard)],assets={str(self.guard):{'sha256':MG.AC.sha(self.guard.read_bytes()),'is':'fixture exact guard'}}))
        z=dict(id='narration',department='sound',needs=[s['id'] for s in src],inputs=roles,guard_inputs=static,run=['{py}',C.COMMAND,'narration-set'],makes=[dict(id='nset',kind='narration',path='narration-set.json')],retries=0)
        b=dict(id='dependent',department='planning',needs=['narration'],run=['{py}','studio/run.py','unused'],makes=[dict(id='dependent.out',kind='data',path='dependent.json')],retries=0)
        P=dict(name=m.project,fps=[24,48,60],stages=[*src,z,b]);self.project.write_bytes(MG.canonical(P));self.pin=MG.AC.sha(self.project.read_bytes())
        _,_,_,expect,loose=LN.required(self.project,home)
        direct=expect['nset']['inputs'];guards=expect['nset']['guards']
        self.assertFalse([q for q in loose if q[0]=='narration'],loose)
        with m._tx():
            for i in sorted(direct|guards):
                e=expect[i];p=e['file'];m._register(i,e['kind'],str(p),[],None,None,False,'fixture exact source')
        m.source('disposable source fixture',True,f.signers['owner'])
        # Exercise original sealed ordinary-runner lineage fixture, using
        # the actual coordinator document and receipt writer, no worker/media.
        self.stage=z;self.req=dict(department='sound',capabilities=['python'],resources={'cpu':1},quote_micro=0)
        a=D.Stage('narration',(),(D.Output('nset','narration-set.json'),),(('cpu',1),),MG.digest(dict(project=m.project,stage=z,requirements=self.req)),1,3600.)
        breq=dict(department='planning',capabilities=['python'],resources={'cpu':1},quote_micro=0)
        bb=D.Stage('dependent',('narration',),(D.Output('dependent.out','dependent.json'),),(('cpu',1),),MG.digest(dict(project=m.project,stage=b,requirements=breq)),1,3600.)
        jobs=[dict(stage=a.record(),department='sound',inputs=sorted(direct|guards),output_kinds={'nset':'narration'},capabilities=['python'],quote_micro=0),dict(stage=bb.record(),department='planning',inputs=[],output_kinds={'dependent.out':'data'},capabilities=['python'],quote_micro=0)]
        plan=dict(format=MG.PLAN,project=m.project,policy_sha256=MG.digest(PL.POLICY),budget=dict(cap_micro=0,wall_ns=600*10**9),quotas=dict(workers=1,cpu=1),departments={'sound':1,'planning':1},workers={'worker':dict(departments=['sound','planning'],capabilities=['python'],slots=1,no_paid=True)},required_stages=['narration','dependent'],release_requested=False,jobs=jobs)
        self.mgr=MG.Manager(home/'manager.json',m.path,PL.POLICY,manifest_factory=lambda path,project:Manifest(path,project,trust=m.trust));self.mgr.initialize(plan)
        # Inert supplied PCM metadata only. Actual header/voice gates are
        # rederived from controlled mocked PCM facts; never decode waveform.
        from gates import voice
        from narration import align as AL
        patch.object(voice.AL,'wav_duration',return_value=Fraction(6)).start()
        for i in direct:
            if m.d['artifacts'][i]['kind']==SR.T.AUDIO:GS.run_gates(m,i,PL.POLICY,GS.Ctx(ROOT,P,m.file(i),m=m,id=i))
        snap=self.mgr.snapshot_for('narration');cl=self.mgr.claim('narration','worker',snap,60*10**9);self.mgr.begin(cl['claim_id'],'worker','fixture-1',snap,a.definition_sha256,60*10**9)
        converted=C.document(m,'narration-set',sorted(direct))
        ref=lambda ids:[dict(id=i,fp=m.d['artifacts'][i]['fp'],version=m.d['artifacts'][i]['version'],sha256=m.d['artifacts'][i]['sha256']) for i in ids]
        key=LN.key_of(z,dict(draft=False,parents=ref(direct),guard_parents=ref(guards)));gen=home/'.store'/'narration'/(key+'-fixture01-1');gen.mkdir(parents=True);(gen/'narration-set.json').write_bytes(SR.W.canon(converted)+b'\n')
        seal=LN.write_receipt(m,z,key,'fixture01',1,direct,gen,['in-process',C.COMMAND,'narration-set'],'fixture-only',guard_ids=guards,execution='in-process-metadata',worker_proof={'fixture':True});RUN.seal(gen)
        m.register('nset','narration',str((gen/'narration-set.json').relative_to(home)),parents=sorted(direct),guard_parents=sorted(guards),note='stage narration; receipt '+seal+'; key '+key)
        self.addCleanup(lambda:RUN.rm(gen))
        GS.run_gates(m,'nset',PL.POLICY,GS.Ctx(ROOT,P,m.file('nset'),m=m,id='nset'))
        self.rec=D.Receipt('narration',cl['key'],'fixture-1',1,snap,(MG.fresh_ref(m,'nset'),),True)
        self.mgr.finish(cl['claim_id'],'worker',receipt=self.rec,verify_receipt=lambda mm,s,r:LN.proven(mm,'nset',z))
        self.assertEqual(self.mgr.status()['jobs']['narration']['state'],'REVIEW')
    def sign(self,who='reviewer'):
        self.m._load()
        # Actual signed scope row, exact registered original narration source aliases.
        scope,*_=SR.scope(self.m,*self.f.args);review=self.f.review
        e=SR.row(self.m,*self.f.args,review);self.m.record('nset',SR.GATE,'PASS',[e],rule_version=SR.RULES,by=self.f.signers[who])
    def test_actual_rewitness_and_restart(self):
        self.sign()
        old,oldq=self.mgr.load();res=self.mgr.rewitness('narration',self.project,self.pin);self.assertEqual(res['state'],'REWITNESSED')
        new,q=self.mgr.load();self.assertEqual(new['events'][:-1],old['events']);self.assertEqual(q['claims'],oldq['claims']);self.assertEqual(q['costs'],oldq['costs']);self.assertEqual(q['ordinals'],oldq['ordinals'])
        self.assertEqual(self.mgr.status()['jobs']['dependent']['state'],'READY')
        RW._LIVE.clear();GS.reset_witness(self.m)
        self.assertEqual(self.mgr.status()['jobs']['narration']['state'],'REVIEWED_PENDING_REWITNESS');self.assertEqual(self.mgr.status()['jobs']['dependent']['state'],'BLOCKED')
        self.assertEqual(self.mgr.rewitness('narration',self.project,self.pin)['state'],'CURRENT_REWITNESS')
        c=self.mgr.claim('dependent','worker',self.mgr.snapshot_for('dependent'),10**9);self.assertEqual(c['ordinal'],1)
    def test_foreign_reviewer_and_changed_source(self):
        self.sign('owner')
        with self.assertRaises((ValueError,SystemExit)):self.mgr.rewitness('narration',self.project,self.pin)
        self.sign()
        original=self.project.read_bytes();self.project.write_bytes(original+b' ')
        with self.assertRaises((ValueError,SystemExit)):self.mgr.rewitness('narration',self.project,self.pin)
        self.project.write_bytes(original)
        self.guard.write_text('{"test":2}')
        with self.assertRaises((ValueError,SystemExit)):self.mgr.rewitness('narration',self.project,self.pin)
        self.guard.write_text('{"test":1}')
        # Exact static data is not a selected narration role and is not
        # silently covered by an arbitrary command or undeclared read.
        import json
        p=json.loads(original);st=next(s for s in p['stages'] if s['id']=='narration')
        omit=st['guard_inputs'][0];st['guard_inputs'].remove(omit);st['needs'].remove('static-0')
        self.project.write_bytes(MG.canonical(p));_,_,_,_,loose=LN.required(self.project,self.m.root)
        self.assertTrue(any(x[0]=='narration' and 'run_table.json' in x[2] for x in loose))
        st['run']=['{py}','studio/run.py','narration-set']
        self.project.write_bytes(MG.canonical(p))
        with self.assertRaises(RUN.Invalid):RUN.load(self.project,self.m.root)
if __name__=='__main__':unittest.main(verbosity=2)
