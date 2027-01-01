"""All controls use in-memory arrays, metadata, mocks only. No actual media,
codec, evaluator process, enrolled identities or protected inputs."""
import sys,copy,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'render')]
import numpy as np
from unittest.mock import patch
from render import ordinary_prop_amodal as A
from f_prop_layer_scope import pin

def sample(hidden=False,attached=False):
    w=h=8;am=np.zeros((h,w),bool);am[2:6,2:6]=True;vis=am.copy()
    front={};occ=np.zeros_like(am)
    if hidden:
        occ[2:6,5]=True;vis&=~occ;front['actor.other']=dict(mask=occ,depth=np.full((h,w),2.),near=1.5,far=2.5)
    depths=np.full_like(am,3.,dtype=float)
    other=np.zeros_like(am);other[6,2:6]=True
    points=np.zeros_like(am);points[5,3]=True
    e=dict(amodal=am,visible=vis,depth=depths,front=front,contact=dict(mode='attached' if attached else 'rest',actor='hero' if attached else None,side='L' if attached else None,receiver=None if attached else 'table.surface',mask=other,points=points,finger_topology_verified=False))
    shell=pin('panel','source-view');asset=pin('environment-prop-rgba','derived-prop')
    # Use distinct hashes (fixtures may otherwise use same placeholder).
    shell['sha256']='b'*64
    refs=A.source_views([shell],asset)
    job=dict(canvas=[w,h],logical='prop.box',material='wood',allowed_inputs=dict(source_views=refs))
    d=[dict(pixel=int(i),prop_m=3.,front=dict(logical='actor.other',depth_m=2.) if occ.ravel()[i] else None) for i in np.flatnonzero(am)]
    fp={'thumb':'visible','index':'visible','middle':'visible','ring':'independently-resolved-occluded','little':'visible'} if attached else {}
    px=np.zeros((h,w,3),np.uint8);px[3,3]=[10,20,30]
    answer=dict(format=A.ANSWER,canvas=job['canvas'],logical=job['logical'],material='wood',source_views=refs,prop_visible=A.PV.mask_runs(vis),prop_amodal=A.PV.mask_runs(am),hidden_state='fully-resolved-independent' if hidden else 'none-hidden',depth=d,contact=dict(mode=e['contact']['mode'],actor=e['contact']['actor'],side=e['contact']['side'],receiver=e['contact']['receiver'],state='OBSERVED',other_runs=A.PV.mask_runs(other),contact_pixels=[43],finger_states=fp,other_samples=[dict(pixel=51,rgb=[0,0,0])]),pixel_samples=[dict(pixel=27,rgb=[30,20,10])])
    return job,answer,e,px
