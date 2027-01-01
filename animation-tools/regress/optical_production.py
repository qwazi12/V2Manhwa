"""Pure metadata/scalar controls, no image bytes or renderer invocation."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import optical_production as O
from finish import production_cels as PC
from studio import media_authority as MA
from regress.optical_qualification import fixture
from regress.native_raster_plan import pin
class T(unittest.TestCase):
    def setUp(self):
        r,q,_,rows,sem,s,e,v=fixture(0);self.r,self.q,self.s,self.e=r,q,s,e
    def att(self):
        s=self.s['frames'][0];c=s['clock'];world=pin('world','world-source-evidence')
        d=dict(format=O.INTENT+'-1',request=self.r[0],baseline=self.r[1],plan=self.r[2],shots=self.r[3],world=world,occlusion=s['occlusion'],raw=s['raw'],clock=c,frame_scope_sha256=s['frame_scope_sha256'],baseline_frame_sha256=s['baseline_frame_sha256'],approved_frame_sha256=s['approved_frame_sha256'],source_evidence=s['source_evidence'],capability='missing',observer=None,owner=None,reviewer=None,authority='INDEPENDENT_APPROVED_NATIVE_OPTICAL_SOURCE_ONLY')
        return d,[c,*self.r[:4],world,s['occlusion'],s['raw'],s['frame_scope_sha256'],s['approved_frame_sha256']]
    def test_source_shape(self):
        d,a=self.att();self.assertEqual(set(O.source_shape(d,*a)),set(O.Q.SOURCE_UNITS))
        with patch.object(O,'signatures'):
            with self.assertRaisesRegex(PC.Hold,'not enrolled'):O.independently_observed(None,d,d['raw'])
    def test_bad_source(self):
        d,a=self.att()
        for key,value in [('world',pin('wrong','world-source-evidence')),('approved_frame_sha256','a'*64),('source_evidence',d['source_evidence'][:-1])]:
            with self.assertRaises(PC.Invalid):O.source_shape(dict(d,**{key:value}),*a)
        with self.assertRaises(PC.Invalid):O.source_roles(['renderrequest','bloodshotlayers','plan-2','shot-plan','world-source-evidence',O.N.KIND,'native-optical-raster',O.INTENT])
    def test_execution_contract(self):
        plan=O.scene_plan(self.q,self.s);refs=[self.r[0],self.r[4],pin('exe',O.IB.EXE_KIND),pin('backend',O.BACKEND)]
        logs=[];inv=[]
        # Split into bounded batches, no actual scene/file writes.
        for rate,chunks in plan['rates'].items():
            for c in chunks:
                scene=O.scene_bytes(c,Path('/tmp').resolve()/'future-job');self.assertTrue(scene.startswith(b'hybrid2 '))
                bs=[]
                for k in range(0,len(c['frames']),O.RW.MAX_BATCH):
                    cli=dict(pictures=[dict(frame=f['local_n'],t_ns=f['local_t_ns']) for f in c['frames'][k:k+O.RW.MAX_BATCH]])
                    bs.append(dict(cli_receipt=cli,cli_sha256=O.RW.sha(O.RW.enc(cli))))
                logs.append(dict(rate=rate,chunk=c['chunk'],descriptor_sha256=c['digest'],scene_sha256='a'*64,lint=dict(clean=True,frames=len(c['frames'])),batches=bs))
                inv += [dict(policy_sha256='a'*64,command_sha256='b'*64,job_sha256='c'*64,stdout_sha256='d'*64,stderr_sha256='e'*64,returncode=0,group_reaped=True)]*(1+len(bs))
        e=dict(backend=refs[3],executable=refs[2],chunks=logs,invocations=inv);d=dict(self.e,runtime_sha256=O.B.digest(e))
        self.assertEqual(len(O.verify_execution(d,e,self.s,plan,refs)),len(self.s['frames']))
        x=copy.deepcopy(d);x['frames'][0]['decoded_rgba_sha256']='a'*64
        with self.assertRaises(PC.Invalid):O.verify_execution(x,e,self.s,plan,refs)
        x=copy.deepcopy(e);x['invocations'][0]['group_reaped']=False
        with self.assertRaises(PC.Invalid):O.verify_execution(dict(d,runtime_sha256=O.B.digest(x)),x,self.s,plan,refs)
        self.assertEqual(O.ProductionSupervisor.MEDIA_MODE,O.EXECUTION);self.assertEqual(O.IB.Supervisor.MEDIA_MODE,'candidate')
    def test_no_scope(self):
        from studio import run as R,department_graph as D,studio_app as APP,registry as REG,policy as P
        for mode,n in ((O.RAW,5),(O.SOURCE,8),(O.EXECUTION,4)):
            params=dict(output_id='output',shot='s',i=0,fps=24) if mode==O.RAW else dict(output_id='output')
            w,_,os=D.declaration(mode,'x',params);s=dict(id='x',run=['{py}',w,mode],inputs=[str(i) for i in range(n)],makes=os)
            self.assertEqual(R.coordinator_mode(s),mode);self.assertEqual(MA.roster({'stages':[s]},['x'],R.coordinator_mode,R.MEDIA_MODES)[0]['mode'],mode)
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
            with self.assertRaises(ValueError):R.coordinator_mode(dict(s,diagnostic=True))
            with patch.object(O.CW,'selected_tree') as tree:
                with self.assertRaises(MA.Refused):R.coordinator_call(mode,None,{'stages':[s]},s['inputs'],[],None,declared=os[0],approved_media=True)
                tree.assert_not_called()
        for r in O.REGISTRY:self.assertFalse(REG.checker_problem(r))
        self.assertFalse(O.SOURCE_CAPABILITIES);self.assertFalse(O.RUNTIME_CAPABILITIES)
if __name__=='__main__':unittest.main()
