"""No media: independently exercise the pack/visual gate composition seam.
Exact technical geometry/signature derivation is stubbed, never approved art.
"""
import sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from assets import pack_gate as G,pack_visual_review as V,original_provenance as OP
from motion import worker as W
import policy,gateset as GS
class Tests(unittest.TestCase):
    def test_technical_gate_yields_only_to_actual_precise_visual_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);paths={}
            for name in ('sheet','skeleton','catalog'):
                p=base/(name+'.json');p.write_bytes(W.canon(dict(fixture=name)));paths[name]=p
            p=base/'pack.json';p.write_bytes(W.canon({k:dict(file=v.name,sha256=W.sha(v.read_bytes())) for k,v in paths.items()}));paths['pack']=p
            A={k:dict(id=k,draft=False,kind='asset-pack' if k=='pack' else 'data',sha256=W.sha(v.read_bytes()),version=1,fp='a'*64) for k,v in paths.items()};M=SimpleNamespace(path=base/'manifest.json',project='fixture',trust=None,d=dict(artifacts=A));C=SimpleNamespace(m=M,id='pack',file=p,project={},root=ROOT,found=lambda i,g:'PASS');records={k:(v,A[k]) for k,v in paths.items()}
            refs=(M,records,base,paths['sheet'],paths['skeleton'],paths['catalog'],base,None,None,set(paths),'sheet','skeleton','catalog')
            with patch.object(G,'_record_refs',return_value=refs),patch.object(G,'Manifest',return_value=M),patch.object(G,'_closure',return_value=records),patch.object(OP,'current_context',return_value=None),patch.object(G.P,'verify',return_value={'actor':'disposable-fixture'}):
                self.assertTrue(G.visual_successor_live())
                # Before the fix PAC-03 always blocked the technical gate,
                # preventing the separate visual checker from even issuing
                # scopes. This test asserts the technical route only.
                self.assertEqual([(r['rule'],r['verdict']) for r in G.gate(C)],[('PAC-01','PASS'),('PAC-02','PASS')])
                self.assertIn('visual-art',policy.POLICY['gates']['asset-pack']);self.assertIs(GS.routed('asset-pack','visual-art')[0],V.gate)
                with patch.dict(policy.POLICY['gates'],{'asset-pack':{'pack':G.RULES,'visual-art':'not-built'}}):
                    self.assertFalse(G.visual_successor_live());self.assertEqual(G.gate(C)[-1]['rule'],'PAC-03');self.assertEqual(G.gate(C)[-1]['verdict'],'NEEDS REVIEW')
                with patch.dict(GS.ROUTES,{'asset-pack':{'pack':GS.ROUTES['asset-pack']['pack']}}):
                    self.assertFalse(G.visual_successor_live());self.assertEqual(G.gate(C)[-1]['verdict'],'NEEDS REVIEW')
                # Exact C2/catalog witness cannot be waived by separate route.
                C.found=lambda i,g:None
                self.assertEqual(G.gate(C)[-1]['rule'],'PAC-02');self.assertEqual(G.gate(C)[-1]['verdict'],'NEEDS REVIEW')
if __name__=='__main__':unittest.main(verbosity=2)
