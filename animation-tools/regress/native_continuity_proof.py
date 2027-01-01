"""Two actual source/layout/motion/control scopes, metadata only."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R),str(R/'studio')]
import f6_continuity_directives as N
from world import native_continuity_proof as Q,actor_state as ACT,visibility_worker as VIS
from types import SimpleNamespace
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):N.Tests.setUpClass()
    @classmethod
    def tearDownClass(cls):N.Tests.tearDownClass()
    def test_two_native_intervals(self):
        import tempfile
        from manifest import Manifest
        from gateset import Ctx
        from plan import story
        from world import continuity_record as CR,motion3_air as AIR
        for p,s,m,c,l,B,u0 in N.Tests.controls:
            with tempfile.TemporaryDirectory() as tt:
                root=Path(tt).resolve();project={'name':'continuity-proof-fixture'}
                man=Manifest(root/'manifest.json',project=project['name'])
                def put(i,k,b,parents,guards=()):
                    f=root/(i+'.json');f.write_bytes(b if type(b) is bytes else Q.PW.canon(b));man.register(i,k,f.name,parents=parents,guard_parents=guards,draft=True)
                    return Ctx(R,project,f,m=man,id=i)
                put('source','story-source',p['source'],[])
                put('reading','story-reading',story.OfflineReader().read(p['source']),['source'])
                put('plan','plan-2',B[0],['source','reading'])
                wanted={q['sha256'] for q in m['skeletons'].values()}
                rigs={Q.PW.raw_sha(x.read_bytes()):x.read_bytes() for x in Path(N.Tests.tmp.name).glob('*.json')}
                rigs={k:b for k,b in rigs.items() if k in wanted}
                rig_ids=[]
                for j,(h,b) in enumerate(rigs.items()):
                    i='rig'+str(j);put(i,'skeleton',b,[]);rig_ids.append(i)
                put('stage','stage',B[1],['plan',*rig_ids]);put('motion','motion',B[2],['stage',*rig_ids]);put('camera','camera',c,['plan','stage','motion',*rig_ids])
                put('ledger',CR.LEDGER,B[3],['plan'])
                u=copy.deepcopy(u0);n=m['samples_n'];who=next(iter(l['actors']))
                u['air']=dict(source='independent synthetic rigid material fixture',scope=[dict(id='fixture-effect',kind='rigid',mode='rigid',anchor=None,source='synthetic material fixture',source_sha256='1'*64,fixture=True)],gravity_mps2=[0,-9.81,0],field=dict(source='synthetic calm sample field',samples=[dict(i=i,velocity_mps=[0,0,0]) for i in range(n)]),entities=[dict(id='fixture-effect',kind='rigid',mode='rigid',position_m=[10,0,0],material_source='synthetic material fixture')],coverage=[dict(id=x['id'],effects=['fixture-effect'] if x['id']==who else [],source='synthetic authored effect inventory',fixture=True,none_reason='rigid fixture asset has no moving hair, cloth or particles') for x in s['people']+s['things']+s['objects']])
                put('author',CR.AUTHOR,u,['plan','stage','ledger'])
                out=CR.compile_selected(man,R,project,['plan','stage','motion','ledger','author']);w=out['world'];self.assertFalse(out['holds']);self.assertEqual(w['status'],'NEEDS REVIEW',w['unresolved'])
                put('compile',CR.COMPILE,out,['plan','stage','motion','ledger','author'])
                put('ap','actor-state-plan',w['actor_state_plan'],['plan','stage','author'])
                v=VIS.derive(m,c,rigs);put('v','actor-visibility',v,['motion','camera',*rig_ids])
                t=ACT.compile_state(m,w['actor_state_plan'],v);put('at','actor-state-tracks',t,['plan','stage','motion','ap','v'])
                put('ar','air-roster',w['air_roster'],['plan','stage','author'])
                put('as','air-spec',w['air_spec'],['ar','stage'])
                put('aa','air-tracks',w['tracks']['air'],['motion','stage','ar','as'])
                native=['plan','stage','motion','ap','at','v','ar','as','aa']
                for i,k,parents,fn in [('sse',Q.SSE.KIND,['source','reading',*native],Q.SSE.derive),('pcw',Q.PCW.KIND,[*native,'camera'],Q.PCW.derive)]:
                    x=put(i,k,{},parents);put(i,k,fn(x),parents)
                f=Q.physical_execution(Ctx(R,project,man.file('sse'),m=man,id='sse'));self.assertFalse(any(x['verdict']=='FAIL' for x in f));self.assertEqual(f[-1]['verdict'],'NEEDS REVIEW')
                ids=['plan','stage','motion','camera','ledger','author','compile','ap','at','v','ar','as','aa','sse','pcw',*rig_ids]
                import os,json
                declared=dict(id='proof',kind=Q.KIND,path=Q.PATH)
                project['stages']=[dict(id='proof-stage',run=['{py}','world/continuity_record.py',Q.KIND],diagnostic=True,inputs=ids,makes=[declared])]
                folder=root/'.staging'/('fixture-'+str(os.getpid()))/'proof-1';folder.mkdir(parents=True)
                receipt=CR.stage_metadata(man,R,project,ids,[],folder,declared,mode=Q.KIND,code_only=False)
                self.assertFalse(receipt['production_eligible']);d=json.loads((folder/Q.PATH).read_text())
                q=d['actors'];self.assertEqual(set(q),set(l['actors']))
                x=put('proof',Q.KIND,d,ids)
                self.assertEqual([a['verdict'] for a in Q.gate(x)],['PASS','NEEDS REVIEW'])
                x=put('guarded',Q.KIND,d,[i for i in ids if i!='motion'],['motion'])
                self.assertEqual(Q.gate(x)[0]['verdict'],'FAIL')
                for who,x in q.items():
                    self.assertEqual(x['intervals'][0]['i'][0],0);self.assertEqual(x['terminal']['i'],m['samples_n']-1)
    def test_guard_only_and_presence_fault(self):
        p,s,m,c,l,B,u=N.Tests.controls[0];out,_=N.Tests().go(B,u)
        t=copy.deepcopy(out['world']['tracks']['actor'])
        v={'actors':{a:[dict(i=i) for i in range(m['samples_n'])] for a in l['actors']}}
        t['tracks'][0]['samples'][0]['present']=not t['tracks'][0]['samples'][0]['present']
        with self.assertRaisesRegex(ValueError,'presence contradiction'):Q.scope(p,m,l,t,v)
        kinds=list(Q.ROLES)+['skeleton'];m=SimpleNamespace(d={'artifacts':{k:{'kind':k} for k in kinds}})
        self.assertEqual(Q.roles(m,kinds)[0]['motion'],'motion')
        with self.assertRaises(ValueError):Q.roles(m,[k for k in kinds if k!='motion'])
if __name__=='__main__':unittest.main(verbosity=2)
