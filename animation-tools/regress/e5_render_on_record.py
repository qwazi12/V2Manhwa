"""Synthetic numeric pixel arrays and fake byte readback. No media/renderer."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'render')]
import proof_on_record as P

class Fixture:
    def __init__(self,soft=False):
        self.arr={};self.raw={};self.output={};self.W,self.H=32,18
        shots=[dict(id='s',i=[0,20])];rates={str(r):[dict(n=n,i=n*(240//r),shot='s') for n in range(20*r//240)] for r in (24,48,60)}
        self.q=dict(id='req',size=[32,18],inputs={},layers=['bg','far','near','out','fx'],rates={r:dict(fps=[int(r),1],frames_n=len(f),frames=f) for r,f in rates.items()})
        M=dict(format='motion-3',hz=240,samples_n=21,samples=[dict(i=i) for i in range(21)])
        X=dict(shots=shots,drawings={'h':[dict(id='h@0',i=0),dict(id='h@10',i=10)]},rates={})
        LP=dict(shots=shots,layers=[dict(id='bg',kind='background'),*[dict(id=i,kind='part',actor='h',side='L',part=i) for i in ('far','near','out')],dict(id='fx',kind='effects')],expected={})
        self.F=dict(movement=M,xsheet=X,layerplan=LP)
        self.L=dict(format='bloodshot-layer-assets-1',request='req',inputs={},mode=P.MODE,rates={})
        self.pin=dict(request_id='req',ledger_id='ledger');self.d=dict(format=P.FORMAT,version=P.CANDIDATE_VERSION,authority=P.CA,request=self.pin,exe_sha256=P.sha(b'exe'),size=[32,18],rates={},complete_three_rates=True,timing={},batches=[],lints={})
        for r,rows in rates.items():
            X['rates'][r]=dict(fps=[int(r),1],frames_n=len(rows),frames=[]);LP['expected'][r]=[];self.L['rates'][r]=[];self.d['rates'][r]=[]
            pics=[]
            for x in rows:
                i=x['i'];n=x['n'];di=i//10*10;show={'h':f'h@{di}'}
                X['rates'][r]['frames'].append(dict(x,show=show))
                parts=[dict(layer=k,actor='h',side='L',name=k,drawn_i=di,state='visible',depth=[z,z+.1],order=o) for o,(k,z) in enumerate((('far',3),('near',2)))];parts.append(dict(layer='out',actor='h',side='L',name='out',drawn_i=di,state='out',depth=None,order=None));LP['expected'][r].append(dict(x,parts=parts))
                bg=np.full((18,32,4),[10,20,30,255],np.uint8)
                far=np.zeros_like(bg);far[2:8,2:8]=[50,60,70,255]
                if soft:far[4,4]=[80,90,100,128]
                near=np.zeros_like(bg);near[4:10,4:10]=[110+di,120,130,255]
                out=np.zeros_like(bg);fx=np.zeros_like(bg);fx[:,:,:3]=i+1
                if soft:fx[0,0]=[200,100,40,128]
                layer=[]
                for k,a in [('bg',bg),('far',far),('near',near),('out',out),('fx',fx)]:
                    ref=self.raster(f'{k}-{i}',a)
                    layer.append(dict(id=k,raster=ref,**({'drawn_i':di} if k in ('far','near','out') else {})))
                self.L['rates'][r].append(dict(x,show=show,layers=layer))
                # Independent explicit expected opaque rectangle composition.
                wanted=bg[:,:,:3].copy();wanted[2:8,2:8]=[50,60,70];wanted[4:10,4:10]=[110+di,120,130]
                if soft:wanted[0,0]=[(200*128+10*127+127)//255,(100*128+20*127+127)//255,(40*128+30*127+127)//255]
                t=P.Fraction(n,int(r));t_ns=n*1_000_000_000//int(r)
                self.d['rates'][r].append(dict(x,time=[t.numerator,t.denominator],t_ns=t_ns,width=32,height=18,path=f'{r}/f{n}.png'))
                self.setoutput(r,n,wanted);pics.append(dict(frame=n,t_ns=t_ns))
            cli=dict(pictures=pics);h=P.sha(r.encode());self.d['batches'].append(dict(rate=r,frames=[p['frame'] for p in pics],cli_sha256=P.sha(P.canonical(cli)),cli_receipt=cli,scene_sha256=h));self.d['lints'][r]=dict(scene_sha256=h,receipt=dict(clean=True,frames=len(rows)))
    def raster(self,k,a):
        raw=k.encode();self.raw[k]=raw;self.arr[raw]=a.copy();return dict(id=k,sha256=P.sha(raw))
    def setoutput(self,r,n,a):
        raw=f'output-{r}-{n}'.encode(); self.output[r,n]=raw;self.arr[raw]=a.copy();self.d['rates'][r][n].update(image_sha256=P.sha(raw),bytes=len(raw),decoded_bgr_sha256=P.sha(a.tobytes()))
    def compare(self):
        return P.compare(self.q,self.F,self.L,self.d,self.pin,lambda ref:self.raw[ref['id']],lambda r,n:self.output[r,n],decoder=lambda raw,*args:self.arr[raw])
    def row(self,r,n,layer):return next(x for x in self.L['rates'][r][n]['layers'] if x['id']==layer)
    def image(self,r,n):return self.arr[self.output[r,n]].copy()

class Test(unittest.TestCase):
    def setUp(self):self.w=Fixture()
    def verdict(self,rule,v,w=None):
        F=(w or self.w).compare();got=[x['verdict'] for x in F if x['rule']==rule];self.assertIn(v,got,[(x['rule'],x['verdict'],x['observed']) for x in F]);return F
    def test_exact_native_opaque(self):
        for k in ('02','03','04','05'):self.assertNotIn('FAIL',[x['verdict'] for x in self.verdict('RPO-'+k,'PASS')])
    def test_hidden_and_different_cels_same_pixels(self):
        F=self.verdict('RPO-05','PASS');self.assertNotIn('0 legitimate',next(x['observed'] for x in F if x['rule']=='RPO-05'))
    def test_pure_no_authority(self):self.verdict('RPO-01','NEEDS REVIEW')
    def test_production_never_approved(self):self.verdict('RPO-06','NEEDS REVIEW')
    def test_candidate_pin_fault(self):self.w.d['request']={'request_id':'other'};self.verdict('RPO-01','FAIL')
    def test_wrong_depth_order(self):self.w.F['layerplan']['expected']['24'][0]['parts'][0]['order']=2;self.verdict('RPO-02','FAIL')
    def test_wrong_native_tick(self):self.w.L['rates']['24'][0]['i']=1;self.verdict('RPO-02','FAIL')
    def test_wrong_drawing(self):self.w.row('24',0,'near')['drawn_i']=10;self.verdict('RPO-02','FAIL')
    def test_raster_hash_fault(self):self.w.raw['bg-0']=b'wrong';self.verdict('RPO-02','FAIL')
    def test_output_hash_fault(self):self.w.output['24',0]=b'wrong';self.verdict('RPO-03','FAIL')
    def test_wrong_decoded_hash(self):self.w.d['rates']['24'][0]['decoded_bgr_sha256']=P.sha(b'wrong');self.verdict('RPO-03','FAIL')
    def test_wrong_batch_clock(self):
        b=self.w.d['batches'][0];b['cli_receipt']['pictures'][0]['t_ns']=1;b['cli_sha256']=P.sha(P.canonical(b['cli_receipt']));self.verdict('RPO-03','FAIL')
    def test_candidate_path_fault(self):self.w.d['rates']['24'][0]['path']='../../outside';self.verdict('RPO-03','FAIL')
    def test_visible_layer_swapped(self):
        a=self.w.image('24',0);a[4:8,4:8]=[50,60,70];self.w.setoutput('24',0,a);self.verdict('RPO-04','FAIL')
    def test_repeated_wrong_frame(self):
        self.w.setoutput('24',1,self.w.image('24',0));self.verdict('RPO-04','FAIL')
    def test_soft_blend_review(self):
        w=Fixture(True)
        for r in w.q['rates']:
            a=w.image(r,0);a[0,0]=[1,2,3];w.setoutput(r,0,a)
        F=self.verdict('RPO-04','NEEDS REVIEW',w);self.assertNotIn('FAIL',[x['verdict'] for x in F])
    def test_soft_under_opaque_exact(self):
        w=Fixture(True);a=w.image('24',0);a[4,4]=[1,2,3];w.setoutput('24',0,a);self.verdict('RPO-04','FAIL',w)
    def test_shared_tick_wrong_visible_source(self):
        w=self.w;a=w.arr[w.raw['near-0']].copy();a[4:10,4:10]=[2,3,4,255];w.row('48',0,'near')['raster']=w.raster('alternate',a);b=w.image('48',0);b[4:10,4:10]=[2,3,4];w.setoutput('48',0,b);F=self.verdict('RPO-05','FAIL');self.assertEqual([x['verdict'] for x in F if x['rule']=='RPO-04'],['PASS'])
    def test_shared_tick_hidden_body_layer_changed(self):
        for offset in (0,10):
            w=Fixture();n=offset//5
            # Entire changed source patch is behind nearer opaque body.
            a=w.arr[w.raw[f'far-{offset}']].copy();a[5:7,5:7]=[7,8,9,255]
            w.row('48',n,'far')['raster']=w.raster('alternate-hidden',a)
            # Old exact composite and actual output match unchanged.
            F=self.verdict('RPO-05','FAIL',w)
            self.assertEqual([x['verdict'] for x in F if x['rule']=='RPO-04'],['PASS'])
        w=Fixture();a=w.arr[w.raw['far-0']].copy();w.row('48',0,'far')['raster']=w.raster('distinct-identical',a)
        self.verdict('RPO-05','PASS',w)
    def test_path_scope(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t).resolve();root=d/'project';root.mkdir();other=d/'outside';other.write_bytes(b'x');path=root/'symlink';path.symlink_to(other)
            with self.assertRaises(P.Refused):P.confined(path,root)
    def test_stale_mock_authority(self):
        class Mock:pass
        m=Mock();a=dict(kind='code',sha256=P.sha(b'a'),parents=[],shot=None,frames=None,draft=False,draws=None,version=1);a['fp']=P.fingerprint(a['kind'],a['sha256'],[],None,None,False,None)
        parent=dict(id='p',sha256=a['sha256'],fp=a['fp'],version=2);b=dict(a,parents=[parent]);b['fp']=P.fingerprint(b['kind'],b['sha256'],b['parents'],None,None,False,None);m.d={'artifacts':{'p':a,'b':b}}
        with self.assertRaises(P.Refused):P.parents_current(m,'b')
    def test_mock_live_boundary(self):
        # Mock approval, not actual signer enrolment. Exact registered source
        # byte readback/lineage nonetheless runs end-to-end with fake samples.
        class Mock:
            def file(m,i):return m.root/m.d['artifacts'][i]['path']
            def problems(m,*args):return []
            def verdict(m,*args):return dict(verdict='NEEDS REVIEW',evidence=m.evidence)
        with tempfile.TemporaryDirectory() as t:
            w=self.w;m=Mock();m.root=Path(t).resolve();m.d=dict(rev=7,source={'mock':'approval'},artifacts={});m.evidence=[dict(verdict='NEEDS REVIEW',rule='synthetic')]
            def register(i,kind,raw,parents=(),path=None):
                path=path or i+'.dat';f=m.root/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
                A=m.d['artifacts'];ps=[dict(id=j,**{k:A[j][k] for k in ('sha256','fp','version')}) for j in parents]
                a=dict(kind=kind,path=path,sha256=P.sha(raw),version=1,parents=ps,shot=None,frames=None,draft=False,draws=None)
                a['fp']=P.fingerprint(kind,a['sha256'],ps,None,None,False,None);A[i]=a
                return dict(id=i,kind=kind,version=1,fingerprint=a['fp'],sha256=a['sha256'])
            sources={}
            for k,kind in [('movement','movement'),('xsheet','xsheet'),('layerplan','picture-plan'),('camera','camera')]:
                sources[k]=register(k,kind,P.canonical(w.F.get(k,{})))
            sources['designs']=[register('design','design',b'{}')]
            w.q['inputs']=sources;w.L['inputs']=sources
            q=register('req','renderrequest',P.canonical(w.q),[k for k in sources if k!='designs']+['design'])
            for i,raw in w.raw.items():register(i,'bloodshot-raster',raw,['req'])
            l=register('ledger','bloodshotlayers',P.canonical(w.L),['req']+list(w.raw))
            w.pin=dict(request_id='req',ledger_id='ledger',source_sha256=P.sha(P.canonical(m.d['source'])),request_sha256=q['sha256'],request_fp=q['fingerprint'],ledger_sha256=l['sha256'],ledger_fp=l['fingerprint'],input_sha256=P.sha(P.canonical(sources)));w.d['request']=w.pin
            register('candidate','bloodshot-render-candidate',P.canonical(w.d),['req','ledger'],path='result/candidate.json')
            for (r,n),raw in w.output.items():
                f=m.root/'result'/r/f'f{n}.png';f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
            policy=dict(gates={'bloodshotlayers':{'bloodshot-pixels':P.BL.RULES,'bloodshot-art':'mock'}},human={'bloodshot-art':'owner'})
            def run():
                return P.on_record(m,policy,'candidate',reload=False,decoder=lambda raw,*args:w.arr[raw],check_geometry=False)
            with patch.object(P.RQ,'permitted',return_value=[]),patch.object(P.RQ,'_approved',return_value=[]),patch.object(P.BL,'findings',return_value=m.evidence):
                F=run();self.assertEqual([x['verdict'] for x in F if x['rule']=='RPO-01'],['NEEDS REVIEW'],F);self.assertEqual([x['verdict'] for x in F if x['rule']=='RPO-04'],['PASS'],F);self.assertNotIn('FAIL',[x['verdict'] for x in F]); self.assertEqual([x['verdict'] for x in F if x['rule']=='RPO-06'],['NEEDS REVIEW'])
                # Replacing actual registered bytes cannot pass even though
                # the mocked approvals remain unchanged.
                m.file('movement').write_bytes(b'{}');self.assertIn('FAIL',[x['verdict'] for x in run() if x['rule']=='RPO-01'])

if __name__=='__main__':unittest.main(verbosity=2)
