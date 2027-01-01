"""Finite original authored mechanisms, numerical only; disposable signatures."""
import copy,sys,tempfile,unittest,os
from unittest.mock import patch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from world import native_aperture as N
from regress.aperture_work import fixture
from manifest import Manifest
import keys
def pin(i,k,v):return dict(id=i,kind=k,version=1,fp='a'*64,sha256=N.W.sha(N.W.canon(v)+b'\n'))
def inputs(k):
    s,r,p,l,a=fixture(k);d=a['mechanisms'][0];target=d['target'];mat='fixture-wood' if not k else 'fixture-steel'
    # Unlike the pre-motion work-order fixture, actual source plan must
    # establish proximity independently, not infer an approach.
    from regress.f5_source_plan_effects import make,entity,event,ref
    actor,place=('clerk','room') if not k else ('gardener','yard')
    text=f'A {actor} waits near a {target} in a {place}. The {actor} opens the {target}. The {actor} waits. The {actor} closes the {target}.'
    rr=[entity(actor,1,'A '+actor,'person',actor),entity(target,1,'a '+target,'thing',target),entity(place,1,'a '+place,'place',place),
        event('nearby',1,'waits','wait',actor,target=target,places=[['near',target],['in',place]],already=True),
        ref('p2',2,'The '+actor,actor),ref('t2',2,'the '+target,target),event('opening',2,'opens','open',actor,target=target),
        ref('p3',3,'The '+actor,actor),event('waiting',3,'waits','wait',actor),
        ref('p4',4,'The '+actor,actor),ref('t4',4,'the '+target,target),event('closing',4,'closes','close',actor,target=target)]
    r,p=make(text,rr);s=p['source'];a['plan_semantic_sha256']=p['plan_sha256'];l['requests']={x['id']:dict(target=dict(point=[0,0,0])) for x in p['actions']}
    ops=[q for q in N.A.SSE.compile_obligations(s,p,r)['obligations'] if q['field']=='aperture']
    d['transitions']=[dict(obligation=q['id'],start_i=q['plan_window'][0]*10,end_i=q['effect_frame']*10) for q in ops]
    if k:
        d['hinge_pivot_local_m'][0]=-.3;d['leaf_min_local_m'][0]=-.3;d['open_angle_deg']=85.
        housing=[dict(min_m=[-.4,0,-.4],max_m=[-.3,1.5,-.32])]
    else:housing=[dict(min_m=[-.4,0,-.4],max_m=[.4,.55,.4])]
    material=dict(format=N.MATERIAL,materials=[dict(id=mat,source='original documentary numeric fixture only',model='FINITE_RIGID_HOUSING_LEAF_GEOMETRY_ONLY')])
    mp=pin('material','data',material);l['things'][target]['material']=dict(id=mat,source=material['materials'][0]['source'],sha256=mp['sha256'])
    pins=dict(plan=pin('plan','plan-2',p),layout=pin('layout','metric-layout',l),author=pin('author','data',a),material=mp)
    e=dict(format=N.EVIDENCE,source_class='DOCUMENTED_AUTHORED_KINEMATIC_MODEL',**{x:copy.deepcopy(pins[x]) for x in ('plan','layout','author')},mechanisms=[dict(target=target,material=mat,source_ref='original numerical fixture housing reference only',housing_boxes_local_m=housing)])
    return s,r,p,l,a,e,material,pins
