"""Two original finite world layouts, source split and numerical illumination tests.
No image files/codec/renderer/provider or genuine source approval.
"""
import sys,unittest,copy,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import environment_rank_layers as R,native_occlusion as O,environment_visual as EV
from regress.environment_frame_plan import work
from regress.native_occlusion import actor
from regress.native_raster_plan import pin
from finish import production_cels as PC,background_observation as V
from manifest import Manifest
from gateset import Ctx
from unittest.mock import patch

def fixture(other=False,depth=2.5):
    L,f,p,light,mp,env=work(other)
    g,expect=EV.expected(L,f['shot'],f['i'],env)
    layers=O.env_layers(g,expect)
    mask=(g['bg']==g['ids'].index('postface'))&~g['tie']
    layers['person.torso']=actor(mask.shape,mask,depth,depth+.05)
    baseline=O.compose(layers)
    props=sorted(k for k in expect if k!=EV.BACKGROUND)
    return L,f,p,light,mp,env,g,expect,layers,baseline,props
class Test(unittest.TestCase):
    def test_exact_split_two_layouts(self):
        for other in (False,True):
            for depth in (1.,3.):
                L,f,p,light,mp,env,g,e,layers,baseline,props=fixture(other,depth)
                result,passes,owners=R.rank_recipe(g,e,layers,baseline,['postface'],props)
                self.assertEqual(result['depth_rank_candidate']['rgba_sha256'],V.digest(baseline['rgba']))
                self.assertEqual([x['surface'] for x in result['set_layers']],['postface'])
                self.assertGreater(result['hidden_clean_underpaint_unknown_pixels'],0)
                self.assertFalse(result['production_eligible'])
                self.assertEqual(set(x['surface'] for x in result['prop_layers']),set(props))
    def test_no_duplicate_static_source(self):
        *_,g,e,layers,baseline,props=fixture()
        split,rows,hidden=R.split_environment(g,e,layers,['postface'])
        self.assertFalse(np.any(split[O.BACKGROUND]['support']&hidden))
        self.assertTrue(np.array_equal(split['postface']['support'],hidden))
        restored=split[O.BACKGROUND]['rgba'].copy();restored[hidden]=split['postface']['rgba'][hidden]
        np.testing.assert_array_equal(restored,layers[O.BACKGROUND]['rgba'])
        self.assertFalse(rows[0]['hidden_underpaint_known'])
    def test_prop_cannot_be_static_set(self):
        *_,g,e,layers,baseline,props=fixture()
        with self.assertRaises(PC.Invalid):R.split_environment(g,e,layers,['cartface'])
    def test_foreign_noc_source(self):
        *_,g,e,layers,baseline,props=fixture();layers[O.BACKGROUND]['rgba'][0,0,0]^=1
        with self.assertRaisesRegex(PC.Invalid,'NOC environment input differs'):R.split_environment(g,e,layers,['postface'])
    def test_exact_efp_shadow_replay(self):
        L,f,p,light,mp,env,*_=fixture()
        sh,mat=R.shadow_receipt_state(L,f,env,light,['person'],p)
        self.assertEqual(V.digest(mat),p['shadow']['matte_sha256'])
        p['shadow']['matte_sha256']='x'
        with self.assertRaisesRegex(PC.Invalid,'directional shadow differs'):R.shadow_receipt_state(L,f,env,light,['person'],p)
    def test_unshadowed_responsibility_required(self):
        L,f,p,light,mp,env,g,e,layers,baseline,props=fixture()
        split,rows,h=R.split_environment(g,e,layers,['postface'])
        # Original numerical illustrative matte on observed wall receiver,
        # not a real measured light/shadow. No source responsibility -> no edit.
        m=(g['bg']==g['ids'].index('wallface'))&env['background_known']
        matte=np.zeros((*m.shape,4),np.uint8);matte[m,3]=80
        r,ap,held=R.apply_static_shadow(split,g,mp,matte,{})
        self.assertFalse(ap.any());self.assertTrue(np.array_equal(held,m))
        np.testing.assert_array_equal(r[O.BACKGROUND]['rgba'],split[O.BACKGROUND]['rgba'])
        # Pure authored hypothetical responsibility control, not signed actual
        # gate approval. Only matching source plate and receiver modified.
        r,ap,held=R.apply_static_shadow(split,g,mp,matte,{'wallface':{'base'}})
        self.assertTrue(ap.any());self.assertFalse(held.any())
        self.assertTrue(np.all(r[O.BACKGROUND]['rgba'][ap,:3]<split[O.BACKGROUND]['rgba'][ap,:3]))
        np.testing.assert_array_equal(r[O.BACKGROUND]['rgba'][~ap],split[O.BACKGROUND]['rgba'][~ap])
    def test_shadow_receiver_exact_source(self):
        p=pin('package',R.ER.KIND);l=pin('layout','background-layout');lt=pin('light',R.EFP.LIGHT);a=pin('base','plate')
        rows=[dict(asset=a,surface_ids=['wallface'],rgba_sha256='3'*64,location='square',state={'id':'day'})]
        d=dict(format=R.RECEIVER+'-1',package=p,light=lt,layout=l,location='square',state='day',receivers=[dict(surface='wallface',asset=a,rgba_sha256='3'*64,responsibility='BASE_EXCLUDES_DECLARED_STATIC_CAST_SHADOW')],authority='AUTHOR_DECLARED_UNSHADOWED_RECEIVER_FOR_STATIC_SHADOW_ONLY',owner=None,reviewer=None)
        self.assertEqual(R.receiver_shape(d,p,l,lt,rows),{'wallface':{'base'}})
        d['receivers'][0]['rgba_sha256']='4'*64
        with self.assertRaisesRegex(PC.Invalid,'not exact observed'):R.receiver_shape(d,p,l,lt,rows)
    def test_registered_missing_roles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=Manifest(root/'manifest.json',project='original');p=root/'rank.json';p.write_text('{}');m.register('rank',R.KIND,'rank.json',draft=True,shot='s',frames=[0,0])
            c=Ctx(ROOT,{'name':'original'},p,m=m,id='rank');r=R.gate(c)
            self.assertEqual(r[0]['verdict'],'FAIL')
    def test_metadata_no_media(self):
        with patch.object(R.W,'atomic_stage',side_effect=AssertionError('no bytes')):
            with self.assertRaises(PC.Invalid):R.stage(None,None,None,[],[],None,{},code_only=True)
if __name__=='__main__':unittest.main()
