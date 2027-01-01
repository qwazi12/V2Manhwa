"""Source-exact passive object on independently authored solid support.
Two unrelated source/layout/rig cases; numeric diagnosis only, no media.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.f5_generality import contract,rect
from regress.f6_motion import numeric_skeleton
from plan import planner,story
from motion import passive_support as PP,layout as L,stage as ST,solve as SOL
from world import source_fixed_support as FS
from gates import temporal as T,support as SUP,grasp as G
def fixture(root,k):
    text=('In a museum, a clock is on a shelf. A guard waits. The guard looks at the clock.' if k==0 else 'In a kitchen, a cup is on a counter. A cook waits. The cook looks at the cup.')
    p=planner.make(story.text_source(text),seconds=5,delivery_rates=(24,48,60));c=PP.claims(p)[0];t,s=c['target'],c['support'];w=p['characters'][0]['id'];key='tall' if k==0 else 'small';paths={key:numeric_skeleton(root,key)}
    x,z=(.2,2.6) if k==0 else (-.3,2.0);size=[.28,.32,.18] if k==0 else [.12,.16,.12];width,ht,depth=(1.3,.85,.75) if k==0 else (.95,.70,.90)
    case=dict(text=text,actors={w:(key,-.2 if k==0 else .3,0,0 if k==0 else -15)},props={t:(x,z,size),s:(x,z,[width,ht,depth])})
    raw,C,ss=contract(p,case,paths);floor=p['opening']['things'][s]['at'];top=s+'_bearing';lo=[-width/2,0.,-depth/2];hi=[width/2,ht,depth/2]
    q=dict(format=PP.FORMAT,plan_sha256=p['plan_sha256'],claim=c,floor_surface=floor,bounds_m=[lo,hi],top=dict(id=top,object=s,local=[[lo[0],ht,lo[2]],[lo[0],ht,hi[2]],[hi[0],ht,hi[2]],[hi[0],ht,lo[2]]],friction=dict(value=.7,source='explicit synthetic support surface calibration'),source='explicit independently authored synthetic finite support cuboid'),material=dict(id='wood' if k==0 else 'stone',source='synthetic material candidate only'),evidence=dict(kind='synthetic-fixture',sha256='d'*64,description='independent synthetic closed support cuboid and floor dimensions, no real structure approval'))
    C[PP.PARAM]={s:q};C['objects'].append(dict(id=s,static=True,p=[x,0.,z],q=[1.,0.,0.,0.]));C['props'][s]=dict(fixed_support=top,source='exact source fixed support; independently authored diagnostic box')
    C['anchors'].pop(s+'-region');C['anchors'][t+'-region']['surface']=top;C['anchors'][t+'-region']['polygon_xz']=rect(x,z,.06)
    return p,raw,C,ss,paths,c
class Tests(unittest.TestCase):
    def test_two_actual_passive_native_source_geometry(self):
        with tempfile.TemporaryDirectory() as td:
            for k in (0,1):
                h=Path(td).resolve()/str(k);h.mkdir();P,raw,C,ss,paths,c=fixture(h,k);obj,s=c['target'],c['support']
                from motion import layout_author as LA,worker as W
                kit_anchors=copy.deepcopy(C['anchors']);
                for a in C['actors'].values():kit_anchors[a['anchor']]['role']='actor placement'
                kit=dict(format=LA.FORMAT,source='independent synthetic reusable set geometry',clearance_m=C['clearance_m'],objects=C['objects'],surfaces=C['surfaces'],anchors=kit_anchors,routes=C['routes'],default_facing={v['anchor']:v['facing'] for v in C['actors'].values()},action_bindings={},passive_supports=C[PP.PARAM])
                prop_assets={i:{k:v for k,v in row.items() if k!='anchor'} for i,row in C['props'].items()}
                kr=W.canon(kit);_,auth,receipt=LA.compile(raw,kr,pins=dict(plan=W.sha(raw),kit=W.sha(kr)),skeletons=ss,rig_bindings={w:v['skeleton'] for w,v in C['actors'].items()},prop_assets=prop_assets)
                self.assertFalse(receipt['production_eligible']);self.assertEqual(auth['layout']['things'][obj]['at']['surface'],s+'_bearing')
                L0=L.generate(raw,C,ss);S=ST.from_plan(P,L0['layout']);self.assertFalse(ST.problems(S),ST.problems(S));M,why=SOL.solve(S,paths);self.assertIsNotNone(M,why)
                proof=M['solver']['passive_support_witness'];self.assertEqual(proof,PP.measure(S,M,h));self.assertEqual(proof[obj]['source_support'],s);self.assertFalse(proof[obj]['production_eligible'])
                roles=FS.derive(P,S);self.assertEqual(roles['fixed'][s]['relation_kind'],'passive-opening');self.assertTrue(FS.verify_native_supports(S,M,roles))
                for g in T.check,SUP.check,G.check:self.assertFalse([v for v in g(M,base=h) if v['verdict']=='FAIL'])
                self.assertEqual(len([x for x in M['surfaces'] if x['object']==s]),6);self.assertTrue(M['objects']);self.assertEqual(M['things'][obj]['grip_state'],[dict(i=[0,M['samples_n']-1],holder=None,hand=None,support=s+'_bearing')]);print('actual passive native support',k,obj,s,proof[obj]['base_world_m'][0],flush=True)
                for field,value in [('floor_surface','foreign'),('plan_sha256','0'*64),('material',dict(id='unknown',source='fixture')),('bounds_m',[[0,0,0],[.01,.01,.01]])]:
                    x=copy.deepcopy(C);x[PP.PARAM][s][field]=value
                    with self.assertRaises(ValueError):L.generate(raw,x,ss)
                x=copy.deepcopy(C);x.pop(PP.PARAM)
                with self.assertRaisesRegex(ValueError,'PASSIVE_SOURCE_SUPPORT_GEOMETRY_HOLD'):L.generate(raw,x,ss)
                x=copy.deepcopy(L0['layout']);x['things'][obj]['at']['surface']=P['opening']['things'][s]['at'];v,why=SOL.solve(ST.from_plan(P,x),paths);self.assertIsNone(v)
                x=copy.deepcopy(M);next(v for v in x['objects'] if v['id']==obj)['transforms'][0]['p'][1]+=.02
                with self.assertRaises(ValueError):PP.native_geometry(S,x)
                x=copy.deepcopy(M);next(v for v in x['surfaces'] if v['id']==obj+'_top')['local'][0][1]+=.02
                with self.assertRaises(ValueError):PP.native_geometry(S,x)
                x=copy.deepcopy(M);x['surfaces']=[v for v in x['surfaces'] if v['id']!=s+'_bearing_wall_0']
                with self.assertRaises(ValueError):PP.native_geometry(S,x)
    def test_registered_independent_two_source_proofs(self):
        import json,subprocess
        from regress.f6_terminal_route import write,snap,ctx
        from regress.f6_motion_worker import ENV
        from manifest import Manifest
        from motion import passive_support_record as R,worker as W
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()
            for k in (0,1):
                h=root/str(k);h.mkdir();P,raw,C,ss,paths,c=fixture(h,k);lay=L.generate(raw,C,ss);S=ST.from_plan(P,lay['layout']);M,why=SOL.solve(S,paths);self.assertIsNotNone(M,why)
                m=Manifest(h/'manifest.json',project='passive-fixture-'+str(k));pp=h/'plan.json';pp.write_bytes(raw);lp=write(h/'layout.json',lay);sp=write(h/'stage.json',S);mp=write(h/'motion.json',M)
                for i,kind,f,parents in (('plan','plan-2',pp,()),('layout','metric-layout',lp,('plan',)),('stage','stage',sp,('plan','layout'))):m.register(i,kind,str(f),parents=parents,draft=True)
                rigs=[]
                for key,f in paths.items():i='rig-'+key;m.register(i,'skeleton',str(f),draft=True);rigs.append(i)
                m.register('model','data',str(W.MODEL),draft=True);sem=['plan','layout','stage',*rigs,'model','motion'];m.register('motion','motion',str(mp),parents=sem[:-1],draft=True)
                code=['src:'+x for x in R.CODE];m.register_source_batch([(i,'code',str(ROOT/v)) for i,v in zip(code,R.CODE)])
                E=snap(m,sem+code);fp=write(h/'snapshot.json',E);attempt=h/'proof-attempt';proc=subprocess.run([sys.executable,'-I',str(ROOT/'motion/passive_support_record.py'),'--inputs',str(fp),'--output',str(attempt),'--diagnostic'],cwd=ROOT,env=ENV,capture_output=True,text=True,timeout=120);self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
                file=attempt/'proof.json';q=json.loads(file.read_bytes());m.register('proof',R.KIND,str(file),parents=sem+code,draft=True);self.assertEqual(R.gate(ctx(m,'proof'))[0]['verdict'],'PASS');self.assertFalse(q['production_eligible']);self.assertEqual(q['original_F3_failures'],0)
                self.assertTrue(R.production_hold(m,['motion','proof'],['renderrequest']));self.assertTrue(R.production_hold(m,['plan'],['stage']));self.assertTrue(R.production_hold(m,['stage'],['motion']));self.assertFalse(R.production_hold(m,['plan'],['metric-layout']))
                with self.assertRaises(ValueError):R.build({i:v for i,v in E.items() if i!=rigs[0]},diagnostic=True)
                bad=copy.deepcopy(q);bad['production_eligible']=True;f=write(h/'forged.json',bad);m.register('forged',R.KIND,str(f),parents=sem+code,draft=True);self.assertEqual(R.gate(ctx(m,'forged'))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
