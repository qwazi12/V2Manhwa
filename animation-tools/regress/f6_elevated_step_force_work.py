"""Live independent registered draft elevation force procurement controls."""
import json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
from regress.f6_elevated_step import fixture
from regress.f6_motion_worker import layout_doc
from regress.f6_terminal_route import write,snap,ctx
from motion import elevated_step_force_work as F,elevated_step_record as SR,stage as ST,solve as SOL,worker as W
from manifest import Manifest
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    def test_registered_two_draft_work_orders(self):
        with tempfile.TemporaryDirectory() as td:
            for k in (0,1):
                h=Path(td).resolve()/str(k);h.mkdir();P,L,rig,a=fixture(h,k);S=ST.from_plan(P,L);M,why=SOL.solve(S,{S['people'][0]['skeleton']:str(rig)});self.assertIsNotNone(M,why)
                m=Manifest(h/'manifest.json',project='disposable-elevated-force-work-'+str(k));pp=write(h/'plan.json',P);lp=write(h/'layout.json',layout_doc(P,pp.read_bytes(),L));sd=h/'.store'/'stage'/'version1'/'stage';md=h/'.store'/'motion'/'version1'/'motion';sd.mkdir(parents=True);md.mkdir(parents=True);sp=write(sd/'stage.json',S);mp=write(md/'motion.json',M)
                sem=['plan','layout','stage','rig','model','motion']
                for i,kind,f,parents in (('plan','plan-2',pp,()),('layout','metric-layout',lp,('plan',)),('stage','stage',sp,('plan','layout')),('rig','skeleton',rig,()),('model','data',W.MODEL,()),('motion','motion',mp,tuple(sem[:-1]))):
                    m.register(i,kind,str(f.relative_to(h)) if i in ('stage','motion') else str(f),parents=list(parents),draft=True)
                rs=write(sd/'receipt.json',{'fixture':'derived stage sibling'});rm=write(md/'receipt.json',{'fixture':'derived motion sibling'});m.register('stage-report','report',str(rs.relative_to(h)),parents=['plan','layout'],draft=True);m.register('motion-report','report',str(rm.relative_to(h)),parents=sem[:-1],draft=True);reports=['stage-report','motion-report']
                code=list(F.CODE);cids=['src:'+x for x in code];m.register_source_batch([(i,'code',str(R/v)) for i,v in zip(cids,code)])
                q=SR.build(snap(m,sem+cids+reports),diagnostic=True);f=write(h/'proof.json',q);m.register('proof',SR.KIND,str(f),parents=sem+cids+reports,draft=True)
                ids=sem+['proof'];guards=cids+reports;decl=F.declaration('force-work')
                # Actual source gate must run independently in this process.
                with self.assertRaisesRegex(ValueError,'current independent'):F.source(m,ids,guards)
                live=GS.run_gates(m,'proof',PL.POLICY,ctx(m,'proof'));self.assertEqual(live['elevated-step'],'PASS',live)
                order=F.source(m,ids,guards);self.assertEqual(set(order['nonsemantic_report_siblings']['selected']),set(reports));self.assertEqual(set(order['nonsemantic_report_siblings']['proof']),set(reports));self.assertFalse(order['production_eligible']);self.assertEqual(order['recipe']['steps'][a['id']]['effect_i'],P['timing']['actions'][a['id']]['effect']*10)
                self.assertEqual(order['model_status'],'NOT_EVALUATED_WITHOUT_EXACT_INDEPENDENT_CALIBRATION')
                out=h/'work';F.stage_metadata(m,R,{},ids,guards,out,decl);m.register('force-work',F.KIND,str(out/decl['path']),parents=ids,guard_parents=guards,draft=True)
                self.assertEqual(F.gate(ctx(m,'force-work'))[0]['verdict'],'PASS');self.assertEqual(json.loads(m.file('force-work').read_bytes()),order)
                routed=GS.run_gates(m,'force-work',PL.POLICY,ctx(m,'force-work'));self.assertEqual(routed[F.GATE],'PASS',routed)
                record=m.d['artifacts']['force-work'];self.assertTrue(record['draft']);self.assertTrue(GS.witness_rows(m,'force-work',record['version'],record['fp'],F.GATE,F.RULES));self.assertTrue(SR.production_hold(m,['motion','proof','force-work'],['renderrequest']))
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
                print('actual registered elevated-step procurement hold',k,order['recipe']['samples_n'],order['recipe']['steps'][a['id']]['effect_i'],flush=True)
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
class RouteControls(unittest.TestCase):
    def test_exact_registered_graph_policy_operator(self):
        from studio import production_contract as PC,department_graph as DG,studio_app as APP
        import run as RUN
        self.assertEqual(PL.POLICY['gates'][F.KIND][F.GATE],F.RULES);self.assertEqual(GS.ROUTES[F.KIND][F.GATE][0],F.gate);self.assertEqual(PL.POLICY['gates'][SR.KIND]['source-authority'],'not-built');self.assertNotIn(F.KIND,RUN.MEDIA_MODES)
        for mode in ('typed-text','chapter-package'):
            q=PC.requirements(mode,'wordless',['one','two'],[24,48,60],character_mode='native-generated')
            self.assertEqual(q[F.KIND].mode,'diagnostic');self.assertIn(SR.KIND,q[F.KIND].direct);self.assertNotIn(F.KIND,q['motion'].direct)
        with tempfile.TemporaryDirectory() as td:
            home=Path(td).resolve();p={'name':'diagnostic-elevation-force-graph','fps':[24,48,60],'stages':[]}
            for i,k in [('plan','plan-2'),('layout','metric-layout'),('stage','stage'),('motion','motion'),('rig','skeleton')]:
                makes=[dict(id=i,kind=k,path=i+'/'+i+'.json')]
                if i in ('stage','motion'):makes.append(dict(id=i+'-report',kind='report',path=i+'/receipt.json'))
                p['stages'].append(dict(id=i,department='motion',needs=[],run=['{py}','motion/worker.py','{inputs}','{stage}'],makes=makes,diagnostic=True))
            p['stages'].append(dict(id='model',department='motion',files=[str(home/'model.json')],kind='data'))
            deps=['plan','layout','stage','motion','rig','model'];ids=['plan','layout','stage','motion','rig','src:model.json']
            a=dict(id='proof',mode=SR.KIND,needs=deps,inputs=ids,params={'output_id':'proof'})
            b=dict(id='work',mode=F.KIND,needs=deps+['proof'],inputs=ids+['proof'],params={'output_id':'work'})
            z=DG.extend(p,[a,b],home)['project'];proof,work=z['stages'][-2:]
            self.assertTrue(proof['diagnostic']);self.assertTrue(work['diagnostic']);self.assertEqual(RUN.coordinator_mode(work),F.KIND)
            self.assertEqual(set(work['guard_inputs']),{'stage-report','motion-report'});self.assertTrue(APP.verify_data_graph({'stages':[proof,work]}))
            for changed in (dict(b,inputs=[x for x in b['inputs'] if x!='rig']),dict(b,inputs=[x for x in b['inputs'] if x!='proof'])):
                with self.assertRaises(ValueError):DG.extend(p,[a,changed],home)
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(work,diagnostic=False))
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[dict(proof,diagnostic=False)]})
    def test_actual_ordinary_factory_procurement(self):
        from regress.f6_elevated_step_record import make,run
        from regress.f6_motion_worker import row,artifact
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve();project,out,P=make(root)
            k=next(i for i,s in enumerate(P['stages']) if s['id']==F.KIND);P['stages']=P['stages'][:k+1]
            # Stop before any render/camera/media; exact actual work output.
            project.write_bytes(W.canon(P));proc,rep,m=run(project,out)
            for sid in ('metric-layout','stage','motion',SR.KIND,F.KIND):
                q=row(rep,sid);self.assertIn(q['state'],('RAN','CURRENT'),(q,proc.stderr[-1000:],((out/'logs'/f'{sid}.log').read_text()[-1800:] if (out/'logs'/f'{sid}.log').is_file() else '')))
            self.assertEqual(row(rep,SR.KIND)['gates'][SR.KIND]['elevated-step'],'PASS');self.assertEqual(row(rep,F.KIND)['gates'][F.KIND][F.GATE],'PASS')
            q=artifact(out,m,F.KIND);self.assertFalse(q['production_eligible']);self.assertTrue(m['artifacts'][F.KIND]['draft']);self.assertEqual(q['model_status'],'NOT_EVALUATED_WITHOUT_EXACT_INDEPENDENT_CALIBRATION')
            self.assertTrue(rep['release']['blocked']);self.assertEqual(q['recipe']['steps']['a02']['effect_i'],400)
            self.assertEqual(set(q['nonsemantic_report_siblings']['selected']),{'stage-evidence','motion-evidence'})
            print('actual ordinary elevation procurement',row(rep,F.KIND)['gates'][F.KIND],q['recipe']['samples_n'],flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
