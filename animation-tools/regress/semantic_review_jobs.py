"""Pure metadata and tiny inert pixel arrays, no media, observer or model."""
import sys,copy,json,unittest,importlib.util,tempfile
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parent)]
import numpy as np
from film import semantic_review_jobs as J
from f6_motion import fixture
import runpy
H=runpy.run_path(str(Path(__file__).with_name('cel_join_qc.py')))
def make(k):
    P,L,S=fixture(k);_,raws,_,_=H['fixture'](0 if k==0 else 2);M,C,Q=map(json.loads,raws)
    n=S['samples_n'];M['samples_n']=n;M['samples']=[dict(M['samples'][0],i=i) for i in range(n)];M['things']={x['id']:{} for x in S['things']}
    sid=S['shots'][0]['id'];old=C['samples']['s'][0];C['samples']={sid:[dict(old,i=i) for i in range(n-1)]}
    shots=dict(format='shots-1',shots=[dict(id=s['id'],i=s['i']) for s in S['shots']]);Q['shots']=shots['shots']
    R=[dict(n=i//10,i=i,shot=sid) for i in range(0,n-1,10)]
    old=Q['expected']['24'][0];Q['expected']={'24':[dict(old,**r) for r in R]}
    data=dict(story=P,shots=shots,motion=M,camera=C)
    def pin(k,x):return dict(id='test:'+k,kind=J.KINDS[k],version=1,fp='a'*64,sha256=J.sha(J.canon(x)))
    pins={k0:pin(k0,x) for k0,x in data.items()}
    Q['motion']={'sha256':pins['motion']['sha256']};Q['camera']={'sha256':pins['camera']['sha256']};data['picture']=Q;pins['picture']=pin('picture',Q)
    def ref(k):p=pins[k];return dict(id=p['id'],kind=p['kind'],version=p['version'],fingerprint=p['fp'],sha256=p['sha256'])
    req=dict(format='render-1',size=Q['size'],inputs=dict(movement=ref('motion'),camera=ref('camera'),layerplan=ref('picture')),rates={'24':dict(fps=[24,1],frames_n=len(R),frames=R)})
    data['request']=req;pins['request']=pin('request',req)
    W,h=Q['size'];pixels=np.zeros((h,W,3),np.uint8);picture=b'inert metadata not an image'
    clock=J.MotionClock.from_motion(M)
    A=dict(format='bloodshot-render-candidate-1',size=Q['size'],request=dict(request_id=pins['request']['id'],request_sha256=pins['request']['sha256'],request_fp=pins['request']['fp']),rates={'24':[dict(r,time=[clock.time(r['i']).numerator,clock.time(r['i']).denominator],width=W,height=h,decoded_bgr_sha256=J.sha(pixels.tobytes()),image_sha256=J.sha(picture)) for r in R]})
    data['candidate']=A;pins['candidate']=pin('candidate',A);film=dict(id='fixture-film',kind='film',version=1,fp='b'*64,sha256='c'*64)
    return data,pins,film,picture,pixels
def raw(d):return {k:J.canon(v) for k,v in d.items()}
def comp(x):D,p,f,_,_=x;return J.compile(raw(D),p,f,24,batch_frames=12)
def repin(x,k):D,p,*_=x;p[k]['sha256']=J.sha(J.canon(D[k]))
class Tests(unittest.TestCase):
    def test_two_unrelated_source_scopes_and_exact_jobs(self):
        for k in (0,1):
            x=make(k);D,p,f,_,_=x;r=comp(x)
            self.assertEqual(r['coverage']['frames'],72);self.assertEqual(len(r['jobs']),6)
            self.assertEqual([v['n'] for j in r['jobs'] for v in j['frame_records']],list(range(72)))
            self.assertGreater(r['coverage']['part_questions'],0)
            self.assertTrue(r['whole_shot_review']);self.assertFalse(r['provider_dispatch']);self.assertEqual(r['authority'],'EXPECTED_CANDIDATE_ONLY')
            self.assertEqual(J.verify(raw(D),p,f,24,r),'EXPECTED_CANDIDATE_ONLY')
            j,row,q=J.frame_questions(raw(D),p,f,24,r,0);self.assertEqual(q['scope_sha256'],row['scope_sha256']);self.assertTrue(q['owed'])
            if k:self.assertIn('finger-count',row['questions'])
    def test_blind_packet_exact_pixels(self):
        x=make(0);d,p,f,picture,pixels=x;r=comp(x);row=r['jobs'][0]['frame_records'][0]
        pkt=J.pixel_packet(row,r['canvas'],picture,pixels);self.assertEqual(set(pkt),{'width','height','channels','pixels'})
        pixels[0,0,0]=1
        with self.assertRaises(J.Refused):J.pixel_packet(row,r['canvas'],picture,pixels)
    def test_missing_or_duplicate_candidate_frame(self):
        for mode in ('missing','duplicate','time'):
            x=make(0);a=x[0]['candidate']['rates']['24']
            if mode=='missing':a.pop()
            elif mode=='duplicate':a[1]=copy.deepcopy(a[0])
            else:a[0]['time']=[1,24]
            repin(x,'candidate')
            with self.subTest(mode=mode),self.assertRaises(ValueError):comp(x)
    def test_stale_or_foreign_binding(self):
        x=make(0);x[0]['camera']['samples'][next(iter(x[0]['camera']['samples']))][0]['matrix'][0][0]+=1
        with self.assertRaises(J.Refused):comp(x)
        repin(x,'camera')
        with self.assertRaises(J.Refused):comp(x)
    def test_fake_capability_and_unsupported_basis_never_enable(self):
        from unittest.mock import patch
        fake={'fake':{'semantic_capabilities':{'finger-count':'model'},'version':'1','code':'a'*64},'test':{'semantic_capabilities':{'distinct-region':'pixel-measurement'},'version':'1','code':'a'*64}}
        with patch.object(J.TRUST,'ENROLLED',fake),patch.object(J.TRUST,'_test',{'test':{}}),patch.object(J.TRUST,'enrolled') as q:
            self.assertEqual(J.capabilities(),{});q.assert_not_called()
    def test_missing_visible_part_remains_hold(self):
        x=make(0);D,p,*_=x
        D['picture']['expected']['24'][0]['parts'].pop();repin(x,'picture')
        D['request']['inputs']['layerplan']['sha256']=p['picture']['sha256'];repin(x,'request')
        D['candidate']['request']['request_sha256']=p['request']['sha256'];repin(x,'candidate')
        r=comp(x);self.assertGreater(r['coverage']['unresolved_geometry'],0)
        F=J.human_review_scope(raw(D),p,x[2],24,r,r['jobs'][0]['id'])
        self.assertTrue(any('missing' in str(z['missing_units']) and z['evidence']['kind']=='declared' for z in F))
    def test_partial_modified_plan_and_forged_live_authority(self):
        x=make(1);D,p,f,_,_=x;r=comp(x);r['jobs'].pop()
        with self.assertRaises(J.Refused):J.verify(raw(D),p,f,24,r)
        r=comp(x);r['authority']='LIVE_TECHNICAL_WITNESS_ONLY'
        with self.assertRaises(J.Refused):J.human_review_scope(raw(D),p,f,24,r,r['jobs'][0]['id'])
    def test_live_manifest_no_witness_never_dispatches_or_accepts_review(self):
        # Real Manifest identity/dependency binding; inert metadata-only film
        # file cannot supply a decoder witness. No codec or media generation.
        from manifest import Manifest
        import gateset as GS
        D,p,_,picture,pixels=make(0)
        with tempfile.TemporaryDirectory() as td:
            base=Path(td);man=Manifest(base/'manifest.json',project='semantic metadata control')
            def put(k,parents=()):
                path=base/(k+'.json');path.write_bytes(J.canon(D[k]));a=man.register(k,J.KINDS[k],path.name,parents=parents,draft=True);return J.pin(a)
            actual={}
            for k in ('story','shots','motion','camera'):actual[k]=put(k)
            D['picture']['motion']['sha256']=actual['motion']['sha256'];D['picture']['camera']['sha256']=actual['camera']['sha256'];actual['picture']=put('picture',['motion','camera'])
            for role,k in [('movement','motion'),('camera','camera'),('layerplan','picture')]:
                a=actual[k];D['request']['inputs'][role]=dict(id=a['id'],kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])
            actual['request']=put('request',['motion','picture','camera'])
            p=actual['request'];D['candidate']['request']=dict(request_id=p['id'],request_sha256=p['sha256'],request_fp=p['fp']);actual['candidate']=put('candidate',['request'])
            f=base/'inert-film.txt';f.write_text('metadata-only, not actual video');man.register('film','film',f.name,parents=['story','shots','motion','request','candidate'],draft=True)
            ctx=GS.Ctx(base,{'stages':[{'makes':[{'id':'film','fps':24}]}]},f,m=man,id='film')
            r=J.compile_live(ctx,24);self.assertEqual(r['authority'],'EXPECTED_CANDIDATE_ONLY');self.assertFalse(r['provider_dispatch'])
            with self.assertRaises(J.Refused):J.signed_review_results(ctx,24,[{'decision':'accepted'}],r['jobs'][0]['id'])
            with self.assertRaises(J.Refused):J.independent_model_findings(ctx,24,0,{'source':'observer','receipt':{'observer':'mock'}},base,picture,pixels)
    def test_human_signature_scope_is_declared_without_witness(self):
        x=make(1);D,p,f,_,_=x;r=comp(x);j=r['jobs'][0]
        F=J.human_review_scope(raw(D),p,f,24,r,j['id'])
        self.assertTrue(F);self.assertTrue(all(x['evidence']['kind']=='declared' and x['verdict']=='NEEDS REVIEW' for x in F))
        shot=J.human_review_scope(raw(D),p,f,24,r,shot_unit=r['whole_shot_review'][0]['id'])[0]
        self.assertEqual(len(shot['pictures']),72);self.assertEqual(len(shot['missing_units']),72)
        self.assertFalse(J.capabilities()) # genuine production registry empty
if __name__=='__main__':unittest.main()
