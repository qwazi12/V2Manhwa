"""Actual articulated FK calibrated bilateral foot clearance, no media."""
import copy,hashlib,json,sys,tempfile,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'motion'),str(R/'gates'),str(R/'character'),str(R/'world')]
from regress.f6_foot_roll import fixture
from motion import foot_roll as FR,supported_posture as SP
from motion.vertical_pose import fixed_leg
import temporal as T,support as S,foot_clearance as C

def actual(root,k,hz=240,overlap=False,legacy=False,stacked=False,bad_evidence=False):
    spec,path=fixture(root,k);path=Path(path);sk=SP.SK.load(path);yaw=spec['yaw_deg'];R0=SP.SK.root_matrix(yaw);u=np.asarray(spec['stand_root_m'],float);who=spec['actor'];feet={}
    anchors={side:np.asarray(x,float) for side,x in spec['sole_anchors_m'].items()}
    if overlap:
        mid=(anchors['L']+anchors['R'])/2;anchors={side:mid.copy() for side in 'LR'}
    surfaces=copy.deepcopy(spec['surfaces']);objects=copy.deepcopy(spec['objects'])
    if stacked:
        top=.07 if k==0 else .04;anchors['R'][1]+=top;s=copy.deepcopy(surfaces[0]);s['id']='upper';s['object']='upper';s['local']=[[x,y+top,z] for x,y,z in s['local']];surfaces.append(s);o=copy.deepcopy(objects[0]);o['id']='upper';objects.append(o)
    for side in 'LR':feet[side]=(anchors[side]-R0@np.asarray(sk.patches[side+'sole']['center']),R0)
    q=dict(root=dict(pos=u.tolist(),yaw=yaw,pitch=0.,roll=0.))
    for side in 'LR':
        q[side+'hip']=dict(flex=8.);q[side+'knee']=dict(flex=15.);q[side+'ankle']=dict(flex=8.);q[side+'shoulder']=dict(abd=8.,flex=5.);q[side+'elbow']=dict(flex=12.);q=fixed_leg(sk,q,side,*feet[side])
    actor=FR.serialize(sk,q)
    if legacy or bad_evidence:
        d=json.loads(path.read_bytes())
        for side in 'LR':
            for n in ('foot','toes'):
                if legacy:d['parts'][side+n].pop('material_envelope_evidence',None)
        if bad_evidence:d['parts']['Lfoot']['material_envelope_evidence']['sha256']='invalid'
        path.write_text(json.dumps(d,sort_keys=True))
    N=hz//10+1;m=dict(format='motion-3',version=1,hz=hz,samples_n=N,basis='rh-yup-m',objects=objects,surfaces=surfaces,contacts=[],events=[],skeletons={who:dict(path=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),species='human')},samples=[dict(i=i,actors={who:copy.deepcopy(actor)}) for i in range(N)],presence={who:[dict(i=[0,N-1],state='present',reason='actual calibrated numeric standing FK fixture')]})
    # Claims are deliberately not required by this gate: actual geometry must
    # expose even an unclaimed overlap. SUP-04 remains separate.
    return m,root,who
class Tests(unittest.TestCase):
    def test_calibrated_separate_feet_and_distinct_surfaces(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                for hz in (120,240,480):
                    h=Path(d)/f'{k}-{hz}';h.mkdir();m,b,w=actual(h,k,hz);obs=T.Motion(m,b);K=S.Contacts(obs);f=C.measure(obs,K,S.hull);print('separate',k,hz,[(x['verdict'],x['observed']) for x in f],flush=True);self.assertTrue(any(x['verdict']=='PASS' for x in f));self.assertFalse(any(x['verdict']=='FAIL' for x in f))
            h=Path(d)/'different_surfaces';h.mkdir()
            from regress.f6_elevated_step import fixture as elevated,ST,S as solver
            plan,L,rig,a=elevated(h,0);st=ST.from_plan(plan,L);m,why=solver.solve(st,{st['people'][0]['skeleton']:rig});self.assertIsNotNone(m,why);w=a['actor'];obs=T.Motion(m,h);K=S.Contacts(obs);same,different,depth,known=C.common_pairs(obs,K,w,S.hull);self.assertTrue(different.any(),'actual source elevated step did not bear on distinct treads');f=C.measure(obs,K,S.hull);print('actual different surfaces',[(x['verdict'],x['observed']) for x in f],flush=True);self.assertFalse(any(x['verdict']=='FAIL' for x in f))
    def test_actual_same_surface_bilateral_overlap_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                for hz in (120,240,480):
                    h=Path(d)/f'{k}-{hz}';h.mkdir();m,b,w=actual(h,k,hz,overlap=True);obs=T.Motion(m,b);K=S.Contacts(obs);f=C.measure(obs,K,S.hull);print('overlap',k,hz,[(x['verdict'],x['observed']) for x in f],flush=True);self.assertTrue(any(x['verdict']=='FAIL' for x in f),f)
                    # Actual full support gate must run the new rule.
                    out=[x for x in S.check(m,base=b) if x['rule']==C.RULE];self.assertTrue(any(x['verdict']=='FAIL' for x in out),out)
    def test_legacy_unmeasured_material_review(self):
        with tempfile.TemporaryDirectory() as d:
            for overlap in (False,True):
                h=Path(d)/str(overlap);h.mkdir();m,b,w=actual(h,0,overlap=overlap,legacy=True);obs=T.Motion(m,b);f=C.measure(obs,S.Contacts(obs),S.hull);self.assertTrue(any(x['verdict']=='NEEDS REVIEW' for x in f));self.assertFalse(any(x['verdict']=='PASS' for x in f));self.assertFalse(any(x['verdict']=='FAIL' for x in f))
    def test_corrupt_or_unknown_calibration_not_false_pass(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d);m,b,w=actual(h,0,bad_evidence=True);out=[x for x in S.check(m,base=b) if x['rule']==C.RULE];self.assertTrue(any(x['verdict']=='FAIL' for x in out));self.assertFalse(any(x['verdict']=='PASS' for x in out))
if __name__=='__main__':unittest.main(verbosity=2)
