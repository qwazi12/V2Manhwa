"""Data-only ranked scene, local/global clocks and candidate pixel controls."""
import sys,unittest,tempfile,copy
from pathlib import Path
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import ranked_candidate as R,depth_rank_consumer as D,candidate_coordinator as CC
from regress.native_raster_worker import controls
from regress.native_raster_plan import pin
from finish import background_observation as V,production_cels as PC
from studio import media_authority as MA
from manifest import Manifest
from gateset import Ctx

def fixture():
    q,F,_,_=controls(True);q['size']=[16,9]
    qref=pin('req','renderrequest');lref=pin('ledger',D.KIND);exe=pin('exe',R.IB.EXE_KIND);provider_pin=pin('provider',R.PROVIDER)
    want=D.expected_frames(q,F);rows={}
    rgba=np.zeros((9,16,4),np.uint8);rgba[:]=[50,20,10,255]
    known=np.ones((9,16),bool)
    for key,f in want.items():
        rate,n=key;rows[key]=dict(**f,passes=[dict(rank=0,raster=pin('rank-'+rate+'-'+str(n),D.RASTER))],
            rgba_sha256=V.digest(rgba),known_sha256=V.digest(known),unresolved_pixels=0,holds=['independent visual missing'],
            observation=pin('obs-'+rate+'-'+str(n),R.D.N.KIND),expected_recipe_sha256='1'*64)
    with patch.object(D.BS,'MAX_IMAGES',2):
        mapping=D.hybrid2_mapping(q,F,rows)
    mapping['verified_request']=dict(qref);mapping['rank_provenance_sha256']='2'*64
    plan=R.provider(qref,lref,exe,q,F,mapping,rows)
    return q,F,qref,lref,exe,provider_pin,mapping,rows,plan,rgba

def receipt(plan,provider):
    doc=dict(format=R.CANDIDATE_FORMAT,provider=provider,request=plan['request'],ledger=plan['ledger'],executable=plan['executable'],rates={},chunks={},execution=None,authority='RANKED_DIAGNOSTIC_CANDIDATE_ONLY')
    for rate,chunks in plan['rates'].items():
        frames=[];chunks_out=[]
        for ch in chunks:
            pics=[]
            for e in ch['frames']:
                pics.append(dict(frame=e['local_n'],t_ns=e['local_t_ns']))
                frames.append(dict(**{k:e[k] for k in ('n','i','shot','time','t_ns','local_n')},chunk=ch['chunk'],
                    path=f"{rate}/f{e['n']}.png",image_sha256='1'*64,decoded_bgr_sha256='2'*64,bytes=50,width=plan['size'][0],height=plan['size'][1]))
            cli=dict(pictures=pics)
            chunks_out.append(dict(chunk=ch['chunk'],scene_descriptor_sha256=ch['digest'],lint=dict(clean=True,frames=len(pics)),
                batches=[dict(cli_receipt=cli,cli_sha256=R.RW.sha(R.RW.enc(cli)))]))
        doc['rates'][rate]=frames;doc['chunks'][rate]=chunks_out
    return doc

