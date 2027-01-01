"""Actual runner and package code must share one current machine authority.
Code-only JSON intent and disposable manifest; no media or owner approval.
"""
import subprocess,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BODY='''
import sys,tempfile,json
from pathlib import Path
R=Path.cwd();sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress')]
{imports}
import keys
for a,b in ((G,gg),(P,pp),(M,mm),(S,ss)):
 assert a is b, (a.__name__,b.__name__)
with tempfile.TemporaryDirectory() as t:
 h=Path(t);out=h/'out';out.mkdir();trust,_=keys.make(h/'keys',{{'fixture-owner':'owner'}})
 m=M.Manifest(out/'manifest.json',project='runtime-identity',trust=trust)
 assert isinstance(m,mm.Manifest)
 p=out/'intent.json';p.write_text(json.dumps(dict(format='audio-intent-1',narration='wordless',effects=True,reason='disposable exact JSON fixture')))
 m.register('intent','audio-intent',p.name,draft=False)
 c=G.Ctx(R,dict(name=m.project,stages=[]),p,m=m,id='intent');q=G.run_gates(m,'intent',P.POLICY,c)
 assert q['audio-intent']=='PASS',q
 a=m.d['artifacts']['intent'];rv=P.POLICY['gates']['audio-intent']['audio-intent']
 assert gg.witness_rows(m,'intent',a['version'],a['fp'],'audio-intent',rv) is not None
 assert G.witness_rows(m,'intent',a['version'],a['fp'],'audio-intent',rv)==gg.witness_rows(m,'intent',a['version'],a['fp'],'audio-intent',rv)
 p.write_text(p.read_text()+' ');m.register('intent','audio-intent',p.name,draft=False)
 assert gg.witness_rows(m,'intent',a['version'],a['fp'],'audio-intent',rv) is None
'''
class Tests(unittest.TestCase):
    def test_actual_shared_current_witness_in_both_import_orders(self):
        direct='import gateset as G,policy as P,manifest as M,signer as S';package='from studio import gateset as gg,policy as pp,manifest as mm,signer as ss'
        for imports in (direct+'\n'+package,package+'\n'+direct):
            with self.subTest(imports=imports):
                p=subprocess.run([sys.executable,'-c',BODY.format(imports=imports)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=40)
                self.assertEqual(p.returncode,0,p.stdout+p.stderr)
if __name__=='__main__':unittest.main(verbosity=2)
