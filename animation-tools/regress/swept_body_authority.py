"""Disposable synthetic numerical source bounds only, no live measured
material or real path instrument, no real signer, media or provider."""
import copy,sys,tempfile,unittest,uuid
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import swept_body_authority as A
from motion import worker as W
from f6_motion import fixture,numeric_skeleton,S
from character import skeleton as SK
from finish import production_cels as PC

def docs(P,S,M,base):
    rigs=A.source_rig_map(P,S,M,base);expected=A.commitment(M);w=A.work(P,S,rigs,expected)
    common=dict(capture_class='SYNTHETIC_NUMERIC',plan_sha256=w['plan_sha256'],stage_sha256=w['stage_sha256'],motion_commitment=expected,hz=w['hz'],interval_start_i=w['interval_start_i'],instrument='DISPOSABLE SYNTHETIC numerical fixture, not actual instrument',source_identity='controlled artificial math input',method='tiny bounded synthetic capsules only',source_reference='fixture-only-control')
    material={};actors={}
    for who,(h,sk) in rigs.items():
        # Deliberately tiny spheres at rigid part midpoints. They are valid
        # for this artificial abstract geometry, NOT full human material
        # envelopes, and may never become production calibration.
        parts={}
        for n,p in sk.parts.items():
            centre=(np.asarray(p['a'])+np.asarray(p['b']))/2
            parts[n]=dict(frame=p['frame'],a_m=centre.tolist(),b_m=centre.tolist(),radius_m=.0001,envelope_error_m=0.,evidence_ref='synthetic-'+n)
        material[who]=dict(**common,format=A.MATERIAL,actor=who,rig_sha256=h,material_coverage='FULL_PHYSICAL_PART_OVER_EVERY_CERTIFIED_POSE',parts=parts,joints={})
        actors[who]=dict(rig_sha256=h,part_axis_error_m={n:0. for n in parts},joint_center_error_m={},lifecycle='PRESENT_THROUGH_ALL_NATIVE_INTERVALS',evidence_ref='synthetic-only')
    path=dict(**common,format=A.PATH_SOURCE,interpolant=A.INTERPOLANT,coverage='CONTINUOUS_NATIVE_INTERVAL_HAUSDORFF_BOUNDS_FOR_COMPLETE_CURRENT_ACTOR_ROSTER',actors=actors)
    return material,path,rigs

