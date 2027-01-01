"""Actual two source actor native numerical force models, disposable metadata.
The source body/pressure values are synthetic fixture controls, not actual
measurement evidence. Registered source review code is tested with temporary
isolated keys and explicit mocked upstream source/art standing only. No real
approval, pressure measurement, media or provider invocation.
"""
import copy,os,sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import grounded_jump_authority as SF
from f6_native_loaded_turn import body_model
from motion import grounded_jump_force as GJF,grounded_jump_authority as GJA,approved_native as AN,layout_approved as AAG,worker as W
from character import skeleton as SK
from gateset import Ctx
import gateset as GS,policy as PL,run as RUN
from studio import production_contract as PC
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.controls=[]
        for k in (0,1):
            f=SF.Tests('test_closed_native_production_roles');f.addCleanup=cls.addClassCleanup
            m,project,put,stage,ids,guards,sign,L,P,rawrig=f.fixture(k,motion=True)
            key=next(iter(L['layout']['people'].values()))['skeleton']
            S,rows=GJA.scope_rows(P,L,{key:rawrig});order=GJF.recipe(P,S,dict(stage_sha256=GJF.sha(S),jumps=rows))
            aid=next(iter(rows));q=order['jumps'][aid];who=q['actor'];bc=body_model(SK.Skeleton(W.exact_json(rawrig,key)),who,m.file('rig'))
            # Explicit synthetic fixture values; test only the independently
            # signed schema path using disposable nonproduction credentials.
            cal=dict(format=GJF.CAL,source_kind='INDEPENDENT_MEASURED',work_recipe_sha256=GJF.sha(order),actor=who,action=aid,rig_sha256=q['rig_sha256'],body_parcels=bc,sole_pressure_Pa={'L':250000.,'R':250000.},normal_capacity_N=q['normal_capacity_N'],ground_friction=.65,sole_contact_m={s:dict(max_gap_m=.006,max_compression_m=.001) for s in 'LR'})
            raw=[]
            for name,(unit,value) in GJF.fields(cal).items():
                d=dict(format=GJF.MEASURE,actor=who,action=aid,rig_sha256=q['rig_sha256'],field=name,unit=unit,value=value,instrument='DISPOSABLE synthetic numerical schema fixture, no actual measurement',source_identity='fixture-independent-lab')
                f=put('force-observation-'+name,'data',d);raw.append(f.id)
                if name=='body_parcels':cal['body_parcels']['evidence']=dict(kind='unverified-calibration',sha256=W.sha(f.file.read_bytes()))
            f=put('force-calibration','data',cal);raw.append(f.id)
            # All original force inputs registered before any derived source
            # review; temporary owner signature scope explicitly renewed now.
            m.source('DISPOSABLE fixture original source/force inputs only',True,sign['fixture-owner'])
            def force_stage(mode,i,selected,guards=(),diagnostic=False):
                o=GJF.declaration(mode,i);q=dict(id=i+'-stage',run=['{py}',GJF.WORKER,mode],inputs=selected,guard_inputs=list(guards),makes=[o],diagnostic=diagnostic);project['stages'].append(q)
                assert RUN.coordinator_mode(q)==mode
                if mode==GJF.WORK:assert RUN.articulation_guard_worker(q)==mode
                folder=m.root/'.staging'/('fixture-'+str(os.getpid()))/(i+'-1');folder.mkdir(parents=True)
                GJF.stage_metadata(m,R,project,selected,list(guards),folder,o,mode=mode,code_only=False)
                return put(i,o['kind'],(folder/o['path']).read_bytes(),selected,guards,draft=diagnostic)
            with patch.object(AAG.PC,'approved'),patch.object(AAG,'rig_guard'),patch.object(AAG,'layout',return_value=L):
                r=stage(GJA,GJA.REVIEW,'review',ids,guards);d=AAG.CEL.read(r.file)
                m.record('review',GJA.RG,'PASS',GJA.decision(GJA.RG,d),GJA.RR,by=sign['fixture-reviewer'])
                m.record('review',GJA.OG,'PASS',GJA.decision(GJA.OG,d),GJA.OR,by=sign['fixture-owner'])
                au=stage(GJA,GJA.KIND,'auth',[*ids,'review'],guards);assert GS.run_gates(m,'auth',PL.POLICY,au)[GJA.SG]=='PASS'
                st=stage(AN,AN.STAGE,'stage',['plan','layout','auth'],[])
                w=force_stage(GJF.WORK,'work',['plan','layout','stage','auth','rig'],['art']);assert GS.run_gates(m,'work',PL.POLICY,w)[GJF.W_GATE]=='PASS'
                rr=force_stage(GJF.REVIEW,'force-review',['work',*raw]);d=AAG.CEL.read(rr.file)
                assert GJF.gate(rr)[0]['verdict']=='PASS'
                # Same-owner-as-reviewer refused by exact reviewed successor.
                m.record('force-review',GJF.RG,'PASS',GJF.decision(GJF.RG,d),GJF.RR,by=sign['fixture-owner'])
                m.record('force-review',GJF.OG,'PASS',GJF.decision(GJF.OG,d),GJF.OR,by=sign['fixture-owner'])
                m.record('force-review',GJF.RG,'PASS',GJF.decision(GJF.RG,d),GJF.RR,by=sign['fixture-reviewer'])
                assert GS.run_gates(m,'force-review',PL.POLICY,rr)[GJF.R_GATE]=='PASS'
                assert m.verdict('force-review',GJF.RG,GJF.RR)['verdict']=='PASS' and m.verdict('force-review',GJF.OG,GJF.OR)['verdict']=='PASS'
                native=stage(AN,AN.MOTION,'motion',['plan','layout','stage','rig','sheet','art','segment-model'],[])
                status=GS.run_gates(m,'motion',PL.POLICY,native);assert status['bound']=='NEEDS REVIEW',status
                proof=force_stage(GJF.PROOF,'model-proof',['motion','work','force-review'],diagnostic=True)
                status=GS.run_gates(m,'model-proof',PL.POLICY,proof);out=AAG.CEL.read(proof.file)
                print('actual jump distributed body pressure model',k,status, 'numeric failures',len(out['report']['failures']),out['report']['failures'][:1],flush=True)
                cls.controls.append((m,project,put,sign,L,P,S,order,cal,raw,proof,out,status,rawrig))
    def test_two_actual_native_model_scopes(self):
        for m,project,put,sign,L,P,S,order,cal,raw,proof,out,status,rig in self.controls:
            report=out['report'];self.assertTrue(report['full_numeric_coverage']);self.assertFalse(report['pressure_measured']);self.assertFalse(report['physical_force_approved']);self.assertFalse(report['production_release']);self.assertTrue(m.d['artifacts']['model-proof']['draft'])
            q=next(iter(report['jumps'].values()));self.assertEqual(q['air_ticks']+q['ground_ticks'],q['native_i'][1]-q['native_i'][0]+1)
            self.assertEqual([v['i'] for v in q['rows']],list(range(q['native_i'][0],q['native_i'][1]+1)))
            self.assertEqual(status[GJF.P_GATE],'FAIL' if report['failures'] else 'NEEDS REVIEW')
            self.assertEqual(report['model_feasible'],not bool(report['failures']))
            self.assertTrue(all(v>0 for v in q['principal_inertia_min_kg_m2']))
            rows=m.verdict('model-proof',GJF.P_GATE,GJF.RULES)['evidence'];self.assertEqual(next(v for v in rows if v['rule']=='GJF-MODEL-01')['verdict'],'PASS')
            self.assertEqual(next(v for v in rows if v['rule']=='GJF-MODEL-02')['verdict'],'FAIL' if report['failures'] else 'PASS')
            self.assertTrue(next(v for v in rows if v['rule']=='GJF-MODEL-03')['missing_units'])
    def test_exact_source_measurement_and_model_faults(self):
        m,project,put,sign,L,P,S,order,cal,raw,proof,out,status,rawrig=self.controls[0]
        sk=SK.Skeleton(W.exact_json(rawrig,'rig'))
        for field,val in [('work_recipe_sha256','0'*64),('rig_sha256','0'*64),('ground_friction',2.),('sole_contact_m',{'L':{'max_gap_m':.02,'max_compression_m':.001},'R':{'max_gap_m':.02,'max_compression_m':.001}}),('normal_capacity_N',{'L':1.,'R':1.})]:
            q=copy.deepcopy(cal);q[field]=val
            with self.assertRaises(Exception,msg=field):GJF.validate(q,order,sk,measured=True)
        q=copy.deepcopy(cal);q['source_kind']='SYNTHETIC_NUMERIC'
        with self.assertRaises(Exception):GJF.validate(q,order,sk,measured=True)
        M=AAG.CEL.read(m.file('motion'));bad=copy.deepcopy(cal);bad['sole_pressure_Pa']={'L':1.,'R':1.}
        # Actual unchanged native movement with deliberately inadequate
        # pressure capacity has no model solution (not a fake PASS).
        report=GJF.numeric(S,M,order,{cal['action']:bad},m.root,measured=True);self.assertFalse(report['model_feasible']);self.assertTrue(report['full_numeric_coverage'])
        self.assertTrue(any('bilateral pressure-capacity' in q['reason'] for q in report['failures']))
        a=m.d['artifacts']['force-review'];d=AAG.CEL.read(m.file('force-review'))
        m.record('force-review',GJF.RG,'PASS',GJF.decision(GJF.RG,d),GJF.RR,by=sign['fixture-owner'])
        with patch.object(AAG.PC,'approved'),patch.object(AAG,'rig_guard'),patch.object(AAG,'layout',return_value=L):
            self.assertNotEqual(GJF.gate(proof)[0]['verdict'],'PASS')
