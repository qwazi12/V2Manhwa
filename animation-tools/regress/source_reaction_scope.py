"""Exact native source reaction work: original numerical data only."""
import copy,sys,tempfile,unittest,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import source_reaction_scope as R,actor_perception as AP,actor_state as ACT,visibility_worker as VIS,continuity_directives as CD,plan_world as PW
from regress.source_performance import source,intent,SP
from regress import actor_perception as F
from plan import continuity_obligations as CO,planner as PP,schema as X
from motion import worker as W
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();root=Path(cls.tmp.name).resolve();cls.controls=[];cls.cameras=[]
        cases=[('In a station, a courier nods to a guard.',dict(courier=('small',-1,0,90),guard=('tall',1,0,270))),
            ('In a hall, a clerk looks at a customer.',dict(clerk=('small',-1,0,90),customer=('tall',1,0,90))),
            ('In a hall, a visitor waits. A clerk looks at a customer.',dict(visitor=('tall',0,0,0),clerk=('small',-1,0,90),customer=('tall',1,0,270)))]
        from f5_generality import contract
        from f6_motion import S,numeric_skeleton
        from motion import stage as ST,layout as L
        for j,(txt,actors) in enumerate(cases):
            h=root/str(j);h.mkdir();paths={k:numeric_skeleton(h,k) for k in ('small','tall')}
            src,reading,p=source(txt);raw,ct,ss=contract(p,dict(text=txt,actors=actors,props={}),paths)
            s=ST.from_plan(p,L.generate(raw,ct,ss)['layout']);assert not ST.problems(s)
            m,c,why=S.solve_bundle(s,paths,width=160,height=120);assert m is not None,why
            rigs={W.sha(Path(v).read_bytes()):Path(v).read_bytes() for v in paths.values()};req=SP.obligations(p,src,reading,intent(None,'wordless'))
            ledger=CO.derive(p);end=m['samples_n']-1;B=[PW.canon(x) for x in (p,s,m,ledger)]
            u=dict(format=CD.FORMAT,plan_sha256=CD.digest(B[0]),stage_sha256=CD.digest(B[1]),ledger_sha256=CD.digest(B[3]),actors={},props={},air=None)
            for who,(_,x,z,yaw) in actors.items():
                u['actors'][who]=[dict(i=[0,end],condition='healthy',breathing=True,source='independent synthetic exact actor state fixture',fallback_attention=dict(kind='point',point_m=[x+5*math.sin(math.radians(yaw)),1.45,z+5*math.cos(math.radians(yaw))]),idle_intent='waits in the current world location',still_reason='fixture quiet stance; measured physiology required')]
            raw=PW.canon(u);pins={k:CD.digest(v) for k,v in zip(('plan','stage','motion','ledger','author'),[*B,raw])};d=CD.compile(*B,raw,pins,diagnostic=True)
            ap=d['world']['actor_state_plan'];assert ap is not None,d['holds']
            v=VIS.derive(m,c,rigs);t=ACT.compile_state(m,ap,v)
            cls.controls.append((src,reading,intent(None,'wordless'),p,req,s,m,ap,t,v,rigs));cls.cameras.append(c)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_actual_native_directed_work_rosters(self):
        for k,args in enumerate(self.controls):
            d=R.derive_numeric(*args)
            self.assertTrue(d['no_reaction_owed']);self.assertFalse(d['reactions']);self.assertEqual(len(d['directed']),1)
            self.assertFalse(d['actual_perception_approved']);self.assertFalse(d['actual_visual_audio_approved']);self.assertFalse(d['production_release'])
            q=d['directed'][0];self.assertTrue(q['visual_review_owed']);self.assertFalse(q['perception_approved']);self.assertEqual(q['native_body']['status'],'NATIVE_REQUEST_AND_ACTUAL_STATE')
            self.assertEqual(q['geometry']['i'][0],q['geometry']['runs'][0]['i'][0]);self.assertEqual(q['geometry']['i'][1],q['geometry']['runs'][-1]['i'][1])
            if k<2:self.assertFalse(d['holds'])
            else:
                self.assertTrue(d['holds']);self.assertIn('AMBIGUOUS_PROXY_OBSTRUCTION',{r['state']['centre_ray'] for r in q['geometry']['runs']})
                self.assertTrue(any('visitor/' in x for r in q['geometry']['runs'] for x in r['state']['possible_obstructions']))
            print('exact source relative work',q['id'],d['holds'],flush=True)
    def test_actual_registered_source_work_and_guard_only_refused(self):
        import os
        from unittest.mock import patch
        from manifest import Manifest
        import gateset as GS,keys
        from gateset import Ctx
        for ix,args in enumerate(self.controls):
            src,reading,intent0,p,req,s,m,ap,t,v,rigs=args
            with tempfile.TemporaryDirectory() as tt:
                base=Path(tt).resolve();root=base/'project';root.mkdir()
                trust,people=keys.make(base/'keys',{'owner':'owner'})
                man=Manifest(root/'manifest.json',project='reaction-fixture',trust=trust);project={'name':man.project,'stages':[]}
                def put(i,k,d,parents=(),guards=()):
                    f=root/(i+'.json');f.write_bytes(d if isinstance(d,bytes) else W.canon(d)+b'\n');man.register(i,k,f.name,parents=parents,guard_parents=guards,draft=False)
                    return Ctx(ROOT,project,f,m=man,id=i)
                put('source','story-source',src);put('reader','story-reading',reading,['source']);put('intent','audio-intent',intent0)
                put('plan','plan-2',p,['source','reader'])
                ri=[]
                for j,(h,raw) in enumerate(rigs.items()):
                    i='rig'+str(j);put(i,'skeleton',raw);ri.append(i)
                put('stage','stage',s,['plan']);put('motion','motion',m,['plan','stage',*ri]);put('camera','camera',self.cameras[ix],['plan','stage','motion',*ri])
                put('actor-plan','actor-state-plan',ap,['plan','stage','motion'])
                put('visibility','actor-visibility',v,['motion','camera',*ri]);put('tracks','actor-state-tracks',t,['plan','stage','motion','actor-plan','visibility'])
                code=root/'exact-worker-dependency.py';code.write_text('# inert fixture auto-pinned implementation dependency; never executed\n');man.register('fixture-code','code',code.name)
                man.source('disposable numeric reaction fixtures, NO actual native/art approval',True,people['owner'])
                base_ids=['plan','source','reader','intent']
                def stage(module,mode,i,ids,guards=(),declared_guards=None):
                    o=module.declaration(mode,i) if module is SP else module.declaration(i)
                    project['stages'].append(dict(id=i+'-stage',run=['{py}',module.WORKER,mode],inputs=ids,guard_inputs=list(guards if declared_guards is None else declared_guards),makes=[o]))
                    folder=root/'.staging'/('reaction-fixture-'+str(os.getpid()))/(i+'-1');folder.mkdir(parents=True)
                    module.stage_metadata(man,ROOT,project,ids,list(guards),folder,o,code_only=False,**({'mode':mode} if module is SP else {}))
                    return put(i,o['kind'],(folder/o['path']).read_bytes(),ids,guards)
                # Actual source requirement worker and actual source gate,
                # with unrelated existing art/physical upstream standing
                # mocked only inside this disposable numeric fixture.
                with patch.object(R.PC,'approved'):
                    q=stage(SP,SP.KIND,'requirements',base_ids)
                    pp={'gates':{SP.KIND:{'source-performance':SP.RULES}}}
                    self.assertEqual(GS.run_gates(man,'requirements',pp,q),{'source-performance':'PASS'})
                    ids=[*base_ids,'requirements','stage','motion','actor-plan','visibility','tracks',*ri]
                    q=stage(R,R.MODE,'reaction',ids,['fixture-code'],declared_guards=[])
                    rows=R.gate(q);self.assertEqual([x['verdict'] for x in rows],['PASS','PASS' if ix<2 else 'NEEDS REVIEW'],rows)
                    if ix==2:self.assertTrue(rows[-1]['missing_units']);self.assertEqual(rows[-1]['evidence']['kind'],'declared')
                    got=W.exact_json(q.file.read_bytes(),'reaction fixture result');self.assertFalse(got['production_release'])
                    # Guard-only world track cannot substitute actual selected.
                    bad=[i for i in ids if i!='tracks']
                    with self.assertRaises(ValueError):stage(R,R.MODE,'guard-only',bad,['tracks'])
                    self.assertNotIn('guard-only',man.d['artifacts'])
                    d=copy.deepcopy(got);d['directed']=[]
                    q=put('reaction','source-reaction-scope',d,ids,['fixture-code'])
                    self.assertEqual(R.gate(q)[0]['verdict'],'FAIL')
                GS.reset_witness(man)
    def test_missing_and_foreign_response_scope(self):
        for args in self.controls:
            for index in (4,6,8,10):
                q=list(copy.deepcopy(args))
                if index==4:q[index]['events'][0]['actor']='foreign'
                elif index==6:q[index]['samples'][0]['actors'].pop(next(iter(q[index]['skeletons'])))
                elif index==8:q[index]['tracks'][0]['samples'][0]['present']=False
                else:q[index]={}
                with self.subTest(index=index),self.assertRaises(ValueError):R.derive_numeric(*q)
        src,r,p=source('In a garden, a sailor waits. The wind gusts. The sailor looks.');req=SP.obligations(p,src,r,intent(None,'wordless'))
        d=R.obligations(p,r,req);self.assertTrue(d);self.assertEqual(d[0]['origin'],'world')
        for fault in ('missing','duplicate','foreign','late'):
            z=copy.deepcopy(p)
            if fault=='missing':z['reactions']=[]
            elif fault=='duplicate':z['reactions'].append(copy.deepcopy(z['reactions'][0]))
            elif fault=='foreign':z['reactions'][0]['actor']='foreign'
            else:
                a=z['reactions'][0]['by'];z['timing']['actions'][a]['f']=[0,1]
            with self.subTest(fault=fault),self.assertRaises(ValueError):R.obligations(z,r,req)
    def test_explicit_no_reaction_and_unknown_source_response(self):
        for txt in ('In a room, a clerk waits.','In a garden, a sailor waits. The wind gusts. The sailor looks.'):
            src,r,p=source(txt);req=SP.obligations(p,src,r,intent(None,'wordless'))
            rows=R.obligations(p,r,req)
            if 'gusts' not in txt:self.assertEqual(rows,[]);continue
            self.assertTrue(rows and rows[0]['response'])
            # Timed source response is not an independently explicit cause.
            self.assertEqual(rows[0]['source_cause_relations'],[])
            z=copy.deepcopy(p);z['reactions'][0]['by']=None;z['reactions'][0]['none_because']='planner claims no reaction'
            q=R.obligations(z,r,req)[0];self.assertTrue(q['able_before_event'])
            # A conscious present actor with an authored no-response string
            # is not an independently source-proven inability.
            self.assertIsNone(R.inability(z,X.View(z),q,{}, {},1))
            # Actual grounded stage/native response is absent; exact source
            # work compiler must declare HOLD rather than invent reaction.
            self.assertEqual(R.native_body(p,{'requests':[]},{},rows[0],10)['status'],'HOLD')
if __name__=='__main__':unittest.main(verbosity=2)
