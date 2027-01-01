"""Actual original numerical source→motion/camera→body exposure→face plan.
No image, audio, or provider calls; candidate pack metadata is never approved.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R)]
from f5_generality import contract
from f6_motion import numeric_skeleton,S,ST,MotionClock
from motion import layout as L,worker as W
from finish import performance_exposure as PE,xsheet as XS,shot_plan as SP
import planner,story,schema as X
CASES=[
 dict(text='In a park, Ada and Ben wait. They exchange a relieved look.',actors={'ada':('tall',-1,0,75),'ben':('small',1,1,240)},props={},role='relief'),
 dict(text='In a shop, a clerk gives a frightened look to a guard.',actors={'clerk':('small',-1,0,75),'guard':('tall',1,1,240)},props={},role='fear'),
]
def raw(o):return PE.canon(o)
def fixture(c,paths):
    p=planner.make(story.text_source(c['text']),delivery_rates=(24,48,60));pbytes,ct,ss=contract(p,c,paths)
    st=ST.from_plan(p,L.generate(pbytes,ct,ss)['layout']);m,cam,why=S.solve_bundle(st,paths,width=160,height=120)
    assert m is not None and cam is not None,why
    sh=SP.derive(p,st,m,dict(format='audio-intent-1',narration='wordless',effects=True,reason='original dialogue-free numerical fixture'))
    data=dict(source=c['text'].encode(),plan=raw(p),stage=raw(st),motion=raw(m),camera=raw(cam),shots=raw(sh))
    x=XS.build(m,sh,motion_sha=PE.digest(data['motion']));data['xsheet']=raw(x)
    packs={}
    for actor in m['skeletons']:
        def ref(key,space):return dict(id=space+':'+key,sha256=PE.digest((actor+key).encode()))
        ex={r:ref(r,'design') for r in PE.source_role_keys(p,actor)}
        hands=[dict(side=s,face=f,pose='neutral',**ref(s+f,'hand')) for s in 'LR' for f in ('palm','back')]
        packs[actor]=raw(dict(format='actor-asset-pack-1',actor=actor,skeleton=dict(sha256=m['skeletons'][actor]['sha256']),sheet=dict(sha256='a'*64),source_views=dict(expressions=ex,hands=hands)))
    return data,packs
def compile(d,b):
    pins={k:PE.digest(v) for k,v in d.items()};pins['packs']={k:PE.digest(v) for k,v in b.items()};return PE.compile(d,b,pins),pins
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();paths={k:numeric_skeleton(Path(cls.tmp.name),k) for k in ('tall','small')};cls.cases=[fixture(c,paths) for c in CASES]
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual_source_motion_expression_transitions_and_cadence(self):
        for c,(d,b) in zip(CASES,self.cases):
            with self.subTest(source=c['text']):
                out,pins=compile(d,b);self.assertTrue(out['production_blocking']);self.assertFalse(out['art_approved'])
                self.assertTrue(any(t['field']=='expression' and PE.expression_role(t['new'])==c['role'] for T in out['transitions'].values() for t in T))
                self.assertTrue(any(row['transitions'] for track in out['tracks'].values() for row in track))
                self.assertEqual(set(out['tracks']),set(c['actors']));self.assertTrue(all(len(T)==out['samples_n'] for T in out['tracks'].values()))
                self.assertTrue(all(q['authority']=='UNVERIFIED_OR_MISSING_PACK' for q in out['reference_packs'].values()))
                C=MotionClock(Fraction(*out['hz']),out['samples_n'])
                all_ids={q['id'] for D in out['drawings'].values() for q in D}
                for rate,rows in out['rates'].items():
                    self.assertEqual(len(rows),len(C.full_export(int(rate))));self.assertEqual({q for r in rows for q in r['show'].values() if q is not None},all_ids)
                self.assertTrue(PE.verify(d,b,pins,PE.canon(out)))
                changed=copy.deepcopy(out);next(iter(changed['tracks'].values()))[0]['eyes']='closed'
                with self.assertRaises(PE.Refused):PE.verify(d,b,pins,PE.canon(changed))
    def test_stale_identity_and_expression_misread(self):
        d,b=self.cases[0];out,pins=compile(d,b)
        q=copy.deepcopy(b);actor=next(iter(q));other=next(x for x in q if x!=actor);q[actor]=q[other]
        with self.assertRaises(PE.Refused):compile(d,q)
        p=json.loads(d['plan']);e=next(e for e in p['reader']['events'] if e['expression']);e['expression']='brow down, jaw set'
        a=next(a for a in p['actions'] if a['event']==e['id']);a['expression']=e['expression'];X.seal(p)
        q=dict(d,plan=raw(p))
        with self.assertRaises(ValueError):compile(q,b)
        q=dict(d,motion=d['motion']+b' ')
        with self.assertRaises(PE.Refused):PE.compile(q,b,pins)
    def test_missing_expression_and_hand_pose_cannot_use_neutral(self):
        d,b=self.cases[0];actor=next(iter(b));p=json.loads(b[actor]);del p['source_views']['expressions']['relief'];p['source_views']['hands']=p['source_views']['hands'][1:]
        out,_=compile(d,dict(b,**{actor:raw(p)}))
        self.assertTrue(any(r.get('actor')==actor and r.get('role')=='relief' for r in out['missing']))
        self.assertTrue(any(r.get('actor')==actor and r.get('kind')=='hand' for r in out['missing']))
        self.assertTrue(any(q['face_refs'].get('relief','not-required') is None for q in out['drawings'][actor]))
        # A later pack cannot relabel the same asset byte/id as another expression.
        p=json.loads(b[actor]);p['source_views']['expressions']['relief']=p['source_views']['expressions']['neutral']
        with self.assertRaises(PE.Refused):compile(d,dict(b,**{actor:raw(p)}))
    def test_anger_role_and_typed_pack_approval_do_not_fake_evidence(self):
        p=planner.make(story.text_source('In a shop, a clerk gives an angry look to a guard.'),delivery_rates=(24,48,60))
        self.assertIn('anger',PE.source_role_keys(p,'clerk'));self.assertNotIn('brow down, jaw set',PE.source_role_keys(p,'clerk'))
        d,b=self.cases[0];actor=next(iter(b));pack=json.loads(b[actor]);pack.update(status='PASS',production_eligible=True,approval={'decision':'approved'})
        out,_=compile(d,dict(b,**{actor:raw(pack)}));self.assertEqual(out['reference_packs'][actor]['authority'],'UNVERIFIED_OR_MISSING_PACK')
        self.assertFalse(out['art_approved']);self.assertTrue(out['production_blocking'])
        for row in out['drawings'][actor]:
            self.assertEqual(row['actual_pose_sha256'],PE.digest(PE.canon(json.loads(d['motion'])['samples'][row['actual_pose_i']]['actors'][actor])))
    def test_conflicting_transition_same_tick_is_not_last_wins(self):
        d,_=self.cases[0];p=json.loads(d['plan']);a=next(a for a in p['actions'] if a['expression']);q=copy.deepcopy(a);q['id']='planted-conflict';q['expression']='brow down, jaw set';p['actions'].append(q);p['timing']['actions'][q['id']]=copy.deepcopy(p['timing']['actions'][a['id']])
        C=MotionClock.from_motion(json.loads(d['motion']))
        with self.assertRaisesRegex(PE.Refused,'overlapping|same-tick'):PE.transitions(p,C,a['actor'])
from fractions import Fraction
if __name__=='__main__':unittest.main(verbosity=2)
