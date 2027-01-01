"""Two actual source-conditioned native head proofs, no media/provider."""
import copy,sys,tempfile,unittest,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from regress.f5_generality import contract,authored,numeric_skeleton
from regress.f6_terminal_route import write,snap,ctx
from regress.f6_motion_worker import ENV
from motion import head_action_record as H,layout as L,stage as ST,solve as SOL,worker as W
from manifest import Manifest
CASES=[
 dict(text='In a library, a librarian waits. The librarian looks at a shelf.',actors={'librarian':('small',0,0,0)},props={'shelf':(.5,3,[.3,1.6,.3])}),
 dict(text='In a market, a vendor waits. A customer waits. The customer nods to the vendor.',actors={'vendor':('tall',-1,0,75),'customer':('small',1,1,240)},props={})]
class Tests(unittest.TestCase):
    def test_two_registered_source_actions(self):
        with tempfile.TemporaryDirectory() as td:
            for k,case in enumerate(CASES):
                h=Path(td).resolve()/str(k);h.mkdir();paths={key:numeric_skeleton(h,key) for key in set(v[0] for v in case['actors'].values())}
                p=authored(case['text']);raw,c,ss=contract(p,case,paths)
                a=next(v for v in p['actions'] if v['verb'] in ('look','nod'));t=p['timing']['actions'][a['id']];lo,hi=[x*10 for x in t['f']];mid=t['effect']*10
                if a['verb']=='look':x={}
                else:x=dict(params={'nod_deg':13.,'nod_source':'explicit independent synthetic choreography; no actual anatomy calibration'})
                c['action_constraints'][a['id']]=dict(source='exact source timing and synthetic documented head choreography',**x)
                l=L.generate(raw,c,ss);want={'turn_to':[lo,mid],'hold':[mid,hi]} if k==0 else {'down':[lo,mid],'up':[mid,hi]};self.assertEqual(l['layout']['requests'][a['id']]['motion_phases'],want);self.assertTrue(any(v['field']=='requests.'+a['id']+'.derived_source_head_phases' for v in l['layout']['declared']));stage=ST.from_plan(p,l['layout']);self.assertFalse(ST.problems(stage),ST.problems(stage));m,why=SOL.solve(stage,paths);self.assertIsNotNone(m,why)
                # Actual ordinary native data roles; no source/visual standing.
                M=Manifest(h/'manifest.json',project='head-fixture-'+str(k));pp=write(h/'plan.json',p);lp=write(h/'layout.json',l);sp=write(h/'stage.json',stage);mp=write(h/'motion.json',m)
                for i,kind,f,parents in (('plan','plan-2',pp,()),('layout','metric-layout',lp,('plan',)),('stage','stage',sp,('plan','layout'))):
                    M.register(i,kind,str(f),parents=parents,draft=True)
                rigs=[]
                for key,f in paths.items():i='rig-'+key;M.register(i,'skeleton',str(f),draft=True);rigs.append(i)
                M.register('model','data',str(W.MODEL),draft=True);sem=['plan','layout','stage',*rigs,'model','motion'];M.register('motion','motion',str(mp),parents=sem[:-1],draft=True)
                code=['src:'+x for x in H.CODE];M.register_source_batch([(i,'code',str(R/v)) for i,v in zip(code,H.CODE)])
                E=snap(M,sem+code);fp=write(h/'snapshot.json',E);attempt=h/'proof-attempt';proc=subprocess.run([sys.executable,'-I',str(R/'motion/head_action_record.py'),'--inputs',str(fp),'--output',str(attempt),'--diagnostic'],cwd=R,env=ENV,capture_output=True,text=True,timeout=120);self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr);f=attempt/'proof.json';q=json.loads(f.read_bytes());M.register('proof',H.KIND,str(f),parents=sem+code,draft=True)
                out=H.gate(ctx(M,'proof'));self.assertEqual(out[0]['verdict'],'PASS',out);self.assertFalse(q['production_eligible'])
                row=q['measurements']['actions'][a['id']];self.assertEqual(row['scope']['effect'],mid);self.assertFalse(row['eye_fixation_verified']);self.assertEqual(q['measurements']['original_F3_failures'],0)
                print('actual source head proof',k,a['verb'],row['measured_tick_count'],'max angular error',row['max_head_component_error_deg'],'peak',row['measured_pitch_peak_deg'],flush=True)
                # Wrong/retimed target or missing exact phase must not become
                # a second unsourced head action.
                z=copy.deepcopy(stage);rq=next(v for v in z['requests'] if v['id']==a['id']);rq['target']={'person':'foreign'}
                with self.assertRaises(ValueError):H.source_actions(p,z)
                z=copy.deepcopy(stage);rq=next(v for v in z['requests'] if v['id']==a['id']);rq['phases']={}
                with self.assertRaises(ValueError):H.source_actions(p,z)
                with self.assertRaises(ValueError):H.build({i:v for i,v in E.items() if i!=rigs[0]},diagnostic=True)
                d=copy.deepcopy(q);d['measurements']['actions'][a['id']]['eye_fixation_verified']=True;bad=write(h/'forged.json',d);M.register('forged',H.KIND,str(bad),parents=sem+code,draft=True)
                self.assertEqual(H.gate(ctx(M,'forged'))[0]['verdict'],'FAIL')
                # Alter local head quaternions while retaining declared
                # source state: independent F3 or head pose must reject.
                changed=copy.deepcopy(m)
                for t0 in changed['samples']:
                    for j in ('neck','head'):t0['actors'][a['actor']]['local'][j]=[1.,0.,0.,0.]
                with self.assertRaises(ValueError):H.measure(p,stage,changed,h)
if __name__=='__main__':unittest.main(verbosity=2)
