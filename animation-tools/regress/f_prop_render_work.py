"""Synthetic numerical geometry + inert metadata only, no image/keys."""
import copy,math,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'render')]
from render import prop_render_work as P
from world import background_plan as BG,environment_art_jobs as EJ
from grey3d.motion3_clock import MotionClock
from motion.solve import Thing
from types import SimpleNamespace
from unittest.mock import patch
H='a'*64
def fixture(pid,shape):
    n=21;size=[96,64];sid='shot';a='actor';material='wood'
    stage=dict(things=[dict(id=pid,shape=shape,material=material,material_source={'sha256':H})])
    m=Thing.__new__(Thing);m.id=pid;m.raw={'shape':shape};m.rectangular=shape['kind']=='box' and abs(shape['size'][0]-shape['size'][2])>1e-9;m.m=shape.get('sides',4);m.rc=shape['radius'] if shape['kind']=='prism' else math.hypot(shape['size'][0],shape['size'][2])/2;m.h=shape['height'] if shape['kind']=='prism' else shape['size'][1]
    faces=[dict(id=k,object=pid,material=material,local=v) for k,v in m.surfaces()]
    def transform(p):return dict(p=p,q=[1,0,0,0])
    wall=dict(id='wallface',object='wall',material=material,local=[[-2,-2,8],[2,-2,8],[2,2,8],[-2,2,8]])
    M=dict(format='motion-3',basis='rh-yup-m',hz=[240,1],samples_n=n,parents={'stage':P.MC.digest(stage)},skeletons={a:{}},samples=[dict(i=i,actors={a:{'joints':{'a':[0,0,6],'b':[0,.2,6]}}}) for i in range(n)],objects=[dict(id=pid,static=False,transforms=[transform([i*.006,0,3]) for i in range(n)]),dict(id='wall',static=True,transforms=[transform([0,0,0])])],surfaces=faces+[wall],things={pid:{'events':[],'geometry':'closed-convex'}})
    f=60.;cam=dict(matrix=[[-f,0,size[0]/2,0],[0,-f,size[1]/2,0],[0,0,1,0]],eye_m=[0,0,0],target_m=[0,0,1],horizontal_fov_deg=math.degrees(2*math.atan(size[0]/(2*f))))
    shots=[dict(id=sid,i=[0,n-1])]
    C=dict(format='camera-1',parents={'stage_sha256':P.MC.digest(stage),'motion_sha256':P.MC.digest(M)},samples_n=n,hz=M['hz'],shots=shots,samples={sid:[dict(i=i,**cam) for i in range(n-1)]})
    X=dict(shots=shots,drawings={a:[dict(id=a+'@0',shot=sid,i=0,until=10),dict(id=a+'@10',shot=sid,i=10,until=20)]},rates={})
    for r in (24,48,60):
        X['rates'][str(r)]={'frames':[dict(n=i//(240//r),i=i,shot=sid,show={a:a+'@'+str(i//10*10)}) for i in range(0,n-1,240//r)]}
    pic=dict(format='picture-plan-2',size=size,fps=[24,48,60],shots=shots,actors={a:{'parts':[dict(id=a+'.head',bone=['a','b'],width=.12)]}})
    state=dict(mode='attached',owner=a,attachment={'joint':'Rhand'},source='fixture semantic track only')
    track=dict(samples_n=n,hz=M['hz'],inputs={'motion_sha256':P.W.sha(P.W.canon(M))},props=[dict(id=pid,samples=[dict(i=i,state=state) for i in range(n)])])
    L=dict(format=BG.LAYOUT,scene='scene',parents={},locations=[dict(id='room',palette={material:[120,95,75]},sky=None,states=[dict(i=i,id='day',weather='calm',lighting='day') for i in range(n)])],objects=[dict(id=pid,role='prop',location='room'),dict(id='wall',role='set-static',location='room')],surface_materials={x['id']:material for x in M['surfaces']},anchors=[],shots=[dict(id=sid,location='room')])
    refs={k:dict(id=k,kind=k,version=1,fp=H,sha256=H) for k in ('motion','camera','plan','layout')};parents={k:{j:v[j] for j in ('id','version','sha256')} for k,v in refs.items()}
    arts=[];clock=MotionClock.from_motion(M)
    for r in (24,48,60):
        lay=BG.Layout(M,L,pic,C,clock,BG.export_rate(r),*size)
        for e in X['rates'][str(r)]['frames']:
            i=e['i'];g={k:v for k,v in lay.geometry('room',i).items() if v['role']=='prop'}
            prop=EJ.prop_data(stage,track,pid,i,g)
            guide=dict(role='prop',identity=pid,scene='scene',location='room',state=dict(id='day',weather='calm',lighting='day'),camera=lay.cams[sid][i][0].tolist(),canvas=size,surfaces=[EJ.surface_row(lay,k,v) for k,v in sorted(g.items())],prop=prop,palette=L['locations'][0]['palette'],actor_placeholders=False,transparent_outside_prop=True,source_refs=[{'id':'fixture-only','sha256':H}])
            ap=dict(id=f'art-{r}-{i}',kind=P.EAR.PROP_KIND,version=1,fp=H,sha256=H)
            row=dict(role='independent-prop',asset={k:ap[k] for k in ('id','version','sha256')},parents=parents,approval=dict(format=P.EAR.NATIVE_OWNER,evidence_sha256=H,artifact=ap),scene='scene',location='room',state=guide['state'],source_refs=guide['source_refs'],use=dict(rate=str(r),frame=e['n'],shot=sid,i=i,source_claims_sha256=H),prop=prop,surface_ids=[sorted(g)[0]])
            arts.append(dict(row=row,asset=ap,guide=guide))
    return [stage,M,C,X,pic,track,L,arts,parents,refs]
SHAPES=[('box',{'kind':'box','size':[.2,.3,.2]}),('prism',{'kind':'prism','sides':6,'radius':.22,'height':.4})]
class Tests(unittest.TestCase):
    def test_two_shapes_native_rates(self):
        for name,sh in SHAPES:
            F=fixture(name,sh);out=P.plan(*F);self.assertEqual(len(out['rows']),11)
            self.assertTrue(out['all_numeric_orders_known']);self.assertFalse(out['production_release'])
            for row in out['rows']:
                self.assertEqual(row['owner_state']['id'],name);self.assertEqual(row['clock']['prop'],name);self.assertTrue(all(x['relation'] in ('PROP_IN_FRONT','DISJOINT') for x in row['order']))
            poses={r['clock']['i']:r['transform']['transform']['p'][0] for r in out['rows']}
            self.assertGreater(len(set(poses.values())),1)
    def test_mutated_geometry_and_source(self):
        for name,sh in SHAPES:
            F=fixture(name,sh);bad=copy.deepcopy(F);bad[0]['things'][0]['shape']['kind']='round'
            bad[1]['parents']['stage']=P.MC.digest(bad[0]);bad[2]['parents']=dict(stage_sha256=P.MC.digest(bad[0]),motion_sha256=P.MC.digest(bad[1]));bad[5]['inputs']['motion_sha256']=P.W.sha(P.W.canon(bad[1]))
            with self.assertRaisesRegex(ValueError,'unsupported native prop shape'):P.plan(*bad)
            bad=copy.deepcopy(F);bad[7][0]['guide']['surfaces'][0]['world_m'][0][0]+=1
            with self.assertRaisesRegex(ValueError,'guide camera/transform'):P.plan(*bad)
            bad=copy.deepcopy(F);bad[7][0]['row']['prop']['owner']='foreign'
            with self.assertRaisesRegex(ValueError,'owner, grip'):P.plan(*bad)
            bad=copy.deepcopy(F);bad[7][0]['row']['surface_ids']=['foreign']
            with self.assertRaisesRegex(ValueError,'face roster'):P.plan(*bad)
    def test_unknown_overlap_and_hold(self):
        F=fixture(*SHAPES[0]);F[7]=[];out=P.plan(*F)
        self.assertFalse(out['all_numeric_orders_known']);self.assertTrue(all(r['holds'] for r in out['rows']))
        a={'status':'PROJECTED_CONSERVATIVE','bbox':[0,0,10,10],'depth':[2,4]};b=dict(a,depth=[3,5])
        self.assertEqual(P.order(a,b),'UNKNOWN_OVERLAPPING_DEPTH');self.assertEqual(P.order(a,dict(b,depth=[1,1.9])),'PROP_BEHIND')
        self.assertEqual(P.order(a,dict(b,status='NEAR_CLIP_UNKNOWN')),'UNKNOWN_NEAR_CLIP')
        # Real finite native graph: actual held-pose actor intersects the
        # projected prop's conservative depth. Rehash source clock/parents,
        # no stale input shortcut. The work retains every use and HOLD.
        F=fixture(*SHAPES[0])
        for tick in F[1]['samples']:
            J=tick['actors']['actor']['joints'];J['a'][2]=3.;J['b'][2]=3.
        F[2]['parents']['motion_sha256']=P.MC.digest(F[1]);F[5]['inputs']['motion_sha256']=P.W.sha(P.W.canon(F[1]))
        out=P.plan(*F);self.assertFalse(out['all_numeric_orders_known']);self.assertEqual(len(out['rows']),11)
        self.assertTrue(any('UNKNOWN_OVERLAPPING_DEPTH' in h for r in out['rows'] for h in r['holds']))
    @staticmethod
    def rehash(F):
        F[1]['parents']['stage']=P.MC.digest(F[0]);F[2]['parents']=dict(stage_sha256=P.MC.digest(F[0]),motion_sha256=P.MC.digest(F[1]));F[5]['inputs']['motion_sha256']=P.W.sha(P.W.canon(F[1]))
    def test_native_role_omission_cannot_claim_empty(self):
        for name,shape in SHAPES:
            for fault in ('strip-stage-tracks','strip-native','strip-layout-role','invent-layout-role','missing-native-roster','missing-rate'):
                F=fixture(name,shape);F[7]=[]
                if fault=='strip-stage-tracks':F[0]['things']=[];F[5]['props']=[]
                elif fault=='strip-native':F[1]['things']={}
                elif fault=='strip-layout-role':F[6]['objects'][0]['role']='set-static'
                elif fault=='invent-layout-role':F[6]['objects'][-1]['role']='prop'
                elif fault=='missing-native-roster':del F[1]['things']
                else:F[3]['rates'].pop('60')
                self.rehash(F)
                with self.subTest(name=name,fault=fault),self.assertRaises(ValueError):P.plan(*F)
    def test_known_empty_offscreen_and_missing_source_prop_art(self):
        for name,shape in SHAPES:
            # An actual current shot-local prop needs independently approved
            # isolated same-view artwork at every exact native export use.
            F=fixture(name,shape);F[7]=[];d=P.plan(*F);self.assertFalse(d['all_numeric_orders_known']);self.assertEqual(d['prop_role_roster'],[dict(id=name,location='room',uses=11,disposition='SEPARATE_PROP_ART_WORK_REQUIRED')]);self.assertTrue(all(r['source'] is None and any('missing independently approved' in h for h in r['holds']) for r in d['rows']))
            # Exact coverage cannot be faked by providing one art view.
            F=fixture(name,shape);F[7]=F[7][:1];d=P.plan(*F);self.assertEqual(len(d['holds']),10)
            # Genuine empty scene: all independent identity rosters and
            # finite object/surface bindings consistently have no prop.
            F=fixture(name,shape);F[0]['things']=[];F[1]['things']={};F[1]['objects']=[v for v in F[1]['objects'] if v['id']!=name];removed={v['id'] for v in F[1]['surfaces'] if v['object']==name};F[1]['surfaces']=[v for v in F[1]['surfaces'] if v['object']!=name];F[5]['props']=[];F[6]['objects']=[v for v in F[6]['objects'] if v['id']!=name];F[6]['surface_materials']={k:v for k,v in F[6]['surface_materials'].items() if k not in removed};F[7]=[];self.rehash(F);d=P.plan(*F);self.assertEqual(d['rows'],[]);self.assertEqual(d['prop_role_roster'],[]);self.assertTrue(d['all_numeric_orders_known']);self.assertFalse(d['production_release'])
            # Known outside all shot locations: still source-tracked but
            # no painting approval inferred. Not equivalent to no props.
            F=fixture(name,shape);F[7]=[];off=copy.deepcopy(F[6]['locations'][0]);off['id']='other';F[6]['locations'].append(off);F[6]['objects'][0]['location']='other';d=P.plan(*F);self.assertTrue(d['all_numeric_orders_known']);self.assertEqual(d['rows'],[]);self.assertEqual(d['prop_role_roster'],[dict(id=name,location='other',uses=0,disposition='OUTSIDE_ALL_CURRENT_SHOT_LOCATIONS_NO_PAINT_APPROVAL')]);self.assertFalse(d['production_release'])
    def test_missing_independent_prop_owner_and_reviewer_remain_blocked(self):
        # Opaque metadata-only artifact registrations. Actual image bytes,
        # private source, upstream review geometry, and signatures are NOT
        # simulated as approved. Exercise the real negative signed verifier.
        import tempfile
        from manifest import Manifest
        for name,shape in SHAPES:
            with tempfile.TemporaryDirectory() as d:
                h=Path(d);m=Manifest(h/'manifest.json',project='inert-prop-'+name)
                def reg(i,k):
                    f=h/(i+'.json');f.write_bytes(P.W.canon({'inert-fixture-only':name}));m.register(i,k,f.name,draft=False)
                    return P.PC.pin(m.d['artifacts'][i])
                ap=reg('art',P.EAR.PROP_KIND);cp=reg('pack','design-candidate-pack');op=reg('observation',P.EAR.OBS)
                rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
                # The actual current reviewer signature is missing; no
                # observation, packet, or approved art is manufactured.
                with self.assertRaisesRegex(ValueError,'missing current independent reviewer signature'):P.EAR.current_review(m,rec,dict(candidate_pack=cp))
                # Isolate only prior geometry extraction to reach actual
                # missing owner signature verifier. No signed() mock.
                with patch.object(P.EAR,'prop_unsigned',return_value=(dict(asset=ap),op,{})):
                    with self.assertRaisesRegex(ValueError,'missing current independent owner signature'):P.EAR.native_prop_row(rec,'art',None,m)
    def test_code_only_refusal(self):
        with patch.object(P.CW,'selected_tree') as t,patch.object(P.MA,'active') as a:
            with self.assertRaises(ValueError):P.stage(None,None,None,[],[],None,{},approved_media=False)
            t.assert_not_called();a.assert_not_called()
if __name__=='__main__':unittest.main()
