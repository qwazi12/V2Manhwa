"""Finite original geometry and signed-packet-shape controls; no image/render."""
import sys,unittest,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress')]
from e3_backgrounds import Fixtures
from world import set_landmark_continuity as S,background_plan as B,source_proof as SP
from finish import production_cels as PC
H='a'*64
class Tests(unittest.TestCase):
    def fixture(self,offset=0):
        f=Fixtures('/tmp',None)
        # Distinct visible far-wall anchor away from the post occluder.
        f.l['anchors'][0]['local']=[1.5+offset,0.,0.]
        f.l['anchors'].append(dict(id='cart-centre',surface='cartface',local=[0.,0.,3.]))
        ref=dict(id='independent-source',version=1,sha256=H,fingerprint=H)
        proof={'claims':{}}
        for n,a in enumerate(f.l['anchors']):
            for k in ('id','surface','local'):
                proof['claims'][f'/anchors/{n}/{k}']=dict(scope=[0,40],value_sha256=SP.digest(a[k]),relation='engineering-assumption',evidence=dict(artifact=ref,unit='source-unit'))
        L=B.Layout(f.m,f.l,f.p,f.c,B.MotionClock.from_motion(f.m),24,*f.p['size'])
        return f,L,proof
    def observations(self,rows):
        return [dict(id=x['id'],object=x['object'],surface=x['surface'],status='OBSERVED_MATCH' if x['status']=='VISIBLE' else 'NOT_VISIBLE' if x['status'] not in ('AMBIGUOUS','EDGE_UNMEASURABLE') else 'UNKNOWN',pixel=list(x['pixel']) if x['status']=='VISIBLE' else None,patch_sha256=H if x['status']=='VISIBLE' else None,claims_sha256=SP.digest(x['claims'])) for x in rows]
    def guide(self,f,L,proof,shot,i,objects,role):
        g=L.geometry('square',i);rows=S.expected(L,f.l,proof,shot,i,objects,role=role)
        return dict(canvas=f.p['size'],landmark_checks=rows,surfaces=[dict(id=k,object=v['object']) for k,v in g.items() if v['object'] in objects])
    def test_persistent_far_near_camera_parallax(self):
        for off in (0,.4):
            f,L,p=self.fixture(off)
            a=self.guide(f,L,p,'first',0,['wall','post'],'background');b=self.guide(f,L,p,'second',20,['wall','post'],'background')
            aa={r['id']:r for r in a['landmark_checks']};bb={r['id']:r for r in b['landmark_checks']}
            self.assertEqual(aa.keys(),bb.keys());self.assertEqual([aa[k]['world'] for k in aa],[bb[k]['world'] for k in bb])
            d={k:abs(aa[k]['pixel'][0]-bb[k]['pixel'][0]) for k in aa};self.assertGreater(d['post-centre'],d['wall-centre'])
            self.assertTrue(all(x['status']=='VISIBLE' for x in a['landmark_checks']+b['landmark_checks']))
            for g in (a,b):self.assertEqual(set(S.check(g,self.observations(g['landmark_checks']),{'wallface','postface'})),set(aa))
    def test_source_motion_offscreen_not_removed(self):
        f,L,p=self.fixture();a=self.guide(f,L,p,'first',0,['cart'],'prop');b=self.guide(f,L,p,'second',30,['cart'],'prop')
        self.assertEqual(a['landmark_checks'][0]['id'],b['landmark_checks'][0]['id'])
        self.assertEqual(b['landmark_checks'][0]['local'],a['landmark_checks'][0]['local'])
        self.assertGreater(b['landmark_checks'][0]['world'][0],a['landmark_checks'][0]['world'][0])
        self.assertEqual(b['landmark_checks'][0]['status'],'OUT_OF_FRAME')
        S.check(b,self.observations(b['landmark_checks']),set())
        forged=self.observations(b['landmark_checks']);forged[0].update(status='OBSERVED_MATCH',pixel=[20,20],patch_sha256=H)
        with self.assertRaises(PC.Invalid):S.check(b,forged)
    def test_within_surface_painted_feature_slips(self):
        f,L,p=self.fixture();g=self.guide(f,L,p,'first',0,['wall','post'],'background');obs=self.observations(g['landmark_checks'])
        z=next(x for x in obs if x['id']=='wall-centre');z['pixel'][1]+=6
        with self.assertRaisesRegex(PC.Invalid,'projected world position'):S.check(g,obs)
    def test_wrong_or_missing_source(self):
        f,L,p=self.fixture();g=self.guide(f,L,p,'first',0,['wall','post'],'background');obs=self.observations(g['landmark_checks'])
        for mutation in (dict(surface='postface'),dict(claims_sha256='b'*64),dict(object='foreign')):
            a=copy.deepcopy(obs);a[1].update(mutation)
            with self.assertRaises(PC.Invalid):S.check(g,a)
        with self.assertRaises(PC.Invalid):S.check(g,obs[:-1])
        p['claims']['/anchors/0/local']['value_sha256']='b'*64
        with self.assertRaises(PC.Invalid):self.guide(f,L,p,'first',0,['wall','post'],'background')
    def test_featureless_visible_object_hold(self):
        f,L,p=self.fixture();g=self.guide(f,L,p,'first',0,['wall','post'],'background')
        g['landmark_checks']=[x for x in g['landmark_checks'] if x['object']!='wall']
        with self.assertRaises(PC.Hold):S.check(g,self.observations(g['landmark_checks']),{'wallface','postface'})
    def test_patch_hash_exact_byte_contract(self):
        # Generic 36 byte payload only; no pixel/raster fixture or codec.
        import hashlib
        b=b'abcdefghijklmnopqrstuvwxyz0123456789';h=hashlib.sha256(b).hexdigest()
        S.verify_patch_hash(h,b)
        with self.assertRaises(PC.Invalid):S.verify_patch_hash(h,b[:-1]+b'x')
        with self.assertRaises(PC.Invalid):S.verify_patch_hash(h,b[:-1])
    def test_cross_cut_actual_displacement_summary(self):
        f,L,p=self.fixture();rows=[]
        for shot,i in [('first',0),('second',20)]:
            g=self.guide(f,L,p,shot,i,['wall','post'],'background');obs=self.observations(g['landmark_checks'])
            rows.append((dict(rate='24',shot=shot,i=i),g['landmark_checks'],S.check(g,obs,{'wallface','postface'})))
        q=S.sequence_summary(rows);self.assertEqual(q['rates']['24']['cross_cut_pairs'],2);self.assertEqual(q['rates']['24']['max_displacement_residual_px'],0.)
        bad=copy.deepcopy(rows);bad[1][2]['wall-centre']['pixel'][0]+=5
        with self.assertRaises(PC.Invalid):S.sequence_summary(bad)
        bad=copy.deepcopy(rows);bad[1][1][0]['local']=[1,2,3]
        with self.assertRaises(PC.Invalid):S.sequence_summary(bad)
    def test_unknown_and_ambiguous_anchor_hold(self):
        f,L,p=self.fixture();g=self.guide(f,L,p,'first',0,['wall','post'],'background');a=self.observations(g['landmark_checks'])
        a[0].update(status='UNKNOWN',pixel=None,patch_sha256=None)
        with self.assertRaises(PC.Hold):S.check(g,a)
if __name__=='__main__':unittest.main()
