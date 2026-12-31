"""Synthetic tests only, no external images, enrollment or production renders."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest

import cv2
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from observer import acquisition as A
from observer import pixel_diagnostics as D

# Own synthetic mannequin. Fixture parameters NEVER enter observer or acquisition.
def fixture(change='',bg=(235,235,235),ink=(35,68,90),dx=0,scale=1.,gradient=0):
    W=H=320
    g=np.zeros((H,W,3),np.float32)+bg
    if gradient:g+=np.linspace(-gradient,gradient,W)[None,:,None]
    img=np.clip(g,0,255).astype(np.uint8)
    def pt(x,y):return tuple(int(round(v)) for v in (160+(x-160)*scale+dx,160+(y-160)*scale))
    def rect(x1,y1,x2,y2,c=ink):cv2.rectangle(img,pt(x1,y1),pt(x2,y2),c,-1)
    def ellipse(x,y,rx,ry,c=ink):cv2.ellipse(img,pt(x,y),(max(1,round(rx*scale)),max(1,round(ry*scale))),0,0,360,c,-1)
    ellipse(160,57,18,23);rect(154,76,166,104);rect(136,94,184,175)
    if change!='no_left_arm':rect(72,100,136,118)
    if change!='no_right_arm':rect(184,100,248,118)
    if change=='detached_hand':rect(48,100,64,118)
    elif change!='no_left_arm':ellipse(71,109,10,10)
    if change!='no_right_arm':ellipse(249,109,10,10)
    if change=='extra_arm':rect(184,132,236,149);ellipse(239,140,8,8)
    if change!='no_left_leg':rect(140,174,155,250)
    if change!='no_right_leg':rect(165,174,180,250)
    if change=='detached_boot':rect(139,248,157,252,bg);rect(136,260,157,272)
    elif change!='no_left_leg':rect(135,246,155,259)
    if change!='no_right_leg':rect(165,246,185,259)
    if change=='third_leg':rect(156,175,164,258)
    if change=='neck_gap':rect(151,84,170,91,bg)
    if change=='internal_hole':rect(149,124,170,140,bg)
    if change=='crop':rect(0,102,72,118)
    if change=='border_occlusion':rect(0,88,100,146,(15,110,190))
    if change=='interior_occlusion':rect(73,101,116,117,bg)
    if change=='cast_shadow':ellipse(160,282,47,7,(140,140,140))
    if change=='pattern':
        for y in range(0,H,24):cv2.line(img,(0,y),(W-1,y),(80,160,215),3)
    if change=='internal_joint':rect(105,104,111,114,(210,85,55))
    return img


def encode(img):
    ok,data=cv2.imencode('.png',img)
    if not ok:raise RuntimeError('synthetic PNG encoding failed')
    return data.tobytes()


def request(img,fps=24,start=0,end=1,*,expected_pixels=True):
    data=encode(img)
    rows=[dict(frame=i,i=i*(240//fps),source_sha256=A.sha(data),width=img.shape[1],height=img.shape[0]) for i in range(start,end)]
    if expected_pixels:
        for r in rows:r['decoded_bgr_sha256']=A.sha(np.ascontiguousarray(img[:,:,:3]).tobytes())
    R=dict(format=A.REQUEST,artifact_id='synthetic.pixel.test',artifact_version=1,clock=dict(hz=240,samples_n=241),
           fps=fps,start_frame=start,end_frame=end,frames=rows)
    return R,{i:data for i in range(start,end)}


class ObserverTests(unittest.TestCase):
    def setUp(self):self.img=fixture();self.req,self.src=request(self.img)

    def test_triage_development_benchmark(self):
        controls=[{},dict(bg=(18,22,28),ink=(190,220,245)),dict(bg=(120,170,230),ink=(20,50,90)),
                   dict(bg=(45,145,45),ink=(175,60,185)),dict(gradient=8),dict(scale=.80),dict(dx=25,scale=.92)]
        faults=[dict(change=c) for c in ('detached_hand','detached_boot','neck_gap','no_left_arm','no_right_arm','no_left_leg','no_right_leg','extra_arm','third_leg','internal_hole','internal_joint')]
        ambiguous=[dict(change=c) for c in ('crop','border_occlusion','pattern','interior_occlusion','cast_shadow')]+[dict(bg=(200,200,200),ink=(188,187,183))]
        cats=('CONTROL_MATCH','FLAG','UNCERTAIN');matrix={k:[0]*3 for k in cats}
        for truth,cases in zip(cats,(controls,faults,ambiguous)):
            for case in cases:
                req,src=request(fixture(**case));r=A.run(req,src);obs=r['frames'][0]['observation']['diagnostics']
                self.assertEqual(r['status'],'REVIEW');self.assertFalse(r['production_pass']);self.assertFalse(obs['approval'])
                matrix[truth][cats.index(obs['triage'])]+=1
        self.assertEqual(matrix,dict(CONTROL_MATCH=[7,0,0],FLAG=[1,10,0],UNCERTAIN=[0,2,4]))
        print('Independent-pixel synthetic development set (not blind holdout):',matrix)

    def test_unchanged_silhouette_interior_error_never_pass(self):
        req,src=request(fixture('internal_joint'));r=A.run(req,src)
        self.assertEqual(r['frames'][0]['observation']['diagnostics']['triage'],'CONTROL_MATCH')
        self.assertFalse(r['production_pass']);self.assertIsNone(r['signature'])

    def test_gap_pixel_measure_not_ownership(self):
        for c,want in [('detached_hand',8.),('neck_gap',9.),('detached_boot',8.062)]:
            with self.subTest(c=c):
                req,src=request(fixture(c));r=A.run(req,src)
                o=r['frames'][0]['observation']['diagnostics']['observations'][0]
                self.assertEqual(o['nearest_component_pixel_center_distance'],[want])

    def test_no_guide_metadata_allowed(self):
        for target in ('root','frame'):
            r=copy.deepcopy(self.req);at=r if target=='root' else r['frames'][0]
            at['expected_joint_positions']={'Lhand':[10,20]}
            with self.assertRaises(A.AcquisitionError):A.run(r,self.src)

    def test_strict_clock_at_all_supported_fps(self):
        for fps,step in ((24,10),(48,5),(60,4)):
            with self.subTest(fps=fps):
                r,s=request(self.img,fps,3,5);out=A.run(r,s)
                self.assertEqual([v['i'] for v in out['frames']],[i*step for i in (3,4)])
                self.assertFalse(out['clock']['video_pts_verified'])
                self.assertEqual(out['frames'][0]['scheduled_pts'],A.ratio(A.MC.rational([3,fps])))
                self.assertEqual(out['integrity'],'VERIFIED')

    def test_wrong_native_tick_and_strict_types(self):
        for key,values in [('i',(1,False,0.,'0',-1)),('frame',(False,0.,'0',-1)),('width',(320.,'320',True)),('height',(0,320.,True))]:
            for val in values:
                with self.subTest(key=key,val=val):
                    r=copy.deepcopy(self.req);r['frames'][0][key]=val
                    with self.assertRaises(A.AcquisitionError):A.run(r,self.src)

    def test_bad_fps_clock_scope(self):
        for val in (True,24.,'24',25,[60000,1001]):
            r=copy.deepcopy(self.req);r['fps']=val
            with self.assertRaises(A.AcquisitionError):A.run(r,self.src)
        for key,val in [('start_frame',False),('end_frame',25),('end_frame',0)]:
            r=copy.deepcopy(self.req);r[key]=val
            with self.assertRaises(A.AcquisitionError):A.run(r,self.src)
        r=copy.deepcopy(self.req);r['clock']['hz']=100
        with self.assertRaises(A.AcquisitionError):A.run(r,self.src)

    def test_source_hash_negative(self):
        src={0:encode(fixture('detached_boot'))};out=A.run(self.req,src)
        self.assertEqual(out['integrity'],'FAILED');self.assertEqual(out['coverage']['integrity_failed'],[0])
        self.assertNotIn('observation',out['frames'][0]);self.assertIn('source SHA-256',out['frames'][0]['issue'])

    def test_stale_pixels_despite_updated_source_hash(self):
        src={0:encode(fixture('detached_boot'))};r=copy.deepcopy(self.req)
        r['frames'][0]['source_sha256']=A.sha(src[0])
        out=A.run(r,src)
        self.assertEqual(out['integrity'],'FAILED');self.assertIn('decoded BGR SHA-256',out['frames'][0]['issue'])

    def test_absent_independent_pixel_hash_claim(self):
        r,s=request(self.img,expected_pixels=False);o=A.run(r,s)['frames'][0]['observation']
        self.assertFalse(o['expected_decoded_hash_checked']);self.assertEqual(o['decoded_bgr_sha256'],A.sha(self.img.tobytes()))

    def test_dimensions_wrong_with_correct_byte_hash(self):
        r=copy.deepcopy(self.req);r['frames'][0]['width']=319
        self.assertIn('dimensions',A.run(r,self.src)['frames'][0]['issue'])

    def test_malformed_pngs_even_with_matching_hash(self):
        good=self.src[0]
        for bad in (b'not image',good[:-1],good+b'trailing bytes',good[:29]+bytes([good[29]^128])+good[30:]):
            r=copy.deepcopy(self.req);r['frames'][0]['source_sha256']=A.sha(bad)
            out=A.run(r,{0:bad});self.assertEqual(out['integrity'],'FAILED');self.assertNotIn('observation',out['frames'][0])

    def test_opaque_alpha_accepted_nonopaque_refused(self):
        rgba=np.dstack((self.img,np.full((320,320),255,np.uint8)));r,s=request(rgba)
        self.assertEqual(A.run(r,s)['integrity'],'VERIFIED')
        rgba[10,10,3]=0;r,s=request(rgba)
        self.assertEqual(A.run(r,s)['integrity'],'FAILED')

    def test_incomplete_expected_and_input_coverage_review(self):
        r,s=request(self.img,end=3);r['frames'].pop(1);del s[2]
        o=A.run(r,s);self.assertEqual(o['coverage'],dict(required=3,observed=1,complete=False,missing_expected=[1],missing_source=[2],integrity_failed=[]))
        self.assertEqual(o['status'],'REVIEW');self.assertEqual(o['integrity'],'INCOMPLETE')

    def test_unexpected_source_or_duplicate_expected_rejected(self):
        with self.assertRaises(A.AcquisitionError):A.run(self.req,{0:self.src[0],2:self.src[0]})
        with self.assertRaises(A.AcquisitionError):A.run(self.req,{False:self.src[0]})
        r=copy.deepcopy(self.req);r['frames']*=2
        with self.assertRaises(A.AcquisitionError):A.run(r,self.src)

    def test_replay_binds_code_and_exact_pixels(self):
        a=A.run(self.req,self.src);b=A.run(self.req,self.src)
        self.assertEqual(A.canonical(a),A.canonical(b));self.assertEqual(a['implementation']['version'],A.VERSION)
        self.assertEqual(a['frames'][0]['observation']['decoded_bgr_sha256'],A.sha(self.img.tobytes()))
        self.assertEqual(a['frames'][0]['observation']['source_sha256'],A.sha(self.src[0]))
        self.assertEqual(a['frames'][0]['observation']['shape'],[320,320,3])
        self.assertEqual(len(a['implementation']['code_digest_sha256']),64)
        self.assertFalse(a['approval']);self.assertFalse(a['clock']['video_pts_verified'])

    def test_immutable_write_and_corrupt_path_refusal(self):
        r=A.run(self.req,self.src)
        with tempfile.TemporaryDirectory() as tmp:
            path=A.write_immutable(r,tmp);self.assertEqual(path,A.write_immutable(r,tmp))
            self.assertEqual(path.stem,A.sha(path.read_bytes()));path.write_bytes(b'corrupt existing file')
            with self.assertRaises(A.AcquisitionError):A.write_immutable(r,tmp)
            self.assertEqual(path.read_bytes(),b'corrupt existing file')
            for bad in (dict(r,status='PASS'),dict(r,production_pass=True),dict(r,signature='typed')):
                with self.assertRaises(A.AcquisitionError):A.write_immutable(bad,tmp)

    def test_cli_json_duplicate_metadata_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);raw=p/'frame.png';raw.write_bytes(self.src[0]);req=p/'request.json';inputs=p/'inputs.json'
            req.write_bytes(A.canonical(self.req));inputs.write_bytes(A.canonical([{'frame':0,'file':'frame.png'}]))
            self.assertEqual(A.main([str(req),str(inputs),str(p/'receipts')]),0)
            self.assertEqual(len(list((p/'receipts').glob('*.json'))),1)
            raw.unlink();self.assertEqual(A.main([str(req),str(inputs),str(p/'receipts')]),2)
            self.assertEqual(len(list((p/'receipts').glob('*.json'))),2)
            req.write_text('{"format":"x","format":"y"}')
            self.assertEqual(A.main([str(req),str(inputs),str(p/'receipts')]),2)

if __name__=='__main__':unittest.main(verbosity=2)
