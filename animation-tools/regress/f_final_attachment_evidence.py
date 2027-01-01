"""Numeric source rig/independent-mark and boolean-mask fixture only. No media."""
import sys,unittest,copy
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import final_attachment_evidence as FA,face_hand_proof as F,production_cels as PC,layerplan as LP
from character import skeleton as SK,fixture as FX
from gates import rendered as RD
from f_component_jobs import data
class Tests(unittest.TestCase):
    def fixture(self,shape,actor,side):
        S,*_=data();b=FX.BODIES[shape];S.update(character=actor,height=b['height'],offsets=FX.offsets(b),widths=FX.widths(b));K=SK.build(S,'1'*64,1);sk=SK.Skeleton(K);J=sk.fk(sk.grounded({}));Ps=LP.parts_of(actor,K);P=object.__new__(RD.Plan);P.parts={p['id']:p for p in Ps};P.w=P.h=240
        eye=np.array([0.,1.,4.]);look=np.array([0.,1.,0.]);M=RD.camera_matrix(eye,look,45,240,240);masks={};E=[]
        for p in Ps:
            g=P.geometry(p['id'],M,J);state='visible' if 'p' in g else 'out';E.append(dict(id=p['id'],actor=actor,state=state,occluded_by=[]))
            if state=='visible':masks[p['id']]=RD.stamp((240,240),g)
        frame=dict(expected={'parts':E},image={'width':240,'height':240});pack={'active_state':'current','states':[{'id':'current','costume':[dict(name='sleeve',side=side,anchor=side+'elbow',joins=['forearm'],art={'sha256':'a'*64})],'hair':dict(status='present',anchor='head',art={'sha256':'b'*64})}]}
        mask=lambda p,r:masks.get(p) if r=='visible' else None
        return K,J,M,frame,pack,mask,masks
    def test_two_independent_rigs_detached_and_unknown(self):
        for shape,actor,side in [('tall','station-clerk','L'),('small','harbor-sailor','R')]:
            with self.subTest(actor=actor):
                K,J,M,frame,pack,mask,masks=self.fixture(shape,actor,side);s=FA.scope(actor,K,pack,J,M,frame,mask);self.assertTrue(s['owed']);self.assertEqual(len(s['items']),2)
                rows=[]
                for x in s['items']:
                    self.assertEqual(x['required'],'attached-visible',x)
                    pt=x['anchor_px'];self.assertTrue(FA.local(mask(x['owner'],'visible'),pt))
                    rows.append(dict(id=x['id'],source_sha256=x['source_sha256'],state=x['required'],owner=x['owner'],point=pt,observed='Independent numerical actual attachment fixture at source body owner.'))
                self.assertTrue(FA.verify(s,rows,mask))
                # Actual previous final group validator had no per-piece
                # input at all, even this detached sleeve could go unreviewed.
                q=dict(actor=actor,face={'visible':False,'visibility':'out'},hands=[dict(side=x,visible=False) for x in 'LR'],appearance=s);raw=dict(actor=actor,face={'state':'out'},hands=[dict(side=x,state='not-visible') for x in 'LR'],observed='Independent actual fixture body costume observation.',appearance=rows)
                self.assertTrue(F.owed_actor(q));self.assertTrue(F.raw_actor(q,raw,mask))
                from finish import optical_face_hand as OF
                from unittest.mock import patch
                from types import SimpleNamespace
                clk=dict(shot='s',fps=[24,1],frame=0,i=0);d=dict(clock=clk,image={'sha256':'c'*64},actors=[q]);m=SimpleNamespace(d={'artifacts':{'frame':{}}})
                def signed_row(rule,method):return dict(rule=rule,verdict='PASS',observed=raw['observed'],measurement=dict(image_sha256='c'*64,clock=clk,method=method,**copy.deepcopy(raw)))
                row=signed_row(F.REVIEW,'INDEPENDENT_ACTUAL_GROUP_MEASUREMENT_NO_RENDERER_LABELS_OR_PROJECTED_MARKS')
                with patch('studio.art_terminal_verifier.signed',return_value={'evidence':[row]}):self.assertEqual(F.raw_review(m,'frame',d,mask),[actor])
                of=signed_row(OF.REVIEW,'INDEPENDENT_ACTUAL_OPTICAL_GROUP_MEASUREMENT_NO_RENDERER_LABELS_OR_PROJECTED_MARKS');self.assertEqual(OF.review_rows({'frames':[d]},[of],lambda *_:mask),1)
                of['measurement'].pop('appearance')
                with self.assertRaises(ValueError):OF.review_rows({'frames':[d]},[of],lambda *_:mask)
                bad=copy.deepcopy(rows);sleeve=next(x for x in bad if x['id'].startswith('costume:'));sleeve['point']=FA.projected(M,J[side+'wrist']).tolist();self.assertTrue(FA.local(mask(sleeve['owner'],'visible'),sleeve['point']))
                with self.assertRaisesRegex(ValueError,'detached'):FA.verify(s,bad,mask)
                bad=copy.deepcopy(rows);hair=next(x for x in bad if x['id']=='hair/head');hair['point']=[1,1]
                with self.assertRaisesRegex(ValueError,'outside'):FA.verify(s,bad,mask)
                bad=copy.deepcopy(rows);bad[0]['owner']=actor+('.Rforearm' if side=='L' else '.Lforearm')
                with self.assertRaises(ValueError):FA.verify(s,bad,mask)
                with self.assertRaises(PC.Hold):FA.verify(s,rows[:-1],mask)
                with self.assertRaises(PC.Hold):FA.verify(s,rows,None)
                # Unseen owner/anchor: no invented observed attachment.
                q=copy.deepcopy(frame);p=next(x for x in q['expected']['parts'] if x['id']==actor+'.'+side+'forearm');p['state']='occluded';hidden_mask=lambda pid,role:None if pid==p['id'] else mask(pid,role);t=FA.scope(actor,K,pack,J,M,q,hidden_mask)
                x=next(x for x in t['items'] if x['kind']=='costume');self.assertEqual(x['required'],'unresolved')
                with self.assertRaises(PC.Hold):FA.verify(t,rows,mask)
                # Source-approved bald state must carry its independent
                # absence observation, not an invented source hair root.
                pack['states'][0]['hair']={'status':'absent','anchor':'head','art':None};t=FA.scope(actor,K,pack,J,M,frame,mask);z=copy.deepcopy(rows);hair=next(x for x in z if x['id']=='hair/head');hair.update(state='source-absence-visible-owner',source_sha256=None,point=None)
                self.assertTrue(FA.verify(t,z,mask));hair['point']=[1,1]
                with self.assertRaises(ValueError):FA.verify(t,z,mask)
    def test_hidden_attachment_needs_independent_owner_and_occluder(self):
        for shape,actor,side in [('tall','station-clerk','L'),('small','harbor-sailor','R')]:
            K,J,M,frame,pack,mask,masks=self.fixture(shape,actor,side);owner=actor+'.'+side+'forearm';head=actor+'.head';occluder='other-actor.forearm';q=copy.deepcopy(frame)
            for p in q['expected']['parts']:
                if p['id'] in (owner,head):p.update(state='occluded',occluded_by=[occluder])
            front=masks[owner]|masks[head]
            def obs(pid,role,*,actual_owner=True,actual_front=True):
                if pid==occluder:return front if role=='visible' and actual_front else None
                if pid in (owner,head):return masks[pid] if role=='amodal' and actual_owner else None
                return mask(pid,role)
            good=FA.scope(actor,K,pack,J,M,q,obs);req={z['kind']:z['required'] for z in good['items']};self.assertEqual(req,{'costume':'anchor-occluded','hair':'owner-not-observable'})
            rows=[dict(id=z['id'],owner=z['owner'],source_sha256=z['source_sha256'],state=z['required'],point=None,observed='Independent actual covered owner numerical observation.') for z in good['items']];self.assertTrue(FA.verify(good,rows,obs))
            # A real occluder at the projected socket with missing actual
            # hidden owner previously accepted both hair and costume as
            # known hidden. Same if planned whole head hidden but no cover.
            for missing in ('owner','front'):
                badmask=lambda pid,role:obs(pid,role,actual_owner=missing!='owner',actual_front=missing!='front')
                bad=FA.scope(actor,K,pack,J,M,q,badmask);self.assertTrue(all(z['required']=='unresolved' for z in bad['items']))
                with self.assertRaises(PC.Hold):FA.verify(bad,rows,badmask)
            # Partial sleeve has visible material near a joint, but actual
            # socket itself is covered. Do not call that point visible.
            r=copy.deepcopy(frame);p=next(z for z in r['expected']['parts'] if z['id']==owner);p.update(state='partial',occluded_by=[occluder]);A=masks[owner];V=A.copy();xy=FA.projected(M,J[side+'elbow']);x,y=map(round,xy);V[y,x]=False;cover=np.zeros_like(A);cover[y,x]=True
            def partial(pid,role):
                if pid==owner:return V if role=='visible' else A
                if pid==occluder:return cover if role=='visible' else None
                return mask(pid,role)
            t=FA.scope(actor,K,pack,J,M,r,partial);self.assertEqual(next(z for z in t['items'] if z['kind']=='costume')['required'],'anchor-occluded')
    def test_temporal_independent_held_marks_two_source_contexts(self):
        for shape,actor,side in [('tall','station-clerk','L'),('small','harbor-sailor','R')]:
            K,J,M,frame,pack,mask,masks=self.fixture(shape,actor,side);ap=FA.scope(actor,K,pack,J,M,frame,mask);scope=dict(actor=actor,appearance=ap,drawn_i=0,pose_sha256='a'*64)
            rows=[]
            for x in ap['items']:
                rows.append(dict(id=x['id'],source_sha256=x['source_sha256'],state=x['required'],owner=x['owner'],point=x['anchor_px'],observed='Independent actual attachment mark numeric test.'))
            FA.verify(ap,rows,mask);a=FA.measurements(scope,dict(appearance=rows));hair=next(x for x in rows if x['id']=='hair/head');p=np.asarray(hair['point']);larger=None
            from unittest.mock import patch
            from types import SimpleNamespace
            scope.update(face={'visible':False,'visibility':'out'},hands=[dict(side=x,visible=False) for x in 'LR']);clk=dict(shot='s',fps=[24,1],frame=0,i=0);doc=dict(clock=clk,image={'sha256':'c'*64},actors=[scope]);m=SimpleNamespace(d={'artifacts':{'frame':{}}})
            raw=dict(image_sha256='c'*64,clock=clk,actor=actor,face={'state':'out'},hands=[dict(side=x,state='not-visible') for x in 'LR'],appearance=rows,observed='Independent actual attachment fixture.',method='INDEPENDENT_ACTUAL_GROUP_MEASUREMENT_NO_RENDERER_LABELS_OR_PROJECTED_MARKS')
            v=dict(event='review-1',evidence=[dict(rule=F.REVIEW,verdict='PASS',observed=raw['observed'],measurement=raw)])
            with patch('studio.art_terminal_verifier.signed',return_value=v):
                doc['attachment_measurements']=F.raw_review(m,'frame',doc,mask,capture=True);self.assertEqual(doc['attachment_measurements']['actors'],[a]);self.assertEqual(F.check_attachment_packet(m,'frame',doc),doc['attachment_measurements'])
                v['event']='review-2'
                with self.assertRaisesRegex(ValueError,'changed after frame gate'):F.check_attachment_packet(m,'frame',doc)
            # Both independent marks are within the actual head mask, so
            # old per-frame attachment verifier accepts them separately.
            for d in ([4,0],[-4,0],[0,4],[0,-4]):
                q=p+np.asarray(d)
                if FA.local(mask(hair['owner'],'visible'),q):larger=q.tolist();break
            self.assertIsNotNone(larger);other=copy.deepcopy(rows);next(x for x in other if x['id']=='hair/head')['point']=larger;FA.verify(ap,other,mask);b=FA.measurements(scope,dict(appearance=other))
            def f(r,n,m,*,image=None):return dict(clock={'fps':[r,1],'frame':n,'i':n*(240//r),'shot':'s'},image_sha256=image or f'{r*100+n:064x}',actors=[m])
            for r in (24,48,60):
                good=[f(r,0,a),f(r,1,a)];self.assertEqual(FA.temporal(good)['comparable_held_transitions'],2)
                with self.assertRaisesRegex(PC.Hold,'jumps/drifts'):FA.temporal([f(r,0,a),f(r,1,b)])
                changed=copy.deepcopy(a);changed['projection_sha256']='b'*64
                with self.assertRaisesRegex(PC.Hold,'changed camera'):FA.temporal([f(r,0,a),f(r,1,changed)])
                # The exact known costume joint itself can be transported
                # under a new camera, unlike an uncalibrated hair root.
                oldj=copy.deepcopy(a);oldj['visible']=[z for z in oldj['visible'] if z['kind']=='costume'];newj=copy.deepcopy(oldj);newj['projection_sha256']='b'*64
                for z in newj['visible']:
                    z['point']=(np.asarray(z['point'])+[4.,0.]).tolist();z['anchor_px']=(np.asarray(z['anchor_px'])+[4.,0.]).tolist()
                self.assertEqual(FA.temporal([f(r,0,oldj),f(r,1,newj)])['cross_view_exact_source_joint_transitions'],1)
                # Four independently valid one-pixel local changes are a
                # cumulative held-drawing drift, not four technical passes.
                drift=[]
                for n in range(5):
                    z=copy.deepcopy(rows);h=next(x for x in z if x['id']=='hair/head');h['point']=(p+(np.asarray(larger)-p)*n/4).tolist();FA.verify(ap,z,mask);drift.append(f(r,n,FA.measurements(scope,dict(appearance=z))))
                with self.assertRaisesRegex(PC.Hold,'jumps/drifts'):FA.temporal(drift)
                changed=copy.deepcopy(b);changed['drawn_i']=240//r;changed['pose_sha256']='b'*64
                self.assertEqual(FA.temporal([f(r,0,a),f(r,1,changed)])['new_source_drawings_not_compared'],1)
                hidden=copy.deepcopy(a);hidden['visible']=[];self.assertEqual(FA.temporal([f(r,0,a),f(r,1,hidden)])['visibility_changes_not_compared'],2)
            self.assertEqual(FA.temporal([f(24,0,a,image='c'*64),f(48,0,a,image='c'*64),f(60,0,a,image='c'*64)])['same_image_cross_rate_comparisons'],4)
            with self.assertRaisesRegex(PC.Hold,'same native image'):FA.temporal([f(24,0,a,image='c'*64),f(60,0,b,image='c'*64)])
if __name__=='__main__':unittest.main(verbosity=2)
