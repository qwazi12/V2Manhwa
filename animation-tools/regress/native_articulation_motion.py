"""Data-only structural handoff controls; no actual approved artwork or media.
The normal runner still requires current AFA and independent source evidence.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from assets import rig_successors as R,design_adoption as D
from character import articulation as AR,skeleton as SK
from motion import worker as W
from f_design_adoption import data
class Controls(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name).resolve()
        o,p,j,f=data();S=D.recipe(o,p,j,f)['character_sheet'];S['approval']={'fixture':'structural control only'}
        self.E={}
        def give(i,k,d,parents=()):
            raw=W.canon(d)+b'\n';path=self.p/(i+'.json');path.write_bytes(raw);ref=dict(id=i,kind=k,version=1,fp=W.sha(i.encode()),sha256=W.sha(raw));self.E[i]=dict(version=1,fingerprint=ref['fp'],sha256=ref['sha256'],path=str(path),kind=k,draft=False,draws=None,parents=list(parents));return ref
        self.give=give;self.sh=give('sheet','character-sheet',S)
        self.K=R.skeleton(S,self.sh);self.sk=give('rig','skeleton',self.K,[self.ref(self.sh)])
        self.jobs=self.pin('jobs','articulation-assembly-jobs')
        self.art=dict(format='articulation-2',authority='EXACT_REGISTERED_POSE_EVIDENCE_FOR_ARTICULATION_GATE_NO_SELF_APPROVAL',sheet=self.sh,skeleton=self.sk,jobs=self.jobs,size=[720,900],poses=[],production_release=False)
        for i,x in enumerate(AR.items(SK.Skeleton(self.K))):
            self.art['poses'].append(dict(job=W.sha(('job'+str(i)).encode()),item=x['key'],picture=self.pin('image'+str(i),'articulation-pose-picture'),evidence=self.pin('evidence'+str(i),'articulation-pose-evidence')))
        self.parents=[self.ref(x) for x in (self.sh,self.sk,self.jobs,*[q['evidence'] for q in self.art['poses']])]
        self.layout={'people':{'actor':{'skeleton':'rig-key','character_id':self.K['character']}}}
    def pin(self,i,k):return dict(id=i,kind=k,version=1,fp=W.sha(('fp'+i).encode()),sha256=W.sha(i.encode()))
    def ref(self,p):return {k:v for k,v in p.items() if k!='kind'}
    def read(self,art=None,parents=None):
        self.give('art','articulation',art or self.art,self.parents if parents is None else parents)
        return W.skeleton_inputs(self.E,{'rig-key':'rig'},self.layout,False)
    def test_current_exact_native_structure(self):
        self.assertEqual(self.read()['rig-key'][0],'rig');self.assertEqual(len(self.art['poses']),45)
    def test_missing_pose_duplicate_and_foreign_current_pin(self):
        for alter in (lambda d:d['poses'].pop(),lambda d:d['poses'][0].update(item=d['poses'][1]['item']),lambda d:d['poses'][0].update(evidence=d['poses'][1]['evidence']),lambda d:d['sheet'].update(version=2),lambda d:d['jobs'].update(sha256='f'*64),lambda d:d.update(production_release=True)):
            d=copy.deepcopy(self.art);alter(d)
            with self.assertRaises((ValueError,KeyError,TypeError)):self.read(d)
    def test_generated_sheet_refuses_legacy_articulation(self):
        # Structural fixture only: make exact new source-sheet and rig pins.
        old=copy.deepcopy(self.E['sheet']);S=W.exact_json(Path(old['path']).read_bytes(),'sheet');S['path_scope']='registered-project-root'
        self.sh=self.give('sheet','character-sheet',S)
        self.K=R.skeleton(S,self.sh);self.sk=self.give('rig','skeleton',self.K,[self.ref(self.sh)])
        self.parents=[self.ref(self.sh),self.ref(self.sk)]
        with self.assertRaises(ValueError):self.read({'format':'articulation-1'},self.parents)
    def test_guard_or_absent_evidence_never_selected(self):
        with self.assertRaises(ValueError):self.read(parents=self.parents[:-1])
        self.assertEqual(self.read()['rig-key'][0],'rig')
        self.E['art']['draft']=True
        with self.assertRaises(ValueError):W.skeleton_inputs(self.E,{'rig-key':'rig'},self.layout,False)
if __name__=='__main__':unittest.main()