def scope(f):return N.housing_scope(*f[:-1],pins=f[-1])
class Cases(unittest.TestCase):
    def test_two_native_states(self):
        for k in (0,1):
            q=scope(inputs(k));s=N.native_state(q)
            self.assertEqual(len(s['objects']),2);self.assertEqual(len(s['surfaces']),12)
            base,leaf=s['objects'];self.assertTrue(base['static']);self.assertFalse(leaf['static'])
            self.assertEqual(len(leaf['transforms']),q['clock']['samples_n']);self.assertEqual(leaf['transforms'][0],leaf['transforms'][-1])
            self.assertGreater(len({tuple(x['q']) for x in leaf['transforms']}),2)
            self.assertFalse(s['native_articulation_solver_adopted']);self.assertFalse(s['physical_force_approved'])
            for r in q['mechanisms']:self.assertTrue(all(r['housing_clearance_axes']))
            # Pure future consumer contract: no real motion solver or source approval.
            sp=pin('native',N.KIND,s);stage=dict(aperture_state=dict(state=sp,source_stage_sha256=s['stage_candidate_sha256']))
            m=dict(format='motion-3',basis=s['basis'],hz=s['hz'],samples_n=s['samples_n'],objects=s['objects'],surfaces=s['surfaces'],things={},parents=dict(stage=N.digest(stage)))
            self.assertTrue(N.verify_world(m,s,stage,sp,[sp]))
    def test_geometry_and_consumption_faults(self):
        for which in ('housing','disconnected','material','source','sweep','unknown'):
            f=list(inputs(1));e=f[5];a=f[4]['mechanisms'][0]
            if which=='housing':e['mechanisms'][0]['housing_boxes_local_m'][0]['max_m'][0]=.1
            elif which=='disconnected':e['mechanisms'][0]['housing_boxes_local_m'].append(dict(min_m=[.2,.8,.1],max_m=[.3,.9,.2]))
            elif which=='material':e['mechanisms'][0]['material']='wrong'
            elif which=='source':e['layout']['version']=2
            elif which=='sweep':a['open_angle_deg']=120.
            else:e['mechanisms'][0]['housing_boxes_local_m']=[]
            with self.subTest(which=which),self.assertRaises((ValueError,N.PC.Hold)):scope(f)
        s=N.native_state(scope(inputs(0)));sp=pin('native',N.KIND,s);stage=dict(aperture_state=dict(state=sp,source_stage_sha256=s['stage_candidate_sha256']))
        base=dict(format='motion-3',basis=s['basis'],hz=s['hz'],samples_n=s['samples_n'],objects=s['objects'],surfaces=s['surfaces'],things={},parents=dict(stage=N.digest(stage)))
        for which in ('missing','extra','legacy','pin','stage','pose'):
            m=copy.deepcopy(base);st=copy.deepcopy(stage);pins=[sp]
            if which=='missing':m['objects'].pop()
            elif which=='extra':m['surfaces'].append(dict(m['surfaces'][0],id='legacy-rigid'))
            elif which=='legacy':m['things']={s['replaces_rigid_prop_ids'][0]:{}}
            elif which=='pin':pins=[]
            elif which=='stage':st={}
            else:m['objects'][1]['transforms'][1]['p'][0]+=1
            with self.subTest(which=which),self.assertRaises(ValueError):N.verify_world(m,s,st,sp,pins)
    def test_disposable_signed_scope(self):
        q=scope(inputs(0))
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp).resolve();h=base/'project';h.mkdir();trust,sign=keys.make(base/'keys-temp',{'fixture-owner':'owner','fixture-reviewer':'reviewer'});m=Manifest(h/'manifest.json',project='fixture-native-aperture',trust=trust)
            (h/'input.json').write_text('{}');m.register('input','data','input.json')
            m.source('DISPOSABLE fixture only',True,sign['fixture-owner'])
            d=dict(format=N.REVIEW+'-1',scope=q,reader_names=['Independent reader A','Independent reader B'])
            (h/'review.json').write_bytes(N.W.canon(d)+b'\n');m.register('review',N.REVIEW,'review.json',['input'])
            a=m.d['artifacts']['review']
            m.record('review',N.OG,'PASS',N.decision(N.OG,d),N.OR,by=sign['fixture-owner'])
            m.record('review',N.RG,'PASS',N.decision(N.RG,d),N.RR,by=sign['fixture-owner'])
            with self.assertRaises(Exception):N.verify_reviews(m,a,d)
            m.record('review',N.RG,'PASS',N.decision(N.RG,d),N.RR,by=sign['fixture-reviewer'])
            self.assertEqual(set(N.verify_reviews(m,a,d)),{'owner','reviewer'})
            bad=copy.deepcopy(d);bad['scope']['mechanisms'][0]['open_angle_deg']+=1
            with self.assertRaises(Exception):N.verify_reviews(m,a,bad)
            with self.assertRaises(ValueError):N.stage_metadata(None,None,None,[],[],h,None,mode=N.KIND,code_only=True)
    def test_registered_numeric_successors(self):
        from gateset import Ctx
        from studio import source_normalization as SN,native_gates as NG
        for k in (0,1):
            with tempfile.TemporaryDirectory() as tmp:
                base=Path(tmp).resolve();h=base/'project';h.mkdir();trust,sign=keys.make(base/'keys-temp',{'fixture-owner':'owner','fixture-reviewer':'reviewer'})
                m=Manifest(h/'manifest.json',project='fixture-native-aperture',trust=trust);project=dict(name=m.project,stages=[])
                src,r,p,l,a,e,mat,_=inputs(k)
                def put(i,kind,d,parents=()):
                    f=h/(i+'.json');f.write_bytes(d if isinstance(d,bytes) else N.W.canon(d)+b'\n');m.register(i,kind,f.name,parents);return Ctx(ROOT,project,f,m=m,id=i)
                put('source','story-source',src);put('reading','story-reading',r,['source']);put('plan','plan-2',p,['source','reading'])
                put('material','data',mat);put('author','data',a)
                L=dict(format=N.W.LAYOUT,basis='rh-yup-m',unit='m',units=N.W.UNITS,source='original fixture author geometry only',plan_sha256=m.d['artifacts']['plan']['sha256'],plan_semantic_sha256=p['plan_sha256'],layout=l)
                put('layout','metric-layout',L,['plan'])
                for x in ('plan','layout','author'):e[x]=N.PC.pin(m.d['artifacts'][x])
                put('evidence','data',e);m.source('DISPOSABLE source fixture only',True,sign['fixture-owner'])
                ids=['source','reading','plan','layout','author','evidence','material']
                def emit(mode,i,selected):
                    o=N.declaration(mode,i);project['stages'].append(dict(id=i+'-stage',run=['{py}',N.WORKER,mode],inputs=selected,guard_inputs=[],makes=[o]))
                    path=h/'.staging'/('fixture-'+str(os.getpid()))/(i+'-1');path.mkdir(parents=True)
                    N.stage_metadata(m,ROOT,project,selected,[],path,o,mode=mode,code_only=False)
                    return put(i,mode,(path/o['path']).read_bytes(),selected)
                # Mock only unavailable live source standing in disposable
                # fixture; actual plan/layout replays, source geometry, source
                # grant/registered pins and independent signature checks run.
                with patch.object(N.PC,'approved'),patch.object(SN,'source_gate',return_value=[dict(rule='SN-01',verdict='PASS')]),patch.object(SN,'reading_gate',return_value=[dict(rule='SN-02',verdict='PASS')]):
                    rr=emit(N.REVIEW,'review',ids);self.assertEqual(N.gate(rr)[0]['verdict'],'PASS',N.gate(rr))
                    d=N.SP.CEL.read(rr.file)
                    m.record('review',N.OG,'PASS',N.decision(N.OG,d),N.OR,by=sign['fixture-owner'])
                    m.record('review',N.RG,'PASS',N.decision(N.RG,d),N.RR,by=sign['fixture-reviewer'])
                    aa=emit(N.AUTH,'authority',['review']);self.assertEqual(N.gate(aa)[0]['verdict'],'PASS',N.gate(aa))
                    st=emit(N.KIND,'state',['authority']);self.assertEqual(N.gate(st)[0]['verdict'],'PASS',N.gate(st));self.assertFalse(N.SP.CEL.read(st.file)['production_release'])
                    stale=copy.deepcopy(e);stale['mechanisms'][0]['source_ref']+=' changed';put('evidence','data',stale)
                    self.assertFalse(m.source_ok());self.assertNotEqual(N.gate(st)[0]['verdict'],'PASS')
if __name__=='__main__':unittest.main(verbosity=2)
