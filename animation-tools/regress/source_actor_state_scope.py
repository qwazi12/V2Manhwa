"""Actual off-camera source/state controls; source-only causal-link controls."""
import copy,sys,tempfile,unittest,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from f6_motion import S,numeric_skeleton
from f5_generality import contract
from motion import stage as ST,layout as L,worker as W
from plan import planner,story,continuity_obligations as CO
from world import actor_state as ACT,plan_world as PW,continuity_directives as CD,state_gate as WG,visibility_worker as VIS
from manifest import Manifest
import gateset as GS
CASES=(
 ('A guard waits. A clerk nods. The clerk nods. The clerk waits.',{'guard':('tall',-2,0,0),'clerk':('small',2,1,0)}, {},'guard'),
 ('In a station, a sailor waits. A librarian looks at a clock. The sailor waits. The librarian waits.',{'sailor':('small',-2,0,0),'librarian':('tall',2,1,0)}, {'clock':(3,4,[.3,.8,.3])},'sailor'))
def author(p,s,m,actors,props):
    ledger=CO.derive(p);B=[PW.canon(x) for x in (p,s,m,ledger)];u=dict(format=CD.FORMAT,plan_sha256=CD.digest(B[0]),stage_sha256=CD.digest(B[1]),ledger_sha256=CD.digest(B[3]),actors={},props={q:dict(source='synthetic static prop',max_speed_mps=.1) for q in props},air=None)
    for who,(_,x,z,yaw) in actors.items():
        u['actors'][who]=[dict(i=[0,m['samples_n']-1],condition='healthy',breathing=True,source='independent synthetic metric actor authoring only',fallback_attention=dict(kind='point',point_m=[x+5*math.sin(math.radians(yaw)),1.45,z+5*math.cos(math.radians(yaw))]),idle_intent='waits in current world',still_reason='individual quiet stance')]
    b=PW.canon(u);pins={k:CD.digest(x) for k,x in zip(('plan','stage','motion','ledger','author'),[*B,b])}
    out=CD.compile(*B,b,pins,diagnostic=True);return ledger,out['world']['actor_state_plan'],out

