import sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates')]
import run as RUN
from render import ordinary_auxiliary as A,native_raster_materialize as M,native_raster_worker as NRW
class Tests(unittest.TestCase):
    def fixture(self):
        cam=dict(M=np.array([[1.,0.,0.,0.],[0.,1.,0.,0.],[0.,0.,1.,0.]]))
        surf={'wall':[[-1,-1,5],[1,-1,5],[1,1,5],[-1,1,5]]}
        body={'actor':[dict(id='a',a=[0,0,4],b=[0,1,4],radius=.1)]}
        style=dict(format=A.DESIGN_RULE,layer='effects',shot='S',i=0,source_note='explicit authored source',style=dict(mode='finite-foreground-dust',particles=[dict(id='dust1',material_source='source',radius_m=.05,rgba_u8=[1,2,3,255])]))
        return cam,surf,body,style
    def test_design_and_foreground(self):
        cam,surf,body,d=self.fixture();A.design_shape(d)
        A.foreground([dict(center=[0,0,2],radius=.05)],cam,surf,body)
        keys,depth,own,unknown=A.ray_surfaces(np.zeros(3),np.array([[0.,0.,1.]]),surf)
        self.assertEqual(keys,['wall']);self.assertEqual(depth.tolist(),[5.]);self.assertEqual(own.tolist(),[0]);self.assertFalse(unknown.any())
    def test_foreground_hold(self):
        cam,surf,body,d=self.fixture()
        for z in (0.01,4.,7.):
            with self.assertRaises(A.Hold):A.foreground([dict(center=[0,0,z],radius=.05)],cam,surf,body)
        d['style']['particles'][0]['radius_m']=1
        with self.assertRaises(ValueError):A.design_shape(d)
        d['style']['mode']='make-all-clear'
        with self.assertRaises(ValueError):A.design_shape(d)
    def test_no_authority(self):
        with patch.object(A.CW,'selected_tree',side_effect=AssertionError('source touched')):
            for mode in A.MODES:
                with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,{},mode=mode,approved_media=True)
            with self.assertRaises(ValueError):A.paint_pixels({})
            with self.assertRaises(ValueError):A.paint_proof(None,None,{},'fake')
    def test_exact_auxiliary_parents(self):
        pin=lambda i,k:dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64)
        q=pin('q','renderrequest');s=dict(operation='COPY_APPROVED_AUXILIARY_RGBA',source=dict(kind='effects',auxiliary_recipe=pin('r',A.RECIPE),auxiliary_paint=pin('p',A.PAINT),decoded_bgra_sha256='c'*64))
        self.assertEqual([p['id'] for p in M.recipe_parents(q,s)],['q','r','p'])
        s['source']['auxiliary_paint']['kind']='data'
        with self.assertRaises(ValueError):M.recipe_parents(q,s)
    def test_exact_auxiliary_ledger_roles(self):
        from regress.native_raster_plan import fixture
        q,m,x,p,c,*_=fixture()
        F=dict(movement=m,xsheet=x,layerplan=p,camera=c)
        source=lambda i,k:dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64)
        qref=source('q','renderrequest');bindings=[]
        for n,(key,e) in enumerate(NRW.native(q,F).items()):
            rate,frame,layer=key;l=e['layer'];part=e['part'];z=e['entry']
            use=dict(rate=rate,n=frame,i=z['i'],shot=z['shot'],layer=layer,drawn_i=part['drawn_i'] if part else None)
            if l['kind']=='effects':r=dict(operation='COPY_APPROVED_AUXILIARY_RGBA',source=dict(kind='effects',auxiliary_recipe=source('r'+str(n),A.RECIPE),auxiliary_paint=source('p'+str(n),A.PAINT),decoded_bgra_sha256='c'*64))
            elif l['kind']=='part':r=dict(operation='COPY_FULL_CANVAS_RGBA',source=dict(kind='part',cel=source('c'+str(n),'production-cel'),return_set=source('t','production-cel-return-set'),job='d'*64,decoded_bgra_sha256='c'*64))
            else:r=dict(operation='COPY_OR_ADD_OPAQUE_ALPHA',source=dict(kind='background',plate=source('b'+str(n),'plate'),catalog=source('cat','background-plate-catalog')))
            s=NRW.spec(qref,r,[use]);a=source(s['id'],'bloodshot-raster');a['draft']=False;bindings.append((s,a))
        ledger,_=NRW.ledger_recipe(q,F,bindings);self.assertEqual(set(ledger['rates']),set(q['rates']))
        k=next(i for i,(s,a) in enumerate(bindings) if s['recipe']['source']['kind']=='effects')
        with self.assertRaises(A.PC.Hold):NRW.ledger_recipe(q,F,bindings[:k]+bindings[k+1:])
        s,a=bindings[k];s['recipe']['source']['kind']='background';s['recipe_id']=M.digest(s['recipe'])
        with self.assertRaises(ValueError):NRW.ledger_recipe(q,F,bindings)
    def test_ordinary_runner_given_design(self):
        import json,tempfile
        from manifest import Manifest
        _,_,_,d=self.fixture()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();intent=root/'style.json';intent.write_text(json.dumps(d))
            proj=root/'project.json';proj.write_text(json.dumps(dict(name='ordinary-aux-intake',fps=24,stages=[dict(id='style',department='compositing',kind=A.DESIGN,files=[str(intent)])])))
            out=root/'out';report,code=RUN.run(proj,out,quiet=True)
            self.assertIsNone(report.get('released'))
            m=Manifest(out/'manifest.json',project='ordinary-aux-intake')
            v=m.verdict(A.DESIGN+':style','ordinary-auxiliary-design',A.DESIGN_RULE)
            self.assertIsNotNone(v);self.assertEqual(v['verdict'],'PASS')
            self.assertFalse(any(x.suffix.lower() in ('.png','.wav','.mov','.mp4') for x in out.rglob('*')))
    def test_declaration(self):
        for mode,n,path in [(A.RECIPE,len(A.COMMON),'ordinary-auxiliary-recipe.json'),(A.PAINT,2,'ordinary-auxiliary-paint.png')]:
            st=dict(run=['{py}',A.WORKER,mode],inputs=[str(i) for i in range(n)],makes=[dict(id='a',kind=mode,path=path)])
            self.assertEqual(RUN.coordinator_mode(st),mode);self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES)
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=True))
if __name__=='__main__':unittest.main()
