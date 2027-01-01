"""Actual deployed route contracts: no policy or runner monkeypatches.
Synthetic finishing fixture is deliberately diagnostics-only (raw motions and
geometry are not C2/F3 approved). No render, generation, music or real inputs.
"""
import json,os,sys,tempfile,subprocess,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio')]
import policy as PL,gateset as GS,keys
from manifest import Manifest,sha,promote,Blocked

class Tests(unittest.TestCase):
    def test_exact_closed_motion_checker_reach(self):
        import registry as REG
        for g in ('support','grasp'):
            f,files=GS.ROUTES['motion'][g]
            self.assertIn((f'gates/{g}.py','check'),REG.reach([f],files))
    def test_production_cel_routes_separate_and_fail_closed(self):
        from finish import production_cels as P, art_dispatch as AD
        for kind,gate,callback in [('production-cel-job-set','cel-jobs',P.jobs_gate),('production-art-raw','raw-delivery',P.raw_gate),('production-cel-delivery','delivery',P.delivery_gate),('production-cel','visual-art',P.candidate_gate),('production-cel-return-set','visual-art',P.returns_gate)]:
            self.assertIs(GS.ROUTES[kind][gate][0],callback);self.assertEqual(PL.POLICY['gates'][kind][gate],P.RULES);self.assertIn(kind,PL.POLICY['internal']);self.assertNotIn(kind,PL.POLICY['raw'])
        self.assertEqual(PL.POLICY['gates']['production-cel-job-set']['art-dispatch'],AD.AUTH_RULES);self.assertEqual(PL.POLICY['human']['art-dispatch'],'owner')
        self.assertEqual(PL.POLICY['gates']['cel-job-set']['dispatch'],'not-built')
        for kind in ('production-cel-delivery','production-art-raw'):
            from studio import provider_live_gates as PLG
            self.assertEqual(PL.POLICY['gates'][kind]['live-delivery'],PLG.RULES);self.assertIs(GS.ROUTES[kind]['live-delivery'][0],GS.provider_cel_live_gate)
        from finish import art_execution as AE
        self.assertEqual(PL.POLICY['gates']['art-execution-authorization']['live-authority'],AE.LIVE_RULE)
        with tempfile.TemporaryDirectory() as td:
            h=Path(td).resolve();m=Manifest(h/'manifest.json','provider-unenrolled-fixture')
            for i,k in enumerate(('production-cel-delivery','production-art-raw')):
                f=h/(str(i)+'.json');f.write_text('{}');m.register(str(i),k,f.name)
                z=GS.provider_cel_live_gate(GS.Ctx(R,{},f,m=m,id=str(i)))
                self.assertEqual(z[0]['verdict'],'NEEDS REVIEW');self.assertEqual(z[0]['evidence']['kind'],'declared')
        expected={'provider-executor-attestation':'executor-isolation','provider-process-start-attestation':'executor-started','provider-terminal-attestation':'executor-terminal','provider-charge-attestation':'provider-art-charge','provider-charge-source':'provider-charge-source','provider-terminal-delivery-evidence':'executor-delivery-content','provider-settlement-attestation':'executor-settlement'}
        for kind,gate in expected.items():
            live={'provider-terminal-delivery-evidence':'live-provider-content','provider-terminal-attestation':'live-executor-attestation','provider-charge-attestation':'live-provider-charge'}.get(kind)
            want={gate:gate+'-1'}
            if live:want[live]=PLG.RULES;self.assertIs(GS.ROUTES[kind][live][0],GS.provider_live_gate)
            self.assertEqual(PL.POLICY['gates'][kind],want);self.assertEqual(PL.POLICY['human'][gate],'reviewer');self.assertNotIn(kind,PL.POLICY['raw']);self.assertIn(kind,PL.POLICY['internal'])
    def test_exact_coverage_file_schema(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();m=Manifest(h/'manifest.json','coverage-schema');p=h/'c.json';p.write_text('{}');m.register('coverage','coverage',p.name)
            self.assertEqual(GS.run_gates(m,'coverage',PL.POLICY,GS.Ctx(R,{},p,m=m,id='coverage'))['coverage-file'],'PASS')
            p.write_text('{"invented":true}');m.register('coverage','coverage',p.name)
            self.assertEqual(GS.run_gates(m,'coverage',PL.POLICY,GS.Ctx(R,{},p,m=m,id='coverage'))['coverage-file'],'FAIL')
    def test_required_routes_and_internal_boundaries(self):
        cases={'plan-2':'plan','metric-layout':'layout','stage':'stage','xsheet':'xsheet','picture-plan':'layerplan','sound-plan':'soundplan','renderrequest':'request','renderresult':'backend','asset-catalog':'catalog','asset-pack':'pack','bloodshot-raster':'bloodshot-raster','bloodshotlayers':'bloodshot-pixels'}
        for k,g in cases.items():self.assertIsNotNone(GS.routed(k,g),(k,g));self.assertFalse(PL.POLICY['gates'][k][g].startswith('not-'),(k,g))
        from assets import pack_visual_review as PAV,pack_gate as PG
        self.assertEqual(PL.POLICY['gates']['asset-pack']['visual-art'],PAV.RULES);self.assertIs(GS.ROUTES['asset-pack']['visual-art'][0],PAV.gate);self.assertTrue(PG.visual_successor_live());self.assertEqual(PL.POLICY['human']['render'],'owner');self.assertEqual(PL.POLICY['human']['bloodshot-art'],'owner');self.assertNotIn('bloodshot-raster',PL.POLICY['raw']);self.assertIn('bloodshot-raster',PL.POLICY['internal'])
    def test_native_plan_layout_stage_real_registered_parent_replay(self):
        import planner,story,native_gates as NG
        from motion import stage as ST
        with tempfile.TemporaryDirectory() as tmp:
            h=Path(tmp);m=Manifest(h/'manifest.json',project='native-route-fixture')
            def reg(i,k,d,parents=()):
                p=h/(i+'.json');p.write_text(json.dumps(d));m.register(i,k,p.name,parents);return p
            src=story.text_source('A boy waits in a room.','typed story');P=planner.make(src,seconds=2);reg('source','data',src);pp=reg('plan','plan-2',P,['source']);g=GS.run_gates(m,'plan',PL.POLICY,GS.Ctx(R,{},pp,m=m,id='plan'));self.assertEqual(g['plan'],'PASS',m.verdict('plan','plan')['evidence'])
            L=dict(people={'boy':dict(skeleton='boy-sk',at=[0,0],surface='room_ground',facing=0,posture='standing')},surfaces={'room_ground':dict(object='floor',friction=dict(value=.6,source='synthetic fixture'),local=[[-2,0,-2],[2,0,-2],[2,0,2],[-2,0,2]])},objects={'floor':dict(id='floor',static=True,p=[0,0,0],q=[1,0,0,0])},requests={'a01':{'motion_phases':{'action':[0,480]}}})
            data=dict(format='metric-layout-1',basis='rh-yup-m',unit='m',units=dict(position='m',mass='kg',facing='deg',lens='mm',friction='dimensionless',quaternion='wxyz'),source='synthetic metric layout',plan_sha256=sha(pp),plan_semantic_sha256=P['plan_sha256'],layout=L);lp=reg('layout','metric-layout',data,['plan']);g=GS.run_gates(m,'layout',PL.POLICY,GS.Ctx(R,{},lp,m=m,id='layout'));self.assertEqual(g['layout'],'PASS')
            d=ST.from_plan(P,L);sp=reg('stage','stage',d,['plan','layout']);g=GS.run_gates(m,'stage',PL.POLICY,GS.Ctx(R,{},sp,m=m,id='stage'));self.assertEqual(g['stage'],'PASS',m.verdict('stage','stage')['evidence'])
            d['people'][0]['at'][0]=7;sp=reg('stage','stage',d,['plan','layout']);g=GS.run_gates(m,'stage',PL.POLICY,GS.Ctx(R,{},sp,m=m,id='stage'));self.assertEqual(g['stage'],'FAIL');self.assertIn('deterministic re-derivation',m.verdict('stage','stage')['evidence'][0]['observed'])
            data['plan_sha256']='0'*64;lp=reg('layout','metric-layout',data,['plan']);g=GS.run_gates(m,'layout',PL.POLICY,GS.Ctx(R,{},lp,m=m,id='layout'));self.assertEqual(g['layout'],'FAIL')
            source2=story.text_source('A boy sleeps.','typed story');reg('source','data',source2);pp=reg('plan','plan-2',P,['source']);g=GS.run_gates(m,'plan',PL.POLICY,GS.Ctx(R,{},pp,m=m,id='plan'));self.assertEqual(g['plan'],'FAIL')
    def test_generated_metric_layout_exact_registered_replay(self):
        sys.path[:0]=[str(R/'regress'),str(R/'motion')]
        from f6_metric_layout import contract_fixture
        from motion import layout as ML
        with tempfile.TemporaryDirectory(prefix='metric-registered-test-') as temp:
            h=Path(temp);P,raw,C,ss,_=contract_fixture(0,h);m=Manifest(h/'manifest.json',project='metric-layout-replay')
            def reg(i,k,p,b,parents=()):
                f=h/p;f.write_bytes(b);m.register(i,k,p,parents);return f
            reg('plan','plan-2','plan.json',raw);reg('constraints','data','constraints.json',json.dumps(C).encode());reg('rig','skeleton','rig.json',ss['tall'])
            d=ML.generate(raw,C,ss)
            def run(d,parents):
                fp=reg('layout','metric-layout','layout.json',json.dumps(d).encode(),parents)
                return GS.run_gates(m,'layout',PL.POLICY,GS.Ctx(R,{},fp,m=m,id='layout'))
            self.assertEqual(run(d,['plan','constraints','rig'])['layout'],'PASS',m.verdict('layout','layout')['evidence'])
            altered=json.loads(json.dumps(d));altered['layout']['people']['guard']['at'][0]+=0.4
            self.assertEqual(run(altered,['plan','constraints','rig'])['layout'],'FAIL')
            self.assertEqual(run(d,['plan','rig'])['layout'],'NEEDS REVIEW')
            self.assertEqual(run(d,['plan','constraints'])['layout'],'NEEDS REVIEW')
    def test_world_compiler_registered_replay(self):
        sys.path[:0]=[str(R/'regress'),str(R/'motion')]
        from f6_plan_world import data,compile
        from world import plan_world as PW
        with tempfile.TemporaryDirectory(prefix='world-replay-') as t:
            h=Path(t);m=Manifest(h/'manifest.json',project='world-replay')
            def reg(i,k,p,raw,parents=()):
                f=h/p;f.write_bytes(raw);m.register(i,k,p,parents);return f
            p,s,d=data(0);out=compile(p,s,d,diagnostic=True)
            for name,kind,v in [('plan','plan-2',p),('stage','stage',s),('directives','data',d)]:reg(name,kind,name+'.json',PW.canon(v))
            for name,kind,g in [('actor-state-plan','actor-state-plan','plan'),('air-roster','air-roster','roster'),('air-spec','air-spec','spec'),('world-compile','world-compile','compile')]:
                raw=PW.serialized_outputs(out)[name+'.json'];parents=['plan','stage','directives']+(['air-roster'] if kind=='air-spec' else []);f=reg(name,kind,name+'.json',raw,parents)
                v=GS.run_gates(m,name,PL.POLICY,GS.Ctx(R,{},f,m=m,id=name));self.assertEqual(v[g],'NEEDS REVIEW');self.assertTrue(any(x['verdict']=='PASS' for x in m.verdict(name,g)['evidence']))
                f=reg(name,kind,name+'.json',b'{}',parents);v=GS.run_gates(m,name,PL.POLICY,GS.Ctx(R,{},f,m=m,id=name));self.assertEqual(v[g],'FAIL')
                reg(name,kind,name+'.json',raw,parents)
    def test_source_proof_shipped_routes(self):
        sys.path.insert(0,str(R/'regress'))
        from world_source_proof import Tests as Fixture
        fx=Fixture('test_control');fx.setUp()
        try:
            self.assertEqual(GS.run_gates(fx.m,'ledger',PL.POLICY,fx.ctx('ledger'))['source-evidence'],'PASS')
            self.assertEqual(GS.run_gates(fx.m,'directives',PL.POLICY,fx.ctx('directives'))['source-proof'],'PASS')
            fx.ledger['claims'].pop();fx.save_ledger()
            self.assertNotEqual(GS.run_gates(fx.m,'directives',PL.POLICY,fx.ctx('directives'))['source-proof'],'PASS')
        finally:fx.tearDown()
    def test_exact_registered_external_code_scope(self):
        from assets import pack_gate as PG
        with tempfile.TemporaryDirectory(prefix='pack-code-scope-') as x:
            h=Path(x).resolve();out=h/'out';out.mkdir();helper=h/'explicit.py';helper.write_text('x=1\n');foreign=h/'foreign.py';foreign.write_text('x=2\n')
            m=Manifest(out/'manifest.json',project='code-scope')
            def reg(i,k,p):m.register(i,k,os.path.relpath(p,out))
            reg('script','code',helper);reg('foreign','code',foreign);reg('wrong-kind','data',helper);reg('repo-code','code',R/'finish/native_guides.py')
            c=GS.Ctx(R,dict(stages=[dict(run=['{py}',str(Path(x)/'explicit.py')])]),helper,m=m,id='script');decl=PG._declared(c)
            self.assertEqual(PG._pin(m,'script',decl)[0],helper);self.assertEqual(PG._pin(m,'repo-code',decl)[0],(R/'finish/native_guides.py').resolve())
            for i in ('foreign','wrong-kind'):
                with self.subTest(i=i),self.assertRaises(ValueError):PG._pin(m,i,decl)
    def test_pack_visual_successor_exact_route(self):
        from assets import pack_gate as PG,pack_visual_review as PAV
        from studio.registry import active_rule_successors
        by={r['id']:r for r in [*PG.REGISTRY,*PAV.REGISTRY]}
        self.assertEqual(active_rule_successors(by),{'PAC-03':'PAV-02'})
        route=GS.ROUTES['asset-pack']['visual-art'];rv=PL.POLICY['gates']['asset-pack']['visual-art']
        try:
            GS.ROUTES['asset-pack']['visual-art']=(PG.gate,route[1]);self.assertEqual(active_rule_successors(by),{})
            GS.ROUTES['asset-pack']['visual-art']=route;PL.POLICY['gates']['asset-pack']['visual-art']='not-built';self.assertEqual(active_rule_successors(by),{})
        finally:
            GS.ROUTES['asset-pack']['visual-art']=route;PL.POLICY['gates']['asset-pack']['visual-art']=rv
    def test_actual_wind_route_stays_diagnostic(self):
        import wind_adapter as W
        with tempfile.TemporaryDirectory() as tmp:
            h=Path(tmp);d=h/'fixture';d.mkdir();subprocess.run([sys.executable,str(R/'regress/f8_finish.py'),'--fixture',str(d)],check=True,capture_output=True)
            m=Manifest(d/'manifest.json',project='wind-route-fixture');names=['motion','wind','wind-pin','wind-contract']
            for i in names:m.register(i,'data',i+'.json')
            read=lambda n:json.loads((d/(n+'.json')).read_text());field=W.adapt(read('motion'),(d/'wind.json').read_bytes(),read('wind-pin')['pin'],read('wind-contract'));p=d/'windfield.json';p.write_text(json.dumps(field));m.register('field','wind-field',p.name,parents=names)
            g=GS.run_gates(m,'field',PL.POLICY,GS.Ctx(R,{},p,m=m,id='field'));self.assertTrue(g['wind'].startswith('NEEDS REVIEW'),g);self.assertTrue(any(x['rule']=='WIND-01' and x['verdict']=='PASS' for x in m.verdict('field','wind')['evidence']))
            (d/'wind.json').write_text('{}');g=GS.run_gates(m,'field',PL.POLICY,GS.Ctx(R,{},p,m=m,id='field'));self.assertTrue(g['wind'].startswith('FAIL'),g)
    def test_internal_target_cannot_promote_even_when_technically_clear(self):
        with tempfile.TemporaryDirectory() as tmp:
            h=Path(tmp);trust,people=keys.make(h/'keys',{'owner':'owner'});root=h/'project';root.mkdir();m=Manifest(root/'manifest.json',project='internal',trust=trust);p=root/'item';p.write_text('fixture');m.register('item','data',p.name);m.source('synthetic',True,people['owner']);pol=dict(raw=['data'],gates={},human={},internal=['data'])
            with self.assertRaises(Blocked) as e:promote(m,'item',pol,h/'out')
            self.assertIn('NOT DELIVERY',{x['code'] for x in e.exception.problems});self.assertFalse((h/'out').exists())
            with self.assertRaises(Blocked) as e:promote(m,'item',dict(raw=['data'],gates={},human={},internal=[]),h/'out')
            self.assertIn('NOT DELIVERY',{x['code'] for x in e.exception.problems});self.assertFalse((h/'out').exists())
    def actual(self,tamper=False):
        with tempfile.TemporaryDirectory() as tmp:
            h=Path(tmp);p=h/'project.json';out=h/'out';o=lambda i,k,path:dict(id=i,kind=k,path=path)
            fx=['{py}','regress/f8_finish.py','--fixture','{stage}']
            made=[o(i,'data',name) for i,name in [('motion','motion.json'),('shots','shots.json'),('camera','camera.json'),('wind','wind.json'),('wind-pin','wind-pin.json'),('wind-contract','wind-contract.json'),('skeleton-ada','skeleton-ada.json'),('skeleton-bo','skeleton-bo.json')]]
            x=['{py}','regress/f8_finish.py','--tamper','{out}','{stage}'] if tamper else ['{py}','finish/xsheet.py','build','{out}/motion.json','{out}/shots.json','{stage}/xsheet.json']
            stages=[dict(id='fixture',run=fx,makes=made,diagnostic=True),dict(id='exposure',needs=['fixture'],run=x,makes=[o('xsheet','xsheet','xsheet.json')],diagnostic=True),
              dict(id='layout',needs=['fixture','exposure'],run=['{py}','finish/layerplan.py','build','{out}/motion.json','{out}/camera.json','{out}/xsheet.json','{stage}/layerplan.json','160','120','{out}/skeleton-ada.json','{out}/skeleton-bo.json'],makes=[o('layerplan','picture-plan','layerplan.json')],diagnostic=not tamper),
              dict(id='sound',needs=['fixture'],run=['{py}','finish/soundplan.py','build','{out}/motion.json','{out}/shots.json','{stage}/soundplan.json','{out}/wind.json','{out}/wind-pin.json','{out}/wind-contract.json','{out}/skeleton-ada.json','{out}/skeleton-bo.json'],makes=[o('soundplan','sound-plan','soundplan.json')],diagnostic=True),
              dict(id='consume',needs=['layout','sound'],run=['{py}','-c','import pathlib,sys; pathlib.Path(sys.argv[1]).write_text("should not run from diagnostic assets")','{stage}/never.txt'],makes=[o('consume','data','never.txt')])]
            p.write_text(json.dumps(dict(name='actual-finish-routes',source=dict(origin='made-up diagnostic only'),stages=stages)))
            proc=subprocess.run([sys.executable,str(R/'studio/run.py'),str(p),'--out',str(out)],capture_output=True,text=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
            self.assertTrue((out/'gate-report.json').is_file(),proc.stdout[-2000:]+proc.stderr[-2000:]);r=json.loads((out/'gate-report.json').read_text());s={x['stage']:x for x in r['stages']};self.assertTrue(r['release']['blocked']);self.assertEqual(s['consume']['state'],'BLOCKED');self.assertFalse((out/'never.txt').exists())
            if tamper:
                self.assertEqual(s['exposure']['gates']['xsheet']['xsheet'],'FAIL',s['exposure']);self.assertEqual(s['layout']['state'],'BLOCKED');self.assertTrue(any('FAIL xsheet' in w for w in s['layout']['why']),s['layout']['why'])
            else:
                for sid,i,g in [('exposure','xsheet','xsheet'),('layout','layerplan','layerplan'),('sound','soundplan','soundplan')]:self.assertEqual(s[sid]['state'],'RAN',s[sid]);self.assertEqual(s[sid]['gates'][i][g],'PASS',s[sid]);self.assertTrue(s[sid]['draft'])
    def test_technical_chain_through_shipped_runner(self):self.actual()
    def test_real_xsheet_fault_blocks_nondiagnostic_layer_worker(self):self.actual(True)
if __name__=='__main__':unittest.main(verbosity=2)