class Test(unittest.TestCase):
    def test_multichunk_scene(self):
        q,F,qref,lref,exe,provider,mapping,rows,plan,rgba=fixture()
        self.assertFalse(plan['execution_ready'])
        for rate,cs in plan['rates'].items():
            self.assertEqual(sum(len(c['frames']) for c in cs),q['rates'][rate]['frames_n'])
            self.assertTrue(all(c['frames'][0]['local_n']==0 and c['frames'][0]['local_t_ns']==0 for c in cs))
            for c in cs[1:]:self.assertGreater(c['frames'][0]['t_ns'],0)
            for c in cs:
                raw=R.scene_bytes(c,Path('/tmp').resolve()/'future-copied-job')
                self.assertTrue(raw.startswith(f"hybrid2 {len(c['frames'])} {rate} ".encode()))
        self.assertFalse(plan['production_eligible'])
    def test_wrong_rank_draw(self):
        q,F,qref,lref,exe,provider,mapping,rows,plan,rgba=fixture()
        mapping['rates']['24']['chunks'][0]['commands'][0]['draw'][2]=100
        with self.assertRaisesRegex(PC.Invalid,'foreign rank transform'):R.provider(qref,lref,exe,q,F,mapping,rows)
    def test_foreign_mapping(self):
        q,F,qref,lref,exe,provider,mapping,rows,plan,rgba=fixture()
        mapping['verified_request']['version']=99
        with self.assertRaisesRegex(PC.Invalid,'provenance pin changed'):R.provider(qref,lref,exe,q,F,mapping,rows)
    def test_candidate_scope(self):
        *_,provider,mapping,rows,plan,rgba=fixture();doc=receipt(plan,provider)
        out=R.candidate_scope(doc,plan,provider)
        self.assertEqual(len(out),sum(len(v) for v in doc['rates'].values()))
    def test_wrong_chunk_time(self):
        *_,provider,mapping,rows,plan,rgba=fixture();doc=receipt(plan,provider)
        rate=next(k for k,v in doc['chunks'].items() if len(v)>1)
        b=doc['chunks'][rate][1]['batches'][0]
        b['cli_receipt']['pictures'][0]['t_ns']=99;b['cli_sha256']=R.RW.sha(R.RW.enc(b['cli_receipt']))
        with self.assertRaisesRegex(PC.Invalid,'local frame/time shifted'):R.candidate_scope(doc,plan,provider)
    def test_fake_execution(self):
        *_,provider,mapping,rows,plan,rgba=fixture();doc=receipt(plan,provider);doc['execution']={'verified':True}
        with self.assertRaisesRegex(PC.Invalid,'detached declaration refused'):R.candidate_scope(doc,plan,provider)
    def test_pixel_comparison(self):
        *_,plan,rgba=fixture();e=plan['rates']['24'][0]['frames'][0];bgr=rgba[:,:,[2,1,0]]
        self.assertEqual(R.compare_frame(e,bgr),V.digest(bgr))
    def test_changed_pixels(self):
        *_,plan,rgba=fixture();e=plan['rates']['24'][0]['frames'][0];bgr=rgba[:,:,[2,1,0]].copy();bgr[0,0,0]^=1
        with self.assertRaisesRegex(PC.Invalid,'differs from independent rank'):R.compare_frame(e,bgr)
    def test_unresolved_pixels(self):
        *_,plan,rgba=fixture();e=dict(plan['rates']['24'][0]['frames'][0],unresolved_pixels=1)
        with self.assertRaises(PC.Hold):R.compare_frame(e,rgba[:,:,[2,1,0]])
    def test_candidate_no_media(self):
        with patch.object(CC,'planned_ranked',side_effect=AssertionError('no rank read')),patch.object(CC.RW,'render',side_effect=AssertionError('never renderer')):
            with self.assertRaises(CC.Refused):CC.staged_ranked_candidate(None,None,None,[],[],None,{},approved_media=False)
            with self.assertRaises(MA.Refused):CC.staged_ranked_candidate(None,None,None,[],[],None,{},approved_media=True)
            with self.assertRaises(CC.Refused):CC.staged_ranked_provider(None,None,None,[],[],None,{},code_only=True)
    def registered_missing(self,kind,gate,rule):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=Manifest(root/'manifest.json',project='original');p=root/'r.json';p.write_text('{}');m.register('r',kind,'r.json',draft=True)
            c=Ctx(ROOT,{'name':'original'},p,m=m,id='r');f=gate(c)
            self.assertEqual(f[0]['rule'],rule);self.assertEqual(f[0]['verdict'],'FAIL')
    def test_registered_provider_missing(self):self.registered_missing(R.PROVIDER,R.provider_gate,R.PLAN_RULE)
    def test_registered_candidate_missing(self):self.registered_missing(R.CANDIDATE,R.candidate_gate,R.PIXEL_RULE)
if __name__=='__main__':unittest.main()
