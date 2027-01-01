"""Two original numeric environment layouts with crossing actor/prop; no media."""
import sys,unittest,copy
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import native_occlusion as O
from regress.environment_visual import example
from finish import background_observation as V
from world import background_plan as B

def actor(shape,mask,near,far,alpha=255,color=(200,20,30),unknown=None):
    a=np.zeros((*shape,4),np.uint8);a[mask]=[*color,alpha]
    k=np.ones(shape,bool)
    if unknown is not None:k[unknown]=False;a[unknown]=0
    lo=np.full(shape,np.nan);hi=lo.copy();lo[mask]=near;hi[mask]=far
    return dict(rgba=a,support=mask,alpha_known=k,near=lo,far=hi)

def bind(layer,scope,unit='actor:left:torso'):
    source=dict(id='source-'+unit,kind='production-cel',version=1,fp='1'*64,sha256='2'*64)
    return {unit:dict(source=source,support_sha256=V.digest(layer['support']))},{unit:dict(layer=layer,receipt=O.actor_pin(unit,source,scope,layer))}

def scene(size=(16,12),depth=(2.,2.1),alpha=255,no_prop=False):
    L,g,ls,out=example(size,no_face=no_prop)
    m=(g['front']==g['ids'].index('crate'))
    a=actor(m.shape,m,*depth,alpha=alpha)
    req,obs=bind(a,out['target'])
    return L,g,ls,out,m,a,req,obs

def run(x):
    L,g,ls,out,m,a,req,obs=x
    return O.frame(L,'b',1,out,out['target'],req,obs)

