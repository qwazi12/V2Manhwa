"""Pure typed model/partition + actual temporary Manifest root lifecycle.
Mocked signature checks exercise metadata only; no actual signatures,
provider executable invocation, images or credits."""
import sys,tempfile,copy,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from studio import run as RUN,studio_app as APP,department_graph as DG,production_contract as P,provider_guard as G
from world import native_environment_intent as N,environment_art_dispatch as E,native_layout_authoring as NLA
from assets import design_dispatch as DD
from finish import production_cels as PC
from manifest import Manifest
from motion import worker as W
import f_environment_art_jobs as F
H='a'*64;Q='b'*64
def pin(id,k,h=H):return dict(id=id,kind=k,version=1,fp=H,sha256=h)
class Tests(unittest.TestCase):
    def setUp(self):
        f=F.Tests();f.setUp();f.ref.pop('fingerprint',None);f.ref.update(kind='data',fp=H);f.proof['claims']['/locations/0/id']['evidence']['artifact']=f.ref
        self.work=f.work();self.wp=pin('work','environment-art-work-orders');self.ref=f.ref
        self.tools={k:pin(k,k) for k in N.TOOL}
        self.model=dict(format=N.MODEL,provider='codex',model='image-model',version='one',adapter='fixed',tool='tool',executable_sha256=H)
        self.command=dict(format='provider-art-command-1',provider='codex',operation='generate-image',model='image-model',executable='/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex',executable_sha256=H,executable_version='one',config_sha256=H,auth_channel=G.PROVIDERS['codex'],environment=G.ENV,input_contract=DD.JOB_KIND,input_format=DD.FORMAT,input_rule=DD.RULES,output_contract=DD.RAW_KIND,transport='enrolled-fixed-art-transport',shell=False)
        self.rp=pin('request',N.REQUEST)
        self.req=dict(format=N.REQUEST+'-1',work_order=self.wp,tools=self.tools,source_grant={'event':'existing'},model=N.model_scope(self.model,self.command,self.tools),jobs=N.work_roster(self.work))
        ids=[j['id'] for j in self.req['jobs']];groups=[sorted(ids[:1]),sorted(ids[1:])]
        self.p=dict(format=N.PACKET,request=self.rp,author='owner',partitions=[dict(id=N.partition_id(self.wp,x),work_jobs=x) for x in groups])
    def test_exact_design_command_never_cel(self):
        self.assertEqual(N.model_scope(self.model,self.command,self.tools)['model'],'image-model')
        for mut in (dict(input_contract='production-cel-job-set'),dict(output_contract='production-art-raw'),dict(executable_version='other'),dict(config_sha256=Q),dict(shell=True)):
            with self.assertRaises(ValueError):N.model_scope(self.model,{**self.command,**mut},self.tools)
        with self.assertRaises(ValueError):N.model_scope(dict(self.model,adapter='dry_run'),self.command,self.tools)
    def test_complete_disjoint_partition_and_alias_refusal(self):
        by=N.partitions(self.p,self.req,self.rp);self.assertEqual(sum(len(v) for v in by.values()),len(self.req['jobs']))
        p=copy.deepcopy(self.p);p['partitions'].pop()
        with self.assertRaisesRegex(ValueError,'complete'):N.partitions(p,self.req,self.rp)
        p=copy.deepcopy(self.p);p['partitions'].append(copy.deepcopy(p['partitions'][0]))
        with self.assertRaisesRegex(ValueError,'duplicate'):N.partitions(p,self.req,self.rp)
        p=copy.deepcopy(self.p);p['request']['sha256']=Q
        with self.assertRaisesRegex(ValueError,'owner'):N.partitions(p,self.req,self.rp)
    def test_current_response_exact_owner_review_and_partition(self):
        a={**self.rp,'parents':[],'guard_parents':[]};rec={'request':(None,a)}
        ov=dict(by='owner',event='o',key_id='owner-key',evidence=N.owner_evidence(self.p))
        rv=dict(by='reviewer',event='r',key_id='review-key',evidence=N.reviewer_evidence(self.p))
        part=self.p['partitions'][0]['id']
        with patch.object(NLA,'grant'),patch.object(PC,'approved'),patch.object(N,'context',return_value=self.req),patch.object(N,'data',return_value=self.req),patch.object(N,'signed',side_effect=[ov,rv]):
            d=N.result(None,None,rec,['request'],[],part);self.assertEqual(d['tools'],self.tools);self.assertEqual(d['intent']['work_jobs'],self.p['partitions'][0]['work_jobs']);self.assertFalse(d['provider_authorized'])
        for bad in ({**rv,'key_id':ov['key_id']},{**rv,'evidence':N.reviewer_evidence(dict(self.p,author='other'))}):
            with patch.object(NLA,'grant'),patch.object(PC,'approved'),patch.object(N,'context',return_value=self.req),patch.object(N,'data',return_value=self.req),patch.object(N,'signed',side_effect=[ov,bad]):
                with self.assertRaisesRegex(ValueError,'independent'):N.result(None,None,rec,['request'],[],part)
    def test_legacy_raw_intent_actual_dispatch_refused(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'legacy.json';p.write_bytes(W.canon(dict(format=E.INTENT,model=self.req['model'],work_jobs=[])))
            rec={'legacy':(p,pin('legacy','data'))}
            with self.assertRaisesRegex(ValueError,'legacy late raw'):DD.derive_selected(None,None,rec,['legacy'],[])
    def test_typed_intent_work_order_exact_replay(self):
        want={'work_order':self.wp,'intent':dict(format=E.INTENT,model=self.req['model'],work_jobs=self.p['partitions'][0]['work_jobs'])}
        it=pin('intent',N.INTENT);rec={'work':(None,self.wp),'intent':(None,it),'source':(None,self.ref)}
        class M:
            def _upstream(self,i):return {'source'}
        with patch.object(PC,'approved'),patch.object(N,'replay',return_value=want),patch.object(E.EJ,'data',return_value=self.work):
            d=E.derive_selected(M(),None,rec,list(rec),[],'intent',None);self.assertEqual(d['intent'],it);self.assertFalse(d['provider_authorized'])
            with self.assertRaisesRegex(ValueError,'caller-supplied'):E.derive_selected(M(),None,rec,list(rec),[],'intent',want['intent'])
        bad={**want,'work_order':{**self.wp,'sha256':Q}}
        with patch.object(PC,'approved'),patch.object(N,'replay',return_value=bad):
            with self.assertRaisesRegex(ValueError,'foreign exact'):E.derive_selected(M(),None,rec,list(rec),[],'intent',None)
    def test_no_new_source_root_and_exact_native_profile(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t);m=Manifest(base/'manifest.json','test-env')
            def reg(i,k,parents=()):
                (base/(i+'.json')).write_bytes(W.canon({'metadata':i}));m.register(i,k,i+'.json',parents=list(parents))
            reg('source','data')
            for k in N.TOOL:reg(k,k)
            before=m.source_scope();reg('work','environment-art-work-orders',['source']);reg('request',N.REQUEST,['work',*N.TOOL]);reg('intent',N.INTENT,['request'])
            self.assertEqual(m.source_scope(),before)
            reg('late-raw','data');self.assertNotEqual(m.source_scope(),before)
        for src,mode in (('typed-text','native-generated'),('chapter-package','native-generated'),('chapter-package','native-reuse')):
            roles=P.requirements(src,'wordless',['actor'],[24,48,60],character_mode=mode)
            self.assertEqual(roles[N.INTENT].mode,'production');self.assertEqual(roles[N.INTENT].direct,(N.REQUEST,));self.assertIn('environment-tool-provider-command-input',roles[N.REQUEST].direct)
            self.assertEqual(roles['environment-tool-provider-command'].direct,('environment-tool-provider-command-input',))
            self.assertNotIn('art-provider-command-input',roles[N.REQUEST].direct)
            self.assertNotIn('art-provider-command',roles[N.REQUEST].direct)
        for mode,n in ((N.REQUEST,5),(N.INTENT,1)):
            params=dict(output_id='out',**({'partition':self.p['partitions'][0]['id']} if mode==N.INTENT else {}))
            worker,department,outputs=DG.declaration(mode,'s',params);stage=dict(id='s',run=['{py}',worker,mode],inputs=[str(j) for j in range(n)],makes=outputs,department=department)
            self.assertEqual(RUN.coordinator_mode(stage),mode);self.assertFalse(RUN.media_stage(stage));APP.verify_data_graph({'stages':[stage]})
if __name__=='__main__':unittest.main()