class T(unittest.TestCase):
    def test_visible_and_occluded_independent_numeric(self):
        for hidden in (False,True):
            x=sample(hidden);out=A.verify(*x)
            self.assertEqual(out['amodal_pixels'],16);self.assertEqual(out['hidden_pixels'],4 if hidden else 0);self.assertFalse(out['force_authority'])
    def test_metric_capsule_depth_not_bbox(self):
        camera=np.array([[8,0,4,0],[0,8,4,0],[0,0,1,0]],float)
        d=A.capsule_depth(camera,[0,0,3],[0,.3,3],.3,[8,8]);self.assertTrue(np.isfinite(d[4,4]));self.assertFalse(np.isfinite(d[0,0]));self.assertLess(d[4,4],3.)
        e=A.capsule_depth(camera,[0,0,4],[0,.3,4],.3,[8,8]);self.assertGreater(e[4,4],d[4,4])
    def test_hidden_depth_and_unknown(self):
        x=sample(True)
        for mode in ('missing','wrong','no_front','unknown','cross'):
            j,a,e,p=copy.deepcopy(x)
            if mode=='missing':a['depth'].pop()
            if mode=='wrong':a['depth'][0]['prop_m']=4
            if mode=='no_front':next(z for z in a['depth'] if z['front'])['front']=None
            if mode=='unknown':a['hidden_state']='unknown'
            if mode=='cross':next(z for z in a['depth'] if z['front'])['front']['logical']='wrong'
            with self.assertRaises(ValueError):A.verify(j,a,e,p)
    def test_contact_wrong_actor_hand_and_missing_fingers(self):
        j,a,e,p=sample(attached=True)
        with self.assertRaisesRegex(ValueError,'finger topology'):A.verify(j,a,e,p)
        b=copy.deepcopy(a);b['contact']['actor']='villain'
        with self.assertRaisesRegex(ValueError,'wrong owner'):A.verify(j,b,e,p)
        b=copy.deepcopy(a);b['contact']['side']='R'
        with self.assertRaisesRegex(ValueError,'wrong owner'):A.verify(j,b,e,p)
        b=copy.deepcopy(a);b['contact']['other_runs']=[]
        with self.assertRaisesRegex(ValueError,'contact mask'):A.verify(j,b,e,p)
        b=copy.deepcopy(a);del b['contact']['finger_states']['thumb']
        with self.assertRaisesRegex(ValueError,'finger roster'):A.verify(j,b,e,p)
    def test_whole_grip_numeric_topology_and_hidden_contact(self):
        w=h=16;am=np.zeros((h,w),bool);am[2:12,8:13]=True;vis=am.copy();hand=np.zeros_like(am);hand[2:8,2:8]=True;points=np.zeros_like(am);points[5,7]=True
        j,a,e,p=sample(attached=True);j['canvas']=[w,h];a['canvas']=[w,h];a['prop_visible']=A.PV.mask_runs(vis);a['prop_amodal']=A.PV.mask_runs(am)
        a['depth']=[dict(pixel=int(i),prop_m=3.,front=None) for i in np.flatnonzero(am)];a['contact']['other_runs']=A.PV.mask_runs(hand);a['contact']['contact_pixels']=[87];a['contact']['other_samples']=[dict(pixel=86,rgb=[0,0,0])];a['pixel_samples']=[dict(pixel=88,rgb=[0,0,0])]
        fingers={};actual={}
        for n,name in enumerate(('thumb','index','middle','ring','little')):
            y=2+n;fingers[name]=[[x,y,2.8] for x in (3,4,5,7)];actual[name]=dict(state='visible',joints=[y*w+x for x in (3,4,5,7)])
        a['contact']['finger_states']=actual;e=dict(amodal=am,visible=vis,depth=np.full((h,w),3.),front={},contact=dict(mode='attached',actor='hero',side='L',receiver=None,mask=hand,points=points,fingers=fingers));p=np.zeros((h,w,3),np.uint8)
        out=A.verify(j,a,e,p);self.assertFalse(out['force_authority'])
        b=copy.deepcopy(a);fragment=hand.copy();fragment[7,2]=False;b['contact']['other_runs']=A.PV.mask_runs(fragment)
        with self.assertRaisesRegex(ValueError,'complete current hand region'):A.verify(j,b,e,p)
        b=copy.deepcopy(a);b['contact']['finger_states']['little']['joints'][-1]=b['contact']['finger_states']['thumb']['joints'][-1]
        with self.assertRaises(ValueError):A.verify(j,b,e,p)
        b=copy.deepcopy(a);b['contact']['finger_states']['index']['state']='independently-resolved-occluded'
        with self.assertRaisesRegex(ValueError,'hidden finger'):A.verify(j,b,e,p)
    def test_owner_region_rivals_across_two_contexts(self):
        # Two independently positioned anonymous source hands. Old OPA
        # compared observed region to requested hand only: 100% owner vs
        # 80% plausible other actor was accepted even across changed framing.
        for off,side in ((1,'L'),(4,'R')):
            shape=(14,18);hand=np.zeros(shape,bool);hand[3:7,off:off+5]=True
            other=hand.copy();other[3:7,off]=False
            obs=[dict(id='anonymous',part='hand',side=side,runs=A.PV.mask_runs(hand))]
            self.assertEqual(A.PV.area(A.PV.intersect(obs[0]['runs'],A.PV.mask_runs(other)))/A.PV.area(obs[0]['runs']),.8)
            self.assertIsNone(A.observed_region(obs,[18,14],hand,'hand',side,rivals=[other],whole=True))
            other=np.roll(hand,7,axis=1)
            np.testing.assert_array_equal(A.observed_region(obs,[18,14],hand,'hand',side,rivals=[other],whole=True),hand)
            # A wrong-side report and a truncated source projection cannot
            # become an independently identified whole hand by clipping.
            self.assertIsNone(A.observed_region(obs,[18,14],hand,'hand','R' if side=='L' else 'L',whole=True))
            partial=hand.copy();partial[3,off]=False
            self.assertIsNone(A.observed_region(obs,[18,14],partial,'hand',side,whole=True))
    def test_missing_support_actual_color_and_exchanged_view(self):
        j,a,e,p=sample()
        for mode in ('far','rgb','view','hidden'):
            b=copy.deepcopy(a)
            if mode=='far':b['contact']['contact_pixels']=[0]
            if mode=='rgb':b['pixel_samples'][0]['rgb']=[0,0,0]
            if mode=='view':b['source_views'][0]['sha256']='c'*64
            if mode=='hidden':b['prop_visible']=[]
            with self.assertRaises(ValueError):A.verify(j,b,e,p)
    def test_source_alpha_and_no_enrollment(self):
        p=pin('environment-prop-rgba','source')
        with self.assertRaisesRegex(ValueError,'no separately'):A.source_views([p],p)
        x=pin('panel','aliased');x['sha256']=p['sha256']
        with self.assertRaisesRegex(ValueError,'aliases'):A.source_views([x],p)
        self.assertFalse(A.ENROLLED)
        with patch.object(A.CW,'selected_tree') as c:
            for mode in A.MODES:
                with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,{},mode=mode,approved_media=False)
            c.assert_not_called()
        with patch.object(A.MA,'active',side_effect=A.MA.Refused('no stage')),patch.object(A,'actual_inputs') as p:
            with self.assertRaises(ValueError):A.acquire({}, {}, {}, {})
            p.assert_not_called()
    def test_all_rate_completeness(self):
        c=pin(A.PP.CANDIDATE,'candidate')
        req=dict(format=A.PR.RULES,profile='bloodshot',frames=[])
        rows=[]
        for rate in ('24','48','60'):
            k=dict(rate=rate,n=0,i=0,shot='shot')
            req['frames'].append(dict(clock=k,props=[dict(logical='prop.box',scope_sha256='a'*64)]))
            d=dict(format=A.RULES,kind=A.PROOF,candidate=c,clock=k,logical='prop.box',scope_sha256='a'*64,measurement=dict(force_authority=False))
            rows.append((pin(A.PROOF,rate),d))
        out=A.completeness(req,c,rows);self.assertEqual(len(out['units']),3);self.assertTrue(out['holds']);self.assertFalse(out['production_release'])
        with self.assertRaisesRegex(ValueError,'missing exact all-rate'):A.completeness(req,c,rows[:-1])
        b=copy.deepcopy(rows);b[0][1]['measurement']['force_authority']=True
        with self.assertRaisesRegex(ValueError,'fabricated force'):A.completeness(req,c,b)
        b=copy.deepcopy(rows);b[0][1]['clock']['rate']='60'
        with self.assertRaisesRegex(ValueError,'duplicate/foreign'):A.completeness(req,c,b)
    def test_current_force_scope_passive_and_false_contact(self):
        # Structural numeric fixture only; actual stage additionally requires
        # real same-process NPCF gates and exact selected motion/material.
        c=pin(A.PP.CANDIDATE,'c');req=dict(format=A.PR.RULES,profile='bloodshot',frames=[]);proofs=[]
        for rate in ('24','48','60'):
            k=dict(rate=rate,n=0,i=0,shot='shot')
            req['frames'].append(dict(clock=k,props=[dict(logical='prop.box',scope_sha256='a'*64,scope=dict(prop='box',held_contact=dict(mode='rest')))]))
            proofs.append((pin(A.PROOF,rate),dict(format=A.RULES,kind=A.PROOF,candidate=c,clock=k,logical='prop.box',scope_sha256='a'*64,measurement=dict(force_authority=False))))
        force=dict(format=A.NF.RULES,authority='ACTOR_PROP_FORCE_OBLIGATION_AND_CALIBRATED_NATIVE_FEASIBILITY_ONLY',visual_verified=False,production_release=False,status='PASS',holds=[],scope=dict(clock=dict(terminal_i=20),holds=[],props={'box':dict(mode='PASSIVE_REST_NO_ACTOR_CONTACT_FORCE_OWED',contact_spans=[],attached_spans=[],unmeasured_actor_force=False)}),force=[])
        out=A.completeness(req,c,proofs,force,pin(A.NF.KIND));self.assertFalse(out['holds']);self.assertTrue(all(not q['actor_force_owed'] for q in out['force_coverage']));self.assertFalse(out['production_release'])
        bad=copy.deepcopy(force);bad['scope']['props']['box']['contact_spans']=[[0,1]]
        with self.assertRaisesRegex(ValueError,'falsely exempted'):A.completeness(req,c,proofs,bad,pin(A.NF.KIND))
        bad=copy.deepcopy(force);bad['scope']['props']['box']['unmeasured_actor_force']=True
        with self.assertRaisesRegex(ValueError,'calibrated actor/prop force missing'):A.completeness(req,c,proofs,bad,pin(A.NF.KIND))
        bad=copy.deepcopy(force);bad['scope']['props']['box']['attached_spans']=[[0,1]]
        with self.assertRaisesRegex(ValueError,'attached/rest'):A.completeness(req,c,proofs,bad,pin(A.NF.KIND))
if __name__=='__main__':unittest.main()