class Tests(unittest.TestCase):
    def test_actual_two_offcamera_source_actor_state_gate(self):
        for k,(txt,actors,props,who) in enumerate(CASES):
            with tempfile.TemporaryDirectory() as td:
                root=Path(td).resolve();paths={key:numeric_skeleton(root,key) for key in ('small','tall')};p=planner.make(story.text_source(txt),delivery_rates=(24,48,60));raw,c,ss=contract(p,dict(actors=actors,props=props),paths)
                s=ST.from_plan(p,L.generate(raw,c,ss)['layout']);self.assertFalse(ST.problems(s));m,cam,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
                ledger,ap,out=author(p,s,m,actors,props);self.assertIsNotNone(ap,out['holds'])
                rigs={W.sha(Path(x).read_bytes()):Path(x).read_bytes() for x in paths.values()};v=VIS.derive(m,cam,rigs)
                x=[i for r in ledger['actors'][who] if r['present'] and not r['in_shot_intent'] and any(a['verb']=='wait' for a in r['activity']) for i in range(r['f'][0]*10,r['f'][1]*10) if v['actors'][who][i]['state']=='out']
                self.assertTrue(x,'actual source background actor must be geometrically off-camera')
                i=x[len(x)//2];self.assertNotIn(who,[r for q in s['shots'] if q['i'][0]<=i<q['i'][1] for r in q['subject']])
                man=Manifest(root/'manifest.json',project='numeric-offcamera-source')
                def put(i,kind,d,parents=()):
                    f=root/(i+'.json');f.write_bytes(W.canon(d));man.register(i,kind,f.name,parents=parents,draft=True)
                put('plan','plan-2',p);put('stage','stage',s,['plan']);rs=[]
                for name,path in paths.items():man.register('rig-'+name,'skeleton',Path(path).name,draft=True);rs.append('rig-'+name)
                put('motion','motion',m,['plan','stage',*rs]);put('camera','camera',cam,['plan','stage','motion',*rs]);put('vis','actor-visibility',v,['motion','camera',*rs])
                project={'name':man.project,'stages':[]};pol={'gates':{'actor-visibility':{'visibility':VIS.VERSION},'actor-state-tracks':{'actors':WG.RULES}}}
                c0=GS.Ctx(ROOT,project,man.file('vis'),m=man,id='vis');vv=GS.run_gates(man,'vis',pol,c0);self.assertTrue(vv['visibility'].startswith('NEEDS REVIEW'),vv)
                def evaluate(state):
                    put('ap','actor-state-plan',state,['plan','stage','motion'])
                    t=ACT.compile_state(m,state,v);put('tracks','actor-state-tracks',t,['plan','stage','motion','ap','vis'])
                    c=GS.Ctx(ROOT,project,man.file('tracks'),m=man,id='tracks');return WG.actors(c),t
                f,t=evaluate(ap);self.assertTrue(any(z['rule']=='WREC-ACT' and z['entity']==who and z['verdict']=='PASS' for z in f),f);self.assertFalse(any(z['verdict']=='FAIL' for z in f),f)
                for fault in ('wrong-action','false-unconscious'):
                    bad=copy.deepcopy(ap);q=next(z for z in bad['cast'] if z['id']==who);state=next(r for r in q['states'] if r['i'][0]<=i<=r['i'][1]);self.assertEqual(state['action'],'idle')
                    if fault=='wrong-action':
                        # Only the independently geometrically out-of-frame
                        # tick changes; all visible and other native states
                        # remain byte-for-byte equivalent.
                        lo,hi=state['i'];idx=q['states'].index(state);pieces=[]
                        if lo<i:pieces.append(dict(state,i=[lo,i-1],id=state['id']+'-before'))
                        pieces.append(dict(state,i=[i,i],id=state['id']+'-offscreen',action='watch'))
                        if i<hi:pieces.append(dict(state,i=[i+1,hi],id=state['id']+'-after'))
                        q['states'][idx:idx+1]=pieces
                    else:
                        for r in q['states']:r.update(condition='unconscious',conscious=False,breathing=False,attention={'kind':'none','reason':'fabricated unconscious actor'})
                    # Fully matching, rehashed actor plan/track on unchanged
                    # actual native movement and current geometry.
                    f,b=evaluate(bad);self.assertTrue(any(z['rule']=='WREC-ACT' and z['verdict']=='FAIL' and ('source action' in z['observed'] or 'source consciousness' in z['observed']) for z in f),f)
                    if fault=='wrong-action':
                        self.assertFalse(any(z['verdict']=='FAIL' for z in ACT.check(m,bad,b,v)))
                        self.assertTrue(any('at '+str(i) in z['observed'] for z in f if z['verdict']=='FAIL'),f)
                GS.reset_witness(man)
    def test_source_only_exact_event_link_ends_at_own_action_not_same_verb(self):
        for txt,who,target in (('In a station, a guard waits. The wind gusts. The guard looks at a clock. The guard looks at the clock.','guard','clock'),('In a garden, a sailor waits. The wind gusts. The sailor looks at a tree. The sailor looks at the tree.','sailor','tree')):
            p=planner.make(story.text_source(txt),delivery_rates=(24,48,60));self.assertFalse(p['unresolved']);a,b=[a for a in p['actions'] if a['verb']=='look'];r=p['reactions'][0];self.assertEqual(r['by'],a['id'])
            with tempfile.TemporaryDirectory() as td:
                from f5_generality import direct_layout
                s=ST.from_plan(p,direct_layout(p));self.assertTrue(s['unresolved'],'native gust pathway remains explicitly unproved')
                # Source-only logic: actual wind/response material remains
                # unavailable; no native motion is fabricated to prove it.
                end=s['samples_n']-1;D=dict(format=PW.FORMAT,plan_sha256=PW.raw_sha(PW.canon(p)),stage_sha256=PW.raw_sha(PW.canon(s)),actors={who:[dict(i=[0,end],condition='healthy',intent='independent source-state diagnostic',attention={'kind':'prop','prop':target},breathing=True,still_reason='source waits',source='synthetic authoring')]},props={target:dict(source='synthetic finite metric prop',max_speed_mps=.1)},air=None)
                data=[PW.canon(z) for z in (p,s,D)];out=PW.compile_world(*data,{k:PW.raw_sha(v) for k,v in zip(('plan','stage','directives'),data)},diagnostic=True)
                self.assertIsNone(out['actor_state_plan']);self.assertEqual(out['status'],'BLOCKED');self.assertTrue(out['production_blocking'])
                # Exact source action-ID linkage is exposed even while the
                # world stage is blocked. No actor state or native response
                # is claimed for the unsupported weather fixture.
                self.assertEqual(out['reaction_link_scope'][who],{a['id']:['event-'+r['to']]})
                self.assertNotIn(b['id'],out['reaction_link_scope'][who])
                self.assertTrue(any(q['lane']=='all' for q in out['unresolved']))
if __name__=='__main__':unittest.main(verbosity=2)
