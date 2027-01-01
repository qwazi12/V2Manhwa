"""Pure numerical source semantic and held exposure controls, no media."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from finish import cel_performance_binding as B,production_cels as PC,performance_exposure as PE
from assets import design_adoption as DA
from character import skeleton as SK
from f_component_jobs import data
from plan import story,planner
from motion import worker as W
import numpy as np
H='1'*64

def fixture(drawn=0,i=0,role='head',changed=False,hand='neutral'):
    a='clerk';ent='series:clerk';asset=DA.stable_actor(ent);S,_,*_=data();S.update(character=asset,fixture=False);K=SK.build(S,H,1);rig=SK.Skeleton(K)
    root={'p':[0.,0.,0.],'q':[1.,0.,0.,0.]};local={};J,A=rig.fk_local(root,local,frames=True);pose=dict(root=root,local=local,joints={k:v.tolist() for k,v in J.items()});cam=dict(eye_m=(J['head']+A['head']@np.array([0.,0.,3.])).tolist())
    neutral=dict(present=True,expression_role='neutral',eyes='open',attention=None,transitions=[],hands={'Lhand':None,'Rhand':None});now=copy.deepcopy(neutral)
    if changed:now['expression_role']='relief'
    if hand=='grip':neutral['hands']['Lhand']='cup';now['hands']['Lhand']='cup'
    grid=dict(grid=10,source_plan_sha256=H,frames={(a,'s',0):neutral,(a,'s',10):now},drawings={(a,'draw'):dict(id='draw',shot='s',i=drawn,until=20)},mouth_policy='NO_ACTOR_LIP_SYNC_NARRATOR_OR_WORDLESS')
    pose_rows=[{'actors':{a:pose}} for _ in range(21)];motion=dict(skeletons={a:{'sha256':H}},samples=pose_rows)
    def ref(key,kind):return dict(id=kind+':'+key,sha256=W.sha((kind+key).encode()))
    e={k:ref(k,'design') for k in ('neutral','relief','eyes-open','head-turn','head-tilt')};hands=[dict(side=s,face=f,pose='neutral',**ref(s+f,'hand')) for s in 'LR' for f in ('palm','back')]
    pack=dict(format='actor-asset-pack-1',actor=asset,skeleton={'sha256':H},sheet={'sha256':H},source_views={'expressions':e,'hands':hands,'turnarounds':{'front':dict(yaw=0,**ref('front','design'))}})
    job=dict(actor=a,shot='s',i=i,drawn_i=drawn,drawing='draw',part=role,disposition='PAINT_CANDIDATE');identity={a:dict(asset_actor=asset,canonical_entity=ent)}
    return grid,{'sha256':H},job,pack,rig,motion,cam,identity
class Tests(unittest.TestCase):
    def test_exact_native_semantic_head_and_high_rate_hold(self):
        f=fixture();x=B.attach(*f);self.assertEqual(x['plan_actor'],'clerk');self.assertNotEqual(x['asset_actor'],'clerk');self.assertEqual(x['directional_view']['role'],'front');self.assertEqual(set(x['source_refs']),{'neutral','eyes-open','head-turn','head-tilt'});self.assertFalse(x['actual_visual_approval'])
        y=B.attach(*fixture(i=4));self.assertEqual(x,y) # same authored 24-grid drawing at 60fps tick
        with self.assertRaisesRegex(PC.Hold,'source performance changed'):B.attach(*fixture(i=10,changed=True))
        y=B.attach(*fixture(i=10,drawn=10,changed=True));self.assertEqual(y['source_state']['expression_role'],'relief');self.assertIn('relief',y['source_refs'])
    def test_source_hand_state_and_view_not_a_generic_fallback(self):
        x=B.attach(*fixture(role='Lindex1'));self.assertEqual(set(x['source_refs']),{'L:palm:neutral','L:back:neutral'})
        with self.assertRaisesRegex(PC.Hold,'side/pose hand'):B.attach(*fixture(role='Lhand',hand='grip'))
        f=list(fixture());f[3]['source_views']['turnarounds']['front']['yaw']=45
        with self.assertRaisesRegex(PC.Hold,'directional head view'):B.attach(*f)
        f=list(fixture());f[3]['source_views']['expressions'].pop('eyes-open')
        with self.assertRaisesRegex(PC.Hold,'expression/eye'):B.attach(*f)
    def test_camera_and_held_shot_scope(self):
        f=list(fixture());f[2]['shot']='another'
        with self.assertRaisesRegex(ValueError,'foreign held'):B.attach(*f)
        f=list(fixture());f[3]['actor']='other'
        with self.assertRaisesRegex(ValueError,'foreign canonical asset actor'):B.attach(*f)
        f=list(fixture());f[2]['disposition']='TRANSPARENT_ONLY'
        self.assertIsNone(B.attach(*f))
    def test_actual_literal_source_grid_and_conflicting_clock(self):
        p=planner.make(story.text_source('In a park, Ada and Ben wait. They exchange a relieved look.','typed story'),delivery_rates=(24,48,60));per=240//p['fps'][0];n=p['timing']['frames']*per+1;cast={a['id'] for a in p['characters']}
        cuts=[dict(id=q['id'],i=[i*per for i in q['f']]) for q in p['shots']];M=dict(format='motion-3',hz=[240,1],samples_n=n,samples=[dict(i=i,actors={a:{} for a in cast}) for i in range(n)],skeletons={a:{} for a in cast})
        X=dict(shots=cuts,drawings={a:[dict(id=f'{a}@{q["i"][0]}',shot=q['id'],i=q['i'][0],until=q['i'][1]) for q in cuts] for a in cast});S=dict(shots=cuts,parents=dict(plan=p['plan_sha256'],motion=W.sha(W.canon(M))))
        g=B.source_grid(p,M,X,S);roles={s['expression_role'] for s in g['frames'].values()};self.assertIn('relief',roles)
        bad=copy.deepcopy(S);bad['shots'][0]['i'][0]+=1
        with self.assertRaisesRegex(ValueError,'shot clock'):B.source_grid(p,M,X,bad)
        with self.assertRaisesRegex(PC.Hold,'diegetic actor speech'):B.source_grid(p,M,X,dict(S,source_speech={'mode':'diegetic_dialogue'}))
    def test_actual_cel_derive_prepaint_binding(self):
        # Real CEL.derive job serializer and actual source-performance attachment;
        # mock only upstream already approved geometry/registry replay.
        from finish import cel_on_record as CEL
        from unittest.mock import patch
        from types import SimpleNamespace as NS
        for changed in (False,True):
            grid,_,j,pack,rig,M,cam,identity=fixture(i=10,changed=changed);a=j['actor'];M.update(format='motion-3',basis='rh-yup-m');cam.update(i=10);docs={};rec={}
            def put(id,kind,d,parents=()):
                p=Path(id+'.json');docs[p]=d;rec[id]=(p,dict(id=id,kind=kind,version=1,fp=H,sha256=H,parents=[{'id':i} for i in parents]));return id
            put('source','plan-2',{});put('rig','skeleton',rig.data);put('motion','motion',M,['source','rig']);put('camera','camera',dict(format='camera-1',samples={'s':[cam]}));put('shots','shot-plan',dict(format='shots-1'));put('model','data',dict(format=CEL.MODEL,provider='future',model='model',version='1',adapter='future'))
            e=dict(i=10,n=1,shot='s',parts=[dict(layer=a+'.head',state='visible',drawn_i=0)])
            put('xsheet','xsheet',dict(rates={'24':{'frames':[dict(show={a:'draw'})]}}),['motion','shots','source'])
            put('picture','picture-plan',dict(size=[64,64],layers=[dict(kind='part',actor=a,part='head',side='C',id=a+'.head')],expected={'24':[e]}),['motion','camera','xsheet','rig'])
            from regress.f_cel_appearance import populate
            pack,identity=populate(pack,rig.data,identity,a,'head',False);put('pack','asset-pack',pack,['rig'])
            record=dict(parents=[{'id':x} for x in ('motion','camera','xsheet','picture','shots','model','pack')]);proj=NS(shot=lambda _:None,camera=lambda *a:np.eye(3,4),geometry=lambda *a:{'w':4})
            with patch.object(CEL,'read',side_effect=docs.__getitem__),patch.object(CEL,'actor_scope',return_value=identity),patch.object(CEL,'available_packs',return_value={a:('pack',pack,'rig')}),patch.object(CEL.XS,'check',return_value=[{'verdict':'PASS'}]),patch.object(CEL.LP,'check',return_value=[{'verdict':'PASS'}]),patch.object(CEL.RD,'Plan',return_value=proj),patch.object(B,'source_grid',return_value=grid):
                if changed:
                    with self.assertRaisesRegex(PC.Hold,'source performance changed'):CEL.derive(None,None,rec,record)
                else:
                    result=CEL.derive(None,None,rec,record);self.assertEqual(len(result['jobs']),1);p=result['jobs'][0]['source_performance'];self.assertEqual(p['source_plan']['id'],'source');self.assertEqual(p['asset_actor'],identity[a]['asset_actor']);self.assertEqual(result['jobs'][0]['actor'],a);self.assertEqual(result['shots']['kind'],'shot-plan');appearance=result['jobs'][0]['source_appearance'];self.assertEqual(appearance['actor'],a);self.assertEqual(appearance['state'],identity[a]['state']);self.assertEqual(appearance['costume'][0]['anchor'],'neck');self.assertEqual(appearance['hair']['status'],'absent')
                    rec['shots'][1]['kind']='data'
                    with self.assertRaisesRegex(PC.Hold,'exact current typed shot-plan'):CEL.derive(None,None,rec,record)
    def test_exact_production_job_checksum_includes_semantic(self):
        from regress import production_cels as T
        # Independent structural job recipe, not a production authority.
        n,i,g,*_=T.data();j=n['jobs'][0];j['source_performance']=B.attach(*fixture());j['id']=PC.digest({k:v for k,v in j.items() if k not in ('id','uses')});o=PC.recipe(n,i,g);self.assertEqual(PC.numeric_view(o),n)
        n['jobs'][0]['source_performance']['source_state']['eyes']='closed'
        with self.assertRaisesRegex(ValueError,'job ID invalid'):PC.recipe(n,i,g)
if __name__=='__main__':unittest.main()
