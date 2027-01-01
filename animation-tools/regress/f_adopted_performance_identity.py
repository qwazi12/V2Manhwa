"""Two equal-shape canonical actors, exact current data mappings; no media."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from finish import adopted_performance as A,cel_on_record as C,performance_exposure as PE,face_hand_proof as F,mouth_frame_proof as MF,production_cels as PC,speech_mouth_work as MW,performance_work_orders as PO
from motion import worker as W,layout_approved as AA
from character import skeleton as SK
from assets import design_adoption as DA
from f_component_jobs import data
from manifest import Manifest
from regress.speech_mouth_work import fixture as mouth_fixture
class Tests(unittest.TestCase):
    def fixture(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);root=Path(t.name).resolve();m=Manifest(root/'manifest.json',project='performance-id');rec={};docs={};identity={};motion={'skeletons':{}};rigs=[];packs=[]
        def put(i,k,d,parents=()):
            f=root/(i+'.json');f.write_bytes(W.canon(d)+b'\n');m.register(i,k,f.name,parents=parents);rec[i]=(f,m.d['artifacts'][i]);docs[i]=d;return PC.pin(rec[i][1])
        for actor in ('alice','bess'):
            ent='series:'+actor;stable=DA.stable_actor(ent);S,_,*_=data();S.update(character=stable,id='sheet-'+actor,fixture=False)
            sh=put(actor+'-sheet','character-sheet',S);K=SK.build(S,sh['sha256'],1);ri=actor+'-rig';rp=put(ri,'skeleton',K,[actor+'-sheet']);rigs.append(ri)
            pi=actor+'-pack';p=put(pi,'asset-pack',dict(format='actor-asset-pack-1',actor=stable,active_state='coat',skeleton={'sha256':rp['sha256']},sheet={'sha256':sh['sha256']},source_views={}),[ri]);packs.append(pi)
            ai=actor+'-adopt';ad=put(ai,'candidate-design-adoption',dict(asset_pack=p),[pi,ri]);identity[actor]=dict(asset_actor=stable,canonical_entity=ent,rig=rp,state='coat',adoption=ad)
            motion['skeletons'][actor]={'sha256':rp['sha256'],'character':stable}
        put('review',AA.REVIEW,{},[r['adoption']['id'] for r in identity.values()]);put('motion','motion',motion,['review',*rigs]);put('frame','native-render-frame-observation',{},['motion',*packs]);return m,rec,docs,identity,motion,rigs,packs
    def test_exact_same_shape_and_foreign_pack_rig(self):
        m,r,d,ids,M,rigs,packs=self.fixture();self.assertEqual(d[rigs[0]]['parts'],d[rigs[1]]['parts'])
        self.assertEqual(set(A.rig_rows(m,r,'motion',M,rigs,ids,d.__getitem__)),set(ids))
        self.assertEqual(set(A.pack_rows(m,r,'motion',M,'frame',packs,ids,d.__getitem__)),set(ids))
        for a in ids:PE._refs(d[a+'-pack'],a,M,ids)
        with self.assertRaisesRegex(ValueError,'foreign actor'):A.match_pack(m,r,'alice',ids,'bess-pack',d['bess-pack'],M,d.__getitem__)
        with self.assertRaisesRegex(ValueError,'pack actor'):PE._refs(d['bess-pack'],'alice',M,ids)
        bad=copy.deepcopy(ids);bad['alice']['rig']['fp']='f'*64
        with self.assertRaisesRegex(ValueError,'exact reviewed stable'):A.rig_rows(m,r,'motion',M,rigs,bad,d.__getitem__)
        stale=copy.deepcopy(d['alice-pack']);stale['active_state']='other'
        with self.assertRaisesRegex(ValueError,'stable adopted'):A.match_pack(m,r,'alice',ids,'alice-pack',stale,M,d.__getitem__)
    def test_source_asset_actor_not_raster_or_speech_destination(self):
        m,r,d,ids,M,rigs,packs=self.fixture();sk=SK.Skeleton(d['alice-rig']);state=d['alice-pack'];frame={'expected':{'parts':[]},'observed':{'parts':[]}}
        with self.assertRaisesRegex(ValueError,'actual frame omitted'):F.actor_scope('alice',sk,state,{},None,None,frame,None,identity=ids)
        with self.assertRaisesRegex(ValueError,'foreign approved source actor'):F.actor_scope('bess',sk,state,{},None,None,frame,None,identity=ids)
        with patch.object(MF,'clock',return_value=(None,[0,2000])),patch.object(MF,'phone',side_effect=PC.Hold('exact source phone reached')) as phone:
            with self.assertRaisesRegex(PC.Hold,'exact source phone reached'):MF.expected(None,M,None,sk,{'actor':ids['alice']['asset_actor']},{},dict(i=0,shot='s'),actor='alice',identity=ids)
            self.assertEqual(phone.call_args.args[1],'alice')
            with self.assertRaisesRegex(ValueError,'foreign adopted mouth'):MF.expected(None,M,None,sk,{'actor':ids['alice']['asset_actor']},{},dict(i=0,shot='s'),actor='bess',identity=ids)
    def test_speech_head_attachment_retains_plan_and_asset(self):
        _,_,_,ids,_,_,_=self.fixture();s,w,p,g=mouth_fixture(actor='alice');j=w['jobs'][0];j.update(asset_actor=ids['alice']['asset_actor'],actor_binding=ids['alice']);j['id']=PO.digest({k:v for k,v in j.items() if k!='id'})
        with self.assertRaisesRegex(ValueError,'unbound adopted'):MW.derive(s,w,p,g)
        p['actor_identity']={'alice':ids['alice']};w['performance_sha256']=PO.digest(p)
        x=MW.derive(s,w,p,g)['jobs'][0];self.assertEqual(x['actor'],'alice');self.assertEqual(x['destination'][2],'alice');self.assertEqual(x['asset_actor'],ids['alice']['asset_actor']);self.assertTrue(all(q['actor']=='alice' and q['asset_actor']==ids['alice']['asset_actor'] for q in x['required_components']))
    def test_actual_grip_rig_lookup_keeps_plan_actor_key(self):
        from gates import body_topology as BT
        m,r,d,ids,M,rigs,packs=self.fixture()
        with patch.object(C,'actor_scope',return_value=ids),patch.object(DA,'approved_live',return_value=True):
            k=BT.registered_skeletons(m,r,'motion',M,c=object());self.assertEqual(set(k),set(ids));self.assertEqual(k['alice']['character'],ids['alice']['asset_actor'])
            bad=copy.deepcopy(M);bad['skeletons']['alice']['character']=ids['bess']['asset_actor']
            with self.assertRaisesRegex(ValueError,'foreign registered grip'):BT.registered_skeletons(m,r,'motion',bad,c=object())
    def test_native_diagnostic_source_read_denied_before_closure(self):
        m,r,d,ids,M,rigs,packs=self.fixture()
        with patch.object(PC,'exact',side_effect=AssertionError('private art must not hash before MA')) as check:
            with self.assertRaisesRegex(PC.Hold,'signed native performance'):A.diagnostic_scope(m,'motion',M,R,{})
            check.assert_not_called()
if __name__=='__main__':unittest.main()