class Test(unittest.TestCase):
    def test_crossing_two_scenes(self):
        for size in [(16,12),(24,16)]:
            near=scene(size,(2.,2.1));far=scene(size,(4.,4.1));n=run(near);f=run(far);mask=near[4]
            self.assertTrue(n['visible']['actor:left:torso'][mask].all())
            self.assertTrue(n['hidden']['crate'][mask].all())
            self.assertTrue(f['visible']['crate'][mask].all())
            self.assertTrue(f['hidden']['actor:left:torso'][mask].all())
            np.testing.assert_array_equal(n['rgba'][mask],near[5]['rgba'][mask])
            np.testing.assert_array_equal(f['rgba'][mask],far[2]['crate']['rgba'][mask])
            self.assertFalse(n['production_eligible'])
    def test_other_scene_stationary_column(self):
        from regress.background_projection_preflight import Layout,plane,camera
        from finish import background_projection_preflight as BP,background_raster as BR
        from render import environment_raster as ER
        L=Layout(w=22,h=14)
        L.old={'wall':plane('wall',8,0,10),'column':plane('column',4,.4,.55,'prop')}
        L.cur=copy.deepcopy(L.old);L.cams['b'][1]=camera(22,14,.25)
        def ff(shot,i):
            return dict(frame=i,i=i,shot=shot,location='loc',state={'id':'clear'},camera_matrix=L.cams[shot][i][0].tolist(),
                surface_materials={'wall':'brick','column':'iron'},palette={'brick':[60,20,20],'iron':[40,50,60]},
                object_ledger={'wall':{'p':[0,0,8]},'column':{'p':[.4,0,4]}},no_surface_objects=[])
        s,t=ff('a',0),ff('b',1);old=V.rays(L,'a',0)
        m=(old['front']==old['ids'].index('column'));raw=np.zeros((14,22,4),np.uint8);raw[m]=[40,50,60,255]
        face=dict(source_frame=s,surface='column',rgba=raw,mask=m,receipt=ER.observe(L,s,'column',raw,m))
        b=np.full((14,22,3),[60,20,20],np.uint8);plates={'wall-art':dict(location='loc',state='clear',surfaces=['wall'])}
        obs={'wall-art':(old,old['labels'],True)};sources={'wall-art':b};digests={'wall-art':V.digest(b)}
        out=ER.frame(L,t,plates,obs,sources,digests,[face]);mp=BP.registration(L,t,plates,obs)
        out['background_rgba']=BR.compose_pixels(mp,BP.summary(L,t,plates,obs),sources,digests)['rgba']
        out['background_labels']=mp['geometry']['labels'];out['background_depth']=mp['geometry']['depth']
        m=out['front_labels']==out['surface_ids'].index('column')
        for z,front in [(2.,True),(6.,False)]:
            a=actor(m.shape,m,z,z+.1);required,observed=bind(a,out['target'])
            r=O.frame(L,'b',1,out,out['target'],required,observed)
            self.assertTrue(r['visible']['actor:left:torso' if front else 'column'][m].all())
            self.assertTrue(r['hidden']['column' if front else 'actor:left:torso'][m].all())
    def test_contact_interval_ambiguity(self):
        x=scene(depth=(2.9,3.1));r=run(x)
        self.assertTrue(r['ambiguous_or_unknown'][x[4]].all())
        self.assertFalse(r['rgba'][x[4]].any())
    def test_unknown_actor_depth(self):
        x=scene(depth=(np.nan,np.nan));r=run(x)
        self.assertTrue(r['underlying_unknown']['actor:left:torso'][x[4]].all())
        self.assertTrue(r['ambiguous_or_unknown'][x[4]].all())
    def test_unknown_prop_behind_actor(self):
        x=scene(no_prop=True);r=run(x);m=x[4]
        self.assertTrue(r['display_known'][m].all())
        self.assertTrue(r['underlying_unknown']['crate'][m].all())
        self.assertTrue(r['hidden']['crate'][m].all())
        self.assertTrue(r['underlying_environment_unknown'][m].all())
    def test_unknown_prop_in_front(self):
        x=scene(depth=(4.,4.1),no_prop=True);r=run(x)
        self.assertTrue(r['ambiguous_or_unknown'][x[4]].all())
    def test_partial_alpha(self):
        x=scene(alpha=128);r=run(x);m=x[4]
        expected=O.L.over(x[2]['crate']['rgba'][:,:,:3],x[5]['rgba'])
        np.testing.assert_array_equal(r['rgba'][m,:3],expected[m])
        self.assertTrue(r['visible']['crate'][m].all())
        self.assertTrue(r['visible']['actor:left:torso'][m].all())
    def test_scope_change(self):
        x=scene();x[-1]['actor:left:torso']['receipt']['scope_sha256']='x'
        with self.assertRaisesRegex(ValueError,'stale/camera'):run(x)
    def test_actor_omitted(self):
        x=scene();x[-1].clear()
        with self.assertRaisesRegex(ValueError,'missing or foreign'):run(x)
    def test_independent_support(self):
        x=scene();x[-2]['actor:left:torso']['support_sha256']='x'
        with self.assertRaisesRegex(ValueError,'independently required'):run(x)
    def test_forged_depth(self):
        x=scene();m=x[4];x[5]['near'][m]=1
        with self.assertRaisesRegex(ValueError,'stale/camera'):run(x)
    def test_actor_behind_finite_wall(self):
        x=scene();L,g,ls,out,m,a,req,obs=x
        mask=(g['bg']==g['ids'].index('back'))&(g['front']==g['ids'].index('back'))&out['background_known']
        a=actor(mask.shape,mask,6.,6.2);req,obs=bind(a,out['target'])
        r=O.frame(L,'b',1,out,out['target'],req,obs)
        self.assertTrue(r['hidden']['actor:left:torso'][mask].all())
        np.testing.assert_array_equal(r['rgba'][mask],ls[O.BACKGROUND]['rgba'][mask])
    def test_distinct_actor_parts(self):
        x=scene();L,g,ls,out,m,a,req,obs=x
        b=actor(m.shape,m,1.,1.1,color=(4,5,6));r2,o2=bind(b,out['target'],'actor:right:arm')
        req.update(r2);obs.update(o2);r=run(x)
        self.assertTrue(r['visible']['actor:right:arm'][m].all())
        self.assertTrue(r['hidden']['actor:left:torso'][m].all())
    def test_alpha_unknown(self):
        x=scene();L,g,ls,out,m,a,req,obs=x
        a=actor(m.shape,m,2.,2.1,unknown=m);req,obs=bind(a,out['target'])
        r=O.frame(L,'b',1,out,out['target'],req,obs)
        self.assertTrue(r['ambiguous_or_unknown'][m].all())
    def test_hidden_overlap_remains_obligation(self):
        m=np.ones((2,2),bool)
        bg=actor(m.shape,m,8.,8.)
        a=actor(m.shape,m,4.,5.);b=actor(m.shape,m,4.5,5.5);top=actor(m.shape,m,2.,2.1)
        r=O.compose({O.BACKGROUND:bg,'a':a,'b':b,'top':top})
        self.assertTrue(r['display_known'].all());self.assertTrue(r['hidden']['a'].all())
        self.assertTrue(r['underlying_depth_overlap']['a'].all())
    def test_native_recipe_use_roster(self):
        from regress.native_raster_worker import controls
        from render import native_raster_worker as W
        from regress.native_raster_plan import pin
        q,F,rows,_=controls(True);specs=[s for s,a in rows];qref=pin('req','renderrequest')
        exp={k[2]:v for k,v in W.native(q,F).items() if k[0]=='24' and v['entry']['i']==0 and v['layer']['kind']=='part'}
        supports={k:np.full((q['size'][1],q['size'][0]),bool(v['part'] and v['part']['state']!='out'),bool) for k,v in exp.items()}
        result=O.native_required(qref,q,F,'24','s',0,specs,supports)
        self.assertEqual(set(result),set(exp))
        with self.assertRaisesRegex(ValueError,'missing'):
            O.native_required(qref,q,F,'24','s',0,[],supports)
    def test_explicit_sky(self):
        shape=(2,2);m=np.ones(shape,bool);bg=actor(shape,m,np.inf,np.inf,color=(9,9,9));a=actor(shape,m,2.,2.1)
        r=O.compose({O.BACKGROUND:bg,'actor':a})
        self.assertTrue(r['display_known'].all());self.assertTrue(r['hidden'][O.BACKGROUND].all())
if __name__=='__main__':unittest.main()
