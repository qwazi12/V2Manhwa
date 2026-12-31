"""Pure numeric array controls; no media file generation or visual approval."""
import copy,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from finish import cel_geometry_qc as G

def job(p=((30,64),(110,64)),width=12,part='Lshin',state='visible'):
    return dict(id=part,actor='original',side='L',part=part,shot='1',i=0,drawn_i=0,state=state,disposition='PAINT_CANDIDATE',geometry=dict(p=[list(x) for x in p],w=width,z=[4.,4.]),expected=dict(state=state,depth=[4.,4.],inside=1.,covered=0.,occluded_by=[]),canvas=[180,160],design={'id':'original-rig'},part_art={'id':'original-art'})
def mask(j,*,shift=(0,0),stretch=0,shorten=0):
    w,h=j['canvas'];P=np.asarray(j['geometry']['p'],float);u=P[1]-P[0];length=np.linalg.norm(u);u/=length;P+=shift;P[1]+=u*length*(stretch-shorten)
    y,x=np.mgrid[:h,:w]+.5;D=np.stack([x-P[0,0],y-P[0,1]],axis=-1);t=np.clip(D@u,0,np.linalg.norm(P[1]-P[0]));d=np.linalg.norm(D-t[:,:,None]*u,axis=2)
    return (d<=j['geometry']['w']/2).astype(np.uint8)*255
def calibrated(j,a):
    c=G.calibration_template(j);return G.measure(j,a,c,G.digest(c))
def find(d,k):return next(f for f in d['findings'] if f['rule']==k)
class Tests(unittest.TestCase):
    def test_two_unrelated_geometry_controls(self):
        for j in [job(),job(((42,30),(96,124)),15,'Rforearm')]:
            a=mask(j);d=calibrated(j,a)
            self.assertTrue(d['metrics']['calibrated_scope'])
            self.assertFalse(any(f['verdict']=='FAIL' or f.get('triggered') for f in d['findings']))
            self.assertTrue(all(f['verdict']=='NEEDS REVIEW' for f in d['findings']))
    def test_stretch_30_percent_and_offset(self):
        j=job();d=calibrated(j,mask(j,stretch=.3));self.assertEqual(find(d,'CGQ-03')['verdict'],'FAIL',d)
        m=G.measure(j,mask(j,stretch=.3));self.assertTrue(find(m,'CGQ-03')['triggered']);self.assertEqual(find(m,'CGQ-03')['verdict'],'NEEDS REVIEW')
        d=calibrated(j,mask(j,shift=(0,5)));self.assertEqual(find(d,'CGQ-04')['verdict'],'FAIL')
    def test_detached_ankle_and_disconnected_piece(self):
        j=job();d=calibrated(j,mask(j,shorten=.3));self.assertEqual(find(d,'CGQ-05')['verdict'],'FAIL')
        a=mask(j);a[30:40,65:75]=255;d=calibrated(j,a);self.assertEqual(find(d,'CGQ-06')['verdict'],'FAIL')
        a=mask(j,shift=(0,55));self.assertEqual(find(G.measure(j,a),'CGQ-01')['verdict'],'FAIL')
    def test_missing_transparent_and_occluded(self):
        j=job();a=np.zeros((160,180),np.uint8)
        self.assertEqual(find(G.measure(j,a),'CGQ-01')['verdict'],'FAIL')
        j['state']='occluded';j['expected']['state']='occluded';self.assertEqual(find(G.measure(j,a),'CGQ-01')['verdict'],'NEEDS REVIEW')
        j['state']='out';j['disposition']='TRANSPARENT_ONLY';self.assertEqual(find(G.measure(j,a),'CGQ-01')['verdict'],'PASS');a[2,2]=1;self.assertEqual(find(G.measure(j,a),'CGQ-01')['verdict'],'FAIL')
    def test_occlusion_hair_near_plane_no_calibrated_failure(self):
        for j in [job(part='hair'),job(state='partial'),job()]:
            if j['part']=='Lshin' and j['state']=='visible':j['geometry']['z']=[4.,6.];j['expected']['depth']=[4.,6.]
            d=calibrated(j,mask(j,stretch=.3));self.assertFalse(d['metrics']['calibrated_scope']);self.assertFalse(any(x['verdict']=='FAIL' for x in d['findings']))
    def test_wrong_calibration_and_edge_spill(self):
        j=job();c=G.calibration_template(j);a=mask(j);m=copy.deepcopy(j);m['i']=1
        with self.assertRaises(ValueError):G.measure(m,a,c,G.digest(c))
        with self.assertRaises(ValueError):G.measure(j,a,c,'0'*64)
        a[:8,:]=255;d=calibrated(j,a);self.assertEqual(find(d,'CGQ-07')['verdict'],'FAIL')
    def test_shared_ankle_gap_and_wrong_actor(self):
        j=job(((30,64),(90,64)),12,'Lshin');k=job(((90,64),(140,64)),12,'Lfoot')
        a=mask(j);b=mask(k);self.assertFalse(G.joint_pair(j,a,k,b)['triggered'])
        a[:,84:]=0;b[:,:96]=0;d=G.joint_pair(j,a,k,b);self.assertTrue(d['triggered']);self.assertEqual(d['verdict'],'NEEDS REVIEW')
        k['actor']='other'
        with self.assertRaises(ValueError):G.joint_pair(j,a,k,b)
if __name__=='__main__':unittest.main(verbosity=2)
