"""Actual numerical source actor-state registered track witnesses. No media,
actual source approval, actual independent visual or physical enrollment."""
import copy,sys,tempfile,unittest,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress.source_performance import source
from regress.f5_generality import contract
from f6_motion import S,numeric_skeleton
from motion import stage as ST,layout as L,worker as W
from plan import continuity_obligations as CO
from world import plan_world as PW,continuity_directives as CD,actor_state as ACT,visibility_worker as VIS,state_gate as WG
from studio import native_actor_coverage as N
from manifest import Manifest
import gateset as GS,obligations as O,policy as PL,registry as REG,keys
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.reg=REG.Registry()
    def prepare(self,k):
        cases=[('In a station, a courier waits.',dict(courier=('small',0,0,0)),{}),('A clerk waits by a wooden counter in a room.',dict(clerk=('tall',0,0,0)),{'counter':(1,3,[.4,.8,.4])})];text,actors,props=cases[k]
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);base=Path(t.name).resolve();root=base/'project';root.mkdir();paths={r:numeric_skeleton(root,r) for r in {q[0] for q in actors.values()}};src,reading,p=source(text);from plan import planner; p=planner.make(src,reading=reading,seconds=3,delivery_rates=(24,48,60));raw,ct,ss=contract(p,dict(text=text,actors=actors,props=props),paths);s=ST.from_plan(p,L.generate(raw,ct,ss)['layout']);self.assertFalse(ST.problems(s));m,cam,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
        ledger=CO.derive(p);last=m['samples_n']-1;B=[PW.canon(x) for x in (p,s,m,ledger)];u=dict(format=CD.FORMAT,plan_sha256=CD.digest(B[0]),stage_sha256=CD.digest(B[1]),ledger_sha256=CD.digest(B[3]),actors={},props={q:dict(source='synthetic bounded static prop speed fixture',max_speed_mps=.1) for q in props},air=None)
        for actor,(_,x,z,yaw) in actors.items():u['actors'][actor]=[dict(i=[0,last],condition='healthy',breathing=True,source='synthetic exact actor authoring fixture',fallback_attention=dict(kind='point',point_m=[x+5*math.sin(math.radians(yaw)),1.45,z+5*math.cos(math.radians(yaw))]),idle_intent='waits in current world location',still_reason='fixture quiet stance; measured physiology still required')]
        raw=PW.canon(u);pins={k:CD.digest(v) for k,v in zip(('plan','stage','motion','ledger','author'),[*B,raw])};d=CD.compile(*B,raw,pins,diagnostic=True);ap=d['world']['actor_state_plan'];self.assertIsNotNone(ap,d['holds']);T=ACT.compile_state(m,ap)
        trust,people=keys.make(base/'keys',{'owner':'owner','reviewer':'reviewer'});rec=Manifest(root/'manifest.json',project='numeric-actor-coverage-fixture',trust=trust)
        def put(i,kind,data,parents=(),guards=(),path=None):
            f=root/(path or i+'.json');f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data if isinstance(data,bytes) else W.canon(data));rec.register(i,kind,str(f.relative_to(root)),parents=parents,guard_parents=guards)
        put('story','story-source',src);put('reading','story-reading',reading,['story']);put('plan','plan-2',p,['story','reading']);put('stage','stage',s,['plan']);rs=[]
        for v in m['skeletons'].values():
            z=Path(v['path']).name;rid=z.split('.')[0]
            if rid not in rs:rec.register(rid,'skeleton',z);rs.append(rid)
        put('motion','motion',m,['plan','stage',*rs]);put('actor-plan','actor-state-plan',ap,['plan','stage','motion']);ids=['plan','stage','motion','actor-plan'];out='actor-tracks/actor-state-tracks.json';put('actor-tracks','actor-state-tracks',T,ids,path=out)
        project=dict(name=rec.project,stages=[dict(id='actor-tracks',run=['{py}','world/track_worker.py','--inputs','{inputs}','--mode','actors','--output','{stage}/actor-tracks'],inputs=ids,makes=[dict(id='actor-tracks',kind='actor-state-tracks',path=out)])]);rec.source('disposable numeric actor track fixture only',True,people['owner']);policy={'gates':{'actor-state-tracks':{'actors':WG.RULES}}};c=GS.Ctx(ROOT,project,rec.file('actor-tracks'),m=rec,id='actor-tracks');v=GS.run_gates(rec,'actor-tracks',policy,c);self.assertEqual(v['actors'],'NEEDS REVIEW',rec.verdict('actor-tracks','actors',WG.RULES)['evidence']);self.addCleanup(GS.reset_witness,rec)
        pack=O.pack_from_run(rec,project,ROOT);g=O.generate({a:b for a,b in pack.items() if a!='found'},self.reg);fs=O.findings_from_run(rec,policy)
        return rec,project,pack,g,fs,policy,p,s,m,ap,T
    def test_actual_registered_two_source_world_tracks_exact_half_open(self):
        for k in (0,1):
            m,project,pack,g,fs,policy,p,s,M,B,T=self.prepare(k);a,b,c=N.current(m,project,pack,g,self.reg,policy,fs);self.assertTrue(b);self.assertTrue(c);n=M['samples_n'];self.assertTrue(all(('ACT-00',who) in b for who in M['skeletons']));self.assertTrue(all(('ACT-00',q['id']) in b for q in p['props']));self.assertIn(('ACT-00','actor-tracks'),b)
            self.assertTrue(all(f.get('native_range_encoding')=='half-open' for f in c.values()))
            r=O.reconcile(a,fs,self.reg,m.trust,m.ledger(),native_motion=(b,c));self.assertNotEqual(r['verdict'],'PASS')
            for who in [*M['skeletons'],*[q['id'] for q in p['props']]]:
                row=next(q for q in r['obligations'] if q['rule']=='ACT-00' and q['entity']==who);self.assertEqual(row['judged'],n);self.assertEqual(row['units'],set(range(n)));self.assertNotIn(n,row['units']);self.assertEqual(row['extra'],[])
            q=next(q for q in r['obligations'] if q['rule']=='WREC-ACTV' and q['entity']=='actor-tracks');self.assertEqual(q['state'],'NEEDS REVIEW');self.assertFalse(any(f['verdict']!='PASS' for f in c.values()))
            from grey3d.motion3_clock import MotionClock
            cl=MotionClock.from_motion(M)
            for rate in (24,48,60):self.assertNotIn(n-1,list(cl.full_export(rate)))
            print('actual native actor coverage',sorted(M['skeletons']),n,len(b),'visual hold',q['state'],flush=True)
    def test_exact_ranges_and_missing_witness_no_coverage(self):
        self.assertEqual(N.half_open([[0,721]],721),set(range(721)))
        for bad in ([[0,722]],[[0,721],[720,721]],[[720,720]],[[True,721]]):
            with self.assertRaises(ValueError):N.half_open(bad,721)
        m,project,pack,g,fs,policy,*_=self.prepare(0)
        for fault in ('changed-terminal','missing-range-encoding','foreign-event','missing-witness','guard-only'):
            q=copy.deepcopy(project);x=copy.deepcopy(fs)
            if fault=='changed-terminal':next(f for f in x if f['rule']=='ACT-00')['units']=[[0,99999]]
            elif fault=='missing-range-encoding':next(f for f in x if f['rule']=='ACT-00').pop('native_range_encoding')
            elif fault=='foreign-event':next(f for f in x if f['rule']=='ACT-00')['entity']='foreign'
            elif fault=='missing-witness':x=[]
            else:q['stages'][0]['inputs'].remove('actor-plan');q['stages'][0]['guard_inputs']=['actor-plan']
            _,b,c=N.current(m,q,pack,g,self.reg,policy,x);self.assertEqual((b,c),({},{}))
    def test_exact_read_source_event_scope_and_missing_native_link(self):
        # Actual independently parsed source plan; the native state rows in
        # this test are synthetic expectation controls, not measured response.
        from plan import schema as X,planner as PP
        _,_,P=source('In a garden, a sailor waits. The wind gusts. The sailor looks.');V=X.View(P);a,who,role,verbs,can=next(iter(PP.owes(V)));r=V.A[next(q['by'] for q in P['reactions'] if q['to']==a['id'] and q['actor']==who and q['role']==role)]
        self.assertEqual(a['role'],'told');self.assertEqual(r['role'],'told');scale=10;n=V.N*scale+1;lo,hi=V.T[a['id']]['f'];window=[(lo+X.REACTION)*scale,min(V.N,hi+X.ANSWER)*scale];eid='event-'+a['id'];resp=dict(actor=who,window=window,action=PW.VERB[r['verb']],behavior=PW.BEHAVIOR[r['verb']]);event=dict(id=eid,i=[lo*scale,hi*scale],source='plan action '+a['id']+' '+X.sha(a),responses=[resp]);B={'events':[event]}
        start=V.T[r['id']]['f'][0]*scale;stop=min(window[1]+1,V.T[r['id']]['f'][1]*scale);self.assertLess(start,stop)
        model=dict(life={who:[True]*n},states={who:[dict(action=resp['action'] if start<=k<stop else 'idle',responds_to=[eid] if start<=k<stop else []) for k in range(n)]})
        q=N.exact_response(P,B,model,n);self.assertEqual(q[eid,who]['units'],set(range(start,stop)))
        self.assertEqual(q[eid,who]['scope']['event_id'],eid)
        for fault in ('event','source','window','behavior','gap','onset'):
            b,z=copy.deepcopy(B),copy.deepcopy(model)
            if fault=='event':b['events'][0]['id']='foreign'
            elif fault=='source':b['events'][0]['source']='unbound source event'
            elif fault=='window':b['events'][0]['responses'][0]['window'][0]+=1
            elif fault=='behavior':b['events'][0]['responses'][0]['behavior']='ignore'
            elif fault=='gap':z['states'][who][(start+stop)//2]['responds_to']=[]
            else:z['states'][who][start]['responds_to']=[]
            self.assertEqual(N.exact_response(P,b,z,n),{},fault)
    def test_actual_numeric_reaction_metadata_not_inferred_from_words(self):
        from f6_actor_state import fixture,mark_event,run
        m,p=fixture();mark_event(m,p);f=next(q for q in run(m,p) if q['rule']=='ACT-03' and q['verdict']=='PASS');e=p['events'][0]
        self.assertEqual(f['reaction_scope'],dict(event_id=e['id'],event_i=e['i'],actor='hero',response=e['responses'][0]))
        p['events'][0]['responses']=[];p['cast'][0]['states'][1]['responds_to']=[];f=next(q for q in run(m,p) if q['rule']=='ACT-03' and q['verdict']=='FAIL');self.assertEqual(f['reaction_scope']['event_id'],e['id']);self.assertIsNone(f['reaction_scope']['response'])
if __name__=='__main__':unittest.main(verbosity=2)
