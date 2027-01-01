"""Actual registered finite layout metadata and tiny numeric color arrays.
No source imagery, renderer, media files, signatures or approval.
"""
import copy,json,tempfile,unittest
from pathlib import Path
import numpy as np
from studio.manifest import Manifest
from studio import manager as MG
from render import environment_recipe as ER,environment_raster as E
from finish import background_observation as V
from world import background_plan as B,background_gate as BG
from regress.e3_backgrounds import Fixtures,surface,transform

class Tests(unittest.TestCase):
    def native(self,root,k,moved,weather_change=False):
        # Only existing constructor's geometry, not Fixtures.build (which
        # creates PNG assets). Distinct authored world/material layouts.
        f=Fixtures(root,None);name='courtyard' if not k else 'greenhouse';prop='crate' if not k else 'planter';panel='shutter' if not k else 'glazing'
        ren={'wall':name+'-back','post':panel,'cart':prop}
        for o in f.m['objects']:
            old=o['id'];o['id']=ren[old]
            if old=='cart':o['transforms']=[transform((min(i,20)*.025,0,0)) for i in range(41)]
            elif old=='post':
                o['static']=False;o['transforms']=[transform(((.6 if not k else -.8)+(min(i,20)*(.025 if not k else -.03) if moved else 0),0,0)) for i in range(41)]
        f.m['surfaces']=[surface(name+'-back-face',ren['wall'],(0,0),0,8,8),
          surface(panel+'-face',panel,(0,0),2.0 if not k else 1.6,.25,.9 if not k else .65),
          surface(prop+'-face',prop,(0,0),3.0 if not k else 2.8,.18 if not k else .27,.2 if not k else .26)]
        f.m['surfaces'][1]['material']='wood' if not k else 'glass'
        f.m['surfaces'][2]['material']='clay' if not k else 'terracotta'
        f.l.update(scene=name,objects=[dict(id=ren[o],role=r,location=name) for o,r in [('wall','set-static'),('post','set-dynamic'),('cart','prop')]],
          surface_materials={s['id']:s['material'] for s in f.m['surfaces']},anchors=[],shots=[dict(id=s,location=name) for s in ('first','second')])
        f.l['locations'][0].update(id=name,palette={s['material']:[80,100,120] for s in f.m['surfaces']})
        if weather_change:
            for state in f.l['locations'][0]['states'][20:]:state.update(id='overcast',lighting='diffuse')
        m=Manifest(root/'manifest.json',project=name)
        def put(i,kind,d,parents=()):
            p=root/(i+'.json');p.write_text(json.dumps(d));m.register(i,kind,p.name,parents=parents);MG.fresh_ref(m,i)
        put('motion','motion',f.m);put('camera','camera',f.c,['motion']);put('picture','picture-plan',f.p,['motion','camera'])
        f.l['parents']={k:BG.pin(m.d['artifacts'][i]) for k,i in [('motion','motion'),('camera','camera'),('plan','picture')]}
        put('layout','background-layout',f.l,['motion','camera','picture'])
        mm,cam,pic,layout=[json.loads(m.file(i).read_text()) for i in ('motion','camera','picture','layout')]
        L=B.Layout(mm,layout,pic,cam,B.MotionClock.from_motion(mm),B.export_rate(24),*pic['size'])
        return L,prop+'-face'
    def source(self,L,shot,i,sid):
        f=ER.frame_record(L,shot,i);g=V.rays(L,shot,i);mask=(g['front']==g['ids'].index(sid))&~g['tie'];self.assertTrue(mask.any())
        # Original numerical buffer only, no image file.
        rgba=np.zeros((L.h,L.w,4),np.uint8);rgba[mask]=[40,60,80,255]
        return f,rgba,mask,E.observe(L,f,sid,rgba,mask)
    def test_two_registered_native_layouts_changed_dynamic_set_holds_prop_texels(self):
        for k in (0,1):
            for changed in (False,True):
                with self.subTest(scene=k,changed=changed),tempfile.TemporaryDirectory() as t:
                    L,sid=self.native(Path(t),k,changed);s,rgba,mask,pin=self.source(L,'first',0,sid);target=ER.frame_record(L,'second',20)
                    self.assertEqual(s['state']['id'],target['state']['id']);self.assertEqual(s['palette'],target['palette'])
                    self.assertEqual(B.same_dynamic_set(L.geometry(s['location'],0),L.geometry(target['location'],20)),not changed)
                    out=E.project_face(L,target,s,sid,rgba,mask,pin)
                    if changed:
                        self.assertFalse((out>=0).any(),'stale prop pixels survived changed nearby dynamic set')
                        d=dict(source_frame=s,surface=sid,rgba=rgba,mask=mask,receipt=pin)
                        result=E.frame(L,target,{}, {}, {}, {}, [d])
                        self.assertTrue(result['unknown_foreground'].any())
                        self.assertIn('current independent prop illumination',result['prop_source_holds'][0]['reason'])
                        current,rgba2,mask2,pin2=self.source(L,'second',20,sid)
                        fresh=E.project_face(L,target,current,sid,rgba2,mask2,pin2)
                        self.assertEqual(int((fresh>=0).sum()),int(mask2.sum()))
                    else:self.assertTrue((out>=0).any(),'same-set camera/prop motion should still have source support')
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                L,sid=self.native(Path(t),k,False,weather_change=True);s,rgba,mask,pin=self.source(L,'first',0,sid);target=ER.frame_record(L,'second',20)
                self.assertFalse((E.project_face(L,target,s,sid,rgba,mask,pin)>=0).any())
                wrong=copy.deepcopy(target);wrong['state']['lighting']='forged'
                with self.assertRaises(ValueError):E.project_face(L,wrong,s,sid,rgba,mask,pin)
if __name__=='__main__':unittest.main(verbosity=2)
