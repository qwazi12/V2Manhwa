"""Independent native camera gate on two actual generic solved stories, and
synthetic short camera-only fault fixtures. No renderer, production media or
external model. Run python3 regress/f6_camera_gate.py."""
import copy, json, math, os, sys, tempfile, unittest, shutil
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('VECLIB_MAXIMUM_THREADS','1')
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import f6_motion as F
import motion_camera as G
from studio.manifest import Manifest, reviewable

def failed(rows,rule):return [x for x in rows if x['rule']==rule and x['verdict']=='FAIL']
def reviewed(rows,rule):return [x for x in rows if x['rule']==rule and x['verdict']=='NEEDS REVIEW']
def seal(P):P['plan_sha256']=G.digest({k:v for k,v in P.items() if k!='plan_sha256'},False)
def bind(P,S,M,C):
    seal(P);S['source']['plan_sha256']=P['plan_sha256'];M['parents']['stage']=G.digest(S)
    C['parents']=dict(stage_sha256=G.digest(S),motion_sha256=G.digest(M))
def put_camera(row,eye,target,fov,w,h):
    # Independent test-side projection from actual eye and target. Do not call
    # the production camera generator or its projection function.
    E=np.array(eye,float);d=np.array(target,float)-E;d/=np.linalg.norm(d)
    right=np.cross(d,np.array([0.,1.,0.]));right/=np.linalg.norm(right);down=np.cross(d,right)
    focal=w/(2*math.tan(math.radians(fov)*.5))
    A=np.stack([focal*right+w/2*d,focal*down+h/2*d,d])
    row.update(matrix=np.column_stack([A,-A@E]).tolist(),eye_m=E.tolist(),target_m=list(map(float,target)),horizontal_fov_deg=fov)
