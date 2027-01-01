"""Independent pure chapter editorial source schedule, no actual approvals/media."""
import sys,tempfile,copy,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import chapter_global_source_scope as G
from motion import chapter_scene_runtime as RT,chapter_scene_local_metric as LM,worker as W
from regress.chapter_scene_local_metric import cases
from regress.scene_intrinsic_binding import pin
def numeric(h,label,actor,places,props):
    args=list(cases(h,label,actor,places,props));q,S,R,work=args[0][:4]
    wp=pin('work',G.M.KIND);wp['sha256']=W.sha(W.canon(work)+b'\n');rows=[]
    for n,a in enumerate(args):
        proof=LM.numeric(*a);m=dict(format=LM.AR,work=wp,source_event=work['source_event'],proof=proof,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',physical_state_verified=False,physical_support_verified=False,production_release=False)
        mp=pin(f'metric-{n}',LM.RETURN);mp['sha256']=W.sha(W.canon(m)+b'\n')
        v=RT.source_plan(q,S,R,work,wp,m,mp)
        r=dict(format=RT.rules(RT.PLAN),review=pin(f'review-{n}',RT.REVIEW),scope=v,reviews={},authority='CURRENT_SIGNED_CHAPTER_LOCAL_RUNTIME_PLAN_ONLY',production_release=False,physical_state_verified=False)
        rp=pin(f'runtime-{n}',RT.PLAN);rp['sha256']=W.sha(W.canon(r)+b'\n')
        p=v['plan'];pp=pin(f'plan-{n}','plan-2');pp['sha256']=W.sha(W.canon(p))
        rows.append(dict(scene=v['scene'],runtime=r,runtime_pin=rp,metric=m,metric_pin=mp,plan=p,plan_pin=pp))
    return [q,S,R,work,wp,rows]
class Tests(unittest.TestCase):
    def test_two_canonical_source_clocks_and_faults(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();args=numeric(h,label,who,places,props);z=G.scope(*args)
                self.assertEqual(z['origin'],'canonical-chapter-panels');self.assertEqual(len(z['scenes']),len(places));self.assertFalse(z['current_source_scope_verified']);self.assertFalse(z['source_panel_coverage_verified']);self.assertFalse(z['narration_timing_verified']);self.assertFalse(z['production_release'])
                self.assertEqual(z['canonical_panels'],[p['panel'] for p in args[0]['chapter_context']['panels'] if not p['credit_only']])
                self.assertEqual(z['global_samples'][1],z['global_frames'][1]*2000)
                for r in (24,48,60):self.assertEqual(sum(x['exports'][str(r)][1]-x['exports'][str(r)][0] for x in z['scenes']),z['exports'][str(r)])
                for fault in ('missing','repeat','foreign','clock','panel','version'):
                    bad=copy.deepcopy(args)
                    if fault=='missing':bad[-1].pop()
                    elif fault=='repeat':bad[-1].append(copy.deepcopy(bad[-1][0]))
                    elif fault=='foreign':bad[-1][0]['runtime']['scope']['origin']='typed-original';bad[-1][0]['runtime_pin']['sha256']=W.sha(W.canon(bad[-1][0]['runtime'])+b'\n')
                    elif fault=='clock':bad[-1][0]['runtime']['scope']['global_frames'][1]+=2;bad[-1][0]['runtime_pin']['sha256']=W.sha(W.canon(bad[-1][0]['runtime'])+b'\n')
                    elif fault=='panel':bad[-1][0]['runtime']['scope']['source_panels'].pop();bad[-1][0]['runtime_pin']['sha256']=W.sha(W.canon(bad[-1][0]['runtime'])+b'\n')
                    else:bad[-1][0]['plan_pin']['sha256']='0'*64
                    with self.subTest(fault=fault):self.assertRaises(ValueError,G.scope,*bad)
    def test_private_scope_refuses_before_read(self):
        c=NS(m=NS(d={'artifacts':{'x':dict(kind=G.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
        with patch.object(G.MA,'active',side_effect=G.MA.Refused('no exact signed scope')),patch.object(G.PC,'exact') as read,patch.object(G.TREE,'selected_tree') as tree:
            self.assertEqual(G.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,G.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called()
        self.assertTrue(G.roles([G.M.KIND,RT.PLAN,'plan-2']));self.assertFalse(G.roles([G.M.KIND,'approved-typed-scene-runtime-plan','plan-2']));self.assertFalse(G.roles([G.M.KIND,RT.PLAN,'plan-2','plan-2']))
    def test_exact_runner_department_receipt_and_canonical_selector(self):
        from studio import run as RUN,department_graph as DG,scene_runtime_receipts as REC,policy as PL,scene_production_roles as S,obligations as OB
        import gateset as GS
        from regress.chapter_scene_production_roles import fixture
        for single in (True,False):
            n=1 if single else 2
            with tempfile.TemporaryDirectory() as t:
                h=Path(t).resolve();pred=[dict(id='metric-work',run=['{py}',G.M.WORKER,G.M.MODE],inputs=['source-work','actor','environment'],makes=[G.M.declaration('work')],diagnostic=False)]
                ids=['work'];kinds=[G.M.KIND]
                for j in range(n):
                    ri,pi=f'runtime-{j}',f'plan-{j}'
                    pred.append(dict(id=ri,run=['{py}',RT.WORKER,RT.PLAN],inputs=[f'review-{j}'],makes=[RT.declaration(RT.PLAN,ri)],diagnostic=False))
                    pred.append(dict(id=pi,run=['{py}',G.OP.WORKER,G.OP.PLAN],inputs=[ri],makes=[G.OP.declaration(G.OP.PLAN,pi)],diagnostic=False));ids.extend([ri,pi]);kinds.extend([RT.PLAN,'plan-2'])
                o=G.declaration('global');st=dict(id='global',needs=[x['id'] for x in pred],run=['{py}',G.WORKER,G.MODE],makes=[o],inputs=ids,diagnostic=False)
                self.assertEqual(RUN.coordinator_mode(st),G.MODE);self.assertTrue(RUN.chapter_global_source_inputs(st,pred,ids));self.assertEqual(DG.declaration(G.MODE,'global',{'output_id':'global'})[2],[o]);self.assertIn(G.MODE,RUN.MEDIA_MODES);self.assertIn(G.MODE,RUN.PRIVATE_GATE_READ_MODES)
                self.assertIs(GS.routed(G.KIND,'chapter-global-source-scope')[0],G.gate);self.assertEqual(PL.POLICY['gates'][G.KIND],{'chapter-global-source-scope':G.RULES})
                fake=dict(st,run=['{py}','foreign.py'])
                for ff in (st,fake):
                    graph={'name':'inert','stages':[ff]}
                    with self.assertRaisesRegex(ValueError,'before any source read'):
                        G.MA.chapter_scene_graph_before_read(graph,W.canon(graph),None,None,RUN.coordinator_mode,RUN.MEDIA_MODES)
                bad=copy.deepcopy(pred);bad[-1]['inputs']=['foreign-runtime'];self.assertRaises(ValueError,RUN.chapter_global_source_inputs,st,bad,ids)
                bad=copy.deepcopy(pred);bad[-1]['diagnostic']=True;self.assertRaises(ValueError,RUN.chapter_global_source_inputs,st,bad,ids)
                guards=['src:'+G.WORKER,'src:studio/scene_runtime_receipts.py'];pins=[pin(i,k) for i,k in zip(ids+guards,kinds+['code']*2)]
                A={x['id']:dict(x,draft=False) for x in pins};rec={i:(h/i,a) for i,a in A.items()};raw=b'inert chapter source metadata receipt';r=REC.build(G.MODE,False,o,raw,rec,ids,guards)
                fp={o['path']:dict(sha256=W.sha(raw),bytes=len(raw))}
                self.assertTrue(REC.matches(st,r,fp,r['selected'],r['guards'],A))
                bad=copy.deepcopy(A);bad[ids[-1]]['draft']=True;self.assertFalse(REC.matches(st,r,fp,r['selected'],r['guards'],bad))
                # Actual registered numeric chapter scope fixture, no live
                # reenrolled C2/C3/media or independent owner authority.
                folder=h/'fixture';folder.mkdir();m,P,w=fixture(folder,'elm' if single else 'cedar','Mira' if single else 'Ivo',['gallery'] if single else ['station','yard'],['clock'] if single else ['cup','pail'])
                P['stages'].append(st)
                with patch.object(m,'source_ok',return_value=True):
                    z=S.select(m,P,OB.files_now(m),inputs=ids,guards=[],construction=G.MODE,stage_id='global',witness=lambda *x:True)
                    self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertEqual(z['origin'],'canonical-chapter-panels');self.assertEqual([x['scene'] for x in z['global_constructor']['scenes']],[x['scene'] for x in w['scenes']]);self.assertFalse(z['production_release'])
                    held=S.select(m,P,OB.files_now(m),inputs=ids,guards=[],construction=G.MODE,stage_id='global');self.assertTrue(held['problems']);self.assertNotEqual(held['scope'],'whole-source-construction')
if __name__=='__main__':unittest.main(verbosity=2)
