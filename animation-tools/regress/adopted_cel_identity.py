"""Two same-shape independently identified roles; data-only, no signatures."""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch,Mock
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'finish')]
from finish import cel_on_record as C
from assets import design_adoption as DA
from motion import layout_approved as AAG
class Tests(unittest.TestCase):
    def setUp(self):
        self.records={};self.docs={};self.review={'source_event':'event','actor_bindings':[]};self.layout={'people':{}};self.motion={'skeletons':{}}
        def reg(i,kind,d,parents=()):
            self.docs[i]=d
            a=dict(id=i,kind=kind,version=1,fp=C.digest([i,kind]),sha256=C.digest(d),parents=[{'id':q} for q in parents]);self.records[i]=(i,a);return C.pin(a)
        self.reg=reg
        for local,entity in [('a','series:alice'),('b','series:bess')]:
            stable=DA.stable_actor(entity);state='ordinary'
            rig=reg(local+'-rig','skeleton',{'character':stable,'geometry':[1,2,3]})
            job=reg(local+'-job','design-art-job-set',{'identity':entity})
            recipe=reg(local+'-recipe',DA.RECIPE_KIND,dict(job_set=job,canonical_entity=entity,actor=stable,state=state))
            pack=reg(local+'-pack','asset-pack',dict(actor=stable,active_state=state,skeleton={'sha256':rig['sha256']}))
            adopt=reg(local+'-adopt',DA.ADOPT_KIND,dict(format=DA.ADOPT,canonical_entity=entity,actor=stable,state=state,skeleton=rig,recipe=recipe,asset_pack=pack))
            self.review['actor_bindings'].append(dict(plan_actor=local,canonical_entity=entity,asset_actor=stable,state=state,work_job=local+'-work',rig_key=local+'-key',rig=rig,adoption=adopt,recipe=recipe,source_job=job))
            self.layout['people'][local]=dict(character_id=stable,skeleton=local+'-key')
            self.motion['skeletons'][local]=dict(character=stable,sha256=rig['sha256'])
    def rows(self):return C.binding_rows(self.review,self.layout,self.motion,self.records,self.docs.__getitem__)
    def test_two_exact_same_shape_roles(self):
        rows=self.rows();self.assertEqual(set(rows),{'a','b'})
        for a,r in rows.items():
            p=self.docs[a+'-pack'];C.match_adopted_pack(a,rows,p,C.pin(self.records[a+'-pack'][1]),r['rig'],self.docs[a+'-adopt'])
            self.assertEqual(C.asset_actor(a,rows),p['actor'])
            self.assertNotEqual(C.asset_actor(a,rows),a)
    def test_swapped_same_shape_identity(self):
        a,b=self.review['actor_bindings'];a['rig'],b['rig']=b['rig'],a['rig']
        with self.assertRaisesRegex(ValueError,'adoption identity'):self.rows()
    def test_swapped_pack_and_state(self):
        rows=self.rows();a=rows['a']
        with self.assertRaisesRegex(ValueError,'stable adopted'):C.match_adopted_pack('a',rows,self.docs['b-pack'],C.pin(self.records['b-pack'][1]),a['rig'],self.docs['a-adopt'])
        p=copy.deepcopy(self.docs['a-pack']);p['active_state']='alternate'
        with self.assertRaisesRegex(ValueError,'stable adopted'):C.match_adopted_pack('a',rows,p,C.pin(self.records['a-pack'][1]),a['rig'],self.docs['a-adopt'])
    def test_wrong_recipe_and_motion(self):
        a=self.review['actor_bindings'][0];a['source_job']=self.review['actor_bindings'][1]['source_job']
        with self.assertRaisesRegex(ValueError,'source work'):self.rows()
        a['source_job']=C.pin(self.records['a-job'][1]);self.motion['skeletons']['a']['character']='a'
        with self.assertRaisesRegex(ValueError,'native motion'):self.rows()
    def test_missing_and_stale_review(self):
        a=self.review['actor_bindings'].pop()
        with self.assertRaisesRegex(ValueError,'omitted'):self.rows()
        self.review['actor_bindings'].append(a);a['rig']['fp']='0'*64
        with self.assertRaisesRegex(ValueError,'stale'):self.rows()
    def test_selected_chain_not_guard_or_detached(self):
        p=[a['id'] for _,a in self.records.values()]
        self.reg('rev',AAG.REVIEW,self.review,p)
        self.reg('con',AAG.CONSTRAINT,{'actors':{a['plan_actor']:dict(character_id=a['asset_actor'],skeleton=a['rig_key'],skeleton_sha256=a['rig']['sha256']) for a in self.review['actor_bindings']}},['rev'])
        self.reg('layout','metric-layout',{'layout':self.layout},['con'])
        self.reg('motion','motion',self.motion,['layout'])
        m=Mock();m.d={'source':{'event':'event'}}
        m._upstream.side_effect=lambda i: set(p if i=='rev' else ['rev','con','layout',*p])
        with patch.object(C,'read',side_effect=self.docs.__getitem__),patch('finish.production_cels.approved') as approved:
            self.assertEqual(set(C.actor_scope(None,m,self.records,'motion',self.motion)),{'a','b'})
            approved.assert_called_once_with(None,m,['rev','layout','motion'])
            m._upstream.side_effect=lambda i:set(p if i=='rev' else ['con','layout',*p])
            with self.assertRaisesRegex(ValueError,'lacks selected'):C.actor_scope(None,m,self.records,'motion',self.motion)
            m._upstream.side_effect=lambda i:set(p[1:] if i=='rev' else ['rev','con','layout',*p])
            with self.assertRaisesRegex(ValueError,'detached'):C.actor_scope(None,m,self.records,'motion',self.motion)
if __name__=='__main__':unittest.main()