def clip(P,S,M,C,n=40):
    """Camera-only controls: shorten source track and reseal exact changed
    parent records. Not claiming screenplay timing or an approved story."""
    P,S,M,C=copy.deepcopy((P,S,M,C))
    P['timing']['frames']=n//10;P['shots'][0]['f']=[0,n//10];S['samples_n']=M['samples_n']=C['samples_n']=n+1
    S['shots'][0]['i']=[0,n];M['samples']=M['samples'][:n+1]
    for o in M['objects']:
        if not o['static']:o['transforms']=o['transforms'][:n+1]
    sid=S['shots'][0]['id'];C['samples'][sid]=C['samples'][sid][:n]
    bind(P,S,M,C);return P,S,M,C

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.paths={n:F.numeric_skeleton(cls.root,n) for n in ('tall','small')};cls.controls=[]
        for k in range(2):
            P,L,S=F.fixture(k);M,C,ref=F.S.solve_bundle(S,cls.paths)
            if M is None:raise AssertionError(str(ref))
            cls.controls.append((P,S,M,C))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):self.P,self.S,self.M,self.C=clip(*self.controls[0]);self.sid=self.S['shots'][0]['id']
    def run_check(self):return G.check(self.C,self.S,self.M,self.P,base=self.root)
    def rebind(self):bind(self.P,self.S,self.M,self.C)
    def test_two_unrelated_story_controls(self):
        for P,S,M,C in self.controls:
            rows=G.check(C,S,M,P,base=self.root)
            self.assertFalse(any(x['verdict']=='FAIL' for x in rows),[(r['rule'],r['observed']) for r in rows])
            self.assertTrue(reviewed(rows,'MCAM-01') and reviewed(rows,'MCAM-09'))
            for k in ('MCAM-02','MCAM-03','MCAM-04','MCAM-05','MCAM-06','MCAM-07'):
                self.assertTrue(any(x['rule']==k and x['verdict']=='PASS' for x in rows),k)
            clock=G.MotionClock.from_motion(M)
            ids={r['i'] for q in C['samples'].values() for r in q}
            for fps in (24,48,60):
                self.assertEqual(len(clock.full_export(fps)),fps*3);self.assertTrue(set(clock.full_export(fps))<=ids)
            tick=next(x for x in rows if x['rule']=='MCAM-02')
            self.assertEqual(tick['native_hz'],[240,1]);self.assertEqual(tick['export_fps'],[24,48,60])
    def test_reviewability_complete_vs_missing(self):
        rows=self.run_check()
        a=next(x for x in rows if x['rule']=='MCAM-09')
        self.assertEqual(a['evidence']['kind'],'proxy');self.assertTrue(reviewable(a),a)
        axis=next(x for x in rows if x['rule']=='MCAM-08')
        self.assertEqual(axis['verdict'],'PASS');self.assertTrue(axis['axis_not_applicable'])
        rows=G.check(self.C,self.S,self.M,self.P)
        a=next(x for x in rows if x['rule']=='MCAM-09')
        self.assertEqual(a['evidence']['kind'],'declared');self.assertFalse(reviewable(a),a)
        self.assertTrue(a['missing_units'])
        self.P['shots'][0]['axis']={'left':'unrelated','right':'unrelated'};self.rebind()
        a=next(x for x in self.run_check() if x['rule']=='MCAM-08')
        self.assertEqual(a['verdict'],'NEEDS REVIEW');self.assertFalse(reviewable(a),a)
        self.setUp();self.P['shots'][0]['compose']='';self.rebind()
        a=next(x for x in self.run_check() if x['rule']=='MCAM-09')
        self.assertEqual(a['evidence']['kind'],'declared');self.assertFalse(reviewable(a),a)
    def test_extra_missing_reordered_native_frame(self):
        for what in ('extra','missing','duplicate','reorder','float'):
            self.setUp();r=self.C['samples'][self.sid]
            if what=='extra':r.append(dict(r[-1],i=r[-1]['i']+1))
            elif what=='missing':r.pop(12)
            elif what=='duplicate':r[12]['i']=r[11]['i']
            elif what=='reorder':r[12],r[13]=r[13],r[12]
            else:r[12]['i']=12.0
            self.assertTrue(failed(self.run_check(),'MCAM-02'),what)
    def test_wrong_plan_seal_and_stage_shot_binding(self):
        self.P['shots'][0]['size']='full';self.assertTrue(failed(self.run_check(),'MCAM-01'))
        self.rebind();self.assertTrue(failed(self.run_check(),'MCAM-01'))
    def test_wrong_camera_motion_binding(self):
        self.C['parents']['motion_sha256']='0'*64;self.assertTrue(failed(self.run_check(),'MCAM-01'))
    def test_wrong_look_metadata_and_bad_matrix(self):
        r=self.C['samples'][self.sid][12];r['target_m']=[r['eye_m'][i]*2-r['target_m'][i] for i in range(3)]
        self.assertTrue(failed(self.run_check(),'MCAM-03'))
        self.setUp();r=self.C['samples'][self.sid][12];r['matrix'][0][0]*=-1
        self.assertTrue(failed(self.run_check(),'MCAM-03'))
    def test_wrong_lens_metadata(self):
        self.C['samples'][self.sid][12]['horizontal_fov_deg']+=2
        self.assertTrue(failed(self.run_check(),'MCAM-03'))
    def test_subject_clipped_behind_near_plane(self):
        r=self.C['samples'][self.sid][12];root=next(iter(self.M['samples'][12]['actors'].values()))['root']['p']
        E=np.array(root)+[0,.03,.055];T=np.array(root)+[0,.03,0]
        put_camera(r,E,T,r['horizontal_fov_deg'],self.C['width'],self.C['height'])
        # Forged favourable self-report must not establish actual framing.
        self.C['shots'][0]['max_height_fraction']=.5
        self.assertTrue(failed(self.run_check(),'MCAM-04'))
    def test_capsule_clips_when_joint_centres_still_inside(self):
        r=self.C['samples'][self.sid][12];w,h=self.C['width'],self.C['height'];cam=G.read_projection(r,w,h)
        J=np.array(list(next(iter(self.M['samples'][12]['actors'].values()))['joints'].values()))
        # Shift eye and target laterally until max joint x is 2 pixels from edge.
        E=np.array(r['eye_m']);T=np.array(r['target_m']);right=cam['r'];lo,hi=-10.,0.
        for _ in range(50):
            shift=(lo+hi)/2
            tr=dict(r);put_camera(tr,E+shift*right,T+shift*right,r['horizontal_fov_deg'],w,h)
            px,z=G.projected(G.read_projection(tr,w,h),J)
            if px[:,0].max()>w-2:lo=shift
            else:hi=shift
        put_camera(r,E+hi*right,T+hi*right,r['horizontal_fov_deg'],w,h)
        px,z=G.projected(G.read_projection(r,w,h),J)
        self.assertTrue((px>=0).all() and (px<np.array([w,h])).all())
        self.assertTrue(failed(self.run_check(),'MCAM-04'))
    def test_static_pose_manipulated_coherently_but_jitter(self):
        r=self.C['samples'][self.sid][12];delta=np.array([.04,0,0])
        put_camera(r,np.array(r['eye_m'])+delta,np.array(r['target_m'])+delta,r['horizontal_fov_deg'],self.C['width'],self.C['height'])
        fs=self.run_check();self.assertTrue(failed(fs,'MCAM-06'));self.assertTrue(failed(fs,'MCAM-07'))
    def test_wrong_requested_angle_or_motion_type(self):
        self.P['shots'][0]['angle']=self.S['shots'][0]['angle']='eye';self.rebind()
        self.assertTrue(failed(self.run_check(),'MCAM-05'))
        self.setUp();self.P['shots'][0]['move']=self.S['shots'][0]['move']='dolly in';self.rebind()
        self.assertTrue(failed(self.run_check(),'MCAM-06'))
    def test_full_native_path_rejects_returning_orthogonal_excursion(self):
        # Two unrelated, actually solved native source fixtures. The authored
        # motion request changes; the source action/actors/geometry/clock do not.
        for k,move in enumerate(('dolly in','boom')):
            for fault in (False,True):
                with self.subTest(source=F.STORIES[k],move=move,fault=fault),tempfile.TemporaryDirectory() as t:
                    P,S,M,C=copy.deepcopy(self.controls[k]);S['shots'][0]['move']=P['shots'][0]['move']=move
                    shot=S['shots'][0]['id'];rows=C['samples'][shot];w,h=C['width'],C['height'];base=G.read_projection(rows[0],w,h)
                    eye=base['eye'];target=np.array(rows[0]['target_m']);direction=base['d'] if k==0 else np.array([0.,1.,0.])
                    for j,r in enumerate(rows):
                        x=j/(len(rows)-1);phase=.5-.5*math.cos(math.pi*x)
                        delta=direction*.08*phase+(base['r']*.15*math.sin(math.pi*x)**2 if fault else np.zeros(3))
                        put_camera(r,eye+delta,target+delta,base['fov'],w,h)
                    bind(P,S,M,C)
                    root=Path(t);manifest=Manifest(root/'manifest.json','synthetic-camera-path')
                    rig=next(iter(M['skeletons'].values()));name=Path(rig['path']).name
                    shutil.copyfile(self.root/name,root/name);manifest.register('rig','skeleton',name,draft=True)
                    for i,obj,kind,parents in [('plan',P,'plan',[]),('stage',S,'stage',['plan']),('motion',M,'motion',['stage','rig']),('camera',C,'camera',['plan','stage','motion','rig'])]:
                        path=root/(i+'.json');path.write_bytes(G.canon(obj));manifest.register(i,kind,path.name,parents=parents,draft=True)
                    got=G.gate(SimpleNamespace(id='camera',m=manifest,file=root/'camera.json'))
                    f=next(r for r in got if r['rule']=='MCAM-06');self.assertEqual(f['verdict'],'FAIL' if fault else 'PASS',f)
                    self.assertTrue(any(r['rule']=='MCAM-01' and r['verdict']=='PASS' for r in got))
                    self.assertFalse(any(r['verdict']=='FAIL' for r in got if r['rule']!='MCAM-06'),got)
                    art=next(r for r in got if r['rule']=='MCAM-09')
                    self.assertEqual(reviewable(art),not fault)
                    if fault:self.assertIn('0.1500 m',f['observed'])
    def test_truck_full_path_and_curved_tracking_distinct(self):
        # Independently measured positions/directions. Tracking schema allows
        # subject-following paths; a pure perpendicular truck does not allow
        # an intervening vertical excursion.
        eye=np.array([[0.,1.,0.],[.04,1.15,0.],[.08,1.,0.]])
        cams=[dict(eye=e,d=np.array([0.,0.,1.]),k=100.) for e in eye]
        self.assertEqual(G.motion_semantics('truck',cams,eye)[0],'FAIL')
        self.assertEqual(G.motion_semantics('tracking',cams,eye)[0],'PASS')
        straight=[dict(c,eye=np.array([e[0],1.,0.])) for c,e in zip(cams,eye)]
        self.assertEqual(G.motion_semantics('truck',straight,eye)[0],'PASS')
    def test_fixed_axis_perspective_two_source_plans(self):
        from f5_generality import contract
        from f6_continuity_directives import CASES
        from motion import layout as L
        # Original native two-shot source plans have an exact fixed-side rule.
        # A raised, oblique view of actors of different height can maintain
        # projected x order across the physical line (not a true same-side cut).
        for k,case in enumerate(CASES):
            source=F.story.text_source(case['text']);p=F.planner.make(source,delivery_rates=(24,48,60))
            raw,ct,ss=contract(p,case,self.paths);s=F.ST.from_plan(p,L.generate(raw,ct,ss)['layout'])
            m,c,why=F.S.solve_bundle(s,self.paths);self.assertIsNotNone(m,why)
            for fault in (False,True):
                with self.subTest(source=case['text'],fault=fault),tempfile.TemporaryDirectory() as t:
                    P,S,M,C=copy.deepcopy((p,s,m,c));q=S['shots'][-1];Q=P['shots'][-1];i=q['i'][0]
                    self.assertEqual(Q['axis']['rule'],G.FIXED_AXIS_RULE)
                    if fault:
                        geom=G.Geometry(M,self.root);ids=[q['axis']['left'],q['axis']['right']];focus=q['subject'][0];fov=35. if k==0 else 32.
                        Q.update(size='full',angle='high',move='static',lens=36/(2*math.tan(math.radians(fov/2))),extra=[])
                        q.update(size=Q['size'],angle=Q['angle'],move=Q['move'],lens=Q['lens'],subject=[focus])
                        a,b=[np.array(list(M['samples'][i]['actors'][w]['joints'].values())).mean(0) for w in ids]
                        u=(b-a)*[1,0,1];u/=np.linalg.norm(u);normal=np.cross(u,[0,1.,0]);mid=(a+b)/2
                        pts,_,_,_=geom.get(focus,i,'full',None);centre=(pts.min(0)+pts.max(0))/2
                        eye=mid-normal*.2+u*(2.5 if k==0 else -2.5)+[0,3.,0];target=centre-normal*.4
                        for row in C['samples'][q['id']]:put_camera(row,eye,target,fov,C['width'],C['height'])
                        bind(P,S,M,C)
                    # Independent per-native-tick signed physical line and screen gap.
                    signed=[];screen=[]
                    for sq in S['shots']:
                        signs=[];gaps=[]
                        for row in C['samples'][sq['id']]:
                            i=row['i'];actors=[M['samples'][i]['actors'][sq['axis'][v]] for v in ('left','right')]
                            a,b=[np.array(r['root']['p']) for r in actors];flat=(b-a)*[1,0,1];normal=np.cross(flat,[0,1.,0]);normal/=np.linalg.norm(normal)
                            signs.append(float((np.array(row['eye_m'])-a)@normal))
                            names=G.ROI.get(sq['size'],tuple(actors[0]['joints']))
                            coords=[np.array([r['joints'][n] for n in names]).mean(0) for r in actors]
                            uv=np.column_stack([coords,np.ones(2)])@np.array(row['matrix']).T
                            gaps.append(float(uv[1,0]/uv[1,2]-uv[0,0]/uv[0,2]))
                        signed.append(signs);screen.append(gaps)
                    self.assertGreater(min(signed[0]),1.)
                    self.assertGreater(min(screen[-1]),10.)
                    if fault:self.assertLess(max(signed[-1]),-.1)
                    else:self.assertGreater(min(signed[-1]),1.)
                    root=Path(t);manifest=Manifest(root/'manifest.json','synthetic-axis-perspective');rigids=[]
                    for rid in sorted({Path(v['path']).stem for v in M['skeletons'].values()}):
                        name=rid+'.json';shutil.copyfile(self.root/name,root/name);ident='rig-'+rid
                        manifest.register(ident,'skeleton',name,draft=True);rigids.append(ident)
                    for ident,obj,kind,parents in [('plan',P,'plan',[]),('stage',S,'stage',['plan']),('motion',M,'motion',['stage',*rigids]),('camera',C,'camera',['plan','stage','motion',*rigids])]:
                        path=root/(ident+'.json');path.write_bytes(G.canon(obj));manifest.register(ident,kind,path.name,parents=parents,draft=True)
                    got=G.gate(SimpleNamespace(id='camera',m=manifest,file=root/'camera.json'))
                    axis=next(r for r in got if r['rule']=='MCAM-08' and r['shot']==q['id'])
                    self.assertEqual(axis['verdict'],'FAIL' if fault else 'PASS',axis)
                    self.assertTrue(any(r['rule']=='MCAM-01' and r['verdict']=='PASS' for r in got))
                    self.assertFalse(any(r['verdict']=='FAIL' for r in got if r is not axis),got)
                    art=next(r for r in got if r['rule']=='MCAM-09' and r['shot']==q['id'])
                    self.assertEqual(reviewable(art),not fault)
                    if fault:
                        self.assertEqual(axis['fault_samples'],list(range(*q['i'])))
                        self.assertIn('0 sample(s) violate measured left/right order',axis['observed'])
    def test_physical_axis_rederived_from_moving_roots_and_degenerate(self):
        # No static first-frame axis assumption. Rotating/moving baseline
        # can change side for a stationary camera even with valid root data.
        eye=np.array([1.,2.,1.]);a=np.array([0.,0.,0.]);b=np.array([2.,0.,0.])
        self.assertGreater(G.physical_axis_side(eye,a,b),0)
        self.assertLess(G.physical_axis_side(eye,a,np.array([0.,0.,2.])),0)
        self.assertAlmostEqual(G.physical_axis_side(eye,a,np.array([1.,0.,1.])),0.)
        with self.assertRaises(ValueError):G.physical_axis_side(eye,a,np.array([0.,2.,0.]))
    def test_axis_declared_pair_order(self):
        who=self.S['shots'][0]['subject'][0];other='other-subject'
        self.M['skeletons'][other]=copy.deepcopy(self.M['skeletons'][who])
        self.M['presence'][other]=copy.deepcopy(self.M['presence'][who])
        self.S['people'].append(dict(self.S['people'][0],id=other))
        for row in self.M['samples']:
            q=copy.deepcopy(row['actors'][who]);q['root']['p'][0]+=.6
            for pt in q['joints'].values():pt[0]+=.6
            row['actors'][other]=q
        self.P['shots'][0]['extra']=[other];self.S['shots'][0]['subject']=[who,other]
        self.P['shots'][0]['axis']={'left':who,'right':other};self.S['shots'][0]['axis']={'left':who,'right':other};self.rebind()
        self.assertFalse(failed(self.run_check(),'MCAM-08'))
        self.P['shots'][0]['axis']={'left':other,'right':who};self.S['shots'][0]['axis']={'left':other,'right':who};self.rebind()
        self.assertTrue(failed(self.run_check(),'MCAM-08'))
    def test_missing_skeleton_pixels_and_unsupported_insert_review(self):
        fs=G.check(self.C,self.S,self.M,self.P)
        self.assertTrue(reviewed(fs,'MCAM-04'));self.assertTrue(reviewed(fs,'MCAM-09'))
        self.P['shots'][0]['size']=self.S['shots'][0]['size']='insert';self.rebind()
        self.assertTrue(reviewed(self.run_check(),'MCAM-04'))
    def test_actual_manifest_registered_direct_parents_and_stale(self):
        # Test-only manifest, unsigned draft inputs. Gate proves current
        # registered bytes, not owner approval or final film eligibility.
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);m=Manifest(root/'manifest.json','synthetic-camera')
            rig=next(iter(self.M['skeletons'].values()));name=Path(rig['path']).stem
            shutil.copyfile(self.root/f'{name}.json',root/f'{name}.json');m.register('rig','skeleton',name+'.json',draft=True)
            for name,obj,kind,parents in [('plan',self.P,'plan',[]),('stage',self.S,'stage',['plan']),('motion',self.M,'motion',['stage','rig']),('camera',self.C,'camera',['plan','stage','motion','rig'])]:
                path=root/f'{name}.json';path.write_bytes(G.canon(obj));m.register(name,kind,path.name,parents=parents,draft=True)
            c=SimpleNamespace(id='camera',m=m,file=root/'camera.json');rows=G.gate(c)
            self.assertFalse(any(x['verdict']=='FAIL' for x in rows),rows)
            self.assertTrue(any(x['rule']=='MCAM-01' and x['verdict']=='PASS' for x in rows))
            self.assertTrue(reviewed(rows,'MCAM-09'))
            e=next(x for x in rows if x['rule']=='MCAM-01')['evidence']
            self.assertEqual(e['sha256'],G.sha(c.file.read_bytes()));self.assertEqual(e['version'],m.d['artifacts']['camera']['version'])
            g=root/'guard.json';g.write_text('{}');m.register('guard','data',g.name)
            m.register('camera','camera','camera.json',parents=['plan','stage','motion','rig'],draft=True,guard_parents=['guard'])
            self.assertFalse(any(x['verdict']=='FAIL' for x in G.gate(c)),G.gate(c))
            g.write_text('{"changed":true}');self.assertTrue(failed(G.gate(c),'MCAM-01'));g.write_text('{}')
            p=root/'stage.json';old=p.read_bytes();p.write_bytes(old+b' ')
            self.assertTrue(failed(G.gate(c),'MCAM-01'))
            p.write_bytes(old);m.register('camera','camera','camera.json',parents=['stage','motion'],draft=True,guard_parents=['guard'])
            self.assertTrue(failed(G.gate(c),'MCAM-01'))
    def test_selected_rig_ancestry_and_guard_only(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);m=Manifest(root/'manifest.json','synthetic-rig-selection')
            rig=next(iter(self.M['skeletons'].values()));name=Path(rig['path']).stem
            shutil.copyfile(self.root/f'{name}.json',root/f'{name}.json')
            m.register('rig','skeleton',name+'.json',draft=True)
            for i,obj,kind,parents in [('plan',self.P,'plan',[]),('stage',self.S,'stage',['plan']),('motion',self.M,'motion',['stage','rig']),('camera',self.C,'camera',['plan','stage','motion','rig'])]:
                p=root/(i+'.json');p.write_bytes(G.canon(obj));m.register(i,kind,p.name,parents=parents,draft=True)
            c=SimpleNamespace(id='camera',m=m,file=root/'camera.json')
            self.assertFalse(failed(G.gate(c),'MCAM-01'));self.assertFalse(reviewed(G.gate(c),'MCAM-04'))
            # A matching physical colocated copy and even registered guard
            # reference cannot substitute for the direct selected rig.
            m.register('camera','camera','camera.json',parents=['plan','stage','motion'],guard_parents=['rig'],draft=True)
            rows=G.gate(c);self.assertTrue(reviewed(rows,'MCAM-04'));self.assertFalse(reviewable(next(x for x in rows if x['rule']=='MCAM-09')))
            m.register('camera','camera','camera.json',parents=['plan','stage','motion'],guard_parents=['rig'],draft=False)
            self.assertTrue(failed(G.gate(c),'MCAM-01'))
            # Registered same bytes under a foreign artifact alias must not
            # substitute the exact selected skeleton used by motion.
            alias=root/'alias.json';shutil.copyfile(root/(name+'.json'),alias);m.register('alias','skeleton',alias.name,draft=True)
            for id_,rigs in [('camera-alias',['alias']),('camera-duplicate',['rig','alias'])]:
                path=root/(id_+'.json');path.write_bytes((root/'camera.json').read_bytes())
                m.register(id_,'camera',path.name,parents=['plan','stage','motion',*rigs],draft=True)
                self.assertTrue(failed(G.gate(SimpleNamespace(id=id_,m=m,file=path)),'MCAM-01'))

if __name__=='__main__':unittest.main(verbosity=2)
