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
    def test_independent_metric_foreground_and_set_order(self):
        cam,surf,body,d=self.fixture()
        support=np.array([True,False]);near=np.array([2.,np.nan]);far=np.array([2.5,np.nan]);actors=[(support,near,far)]
        # The old capsule is at z=4, but calibrated source extends to z=2.
        p=[dict(center=[0,0,3],radius=.05)]
        A.foreground(p,cam,surf,body)
        with self.assertRaises(A.Hold):A.measured_foreground(p,cam,surf,actors)
        A.measured_foreground([dict(center=[0,0,1],radius=.05)],cam,surf,actors)
        sm=A.surface_mask([[1,'wall'],[1,'floor']],2,'wall')
        A.measured_order(sm,np.array([3.,4.]),actors)
        with self.assertRaises(A.Hold):A.measured_order(sm,np.array([1.,4.]),actors)
        with self.assertRaises(A.Hold):A.measured_order(sm,np.array([2.5,4.]),actors)
        with self.assertRaises(A.Hold):A.measured_order(sm,np.array([np.nan,4.]),actors)
        with self.assertRaises(ValueError):A.surface_mask([[1,'wall'],[1,None]],2,'wall')
    def test_exact_consumer_requires_all_rates(self):
        from studio import optical_profile as OPT
        A.role_set(list(A.COMMON)+[A.N.KIND]*3,A.RECIPE)
        with self.assertRaises(ValueError):A.role_set(list(A.COMMON)+['actor-shadow-geometry'],A.RECIPE)
        with self.assertRaises(A.Hold):A.source_measurements(None,None,{}, {},{}, {},[dict(rate='24',shot='s',i=0),dict(rate='48',shot='s',i=0)],'finite-foreground-dust')
        # Calibrated acquisition is a shared source role; optical finishing
        # output still cannot enter explicit ordinary renderer profile.
        project=dict(render_mode='bloodshot',stages=[dict(id='metric',makes=[dict(kind=OPT.CA.REF)])])
        self.assertFalse(OPT.profile_issues(project))
        project['stages'][0]['makes'][0]['kind']=OPT.Q.EXECUTION
        self.assertTrue(OPT.profile_issues(project))
    def test_ledger_exact_source_swap(self):
        pin=lambda i,k:dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64,draft=False)
        def rec(i,k,parents=()):return (None,dict(pin(i,k),parents=[dict(id=j) for j in parents],guard_parents=[]))
        R={i:rec(i,k,p) for i,k,p in [('ar','bloodshot-raster',[]),('other','bloodshot-raster',[]),('bg','bloodshot-raster',['p','c']),('p','plate',[]),('c','background-plate-catalog',[]),('pkg',A.ER.KIND,[])]}
        P=lambda i:A.pin(R[i][1])
        doc=dict(style=dict(mode='same-view-set'),source=dict(plate=P('p'),catalog=P('c')),geometry=dict(independent_depth=[dict(rate='24',actor_rasters={'head':P('ar')},package=P('pkg'))]))
        e=dict(rate='24',shot='S',i=0);by={'head':dict(raster=P('ar')),'bg':dict(raster=P('bg'))};parts=[dict(id='head',kind='part'),dict(id='bg',kind='background')]
        pkg=dict(inputs={'background-plate-catalog':P('c')},observations=[dict(asset=P('p'),shot='S',i=0)])
        with patch.object(A.RPV,'jd',return_value=pkg):
            A.ledger_scope(doc,e,by,R,parts)
            by['head']['raster']=P('other')
            with self.assertRaises(ValueError):A.ledger_scope(doc,e,by,R,parts)
    def test_material_exact_source_claim(self):
        from world import source_proof as W
        def art(i,k,parents=()):return (None,dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64,draft=False,parents=[dict(id=j) for j in parents],guard_parents=[]))
        rec={'w':art('w','world-directives',['l']),'l':art('l',W.KIND,['visual']),'visual':art('visual','data')}
        src=A.pin(rec['visual'][1]);world={'air':{'scope':[dict(id='dust',source_sha256=src['sha256'])]}}
        claim=dict(path='/air/scope/0/source_sha256',relation='artifact-hash',scope=[0,4],value_sha256=W.digest(src['sha256']),evidence=dict(artifact=src))
        style=dict(id='dust',visual_source=src,appearance_basis='AUTHOR_OPTICAL_STYLE_NOT_MEASURED_PARTICLE')
        with patch.object(A.PC,'approved'),patch.object(A.RPV,'jd',return_value=dict(claims=[claim])):
            self.assertEqual(A.material_scope(None,None,rec,'w',world,[style],2)['dust']['source'],src)
            with self.assertRaises(A.Hold):A.material_scope(None,None,rec,'w',world,[dict(id='dust')],2)
            with self.assertRaises(ValueError):A.material_scope(None,None,rec,'w',world,[style],5)
            wrong=dict(style,visual_source=dict(src,sha256='c'*64))
            with self.assertRaises(ValueError):A.material_scope(None,None,rec,'w',world,[wrong],2)
if __name__=='__main__':unittest.main()
