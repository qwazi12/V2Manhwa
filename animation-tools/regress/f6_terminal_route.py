"""Actual registered diagnostic terminal route CLI and separate live replay."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from motion import terminal_route as A,terminal_proposal as P,worker as W
from regress.f6_terminal_phase import fixture
from regress.f6_motion_worker import layout_doc,ENV
from manifest import Manifest

CODE=['motion/terminal_route.py','motion/terminal_proposal.py','motion/terminal_phase.py','motion/terminal_footfall.py','motion/terminal_balance.py','motion/worker.py','motion/solve.py','motion/stage.py','gates/support.py','gates/foot_clearance.py','gates/temporal.py','gates/grasp.py']
def write(path,d):path.write_bytes(W.canon(d)+b'\n');return path
def snap(m,ids):
    E={}
    for i in ids:
        r=m.d['artifacts'][i]
        E[i]=dict(kind=r['kind'],version=r['version'],fingerprint=r['fp'],sha256=r['sha256'],path=str(m.file(i).resolve()),parents=r['parents'],draft=r['draft'],draws=r.get('draws'),**({'guard_parents':r['guard_parents']} if r.get('guard_parents') else {}))
    return E
def ctx(m,i):return SimpleNamespace(m=m,id=i,file=m.file(i))
def setup(root,k):
    root.mkdir(parents=True,exist_ok=True)
    raw,I0,I,ph,au=fixture(root,k)
    p,l,st=map(json.loads,raw[:3]);key,rpath=next(iter(raw[3].items()))
    pp=write(root/'plan.json',p);lp=write(root/'layout.json',layout_doc(p,pp.read_bytes(),l));sp=write(root/'stage.json',st)
    rr=(pp.read_bytes(),lp.read_bytes(),sp.read_bytes(),{key:Path(rpath)})
    prior=P.inspect(*rr);ph=dict(ph,pins=prior['pins'],inspection_sha256=P.TB.sha(prior));revised=P.inspect(*rr,ph);au=dict(au,pins=revised['pins'],inspection_sha256=P.TB.sha(revised))
    fp=write(root/'phase.json',ph);ap=write(root/'anchors.json',au)
    m=Manifest(root/'manifest.json',project='synthetic-terminal-'+str(k))
    def reg(i,kind,f,parents=(),draft=False):m.register(i,kind,str(f),parents=list(parents),draft=draft)
    for i,kind,f,parents in (('plan','plan-2',pp,()),('layout','metric-layout',lp,('plan',)),('stage','stage',sp,('plan','layout')),('rig','skeleton',Path(rpath),()),('model','data',W.MODEL,()),('phase','data',fp,()),('anchors','data',ap,())):reg(i,kind,f,parents,True)
    role={x:dict(id=x,sha256=m.d['artifacts'][x]['sha256']) for x in ('plan','layout','stage','model','phase','anchors')}
    selection=write(root/'selection.json',dict(format=A.SELECT,authority='INDEPENDENT_METRIC_DRAFT_UNVERIFIED',roles=role,rigs={key:dict(id='rig',sha256=m.d['artifacts']['rig']['sha256'])}))
    reg('selection','data',selection,draft=True)
    codeids=['src:'+v for v in CODE]
    m.register_source_batch([(i,'code',str(R/v)) for i,v in zip(codeids,CODE)])
    return m,['plan','layout','stage','rig','model','phase','anchors','selection',*codeids]
def cli(root,m,ids,mode):
    f=write(root/(mode+'-snapshot.json'),snap(m,ids));out=root/(mode+'-attempt')
    r=subprocess.run([sys.executable,'-I',str(R/'motion/terminal_route.py'),'--inputs',str(f),'--output',str(out),'--mode',mode,'--diagnostic'],cwd=R,env=ENV,capture_output=True,text=True,timeout=600)
    if r.returncode!=0:raise AssertionError(r.stdout[-1800:]+r.stderr[-1800:])
    artifact=out/(mode+'.json');need=A.PROPOSAL if mode=='proposal' else A.PROOF
    m.register(mode,need,str(artifact),parents=ids,draft=True)
    return json.loads(artifact.read_bytes())
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name).resolve();c.results=[]
        for k in (0,1):
            h=c.root/str(k);m,ids=setup(h,k)
            p=cli(h,m,ids,'proposal');proof=cli(h,m,[*ids,'proposal'],'proof')
            print('registered actual source route',k,p['status'],proof['status'],proof['native']['source_stop_witness'] if proof['native'] else None,flush=True)
            c.results.append((m,ids,p,proof))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_two_actual_registered_distinct_source_routes(self):
        for m,ids,p,r in self.results:
            self.assertEqual(p['status'],'DRAFT_TERMINAL_CANDIDATE')
            self.assertEqual(r['status'],'HOLD_ACTUAL_CALIBRATED_WRENCH_SOURCE_AUTHORITY');self.assertFalse(r['production_eligible']);self.assertEqual(r['source_authority'],'UNVERIFIED')
            proof=r['native'];self.assertFalse(proof['original_f3_failures']);self.assertTrue(any(f['verdict']=='PASS' for f in proof['material_foot_witness']))
            self.assertEqual(r['source_stop_effect_i'],440);self.assertLess(proof['source_stop_witness']['actual_stop_speed_mps'],.001)
            self.assertEqual(proof['export_frame_counts'],{'24':144,'48':288,'60':360})
            self.assertEqual(A.proposal_gate(ctx(m,'proposal'))[0]['verdict'],'PASS')
            self.assertEqual(A.proof_gate(ctx(m,'proof'))[0]['verdict'],'PASS')
    def test_forged_stale_foreign_missing_author_and_guard_refuse(self):
        m,ids,p,r=self.results[0];E=snap(m,ids)
        with self.assertRaises(ValueError):A.proposal_record(E)
        miss={i:v for i,v in E.items() if i!='phase'}
        with self.assertRaises(ValueError):A.proposal_record(miss,diagnostic=True)
        foreign=snap(self.results[1][0],self.results[1][1]);alien=dict(E,phase=foreign['phase'])
        with self.assertRaises(ValueError):A.proposal_record(alien,diagnostic=True)
        wrong=copy.deepcopy(E);wrong['selection']['sha256']='0'*64
        with self.assertRaises(Exception):A.proposal_record(wrong,diagnostic=True)
        # Guard-only phase is ancestry, not a selected semantic source.
        f=m.file('proposal');m.register('guarded',A.PROPOSAL,str(f),parents=[i for i in ids if i!='phase'],guard_parents=['phase'],draft=True)
        self.assertEqual(A.proposal_gate(ctx(m,'guarded'))[0]['verdict'],'FAIL')
        forged=dict(p,production_eligible=True);f=write(m.root/'forged.json',forged);m.register('forged',A.PROPOSAL,str(f),parents=ids,draft=True)
        self.assertEqual(A.proposal_gate(ctx(m,'forged'))[0]['verdict'],'FAIL')
        # Re-register malformed unknown phase, retaining valid exact data
        # pointer; schema and source-derived hash cannot be supplied by labels.
        old=json.loads(m.file('phase').read_bytes());old['unknown_phase_override']=True
        f=write(m.root/'unknown-phase.json',old);m.register('phase-unknown','data',str(f),draft=True)
        d=json.loads(m.file('selection').read_bytes());d['roles']['phase']=dict(id='phase-unknown',sha256=m.d['artifacts']['phase-unknown']['sha256'])
        f=write(m.root/'unknown-selection.json',d);m.register('selection-unknown','data',str(f),draft=True)
        bad=snap(m,[i for i in ids if i not in ('phase','selection')]+['phase-unknown','selection-unknown'])
        with self.assertRaises(Exception):A.proposal_record(bad,diagnostic=True)
    def test_exact_infeasible_candidate_is_hold_not_success(self):
        m,ids,p,r=self.results[1]
        a=json.loads(m.file('anchors').read_bytes())
        for x in a['reach']:x['max_distance_m']=.001
        f=write(m.root/'held-anchors.json',a);m.register('anchors-held','data',str(f),draft=True)
        sel=json.loads(m.file('selection').read_bytes());sel['roles']['anchors']=dict(id='anchors-held',sha256=m.d['artifacts']['anchors-held']['sha256'])
        f=write(m.root/'held-selection.json',sel);m.register('selection-held','data',str(f),draft=True)
        hids=[i for i in ids if i not in ('anchors','selection')]+['anchors-held','selection-held'];E=snap(m,hids)
        q=A.proposal_record(E,diagnostic=True);self.assertEqual(q['status'],'HOLD_NO_FEASIBLE_AUTHORED_CANDIDATE')
        self.assertIsNone(q['rebuild']);self.assertFalse(q['production_eligible'])
        f=write(m.root/'held-proposal.json',q);m.register('held-proposal',A.PROPOSAL,str(f),parents=hids,draft=True)
        self.assertEqual(A.proposal_gate(ctx(m,'held-proposal'))[0]['verdict'],'NEEDS REVIEW')
        r=A.proof_record(snap(m,[*hids,'held-proposal']),diagnostic=True);self.assertEqual(r['status'],q['status']);self.assertIsNone(r['native'])
        f=write(m.root/'held-proof.json',r);m.register('held-proof',A.PROOF,str(f),parents=[*hids,'held-proposal'],draft=True)
        self.assertEqual(A.proof_gate(ctx(m,'held-proof'))[0]['verdict'],'NEEDS REVIEW')
if __name__=='__main__':unittest.main(verbosity=2)
