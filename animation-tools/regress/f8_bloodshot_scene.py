"""Synthetic source-neutral layer contract and actual installed hybrid2 --lint only."""
import copy,hashlib,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'render'))
import bloodshot_scene as BS

def fixture():
    W,H=320,180; frames=[dict(n=n,i=n*2,shot='synthetic') for n in range(3)]
    q=dict(id='original-fixture',inputs={'camera':{'sha256':'a'*64}},size=[W,H],layers=['background','a','b','effects'],rates={'24':dict(fps=[24,1],frames_n=3,frames=frames)})
    X=dict(rates={'24':{'frames':[dict(f,show={'a':f'a@{f["i"]}','b':f'b@{f["i"]}'}) for f in frames]}})
    parts=lambda f:[dict(layer='a',state='visible',order=1,drawn_i=f['i']),dict(layer='b',state='visible',order=0,drawn_i=f['i'])]
    P=dict(layers=[dict(id=l,kind=k) for l,k in zip(q['layers'],['background','part','part','effects'])],expected={'24':[dict(f,parts=parts(f)) for f in frames]})
    images={}; refs={}
    for index,l in enumerate(q['layers']):
        im=np.zeros((H,W,4),np.uint8)
        if l=='background': im[:]=[30,40,50,255]
        if l in ('a','b'): im[30:80,20+index*20:60+index*20]=[30*index,180,35,255]
        raw=cv2.imencode('.png',im)[1].tobytes(); images[l]=raw; refs[l]=dict(id=l,sha256=BS.sha(raw))
    ledger=dict(format=BS.FORMAT,request=q['id'],inputs=q['inputs'],mode='FULL_CANVAS_PREMATTED',rates={'24':[dict(f,show=x['show'],layers=[dict(id=l,raster=refs[l],**({'drawn_i':f['i']} if l in ('a','b') else {})) for l in q['layers']]) for f,x in zip(frames,X['rates']['24']['frames'])]})
    return q,dict(xsheet=X,layerplan=P),ledger,images

class Cases(unittest.TestCase):
    def setUp(self): self.q,self.F,self.A,self.images=fixture()
    def plan(self): return BS.plan(self.q,self.F,self.A,lambda r:self.images[r['id']])
    def test_exact(self):
        s,c=self.plan(); self.assertEqual(s['24'][0],['background','b','a']); self.assertEqual(len(s['24'][1]),3); self.assertEqual(len(c),4)
    def test_wrong_camera(self): self.A['inputs']={'camera':{'sha256':'b'*64}}; self.assertRaises(BS.RQ.Refused,self.plan)
    def test_wrong_exposure(self): self.A['rates']['24'][1]['show']={'a':'wrong'}; self.assertRaises(BS.RQ.Refused,self.plan)
    def test_wrong_clock(self): self.A['rates']['24'][1]['i']=3; self.assertRaises(BS.RQ.Refused,self.plan)
    def test_missing_layer(self): self.A['rates']['24'][0]['layers'].pop(); self.assertRaises(BS.RQ.Refused,self.plan)
    def test_wrong_drawn_sample(self): self.A['rates']['24'][0]['layers'][1]['drawn_i']=2; self.assertRaises(BS.RQ.Refused,self.plan)
    def test_wrong_hash(self): self.images['a']=self.images['b']; self.assertRaises(BS.RQ.Refused,self.plan)
    def test_unknown_kind(self): self.F['layerplan']['layers'][1]['kind']='unsupported'; self.assertRaises(BS.RQ.Refused,self.plan)
    def test_unapproved_no_export(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d,patch.object(BS.RQ,'permitted',return_value=['missing owner approval']):
            o=Path(d)/'no'; self.assertRaises(BS.RQ.Refused,BS.export,None,None,'request','ledger',o,'/bad','0'*64); self.assertFalse(o.exists())
    def test_real_parser(self):
        exe=os.environ.get('BLOODSHOT_SYNTHETIC_LINT_EXE')
        if not exe: self.skipTest('local actual hybrid2 scene executable not named')
        s,c=self.plan(); slots,rows=s['24'];
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            for rid,(h,b,_,_) in c.items(): (d/f'{h}.png').write_bytes(b)
            scene=d/'scene.txt'; scene.write_bytes(BS.scene_text('24',slots,rows,lambda rid:d/f'{c[rid][0]}.png'))
            p=subprocess.run([exe,'--lint','--json','--size','320x180','--shutter-samples','1'],env={'PATH':'/usr/bin:/bin','HYBRID_SCENE':str(scene)},capture_output=True,timeout=30)
            print('REAL HYBRID2:',p.returncode,p.stdout.decode()[:2000],p.stderr.decode()[:1000]); self.assertEqual(p.returncode,0)
if __name__=='__main__': unittest.main(verbosity=2)
