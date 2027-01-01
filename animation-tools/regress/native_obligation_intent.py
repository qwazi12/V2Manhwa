"""Unrelated actual numerical source and department plans; no media outputs."""
import sys,tempfile,unittest,copy,json,os
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'finish')]
from studio import native_obligation_intent as N
from finish import xsheet as XS,layerplan as LP,soundplan as SP
from f6_motion import numeric_skeleton,fixture,S
from motion import worker as W
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t=tempfile.TemporaryDirectory();cls.tmp=t;paths={k:numeric_skeleton(Path(t.name),k) for k in ('tall','small')};cls.cases=[]
        for k in range(2):
            p,l,stage=fixture(k);m,c,why=S.solve_bundle(stage,paths,width=160,height=120);assert m is not None,why
            rig={a:json.loads(Path(paths['tall' if k==0 else 'small']).read_text()) for a in m['skeletons']};mh=W.sha(W.canon(m));shots={'format':'shots-1','parents':{'plan':p['plan_sha256'],'motion':mh},'shots':[dict(id=s['id'],i=s['i']) for s in stage['shots']]}
            x=XS.build(m,shots,motion_sha=mh,source_plan=p);h=dict(motion=mh,camera=W.sha(W.canon(c)),xsheet=W.sha(W.canon(x)),skeletons={a:v['sha256'] for a,v in m['skeletons'].items()});pic=LP.build(m,c,x,rig,(160,120),hashes=h);sound=SP.build(m,shots,skeletons=rig,motion_sha=mh)
            docs=[p,m,x,pic,sound];pins={k:dict(id=k,kind=v,sha256=W.sha(W.canon(d))) for (k,v),d in zip(N.ROLES.items(),docs)};cls.cases.append([*docs,pins,[24,48,60]])
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_source_native_department_intents(self):
        for q in self.cases:
            d=N.derive_numeric(*q);self.assertFalse(d['production_release']);self.assertEqual(set(d['rates']),{'24','48','60'});self.assertEqual(d['coverage']['export']['fps'],24);self.assertEqual(len(d['coverage']['exposures']),sum(map(len,q[2]['drawings'].values())));self.assertEqual(len(d['coverage']['sound']),len(q[4]['cues'])+len(q[4]['slots']))
    def test_registered_intent_and_no_manual_override(self):
        from manifest import Manifest
        from gateset import Ctx
        import obligations as OB,keys
        from unittest.mock import patch
        from studio import gateset as GS
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp).resolve();trust,people=keys.make(home/'keys',{'owner':'owner'});base=home/'project';base.mkdir();m=Manifest(base/'manifest.json',project='intent-fixture',trust=trust)
            docs=self.cases[0];parents={'motion':['plan'],'exposure':['motion'],'picture':['motion','exposure'],'sound':['motion']}
            for (role,kind),doc in zip(N.ROLES.items(),docs):
                f=base/(role+'.json');f.write_bytes(W.canon(doc));m.register(role,kind,f.name,parents=parents.get(role,[]))
            # Exact automatic implementation guard shape, not a semantic source.
            code=base/'native-obligation-implementation.py';code.write_bytes((R/N.WORKER).read_bytes());gi='src:'+N.WORKER;m.register(gi,'code',code.name)
            m.source('disposable approved native numeric fixture',True,by=people['owner']);self.assertTrue(m.source_ok())
            selected=list(N.ROLES);project={'name':m.project,'fps':[24,48,60],'stages':[dict(run=['{py}',N.WORKER,N.KIND],inputs=selected,makes=[N.declaration('intent',scoped=True)])]}
            legacy=copy.deepcopy(project);legacy['stages'][0]['makes']=[N.declaration('intent')];self.assertEqual(N.exact_declared(legacy,'intent',selected),N.declaration('intent'))
            with patch.object(N.PC,'approved'):
                out=base/'.staging'/('test-'+str(os.getpid()))/'intent-1';out.mkdir(parents=True);r=N.stage_metadata(m,R,project,selected,[gi],out,N.declaration('intent',scoped=True),code_only=False)
                m.register('intent',N.KIND,str((out/N.declaration('intent',scoped=True)['path']).relative_to(base)),parents=selected,guard_parents=[gi])
                c=Ctx(R,project,m.file('intent'),m=m,id='intent');self.assertEqual(N.gate(c)[0]['verdict'],'PASS')
                self.assertFalse(r['production_release'])
                self.assertEqual(r['output']['path'],N.declaration('intent',scoped=True)['path'])
                from finish import production_cel_worker as CW
                live,ctx,rec=CW.selected_tree(m,R,project,selected,[gi]);self.assertRaises(ValueError,N.derive,live,ctx,rec,selected,['plan'])
                with self.assertRaisesRegex(ValueError,'exact declared coordinator'):N.exact_declared(dict(project,stages=[]),'intent',selected)
                with self.assertRaisesRegex(ValueError,'exact declared coordinator'):N.exact_declared(project,'intent',selected[:-1])
                with patch.object(GS,'witness_rows',return_value=[{'verdict':'PASS'}]):
                    # Since native-role selection was tightened, this intentionally
                    # incomplete unit fixture (no canonical plan declaration)
                    # must not publish a whole-film obligation roster merely
                    # from a mocked NOI witness. Manual coverage cannot rescue it.
                    z=OB.pack_from_run(m,project,R);self.assertFalse('export' in z);self.assertTrue(any('ambiguous canonical source-plan declarations' in f['detail'] for f in z['found']));self.assertNotIn('intent',{x['id'] for x in z['assets']})
                    y=OB.pack_from_run(m,dict(project,coverage='manual.json'),R);self.assertFalse('export' in y);self.assertTrue(any('ambiguous canonical source-plan declarations' in f['detail'] for f in y['found']))
                with patch.object(GS,'witness_rows',return_value=[]):self.assertNotIn('export',OB.pack_from_run(m,project,R))
            self.assertNotEqual(N.gate(Ctx(R,project,m.file('intent'),m=m,id='intent'))[0]['verdict'],'PASS')
    def test_scope_mutations(self):
        for q in self.cases:
            for attack in ('rate','time','source','actor','sound'):
                z=copy.deepcopy(q)
                if attack=='rate':z[3]['expected']['60'].pop()
                elif attack=='time':z[2]['rates']['48']['frames'][0]['i']=1
                elif attack=='source':z[2]['source_semantics']['source_plan_sha256']='0'*64
                elif attack=='actor':a=next(iter(z[2]['drawings']));z[2]['rates']['24']['frames'][0]['show'][a]='foreign'
                else:z[4]['motion']['sha256']='a'*64
                with self.assertRaises(ValueError):N.derive_numeric(*z)
if __name__=='__main__':unittest.main()
