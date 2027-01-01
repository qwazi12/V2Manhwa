"""Exact synthetic source-supported geometry and native stage data; no media."""
import copy,tempfile,sys,unittest,os
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from f6_prop_carry import source
from motion import layout_author as LA,layout as ML,worker as W,approved_native as AN,stage as ST
from world import source_fixed_support as FS
import numpy as np

def kit(k,root):
    s,rig,p,l,w=source(k,root);who,obj=w['actor'],w['target'];top=l['supported_surfaces'];g=l['people'][who]['surface'];raw=W.canon(p)+b'\n';ss={l['people'][who]['skeleton']:Path(rig).read_bytes()}
    def region(c,s,r):
        x,z=map(float,c);d=.002
        return dict(surface=s,polygon_xz=[[x-d,z-d],[x+d,z-d],[x+d,z+d],[x-d,z+d]],role=r,source='synthetic independently specified finite source region')
    carry=l['requests'][w['carry']]['params']['carry_route'];dest=l['requests'][w['put_down']]['params']
    anchors={'entry':region(l['people'][who]['at'],g,'entry'),'placement':region(l['things'][obj]['at']['p'],top[w['source_support']]['id'],'prop placement'),'carry-goal':region(carry['goal_xz'],g,'carry goal'),'destination':region(dest['destination_xz'],top[w['destination_support']]['id'],'prop destination')}
    bindings={i:dict(copy.deepcopy(l['requests'][i]),source='synthetic authored fixture action') for i in (w['grip'],w['lift'],w['release'])}
    bindings[w['carry']]=dict(carry_goal_anchor='carry-goal',first_foot=carry['first_foot'],source='synthetic fixture reviewed route')
    bindings[w['put_down']]=dict(destination_anchor='destination',source='synthetic fixture reviewed destination')
    K=dict(format=LA.FORMAT,source='synthetic fixture measured reusable geometry only',clearance_m=.001,objects=l['objects'],surfaces={i:dict(v,source='synthetic measured floor') for i,v in l['surfaces'].items()},supported_surfaces=top,anchors=anchors,routes={},default_facing={'entry':{'bearing_deg':l['people'][who]['facing']}},action_bindings=bindings)
    Pr={obj:{a:l['things'][obj][a] for a in ('shape','mass')}}
    Pr[obj]['source']='synthetic measured source prop only'
    Pr.update({i:dict(fixed_support=v['id'],source='synthetic fixed source role') for i,v in top.items()})
    return raw,K,ss,{who:next(iter(ss))},Pr,p,l,w

def compile(raw,K,ss,bindings,Pr):
    kr=W.canon(K)+b'\n'
    return LA.compile(raw,kr,pins={'plan':W.sha(raw),'kit':W.sha(kr)},skeletons=ss,rig_bindings=bindings,prop_assets=Pr)
