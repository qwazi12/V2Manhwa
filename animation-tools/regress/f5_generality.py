"""Original data-only source corpus, no catch, media, provider or scene code.

Each stated metric region is an independently supplied synthetic scene-design
fixture, not a claim that the text fixes dimensions. Numerical success says
nothing about final art/production quality. Explicit unsupported rows are holds.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R)]
from f6_motion import numeric_skeleton,S,ST,C,MotionClock,planner,story
from motion import layout as L,worker as W,actions as A
import schema as X

# Scene source and metric authoring inputs are data. Same generic pipeline.
GOOD=[
    dict(text='A courier walks along a stone path.',actors={'courier':('tall',0,0,0)},props={},route=('path',0,.4)),
    dict(text='In a library, a librarian waits. The librarian looks at a shelf.',actors={'librarian':('small',0,0,0)},props={'shelf':(1,3,[.3,1.6,.3])}),
    dict(text='In a market, Ada waits. Ben waits. Ada looks at Ben.',actors={'ada':('tall',-1,0,0),'ben':('small',1,1,180)},props={}),
]
HOLDS=[
    ('In a room, a teacher sits. The teacher stands up.','posture'),
    ('In a classroom, a teacher speaks to a student.','speech/listening needs exact audio/phoneme or authorized narrator-recount treatment and independent performance witness'),
    ('In a kitchen, a cook carries a cup.','semantic slot only'),
    ('In a workshop, a painter carries a box. The painter puts down the box.','source pickup/place lacks exact stationary material/load transfer binding'),
    ('In a garden, a gardener waits. A gust blows. The gardener looks at a tree.','gust'),
    ('In a room, a worker holds a cup. The worker drops the cup.','prop holding'),
    ('In a kitchen, a cook takes a cup.','Connecting approach held'),
]
def authored(text):
    p=planner.make(story.text_source(text),delivery_rates=(24,48,60))
    assert not p['unresolved'],p['unresolved']
    return p
def rect(x,z,r=.1):return [[x-r,z-r],[x+r,z-r],[x+r,z+r],[x-r,z+r]]
def contract(p,case,paths):
    raw=W.canon(p)+b'\n';sid=p['places'][0]['surfaces'][0]['id'];anchors={};actors={};ss={};props={};routes={}
    def anchor(id,x,z,role):
        anchors[id]=dict(surface=sid,polygon_xz=rect(x,z),role=role,source='independently authored synthetic metric region')
        return id
    for who,(key,x,z,yaw) in case['actors'].items():
        sk=ss.setdefault(key,Path(paths[key]).read_bytes())
        actors[who]=dict(skeleton=key,skeleton_sha256=W.sha(sk),character_id=json.loads(sk)['character'],anchor=anchor(who+'-entry',x,z,'actor spawn'),facing=dict(bearing_deg=yaw),source='synthetic role-binding and facing')
    for who,(x,z,size) in case['props'].items():
        props[who]=dict(shape=dict(kind='box',size=size),mass=dict(value=.5,source='synthetic declared mass'),anchor=anchor(who+'-region',x,z,'prop placement'),source='synthetic prop design')
    if case.get('route'):
        id,x,z=case['route'];routes[id]=dict(goal_anchor=anchor('route',x,z,'route endpoint'),source='independent route region')
    c=dict(format=L.CONTRACT,basis='rh-yup-m',unit='m',units=W.UNITS,plan_sha256=W.sha(raw),plan_semantic_sha256=p['plan_sha256'],source='independently authored synthetic metric region design',placement_policy='nearest-region-centroid',clearance_m=.05,objects=[dict(id='floor',static=True,p=[0,0,0],q=[1,0,0,0])],surfaces={sid:dict(object='floor',local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]],friction=dict(value=.8,source='synthetic declared friction'),source='synthetic finite floor design')},anchors=anchors,actors=actors,props=props,relations=[],routes=routes,action_constraints={})
    return raw,c,ss
def direct_layout(p):
    # Only to expose explicit unsupported adapter cases, not solve them.
    sid=p['places'][0]['surfaces'][0]['id'];return dict(people={q['id']:dict(skeleton='tall',at=[2*i,0],surface=sid,facing=0) for i,q in enumerate(p['characters'])},surfaces={sid:dict(object='floor',local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]],friction=dict(value=.8,source='synthetic'))},objects=[dict(id='floor',static=True,p=[0,0,0],q=[1,0,0,0])],things={q['id']:dict(at=dict(surface=sid,p=[2,3+i]),shape=dict(kind='box',size=[.12,.2,.12]),mass=dict(value=.3,source='synthetic')) for i,q in enumerate(p['props'])},requests={})

class Tests(unittest.TestCase):
    def test_generic_source_metric_motion_camera_corpus(self):
        with tempfile.TemporaryDirectory() as td:
            paths={key:numeric_skeleton(Path(td),key) for key in ('tall','small')}
            for case in GOOD:
                p=authored(case['text']);raw,c,ss=contract(p,case,paths)
                with self.subTest(source=case['text']):
                    out=L.generate(raw,c,ss);st=ST.from_plan(p,out['layout'])
                    self.assertEqual(set(x['id'] for x in st['people']),set(case['actors']))
                    self.assertFalse(ST.problems(st))
                    m,cam,ref=S.solve_bundle(st,paths,width=160,height=120)
                    self.assertIsNotNone(m,ref);self.assertIsNotNone(cam,ref);self.assertTrue(m['solver']['diagnostic_only']);self.assertTrue(cam['diagnostic_only'])
                    self.assertEqual(set(m['skeletons']),set(case['actors']))
                    native=MotionClock.from_motion(m);self.assertEqual(sum(len(v) for v in cam['samples'].values()),native.terminal_i)
                    self.assertEqual({x['id'] for x in st['requests']},{a['id'] for a in p['actions'] if not ST.visual_only(p,a)})
                    if len(case['actors'])==2:
                        self.assertTrue(any('visual_hold' in x['field'] for x in st['declared']))
                        self.assertTrue(all(set(s['actors'])==set(case['actors']) for s in m['samples']))
    def test_unsupported_cases_are_explicit_holds(self):
        for text,want in HOLDS:
            with self.subTest(source=text):
                p=planner.make(story.text_source(text),delivery_rates=(24,48,60))
                if p['unresolved']:
                    self.assertEqual(p['status'],'BLOCKED');self.assertTrue(any(want in str(x) for x in p['unresolved']),p['unresolved']);self.assertFalse(any(a['verb']=='walk' and a['role']=='connecting' for a in p['actions']));continue
                st=ST.from_plan(p,direct_layout(p))
                self.assertTrue(any(want in str(x) for x in st['unresolved']),st['unresolved'])
                self.assertTrue(ST.problems(st))
                m,why=S.solve(st,{})
                self.assertIsNone(m);self.assertTrue(why)
    def test_visual_hold_does_not_allow_physical_or_uncovered_actions(self):
        p=authored(GOOD[-1]['text']);lay=direct_layout(p);idx=next(i for i,a in enumerate(p['actions']) if ST.visual_only(p,a))
        for mutate in ('affects','source','shot','role'):
            q=copy.deepcopy(p);a=q['actions'][idx]
            if mutate=='affects':a['affects']=['ada']
            elif mutate=='source':a['prov']['from']=['missing']
            elif mutate=='shot':
                for s in q['shots']:s['actions']=[x for x in s['actions'] if x!=a['id']]
            else:a['role']='told'
            X.seal(q);st=ST.from_plan(q,lay)
            self.assertTrue(any(a['id'] in str(x) for x in st['unresolved']));self.assertFalse(ST.visual_only(q,a))
    def test_layout_cannot_turn_sitting_source_into_standing(self):
        p=authored(HOLDS[0][0]);lay=direct_layout(p);lay['people']['teacher']['posture']='standing';st=ST.from_plan(p,lay)
        self.assertEqual(st['people'][0]['posture'],'sitting')
        self.assertTrue(any('contradicts exact source-plan opening' in x['why'] for x in st['unresolved']))
    def test_two_held_props_carry_give_target_selection(self):
        # Actual action kernel, not a full IK/contact acceptance. Two distinct
        # active grip records in separate hands, and a recipient. Deliberately
        # list the wrong prop first to reproduce old first-held behavior.
        def context():
            grips=[dict(id='g-cup',thing='cup',side='L',hold=[0,None],goal={}),dict(id='g-box',thing='box',side='R',hold=[0,None],goal={})]
            b=SimpleNamespace(id='worker',grips=grips,state=lambda *a:None)
            w=SimpleNamespace(things={i:SimpleNamespace(mass=.3) for i in ('cup','box')},bodies={'friend':object()})
            return b,w
        for verb,fn in [('carry',A.carry),('give',A.give)]:
            def rq(**kw):return dict(id='a1',verb=verb,i=[0,240],target={'thing':'box'},part='R',recipient='friend',**kw)
            b,w=context();fn(b,w,rq())
            self.assertFalse(b.grips[0]['goal']);self.assertEqual(b.grips[1]['goal']['moves'][0]['pose'],'carry' if verb=='carry' else 'offer')
            for edit in ({'target':{'thing':'cup'},'part':'R'},{'target':None,'part':None},{'target':{'person':'friend'}},{'target':{'thing':'missing'}}):
                b,w=context();v=rq();v.update(edit)
                with self.assertRaises(A.Refused):fn(b,w,v)
                self.assertTrue(all(not g['goal'] for g in b.grips))
    def test_duplicate_initial_owner_hand_blocks(self):
        p=authored(GOOD[1]['text']);st=ST.from_plan(p,direct_layout(p));t=st['things'][0]
        t['at']=dict(held_by='librarian',hand='L');q=copy.deepcopy(t);q['id']='second';st['things'].append(q)
        self.assertTrue(any('already holds' in x for x in ST.problems(st)))
if __name__=='__main__':unittest.main(verbosity=2)
