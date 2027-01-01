"""Actual registered diagnostic navigation/placement proposals, data-only."""
import copy,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from motion import navigation_worker as NW,navigation_record as NR,worker as W
from f6_prop_carry import source
from f6_route_layout import constraints
from f6_loaded_navigation import spec,detour
from f6_motion_worker import write,layout_doc,row,artifact,ENV
from manifest import Manifest
import gateset as GS,policy as PL

def project(root,k,mode,turn=False,wrong=False):
    _,rig,p,l,w=source(k,root);rig=Path(rig);pfile=write(root/'plan.json',p);lfile=write(root/'layout.json',layout_doc(p,pfile.read_bytes(),l));key=l['people'][w['actor']]['skeleton']
    if mode=='placement':
        a=l['people'][w['actor']]['at'];s=constraints(p,l,w,rig,[a]);g={f:s[f] for f in ('origin_region_xz','origin_points_xz','destination_region_xz','max_trials')}
    else:
        s=spec(p,l,w,rig)
        if turn:s=detour(s,l,w)
        g={f:s[f] for f in ('ground_surface','ground_clearance_m','corridors','excluded_regions','waypoints')}
        for f in ('corridors','excluded_regions','waypoints'):
            g[f]={k:{a:b for a,b in v.items() if a!='source'} for k,v in g[f].items()}
    common=dict(mode=mode,actor=w['actor'],carry=w['carry'],plan_sha256=W.sha(pfile.read_bytes()),layout_sha256=W.sha(lfile.read_bytes()),rig_sha256={key:W.sha(rig.read_bytes())})
    geo=dict(format=NW.GEOMETRY,authority=dict(source_class='synthetic-fixture',author_claim='independent numeric fixture author, unverified',review='OWNER_NOT_VERIFIED'),geometry=g,**common)
    gf=write(root/'geometry.json',geo)
    cf=write(root/'constraint.json',dict(format=NW.CONSTRAINT,geometry_sha256='0'*64 if wrong else W.sha(gf.read_bytes()),**common))
    P=dict(name='nav-diagnostic-'+mode+str(k)+str(turn),fps=[24,48,60],source=dict(origin='synthetic source numeric test only'),stages=[
        dict(id='sources',files=[str(pfile),str(lfile),str(rig),str(gf),str(cf),str(W.MODEL)],kind='data'),
        dict(id='proposal',needs=['sources'],diagnostic=True,timeout=600,run=['{py}','motion/navigation_worker.py','--inputs','{inputs}','--output','{stage}/proposal','--diagnostic'],makes=[dict(id='route-proposal',kind=NW.KIND,path='proposal/proposal.json')])])
    return write(root/'project.json',P),root/'out',P

def run(p,out):
    r=subprocess.run([sys.executable,str(R/'studio/run.py'),str(p),'--out',str(out)],cwd=R,env=ENV,capture_output=True,text=True,timeout=900)
    if not (out/'gate-report.json').is_file():raise AssertionError('runner did not report: '+r.stdout[-1500:]+r.stderr[-1500:])
    return r,json.loads((out/'gate-report.json').read_text()),json.loads((out/'manifest.json').read_text())

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name).resolve();c.runs=[]
        for i,(k,mode,turn) in enumerate(((0,'placement',False),(1,'placement',False),(0,'navigation',False),(1,'navigation',True))):
            h=c.root/str(i);h.mkdir();pf,out,P=project(h,k,mode,turn)
            proc,report,m=run(pf,out);print('runner',i,[(r['stage'],r['state'],r['gates']) for r in report['stages'] if r['stage']=='proposal'],flush=True)
            c.runs.append((pf,out,P,proc,report,m))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_runner_replays_native_and_hold(self):
        for i,(_,out,_,proc,rep,m) in enumerate(self.runs):
            rs=row(rep,'proposal');self.assertIn(rs['state'],('RAN','CURRENT'),(rs,proc.stdout[-1000:],proc.stderr[-1000:]))
            self.assertEqual(rs['gates']['route-proposal']['proposal'],'PASS',rs)
            self.assertTrue(m['artifacts']['route-proposal']['draft']);self.assertTrue(rep['release']['blocked'])
            a=artifact(out,m,'route-proposal');self.assertEqual(a['status'],('NATIVE_DRAFT','HOLD','NATIVE_DRAFT','HOLD_TURN_REQUIRED')[i])
            self.assertTrue(not a['production_eligible'] and not a['simulation_adopted'] and not a['original_layout_changed'])
            self.assertEqual(a['native_motion_sha256'] is not None,i in (0,2));self.assertEqual(a['proposed_layout'] is not None,i==0)
            self.assertEqual(a['authority']['review'],'OWNER_NOT_VERIFIED')
            self.assertFalse(any(x['kind'] in ('motion','metric-layout') for x in m['artifacts'].values()))
    def test_wrong_source_and_guard_refused(self):
        # A genuine wrong source selection must never publish a valid report.
        h=self.root/'wrong';h.mkdir();pf,out,P=project(h,1,'navigation',True,wrong=True);_,rep,m=run(pf,out)
        self.assertNotIn('route-proposal',m['artifacts']);self.assertIn(row(rep,'proposal')['state'],('FAILED','BLOCKED'))
        # The real registered successful source geometry cannot move from
        # selected DATA to ancestry-only guard; no replay on missing inputs.
        _,out,P,_,rep,_=self.runs[3];m=Manifest(out/'manifest.json',project=P['name']);a=m.d['artifacts']['route-proposal'];parents=[q['id'] for q in a['parents']];g=next(i for i in parents if i.endswith('geometry.json'))
        m.register('route-proposal',NW.KIND,a['path'],parents=[i for i in parents if i!=g],guard_parents=[g],draft=True)
        self.assertEqual(GS.run_gates(m,'route-proposal',PL.POLICY,GS.Ctx(R,P,m.file('route-proposal'),m=m,id='route-proposal'))['proposal'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
