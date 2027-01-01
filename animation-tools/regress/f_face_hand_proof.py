"""Data-only exact visible/hidden joint, independent whole group, all-rate controls.
Synthetic numerical arrays are masks only; no actual image/media acquisition."""
import sys,unittest,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'gates')]
from finish import face_hand_proof as F,face_hand_coverage as C,production_cels as PC
from studio import run as RUN,department_graph as DG,studio_app as APP,production_contract as PR,media_authority as MA
from assets import historical_character_archive as HA
from render import observed_render as OR
from character import skeleton as SK
import policy,gateset
H='a'*64

class Tests(unittest.TestCase):
    def test_visible_joint_and_known_occlusion(self):
        p=dict(id='a.Lindex1',bone=['Lindex1','Lindex2'])
        M=np.array([[1.,0,0,0],[0,1.,0,0],[0,0,1.,0]])
        J={'Lindex1':[10,10,1],'Lindex2':[20,20,1]};own=np.zeros((40,40),bool);whole=own.copy();occluder=own.copy()
        own[10,10]=True;whole[10,10]=whole[20,20]=True;occluder[20,20]=True
        def mask(k,r):return own if k==p['id'] and r=='visible' else whole if k==p['id'] else occluder if k=='front' else None
        exp={'state':'partial','occluded_by':['front']};obs={'visible':{},'amodal':{},'landmarks':{'Lindex1':[10,10]}}
        # references have actual shape presence independently; these are inert
        # numeric stand-ins for the separately verified mask route only.
        r=F.part_joints(p,exp,obs,M,J,[40,40],mask);self.assertEqual(r['hidden']['Lindex2'],'independent-occluder-covers-projected-site')
        self.assertEqual(r['visible']['Lindex1'],[10,10])
        with self.assertRaises(PC.Hold):F.part_joints(p,{**exp,'occluded_by':[]},obs,M,J,[40,40],mask)
        own[20,20]=True
        with self.assertRaises(ValueError):F.part_joints(p,exp,obs,M,J,[40,40],mask)
        obs['landmarks']['Lindex2']=[38,38];own[38,38]=True
        with self.assertRaises(ValueError):F.part_joints(p,exp,obs,M,J,[40,40],mask)
    def scope(self,partial=False):
        j=dict(visible={},hidden={},visible_joins=['Lwrist'])
        f=dict(visible=True,visibility='visible',eye_axis=[5.,0.],view='front',view_ref={'sha256':H},expression='neutral',expression_ref={'sha256':H},eyes='open',eye_ref={'sha256':H},eye_visible=True,attention=None,joints={'visible_joins':['neck']})
        h=dict(side='L',visible=True,fully_visible=not partial,source_face='palm',source_ref={'sha256':H},visible_digits=list(SK.FINGERS if not partial else SK.FINGERS[:3]),hidden_digits=[] if not partial else list(SK.FINGERS[3:]),count_required=5 if not partial else None,joints=j)
        return dict(actor='a',face=f,hands=[h,dict(side='R',visible=False)])
    def raw(self,s):
        f=s['face'];h=s['hands'][0]
        return dict(actor='a',observed='Independent actual group observation numerical fixture only.',face=dict(state=f['visibility'],view=f['view'],view_sha256=H,expression=f['expression'],expression_sha256=H,eyes=f['eyes'],eye_sha256=H,eye_marks={'L':[7,5],'R':[5,5]},gaze='no-explicit-source-target',joins=f['joints']['visible_joins']),hands=[dict(side='L',state='fully-visible' if h['fully_visible'] else 'partly-visible',face='palm',source_sha256=H,digits=h['visible_digits'],count=h['count_required'],extra_digits=False,joins=h['joints']['visible_joins']),dict(side='R',state='not-visible')])
    def test_wrong_count_side_face_and_gaze(self):
        s=self.scope();z=self.raw(s);self.assertTrue(F.raw_actor(s,z))
        for mutate in (lambda v:v['hands'][0].update(count=4),lambda v:v['hands'][0].update(side='R'),lambda v:v['hands'][0].update(face='back'),lambda v:v['hands'][0].update(extra_digits=True),lambda v:v['hands'][0].update(digits=['thumb']*5),lambda v:v['hands'][0].update(joins=[]),lambda v:v['face'].update(expression='fear'),lambda v:v['face'].update(eyes='closed'),lambda v:v['face'].update(eye_marks={'L':[5,5],'R':[7,5]})):
            q=copy.deepcopy(z);mutate(q)
            with self.assertRaises(ValueError):F.raw_actor(s,q)
        s['face']['attention']='target'
        with self.assertRaises(PC.Hold):F.raw_actor(s,z)
        s=self.scope(True);z=self.raw(s);self.assertTrue(F.raw_actor(s,z));z['hands'][0]['count']=5
        with self.assertRaises(ValueError):F.raw_actor(s,z)
    def test_actual_finger_root_attachment_to_palm(self):
        from finish import layerplan as LP
        from f_component_jobs import data
        S,K,*_=data();actor='actor-test';parts=LP.parts_of(actor,K)
        body=[p for p in parts if p['name'] in ('Lforearm','Lhand') or any(p['name'].startswith('L'+d) for d in SK.FINGERS)]
        coords={k:[10,10] for p in body for k in p['bone']};coords.update(Lwrist=[10,15],Lindex1=[5,10],Llittle1=[15,10]);coords.update({('L'+d+'4'):[4+4*j,5] for j,d in enumerate(SK.FINGERS)})
        measure={p['id']:dict(state='visible',visible={k:coords[k] for k in p['bone']},hidden={}) for p in body}
        pack={'source_views':{'hands':[dict(side='L',face=f,sha256=H,landmarks={k:[1,1] for k in F.SH.HAND_MARKS}) for f in ('palm','back')]}}
        pm=np.ones((40,40),bool)
        h=F.hand_scope(actor,'L',parts,measure,pack,[40,40],lambda *_:pm,projected=coords)
        self.assertEqual(h['count_required'],5);self.assertTrue(all('L'+d+'1->Lhand' in h['joints']['visible_joins'] for d in SK.FINGERS))
        bad=copy.deepcopy(measure);bad[actor+'.Lindex3']['visible']['Lindex4']=coords['Lthumb4']
        with self.assertRaisesRegex(ValueError,'duplicate independently observed digit tip'):F.hand_scope(actor,'L',parts,bad,pack,[40,40],lambda *_:pm,projected=coords)
        pm[:]=False
        with self.assertRaises(ValueError):F.hand_scope(actor,'L',parts,measure,pack,[40,40],lambda *_:pm,projected=coords)
    def test_source_projected_palm_back_reversal_two_rigs(self):
        from f_rendered_visible_ownership import rig as actual_rig,camera
        for shape,actor,side in [('tall','station-clerk','L'),('small','harbor-sailor','R')]:
            with self.subTest(actor=actor):
                P,i,J=actual_rig(shape,actor,side+'hand');keys=[side+x for x in ('wrist','index1','little1')]
                # Independent canonical skeleton geometry, a real camera
                # projection, and arbitrary synthetic observed coordinates.
                # Front/side direction can be edge-on, so choose the actual
                # plane of this hand, not arbitrary screen coordinates.
                a,b,c=(np.array(J[k]) for k in keys);x=b-a;normal=np.cross(x,c-a);normal/=np.linalg.norm(normal);x/=np.linalg.norm(x);y=np.cross(normal,x)
                mid=np.mean([a,b,c],axis=0);focal=1500.;d=2.;M=np.stack([focal*x+40*normal,focal*y+40*normal,normal]);M=np.column_stack((M,-M@mid+np.array([40*d,40*d,d])))
                expected={k:F.px(M,J[k],80,80) for k in keys};self.assertTrue(all(v is not None for v in expected.values()))
                observed={k:v.tolist() for k,v in expected.items()};face=F.hand_direction(side,observed,expected);self.assertIn(face,('palm','back'))
                # Old route picked the opposite approved view from this
                # swapped actual landmark ordering, rather than checking
                # against source pose. Either side had valid source art.
                swapped=copy.deepcopy(observed);swapped[keys[1]],swapped[keys[2]]=swapped[keys[2]],swapped[keys[1]]
                self.assertNotEqual(F.SH.hand_turn(side,*[swapped[k] for k in keys]),face)
                with self.assertRaises(ValueError):F.hand_direction(side,swapped,expected)
                # Reproduce a reverse winding that was individually within
                # the old 1080p hand landmark tolerance: shrink real source
                # projection to a small but measurable hand, then reflect its
                # three marks across the midpoint of the longest-side span.
                from gates.rendered import landmark_limit
                points=np.array([expected[k] for k in keys]);ia,ib=max(((i,j) for i in range(3) for j in range(i+1,3)),key=lambda z:np.linalg.norm(points[z[0]]-points[z[1]]))
                axis=points[ib]-points[ia];axis/=np.linalg.norm(axis);nrm=np.array([-axis[1],axis[0]]);span=np.ptp(points@nrm)
                points=(points-points.mean(0))*3./span+540.;signed=points@nrm;midline=(signed.min()+signed.max())/2
                mirror=points-2*(signed-midline)[:,None]*nrm
                E={k:v.tolist() for k,v in zip(keys,points)};O={k:v.tolist() for k,v in zip(keys,mirror)};tips={side+d+'4':[520.+4*j,525.] for j,d in enumerate(SK.FINGERS)};E.update(tips);O.update(tips)
                self.assertTrue(all(np.linalg.norm(x-y)<=landmark_limit(k,1080) for k,x,y in zip(keys,points,mirror)))
                self.assertNotEqual(F.SH.hand_turn(side,*points),F.SH.hand_turn(side,*mirror))
                with self.assertRaisesRegex(ValueError,'reverses'):F.hand_direction(side,O,E)
                # Exercise the same actual hand-scope route used by native,
                # optical and ordinary-prop final frame proofs. Both source
                # view assets are available; the wrong approved one is not
                # enough to pass an incorrect resulting hand direction.
                parts=list(P.parts.values());body=[p for p in parts if p['name'] in (side+'forearm',side+'hand') or any(p['name'].startswith(side+d) for d in SK.FINGERS)]
                pack={'source_views':{'hands':[dict(side=side,face=f,sha256=f'{n+1:064x}',landmarks={k:[1,1] for k in F.SH.HAND_MARKS}) for n,f in enumerate(('palm','back'))]}}
                def measures(m):
                    return {p['id']:dict(state='visible',visible={k:m.get(k,[540.,540.]) for k in p['bone']},hidden={}) for p in body}
                good=F.hand_scope(actor,side,parts,measures(E),pack,[1080,1080],projected=E);self.assertEqual(good['source_face'],face)
                with self.assertRaisesRegex(ValueError,'reverses'):F.hand_scope(actor,side,parts,measures(O),pack,[1080,1080],projected=E)
                collinear=copy.deepcopy(observed);collinear[keys[2]]=((expected[keys[0]]+expected[keys[1]])/2).tolist()
                with self.assertRaises(PC.Hold):F.hand_direction(side,observed,collinear)
                with self.assertRaises(PC.Hold):F.hand_direction(side,observed,{keys[0]:expected[keys[0]]})
    def test_distinct_visible_fingertips_two_rigs_and_crossings(self):
        from f_rendered_visible_ownership import rig as actual_rig
        from gates.rendered import landmark_limit
        actors=[]
        for shape,actor,side in [('tall','station-clerk','L'),('small','harbor-sailor','R')]:
            P,i,J=actual_rig(shape,actor,side+'hand');keys=[side+d+'4' for d in SK.FINGERS]
            # Actual canonical fingertip plane, scaled to two nearest tips
            # being separated yet inside old independent landmark tolerance.
            a,b,c=(np.array(J[side+x]) for x in ('wrist','index1','little1'));x=b-a;x/=np.linalg.norm(x);normal=np.cross(x,c-a);normal/=np.linalg.norm(normal);y=np.cross(normal,x)
            pts=np.array([[np.dot(J[k]-a,x),np.dot(J[k]-a,y)] for k in keys]);sep,A,B=min((np.linalg.norm(pts[j]-pts[l]),j,l) for j in range(5) for l in range(j+1,5));self.assertGreater(sep,0.)
            pts=(pts-pts.mean(0))*3./sep+540.;expected={k:p.tolist() for k,p in zip(keys,pts)};marks=copy.deepcopy(expected)
            # Partial visibility: two tips independently visible, all other
            # fingers omitted only from this visible-mark check, not counted.
            visible={keys[j]:marks[keys[j]] for j in (A,B)};F.fingertip_identity(side,visible,expected,actor)
            bad=copy.deepcopy(visible);bad[keys[B]]=bad[keys[A]];self.assertLess(np.linalg.norm(np.array(bad[keys[B]])-expected[keys[B]]),landmark_limit(keys[B],1080))
            with self.assertRaisesRegex(ValueError,'duplicate independently observed digit tip'):F.fingertip_identity(side,bad,expected,actor)
            swapped={keys[A]:visible[keys[B]],keys[B]:visible[keys[A]]}
            with self.assertRaisesRegex(ValueError,'identity reverses'):F.fingertip_identity(side,swapped,expected,actor)
            overlap=copy.deepcopy(expected);overlap[keys[B]]=overlap[keys[A]]
            with self.assertRaises(PC.Hold):F.fingertip_identity(side,visible,overlap,actor)
            actors.append(dict(actor=actor,hands=[dict(side=side,joints=dict(visible=visible))]))
        # Independently labelled crossed actors cannot use the very same
        # visible fingertip pixel, even when own per-joint tolerances pass.
        one,two=actors;p=next(iter(one['hands'][0]['joints']['visible'].values()));k=next(iter(two['hands'][0]['joints']['visible']));two['hands'][0]['joints']['visible'][k]=p
        with self.assertRaisesRegex(PC.Hold,'crossing identity unresolved'):F.distinct_actor_fingertips(actors)
        two['hands'][0]['joints']['visible']={j:[v[0]+100,v[1]+100] for j,v in two['hands'][0]['joints']['visible'].items()};F.distinct_actor_fingertips(actors)
    def test_projected_anatomical_eye_order_two_rolled_rigs(self):
        from f_rendered_visible_ownership import rig as actual_rig
        from character import skeleton as SK,fixture as FX
        from f_component_jobs import data
        from gates import rendered as RD
        for shape,actor,roll in [('tall','station-clerk',115.),('small','harbor-sailor',-115.)]:
            with self.subTest(actor=actor):
                S,*_=data();b=FX.BODIES[shape];S.update(character=actor,height=b['height'],offsets=FX.offsets(b),widths=FX.widths(b));K=SK.build(S,'1'*64,1);sk=SK.Skeleton(K);pose=sk.grounded({});J,axes=sk.fk(pose,frames=True)
                o=J['head'];A=axes['head'];eye=o+A[:,2]*2.;look=o
                M=RD.camera_matrix(eye,look,45,100,100,roll=roll);h=dict(origin=o,axes=A,front_center=K['patches']['head_front']['center'],radius=K['parts']['head']['radius'])
                axis=F.eye_axis(h,dict(matrix=M));self.assertIsNotNone(axis);v=np.array(axis);v/=np.linalg.norm(v);self.assertLess(v[0],0.)
                # Canonical anatomical left can be screen-left on a rolled
                # view. Existing raw screen-x would reject the correct pair,
                # and accept exactly reversed eye identities instead.
                scope=self.scope();scope['actor']=actor;scope['face']['eye_axis']=axis;raw=self.raw(scope);raw['actor']=actor
                centre=np.array([50.,50.]);good={'L':(centre+4*v).tolist(),'R':(centre-4*v).tolist()};bad={'L':good['R'],'R':good['L']}
                mask=lambda *_:np.ones((100,100),bool)
                raw['face']['eye_marks']=good;self.assertTrue(F.raw_actor(scope,raw,mask))
                raw['face']['eye_marks']=bad;self.assertGreater(bad['L'][0],bad['R'][0])
                with self.assertRaisesRegex(ValueError,'reversed'):F.raw_actor(scope,raw,mask)
                scope['face']['view']='threequarter';raw['face']['view']='threequarter'
                with self.assertRaisesRegex(ValueError,'reversed'):F.raw_actor(scope,raw,mask)
                # Orthogonal placement (e.g. one eyebrow/cheek mislabeled),
                # and unobservable projected lateral direction cannot prove
                # identity just because both points hit the same head mask.
                w=np.array([-v[1],v[0]])+.001*v;raw['face']['eye_marks']={'L':(centre+4*w).tolist(),'R':(centre-4*w).tolist()}
                with self.assertRaises(PC.Hold):F.raw_actor(scope,raw,mask)
                scope['face']['eye_axis']=None;raw['face']['eye_marks']=good
                with self.assertRaises(PC.Hold):F.raw_actor(scope,raw,mask)
    def test_eye_actual_visible_support_and_known_hidden(self):
        s=self.scope();z=self.raw(s);mask=np.ones((10,10),bool)
        self.assertTrue(F.raw_actor(s,z,lambda *_:mask))
        mask[5,5]=False
        with self.assertRaises(PC.Hold):F.raw_actor(s,z,lambda *_:mask)
        s['face']={'visible':False,'visibility':'occluded'};z['face']={'state':'occluded'}
        self.assertTrue(F.raw_actor(s,z))
        z['face']['eyes']='open'
        with self.assertRaises(ValueError):F.raw_actor(s,z)
    def test_actual_face_transition_rear_and_partial_occlusion(self):
        # Distinct canonical source contexts/expressions. Actual reviewer may
        # still identify a visible rear head, but cannot approve the source
        # expression changing behind it or use one eye to claim both.
        from character import fixture as FX
        from f_component_jobs import data
        from finish import layerplan as LP,performance_exposure as PE
        from gates import rendered as RD
        for shape,actor,expr,sha in (('tall','station-clerk','relief','b'*64),('small','harbor-sailor','fear','c'*64)):
            S,*_=data();b=FX.BODIES[shape];S.update(character=actor,height=b['height'],offsets=FX.offsets(b),widths=FX.widths(b));K=SK.build(S,'1'*64,1);sk=SK.Skeleton(K);pose=sk.grounded({});J,axes=sk.fk(pose,frames=True)
            o=J['head'];A=axes['head'];head=dict(origin=o,axes=A,front_center=K['patches']['head_front']['center'],radius=K['parts']['head']['radius'])
            parts=[p for p in LP.parts_of(actor,K) if p['name'] in ('head','neck')]
            measure={p['id']:dict(state='visible',visible={},hidden={}) for p in parts}
            pack={'source_views':{'turnarounds':{k:dict(yaw=y,sha256=H) for k,y in [('front',0),('back',180)]},'expressions':{expr:dict(sha256=sha),'eyes-open':dict(sha256=H)}}}
            state=dict(expression=next(k for k,v in PE.ROLE.items() if v==expr),eyes='open',attention=None)
            def scope(sign):
                eye=o+sign*A[:,2]*2.;M=RD.camera_matrix(eye,o,45,100,100);return F.face_scope(actor,parts,measure,pack,[100,100],head,dict(eye_m=eye,matrix=M),state)
            s=self.scope();s['actor']=actor;s['face']=f=scope(-1);self.assertEqual(f['view'],'back')
            z=self.raw(s);z['actor']=actor;z['face'].update(expression_sha256=sha,eyes='not-visible',eye_sha256=None,eye_marks={},gaze='not-visible')
            with self.assertRaisesRegex(ValueError,'back head cannot certify actual expression'):F.raw_actor(s,z)
            z['face'].update(expression='not-visible',expression_sha256=None);self.assertTrue(F.raw_actor(s,z))
            # Front reappearance at changed expression, one observed eye
            # may be real but does not prove exact full expression/eye state.
            measure[actor+'.head']['state']='partial';s['face']=f=scope(1);self.assertEqual(f['view'],'front')
            axis=np.array(f['eye_axis']);axis/=np.linalg.norm(axis);centre=np.array([50.,50.]);eyes={'L':(centre+4*axis).tolist(),'R':(centre-4*axis).tolist()}
            z=self.raw(s);z['actor']=actor;z['face'].update(expression_sha256=sha,eye_marks={'L':eyes['L']})
            mask=np.ones((100,100),bool);rx,ry=map(round,eyes['R']);mask[ry,rx]=False
            with self.assertRaisesRegex(PC.Hold,'frontal facial expression/eye coverage unresolved'):F.raw_actor(s,z,lambda *_:mask)
            mask[ry,rx]=True;z['face']['eye_marks']['R']=eyes['R'];self.assertTrue(F.raw_actor(s,z,lambda *_:mask))
    def test_exact_all_rate_coverage(self):
        m={'format':'motion-3','hz':[240,1],'samples_n':241,'samples':[{'i':i,'actors':{'a':{}}} for i in range(241)]}
        c={'rates':{str(r):[dict(n=n,i=n*(240//r),shot='s',image_sha256=f'{r*1000+n:064x}') for n in range(r)] for r in (24,48,60)}}
        ps=[dict(pin={'id':f'p{r}-{n}'},doc=dict(clock={'fps':[r,1],'shot':'s','i':z['i'],'frame':n},image={'sha256':z['image_sha256']},actors=[{'actor':'a'}])) for r in (24,48,60) for n,z in enumerate(c['rates'][str(r)])]
        self.assertEqual(C.coverage(m,c,ps)['covered'],132)
        with self.assertRaises(PC.Hold):C.coverage(m,c,ps[:-1])
        for mut in (lambda v:v[0]['doc']['actors'].clear(),lambda v:v[0]['doc']['clock'].update(i=1),lambda v:v[0]['doc']['image'].update(sha256=H),lambda v:v.append(v[0])):
            q=copy.deepcopy(ps);mut(q)
            with self.assertRaises(ValueError):C.coverage(m,c,q)
    def test_routes_scope_before_protected_read(self):
        for x,params,n in ((F,dict(output_id='frame',fps=24,shot='s',i=0),8),(C,dict(output_id='cover'),3)):
            worker,dept,out=DG.declaration(x.KIND,'s',params);st=dict(id='s',run=['{py}',worker,x.KIND],makes=out,inputs=list(map(str,range(n))),department=dept)
            self.assertEqual(RUN.coordinator_mode(st),x.KIND);self.assertTrue(RUN.media_stage(st));self.assertIn(x.KIND,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(x.KIND,gateset.ROUTES)
            with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[st]})
        self.assertEqual(policy.POLICY['human'][F.REVIEW],'reviewer')
        c=SimpleNamespace(m=object(),project={},id='x')
        with patch.object(MA,'active',side_effect=MA.Refused('missing')),patch.object(HA,'require_read_scope') as old:
            with self.assertRaises(PC.Hold):F.authorized(c,{'frame':'frame'})
            old.assert_not_called()
            with self.assertRaises(PC.Hold):C.authorized(c)
    def test_native_canonical_and_actual_guard(self):
        for mode,src in (('native-generated','typed-text'),('native-reuse','chapter-package')):
            for audio in ('spoken','wordless'):
                q=PR.requirements(src,audio,['a'],[24,48,60],character_mode=mode)
                self.assertIn('face-hand-coverage',q['observed-render'].guard_direct);self.assertIn('native-frame-observation',q['face-hand-frame-proof'].any_direct)
        self.assertNotIn('face-hand-coverage',PR.requirements('typed-text','wordless',['a'],[24,48,60],character_mode='supplied'))
        A={'candidate':{'kind':'bloodshot-render-candidate'},'native':{'kind':'c2-unsigned-package'},'g':{'kind':C.KIND}}
        rec={i:(None,z) for i,z in A.items()};m=SimpleNamespace(d={'artifacts':A},_upstream=lambda _: {'native'})
        with self.assertRaises(PC.Hold):OR.face_hand_guard(m,rec,'candidate',[])
        self.assertEqual(OR.face_hand_guard(m,rec,'candidate',['g']),['g'])
        with self.assertRaises(ValueError):OR.face_hand_guard(m,rec,'candidate',['g','g'])
if __name__=='__main__':unittest.main()
