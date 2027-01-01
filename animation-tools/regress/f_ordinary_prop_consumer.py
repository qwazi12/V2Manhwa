"""Numerical geometry/arrays and metadata only; no PNG/codec/media."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'render')]
from render import ordinary_prop_raster as RAS,ordinary_prop_ledger as LED,prop_raster_requests as PR
from f_prop_render_work import fixture as origin,SHAPES,H
from f_prop_layer_scope import pin
import numpy as np
from unittest.mock import patch

def fixture(name,shape,aux=False):
    S,M,C,X,P,T,L,A,parents,_=origin(name,shape)
    # Two independent stationary finite objects. Actor stays behind.
    # This numerical fixture has no actual source art/approval.
    obj=M['objects'][0];obj['static']=True;obj['transforms']=[dict(p=[.037,.011,3.],q=[1,0,0,0])]
    M['contacts']=[];C['parents']['motion_sha256']=RAS.PW.MC.digest(M);T['inputs']['motion_sha256']=RAS.W.sha(RAS.W.canon(M))
    for t in T['props'][0]['samples']:t['state']=dict(mode='rest',owner=None,attachment=None,source='fixture')
    P['layers']=[dict(id='background',kind='background'),dict(id='wallface',kind='set'),dict(id='actor.head',kind='part',actor='actor',side='C',part='head')]
    if aux:P['layers'].append(dict(id='effects',kind='effects'))
    P['expected']={r:[dict(n=e['n'],i=e['i'],shot=e['shot'],parts=[dict(id='actor.head',actor='actor',side='C',name='head',layer='actor.head',state='visible',drawn_i=e['i']//10*10,depth=[6.,6.2],order=0)]) for e in x['frames']] for r,x in X['rates'].items()}
    clock=RAS.PW.MotionClock.from_motion(M);art_rows=[];arrays={}
    for art in A:
        row=art['row'];u=row['use'];rate=u['rate'];shot=u['shot'];i=u['i'];lay=RAS.BG.Layout(M,L,P,C,clock,RAS.BG.export_rate(int(rate)),*P['size'])
        g={k:v for k,v in lay.geometry('room',i).items() if v['role']=='prop'}
        from world import environment_art_jobs as EJ
        guide=art['guide'];guide['surfaces']=[EJ.surface_row(lay,k,v) for k,v in sorted(g.items())];guide['prop']=EJ.prop_data(S,T,name,i,g)
        row['prop']=guide['prop'];mask,ids=RAS.expected_geometry(lay,dict(shot=shot,i=i),name,list(g));row['surface_ids']=ids
        arr=np.zeros((P['size'][1],P['size'][0],4),np.uint8);arr[mask]=[40,65,90,255];arrays[art['asset']['id']]=arr
        art_rows.append(art)
    refs={k:pin(v) for k,v in [('motion','motion'),('camera','camera'),('picture','picture-plan'),('xsheet','xsheet'),('layout','background-layout'),('request','renderrequest')]}
    refs['art']=[a['asset'] for a in art_rows]
    q=dict(id='request',size=P['size'],layers=[z['id'] for z in P['layers']],rates={r:{'frames':[dict(n=e['n'],i=e['i'],shot=e['shot']) for e in x['frames']]} for r,x in X['rates'].items()},inputs={k:{('fingerprint' if z=='fp' else z):v for z,v in refs[r].items()} for k,r in [('movement','motion'),('camera','camera'),('layerplan','picture'),('xsheet','xsheet')]})
    F=dict(movement=M,camera=C,xsheet=X,layerplan=P,layout=L)
    work=RAS.PW.plan(S,M,C,X,P,T,L,art_rows,parents,refs);wp=pin(RAS.PW.KIND);sp=pin(PR.PLS.KIND)
    d=PR.plan(work,PR.PLS.plan(work,q,F,wp,refs['request']),q,F,dict(work=wp,layer_scope=sp,request=refs['request']),'bloodshot');rp=pin(PR.KIND)
    # Base typed raster numeric measurements. No image files or real approval.
    base=dict(format=LED.BS.FORMAT,request=q['id'],inputs=q['inputs'],mode='FULL_CANVAS_PREMATTED',rates={})
    base_rows={};props=[];actual={}
    for rate,Q in q['rates'].items():
        base['rates'][rate]=[]
        for e in Q['frames']:
            layer=[]
            for l in P['layers']:
                id='base-'+l['id'];ref=dict(id=id,sha256=H);ar=pin('bloodshot-raster',id)
                arr=np.zeros((P['size'][1],P['size'][0],4),np.uint8)
                if l['kind']=='background':arr[:,:,3]=255
                elif l['kind'] in ('set','part'):arr[1:4,1:4]=[50,50,50,255]
                d0=LED.measurement(arr);base_rows[id]=dict(artifact=ar,measurement=d0);actual[id]=d0
                layer.append(dict(id=l['id'],raster=ref,**({'drawn_i':e['i']//10*10} if l['kind']=='part' else {})))
            base['rates'][rate].append(dict(e,show=X['rates'][rate]['frames'][e['n']]['show'],layers=layer))
    for f in d['frames']:
        for u in f['props']:
            o=u['ordinary']['declaration'];s=u['scope'];art=s['source'];arr=arrays[art['id']]
            lay=RAS.BG.Layout(M,L,P,C,clock,RAS.BG.export_rate(int(s['clock']['rate'])),*P['size'])
            mask,ids=RAS.expected_geometry(lay,s['clock'],name,s['faces']);measure=RAS.measure_pixels(arr,mask,ids,ids,P['size'])
            props.append(dict(artifact=pin(RAS.KIND,o['id']),source=art,source_sha256=art['sha256'],scope_sha256=u['scope_sha256'],request_set=rp,output=o,measurements=measure))
            actual[o['id']]=LED.measurement(arr)
    return q,F,d,refs['request'],rp,base,base_rows,props,actual,arrays
class Tests(unittest.TestCase):
    def test_two_sources_and_exact_alpha(self):
        for name,shape in SHAPES:
            *f,arrays=fixture(name,shape);self.assertTrue(all(np.any(a[:,:,3]) for a in arrays.values()))
            self.assertEqual(len(f[7]),11)
    def test_complete_order_and_native_commands(self):
        for name,shape in SHAPES:
            *f,actual,_=fixture(name,shape);d=LED.combine(*f)
            self.assertFalse(d['production_release']);self.assertEqual(len(d['rates']['60']),5)
            for rows in d['rates'].values():
                for r in rows:self.assertEqual(r['order'][-1],'prop.'+name)
            out=LED.commands(f[0],f[1],d,f[2],lambda ref:actual[ref['id']])
            self.assertEqual(len(out['60'][1]),5)
            self.assertTrue(any(v.startswith('prop-') for v in out['60'][0]))
            bad=copy.deepcopy(d);bad['rates']['24'][0]['order'].reverse()
            with self.assertRaisesRegex(ValueError,'edited prop'):LED.commands(f[0],f[1],bad,f[2],lambda ref:actual[ref['id']])
    def test_nonempty_aux_and_missing_prop(self):
        *f,actual,_=fixture(*SHAPES[0],aux=True);d=LED.combine(*f)
        self.assertTrue(d['rates'])
        b=copy.deepcopy(f);b[6]['base-effects']['measurement']['all_zero']=False
        with self.assertRaisesRegex(ValueError,'nonempty shadow'):LED.combine(*b)
        b=copy.deepcopy(f);b[7].pop()
        with self.assertRaisesRegex(ValueError,'missing exact ordinary'):LED.combine(*b)
    def test_wrong_alpha_or_stale_source(self):
        *f,actual,arrays=fixture(*SHAPES[1]);arr=next(iter(arrays.values()));mask=arr[:,:,3]>0
        b=arr.copy();b[~mask,0]=1
        with self.assertRaisesRegex(ValueError,'alpha/color'):RAS.measure_pixels(b,mask,['face'],['face'],[arr.shape[1],arr.shape[0]])
        x=copy.deepcopy(f);x[7][0]['scope_sha256']='b'*64
        with self.assertRaisesRegex(ValueError,'foreign prop copy'):LED.combine(*x)
        d=LED.combine(*f);b=copy.deepcopy(actual);b[f[7][0]['artifact']['id']]['decoded_bgra_sha256']='c'*64
        with self.assertRaisesRegex(ValueError,'actual renderer source'):LED.commands(f[0],f[1],d,f[2],lambda ref:b[ref['id']])
    def test_no_media_scope(self):
        for M in (RAS,LED):
            with patch.object(M.CW,'selected_tree') as c:
                with self.assertRaises(ValueError):M.stage(None,None,None,[],[],None,{},approved_media=False)
                c.assert_not_called()
        with patch.object(LED.CW,'selected_tree') as c:
            with self.assertRaises(ValueError):LED.prepare_scene(None,None,None,[],[],{},approved_media=False)
            c.assert_not_called()
if __name__=='__main__':unittest.main()
