"""Full data-only canonical graph tests; no source/renderer/pixel access."""
import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location("contract_fixture",Path(__file__).with_name("production_contract.py"));mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
Base,P,PL,GS=mod.Tests,mod.P,mod.PL,mod.GS
from studio import optical_profile as OPT
import copy,unittest
class T(Base):
    # Run only this actual independent profile suite via explicit suite below.
    def fixture_profile(self,source='typed-text',audio='spoken',cast=None,rates=None,sound='procedural'):
        self.render_mode='optical';self.source_mode=source;self.audio_mode=audio;self.cast=cast or ['sailor','porter'];self.rates=rates or [24,48,60];self.sound_mode=sound
        self.req=P.requirements(source,audio,self.cast,self.rates,sound,render_mode='optical')
        self.project,self.scope=self.fixture();self.expand_scoped()
    def expand_scoped(self):
        # Repeated exact per-rate stage declarations (one native tick control
        # per rate). No generated artifacts. Shared aggregate consumes all.
        from studio import department_graph as DG
        import re
        by_role={v[0]:k for k,v in self.scope['bindings'].items()}
        repl={};new=[];artifact={}
        scoped_supplied={'optical-source-delivery','optical-frame-attestation','optical-mask-delivery','optical-plate-intent','optical-environment-measurement-intent','optical-actor-coverage-intent','optical-actor-depth-intent','optical-physical-light-intent'}
        for st0 in self.project['stages']:
            role=by_role[st0['id']]
            split=role in scoped_supplied or any(o['kind'] in OPT.SCOPED for o in st0.get('makes',[]))
            rr=self.rates if split else [None];repl[st0['id']]=[]
            for rate in rr:
                st=copy.deepcopy(st0)
                if rate is not None:
                    suffix='-r'+str(rate);st['id']+=suffix
                    if 'files' in st:
                        f=st['files'][0];nf=str(Path(f).with_name(Path(f).stem+suffix+Path(f).suffix));st['files']=[nf];st['assets']={nf:st['assets'][f]}
                    else:
                        mode=OPT.coordinator(role);o=st['makes'][0]
                        if mode:
                            params=dict(output_id=o['id']+suffix,fps=rate,shot=o['shot'],i=0)
                            if mode==OPT.O.MASK:params['draws']=o['draws']
                            if mode==OPT.O.PLATE:params['frame']=0
                            if mode in OPT.M.MODES:params['logical']=o['logical']
                            st['makes']=DG.declaration(mode,st['id'],params)[2]
                        else:
                            for o in st['makes']:o['id']+=suffix;o['path']=st['id']+'/'+Path(o['path']).name;o['fps']=rate
                oldouts=P.source_outputs(st0,self.base,self.policy,P.ROOT)
                newouts=P.source_outputs(st,self.base,self.policy,P.ROOT)
                for a,b in zip(oldouts,newouts):artifact.setdefault(a['id'],{})[rate]=b['id']
                if 'run' in st:
                    def deps(name):
                        opts=repl[name];return [x[1] for x in opts if rate is None or x[0] in (None,rate)]
                    st['needs']=[v for n in st0['needs'] for v in deps(n)]
                    for k in ('inputs','guard_inputs'):
                        if k in st:
                            st[k]=[v for x in st0[k] for r,v in artifact[x].items() if rate is None or r in (None,rate)]
                repl[st0['id']].append((rate,st['id']));new.append(st)
            self.scope['bindings'][role]=[v for _,v in repl[st0['id']]]
        self.project['stages']=new
    def test_two_graphs(self):
        for ctx in [('typed-text','spoken',['sailor','porter'],[24,48,60],'procedural'),('chapter-package','wordless',['clerk'],[24,48,60],'local-sfx')]:
            self.fixture_profile(*ctx);r=self.report()
            self.assertTrue(r['shape_complete'],r['structural_faults']);self.assertFalse(r['production_ready']);self.assertFalse(r['executable_scope_complete'])
            self.assertNotIn('render-candidate',self.req);self.assertIn('optical-parts',self.req);self.assertIn('layer-ledger',self.req)
            self.has(r,'OPTICAL_PRODUCTION_LAYERPLAN_HELD','optical-source-proof',held=True)
            self.has(r,'OPTICAL_MEASUREMENT_PROOF_HELD','optical-occlusion',held=True)
            self.has(r,'OPTICAL_PHYSICAL_LIGHT_HELD','optical-physical-light-proof',held=True)
            self.assertFalse(any(x['code']=='STALE_GATE_VERSION' and x['role'].startswith('optical-') and 'not-built' not in x['detail'] for x in r['holds']),r['holds'])
    def test_gate_removal_and_scope(self):
        with self.assertRaises(P.ContractError):P.requirements('typed-text','wordless',['clerk'],[24],render_mode='optical')
        self.fixture_profile();p=copy.deepcopy(self.policy);p['gates'][OPT.O.KIND].pop('optical-rnd')
        self.has(self.report(policy=p),'REQUIRED_GATE_MISSING','optical-parts',held=True)
        p=copy.deepcopy(self.policy);p['human'].pop('production-optical-final-reviewer')
        self.has(self.report(policy=p),'REVIEWER_GATE_BYPASS','optical-review')
        self.scope['render_mode']='bloodshot'
        with self.assertRaises(P.ContractError):self.report()
    def test_mixed_and_order(self):
        self.fixture_profile();o=self.st('optical-source-frame')
        o['inputs'][0],o['inputs'][1]=o['inputs'][1],o['inputs'][0]
        self.has(self.report(),'OPTICAL_SELECTED_ROLE_ORDER','optical-source-frame')
        self.fixture_profile();self.st('optical-execution')['makes'][0]['kind']='bloodshot-render-candidate'
        self.has(self.report(),'MIXED_RENDER_PROFILE');self.assertTrue(OPT.profile_issues(self.project))
    def test_exact_project_graph_extension(self):
        from studio import department_graph as DG,studio_app as APP
        self.fixture_profile();s=self.st('optical-source-frame');j=self.project['stages'].index(s);base=dict(self.project,stages=self.project['stages'][:j]);base.pop('render_mode')
        o=s['makes'][0];request=dict(id=s['id'],mode=OPT.OP.RAW,needs=s['needs'],inputs=s['inputs'],params=dict(output_id=o['id'],shot=o['shot'],i=o['frames'][0],fps=o['fps']))
        out=DG.extend(base,[request],self.base,render_mode='optical');self.assertEqual(out['project']['render_mode'],'optical');self.assertEqual(out['project']['stages'][-1]['makes'],s['makes']);self.assertFalse(out['media_authorized']);self.assertFalse(out['release_authorized'])
        with self.assertRaises(ValueError):DG.extend(base,[request],self.base,render_mode='bloodshot')
        with self.assertRaises(ValueError):DG.extend(dict(base,render_mode='bloodshot'),[request],self.base,render_mode='optical')
        with self.assertRaises(ValueError):APP.verify_data_graph(out['project'])
    def test_actual_loader_profile_fence(self):
        from studio import run as RUN
        # Metadata only, no source or rendered media files and no execution.
        p={'name':'fence','render_mode':'optical','stages':[dict(id='a',department='render',run=['{py}','studio/run.py'],makes=[dict(id='legacy',kind='bloodshot-render-candidate',path='legacy.json')])]}
        path=self.base/'graph.json';path.write_bytes(P.canon(p))
        with self.assertRaises(RUN.Invalid) as e:RUN.load(path,self.base/'out')
        self.assertTrue(any('opposite production render profile' in x for x in e.exception.args[0]))
    def test_missing_evidence(self):
        self.fixture_profile();s=self.st('optical-parts');plate=self.st('optical-plate');s['needs'].remove(plate['id']);s['inputs'].remove(plate['makes'][0]['id'])
        self.has(self.report(),'MISSING_DIRECT_INPUT','optical-parts')
        self.fixture_profile();s=self.st('optical-plate');s['makes'][0]['frames']=[0,1]
        self.has(self.report(),'OPTICAL_NATIVE_SCOPE','optical-plate')
        self.fixture_profile();self.st('optical-occlusion')['makes'][0]['frames']=[5,5]
        self.has(self.report(),'OPTICAL_FRAME_PARENT_SCOPE','optical-source-frame')
        self.fixture_profile();self.st('optical-physical-light-proof')['makes'][0]['frames']=[5,5]
        self.has(self.report(),'OPTICAL_FRAME_PARENT_SCOPE','optical-physical-light-proof')
if __name__=='__main__':raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(T(x) for x in ['test_two_graphs','test_gate_removal_and_scope','test_mixed_and_order','test_missing_evidence','test_actual_loader_profile_fence','test_exact_project_graph_extension'])).wasSuccessful())
