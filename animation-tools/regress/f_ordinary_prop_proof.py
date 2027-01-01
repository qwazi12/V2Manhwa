"""Numeric arrays only: no codec, source media, runtime or observer."""
import copy,unittest,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'render')]
import numpy as np
from unittest.mock import patch
from f_ordinary_prop_consumer import fixture,SHAPES
from render import ordinary_prop_proof as P,ordinary_prop_ledger as L,proof_on_record as RP

def sample(name,shape):
    *f,actual,arrays=fixture(name,shape)
    q,F,req,_,_,_,base,props=f;ledger=L.combine(*f)
    src={}
    for rid in base:
        a=np.zeros((q['size'][1],q['size'][0],4),np.uint8)
        if rid=='base-background':a[:,:,3]=255
        elif rid in ('base-wallface','base-actor.head'):a[1:4,1:4]=[50,50,50,255]
        src[rid]=a
    for p in props:src[p['artifact']['id']]=arrays[p['source']['id']]
    receipt=dict(format=P.RULES,kind=P.CANDIDATE,size=q['size'],request=ledger['request'],prop_requests=ledger['prop_requests'],rates={})
    final={}
    for rate,rows in P.native_roster(q).items():
        receipt['rates'][rate]=[]
        for e,f in zip(rows,ledger['rates'][rate]):
            arr,_=RP.composite([src[z['raster']['id']] for z in f['layers']]);path=rate+'/f'+str(e['n'])+'.png';h=P.W.sha(arr.tobytes())
            final[path]=(h,arr)
            receipt['rates'][rate].append(dict(e,path=path,image_sha256=h,decoded_bgr_sha256=h))
    return q,ledger,req,receipt,src,final
def proof(x):
    q,l,req,d,src,final=x
    return P.frame_readback(q,l,req,d,lambda z:src[z['id']],lambda z:final[z['path']])