class Tests(unittest.TestCase):
    def test_two_actual_native_synthetic_outer_clearance_controls(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();paths={k:numeric_skeleton(root,k) for k in ('small','tall')}
            for k in (0,1):
                p,l,s=fixture(k);m,c,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
                mat,path,rigs=docs(p,s,m,root);d=A.numeric(p,s,m,root,mat,path,capture='SYNTHETIC_NUMERIC')
                self.assertEqual(len(d['pairs']),1128);self.assertFalse(d['production_release']);self.assertFalse(d['physical_force_approved'])
                held=[q['parts'] for q in d['pairs'] if not q['full_clear']];print('synthetic abstract numeric control',k,d['full_clear'],held[:8],flush=True)
                self.assertTrue(d['full_clear'],held)
                # Inflate only independently supplied path error: model must
                # hold, not infer true overlap or silently waive.
                z=copy.deepcopy(path);who=next(iter(mat));z['actors'][who]['part_axis_error_m']['head']=1.
                bad=A.numeric(p,s,m,root,mat,z,capture='SYNTHETIC_NUMERIC');self.assertFalse(bad['full_clear']);self.assertTrue(any('head' in '/'.join(q['parts']) and q['held_intervals'] for q in bad['pairs']))
                self.assertFalse(bad['production_release'])
    def test_local_joint_material_union_never_waives_distal_or_entire_pair(self):
        from types import SimpleNamespace
        from scipy.spatial.transform import Rotation
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();raw=Path(numeric_skeleton(root,'small')).read_bytes();sk=SK.Skeleton(W.exact_json(raw,'fixture rig'))
            def actor(rotations):
                rows=[];frames=[]
                for rot in rotations:
                    r=dict(root=dict(p=[0.,1.,0.],q=[1.,0.,0.,0.]),local={j:[1.,0.,0.,0.] for j in A.SWB.T.TURNING})
                    r['local']['Lelbow']=SK.to_quaternion(rot);J,F=sk.fk_local(r['root'],r['local'],frames=True);r['joints']={j:p.tolist() for j,p in J.items()};rows.append(r);frames.append(F)
                w='fixture';M=SimpleNamespace(need={w:np.ones(2,bool)},there={w:np.ones(2,bool)},samples=[dict(actors={w:r}) for r in rows],root={w:np.array([r['root']['p'] for r in rows])},turn={w:{j:np.array([f[j] for f in frames]) for j in ('pelvis',*A.SWB.T.TURNING)}},joint=lambda w,j:np.asarray([r['joints'][j] for r in rows]))
                return A.SWB.Actor(M,w,sk)
            p,q='Lupperarm','Lforearm';who='fixture';pair='|'.join(sorted((p,q)))
            neutral=actor([np.eye(3),np.eye(3)])
            r,s=neutral.parts[p][1],neutral.parts[q][1]
            radius=r+s+max(r,s)+.01
            source={who:dict(joints={pair:dict(joint='Lelbow',radius_m=radius)})}
            path=dict(actors={who:dict(joint_center_error_m={'Lelbow':0.})})
            rigs={who:(W.sha(raw),sk)}
            # Ordinary rigid joint proxy shell overlap is not clear without
            # independent bounded joint region. The exact outside-union
            # proof can clear this artificial source region.
            d=A.pair_proof(neutral,p,neutral,q,{who:dict(joints={})},path,rigs);self.assertFalse(d['full_clear'])
            d=A.pair_proof(neutral,p,neutral,q,source,path,rigs);self.assertTrue(d['full_clear'],d);self.assertEqual(d['scope'],'OUTSIDE_CERTIFIED_SHARED_SOCKET_UNION')
            # Oversized union covering both entire parts is not a waiver.
            big=copy.deepcopy(source);big[who]['joints'][pair]['radius_m']=10.
            d=A.pair_proof(neutral,p,neutral,q,big,path,rigs);self.assertFalse(d['full_clear']);self.assertEqual(d['scope'],'FULL_MATERIAL_OUTER')
            # Intertick folded distal axis crossing cannot be certified
            # merely by an independently named common elbow sphere.
            U=sk.offset['Lelbow'];V=sk.offset['Lwrist'];u=-U/np.linalg.norm(U);v=V/np.linalg.norm(V);mid=Rotation.align_vectors([u],[v])[0].as_matrix()
            z=np.cross(v,[1,0,0] if abs(v[0])<.8 else [0,1,0]);z/=np.linalg.norm(z)
            folded=actor([mid@Rotation.from_rotvec(z*np.pi*k/4).as_matrix() for k in (-1,1)])
            d=A.pair_proof(folded,p,folded,q,source,path,rigs);self.assertFalse(d['full_clear'],d)
    def test_missing_foreign_and_stale_source_bounds_and_fixture_refused(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();paths={k:numeric_skeleton(root,k) for k in ('small','tall')};p,l,s=fixture(1);m,c,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
            mat,path,rigs=docs(p,s,m,root);who=next(iter(mat));expected=A.commitment(m)
            bad=copy.deepcopy(mat);bad[who]['parts'].pop('head')
            with self.assertRaises(Exception):A.validate(p,s,rigs,bad,path,expected,capture='SYNTHETIC_NUMERIC')
            bad=copy.deepcopy(path);bad['actors'][who]['part_axis_error_m'].pop('head')
            with self.assertRaises(Exception):A.validate(p,s,rigs,mat,bad,expected,capture='SYNTHETIC_NUMERIC')
            bad=copy.deepcopy(path);bad['motion_commitment']='0'*64
            with self.assertRaises(Exception):A.validate(p,s,rigs,mat,bad,expected,capture='SYNTHETIC_NUMERIC')
            bad=copy.deepcopy(path);bad['actors'][who]['lifecycle']='UNKNOWN'
            with self.assertRaises(Exception):A.validate(p,s,rigs,mat,bad,expected,capture='SYNTHETIC_NUMERIC')
            bad=copy.deepcopy(mat);bad[who]['joints']['Lforearm|Rforearm']=dict(parts=['Lforearm','Rforearm'],joint='Lelbow',radius_m=.3,evidence_ref='made-up')
            with self.assertRaises(Exception):A.validate(p,s,rigs,bad,path,expected,capture='SYNTHETIC_NUMERIC')
            moved=copy.deepcopy(m);mwho=next(iter(moved['skeletons']));moved['skeletons'][mwho]['path']='relocated-exact-rig.json'
            self.assertEqual(A.commitment(moved),expected);moved['samples'][0]['actors'][mwho]['root']['p'][0]+=1.;self.assertNotEqual(A.commitment(moved),expected)
            # Deliberate source label spoof cannot turn fixture geometry into
            # independent-measured authority, even if math would pass.
            bad=copy.deepcopy(mat);z=copy.deepcopy(path);bad[who]['capture_class']=z['capture_class']='INDEPENDENT_MEASURED'
            with self.assertRaisesRegex(PC.Hold,'fixture rig'):A.numeric(p,s,m,root,bad,z,capture='INDEPENDENT_MEASURED')
    def test_disposable_signature_scope_and_separate_roles(self):
        import keys
        from character.common import signed
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();trust,people=keys.make(root/'keys',{'author':'reviewer','reviewer':'reviewer','owner':'owner'})
            stage=dict(id='stage',version=1,fp='b'*64,sha256='c'*64)
            d=dict(format=A.PACKET,capture_class='SYNTHETIC_NUMERIC',project_identity={'scope_id':'fixture-only'},plan=dict(id='plan',kind='plan-2',version=1,semantic_sha256='d'*64),stage=dict(id='stage',kind='stage',version=1,semantic_sha256='c'*64),author='author',materials={'fixture-actor':{'id':'fixture-material'}},path={'id':'fixture-path'},motion_commitment='a'*64,author_statement=None,approval=None)
            def sign(f,who):return signed(f,people[who],'2026-12-31T00:00:00Z',uuid.uuid4().hex)
            d['author_statement']=sign(A.author_facts(d,'fixture',stage),'author');d['approval']=sign(A.reviewer_facts(d,'fixture',stage),'reviewer')
            self.assertTrue(A.verify_signers(d,'fixture',stage,trust,{}))
            with self.assertRaises(Exception):A.verify_signers(d,'fixture',stage,trust,{d['author_statement']['event']:'0'*64})
            for change in (lambda q:q.update(motion_commitment='0'*64),lambda q:q['materials'].update(other={'id':'foreign'}),lambda q:q['path'].update(id='foreign'),lambda q:q['stage'].update(id='foreign'),lambda q:q['stage'].update(semantic_sha256='f'*64)):
                bad=copy.deepcopy(d);change(bad)
                with self.assertRaises(Exception):A.verify_signers(bad,'fixture',stage,trust,{})
            bad=copy.deepcopy(d);bad['approval']=sign(A.reviewer_facts(bad,'fixture',stage),'owner')
            with self.assertRaises(Exception):A.verify_signers(bad,'fixture',stage,trust,{})
            bad=copy.deepcopy(d);bad['approval']=sign(A.reviewer_facts(bad,'fixture',stage),'author')
            with self.assertRaises(Exception):A.verify_signers(bad,'fixture',stage,trust,{})
            with self.assertRaises(Exception):A.verify_signers(d,'fixture',{**stage,'version':2},trust,{})
    def test_actual_wrapper_keeps_missing_and_synthetic_source_held(self):
        from manifest import Manifest
        from gateset import Ctx
        import keys
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();trust,people=keys.make(root/'keys',{'owner':'owner'});root=root/'project';root.mkdir()
            paths={k:numeric_skeleton(root,k) for k in ('small','tall')};p,l,s=fixture(1);m,c,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
            mat,path,rigs=docs(p,s,m,root);who=next(iter(mat));mf=Manifest(root/'manifest.json',project='swept-authority-fixture',trust=trust)
            mf.register('rig','skeleton',Path(paths['small']).name,draft=True)
            f=root/'motion.json';f.write_bytes(W.canon(m));mf.register('motion','motion',f.name,parents=['rig'],draft=True)
            got=A.authority_gate(Ctx(ROOT,{},f,m=mf,id='motion'));self.assertEqual([r['verdict'] for r in got],['PASS','NEEDS REVIEW']);self.assertEqual(got[1]['evidence']['kind'],'declared')
            def put(i,d):
                q=root/(i+'.json');q.write_bytes(W.canon(d));mf.register(i,'data',q.name,draft=False);return PC.pin(mf.d['artifacts'][i])
            matpin=put('material',mat[who]);pathpin=put('path',path)
            packet=dict(format=A.PACKET,capture_class='SYNTHETIC_NUMERIC',project_identity={},plan={},stage={},rigs={},materials={who:matpin},path=pathpin,motion_commitment=A.commitment(m),author='fixture-only',author_statement=None,approval=None)
            put('packet',packet);mf.source('disposable synthetic source packet',True,by=people['owner'])
            mf.register('motion','motion',f.name,parents=['rig'],guard_parents=['packet','material','path'],draft=True)
            got=A.authority_gate(Ctx(ROOT,{},f,m=mf,id='motion'));self.assertEqual([r['verdict'] for r in got],['PASS','NEEDS REVIEW'],got);self.assertIn('synthetic numeric fixture',got[1]['observed']);self.assertFalse(got[1]['units'])
            packet['capture_class']='INDEPENDENT_MEASURED';put('packet',packet);mf.source('disposable fixture relabel',True,by=people['owner'])
            mf.register('motion','motion',f.name,parents=['rig'],guard_parents=['packet','material','path'],draft=True)
            got=A.authority_gate(Ctx(ROOT,{},f,m=mf,id='motion'))
            self.assertEqual([r['verdict'] for r in got],['PASS','NEEDS REVIEW']);self.assertIn('disposable fixture trust',got[1]['observed'])
    def test_guard_only_roster_and_source_root(self):
        from manifest import Manifest
        import keys
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();trust,people=keys.make(root/'keys',{'owner':'owner'});root=root/'project';root.mkdir()
            m=Manifest(root/'manifest.json',project='synthetic-source-roster',trust=trust)
            def put(i,d,parents=()):
                p=root/(i+'.json');p.write_bytes(W.canon(d));m.register(i,'data',p.name,parents=parents,draft=False)
            put('material',dict(format=A.MATERIAL,capture_class='SYNTHETIC_NUMERIC'));put('path',dict(format=A.PATH_SOURCE,capture_class='SYNTHETIC_NUMERIC'))
            put('packet',dict(format=A.PACKET,materials={'actor':{'id':'material'}},path={'id':'path'}))
            m.source('disposable synthetic source roots',True,by=people['owner'])
            rec={i:(m.file(i),r) for i,r in m.d['artifacts'].items()}
            self.assertEqual(A.guard_roster(rec,['packet','material','path']),{'packet','material','path'});self.assertEqual(A.guard_roster(rec,['material','path']),set())
            with self.assertRaises(Exception):A.guard_roster(rec,['packet','material'])
            A.approved_source_root(m,rec,'material')
            put('derived',dict(format=A.MATERIAL),parents=['material']);rec['derived']=(m.file('derived'),m.d['artifacts']['derived'])
            with self.assertRaises(Exception):A.approved_source_root(m,rec,'derived')
if __name__=='__main__':unittest.main(verbosity=2)
