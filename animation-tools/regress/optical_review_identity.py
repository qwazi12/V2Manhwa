"""Exact detached and registered role separation, metadata-only test keys."""
import sys,unittest,tempfile,uuid,json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import keys
from finish import production_cels as PC
from studio import signer as SG
from render import optical_production as OP,native_optical_proof as NP,optical_physical_light as OPL,optical_metric_proof as MP,optical_calibrated_acquisition as CA,backend_qualification as BQ,optical_candidate as OC
from regress.backend_qualification import fake
H='a'*64
def pin(i,k):return dict(id=i,kind=k,version=1,fp=H,sha256='b'*64)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.trust,cls.people=keys.make(Path(cls.tmp.name)/'keys',{'owner':'owner','second':'owner','reviewer':'reviewer'})
        a=cls.trust/'allowed_signers';a.write_text(a.read_text()+a.read_text().splitlines()[0].replace('owner ','alias ',1)+'\n')
        r=cls.trust/'roles.json';v=json.loads(r.read_text());v['alias']='reviewer';r.write_text(json.dumps(v))
        cls.people['alias']=SG.Signer(cls.people['owner'].key,'alias')
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.events={};self.m=SimpleNamespace(project='fixture',trust=self.trust,ledger=lambda:self.events)
    def sign(self,f,person):
        k=self.people[person];f=dict(f,signer=k.principal,key_id=k.id,event=uuid.uuid4().hex,time='2000-01-01T00:00:00Z');return dict(f,sig=k.sign(SG.canon(f)))
    def pair(self,d,f,reviewer):
        for role,p in [('owner','owner'),('reviewer',reviewer)]:d[role]=self.sign(f(self.m,d,role),p)
        return d
    def test_optical_physical_and_pose_roles(self):
        for f,d in ((OPL.facts,dict(inputs=[pin('request','renderrequest')],output={'id':'light'},measurement={'test':'numeric'})),
                    (MP.reference_facts,dict(raster=pin('r','bloodshot-raster'),layer='arm',clock={'i':0})),
                    (CA.signatures,dict(inputs=[pin('request','renderrequest')],output={'id':'view'},payload={}))):
            OP.signatures(self.m,self.pair(dict(d),f,'reviewer'),f)
            for name in ('second','alias'):
                with self.assertRaises(PC.Invalid):OP.signatures(self.m,self.pair(dict(d),f,name),f)
            bad=self.pair(dict(d),f,'reviewer');bad['unbound_extra']='changed'
            with self.assertRaises(PC.Invalid):OP.signatures(self.m,bad,f)
    def test_native_optical_roles(self):
        a=pin('recipe',NP.R.KIND);d=dict(mode=NP.STYLE,observations=[])
        f=lambda m,d,role:NP.facts(m.project,d,a,role)
        NP.signatures(self.m,self.pair(dict(d),f,'reviewer'),a)
        for name in ('second','alias'):
            with self.assertRaises(PC.Invalid):NP.signatures(self.m,self.pair(dict(d),f,name),a)
    def test_actual_runtime_still_unenrolled(self):
        d,_=fake()
        for name,error in [('reviewer',PC.Hold),('second',PC.Invalid)]:
            d['reviewer']=self.sign(BQ.facts(self.m,d),name)
            with self.assertRaises(error):BQ.independent(self.m,d,{'sha256':H})
        self.assertFalse(BQ.CAPABILITIES);self.assertFalse(BQ._OBSERVED)
    def test_registered_production_review_owner_not_reviewer(self):
        from studio import run as RUN,gateset as G,policy as PL
        from render import optical_qualification as Q
        from manifest import Manifest
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'proof.json').write_text('{}');m=Manifest(p/'manifest.json',project='fixture',trust=self.trust);m.register('proof',Q.SOURCE,'proof.json')
            e=Q.CAPABILITIES[Q.SOURCE];gates=PL.POLICY['gates'][Q.SOURCE];a=m.d['artifacts']['proof'];rec={'proof':(p/'proof.json',a)}
            ev=[dict(rule='fixture',verdict='PASS',observed='temporary test signed metadata only')]
            m.record('proof',e['owner_gate'],'PASS',ev,rule_version=gates[e['owner_gate']],by=self.people['owner'])
            m.record('proof',e['reviewer_gate'],'PASS',ev,rule_version=gates[e['reviewer_gate']],by=self.people['second'])
            with patch.object(G,'witness_rows',side_effect=AssertionError('untrusted reviewer must not reach machine witness')):
                with self.assertRaises(ValueError):Q.verify_capabilities(m,rec,['proof'],{})
            m.record('proof',e['reviewer_gate'],'PASS',ev,rule_version=gates[e['reviewer_gate']],by=self.people['reviewer'])
            with patch.object(G,'witness_rows',return_value=[]):
                with self.assertRaisesRegex(PC.Hold,'witness absent'):Q.verify_capabilities(m,rec,['proof'],{})
    def test_private_optical_backend_owner_not_reviewer(self):
        refs=[pin('provider','provider'),pin('request','renderrequest'),pin('base','ledger'),pin('exe',OC.IB.EXE_KIND)]
        d=dict(format=OC.BACKEND+'-1',provider=refs[0],request=refs[1],base_ledger=refs[2],executable=refs[3],host={'system':'Darwin'},sandbox_sha256=H,policy_sha256=H,runtime_evidence_sha256=H,capability='absent',checked={x:True for x in OC.IB.CHECKS})
        a={'kind':OC.BACKEND,'draft':False}
        f=lambda m,d,role:OC.backend_facts(m,a,d,role)
        with patch.object(OC.IB,'host',return_value=d['host']),patch.object(OC.IB,'sha',side_effect=AssertionError('no runtime read')):
            for name,error in [('reviewer',PC.Hold),('second',PC.Invalid),('alias',PC.Invalid)]:
                with self.assertRaises(error):OC.authorize_backend(self.m,a,self.pair(dict(d),f,name),refs,None)
if __name__=='__main__':unittest.main()