class T(unittest.TestCase):
    def test_two_worlds_all_rates(self):
        for n,s in SHAPES:
            x=sample(n,s);out=proof(x);self.assertEqual(len(out),11);self.assertTrue(all(z['visible_pixels']>0 and z['authority'].endswith('NOT_BLIND_SEMANTIC_OBSERVATION') for z in out))
    def test_scene_scope(self):
        from f_prop_layer_scope import pin
        for n,s in SHAPES:
            # Exact scene metadata should preserve numeric slot/frame roster,
            # not claim that the commands or dummy byte pins are actual media.
            f=fixture(n,s);q,F,req,qp,rp,base,br,props,actual,arrays=f
            ledger=L.combine(*f[:8]);scenes=L.commands(q,F,ledger,req,lambda z:actual[z['id']]);cache={i:('a'*64,b'',v['visible_pixels'],v['opaque']) for i,v in actual.items()}
            d=P.scene_record(q,ledger,qp,pin(L.KIND),rp,scenes,cache);self.assertFalse(d['production_release'])
            b=copy.deepcopy(scenes);b['60'][1].pop()
            with self.assertRaisesRegex(ValueError,'frame/raster slots'):P.scene_record(q,ledger,qp,pin(L.KIND),rp,b,cache)
    def test_wrong_actual_final_even_self_consistent_hash(self):
        x=sample(*SHAPES[0]);d=x[3]['rates']['60'][0];p=d['path'];a=x[5][p][1].copy();a[0,0]=255;h=P.W.sha(a.tobytes());d.update(image_sha256=h,decoded_bgr_sha256=h);x[5][p]=(h,a)
        with self.assertRaisesRegex(ValueError,'composite differs'):proof(x)
    def test_wrong_source_clock_omission(self):
        for change in ('clock','source','omission'):
            x=sample(*SHAPES[1]);d=x[3]['rates']['24'][0]
            if change=='clock':d['i']=1
            elif change=='source':x[4][next(iter(x[4]))][0,0,0]=2
            else:x[3]['rates']['60'].pop()
            with self.assertRaises(ValueError):proof(x)
    def test_same_native_tick_prop_source_continuity(self):
        # Two different actual numerical source worlds. Repaint one source
        # art at rate60, update its own measured metadata and regenerate only
        # the in-memory composite/hash. Old per-frame technical comparisons
        # agreed locally despite duplicate source pose/camera changing RGB.
        for name,shape in SHAPES:
            for n,should_hold in ((0,True),(1,False)):
                q,l,req,d,src,final=x=sample(name,shape)
                frame=l['rates']['60'][n];layer=next(z for z in frame['layers'] if z['kind']=='prop');rid=layer['raster']['id']
                arr=src[rid].copy();arr[arr[:,:,3]==255,:3]=[210,20,140];src[rid]=arr;layer['measurement']=L.measurement(arr)
                a,_=RP.composite([src[z['raster']['id']] for z in frame['layers']]);got=d['rates']['60'][n];h=P.W.sha(a.tobytes());got.update(image_sha256=h,decoded_bgr_sha256=h);final[got['path']]=(h,a)
                if should_hold:
                    with self.assertRaisesRegex(ValueError,'same native tick prop source'):proof(x)
                else:
                    self.assertEqual(len(proof(x)),11) # different native tick, no assumed light calibration
    def test_same_native_tick_actor_source_continuity(self):
        for name,shape in SHAPES:
            q,l,req,d,src,final=x=sample(name,shape)
            frame=l['rates']['60'][0];layer=next(z for z in frame['layers'] if z['kind']=='part')
            old=layer['raster']['id'];rid=old+'-different-rate';arr=src[old].copy();arr[2,2]=[200,90,50,255]
            src[rid]=arr;layer['raster']=dict(layer['raster'],id=rid);layer['measurement']=L.measurement(arr)
            a,_=RP.composite([src[z['raster']['id']] for z in frame['layers']]);got=d['rates']['60'][0];h=P.W.sha(a.tobytes());got.update(image_sha256=h,decoded_bgr_sha256=h);final[got['path']]=(h,a)
            with self.assertRaisesRegex(ValueError,'same native tick actor source'):proof(x)
    def test_no_live_candidate(self):
        with patch.object(P.CW,'selected_tree') as c:
            for mode in (P.SCENE,P.CANDIDATE,P.PROOF):
                with self.assertRaises(ValueError):P.stage(None,None,None,[],[],None,{},mode=mode,approved_media=False)
            c.assert_not_called()
    def test_runtime_refusals(self):
        from render import ordinary_prop_runtime as RT
        self.assertFalse(RT.ENROLLED)
        with self.assertRaisesRegex(ValueError,'fixed prop supervisor'):RT.run_candidate(object(),None,None)
        with self.assertRaisesRegex(ValueError,'fixed prop supervisor'):RT.export_job(object(),None,None)
        with self.assertRaisesRegex(ValueError,'explicit current prop'):RT.PropSupervisor(None)
        with self.assertRaisesRegex(ValueError,'explicit prop candidate'):RT.stage(None,None,None,[],[],None,{},approved_media=False)
        with self.assertRaisesRegex(ValueError,'explicit signed prop backend'):RT.backend_stage(None,None,None,[],[],None,{},approved_media=False)
        with self.assertRaises(ValueError):RT.shape(dict(format=RT.RULES),{})
    def test_detached_runtime_refused(self):
        from render import ordinary_prop_runtime as RT
        from types import SimpleNamespace
        a={'kind':P.CANDIDATE,'draft':False,'sha256':'a'*64};rec={'x':(Path('/tmp/no-source'),a)}
        with patch.object(RT.MA,'active'),patch.object(RT.HA,'require_read_scope'),patch.object(RT.RPV,'jd',return_value={'format':P.RULES}),patch.object(RT,'authorize') as launch:
            with self.assertRaisesRegex(ValueError,'execution not observed'):RT.read_current(SimpleNamespace(project={}),SimpleNamespace(path='/tmp/no-manifest'),rec,'x')
            launch.assert_not_called()
        from render import native_render_acquisition as NRA
        self.assertFalse(NRA.ENROLLED)
        with self.assertRaises(ValueError):NRA.acquire({}, {}, None,media_mode='unknown')
    def test_blind_visible_and_contact_boundary(self):
        from render import ordinary_prop_readback as V,native_render_acquisition as NRA
        q,l,req,d,src,final=x=sample(*SHAPES[0]);row=proof(x)[0];u=req['frames'][0]['props'][0];px=final[d['rates']['24'][0]['path']][1]
        # Ascertain exact numerical anonymous region, not an actual observer receipt.
        runs=row['expected_visible_runs'];i=runs[0][0];y,z=divmod(i,q['size'][0])
        r=dict(id='anonymous',part='prop:'+u['scope']['prop'],side='C',material=u['scope']['owner']['material'],runs=runs,landmarks={},samples=[dict(pixel=[z,y],rgb=[int(v) for v in px[y,z,::-1]])])
        ans=dict(format=NRA.ANSWER,canvas=q['size'],regions=[r],unknown=[],relations=[])
        self.assertEqual(V.associate([row],[u],ans,q['size'],px)[0]['visible_iou'],1.)
        b=copy.deepcopy(ans);b['regions'][0]['part']='prop:other'
        with self.assertRaisesRegex(ValueError,'identity/material'):V.associate([row],[u],b,q['size'],px)
        b=copy.deepcopy(ans);b['regions'][0]['samples'][0]['rgb']=[0,0,0]
        with self.assertRaisesRegex(ValueError,'claimed color'):V.associate([row],[u],b,q['size'],px)
        b=copy.deepcopy(row);b['visible_pixels']=0;b['expected_visible_runs']=[]
        with self.assertRaisesRegex(ValueError,'visible where technical scope expects hidden'):V.associate([b],[u],ans,q['size'],px)
        empty=dict(ans,regions=[]);m=V.associate([b],[u],empty,q['size'],px)[0];self.assertEqual(m['visibility'],'NO_VISIBLE_ASSOCIATION_AMODAL_REQUIRED')
if __name__=='__main__':unittest.main()
