"""Scalar-only optical candidate runtime boundary. No media, codec or renderer."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress.optical_successor import fixture,pin
from render import optical_candidate as C
from finish import production_cels as PC
from studio import media_authority as MA

def make():
    q,F,r=fixture()
    with patch.object(C.O.BS,'MAX_IMAGES',2):p=C.O.mapping(q,F,r)
    refs=[pin('provider',C.O.KIND),pin('request','renderrequest'),pin('base',C.O.ERC.LEDGER),pin('exe',C.O.IB.EXE_KIND)]
    p.update(request_pin=refs[1],base_ledger=refs[2],executable=refs[3])
    w=C.expected(p,*refs)
    rows=[dict(**v,path=f'{rate}/f{n}.png',image_sha256='a'*64,decoded_bgr_sha256='c'*64,decoded_rgba_sha256=v['expected_rgba_sha256'],width=p['size'][0],height=p['size'][1],bytes=100) for (rate,n),v in w.items()]
    d=dict(format=C.RULES,provider=refs[0],request=refs[1],base_ledger=refs[2],executable=refs[3],frames=rows,authority='PRIVATE_OPTICAL_CANDIDATE_ONLY',execution=None)
    return p,refs,d
class T(unittest.TestCase):
    def test_complete_receipt(self):
        p,r,d=make();self.assertEqual(C.receipt_scope(d,p,*r),d['frames'])
        x=C.commands(p,Path('/tmp').resolve()/'exe',Path('/tmp').resolve()/'job',Path('/tmp').resolve()/'output')
        self.assertEqual(sum(len(b['scope']) for c in x for b in c['batches']),len(d['frames']))
        self.assertTrue(all(c['batches'][0]['scope'][0]['local_n']==0 for c in x))
        self.assertTrue(all(a['source']['kind']==C.O.C.KIND for c in x for b in c['batches'] for a in b['scope']))
    def test_bad_receipt(self):
        p,r,d=make()
        for key,value in [('decoded_rgba_sha256','f'*64),('local_n',99),('source',pin('wrong',C.O.C.KIND)),('i',99999)]:
            x=copy.deepcopy(d);x['frames'][0][key]=value
            with self.assertRaises(PC.Invalid):C.receipt_scope(x,p,*r)
        with self.assertRaises(PC.Invalid):C.receipt_scope(dict(d,execution={}),p,*r)
        with self.assertRaises(PC.Invalid):C.receipt_scope(dict(d,frames=d['frames'][:-1]),p,*r)
    def backend(self):
        p,r,d=make()
        return r,dict(format=C.BACKEND+'-1',provider=r[0],request=r[1],base_ledger=r[2],executable=r[3],host=C.IB.host(),sandbox_sha256='a'*64,policy_sha256='b'*64,runtime_evidence_sha256='c'*64,capability='unavailable',checked={x:True for x in C.IB.CHECKS},owner=None,reviewer=None)
    def test_backend_shape(self):
        import tempfile,uuid
        from regress import keys
        from manifest import Manifest
        from studio import signer as SG
        refs,d=self.backend();C.backend_shape(d,refs)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);trust,people=keys.make(p/'keys',{'owner':'owner','reviewer':'reviewer'});out=p/'out';out.mkdir();m=Manifest(out/'manifest.json',project='fixture',trust=trust)
            a=dict(kind=C.BACKEND,draft=False)
            for role in ('owner','reviewer'):
                k=people[role];f=C.backend_facts(m,a,d,role);f.update(signer=k.principal,key_id=k.id,event='fixture-'+uuid.uuid4().hex,time='2000-01-01T00:00:00Z');d[role]=dict(f,sig=k.sign(SG.canon(f)))
            with patch.object(C.IB,'sha') as h:
                with self.assertRaisesRegex(PC.Hold,'not enrolled'):C.authorize_backend(m,a,d,refs,p/'exe')
                h.assert_not_called()
    def test_backend_foreign(self):
        refs,d=self.backend();x=copy.deepcopy(d);x['checked']['network_denied']=False
        with self.assertRaises(PC.Invalid):C.backend_shape(x,refs)
        with self.assertRaises(PC.Invalid):C.backend_shape(dict(d,provider=pin('wrong',C.O.KIND)),refs)
        self.assertEqual(C.OpticalSupervisor.MEDIA_MODE,C.MODE);self.assertEqual(C.IB.Supervisor.MEDIA_MODE,'candidate')
    def test_execution_receipt_metadata(self):
        p,r,d=make();bp=pin('backend',C.BACKEND);chunks=[];inv=[]
        for rate,cs in sorted(p['rates'].items(),key=lambda x:int(x[0])):
            for c in cs:
                cli=dict(pictures=[dict(frame=f['local_n'],t_ns=f['local_t_ns']) for f in c['frames']])
                chunks.append(dict(rate=rate,chunk=c['chunk'],scene_descriptor_sha256=c['digest'],scene_sha256='f'*64,lint=dict(clean=True,frames=len(c['frames'])),batches=[dict(cli_receipt=cli,cli_sha256=C.RW.sha(C.RW.enc(cli)))]))
                inv.extend([dict(policy_sha256='a'*64,command_sha256='b'*64,job_sha256='c'*64,stdout_sha256='d'*64,stderr_sha256='e'*64,returncode=0,group_reaped=True)]*2)
        d['execution']=dict(backend=bp,invocations=inv,chunks=chunks)
        self.assertEqual(C.verify_execution(d,p,r,bp),d['frames'])
        x=copy.deepcopy(d);x['execution']['invocations'][0]['group_reaped']=False
        with self.assertRaises(PC.Invalid):C.verify_execution(x,p,r,bp)
        x=copy.deepcopy(d);x['execution']['chunks'][0]['batches'][0]['cli_receipt']['pictures'][0]['t_ns']=99
        with self.assertRaises(PC.Invalid):C.verify_execution(x,p,r,bp)
    def test_no_scope(self):
        from studio import run as R,department_graph as D,studio_app as APP,policy as P,registry as REG,lineage as L
        w,dept,os=D.declaration(C.MODE,'cand',{'output_id':'cand'})
        s=dict(id='cand',diagnostic=True,run=['{py}',w,C.MODE],inputs=['q','l','e','p','b'],makes=os)
        self.assertEqual(R.coordinator_mode(s),C.MODE)
        self.assertEqual(MA.roster({'stages':[s]},['cand'],R.coordinator_mode,R.MEDIA_MODES)[0]['mode'],C.MODE)
        with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
        with self.assertRaises(ValueError):R.coordinator_mode(dict(s,diagnostic=False))
        with patch.object(C.CW,'selected_tree') as tree:
            with self.assertRaises(MA.Refused):R.coordinator_call(C.MODE,None,{'stages':[s]},s['inputs'],[],None,declared=os[0],approved_media=True)
            tree.assert_not_called()
        with self.assertRaises(PC.Invalid):C.stage(None,None,None,[],[],None,{},approved_media=False)
        self.assertEqual(P.POLICY['gates'][C.KIND]['final-sequence'],'not-built')
        selected=[dict(id=i,kind=k) for i,k in zip(s['inputs'],['renderrequest',C.O.ERC.LEDGER,C.IB.EXE_KIND,C.O.KIND,C.BACKEND])]
        w=dict(format=C.RULES,mode=C.MODE,output=os[0]|{'sha256':'a'*64},execution_receipt=dict(backend=selected[-1],invocations=[{}],chunks=[{}]),selected=selected,must_register_draft=True,production_eligible=False,authority='PRIVATE_OPTICAL_EXECUTION_ONLY')
        # Lineage matcher is structural only. The independent gate verifies actual
        # in-process execution and all decoded frames.
        f={os[0]['path']:{'sha256':'a'*64}};self.assertTrue(L.optical_candidate_matches(s,w,f));self.assertFalse(L.optical_candidate_matches(s,dict(w,selected=selected[:-1]),f));self.assertFalse(L.optical_candidate_matches(dict(s,diagnostic=False),w,f))

        for rule in C.REGISTRY:self.assertFalse(REG.checker_problem(rule))
if __name__=='__main__':unittest.main()
