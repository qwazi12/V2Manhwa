"""Two original passive stationary material breakup source controls, no media."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from world import finite_fracture as F,native_aperture as N
from regress.f5_source_plan_effects import make,entity,event,ref
import numpy as np

def piece(id,rows,dx):
    v,f,m=F.poly_mesh(rows);return dict(id=id,vertices_local_m=v,faces=f,translation_local_m=[dx,0.,0.])
def fixture(k):
    who,prop,place,mat=('potter','tile','workroom','ceramic') if not k else ('gardener','block','yard','plaster')
    text=f'A {who} waits near a {prop} in a {place}. The {prop} breaks. The {who} waits.'
    rows=[entity(who,1,'A '+who,'person',who),entity(prop,1,'a '+prop,'thing',prop),entity(place,1,'a '+place,'place',place),event('near',1,'waits','wait',who,target=prop,places=[['near',prop],['in',place]],already=True),
        ref('p2',2,'The '+prop,prop),event('breakup',2,'breaks','break',prop),ref('p3',3,'The '+who,who),event('wait2',3,'waits','wait',who)]
    r,p=make(text,rows);s=p['source'];sid=p['places'][0]['surfaces'][0]['id']
    shape=dict(kind='box',size=[.8,.1,.4]) if not k else dict(kind='prism',radius=.3,height=.18,sides=6)
    l=dict(people={who:dict(skeleton='fixture-rig',at=[0,0],surface=sid,facing=0)},things={prop:dict(shape=shape,mass=dict(value=2,source='original documentary author assumption'),at=dict(surface=sid,p=[1.,0.]),material=dict(id=mat,source='original fixture material assumption',sha256='a'*64))},
        surfaces={sid:dict(object='platform',friction=dict(value=.5,source='original finite support'),local=[[-4,0,-4],[-4,0,4],[4,0,4],[4,0,-4]])},objects=[dict(id='platform',static=True,p=[0,0,0],q=[1,0,0,0])],requests={a['id']:dict(target=dict(point=[0,0,0])) for a in p['actions']})
    if not k:
        pieces=[piece('frag-a',N.box_faces([-.4,0.,-.2],[0.,.1,.2]),-.015),piece('frag-b',N.box_faces([0.,0.,-.2],[.4,.1,.2]),.015)]
    else:
        # Exact rounded parent hexagon split on its center plane. Convex
        # polygon vertices in same native (x,z) winding as parent.
        v,faces,m=F.parent_mesh(dict(id=prop,shape=shape));base=[q for q in v if q[1]==0.];base=sorted(base,key=lambda q:np.arctan2(q[2],q[0]))
        pieces=[]
        for j,sign in enumerate((-1,1)):
            b=[q for q in base if q[0]*sign>=-1e-8];top=[[q[0],.18,q[2]] for q in b]
            rows0=[[b[n-1],top[n-1],top[n],b[n]] for n in range(len(b))]+[top[::-1],b]
            pieces.append(piece('fragment-'+str(j),rows0,.02*sign))
    q=next(x for x in F.SSE.compile_obligations(s,p,r)['obligations'] if x['field']=='condition')
    d=dict(target=prop,obligation=q['id'],geometry_source='original independent finite partition author fixture',material=mat,mass_model='UNIFORM_AUTHOR_CANDIDATE' if not k else 'UNKNOWN',separation_end_i=q['plan_window'][1]*10,max_speed_mps=10.,max_accel_mps2=500.,pieces=pieces)
    a=dict(format=F.AUTHOR,authority='AUTHOR_PASSIVE_MATERIAL_PARTITION_CANDIDATE',plan_semantic_sha256=p['plan_sha256'],targets=[d])
    return s,r,p,l,a
class Tests(unittest.TestCase):
    def test_two_source_breakups(self):
        for k in (0,1):
            f=fixture(k);d=F.work(*f);r=d['breakups'][0];i=r['effect_i'];rows=r['samples']
            self.assertGreater(i,0);self.assertTrue(rows[i-1]['parent_present']);self.assertFalse(rows[i]['parent_present'])
            self.assertTrue(all(not q['parent_present'] and len(q['fragments'])==2 for q in rows[i:]))
            self.assertEqual(set(x['id'] for x in rows[i]['fragments']),set(x['id'] for x in rows[-1]['fragments']))
            self.assertAlmostEqual(r['fragment_volume_m3'],r['intact_geometry']['volume_m3'])
            self.assertNotEqual(rows[i]['fragments'],rows[-1]['fragments'])
            for a,b in zip(r['cuts'],r['cuts'][1:]):
                self.assertEqual(a['i'][1],b['i'][0]);self.assertEqual(a['exit_sha256'],b['entry_sha256'])
            # Independent exact per-tick world convex separation readback;
            # actual source clock is not simplified to a single still.
            meshes={x['id']:F.AC.mesh(x['vertices_local_m'],x['faces']) for x in r['pieces']}
            for row in rows[i:]:
                world=[]
                for pose in row['fragments']:
                    m=copy.deepcopy(meshes[pose['id']]);m['v']=m['v']+np.asarray(pose['p_m']);world.append(m)
                self.assertGreaterEqual(F.AC.gap_mesh(*world),-1e-8)
            self.assertFalse(d['physical_force_verified']);self.assertFalse(d['native_adopted'])
            self.assertTrue(d['stage_unresolved'])
            if not k:self.assertAlmostEqual(sum(x['mass_kg'] for x in r['pieces']),2.)
            else:self.assertTrue(all(x['mass_kg'] is None for x in r['pieces']))
            print('BREAKUP',k,i,r['separation_end_i'],r['fragment_volume_m3'],r['continuous_pair_bounds'],flush=True)
    def test_registered_breakups(self):
        import tempfile,os,keys
        from unittest.mock import patch
        from manifest import Manifest
        from gateset import Ctx
        from studio import source_normalization as SN
        for k in (0,1):
            s,r,p,l,a=fixture(k)
            with tempfile.TemporaryDirectory() as t:
                base=Path(t).resolve();h=base/'project';h.mkdir();trust,sign=keys.make(base/'keys',{'fixture-owner':'owner'})
                m=Manifest(h/'manifest.json',project='original-passive-breakup',trust=trust);project=dict(name=m.project,stages=[])
                def put(id,kind,d,parents=(),draft=False):
                    q=h/(id+'.json');q.write_bytes(d if isinstance(d,bytes) else F.W.canon(d)+b'\n');m.register(id,kind,q.name,parents=parents,draft=draft)
                    return Ctx(ROOT,project,q,m=m,id=id)
                put('source','story-source',s);put('reading','story-reading',r,['source']);put('plan','plan-2',p,['source','reading'])
                L=dict(format=F.W.LAYOUT,basis='rh-yup-m',unit='m',units=F.W.UNITS,source='original documentary fixture metric assumption',plan_sha256=m.d['artifacts']['plan']['sha256'],plan_semantic_sha256=p['plan_sha256'],layout=l)
                put('layout','metric-layout',L,['plan']);put('author','data',a)
                m.source('DISPOSABLE original breakup fixture',True,sign['fixture-owner'])
                ids=['source','reading','plan','layout','author'];o=F.declaration('fracture')
                project['stages'].append(dict(id='fracture-stage',diagnostic=True,run=['{py}',F.WORKER,F.KIND],inputs=ids,guard_inputs=[],makes=[o]))
                path=h/'.staging'/('fixture-'+str(os.getpid()))/'fracture-1';path.mkdir(parents=True)
                # Actual source plan/layout numerical checks, fixture owner
                # grant and immutable manifest; only unavailable independent
                # source reader/gate standing explicitly simulated.
                with patch.object(F.PC,'approved'),patch.object(SN,'source_gate',return_value=[dict(rule='SN-01',verdict='PASS')]),patch.object(SN,'reading_gate',return_value=[dict(rule='SN-02',verdict='PASS')]):
                    result=F.stage_metadata(m,ROOT,project,ids,[],path,o,code_only=False)
                    self.assertTrue(result['must_register_draft'])
                    raw=(path/o['path']).read_bytes();c=put('fracture',F.KIND,raw,ids,draft=True)
                    self.assertEqual([x['verdict'] for x in F.gate(c)],['PASS','NEEDS REVIEW'])
                    d=F.SP.CEL.read(c.file);changed=copy.deepcopy(d);changed['breakups'][0]['samples'][-1]['parent_present']=True
                    c=put('fracture',F.KIND,changed,ids,draft=True);self.assertEqual(F.gate(c)[0]['verdict'],'FAIL')
                    c=put('fracture',F.KIND,raw,ids,draft=False);self.assertEqual(F.gate(c)[0]['verdict'],'FAIL')
                    c=put('fracture',F.KIND,raw,ids,draft=True)
                    a['targets'][0]['geometry_source']+=' changed';put('author','data',a)
                    self.assertFalse(m.source_ok());self.assertNotEqual(F.gate(c)[0]['verdict'],'PASS')
    def test_code_only_scope(self):
        self.assertFalse(F.stage_metadata(None,None,None,[],[],None,None)['production_release'])
        with self.assertRaises(ValueError):F.stage_metadata(None,None,None,[],[],Path('/invalid'),None)
    def test_partition_and_source_faults(self):
        for fault in ('gap','overlap','outside','identity','phase','material','clock','reverse','speed','source'):
            s,r,p,l,a=fixture(0);d=a['targets'][0]
            if fault=='gap':d['pieces'][1]['vertices_local_m']=[[x+.01 if x==0 else x,y,z] for x,y,z in d['pieces'][1]['vertices_local_m']]
            elif fault=='overlap':d['pieces'][1]=copy.deepcopy(d['pieces'][0]);d['pieces'][1]['id']='other'
            elif fault=='outside':d['pieces'][1]['vertices_local_m']=[[x+.01,y,z] for x,y,z in d['pieces'][1]['vertices_local_m']]
            elif fault=='identity':d['pieces'][0]['id']=d['target']
            elif fault=='phase':d['obligation']='f'*64
            elif fault=='material':d['material']='different'
            elif fault=='clock':d['separation_end_i']+=1
            elif fault=='reverse':d['pieces'][0]['translation_local_m']=[.05,0,0]
            elif fault=='speed':d['max_speed_mps']=.00001
            elif fault=='source':a['plan_semantic_sha256']='0'*64
            with self.subTest(fault=fault),self.assertRaises(ValueError):F.work(s,r,p,l,a)
if __name__=='__main__':unittest.main(verbosity=2)