class Tests(unittest.TestCase):
    def test_two_actual_source_supported_stages(self):
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                raw,K,ss,b,Pr,p,l,w=kit(k,Path(t));C,L,r=compile(raw,K,ss,b,Pr)
                self.assertEqual(ML.generate(raw,C,ss),L);S=AN.stage_scope(p,L);proof=FS.derive(p,S)
                self.assertEqual(set(proof['fixed']),{w['source_support'],w['destination_support']});self.assertEqual(proof['movable'],[w['target']])
                self.assertTrue(np.allclose(L['layout']['things'][w['target']]['at']['p'],l['things'][w['target']]['at']['p'],atol=1e-7))
                self.assertFalse(r['production_eligible'])
                from motion import action_envelope as AE
                from plan import story
                envelope=AE.roster(p,story.OfflineReader().read(p['source']),S)
                self.assertFalse(envelope['issues']);self.assertFalse(envelope['production_ready']);self.assertEqual(len(envelope['actions']),len(p['actions']))
                self.assertTrue(all(q['ordinary_status']=='CONDITIONAL_EXACT_REQUEST' for q in envelope['actions']),envelope)
                for fault in ('hand','phase','target'):
                    bad=copy.deepcopy(S);z=next(q for q in bad['requests'] if q['id']==w['carry'])
                    if fault=='hand':z['part']='R' if z['part']=='L' else 'L'
                    elif fault=='phase':z['phases']['start'][1]+=1
                    else:z['target']['thing']='foreign'
                    q=next(x for x in AE.roster(p,story.OfflineReader().read(p['source']),bad)['actions'] if x['action']==w['carry'])
                    self.assertEqual(q['ordinary_status'],'BLOCKED_REQUEST_BINDING',(fault,q))
    def test_foreign_support_wrong_destination_and_manual_coordinates_refused(self):
        with tempfile.TemporaryDirectory() as t:
            raw,K,ss,b,Pr,p,l,w=kit(0,Path(t))
            for fault in ('foreign','missing','wrong','manual'):
                q=copy.deepcopy(K)
                if fault=='foreign':q['supported_surfaces']['other']=q['supported_surfaces'][w['source_support']]
                elif fault=='missing':q['supported_surfaces'].pop(w['destination_support'])
                elif fault=='wrong':q['action_bindings'][w['put_down']]['destination_anchor']='placement'
                else:q['action_bindings'][w['carry']]['params']=l['requests'][w['carry']]['params']
                with self.assertRaises(ValueError,msg=fault):compile(raw,q,ss,b,Pr)

    @unittest.skipUnless(os.environ.get('STUDIO_ADAPTIVE_NATIVE_NUMERIC')=='1','explicit full 2400-tick numerical F3 replay (no media)')
    def test_actual_native_solver_and_independent_f3_preserve_holds(self):
        from motion import solve
        from gates import temporal,support,grasp
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for k in (0,1):
                raw,K,ss,b,Pr,p,l,w=kit(k,root);C,L,r=compile(raw,K,ss,b,Pr);S=AN.stage_scope(p,L);paths={}
                for key,v in ss.items():
                    f=root/(key+'.json');f.write_bytes(v);paths[key]=f
                # The real solver fills every joint/transform. Run the
                # independent temporal/support/grasp gates once, without
                # duplicating the expensive full-native replay in solve().
                solver=solve.Solver(S,paths);solver.stage_sha=solve.stage_sha(S);M=solver.run()
                self.assertIsNotNone(M,solver.refused)
                failures=[q for G in (temporal,support,grasp) for q in G.check(M,base=root) if q['verdict']=='FAIL']
                self.assertFalse(failures,failures)
                fields={q['field'] for q in M['unknown']}
                self.assertTrue(any(f.endswith('material_wrench') for f in fields))
                self.assertTrue(any(f.endswith('load_calibration') for f in fields))
                self.assertTrue(any(q['field'].endswith('supported_pickup_torso_settle') for q in M['declared']))
                self.assertTrue(M['solver']['diagnostic_only'])
                actor=w['actor'];side=w['hand'][0];scope=M['solver']['measures'][actor]['supported_hand_paths'][0]
                self.assertEqual(scope['withdraw_window'],next(q for q in S['requests'] if q['id']==w['release'])['phases']['withdraw'])
                release=next(q for q in M['things'][w['target']]['events'] if q['kind']=='grasp_released')
                self.assertEqual(release['i'],p['timing']['actions'][w['release']]['effect']*10)
                ii,jj=scope['withdraw_window'];trace=solver.people[actor].J[:,solve.SK.JOINTS.index(side+'middle4')]
                accel=np.linalg.norm(np.diff(trace,n=2,axis=0),axis=1)*solver.hz**2
                self.assertLessEqual(float(accel[ii-1:jj].max()),solve.LIMITS['accel'])
                self.assertEqual(solve.LIMITS['accel'],480.)
                if k==1:self.assertEqual(scope['modes']['withdraw']['kind'],'continuous_waypoint')
    def test_registered_independent_source_review_then_stage(self):
        from motion import layout_approved as A
        from manifest import Manifest
        from gateset import Ctx
        from studio import native_gates as NG
        from unittest.mock import patch
        import keys,os
        # Fixture-only mocked upstream art/rig witness; actual temporary
        # owner and distinct reviewer signatures over every exact geometry leaf.
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                base=Path(t).resolve();h=base/'project';h.mkdir()
                raw,K,ss,b,Pr,p,l,w=kit(k,base);trust,sign=keys.make(base/'keys',{'fixture-owner':'owner','fixture-reviewer':'reviewer'})
                project={'name':'fixture-supported-adaptive','stages':[]};m=Manifest(h/'manifest.json',project=project['name'],trust=trust)
                def put(i,kind,d,parents=(),guards=()):
                    f=h/(i+'.json');f.write_bytes(d if type(d) is bytes else W.canon(d)+b'\n');m.register(i,kind,f.name,parents=parents,guard_parents=guards);return Ctx(R,project,f,m=m,id=i)
                put('story','story-source',p['source']);put('plan','plan-2',raw,['story']);put('src-record','original-story-source-record',{},['story','plan'])
                rigs=[];arts=[]
                for key,r in ss.items():
                    put('rig-'+key,'skeleton',r);rigs.append('rig-'+key);put('art-'+key,'articulation',{},['rig-'+key]);arts.append('art-'+key)
                # Geometry-only fixture; actor/source identity has distinct
                # registered controls in f_adopted_actor_binding.
                put('fixture-design-jobs','design-job-set',{});adoptions=[]
                for key in ss:
                    i='fixture-adoption-'+key;put(i,'candidate-design-adoption',{});adoptions.append(i)
                B=dict(format=A.LR.FORMAT,bindings=b,rig_sha256={key:W.sha(r) for key,r in ss.items()});Pr=dict(format='metric-prop-geometry-1',props=Pr)
                values={};claims=[]
                for role,d in [('kit',K),('bindings',B),('props',Pr)]:
                    for path,v in A.leaves(d):
                        key=role+path;values[key]=v;claims.append(dict(role=role,path=path,calibration='calibration',measurement=key))
                u=p['source']['units'][0]
                cal=dict(format=A.CAL,origin='disposable synthetic metric fixture only',basis='rh-yup-m',units=W.UNITS,source_unit=u['id'],quote=u['text'],span=[0,len(u['text'])],method='surveyed-metric',values=values)
                for i,d in [('kit',K),('bindings',B),('props',Pr),('claims',dict(format=A.CLAIMS,fields=claims)),('calibration',cal)]:put(i,'data',d)
                m.source('disposable fixture source only',True,sign['fixture-owner'])
                def stage(module,mode,i,selected,guards):
                    out=module.declaration(mode,i);q=dict(id=i+'-stage',run=['{py}',module.WORKER,mode],inputs=selected,guard_inputs=guards,makes=[out]);project['stages'].append(q)
                    folder=h/'.staging'/('fixture-'+str(os.getpid()))/(i+'-1');folder.mkdir(parents=True)
                    module.stage_metadata(m,R,project,selected,guards,folder,out,mode=mode,code_only=False)
                    return put(i,out['kind'],(folder/out['path']).read_bytes(),selected,guards)
                with patch.object(A.PC,'approved'),patch.object(A,'rig_guard'),patch.object(A,'current_actor_bindings',return_value=[]):
                    ctx=stage(A,A.REVIEW,'review',['story','plan','src-record','kit','bindings','props','claims','calibration','fixture-design-jobs',*adoptions,*rigs],arts);d=A.CEL.read(ctx.file)
                    for gate,rule,who in [(A.OWNER,A.OWNER_RULE,'fixture-owner'),(A.REVIEWER,A.SRC_RULE,'fixture-reviewer')]:
                        m.record('review',gate,'PASS',A.decision(gate,d),rule,by=sign[who])
                    stage(A,A.CONSTRAINT,'constraints',['plan','review',*rigs],arts)
                    lctx=stage(A,A.LAYOUT,'layout',['plan','constraints',*rigs],arts);self.assertEqual(NG.layout(lctx)[0]['verdict'],'PASS',NG.layout(lctx))
                    sctx=stage(AN,AN.STAGE,'stage',['plan','layout'],[]);self.assertEqual(NG.stage(sctx)[0]['verdict'],'PASS',NG.stage(sctx))
                    self.assertEqual(set(FS.derive(p,A.CEL.read(sctx.file))['fixed']),{w['source_support'],w['destination_support']})
                    self.assertNotIn('motion',m.d['artifacts'])

if __name__=='__main__':unittest.main(verbosity=2)
