"""Data-only prop scope/consumer checks, no media or live approval."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'render')]
from render import prop_layer_scope as P
from f_prop_render_work import fixture,SHAPES,H
from character import skeleton as SK
from unittest.mock import patch

def pin(k,i=None):return dict(id=i or k,kind=k,version=1,fp=H,sha256=H)
def setup(name,shape):
    S,M,C,X,L,T,G,A,parents,_=fixture(name,shape);who='actor'
    for i,t in enumerate(M['samples']):
        r=t['actors'][who];r['root']=dict(q=[1,0,0,0]);r['local']={j:[1,0,0,0] for j in SK.PARENT};r['joints']['Rwrist']=[i*.006,0,3]
    M['contacts']=[dict(id='grip',mode='grip',a=dict(actor=who,part='Rhand',patch='Rpalm'),b=dict(object=name,surface=name+'_top'),i=dict(acquire=0,approach=None,hold=[0,20],release=None))]
    C['parents']['motion_sha256']=P.PW.MC.digest(M);T['inputs']['motion_sha256']=P.W.sha(P.W.canon(M))
    for row in T['props'][0]['samples']:
        row['state']['attachment']=dict(actor=who,joint='Rhand',offset_world_m=[0,0,0])
    for art in A:
        for x in (art['row']['prop'],art['guide']['prop']):
            x['attachment']=T['props'][0]['samples'][0]['state']['attachment']
    L['layers']=[dict(id='background',kind='background'),dict(id='wallface',kind='set'),dict(id='actor.head',kind='part')]
    L['expected']={r:[dict(n=e['n'],i=e['i'],shot=e['shot'],parts=[dict(id='actor.head',drawn_i=e['i']//10*10)]) for e in x['frames']] for r,x in X['rates'].items()}
    refs={k:pin(v) for k,v in [('motion','motion'),('camera','camera'),('picture','picture-plan'),('xsheet','xsheet'),('layout','background-layout'),('request','renderrequest')]}
    refs['art']=[x['asset'] for x in A]
    q=dict(rates={r:{'frames':[dict(n=e['n'],i=e['i'],shot=e['shot']) for e in x['frames']]} for r,x in X['rates'].items()},inputs={k:{('fingerprint' if z=='fp' else z):v for z,v in refs[r].items()} for k,r in [('movement','motion'),('camera','camera'),('layerplan','picture'),('xsheet','xsheet')]})
    F={'movement':M,'camera':C,'xsheet':X,'layerplan':L,'layout':G}
    work=P.PW.plan(S,M,C,X,L,T,G,A,parents,refs);return work,q,F,pin(P.PW.KIND),refs['request'],A
def reseal(row):row['job']=P.PC.digest({k:v for k,v in row.items() if k!='job'})
class Tests(unittest.TestCase):
    def test_two_native_props(self):
        for name,shape in SHAPES:
            *f,art=setup(name,shape);d=P.plan(*f);self.assertEqual(len(d['frames']),11)
            exact=P.frame(d,'24',0,'shot',0);self.assertEqual(len(exact['units']),1)
            recipe=P.ordinary_recipe(exact,['background','wallface','actor.head'],'prop.'+name)
            self.assertEqual(recipe['source'],exact['units'][0]['source']['asset']);self.assertFalse(recipe['actual_raster_role_available'])
            u=exact['units'][0];sid=u['optical']['observed_source_faces'][0]
            package=[dict(asset=u['source']['asset'],rate='24',shot='shot',i=0,surface_ids=[sid])]
            self.assertFalse(P.optical(exact,package,{sid},{sid:u['source']['asset']}))
    def test_swap_or_stale_prop_sources(self):
        *f,art=setup(*SHAPES[0]);d=P.plan(*f);frame=P.frame(d,'24',0,'shot',0);u=frame['units'][0];sid=u['optical']['observed_source_faces'][0];ref=u['source']['asset']
        pkg=[dict(asset=ref,rate='24',shot='shot',i=0,surface_ids=[sid])]
        with self.assertRaisesRegex(ValueError,'different prop'):P.optical(frame,pkg,{sid},{sid:dict(ref,id='same-hash-foreign')})
        with self.assertRaisesRegex(ValueError,'wrong optical same-view'):P.optical(frame,[dict(pkg[0],shot='other')],{sid},{sid:ref})
        for change,why in [(lambda x:x['transform']['transform']['p'].__setitem__(0,7),'transform'),(lambda x:x['owner_state']['attachment'].update(actor='other'),'attachment actor'),(lambda x:x['order'][0].update(drawn_i=99) if x['order'][0]['kind']=='actor-part' else next(z for z in x['order'] if z['kind']=='actor-part').update(drawn_i=99),'held-pose')]:
            k=copy.deepcopy(f);r=copy.deepcopy(k[0]['rows'][0]);k[0]['rows'][0]=r;change(r);reseal(r)
            with self.assertRaisesRegex(ValueError,why):P.plan(*k)
        k=copy.deepcopy(f);k[0]['rows'].pop(0)
        with self.assertRaisesRegex(ValueError,'prop layer roster'):P.plan(*k)
    def test_held_grip_and_independent_region_scope(self):
        *f,art=setup(*SHAPES[1]);d=P.plan(*f);r=P.frame(d,'60',1,'shot',4)
        self.assertTrue(any('held drawing conflicts' in v for v in r['holds']))
        with self.assertRaisesRegex(ValueError,'ambiguous prop'):P.ordinary_recipe(r,['background','wallface','actor.head'],'prop.prism')
        u=r['units'][0];sid=next(x for x in u['faces'] if x not in u['optical']['observed_source_faces'])
        with self.assertRaisesRegex(ValueError,'face alpha missing'):
            P.optical(r,[dict(asset=u['source']['asset'],rate='60',shot='shot',i=4,surface_ids=[sid])],{sid},{sid:u['source']['asset']})
        with patch.object(P.CW,'selected_tree') as c:
            with self.assertRaises(ValueError):P.stage(None,None,None,[],[],None,{},approved_media=False)
            c.assert_not_called()
if __name__=='__main__':unittest.main()
