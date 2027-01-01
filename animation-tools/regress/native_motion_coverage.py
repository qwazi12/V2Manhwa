"""Actual numerical two-story native registered gate witnesses; no media,
real signers, source approval or visual readiness. Disposable fixture roots."""
import copy,sys,tempfile,unittest,collections
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from f6_motion import S,fixture,numeric_skeleton
from motion import worker as W,approved_native as AN
from studio import native_motion_coverage as NM
from manifest import Manifest
import gateset as GS,policy as PL,obligations as O,registry as REG,keys
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.reg=REG.Registry()
    def make(self,k):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);base=Path(tmp.name).resolve();root=base/'project';root.mkdir();paths={v:numeric_skeleton(root,v) for v in ('small','tall')};trust,people=keys.make(base/'keys',{'owner':'owner'});m=Manifest(root/'manifest.json',project='numeric-native-coverage-fixture',trust=trust);p,l,s=fixture(k);d,why=S.solve(s,paths);self.assertIsNotNone(d,why)
        def put(i,kind,doc,parents=(),guards=(),path=None):
            f=root/(path or i+'.json');f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(doc if isinstance(doc,bytes) else W.canon(doc));m.register(i,kind,str(f.relative_to(root)),parents=parents,guard_parents=guards)
        put('source','story-source',p['source']);put('plan','plan-2',p,['source']);put('stage','stage',s,['plan']);rs=[]
        for v in d['skeletons'].values():
            z=Path(v['path']).name;rid=z.split('.')[0];m.register(rid,'skeleton',z);rs.append(rid)
        selected=['plan','stage',*rs];decl=AN.declaration(AN.MOTION,'motion');put('motion','motion',d,selected,path=decl['path']);project=dict(name=m.project,stages=[dict(id='native-motion-stage',run=['{py}',AN.WORKER,AN.MOTION],inputs=selected,makes=[decl])]);m.source('disposable numerical scope only; no actual production authority',True,people['owner'])
        policy={'gates':{'motion':{g:PL.POLICY['gates']['motion'][g] for g in ('temporal','support','grasp')}}};c=GS.Ctx(R,project,m.file('motion'),m=m,id='motion');verdicts=GS.run_gates(m,'motion',policy,c);self.assertEqual(verdicts['temporal'],'PASS');self.assertEqual(verdicts['support'],'NEEDS REVIEW');self.assertEqual(verdicts['grasp'],'NOT APPLICABLE')
        self.addCleanup(GS.reset_witness,m);pack=O.pack_from_run(m,project,R);g=O.generate({a:b for a,b in pack.items() if a!='found'},self.reg);fs=O.findings_from_run(m,policy)
        return m,project,pack,g,fs,policy,p,s,d,rs
    def test_exact_actual_registered_scope_two_unrelated_native_stories(self):
        for k in (0,1):
            m,project,pack,g,fs,policy,p,s,d,rs=self.make(k);before=O.reconcile(g,fs,self.reg,m.trust,m.ledger());a,b,c,n=NM.current(m,project,pack,g,self.reg,policy,fs)
            self.assertTrue(b,b);self.assertTrue(c);self.assertTrue(n);actor=next(iter(d['skeletons']));self.assertTrue({('TMP-01','motion'),('TMP-01',actor),('TMP-03',actor),('TMP-11',actor)}<=set(b));self.assertTrue(any(rule=='SUP-01' for rule,_ in b));ground=NM.scope(p,s,d)['ground']
            from grey3d.motion3_clock import MotionClock
            clock=MotionClock.from_motion(d);self.assertEqual(clock.terminal_i,720)
            for rate in (24,48,60):
                native=list(clock.full_export(rate));self.assertEqual(len(native),rate*3);self.assertNotIn(clock.terminal_i,native)
            self.assertTrue(ground);self.assertTrue(all(('SUP-03','native-contact/'+i) in b for i in ground),set(ground)-{x[1].removeprefix('native-contact/') for x in b if x[0]=='SUP-03'})
            self.assertFalse(any(f.get('verdict')=='FAIL' or f.get('verdict')=='NEEDS REVIEW' for f in c.values()));self.assertFalse(any(x[0]=='SUP-05' for x in b));self.assertTrue(any(f['rule']=='SUP-11' and f['verdict']=='NEEDS REVIEW' for f in fs))
            after=O.reconcile(a,fs,self.reg,m.trust,m.ledger(),native_motion=(b,c));self.assertNotEqual(after['verdict'],'PASS')
            for rule,who in b:
                q=next(x for x in after['obligations'] if x['rule']==rule and x['entity']==who);self.assertEqual(q['judged'],q['required']);self.assertTrue(q['original_keys'])
            self.assertTrue(any(q['rule']=='SUP-05' and q['state']!='MET' for q in after['obligations']))
            for i in p['props']:
                self.assertEqual({e['kind'] for e in a['entities'] if e['id']==i['id']},{'prop'})
            unknown=lambda z:sum(q['code']=='UNREGISTERED ENTITY' and q['about'] in {x['group'] for x in ground.values()} for q in z['problems'])
            self.assertGreater(unknown(before),0);self.assertEqual(unknown(after),0)
            print('native physical scope',actor,len(ground),len(b),'native groups formerly unregistered',unknown(before),'now',unknown(after),flush=True)
    def test_missing_witness_path_foreign_scope_and_patch_identity(self):
        m,project,pack,g,fs,policy,p,s,d,rs=self.make(0)
        _,b,c,n=NM.current(m,project,pack,g,self.reg,policy,fs);self.assertTrue(b)
        for fault in ('missing-witness','foreign-group','omitted-patch','closed-route','guard-only'):
            x=copy.deepcopy(fs);q=copy.deepcopy(project)
            if fault=='missing-witness':x=[f for f in x if f['gate']!='temporal']
            elif fault=='foreign-group':next(f for f in x if f['rule']=='SUP-03')['entity']='foreign|surface'
            elif fault=='omitted-patch':next(f for f in x if f['rule']=='SUP-03').pop('native_contact_id')
            elif fault=='closed-route':q['stages']=[]
            else:q['stages'][0]['inputs'].remove(rs[0]);q['stages'][0]['guard_inputs']=rs
            a,b,c,n=NM.current(m,q,pack,g,self.reg,policy,x)
            if fault=='missing-witness':self.assertNotIn(('TMP-01','motion'),b)
            elif fault in ('foreign-group','omitted-patch'):self.assertFalse(any(rule=='SUP-03' for rule,who in b))
            else:self.assertEqual(b,{})
if __name__=='__main__':unittest.main(verbosity=2)
