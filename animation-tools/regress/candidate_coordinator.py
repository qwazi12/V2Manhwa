"""Pure metadata, temporary data path checks, no media/codecs/process.
Hypothetical host and signatures are not actual permission or execution."""
import sys,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'render'),str(ROOT/'regress')]
from render import candidate_coordinator as C,isolated_backend as I,worker as RW
from e5_render_on_record import Fixture
H='1'*64;H2='2'*64
def pin(i,k):return dict(id=i,kind=k,version=1,fp=H,sha256=H2)
def d():
    return dict(format=I.RULES,project='original',request=pin('q','renderrequest'),ledger=pin('l','bloodshotlayers'),executable=pin('e',I.EXE_KIND),
        runtime_observation=pin('runtime','bloodshot-runtime-observation'),transport_sha256=H2,sandbox_sha256=H,host=dict(system='Darwin',release='original',machine='arm64'),policy_sha256=H2,checked={k:True for k in I.CHECKS},authority='INDEPENDENT_ISOLATION_REVIEW_REQUIRED')
class Tests(unittest.TestCase):
    def test_backend_exact_shape(self):
        x=d()
        with patch.object(I,'host',return_value=x['host']):
            I.backend_shape(x,'original',x['request'],x['ledger'],x['executable'])
            for key,value in [('host',dict(system='Linux')),('checked',{}),('executable',pin('other',I.EXE_KIND)),('authority','APPROVED')]:
                b=dict(x);b[key]=value
                with self.assertRaises(ValueError):I.backend_shape(b,'original',x['request'],x['ledger'],x['executable'])
    def test_profile_private_paths(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t).resolve();exe=r/'exe';exe.write_text('test data only');job=r/'job';job.mkdir();runtime=r/'runtime';runtime.mkdir();out=r/'batch';out.mkdir()
            p=I.profile(exe,job,runtime,[out/'f0.png'])
            self.assertIn('(deny network*)',p);self.assertIn('(deny process-fork)',p)
            self.assertIn('(deny default)',p)
            self.assertIn(f'(subpath "{runtime}/home")',p)
            self.assertNotIn(f'(allow file-write* (subpath "{job}")',p)
            self.assertNotIn(f'(allow file-write* (subpath "{runtime}"))',p)
            self.assertNotIn(f'(subpath "{Path.home()}")',p)
            self.assertIn(f'(literal "{out}/f0.png")',p)
    def test_command_whitelist(self):
        with tempfile.TemporaryDirectory() as t:
            r=Path(t).resolve();exe=r/'exe';exe.write_text('{}');job=r/'job';job.mkdir();x=job/'scene-24.txt';x.write_text('{}');out=r/'batch';out.mkdir()
            env={'HYBRID_SCENE':str(x)};common=['--json','--size','32x18','--shutter-samples','1']
            self.assertEqual(I.command_scope([str(exe),'--lint',*common],env,exe,job,None,[32,18]),[])
            a=[str(exe),'--stills',str(out),'--at','f0,f1',*common,'--shutter-deg','0','--no-dither','--no-audio']
            self.assertEqual(I.command_scope(a,env,exe,job,out,[32,18]),[out/'f0.png',out/'f1.png'])
            for bad in (a+['--network'],a[:4]+['f0,f0']+a[5:]):
                with self.assertRaises(ValueError):I.command_scope(bad,env,exe,job,out,[32,18])
            with self.assertRaises(ValueError):I.command_scope(a,dict(env,HOME='/fake'),exe,job,out,[32,18])
    def test_frame_receipt_metadata(self):
        f=Fixture();groups=C.P.native(f.q,f.F['movement'],f.F['xsheet'],f.F['layerplan'],f.L)
        rows=C.frame_receipt(f.d,f.q,f.F,f.L,groups,f.pin);self.assertEqual(len(rows),11)
        bad=copy.deepcopy(f.d);bad['rates']['24'][0]['i']=99
        with self.assertRaises(ValueError):C.frame_receipt(bad,f.q,f.F,f.L,groups,f.pin)
    def test_legacy_authority_rejected(self):
        f=Fixture();f.d['authority']='LEGACY_UNISOLATED_DIAGNOSTIC_ONLY';groups=C.P.native(f.q,f.F['movement'],f.F['xsheet'],f.F['layerplan'],f.L)
        with self.assertRaisesRegex(ValueError,'legacy'):C.frame_receipt(f.d,f.q,f.F,f.L,groups,f.pin)
    def test_execution_receipt_no_approval(self):
        f=Fixture();groups=C.P.native(f.q,f.F['movement'],f.F['xsheet'],f.F['layerplan'],f.L)
        rows=C.frame_receipt(f.d,f.q,f.F,f.L,groups,f.pin)
        v={k:H for k in ('policy_sha256','command_sha256','job_sha256','stdout_sha256','stderr_sha256')};v.update(returncode=0,group_reaped=True)
        b=C.execution_receipt(H,pin('backend',I.KIND),pin('req','renderrequest'),pin('ledger','bloodshotlayers'),rows,[v]);self.assertFalse(b['production_eligible'])
        v['group_reaped']=False
        with self.assertRaisesRegex(ValueError,'reaping'):C.execution_receipt(H,pin('backend',I.KIND),pin('req','renderrequest'),pin('ledger','bloodshotlayers'),rows,[v])
    def test_explicit_flag_before_access(self):
        with patch.object(C,'planned',side_effect=AssertionError('no source access')):
            for value in (False,0,None,'yes'):
                with self.assertRaisesRegex(ValueError,'approved media'):C.staged_candidate(None,None,None,[],[],None,{},approved_media=value)
        with patch.object(I,'authorize',side_effect=AssertionError('no backend access')):
            with self.assertRaisesRegex(ValueError,'approved media'):I.Supervisor(None)
    def test_rw_no_direct_production_fallback(self):
        with patch.object(RW,'fresh',side_effect=AssertionError('no inputs allowed')) ,patch.object(RW.subprocess,'run',side_effect=AssertionError('no process')):
            with self.assertRaises(Exception):RW.render(None,None,None,None,None,None,None)
            with self.assertRaises(Exception):RW.render(None,None,None,None,None,None,None,approved_media=True)
if __name__=='__main__':unittest.main()
