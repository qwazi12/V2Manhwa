"""Original numerical world calibration controls; no live measurement or keys."""
import copy,sys,tempfile,unittest,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from world import swept_world_authority as A
from f6_motion import fixture,numeric_skeleton,S
import numpy as np

def docs(P,stage,M):
    expected=A.SBA.commitment(M);w=A.work(P,stage,expected);n=M['samples_n']
    common=dict(capture_class='SYNTHETIC_NUMERIC',plan_sha256=w['plan_sha256'],stage_sha256=w['stage_sha256'],motion_commitment=expected,hz=w['hz'],interval_start_i=w['interval_start_i'],instrument='synthetic fixture not actual instrument',source_identity='original independent numeric control',method='synthetic-only finite model/path check',source_reference='fixture-document-only')
    materials={};ob={}
    for o in M['objects']:
        oid=o['id'];faces=[f for f in M['surfaces'] if f['object']==oid];solid=oid in {p['id'] for p in stage['things']}
        materials[oid]=dict(**common,format=A.MATERIAL,object=oid,topology='CLOSED_CONVEX_VOLUME' if solid else 'FINITE_OPEN_SURFACES',material_coverage='FULL_FINITE_PHYSICAL_BOUNDARY_OUTER_CONTAINMENT',native_material_source=w['objects'][oid]['material_source'],
            faces=[dict(surface=f,role='MATERIAL_BOUNDARY' if solid else 'SUPPORT_CANDIDATE',material_reference='synthetic material document',outer_error_m=.002,evidence_ref='synthetic-only') for f in faces])
        ob[oid]=dict(geometry_sha256=A.GR.geometry_digest(faces),static=o['static'],expected_transforms=copy.deepcopy(o['transforms']),evidence_ref='synthetic continuous reference',intervals=[dict(i=i,origin_error_m=.003,orientation_error_rad=.01,max_model_origin_travel_m=.1,max_model_rotation_rad=.1,evidence_ref='synthetic interval bound') for i in range(n-1)])
    return materials,dict(**common,format=A.PATH_SOURCE,interpolant=A.INTERPOLANT,coverage='COMPLETE_CONTINUOUS_NATIVE_INTERVAL_RIGID_WORLD_BOUNDARY',objects=ob)

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();root=Path(cls.tmp.name);paths={k:numeric_skeleton(root,k) for k in ('small','tall')};cls.controls=[]
        for k in (0,1):
            P,L,stage=fixture(k)
            # Fixture-only explicit documentary material identities, not a
            # new real source grant or empirical claim.
            for f in stage['surfaces']:f['material']='synthetic-stone' if not k else 'synthetic-wood-floor'
            for p in stage['things']:
                p['material']='synthetic-material-'+p['id'];p['material_source']=dict(id=p['material'],source='synthetic fixture',sha256='a'*64)
            M,why=S.solve(stage,paths);assert M is not None,why
            mat,path=docs(P,stage,M);cls.controls.append((P,stage,M,mat,path))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_actual_native_world_model_controls(self):
        for k,(P,S,M,mat,path) in enumerate(self.controls):
            d=A.numeric(P,S,M,mat,path,capture='SYNTHETIC_NUMERIC')
            self.assertFalse(d['actual_body_world_clearance']);self.assertFalse(d['real_measurement_authority']);self.assertFalse(d['production_release'])
            self.assertEqual(set(d['objects']),{q['id'] for q in M['objects']})
            for o in d['objects'].values():
                self.assertEqual(len(o['intervals']),M['samples_n']-1)
                for s in o['geometries'].values():self.assertGreater(s['radius_m'],0.)
                for r in o['intervals']:
                    for sid,q in r['shapes'].items():
                        radius=o['geometries'][sid]['radius_m'];self.assertAlmostEqual(q['source_outer_path_error_upper_m'],.002+.003+2*radius*np.sin(.01/2))
            self.assertTrue(any(o['topology']=='FINITE_OPEN_SURFACES' for o in d['objects'].values()))
            if k:self.assertTrue(any(o['topology']=='CLOSED_CONVEX_VOLUME' for o in d['objects'].values()))
            print('WORLD SOURCE MODEL',k,{oid:(len(o['intervals']),list(o['geometries'])) for oid,o in d['objects'].items()},flush=True)
    def test_shared_world_shape_bounds_for_both_consumers(self):
        for k,(P,S,M,mat,path) in enumerate(self.controls):
            d=A.numeric(P,S,M,mat,path,capture='SYNTHETIC_NUMERIC');b=A.WorldBounds(M,d)
            shapes=[(oid,sid) for oid,o in d['objects'].items() for sid in o['geometries']]
            self.assertTrue(b.diagnostic_only);self.assertIsNone(b.source_review_sha256)
            for oid,sid in shapes:
                r=b.one(oid,sid,0);self.assertFalse(r['actual_clearance_proved'])
                self.assertAlmostEqual(r['outer_error_upper_m'],d['objects'][oid]['intervals'][0]['shapes'][sid]['source_outer_path_error_upper_m'])
                with self.assertRaises(ValueError):b.one(oid,sid,M['samples_n']-1)
                with self.assertRaises(ValueError):b.one(oid,'foreign',0)
            if k:
                x,y=shapes[:2];q=b.pair(*x,*y,0)
                self.assertAlmostEqual(q['source_outer_path_error_sum_m'],b.one(*x,0)['outer_error_upper_m']+b.one(*y,0)['outer_error_upper_m'])
                self.assertFalse(q['actual_contact_or_force_approved'])
                with self.assertRaises(ValueError):b.pair(*x,*x,0)
            for fault in ('radius','tick','travel','error','shape'):
                z=copy.deepcopy(d);oid,sid=shapes[0]
                if fault=='radius':z['objects'][oid]['geometries'][sid]['radius_m']+=1
                elif fault=='tick':z['objects'][oid]['intervals'][0]['i']=1
                elif fault=='travel':z['objects'][oid]['intervals'][0]['shapes'][sid]['model_travel_upper_m']+=1
                elif fault=='error':z['objects'][oid]['intervals'][0]['shapes'][sid]['source_outer_path_error_upper_m']=0.
                else:z['objects'][oid]['geometries'].pop(sid)
                with self.subTest(fault=fault),self.assertRaises(ValueError):A.WorldBounds(M,z)
    def test_continuous_moving_object_envelope(self):
        # Independent simple nonzero finite object path primitive, no source
        # claim that the actual stationary prop was transported.
        from gates import swept_world_support as Q
        from character import skeleton as SK
        w=dict(interval_start_i=[0,1]);o='fixture-object'
        model=dict(geometry_sha256='a'*64,static_transform=None,opening_surface=None,geometries={o+'/closed-volume':dict(radius_m=.2,outer_error_m=.004)})
        q=SK.to_quaternion(SK.root_matrix(40,0,0));path=dict(geometry_sha256='a'*64,static=False,expected_transforms=[dict(p=[0,0,0],q=[1,0,0,0]),dict(p=[.12,0,0],q=q)],evidence_ref='synthetic path',intervals=[dict(i=0,origin_error_m=.005,orientation_error_rad=.02,max_model_origin_travel_m=.13,max_model_rotation_rad=.8,evidence_ref='synthetic interval')])
        r=A.path_rows(path,w,o,model)[0];self.assertAlmostEqual(r['origin_travel_m'],.12);self.assertAlmostEqual(r['rotation_rad'],np.deg2rad(40))
        self.assertAlmostEqual(r['shapes'][o+'/closed-volume']['model_travel_upper_m'],.12+.2*np.deg2rad(40))
        self.assertAlmostEqual(r['shapes'][o+'/closed-volume']['source_outer_path_error_upper_m'],.009+.4*np.sin(.01))
        # Independently sampled rigid model vertex arc, never exceeds bound.
        obj=Q.WorldObject(dict(id=o,static=False,transforms=path['expected_transforms']),2);v=np.array([.2,0,0]);last=v;distance=0.
        for u in np.linspace(0,1,101):
            p,R,_=obj.at(0,u);world=R@v+p;distance+=np.linalg.norm(world-last);last=world
        self.assertLessEqual(distance,r['shapes'][o+'/closed-volume']['model_travel_upper_m']+1e-8)
        bad=copy.deepcopy(path);bad['intervals'][0]['max_model_rotation_rad']=.1
        with self.assertRaises(ValueError):A.path_rows(bad,w,o,model)
    def test_disposable_signed_source_guard_and_independence(self):
        from manifest import Manifest
        from gateset import Ctx
        from character.common import signed
        import keys
        P,S,M,materials,path=self.controls[1]
        with tempfile.TemporaryDirectory() as t:
            base=Path(t).resolve();h=base/'project';h.mkdir();trust,people=keys.make(base/'keys',{'author':'reviewer','reviewer':'reviewer','owner':'owner'})
            m=Manifest(h/'manifest.json',project='original-world-calibration',trust=trust)
            def put(i,k,d,parents=()):
                f=h/(i+'.json');f.write_bytes(A.W.canon(d)+b'\n');m.register(i,k,f.name,parents=parents);return A.PC.pin(m.d['artifacts'][i])
            p=put('plan','plan-2',P);s=put('stage','stage',S,['plan'])
            p=A.SI.target('plan','plan-2',p['version'],P);s=A.SI.target('stage','stage',s['version'],S)
            refs={oid:put('mat-'+str(n),'data',doc) for n,(oid,doc) in enumerate(materials.items())};pp=put('path','data',path)
            d=dict(format=A.PACKET,capture_class='SYNTHETIC_NUMERIC',project_identity=m.source_scope()['identity'],plan=p,stage=s,materials=refs,path=pp,motion_commitment=A.SBA.commitment(M),author='author',author_statement=None,approval=None)
            def sign(f,who):return signed(f,people[who],'2026-12-31T00:00:00Z',uuid.uuid4().hex)
            d['author_statement']=sign(A.author_facts(d,m.project,s),'author');d['approval']=sign(A.reviewer_facts(d,m.project,s),'reviewer')
            put('packet','data',d);m.source('DISPOSABLE original numerical world calibration fixture',True,people['owner'])
            owner=m.d['source']['key_id'];self.assertTrue(A.verify_signers(d,m.project,s,trust,{},owner))
            rec={i:(m.file(i),v) for i,v in m.d['artifacts'].items()};guards=['packet','path',*[q['id'] for q in refs.values()]]
            self.assertEqual(A.guard_roster(rec,guards),set(guards))
            with self.assertRaises(ValueError):A.guard_roster(rec,guards[:-1])
            for i in guards:A.SBA.approved_source_root(m,rec,i)
            for fault in ('role','source-owner-alias','packet-edit','replay','stage'):
                q=copy.deepcopy(d);stage=s;ledger={};src_owner=owner
                if fault=='role':q['approval']=sign(A.reviewer_facts(q,m.project,s),'author')
                elif fault=='source-owner-alias':src_owner=q['approval']['key_id']
                elif fault=='packet-edit':q['motion_commitment']='0'*64
                elif fault=='replay':ledger[q['author_statement']['event']]='0'*64
                else:stage=dict(s,version=2)
                with self.subTest(fault=fault),self.assertRaises(ValueError):A.verify_signers(q,m.project,stage,trust,ledger,src_owner)
            c=Ctx(ROOT,dict(name=m.project),m.path,m=m,id=None)
            # Genuine disposable signatures and source grant cannot make
            # synthetic or relabeled source data a live authority.
            with self.assertRaisesRegex(A.PC.Hold,'synthetic'):A.review_scope(m,c,rec,['plan','stage'],guards)
            d['capture_class']='INDEPENDENT_MEASURED';put('packet','data',d)
            rec['packet']=(m.file('packet'),m.d['artifacts']['packet'])
            with self.assertRaisesRegex(A.PC.Hold,'disposable fixture trust'):A.review_scope(m,c,rec,['plan','stage'],guards)
            self.assertFalse(m.source_ok())
    def test_registered_stable_world_source_intent_two_native_scenes(self):
        from unittest.mock import patch
        from regress import approved_native as NativeFixture
        from motion import approved_native as N,layout_approved as L,layout_requirements_record as MR
        from studio import native_gates as NG
        from character.common import signed
        import signer as SG
        cases=(dict(text='A courier walks along a path.',actors={'courier':('tall',0,0,0)},props={},route=('path',0,.4)),
               dict(text='In a hallway, a clerk waits.',actors={'clerk':('small',0,0,0)},props={}))
        for case in cases:
            # Simulated upstream art standing ONLY. Actual current adaptive
            # source/plan/stage replay and disposable signed roots are real.
            with patch.object(L.PC,'approved'),patch.object(L,'rig_guard'),patch.object(L,'current_actor_bindings',return_value=[]):
                m,project,put,stage,rigs,sheets,arts=NativeFixture.Tests.fixture(self,case,wait=True)
                old=stage(N,N.STAGE,'stage',['plan','layout'],[])
                self.assertEqual(NG.stage(old)[0]['verdict'],'PASS',NG.stage(old))
                prev=A.PC.pin(m.d['artifacts']['stage']);raw=old.file.read_bytes();old_event=m.d['source']['event']
                P=L.CEL.read(m.file('plan'));S0=L.CEL.read(old.file)
                owner=SG.Signer(m.root.parent/'keys-temp'/'keys'/'fixture-owner','fixture-owner')
                reviewer=SG.Signer(m.root.parent/'keys-temp'/'keys'/'fixture-reviewer','fixture-reviewer')
                wanted=copy.deepcopy(A.PC.selected(m.d['artifacts']['review']))
                refs={}
                for n,obj in enumerate(S0['objects']):
                    i='world-source-material-'+str(n);put(i,'data',dict(format=A.MATERIAL,capture_class='SYNTHETIC_NUMERIC',object=obj['id'],fixture_note='structural intent only; NO measurement or material authority'));refs[obj['id']]=A.PC.pin(m.d['artifacts'][i])
                put('world-source-path','data',dict(format=A.PATH_SOURCE,capture_class='SYNTHETIC_NUMERIC',fixture_note='structural intent only; no continuous measurement'))
                d=dict(format=A.PACKET,capture_class='SYNTHETIC_NUMERIC',project_identity=m.source_scope()['identity'],
                       plan=A.SI.target('plan','plan-2',m.d['artifacts']['plan']['version'],P),
                       stage=A.SI.target('stage','stage',prev['version']+1,S0),materials=refs,
                       path=A.PC.pin(m.d['artifacts']['world-source-path']),motion_commitment='a'*64,
                       author='fixture-owner',author_statement=None,approval=None)
                def sign(f,person):return signed(f,person,'2026-12-31T00:00:00Z',uuid.uuid4().hex)
                d['author_statement']=sign(A.author_facts(d,m.project,d['stage']),owner)
                d['approval']=sign(A.reviewer_facts(d,m.project,d['stage']),reviewer)
                put('world-source-packet','data',d)
                self.assertFalse(m.source_ok())
                m.source('disposable source renewal for world semantic intent controls only',True,owner)
                self.assertTrue(m.source_ok());self.assertNotEqual(old_event,m.d['source']['event'])
                self.assertEqual(NG.stage(old)[0]['verdict'],'FAIL')
                stage(MR,MR.REQUEST,'metric-work',['story','plan','src-record'],[])
                stage(MR,MR.CANDIDATE,'metric-candidate',['metric-work',*wanted],arts)
                rev=stage(L,L.REVIEW,'review',wanted,arts);rd=L.CEL.read(rev.file)
                for gate,rule,who in [(L.OWNER,L.OWNER_RULE,owner),(L.REVIEWER,L.SRC_RULE,reviewer)]:m.record('review',gate,'PASS',L.decision(gate,rd),rule,by=who)
                stage(L,L.CONSTRAINT,'constraints',['review','plan',*rigs],arts)
                stage(L,L.LAYOUT,'layout',['constraints','plan',*rigs],[*arts,'metric-candidate'])
                now=stage(N,N.STAGE,'stage',['plan','layout'],[])
                self.assertEqual(NG.stage(now)[0]['verdict'],'PASS',NG.stage(now))
                current=A.PC.pin(m.d['artifacts']['stage'])
                self.assertEqual(raw,now.file.read_bytes());self.assertNotEqual(prev['fp'],current['fp'])
                self.assertEqual(current['version'],d['stage']['version'])
                direct=['plan','layout','stage',*rigs,*sheets,*arts,'segment-model']
                guards=['world-source-packet','world-source-path',*[q['id'] for q in refs.values()]]
                live,c,rec=N.TREE.selected_tree(m,ROOT,project,direct,guards)
                self.assertEqual(A.guard_roster(rec,guards),set(guards))
                for i in guards:A.SBA.approved_source_root(live,rec,i)
                bind=A.current_intent_binding(live,c,rec,direct,guards,'world-source-packet')
                self.assertEqual(bind['actual_stage'],current);self.assertEqual(bind['actual_plan'],A.PC.pin(m.d['artifacts']['plan']))
                self.assertEqual(bind['actual_layout'],A.PC.pin(m.d['artifacts']['layout']))
                self.assertEqual(bind['source_event'],m.d['source']['event'])
                self.assertNotEqual(A.SI.signing_target(d['stage'])['fp'],current['fp'])
                self.assertTrue(A.verify_signers(d,m.project,d['stage'],m.trust,{},m.d['source']['key_id']))
                # Structural binding and fixture signatures must not confer
                # real material or measurement authorization.
                with self.assertRaisesRegex(A.PC.Hold,'synthetic'):A.review_scope(live,c,rec,direct,guards)
                for old_pin in (prev,current):
                    with self.assertRaises(ValueError):A.verify_signers(d,m.project,old_pin,m.trust,{},m.d['source']['key_id'])
                put('foreign-stage','stage',now.file.read_bytes(),['plan','layout'])
                foreign=['foreign-stage' if i=='stage' else i for i in direct]
                ll,cc,rr=N.TREE.selected_tree(m,ROOT,project,foreign,guards)
                with self.assertRaisesRegex(ValueError,'not exact direct selected'):A.current_intent_binding(ll,cc,rr,foreign,guards,'world-source-packet')
                put('old-world-packet','data',dict(d,format=A.LEGACY_PACKET,stage=prev));oldrec={'old-world-packet':(m.file('old-world-packet'),m.d['artifacts']['old-world-packet'])}
                with self.assertRaisesRegex(ValueError,'obsolete'):A.guard_roster(oldrec,['old-world-packet'])
                print('WORLD SOURCE STABLE',case['text'],prev['version'],current['version'],prev['sha256']==current['sha256'],prev['fp']!=current['fp'],flush=True)
    def test_exact_material_and_path_negative_controls(self):
        P,S,M,mat,path=self.controls[1];expected=A.SBA.commitment(M);oid=next(iter(mat));face=mat[oid]['faces'][0]['surface']['id']
        for fault in ('missing-object','missing-face','wrong-material','geometry','support','path-gap','path-clock','path-origin','commitment','unknown','fake-measured'):
            x=copy.deepcopy(mat);y=copy.deepcopy(path)
            if fault=='missing-object':x.pop(oid)
            elif fault=='missing-face':x[oid]['faces'].pop()
            elif fault=='wrong-material':x[oid]['faces'][0]['surface']['material']='swapped'
            elif fault=='geometry':x[oid]['faces'][0]['surface']['local'][0][0]+=1
            elif fault=='support':
                floor=next(z for z in x.values() if z['topology']=='FINITE_OPEN_SURFACES');floor['faces'][0]['role']='MATERIAL_BOUNDARY'
            elif fault=='path-gap':y['objects'][oid]['intervals'].pop()
            elif fault=='path-clock':y['objects'][oid]['intervals'][0]['i']=1
            elif fault=='path-origin':y['objects'][oid]['expected_transforms'][0]['p'][0]+=1
            elif fault=='commitment':y['motion_commitment']='b'*64
            elif fault=='unknown':x[oid]['faces'][0]['outer_error_m']=None
            elif fault=='fake-measured':
                for q in x.values():q['capture_class']='INDEPENDENT_MEASURED'
                y['capture_class']='INDEPENDENT_MEASURED'
            with self.subTest(fault=fault),self.assertRaises(ValueError):A.validate(P,S,x,y,expected,capture='INDEPENDENT_MEASURED' if fault=='fake-measured' else 'SYNTHETIC_NUMERIC')
        # Even a fully resealed synthetic path cannot move a passive set
        # prop whose exact independent source directs no transport.
        moved=copy.deepcopy(M);ob=next(o for o in moved['objects'] if o['id']=='clock')
        ob['static']=False;ob['transforms']=[copy.deepcopy(ob['transforms'][0]) for _ in moved['samples']];ob['transforms'][-1]['p'][0]+=.01
        x,y=docs(P,S,moved)
        with self.assertRaisesRegex(A.PC.Hold,'lacks exact explicit source transport'):A.validate(P,S,x,y,A.SBA.commitment(moved),capture='SYNTHETIC_NUMERIC')
        bad=copy.deepcopy(M);bad['objects'][0]['transforms'][0]['p'][0]+=1
        with self.assertRaises(ValueError):A.numeric(P,S,bad,mat,path,capture='SYNTHETIC_NUMERIC')
if __name__=='__main__':unittest.main(verbosity=2)