class PureContactControl(unittest.TestCase):
    def test_distributed_contact_model_analytic_control(self):
        # A mathematically known static bilateral support exercise, NOT
        # a positive full source jump model or a measured pressure claim.
        from world import prop_calibration as WRENCH
        patches=[]
        for side,x in (('L',.15),('R',-.15)):
            v=[[x-.1,0.,-.1],[x-.1,0.,.1],[x+.1,0.,.1],[x+.1,0.,-.1]]
            patches.append(dict(group=side,vertices=v,normal=[0.,1.,0.],capacity_N=600.,pressure_Pa=100000.,mu=.65))
        a=WRENCH.distributed_wrench(patches,[0.,700.,0.],[0.,0.,0.],[0.,1.,0.])
        self.assertIsNotNone(a);self.assertAlmostEqual(sum(a['group_normal_N'].values()),700.);self.assertLessEqual(a['peak_pressure_Pa'],100000.)
        b=copy.deepcopy(patches)
        for x in b:x['pressure_Pa']=1.
        self.assertIsNone(WRENCH.distributed_wrench(b,[0.,700.,0.],[0.,0.,0.],[0.,1.,0.]))
        self.assertIsNone(WRENCH.distributed_wrench(patches,[0.,700.,0.],[10000.,0.,0.],[0.,1.,0.]))
if __name__=='__main__':unittest.main(verbosity=2)
