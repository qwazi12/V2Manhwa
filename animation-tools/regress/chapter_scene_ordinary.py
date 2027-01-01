"""Actual ordinary chapter-local numeric proof; source approvals are inert test scope."""
import copy,tempfile,unittest,sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import chapter_scene_ordinary as O
from motion import chapter_scene_runtime as R,worker as W
from regress.chapter_scene_runtime import case
from regress.chapter_scene_local_metric import cases
class Tests(unittest.TestCase):
    def test_two_chapter_ordinary_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for series,who,places,props in [('birch','Rina',['gallery'],['cup']),('teak','Niko',['station','hall'],['lamp','bench'])]:
                h=Path(t).resolve()/series;h.mkdir()
                for raw in cases(h,series,who,places,props):
                    # Unspecified generic phases are correctly held. Supply
                    # explicit independently authored numerical idle calibration
                    # in this disposable fixture, never as a generic default.
                    a,b=case(raw);runtime,rp,metric,mp,kit=b
                    d=R.numeric_stage(*b);p=runtime['scope']['plan'];layout=metric['proof']['layout']
                    self.assertRaisesRegex(O.PC.Hold,'source action/phase authority held',O.stage_scope,W.canon(p),runtime,rp,metric,mp,kit,layout,d)
                    for action in p['actions']:
                        self.assertEqual(action['verb'],'wait');i,j=p['timing']['actions'][action['id']]['f']
                        raw[5]['action_bindings'][action['id']]=dict(source='explicit independently authored idle phase numerical fixture',motion_phases={'breathe':[10*i,10*j]})
                    fields=[];values={}
                    for role,obj in [('kit',raw[5]),('bindings',raw[6]),('props',raw[7])]:
                        for path,v in R.L.LA.leaves(obj):
                            k=role+path;values[k]=v;fields.append(dict(role=role,path=path,calibration='cal',measurement=k))
                    raw[9]['fields']=fields;raw[10]['cal']['values']=values
                    a,b=case(raw);q,S,rd,work,wp,metric,mp=a;runtime,rp,metric,mp,kit=b;doc=R.numeric_stage(*b)
                    p=O.plan_scope(*a,runtime,rp,work['source_event']);self.assertEqual(p,metric['proof']['source_plan'])
                    ar=[W.canon(p),runtime,rp,metric,mp,kit];layout=O.layout_scope(*ar)
                    stage=O.stage_scope(*ar,layout,doc);self.assertEqual(stage,metric['proof']['stage']);self.assertTrue(all('material_source' in s for s in stage['surfaces'] if s['id'] in metric['proof']['environment_material_proof']['environment_surface_materials']))
                    # Local source reader remains projection; no new independent live signature.
                    self.assertEqual(p['reader']['recorded_as'],'fixture')
                    rows=O.OP.source_findings(p,dict(origin='canonical-chapter-panels',source_panels=runtime['scope']['source_panels']));self.assertFalse(any(x['rule']=='PLN-18' and x['verdict']!='PASS' for x in rows))
                    for fault in ('plan','scene','kit','stage','layout'):
                        z=copy.deepcopy(ar+[layout,doc])
                        if fault=='plan':z[0]+=b'\n'
                        elif fault=='scene':z[1]['scope']['scene']='another';z[2]['sha256']=W.sha(W.canon(z[1])+b'\n')
                        elif fault=='kit':z[5]['objects'][0]['p'][0]+=1
                        elif fault=='stage':z[-1]['stage']['surfaces'][0]['material']='foreign'
                        else:z[-2]['layout']['people'][next(iter(z[-2]['layout']['people']))]['facing']+=10
                        self.assertRaises(ValueError,O.stage_scope,*z)
    def test_private_scope(self):
        for mode in O.MODES:
            with patch.object(O.MA,'active',side_effect=O.MA.Refused('no exact source scope')),patch.object(O.PC,'exact') as read,patch.object(O.TREE,'selected_tree') as tree:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=O.KINDS[mode],draft=False,version=1,sha256='a'*64,fp='b'*64)}}),project={'stages':[dict(run=['{py}',O.WORKER,mode],makes=[O.declaration(mode,'x')])]},id='x')
                self.assertEqual(O.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,O.stage_metadata,None,None,None,[],[],None,{},mode=mode,approved_media=True);read.assert_not_called();tree.assert_not_called()
        self.assertTrue(O.roles(O.PLAN,[R.PLAN]));self.assertFalse(O.roles(O.PLAN,['approved-typed-scene-runtime-plan']));self.assertTrue(O.roles(O.LAYOUT,['plan-2',R.L.RETURN]));self.assertTrue(O.roles(O.STAGE,['plan-2','metric-layout',R.STAGE]))
    def test_chapter_route_registration_preserves_live_gate_witness(self):
        import gateset as GS,policy as PL
        from manifest import Manifest
        from plan import story
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();m=Manifest(h/'manifest.json','numeric fixture')
            p=h/'source.txt';p.write_text('A guard waits.');m.register('raw','data',p.name)
            q=h/'source.json';q.write_bytes(W.canon(story.text_source(p.read_text(),'typed story')))
            m.register('source','story-source',q.name,guard_parents=['raw'],draft=True)
            self.addCleanup(GS.reset_witness,m)
            c=GS.Ctx(ROOT,{},q,m=m,id='source')
            self.assertEqual(GS.run_gates(m,'source',PL.POLICY,c)['normalize-source'],'FAIL')
            a=m.d['artifacts']['source'];v=PL.POLICY['gates']['story-source']['normalize-source']
            self.assertEqual(GS.witness(m)('source',a['version'],a['fp'],'normalize-source',v),'FAIL')
            self.assertEqual(GS.run_gates(m,'source',PL.POLICY,c)['normalize-source'],'FAIL')
    def test_exact_ordinary_runtime_routes(self):
        from studio import run as RUN,policy as POL,department_graph as DG,source_routes as SR,native_gates as NG,registry as REG
        import gateset as GS
        from motion import chapter_scene_local_metric as LM
        from studio import scene_runtime_receipts as REC
        from regress.scene_intrinsic_binding import pin
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            lm=dict(id='lm',run=['{py}',LM.WORKER,LM.RETURN],inputs=['metric-review'],makes=[LM.declaration(LM.RETURN,'lm')]);preds=[lm]
            spec=[(R,R.REVIEW,['lm'],[LM.RETURN]),(R,R.PLAN,['r0'],[R.REVIEW]),(R,R.STAGE,['r1','lm'],[R.PLAN,LM.RETURN]),(O,O.PLAN,['r1'],[R.PLAN]),(O,O.LAYOUT,['r3','lm'],['plan-2',LM.RETURN]),(O,O.STAGE,['r3','r4','r2'],['plan-2','metric-layout',R.STAGE])]
            for n,(A,mode,ids,ks) in enumerate(spec):
                i='r'+str(n);d=A.declaration(mode,i);st=dict(id=i,run=['{py}',A.WORKER,mode],inputs=ids,needs=ids,makes=[d])
                self.assertTrue(RUN.chapter_runtime_ordinary_inputs(st,preds,ids));self.assertEqual(RUN.coordinator_mode(st),mode);self.assertIn(mode,RUN.MEDIA_MODES);self.assertIn(mode,RUN.CODE_GUARD_MODES);self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES);self.assertEqual(DG.declaration(mode,i,{'output_id':i})[2],[d])
                self.assertRaises(ValueError,RUN.coordinator_mode,dict(st,diagnostic=True));self.assertRaises(ValueError,RUN.coordinator_mode,dict(st,guard_inputs=['foreign']))
                for name in ids:
                    bad=copy.deepcopy(preds);next(z for z in bad if z['id']==name)['diagnostic']=True
                    self.assertRaises(ValueError,RUN.chapter_runtime_ordinary_inputs,st,bad,ids)
                gg=['src:'+A.WORKER,'src:studio/scene_runtime_receipts.py'];rows=[pin(x,k) for x,k in zip(ids+gg,ks+['code']*2)];M={x['id']:dict(x,draft=False) for x in rows};rec={x:(h/x,a) for x,a in M.items()};b=b'inert exact receipt fixture';w=REC.build(mode,False,d,b,rec,ids,gg);files={d['path']:dict(sha256=W.sha(b),bytes=len(b))}
                self.assertTrue(REC.matches(st,w,files,w['selected'],w['guards'],M))
                bad=copy.deepcopy(M);bad[ids[0]]['draft']=True;self.assertFalse(REC.matches(st,w,files,w['selected'],w['guards'],bad))
                p=h/(i+'.json');p.write_bytes(W.canon(dict(name='chapter-ordinary-private',stages=[st])))
                with patch.object(RUN,'load',side_effect=AssertionError('private source read before owner scope')) as read:
                    for approval in (False,True):
                        r,code=RUN.run(p,h/('out-'+i),approved_media=approval);self.assertEqual(code,3);self.assertEqual(r['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
                    read.assert_not_called()
                preds.append(st)
            for mode,callback,key in ((O.PLAN,SR.plan_gate,'plan'),(O.LAYOUT,NG.layout,'layout'),(O.STAGE,NG.stage,'stage')):
                i='x';c=NS(id=i,project=dict(stages=[dict(run=['{py}',O.WORKER,mode],makes=[O.declaration(mode,i)])]))
                with patch.object(O,'gate',return_value=['actual exact delegate']) as g:self.assertEqual(callback(c),['actual exact delegate']);g.assert_called_once_with(c)
                fn,fs=GS.ROUTES[O.KINDS[mode]][key];pair=O.KINDS[mode]+'/'+key;self.assertTrue(REG.chapter_ordinary_delegate(pair,fn,fs));self.assertFalse(REG.chapter_ordinary_delegate(pair,fn,[x for x in fs if x!=O.WORKER]))
                self.assertIn(O.rules(mode),POL.POLICY['gates'][O.KINDS[mode]][key])
            for mode,callback in ((O.LAYOUT,NG.layout),(O.STAGE,NG.stage)):
                c=NS(id='x',project={'stages':[]},m=NS(d={'artifacts':{'x':{'kind':O.KINDS[mode],'draft':False,'parents':[{'id':'ordinary-plan'}]},'ordinary-plan':{'kind':'plan-2','parents':[{'id':'runtime'}]},'runtime':{'kind':R.PLAN}}}))
                with patch.object(NG,'row',return_value={'verdict':'FAIL'}) as g:self.assertEqual(callback(c),[{'verdict':'FAIL'}]);self.assertIn('exact corresponding local',g.call_args.args[-1])
if __name__=='__main__':unittest.main(verbosity=2)
