"""Read-only metadata-only non-enrollment and exact scope controls."""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from studio import provider_live_gates as L
from finish import production_cels as PC
from manifest import Manifest
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    def test_refuses_fixture_or_absent_authority(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'project';p.mkdir();m=Manifest(p/'manifest.json','test',trust=Path(d)/'not-enrolled')
            for n,k in enumerate(L.KINDS):
                f=p/f'{n}.json';f.write_text('{}');id=str(n);m.register(id,k,f.name)
                rows=L.gate(GS.Ctx(ROOT,{},f,m=m,id=id));self.assertEqual(rows[0]['verdict'],'NEEDS REVIEW');self.assertEqual(rows[0]['evidence']['kind'],'declared');self.assertFalse((p/'.private-art-dispatch').exists())
                route=next(x for x in PL.POLICY['gates'][k] if x.startswith('live-'))
                self.assertIsNotNone(GS.routed(k,route))
    def test_no_foreign_or_incomplete_delivery(self):
        a=dict(project='fixture',authorization_sha256='a'*64,provider_request_sha256='b'*64,adapter='codex',executable_sha256='c'*64,command_sha256='d'*64,scope_sha256='e'*64,reservation={'attempt_id':'try'},jobs=['one','two'])
        j={'jobs':[{'id':'one','canvas':[32,32]},{'id':'two','canvas':[48,48]}]}
        d=dict(format=PC.RECEIPT_EVIDENCE,project=a['project'],authorization_sha256=a['authorization_sha256'],provider_request_sha256=a['provider_request_sha256'],attempt_id='try',status='completed',adapter=a['adapter'],executable_sha256=a['executable_sha256'],command_sha256=a['command_sha256'],files=[{'job':'one','canvas':[32,32],'sha256':'f'*64,'bytes':100},{'job':'two','canvas':[48,48],'sha256':'0'*64,'bytes':200}])
        self.assertEqual(L.delivery_schema(a,j,d),d['files'])
        for wrong in (dict(d,attempt_id='foreign'),dict(d,files=d['files'][:1]),dict(d,files=[dict(d['files'][0],canvas=[31,32]),d['files'][1]]),dict(d,status='failed')):
            self.assertRaises(ValueError,L.delivery_schema,a,j,wrong)
if __name__=='__main__':unittest.main(verbosity=2)
