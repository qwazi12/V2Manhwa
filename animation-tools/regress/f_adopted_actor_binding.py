"""Actual registered canonical actor binding, data-only same-shape rig tests.
Current gate standing is mocked, never actual approval/art/source authority.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from motion import layout_approved as A,worker as W
from assets import design_jobs as DJ,design_adoption as DA,design_dispatch as DD,historical_character_readoption as HCR
from plan import planner,story
from character import skeleton as SK
from f_component_jobs import data
from manifest import Manifest
from finish import production_cels as PC

class Tests(unittest.TestCase):
    def fixture(self,*,historical=False,wrong_job=False,guard_only=False,wardrobe=False):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);root=Path(t.name).resolve();m=Manifest(root/'manifest.json',project='actor-binding-test')
        P=planner.make(story.text_source('Mira waits in a room. Taro waits in the room.','typed story'),delivery_rates=(24,48,60));rec={}
        def put(i,k,d,parents=(),guards=()):
            f=root/(i+'.json');f.write_bytes(W.canon(d)+b'\n');m.register(i,k,f.name,parents=parents,guard_parents=guards);rec[i]=(f,m.d['artifacts'][i]);return PC.pin(rec[i][1])
        put('plan','plan-2',P);src=put('source','chapter-source-record' if historical else 'original-story-source-record',{'test-only':True})
        roles=[];casts=P['characters']
        for c in casts:
            who=c['id'];ent='canonical:'+who;scope=dict(kind='character',canonical_entity=ent,plan_subject=who);j=dict(scope=scope,source_spans=[dict(unit=c['prov']['unit'])],requirements=dict(costume_variants=[dict(fact_id='coat',value_sha256=A.sha('coat'))]),holds=[],dispatch_authorized=False)
            if wardrobe and who==casts[0]['id']:j['requirements']['costume_variants'].append(dict(fact_id='cloak',value_sha256=A.sha('cloak')))
            j['job_id']='design:'+A.sha(j);roles.append(j)
        J=dict(format=DJ.FORMAT,version=DJ.RULES,source_authorized=True,plan_reviewed=True,plan_sha256=P['plan_sha256'],roles=dict(plan='plan',source_record='source'),jobs=roles);J['jobs_sha256']=A.sha(J)
        jp=put('jobs','design-job-set',J,['plan','source']);adopts=[];rigs=[];mapping={};hashes={}
        for n,j in enumerate(roles):
            who=j['scope']['plan_subject'];ent=j['scope']['canonical_entity'];actor=DA.stable_actor(ent);sh='sheet-'+who;S,_,*_=data();S.update(character=actor,id=sh,fixture=False);sp=put(sh,'character-sheet',S)
            K=SK.build(S,sp['sha256'],1);rid='rig-'+who;kp=put(rid,'skeleton',K,[sh]);rigs.append(rid);mapping[who]=rid;hashes[rid]=kp['sha256']
            if historical:
                d=dict(format=HCR.RULES,current_design_jobs=jp,current_design_job=j['job_id'],current_source=src,entity=ent,state='coat');kind=HCR.KIND
                if wrong_job and n==0:d['current_source']={'id':'other'}
            else:
                d=dict(format=DD.FORMAT,version=DD.RULES,work_order=jp,jobs=[dict(work_job=j['job_id'],state='coat',subject=j['scope'],requirements_sha256=A.sha(j['requirements']))]);kind=DD.JOB_KIND
                if wrong_job and n==0:d['jobs'][0]['work_job']='foreign'
            wp=put('work-'+who,kind,d,['jobs','source']);rp=put('recipe-'+who,'character-sheet-recipe',dict(format=DA.RECIPE,canonical_entity=ent,actor=actor,state='coat',holds=[],job_set=wp),['work-'+who]);aid='adopt-'+who
            ap=dict(format=DA.ADOPT,authority='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS',canonical_entity=ent,actor=actor,state='coat',skeleton=kp,sheet=sp,recipe=rp,production_release=False)
            put(aid,'candidate-design-adoption',ap,[sh,'recipe-'+who]+([] if guard_only and n==0 else [rid]),[rid] if guard_only and n==0 else []);adopts.append(aid)
        return m,rec,P,adopts,rigs,mapping,hashes
    def call(self,*x):
        m,r,p,a,k,b,h=x;return A.current_actor_bindings(m,r,p,'plan','source','jobs',a,k,b,h)
    def test_two_approved_equally_shaped_rigs_and_swapped_mapping(self):
        f=self.fixture();m,r,p,a,k,b,h=f
        sk=[A.data(r,i) for i in k];self.assertEqual(sk[0]['parts'],sk[1]['parts']);self.assertEqual(sk[0]['joints'],sk[1]['joints']);self.assertNotEqual(sk[0]['character'],sk[1]['character'])
        with patch.object(DA,'approved_live',return_value=True):
            result=self.call(*f);self.assertEqual({q['plan_actor'] for q in result},{c['id'] for c in p['characters']});self.assertTrue(all(q['asset_actor']==DA.stable_actor(q['canonical_entity']) for q in result))
            swapped=dict(zip(b,reversed(list(b.values()))))
            with self.assertRaisesRegex(ValueError,'another approved character skeleton'):self.call(m,r,p,a,k,swapped,h)
    def test_historical_current_source_and_wardrobe_exact(self):
        with patch.object(DA,'approved_live',return_value=True):
            self.assertEqual(len(self.call(*self.fixture(historical=True))),2)
            with self.assertRaisesRegex(ValueError,'another current actor/wardrobe/source'):self.call(*self.fixture(historical=True,wrong_job=True))
            with self.assertRaisesRegex(ValueError,'wardrobe changes'):self.call(*self.fixture(wardrobe=True))
    def test_missing_foreign_job_or_guard_only_rig(self):
        with patch.object(DA,'approved_live',return_value=True):
            with self.assertRaisesRegex(ValueError,'another current source work job'):self.call(*self.fixture(wrong_job=True))
            with self.assertRaisesRegex(ValueError,'another approved character skeleton'):self.call(*self.fixture(guard_only=True))
            m,r,p,a,k,b,h=self.fixture()
            with self.assertRaisesRegex(ValueError,'missing exact current adopted actor roster'):self.call(m,r,p,a[:-1],k,b,h)
        with patch.object(DA,'approved_live',return_value=False):
            with self.assertRaises(PC.Hold):self.call(*self.fixture())
    def test_canonical_native_review_direct_roles(self):
        from studio import production_contract as C
        for mode,source in [('native-generated','typed-text'),('native-reuse','chapter-package')]:
            q=C.requirements(source,'wordless',['a','b'],[24],character_mode=mode);need=set(q['adaptive-geometry-review'].direct)
            self.assertTrue({'design-work-orders','design-adoption@a','design-adoption@b','skeleton@a','skeleton@b'}<=need)
        self.assertNotIn('adaptive-geometry-review',C.requirements('typed-text','wordless',['a','b'],[24]))
if __name__=='__main__':unittest.main()
