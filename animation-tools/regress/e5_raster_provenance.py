"""No media: numeric arrays; mock source-byte and authority boundaries."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'render'),str(R/'regress')]
import raster_provenance as V
from e5_render_on_record import Fixture
P=V.P

class Tests(unittest.TestCase):
    def setUp(self):
        w=self.w=Fixture();self.size=w.q['size']
        self.e=V.P.native(w.q,w.F['movement'],w.F['xsheet'],w.F['layerplan'],w.L)[0][0]
        self.layer=w.F['layerplan']['layers'][1];self.ref=w.row('24',0,'far');self.source=w.arr[w.raw['far-0']].copy()
        p=self.e['e']['parts'][0];self.job=dict(actor='h',side='L',part='far',layer='far',shot='s',i=0,drawn_i=0,drawing='h@0',state='visible',expected=p,canvas=self.size,uses=[dict(rate='24',frame=0,i=0,shot='s')],disposition='PAINT_CANDIDATE')
    def part(self,source=None,actual=None):
        return V.part_use(self.layer,self.e,self.ref,self.job,self.source if source is None else source,self.source if actual is None else actual,self.size)
    def plate(self,p,source=None,actual=None):
        bg=self.w.arr[self.w.raw['bg-0']]
        return V.plate_use(dict(kind='background'),self.e,bg if source is None else source,bg if actual is None else actual,p,self.size)
    def test_exact_part(self):self.assertEqual(self.part(),P.sha(self.source.tobytes()))
    def test_hidden_colour(self):
        actual=self.source.copy();actual[0,0,:3]=[21,31,41];self.assertEqual(self.part(actual=actual),P.sha(self.source.tobytes()))
    def test_wrong_actor_side_part(self):
        for k,v in [('actor','other'),('side','R'),('part','near')]:
            j=self.job.copy();self.job[k]=v
            with self.assertRaises(P.Refused):self.part()
            self.job=j
    def test_wrong_pose_tick_rate(self):
        for k,v in [('i',1),('drawn_i',10),('shot','wrong'),('uses',[dict(rate='60',frame=0,i=0,shot='s')]),('expected',{})]:
            j=self.job.copy();self.job[k]=v
            with self.assertRaises(P.Refused):self.part()
            self.job=j
    def test_wrong_source_pixels(self):
        q=self.source.copy();q[2,2,0]=99
        with self.assertRaises(P.Refused):self.part(actual=q)
    def test_transparent_source(self):
        q=np.zeros_like(self.source)
        with self.assertRaises(P.Refused):self.part(source=q,actual=q)
    def test_unapproved_matte(self):
        q=self.source.copy();q[2,2,3]=0
        with self.assertRaises(P.Refused):self.part(actual=q)
    def test_exact_plate(self):
        p=dict(guide_shot='s',guide_i=0,role='background-only',actor_placeholders=False,size=self.size)
        self.plate(p,source=self.w.arr[self.w.raw['bg-0']][:,:,:3])
    def test_wrong_plate(self):
        p=dict(guide_shot='s',guide_i=0,role='background-only',actor_placeholders=False,size=self.size);q=self.w.arr[self.w.raw['bg-0']].copy();q[0,0,:3]=[99,98,97]
        with self.assertRaises(P.Refused):self.plate(p,actual=q)
        p['guide_i']=1
        with self.assertRaises(V.Hold):self.plate(p)
    def test_technical_raster_roles(self):
        # Real guarded fingerprint API and closed direct role selection.
        A={}
        def rec(i,kind,parents=(),guards=()):
            make=lambda k:dict(id=k,version=A[k]['version'],sha256=A[k]['sha256'],fp=A[k]['fp'])
            a=dict(id=i,kind=kind,version=1,sha256=P.sha(i.encode()),parents=[make(k) for k in parents],guard_parents=[make(k) for k in guards],shot=None,frames=None,draft=False)
            a['fp']=P.record_fingerprint(a);A[i]=a;return a
        m=SimpleNamespace(d={'artifacts':A})
        rec('req','renderrequest');rec('cel','cel-candidate');rec('ret','cel-return-set');rec('pc','production-cel');rec('pr','production-cel-return-set');rec('plate','plate');rec('cat','background-plate-catalog');rec('code','code')
        for i,parents in [('legacy',['req']),('bound',['req','cel','ret']),('production',['req','pc','pr']),('bg',['req','plate','cat'])]:
            found=P.BL.raster_roles(m,rec(i,'bloodshot-raster',parents,guards=['code']),'req');self.assertEqual(set(found.values()),set(parents))
        for parents in (['req','cel'],['req','cat','cel'],['req','cat','plate','ret'],['cel','ret'],['req','pc','ret'],['req','cel','pr']):
            with self.assertRaises(P.RQ.Refused):P.BL.raster_roles(m,rec('bad','bloodshot-raster',parents),'req')
        # Guard is not selected role and changing guard ref invalidates it.
        a=rec('guard-only','bloodshot-raster',['req'],guards=['cel','ret'])
        self.assertEqual(P.BL.raster_roles(m,a),{'renderrequest':'req'})
        A['cel']['version']=2
        with self.assertRaises(P.RQ.Refused):P.BL.raster_roles(m,a)
    def test_guard_not_source(self):
        a=dict(parents=[{'id':'request'}],guard_parents=[{'id':'source'}])
        with self.assertRaises(P.Refused):V.require_sources(a,['request','source'])
    def test_draft_rejected(self):
        class M:
            d={'artifacts':{'x':dict(kind='cel-candidate')}}
            def problems(self,*args):return [dict(code='DRAFT',artifact='x',detail='draft')]
        with self.assertRaises(P.Refused):V.approved(M(),dict(gates={'cel-candidate':{'visual-art':'v'}}),'x')
    def test_stale_source_bytes(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'source';p.write_bytes(b'a');rec={'s':(p,{'sha256':P.sha(b'a')})};self.assertEqual(V.stable(rec,'s'),b'a');p.write_bytes(b'b')
            with self.assertRaises(P.Refused):V.stable(rec,'s')
    def bound_mock(self,bind=False,fault=None,production=False):
        # Exact fake registered sources/ledger; no signatures or media.
        # Closure and approval callbacks are mocked deliberately; unsupported
        # old schema remains HOLD even if all approval callbacks say yes.
        w=self.w
        with tempfile.TemporaryDirectory() as t:
            class M:
                def file(m,i):return m.root/m.d['artifacts'][i]['path']
                def problems(m,*args):return []
            m=M();m.root=Path(t).resolve();m.d={'artifacts':{}};A=m.d['artifacts']
            def reg(i,k,b,ps=(),scope=None):
                path=i+'.dat';(m.root/path).write_bytes(b);parents=[dict(id=j,**{x:A[j][x] for x in ('version','sha256','fp')}) for j in ps]
                a=dict(id=i,kind=k,path=path,sha256=P.sha(b),version=1,parents=parents,shot=None,frames=None,draft=False)
                a.update(scope or {});a['fp']=P.record_fingerprint(a);A[i]=a;return dict(id=i,kind=k,version=1,fingerprint=a['fp'],sha256=a['sha256'])
            qrefs={r:reg(r,k,P.canonical(w.F.get(r,{}))) for r,k in [('movement','movement'),('xsheet','xsheet'),('layerplan','picture-plan'),('camera','camera')]}
            qrefs['designs']=[reg('des','design',b'{}')]
            w.q['inputs']=w.L['inputs']=qrefs
            reg('req','renderrequest',P.canonical(w.q),['movement','xsheet','layerplan','camera','des'])
            rows=[]
            if bind:
                j=dict(self.job,id='job',uses=[dict(rate=r,frame=0,i=0,shot='s') for r in w.q['rates']])
                jp={k:V.pin(A[v]) for k,v in [('motion','movement'),('camera','camera'),('xsheet','xsheet'),('plan','layerplan')]}
                reg('jobs',V.PC.JOB_KIND if production else 'cel-job-set',P.canonical(dict(format=V.PC.JOB_FORMAT if production else V.CEL.JOBS,version=V.PC.RULES,inputs=jp,jobs=[j])),['movement','camera','xsheet','layerplan'])
                rgb=self.source.copy()
                if fault=='source':rgb[2,2,:3]=[99,98,97]
                b=b'exact-source';w.arr[b]=rgb
                scope=dict(shot='s',frames=[0,1],draws=dict(actor='h',side='L',part='far',item='job'))
                reg('cel',V.PC.CEL_KIND if production else 'cel-candidate',b,['jobs'],scope)
                reg('returns',V.PC.RETURN_KIND if production else 'cel-return-set',b'{}',['jobs','cel'])
                measure=dict(decoded_bgra_sha256=P.sha(rgb.tobytes()))
                rows={'job':(j,A['cel'],measure,m.file('cel'))} if production else [dict(job='job',cel=V.pin(A['cel']),measurements=measure)]
            for i,b in w.raw.items():reg(i,'bloodshot-raster',b,['req','cel','returns'] if bind and i=='far-0' else ['req'])
            reg('ledger','bloodshotlayers',P.canonical(w.L),['req',*w.raw])
            c=SimpleNamespace(m=m,id='ledger',root=m.root,project={})
            with patch.object(V.RQ,'permitted',return_value=[]),patch.object(V.RQ,'_approved',return_value=[]):
                run=lambda:V.inspect(c,{},reload=False,decoder=lambda raw,*args:w.arr[raw],return_verifier=lambda rc:(rows,[{'verdict':'NEEDS REVIEW' if fault=='joins' else 'PASS'}] if production else []))
                if fault:
                    with self.assertRaises(P.Refused):run()
                    return
                out,holds,live=run()
                self.assertEqual(len(out),3 if bind else 0);self.assertEqual(len(holds),52 if bind else 55);self.assertFalse(live)
    def test_live_mock_sole_request_holds(self):self.bound_mock()
    def test_live_mock_bound_part(self):self.bound_mock(True)
    def test_live_mock_bound_part_substitution(self):self.bound_mock(True,'source')
    def test_production_mock_exact_source_pair(self):self.bound_mock(True,production=True)
    def test_production_mock_missing_join_acceptance_refuses(self):self.bound_mock(True,'joins',production=True)
    def test_production_mock_foreign_source_refuses(self):self.bound_mock(True,'source',production=True)

if __name__=='__main__':unittest.main(verbosity=2)
