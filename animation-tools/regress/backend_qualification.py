"""Metadata-only runtime qualification controls. No renderer or subprocess,
no actual image/codec or local tool execution."""
import sys,time,tempfile,unittest,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'world'),str(ROOT/'gates')]
from render import backend_qualification as B,isolated_backend as I
H='a'*64
def pin(i,k):return dict(id=i,kind=k,version=1,fp=H,sha256='b'*64)
def fake():
    t=10_000_000;host=dict(system='Darwin',release='test',machine='arm64')
    d=dict(format=B.RULES,project='fixture',executable=pin('exe',I.EXE_KIND),host=host,sandbox_sha256=H,policy_sha256=H,transport_sha256=H,capability='not-enrolled',verifier=dict(name='independent-fixture',code_sha256=H,protocol=B.RULES),tested_ns=t,probes=[],reviewer=None)
    for i,k in enumerate(I.CHECKS):d['probes'].append(dict(id=k,outcome=B.OUTCOMES[k],command_sha256=f'{i+1:064x}',transcript_sha256=f'{i+10:064x}',started_ns=1+i,finished_ns=100+i,process_id=i+1,exit_code=0,reaped=True))
    return d,t
class T(unittest.TestCase):
    def test_wrong_probe(self):
        d,t=fake();B.observation_shape(d,'fixture',d['executable'],d['host'],now_ns=t)
        for fault in ('missing','reaped','outcome','duplicate','future','other-exe','expired'):
            x=copy.deepcopy(d);now=t
            if fault=='missing':x['probes'].pop()
            elif fault=='reaped':x['probes'][0]['reaped']=False
            elif fault=='outcome':x['probes'][1]['outcome']='UNVERIFIED'
            elif fault=='duplicate':x['probes'][1]['transcript_sha256']=x['probes'][0]['transcript_sha256']
            elif fault=='future':x['probes'][0]['finished_ns']=t+1
            elif fault=='other-exe':x['executable']['id']='other'
            else:now=t+B.MAX_AGE_NS+1
            with self.assertRaises(ValueError,msg=fault):B.observation_shape(x,'fixture',d['executable'],d['host'],now_ns=now)
    def test_no_live_enrollment(self):
        d,t=fake();m=SimpleNamespace(project='fixture',trust=None,ledger=lambda:None)
        sig={k:v for k,v in B.facts(m,d).items()};sig['sig']='fixture';d['reviewer']=sig
        with patch.object(B.SG,'counts',return_value=''),patch.object(B.SG,'verify',return_value='reviewer'):
            with self.assertRaises(B.PC.Hold):B.independent(m,d,{'sha256':H})
        self.assertFalse(B.CAPABILITIES);self.assertFalse(B._OBSERVED)
    def test_no_scope_before_access(self):
        with patch.object(B.CW,'selected_tree',side_effect=AssertionError('source closure before media scope')),patch.object(I.RPV,'closure',side_effect=AssertionError('backend source closure before scope')):
            with self.assertRaises(ValueError):B.stage(None,None,None,[],[],None,{},mode=B.MODE)
            with self.assertRaises(ValueError):B.stage(None,None,None,[],[],None,{},mode=B.MODE,approved_media=True)
            with self.assertRaises(ValueError):I.checked(None)
    def test_job_command_and_group_guards(self):
        # Synthetic non-media byte tokens, no image files written.
        raw=b'original fixture byte token';h=B.P.sha(raw)
        q=dict(id='r',size=[32,18],rates={'24':{'frames_n':2}})
        with tempfile.TemporaryDirectory() as tmp:
            job=Path(tmp).resolve()/'job';job.mkdir();out=job.parent/'out';out.mkdir();exe=job.parent/'exe'
            v=I.job_contract(q,'ledger',H,'request',exe,H,job,{'24':(['asset'],['1 1 960 540 0 0 1 0 1 0']*2)},{'asset':(h,raw,1,True)})
            self.assertEqual(v['files'][h+'.png'],h)
            scene=job/'scene-24.txt';scene.write_text('metadata test only')
            c=v['receipt']['commands'][0];env=c['env'];argv=c['argv']
            self.assertEqual(I.command_job(v,argv,env,exe,job,None,[32,18]),[])
            a=[str(exe),'--stills',str(out),'--at','f0,f1','--json','--size','32x18','--shutter-samples','1','--shutter-deg','0','--no-dither','--no-audio']
            self.assertEqual(len(I.command_job(v,a,env,exe,job,out,[32,18])),2)
            with self.assertRaises(ValueError):I.command_job(v,a[:4]+['f2']+a[5:],env,exe,job,out,[32,18])
            with self.assertRaises(ValueError):I.command_job(v,a,env,exe,job,out,[64,36])
            with self.assertRaises(ValueError):I.exact_outputs(out,[out/'f0.png'])
        with patch.object(I.os,'killpg',side_effect=ProcessLookupError):self.assertTrue(I.group_absent(999))
        with patch.object(I.os,'killpg',return_value=None):self.assertFalse(I.group_absent(999))
        with patch.object(I.os,'killpg',side_effect=PermissionError):self.assertFalse(I.group_absent(999))
    def test_actual_route_and_legacy_refusal(self):
        import run as RUN
        import policy as P,gateset as G,registry as REG,lineage as LIN
        from studio import department_graph as DG
        _,_,out=DG.declaration(B.MODE,'backend',dict(output_id='backend'))
        st=dict(id='backend',run=['{py}','render/isolated_backend.py',B.MODE],inputs=['q','l','e','runtime'],makes=out)
        self.assertEqual(RUN.coordinator_mode(st),B.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(B.MODE,RUN.PRIVATE_GATE_READ_MODES)
        self.assertEqual(P.POLICY['gates'][B.KIND]['runtime-qualification'],B.RULES)
        self.assertEqual(G.ROUTES[B.KIND]['runtime-qualification'][0],B.gate)
        with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,inputs=['q','l','e']))
        with self.assertRaises(ValueError):B.roles(['renderrequest','bloodshotlayers',I.EXE_KIND,'data'])
        w=dict(format=B.RULES,mode=B.MODE,output=out[0]|{'sha256':H},selected=[dict(id=i,kind=k) for i,k in zip(st['inputs'],B.ROLES)],production_eligible=False,authority='INDEPENDENT_RUNTIME_BOUND_BACKEND_METADATA_ONLY')
        self.assertTrue(LIN.environment_matches(st,w,{B.OUT:{'sha256':H}}))
        with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=True))
        for row in B.REGISTRY:self.assertFalse(REG.checker_problem(row))
if __name__=='__main__':unittest.main()
