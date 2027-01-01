"""Read-only executable identity controls; no actual provider or subprocess."""
import sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import provider_guard as G, provider_executor_preflight as P
from finish import art_dispatch as AD,production_cels as PC
from assets import design_dispatch as DD
from studio.manifest import Manifest

class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.p=Path(self.t.name).resolve();self.m=Manifest(self.p/'manifest.json','unit-studio')
        self.exe=self.p/'.local/bin/codex';self.exe.parent.mkdir(parents=True);self.exe.write_bytes(b'non-runnable test sentinel');self.exe.chmod(0o700)
        self.modelbase=dict(provider='codex',model='test-only',version='fixture',adapter='test-adapter')
        pm=self.add('painter-model','data',G.canon(dict(format='painter-model-1',**self.modelbase)))
        self.sources=[self.add('story','source',b'story'),self.add('jobs',PC.JOB_KIND,G.canon(dict(format=PC.JOB_FORMAT,version=PC.RULES,painter_model=PC.pin(self.m.d["artifacts"][pm["id"]])))),pm]
        self.refs=[self.add('bin','provider-executable',self.exe.read_bytes()),self.add('conf','provider-config',b'configuration'),self.add('model','provider-model',G.canon(dict(format=P.MODEL,**self.modelbase,tool='test-tool',executable_sha256=__import__('hashlib').sha256(self.exe.read_bytes()).hexdigest())))]
        self.scope=dict(project='unit-studio',stage='art-dispatch',role='painter',provider='codex',operation='generate-image',model='test-only',
          executable=str(self.exe),executable_sha256=self.refs[0]['sha256'],executable_version='fixture',config_sha256=self.refs[1]['sha256'],
          command_sha256='0'*64,auth_channel=G.PROVIDERS['codex'],source_refs=self.sources,execution_refs=[],environment=G.ENV.copy())
        self.bind(P.expected_command(self.scope))
    def add(self,id,kind,b):
        p=self.p/(id+'.data');p.write_bytes(b);self.m.register(id,kind,p.name);return AD.ref(self.m.d['artifacts'][id])
    def bind(self,command):
        record=self.add('command','provider-command',G.canon(command));self.scope.update(command_sha256=record['sha256'],execution_refs=self.refs+[record])
    def test_actual_bytes_fixed_command_no_launch(self):
        r=P.verify(self.m,self.scope);self.assertTrue(r['verified']);self.assertFalse(r['provider_invoked']);self.assertFalse(r['may_launch']);self.assertEqual(r['scope_sha256'],G.digest(self.scope))
    def design_scope(self):
        self.scope.update(role=DD.ROLE,stage=DD.STAGE,source_refs=[self.sources[0],self.add('design-jobs',DD.JOB_KIND,G.canon(dict(format=DD.FORMAT,version=DD.RULES,model=dict(**self.modelbase,tool='test-tool',executable_sha256=self.scope['executable_sha256']))))])
        self.bind(P.expected_command(self.scope))
    def test_exact_design_contract(self):
        self.design_scope();c=P.expected_command(self.scope)
        self.assertEqual((c['input_contract'],c['input_format'],c['input_rule'],c['output_contract']),(DD.JOB_KIND,DD.FORMAT,DD.RULES,DD.RAW_KIND))
        self.assertTrue(P.verify(self.m,self.scope)['verified'])
    def test_wrong_job_schema_or_command_refused(self):
        cel=P.expected_command(self.scope);self.design_scope();self.bind(cel)
        self.assertRaisesRegex(ValueError,'fixed declarative',P.verify,self.m,self.scope)
        self.bind(P.expected_command(self.scope));self.scope['source_refs']=self.sources
        self.assertRaisesRegex(ValueError,'role-appropriate art job set',P.verify,self.m,self.scope)
    def test_mixed_or_missing_selected_job_set(self):
        self.design_scope();self.scope['source_refs'].append(self.sources[1])
        self.assertRaisesRegex(ValueError,'role-appropriate art job set',P.verify,self.m,self.scope)
        self.scope['source_refs']=[self.sources[0]]
        self.assertRaisesRegex(ValueError,'role-appropriate art job set',P.verify,self.m,self.scope)
    def test_unknown_role_no_default(self):
        self.scope.update(role='foreign-painter')
        self.assertRaisesRegex(ValueError,'unsupported exact art role/stage',P.verify,self.m,self.scope)
    def test_typed_model_pin_and_adapter(self):
        self.assertRaisesRegex(ValueError,'expected execution adapter',P.verify,self.m,self.scope,'wrong-adapter')
        r=P.verify(self.m,self.scope,'test-adapter');self.assertEqual(r['model_sha256'],self.refs[-1]['sha256'])
        self.refs[-1]=self.add('model','provider-model',G.canon(dict(format=P.MODEL,**dict(self.modelbase,model='foreign'),tool='test-tool',executable_sha256=self.scope['executable_sha256'])))
        self.bind(P.expected_command(self.scope))
        self.assertRaisesRegex(ValueError,'model identity differs',P.verify,self.m,self.scope)
    def test_missing_painter_model_selected(self):
        self.scope['source_refs']=self.sources[:2]
        self.assertRaisesRegex(ValueError,'painter model must be selected',P.verify,self.m,self.scope)
    def test_environment_work_order_requires_exact_intent_tools(self):
        self.design_scope()
        tools={r['kind']:PC.pin(self.m.d['artifacts'][r['id']]) for r in self.scope['execution_refs']}
        def replace_intent(t):
            it=self.add('environment-intent','environment-art-dispatch-intent',G.canon(dict(format='environment-art-dispatch-intent-2',tools=t)))
            j=self.add('environment-jobs',DD.JOB_KIND,G.canon(dict(format=DD.FORMAT,version=DD.RULES,authority='ENVIRONMENT_CANDIDATE_WORK_ORDER_ONLY',intent=PC.pin(self.m.d['artifacts'][it['id']]),model=dict(**self.modelbase,tool='test-tool',executable_sha256=self.scope['executable_sha256']))))
            self.scope['source_refs']=[self.sources[0],j,it]
        replace_intent(tools);self.assertTrue(P.verify(self.m,self.scope)['verified'])
        # Byte-identical alias is not the independently signed tool ID.
        alias=self.add('other-model','provider-model',self.m.file('model').read_bytes())
        replace_intent(dict(tools,**{'provider-model':PC.pin(self.m.d['artifacts'][alias['id']])}))
        self.assertRaisesRegex(ValueError,'intent tool/executable/model/command scope differs',P.verify,self.m,self.scope)
    def test_replaced_disk_binary(self):
        self.exe.write_bytes(b'another sentinel');self.assertRaisesRegex(ValueError,'actual executable bytes',P.verify,self.m,self.scope)
    def test_not_executable(self):
        self.exe.chmod(0o600);self.assertRaisesRegex(ValueError,'not a regular executable',P.verify,self.m,self.scope)
    def test_symlink(self):
        other=self.exe.with_name('other');self.exe.rename(other);self.exe.symlink_to(other);self.assertRaisesRegex(ValueError,'not a symlink',P.verify,self.m,self.scope)
    def test_even_current_approved_command_cannot_supply_argv(self):
        self.bind(dict(P.expected_command(self.scope),argv=['arbitrary']));self.assertRaisesRegex(ValueError,'fixed declarative',P.verify,self.m,self.scope)
    def test_changed_environment_refused(self):
        self.scope['environment']=dict(G.ENV,HOME='custom-home');self.assertRaisesRegex(ValueError,'fixed environment',P.verify,self.m,self.scope)
    def test_stale_source_record(self):
        self.add('story','source',b'changed');self.assertRaisesRegex(ValueError,'absent/changed',P.verify,self.m,self.scope)
if __name__=='__main__': unittest.main()
