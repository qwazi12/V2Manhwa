"""Original numerical material-role controls; no media or real approval."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from world import geometry_roles as G,background_plan as B
from regress.native_guides import fixture as native_fixture
H='a'*64

def fixture(k,pins=None):
    S,M,sk,w,prop=native_fixture(k)
    M['skeletons']={w:dict(path='fixture',sha256=H,species='human')}
    # Additional genuinely finite angled set geometry, different source roles.
    # First scene opaque timber screen; second transmissive garden screen.
    o='timber-screen' if not k else 'garden-screen';mat='timber' if not k else 'glass'
    poly=[[1.4,0,-.8],[1.9,0,.5],[1.9,1.4,.5],[1.4,1.4,-.8]]
    s=dict(id=o+'-face',object=o,material=mat,friction=dict(value=None,source=''),local=poly)
    S['objects'].append(dict(id=o,static=True,p=[0,0,0],q=[1,0,0,0]));S['surfaces'].append(s)
    M['objects'].append(dict(id=o,static=True,transforms=[dict(p=[0,0,0],q=[1,0,0,0])]));M['surfaces'].append(copy.deepcopy(s));M['parents']['stage']=G.NG.MC.digest(S)
    if pins is None:pins={x:dict(id=x,kind=x,version=1,fp=H,sha256=H) for x in G.ROLES}
    L=dict(format=B.LAYOUT,scene='original-yard' if not k else 'original-garden',parents=dict(motion={a:pins['motion'][a] for a in ('id','version','sha256')}),
        objects=[dict(id=x['id'],location='place',role='prop' if x['id']==prop else 'set-static') for x in M['objects']],
        surface_materials={s['id']:s['material'] for s in M['surfaces']},
        locations=[dict(id='place',palette={s['material']:[100,100,100] for s in M['surfaces']})])
    a=dict(format=G.AUTHOR,authority='AUTHOR_DOCUMENTARY_GEOMETRY_ROLE_CANDIDATE',inputs={x:pins[x] for x in G.ROLES[:3]},
        objects=[],materials=[dict(id=m,optical_model='TRANSMISSIVE_MODEL' if m=='glass' else 'OPAQUE_MODEL',source_ref='original documentary fixture material model') for m in sorted(set(L['surface_materials'].values()))])
    for ob in M['objects']:
        oid=ob['id'];faces=[s for s in M['surfaces'] if s['object']==oid]
        a['objects'].append(dict(id=oid,topology='CLOSED_CONVEX_VOLUME' if oid==prop else 'FINITE_SURFACES_ONLY',geometry_sha256=G.geometry_digest(faces),source_ref='original fixture typed finite geometry',faces=[dict(id=s['id'],role='CONTACT_BOUNDARY' if oid==prop else 'VISUAL_ONLY' if oid==o else 'SUPPORT_CANDIDATE',material=s['material'],source_ref='original fixture explicit surface role') for s in faces]))
    return S,M,L,a,pins

class Tests(unittest.TestCase):
    def test_two_native_numeric_material_roles(self):
        for k in (0,1):
            S,M,L,a,p=fixture(k);d=G.build(S,M,L,a,p)
            solid=[o for o in d['objects'] if o['closed_convex_geometry'] is not None]
            self.assertEqual(len(solid),1);self.assertGreater(solid[0]['closed_convex_geometry']['volume_m3'],0)
            self.assertEqual(solid[0]['closed_convex_geometry']['face_count'],6 if not k else 8)
            self.assertEqual(solid[0]['native_transforms_n'],41)
            self.assertEqual(len(d['contact_roles']),3);self.assertEqual(d['all_faces_opaque_model'],not k)
            self.assertFalse(d['actual_opaque_visibility_verified']);self.assertFalse(d['production_release'])
            self.assertTrue(all('opening_anchor_m' in v for v in d['contact_roles'] if v['mode']=='initial_support'))
            print('GEOMETRY',k,solid[0]['closed_convex_geometry'],d['unresolved'],flush=True)
    def test_registered_roles(self):
        import tempfile,os,keys
        from unittest.mock import patch
        from manifest import Manifest
        from gateset import Ctx
        for k in (0,1):
            S,M,L,a,_=fixture(k)
            with tempfile.TemporaryDirectory() as t:
                h=Path(t).resolve()/'project';h.mkdir();trust,sign=keys.make(h.parent/'keys',{'fixture-owner':'owner'})
                m=Manifest(h/'manifest.json',project='original-world-roles',trust=trust)
                project=dict(name=m.project,stages=[])
                def put(i,kind,d,parents=(),draft=False):
                    p=h/(i+'.json');p.write_bytes(d if isinstance(d,bytes) else G.W.canon(d)+b'\n');m.register(i,kind,p.name,parents=parents,draft=draft)
                    return Ctx(ROOT,project,p,m=m,id=i)
                put('stage','stage',S);put('motion','motion',M,['stage'])
                L['parents']['motion']={z:m.d['artifacts']['motion'][z] for z in ('id','version','sha256')};put('layout','background-layout',L,['motion'])
                a['inputs']={x:G.PC.pin(m.d['artifacts'][i]) for x,i in zip(G.ROLES[:3],['stage','motion','layout'])}
                put('author','data',a);m.source('DISPOSABLE original numerical occupancy fixture',True,sign['fixture-owner'])
                ids=['stage','motion','layout','author'];out=G.declaration('roles')
                project['stages'].append(dict(id='roles-stage',diagnostic=True,run=['{py}',G.WORKER,G.KIND],inputs=ids,guard_inputs=[],makes=[out]))
                path=h/'.staging'/('fixture-'+str(os.getpid()))/'roles-1';path.mkdir(parents=True)
                # Upstream signed machine standing is simulated; actual
                # manifest, grant, immutable selected root, staging and gate.
                with patch.object(G.PC,'approved'):
                    r=G.stage_metadata(m,ROOT,project,ids,[],path,out,code_only=False);self.assertTrue(r['must_register_draft'])
                    raw=(path/out['path']).read_bytes();c=put('roles',G.KIND,raw,ids,draft=True)
                    self.assertEqual([q['verdict'] for q in G.gate(c)],['PASS','NEEDS REVIEW'])
                    d=G.NG.CEL.read(c.file);scope=[r['id'] for o in d['objects'] for r in o['faces']]
                    if k:
                        with self.assertRaises(G.PC.Hold):G.opaque_on_record(c,scope,location='place')
                        with self.assertRaises(ValueError):G.opaque_on_record(c,[x for x in scope if 'screen' not in x],location='place')
                    else:self.assertFalse(G.opaque_on_record(c,scope,location='place')['actual_opaque_visibility_verified'])
                    bad=copy.deepcopy(d);bad['objects'][0]['topology']='UNKNOWN'
                    c=put('roles',G.KIND,bad,ids,draft=True);self.assertEqual(G.gate(c)[0]['verdict'],'FAIL')
                    c=put('roles',G.KIND,raw,ids,draft=False);self.assertEqual(G.gate(c)[0]['verdict'],'FAIL')
                    c=put('roles',G.KIND,raw,ids,draft=True)
                    a['objects'][0]['source_ref']+=' changed';put('author','data',a)
                    self.assertFalse(m.source_ok());self.assertNotEqual(G.gate(c)[0]['verdict'],'PASS')
    def test_code_only_scope(self):
        self.assertFalse(G.stage_metadata(None,None,None,[],[],None,None)['production_release'])
        with self.assertRaises(ValueError):G.stage_metadata(None,None,None,[],[],Path('/invalid'),None)
    def test_open_sheet_cannot_be_closed_volume(self):
        S,M,L,a,p=fixture(0)
        next(x for x in a['objects'] if x['id']=='timber-screen')['topology']='CLOSED_CONVEX_VOLUME'
        with self.assertRaises(ValueError):G.build(S,M,L,a,p)
    def test_wrong_material_scope_support_and_unknown(self):
        for fault in ('pin','missing-face','material','support','unknown','wrong-roster','foreign-contact','opening-edge'):
            S,M,L,a,p=fixture(1)
            floor=next(x for x in a['objects'] if x['id']=='garden-bed')
            screen=next(x for x in a['objects'] if x['id']=='garden-screen')
            if fault=='pin':a['inputs']['motion']=dict(p['motion'],version=2)
            elif fault=='missing-face':a['objects'][1]['faces'].pop()
            elif fault=='material':screen['faces'][0]['material']='soil'
            elif fault=='support':screen['faces'][0]['role']='SUPPORT_CANDIDATE'
            elif fault=='unknown':floor['topology']='UNKNOWN'
            elif fault=='wrong-roster':a['materials'].pop()
            elif fault=='foreign-contact':M['contacts'][0]['b']['object']='garden-screen'
            elif fault=='opening-edge':S['people'][0]['at']=[20,0];M['parents']['stage']=G.NG.MC.digest(S)
            with self.subTest(fault=fault),self.assertRaises(ValueError):G.build(S,M,L,a,p)
    def test_unknown_model_does_not_infer_opacity(self):
        S,M,L,a,p=fixture(0);a['materials'][0]['optical_model']='UNKNOWN'
        d=G.build(S,M,L,a,p);self.assertFalse(d['all_faces_opaque_model']);self.assertTrue(d['unresolved'])
if __name__=='__main__':unittest.main(verbosity=2)
