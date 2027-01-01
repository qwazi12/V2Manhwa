"""Exact source metric work order, two unrelated source-native plans.

Fixture readers, rig and material records are disposable; actual numeric
placement and existing exhaustive documentary claim scope are exercised.
No actual source authority, image, provider or renderer.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from plan import readings as RD,planner as PP,story
from motion import layout_requirements as Q,layout_approved as A,worker as W,stage as ST
from f6_motion import numeric_skeleton
from unseen_reader_routes import TEXT,pure_compare,T
import keys

DIM='In a conservatory, Ivo waits. Sela looks at a 2 meter tall steel obelisk.'
SIDE='In a solarium, Soren waits. Tavi waits to the left of Soren.'
AMB='In a conservatory, Ivo waits. Sela looks at a roughly 2 meter tall steel obelisk.'
ACTOR='In a solarium, 180 centimeter tall Umi waits.'
SURFACE='In a solarium, Umi waits on a 4 meter wide stone floor.'
def pair(text):
    def response(p):
        R=[]
        def put(i,k,u,q,**kw):R.append(dict(id=p+i,type=k,unit=f'000_{u:03d}',quote=q,**kw))
        if text in (DIM,AMB):
            put('place','entity',1,'a conservatory',what='place',name='conservatory');put('ivo','entity',1,'Ivo',what='person',name='Ivo');put('wait','event',1,'waits',actor=p+'ivo',verb='wait',places=[['in',p+'place']])
            put('sela','entity',2,'Sela',what='person',name='Sela')
            q='a 2 meter tall steel obelisk' if text==DIM else 'a roughly 2 meter tall steel obelisk';traits=['2','meter','tall','steel']+(['roughly'] if text==AMB else [])
            put('obelisk','entity',2,q,what='thing',name='obelisk',traits=traits);put('look','event',2,'looks',actor=p+'sela',verb='look',target=p+'obelisk',places=[['at',p+'obelisk']])
        elif text in (ACTOR,SURFACE):
            put('place','entity',1,'a solarium',what='place',name='solarium')
            if text==ACTOR:
                put('umi','entity',1,'180 centimeter tall Umi',what='person',name='Umi',traits=['180','centimeter','tall']);put('wait','event',1,'waits',actor=p+'umi',verb='wait',places=[['in',p+'place']])
            else:
                put('umi','entity',1,'Umi',what='person',name='Umi');put('floor','entity',1,'a 4 meter wide stone floor',what='surface',name='floor',traits=['4','meter','wide','stone']);put('wait','event',1,'waits',actor=p+'umi',verb='wait',places=[['in',p+'place'],['on',p+'floor']])
        else:
            put('place','entity',1,'a solarium',what='place',name='solarium');put('soren','entity',1,'Soren',what='person',name='Soren');put('wait','event',1,'waits',actor=p+'soren',verb='wait',places=[['in',p+'place']])
            put('tavi','entity',2,'Tavi',what='person',name='Tavi');put('ref','reference',2,'Soren',means=[p+'soren'],among=[p+'soren']);put('wait2','event',2,'waits',actor=p+'tavi',verb='wait',places=[['to the left of',p+'soren']])
        return W.canon(dict(format=RD.FORMAT,reader='reader-'+p,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=R))
    reg=RD.new_register(text);files=[response(p) for p in 'ab']
    for b in files:RD.register(reg,b,text,T)
    return RD.compare(text,files,reg)

def plan(text):
    C=pure_compare(text) if text==TEXT else pair(text)
    src=story.text_source(text,'typed story');P=PP.make(src,reading=C['reading'],delivery_rates=(24,48,60));return src,P,C

def rect(x,z,w=.2,h=.2):return [[x-w,z-h],[x+w,z-h],[x+w,z+h],[x-w,z+h]]

def fixture(P,home):
    s=P['places'][0]['surfaces'][0]['id'];n=len(P['characters']);anchors={};bind={};ss={}
    for i,a in enumerate(P['characters']):
        key='tall' if i%2==0 else 'small'
        # Actual numeric skeleton schema; copy with explicit distinct fixture
        # character identity rather than silently swapping same-shape actors.
        if key not in ss:raw=Path(numeric_skeleton(home,key)).read_bytes()
        else:raw=ss[key]
        d=W.exact_json(raw,'numeric fixture rig');d['character']='fixture-'+a['id'];k='rig'+str(i)
        ss[k]=W.canon(d);bind[a['id']]=k
        anchors['actor-'+str(i)]=dict(surface=s,polygon_xz=rect(-2+i*2,0),role='entry',source='synthetic independently provided exact placement region')
    props={}
    for i,p in enumerate(P['props']):
        anchors['prop-'+str(i)]=dict(surface=s,polygon_xz=rect(i*2,3),role='prop placement',source='synthetic independently provided exact region')
        is_dim=p['name']=='obelisk';props[p['id']]=dict(shape=dict(kind='box',size=[.4,2.,.4] if is_dim else [.4,.6,.4]),mass=dict(value=15. if is_dim else 3.,source='synthetic independent measurement only'),source='synthetic disposable fixture shape',material=dict(id='steel' if is_dim else 'glass',source='synthetic material fixture',sha256='1'*64))
    K=dict(format=A.LA.FORMAT,source='synthetic exact enclosure/regions fixture only',clearance_m=.03,objects=[dict(id='fixture-floor',static=True,p=[0,0,0],q=[1,0,0,0])],surfaces={s:dict(object='fixture-floor',local=[[-7,0,-7],[-7,0,7],[7,0,7],[7,0,-7]],friction=dict(value=.8,source='synthetic calibration only'),source='synthetic finite support')},anchors=anchors,routes={},default_facing={i:dict(bearing_deg=0.) for i in anchors if i.startswith('actor-')},action_bindings={})
    B=dict(format=A.LR.FORMAT,bindings=bind,rig_sha256={k:W.sha(v) for k,v in ss.items()});Pr=dict(format='metric-prop-geometry-1',props=props)
    return K,B,Pr,ss

class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.h=Path(t.name)
    def test_two_unseen_exact_source_work_orders_and_actual_layout(self):
        for n,text in enumerate((TEXT,DIM)):
            src,P,C=plan(text);self.assertFalse(P['unresolved'],(C['reading']['unresolved'],P));rr,pr=W.canon(src),W.canon(P);J=Q.request(rr,pr);self.assertFalse(J['holds'],J['holds']);self.assertFalse(J['production_eligible'])
            self.assertEqual({r['id'] for r in J['roles'] if r['role']=='actor'},{x['id'] for x in P['characters']});self.assertEqual({r['id'] for r in J['roles'] if r['role']=='prop'},{x['id'] for x in P['props']})
            path=self.h/str(n);path.mkdir();K,B,Pr,ss=fixture(P,path)
            def candidate(K=K,B=B,Pr=Pr,ss=ss,J=J):return Q.compare_candidate(J,rr,pr,W.canon(K),W.canon(B),W.canon(Pr),ss)
            out,C,L=candidate();self.assertFalse(out['production_eligible']);self.assertEqual(set(L['layout']['people']),{x['id'] for x in P['characters']});stage=ST.from_plan(P,L['layout']);self.assertFalse(ST.problems(stage))
            # Location is not a camera/attention point. Real generated idle
            # request is targetless and exact finite source support retained.
            wait=next(a for a in P['actions'] if a['verb']=='wait' and a['target']==P['places'][0]['id'])
            self.assertIsNone(next(r['target'] for r in stage['requests'] if r['id']==wait['id']))
            from motion import place_scope as PS
            surface=L['layout']['people'][wait['actor']]['surface'];self.assertTrue(PS.idle_in_place(P,wait,surface))
            self.assertRaisesRegex(ValueError,'finite support',PS.idle_in_place,P,wait,'foreign-floor')
            wrong=copy.deepcopy(P);aw=next(a for a in wrong['actions'] if a['id']==wait['id']);aw['manner']=['outside '+aw['target']]
            self.assertRaisesRegex(ValueError,'in/at relation',PS.idle_in_place,wrong,aw,surface)
            wrong=copy.deepcopy(L['layout']);wrong['requests'][wait['id']]={'target':{'point':[0,1,0]}}
            self.assertTrue(any('invented gaze' in x for x in ST.problems(ST.from_plan(P,wrong))))
            wrong=copy.deepcopy(P);wrong['places'][0]['prov']={'kind':'unknown','why':'unproven room'}
            self.assertRaisesRegex(ValueError,'source evidence',PS.idle_in_place,wrong,wait,surface)
            # Actual native numerical solver and camera, no render. Distinct
            # actor source IDs stay present, idle location stays targetless.
            from motion import solve as SOL
            paths={}
            for k,b in ss.items():
                f=path/(k+'.json');f.write_bytes(b);paths[k]=f
            motion,cam,why=SOL.solve_bundle(stage,paths,width=160,height=120)
            self.assertIsNotNone(motion,why);self.assertIsNotNone(cam,why);self.assertEqual(set(motion['samples'][0]['actors']),{x['id'] for x in P['characters']});self.assertEqual(set(motion['samples'][-1]['actors']),{x['id'] for x in P['characters']});self.assertTrue(cam['diagnostic_only'])

            if text==DIM:self.assertEqual({(x['field'],x['actual']) for x in out['source_values_compared']},{('height_m',2.),('material','steel')})
            else:self.assertEqual(out['source_values_compared'],[]);self.assertTrue(all(x['source_kind']=='not stated' for x in J['roles'] if x['role'] in ('place','prop')))
            # Existing documentary claim scope remains exactly required. No
            # invented assertion of measured calibration or approval.
            claims=[];vals={};u=src['units'][0]
            for role,m in [('kit',K),('bindings',B),('props',Pr)]:
                for p,v in A.leaves(m):
                    k=role+p;vals[k]=v;claims.append(dict(role=role,path=p,calibration='cal',measurement=k))
            cal=dict(format=A.CAL,origin='disposable independent synthetic fixture only',basis='rh-yup-m',units=W.UNITS,source_unit=u['id'],quote=u['text'],span=[0,len(u['text'])],method='surveyed-metric',values=vals)
            self.assertEqual(len(A.claim_scope(src,K,B,Pr,dict(format=A.CLAIMS,fields=claims),{'cal':cal})),len(vals))
            wrong=copy.deepcopy(K);wrong['surfaces']['foreign-location']=wrong['surfaces'].pop(next(iter(wrong['surfaces'])))
            self.assertRaisesRegex(ValueError,'roster differs',candidate,wrong)
            wrong=copy.deepcopy(J);wrong['roles'].pop();self.assertRaisesRegex(ValueError,'stale/forged',candidate,J=wrong)
            wrong=copy.deepcopy(Pr);pid=next(iter(wrong['props']));wrong['props'][pid].pop('material')
            self.assertRaises(ValueError,candidate,Pr=wrong)
            if text==DIM:
                wrong=copy.deepcopy(Pr);wrong['props'][pid]['shape']['size'][1]=1.
                self.assertRaisesRegex(ValueError,'contradicts exact source dimension',candidate,Pr=wrong)
                wrong=copy.deepcopy(Pr);wrong['props'][pid]['material']['id']='wood'
                self.assertRaisesRegex(ValueError,'contradicts exact source material',candidate,Pr=wrong)
    def test_qualified_measurement_and_ambiguous_relative_axis_hold(self):
        src,P,C=plan(AMB);J=Q.request(W.canon(src),W.canon(P));self.assertTrue(any('qualified/ambiguous' in x['reason'] for x in J['holds']),J)
        src,P,C=plan(SIDE);J=Q.request(W.canon(src),W.canon(P))
        self.assertTrue(J['holds'],J);self.assertFalse(J['production_eligible'])
        self.assertTrue(J['relations'],J);r=J['relations'][0];self.assertEqual(r['relation'],'to the left of');self.assertIsNone(r['world_axis']);self.assertEqual(r['evidence'][0]['quote'].lower(),'to');self.assertTrue(any('left-right' in x['reason'] for x in J['holds']))
    def test_exact_actor_height_and_surface_documentary_hold(self):
        src,P,C=plan(ACTOR);self.assertFalse(P['unresolved'],P['unresolved']);sr,pr=W.canon(src),W.canon(P);J=Q.request(sr,pr);self.assertFalse(J['holds'],J['holds'])
        r=next(x for x in J['roles'] if x['role']=='actor');f=next(x for x in r['measurements'] if x['field']=='height_m')
        self.assertEqual(f['status'],'SOURCE_VALUE_DOCUMENTARY_CALIBRATION_REQUIRED');self.assertEqual(f['source_values'][0]['value'],1.8);self.assertIsNone(f['documentary_value'])
        K,B,Pr,ss=fixture(P,self.h);out,C,L=Q.compare_candidate(J,sr,pr,W.canon(K),W.canon(B),W.canon(Pr),ss)
        self.assertEqual(out['source_values_compared'][0]['actual'],1.8)
        # Supply an independently valid smaller rig instead of mutating a
        # declared height in place; exact source height still blocks.
        b=Path(numeric_skeleton(self.h,'small')).read_bytes();x=W.exact_json(b,'small fixture rig');x['character']='fixture-'+r['id'];ss['rig0']=W.canon(x);B['rig_sha256']['rig0']=W.sha(ss['rig0'])
        self.assertRaisesRegex(ValueError,'contradicts exact source dimension',Q.compare_candidate,J,sr,pr,W.canon(K),W.canon(B),W.canon(Pr),ss)
        src,P,C=plan(SURFACE);J=Q.request(W.canon(src),W.canon(P));r=next(x for x in J['roles'] if x['role']=='surface' and x['source'])
        self.assertEqual({(x['field'],x['value']) for x in r['source_facts']},{('width_m',4.),('material','stone')});self.assertTrue(any(x.get('entity')==r['id'] and 'cannot certify' in x['reason'] for x in J['holds']),J)
    def test_exact_signed_comparison_source(self):
        # Current prior route has real two signed reader commitment/reveal
        # proof. Here separately verify a disposable independent reviewer
        # signature on the same source reading used by the work order.
        from unittest.mock import patch
        import signer as SG
        S,P,C=plan(TEXT);trust,people=keys.make(self.h/'keys',{'test-reviewer':'reviewer'})
        review=RD.review(P,people['test-reviewer'],'disposable source comprehension only')
        from plan import schema as X
        P['reader']['review']=review;P=X.seal(P)
        with patch.object(SG,'TRUST',Path(trust)):
            self.assertEqual(X.reviewed(P),('test-reviewer',''))
        from manifest import Manifest
        project_dir=self.h/'project';project_dir.mkdir();m=Manifest(project_dir/'manifest.json',project='layout-source-disposable-fixture',trust=trust)
        (project_dir/'story.json').write_bytes(W.canon(S));m.register('story','story-source','story.json',draft=True)
        (project_dir/'plan.json').write_bytes(W.canon(P));m.register('plan','plan-2','plan.json',parents=['story'],draft=True)
        J=Q.request(m.file('story').read_bytes(),m.file('plan').read_bytes())
        self.assertEqual(J['source_sha256'],m.d['artifacts']['story']['sha256']);self.assertEqual(J['plan_sha256'],m.d['artifacts']['plan']['sha256'])
        self.assertFalse(J['production_eligible'])
if __name__=='__main__':unittest.main(verbosity=2)
