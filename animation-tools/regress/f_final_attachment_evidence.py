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
                q=copy.deepcopy(frame);p=next(x for x in q['expected']['parts'] if x['id']==actor+'.'+side+'forearm');p['state']='occluded';t=FA.scope(actor,K,pack,J,M,q,mask)
                x=next(x for x in t['items'] if x['kind']=='costume');self.assertEqual(x['required'],'unresolved')
                with self.assertRaises(PC.Hold):FA.verify(t,rows,mask)
                # Source-approved bald state must carry its independent
                # absence observation, not an invented source hair root.
                pack['states'][0]['hair']={'status':'absent','anchor':'head','art':None};t=FA.scope(actor,K,pack,J,M,frame,mask);z=copy.deepcopy(rows);hair=next(x for x in z if x['id']=='hair/head');hair.update(state='source-absence-visible-owner',source_sha256=None,point=None)
                self.assertTrue(FA.verify(t,z,mask));hair['point']=[1,1]
                with self.assertRaises(ValueError):FA.verify(t,z,mask)
if __name__=='__main__':unittest.main(verbosity=2)
