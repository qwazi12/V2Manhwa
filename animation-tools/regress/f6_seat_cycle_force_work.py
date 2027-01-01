"""Live independent registered draft seat-force procurement controls."""
import json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
from regress.f6_seat_cycle import fixture
from regress.f6_motion_worker import layout_doc
from regress.f6_terminal_route import write,snap,ctx
from motion import seat_cycle_force_work as F,seat_cycle_record as SR,stage as ST,solve as SOL,worker as W
from manifest import Manifest
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    def test_registered_two_draft_work_orders(self):
        with tempfile.TemporaryDirectory() as td:
            for k in (0,1):
                h=Path(td)/str(k);h.mkdir();P,L,rig,a,r=fixture(h,k);S=ST.from_plan(P,L);M,why=SOL.solve(S,{S['people'][0]['skeleton']:str(rig)});self.assertIsNotNone(M,why)
                m=Manifest(h/'manifest.json',project='disposable-seat-force-work-'+str(k));pp=write(h/'plan.json',P);lp=write(h/'layout.json',layout_doc(P,pp.read_bytes(),L));sd=h/'.store'/'stage'/'version1'/'stage';md=h/'.store'/'motion'/'version1'/'motion';sd.mkdir(parents=True);md.mkdir(parents=True);sp=write(sd/'stage.json',S);mp=write(md/'motion.json',M)
                sem=['plan','layout','stage','rig','model','motion']
                for i,kind,f,parents in (('plan','plan-2',pp,()),('layout','metric-layout',lp,('plan',)),('stage','stage',sp,('plan','layout')),('rig','skeleton',rig,()),('model','data',W.MODEL,()),('motion','motion',mp,tuple(sem[:-1]))):
                    m.register(i,kind,str(f.relative_to(h)) if i in ('stage','motion') else str(f),parents=list(parents),draft=True)
                rs=write(sd/'receipt.json',{'fixture':'derived stage sibling'});rm=write(md/'receipt.json',{'fixture':'derived motion sibling'});m.register('stage-report','report',str(rs.relative_to(h)),parents=['plan','layout'],draft=True);m.register('motion-report','report',str(rm.relative_to(h)),parents=sem[:-1],draft=True);reports=['stage-report','motion-report']
                code=list(F.CODE);cids=['src:'+x for x in code];m.register_source_batch([(i,'code',str(R/v)) for i,v in zip(cids,code)])
                q=SR.build(snap(m,sem+cids+reports),diagnostic=True);f=write(h/'proof.json',q);m.register('proof',SR.KIND,str(f),parents=sem+cids+reports,draft=True)
                ids=sem+['proof'];guards=cids+reports;decl=F.declaration('force-work')
                # Actual source gate must run independently in this process.
                with self.assertRaisesRegex(ValueError,'current independent'):F.source(m,ids,guards)
                live=GS.run_gates(m,'proof',PL.POLICY,ctx(m,'proof'));self.assertEqual(live['seat-cycle'],'PASS',live)
                order=F.source(m,ids,guards);self.assertEqual(set(order['nonsemantic_report_siblings']['selected']),set(reports));self.assertEqual(set(order['nonsemantic_report_siblings']['proof']),set(reports));self.assertFalse(order['production_eligible']);self.assertEqual(order['recipe']['source_effects']['sit'],P['timing']['actions'][a['id']]['effect']*10)
                self.assertEqual(order['recipe']['source_effects']['rise'],P['timing']['actions'][r['id']]['effect']*10)
                self.assertEqual(order['model_status'],'NOT_EVALUATED_WITHOUT_EXACT_INDEPENDENT_CALIBRATION')
                out=h/'work';F.stage_metadata(m,R,{},ids,guards,out,decl);m.register('force-work',F.KIND,str(out/decl['path']),parents=ids,guard_parents=guards,draft=True)
                self.assertEqual(F.gate(ctx(m,'force-work'))[0]['verdict'],'PASS');self.assertEqual(json.loads(m.file('force-work').read_bytes()),order)
                routed=GS.run_gates(m,'force-work',PL.POLICY,ctx(m,'force-work'));self.assertEqual(routed[F.GATE],'PASS',routed)
                a=m.d['artifacts']['force-work'];self.assertTrue(a['draft']);self.assertTrue(GS.witness_rows(m,'force-work',a['version'],a['fp'],F.GATE,F.RULES))
                # Missing role and guard-only rig cannot replace exact data.
                with self.assertRaises(ValueError):F.source(m,[i for i in ids if i!='rig'],cids)
                with self.assertRaises(ValueError):F.source(m,[i for i in ids if i!='rig'],cids+['rig'])
                # Foreign source proof claims and stale ancestry fail.
                foreign=write(h/'foreign.json',dict(q,motion_sha256='0'*64));m.register('foreign-proof',SR.KIND,str(foreign),parents=sem+cids+reports,draft=True)
                with self.assertRaises(ValueError):F.source(m,sem+['foreign-proof'],cids)
                m.register('non-draft-work',F.KIND,str(out/decl['path']),parents=ids,guard_parents=guards,draft=False)
                self.assertEqual(F.gate(ctx(m,'non-draft-work'))[0]['verdict'],'FAIL')
                # Altering selected rig registration invalidates exact proof
                # and work receipt even when byte content is unchanged.
                m.register('rig','skeleton',str(rig),draft=False)
                with self.assertRaises(ValueError):F.source(m,ids,guards)
                self.assertEqual(F.gate(ctx(m,'force-work'))[0]['verdict'],'FAIL')
                print('actual registered seat cycle procurement hold',k,order['recipe']['samples_n'],order['recipe']['source_effects'],flush=True)
class ReportControls(unittest.TestCase):
    def test_exact_report_sibling_only(self):
        with tempfile.TemporaryDirectory() as td:
            h=Path(td);m=Manifest(h/'manifest.json',project='receipt-sibling-disposable');f=write(h/'plan.json',{});m.register('plan','plan-2',str(f),draft=True)
            d=h/'.store'/'stage'/'version1'/'stage';d.mkdir(parents=True)
            stage=write(d/'stage.json',{});receipt=write(d/'receipt.json',{'fixture':'same immutable generation'})
            m.register('stage','stage',str(stage.relative_to(h)),parents=['plan'],draft=True);m.register('receipt','report',str(receipt.relative_to(h)),parents=['plan'],draft=True)
            self.assertEqual(F.report_siblings(m,['stage'],['receipt']),{'receipt':'stage'})
            wrong=h/'.store'/'stage'/'version2'/'stage';wrong.mkdir(parents=True);r=write(wrong/'receipt.json',{})
            m.register('foreign','report',str(r.relative_to(h)),parents=['plan'],draft=True)
            self.assertRaises(ValueError,F.report_siblings,m,['stage'],['foreign'])
            m.register('receipt','report',str(receipt.relative_to(h)),parents=[],draft=True)
            self.assertRaises(ValueError,F.report_siblings,m,['stage'],['receipt'])
            m.register('receipt','report',str(receipt.relative_to(h)),parents=['plan'],draft=False)
            self.assertRaises(ValueError,F.report_siblings,m,['stage'],['receipt'])
if __name__=='__main__':unittest.main(verbosity=2)
