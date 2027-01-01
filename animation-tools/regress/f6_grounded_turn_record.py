"""Actual registered independent native target-turn proof and negative roles."""
import copy,json,sys,tempfile,unittest,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from motion import grounded_turn_record as G,worker as W,solve as S
from regress.f6_grounded_turn import fixture
from regress.f6_motion_worker import layout_doc,ENV
from regress.f6_terminal_route import snap,ctx,write
from manifest import Manifest
CODE=['motion/grounded_turn_record.py','motion/grounded_turn.py','motion/stage.py','motion/solve.py','gates/support.py','gates/temporal.py','gates/grasp.py','gates/foot_clearance.py']
def registered(root,k):
    p,L,st,rigs,a=fixture(root,k);key,rig=next(iter(rigs.items()));m,why=S.solve(st,rigs)
    if m is None:raise AssertionError(why)
    pp=write(root/'plan.json',p);lp=write(root/'layout.json',layout_doc(p,pp.read_bytes(),L));sp=write(root/'stage.json',st);mp=write(root/'motion.json',m)
    M=Manifest(root/'manifest.json',project='grounded-target-turn-'+str(k))
    for i,kind,f,parents in (('plan','plan-2',pp,()),('layout','metric-layout',lp,('plan',)),('stage','stage',sp,('plan','layout')),('rig','skeleton',rig,()),('model','data',W.MODEL,()),('motion','motion',mp,('plan','layout','stage','model','rig'))):
        M.register(i,kind,str(f),parents=list(parents),draft=True)
    codeids=['src:'+v for v in CODE];M.register_source_batch([(i,'code',str(R/v)) for i,v in zip(codeids,CODE)]);ids=['plan','layout','stage','rig','model','motion',*codeids]
    f=write(root/'snapshot.json',snap(M,ids));out=root/'proof-attempt'
    r=subprocess.run([sys.executable,'-I',str(R/'motion/grounded_turn_record.py'),'--inputs',str(f),'--output',str(out),'--diagnostic'],cwd=R,env=ENV,capture_output=True,text=True,timeout=600)
    if r.returncode:raise AssertionError(r.stdout[-1200:]+r.stderr[-1200:])
    pf=out/'proof.json';M.register('proof',G.KIND,str(pf),parents=ids,draft=True)
    return M,ids,json.loads(pf.read_bytes()),a
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name).resolve();c.results=[]
        for k in (0,1):
            h=c.root/str(k);h.mkdir();c.results.append(registered(h,k));print('recorded actual target turn',k,c.results[-1][2]['status'],flush=True)
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_registered_two_target_turn_proofs(self):
        for M,ids,r,a in self.results:
            self.assertEqual(r['status'],'REPRODUCED_NATIVE_DIAGNOSTIC');self.assertFalse(r['production_eligible'])
            self.assertEqual(r['witness'][a['id']]['source_effect_i'],390);self.assertLess(r['witness'][a['id']]['effect_target_error_deg'],2)
            self.assertEqual(G.gate(ctx(M,'proof'))[0]['verdict'],'PASS')
            self.assertTrue(G.production_hold(M,['motion','proof'],[]))
    def test_stale_foreign_and_guard_only_target_turn_refuse(self):
        M,ids,r,a=self.results[0];E=snap(M,ids)
        with self.assertRaises(ValueError):G.build(E)
        F=snap(self.results[1][0],self.results[1][1])
        with self.assertRaises(Exception):G.build(dict(E,rig=F['rig']),diagnostic=True)
        with self.assertRaises(Exception):G.build({i:v for i,v in E.items() if i!='stage'},diagnostic=True)
        f=M.file('proof');M.register('guarded',G.KIND,str(f),parents=[i for i in ids if i!='rig'],guard_parents=['rig'],draft=True)
        self.assertEqual(G.gate(ctx(M,'guarded'))[0]['verdict'],'FAIL')
        wrong=dict(r,production_eligible=True);f=write(M.root/'forged.json',wrong);M.register('forged',G.KIND,str(f),parents=ids,draft=True)
        self.assertEqual(G.gate(ctx(M,'forged'))[0]['verdict'],'FAIL')
        m=json.loads(M.file('motion').read_bytes());o=next(x for x in m['objects'] if x['id']==a['target']);o['transforms'][0]['p'][1]+=.2
        f=write(M.root/'moved-target.json',m);M.register('foreign-motion','motion',str(f),parents=['plan','layout','stage','model','rig'],draft=True)
        with self.assertRaisesRegex(ValueError,'target transform'):G.build(snap(M,[i for i in ids if i!='motion']+['foreign-motion']),diagnostic=True)
if __name__=='__main__':unittest.main(verbosity=2)
