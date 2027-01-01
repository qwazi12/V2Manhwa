"""Two original native numeric stories; all tests metadata only."""
import sys,copy,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import native_effect_work as N,production_cels as PC
from regress.effect_raster import roles
from gates import motion_camera as CAM
def fixture(idx=0,i=12):
    D,_=roles(idx);M,A,T,C=(D[k] for k in ('motion','air-spec','air-tracks','camera'));sid=C['shots'][0]['id']
    cam=CAM.read_projection(C['samples'][sid][i],C['width'],C['height']);size=[C['width'],C['height']]
    people={actor:dict(present=True,joints={j:dict(world_m=p) for j,p in row['joints'].items()},parts=[]) for actor,row in M['samples'][i]['actors'].items()}
    frame=dict(i=i,shot=sid,objects={},physical_actors=people,drawing_actors={a:dict(drawn_i=i) for a in people})
    picture=dict(size=size,layers=[dict(id='effects',kind='effects')])
    source=dict(compiled=dict(obligations=[]),findings=[])
    wind=dict(samples=A['field']['samples'])
    return frame,M,A,T,wind,source,picture,cam,size
class Test(unittest.TestCase):
    def test_two_stories(self):
        for idx in (0,1):
            f,M,A,T,W,S,P,C,size=fixture(idx);N.checked_air(M,A,T,W);r=N.frame_work(f,M,A,T,W,S,P,C,size)
            self.assertEqual({x['id'] for x in r['orders']},{x['id'] for x in T['tracks']});self.assertFalse(r['production_eligible'])
            self.assertTrue(any(x['status']=='RIGID_NOT_EFFECT' for x in r['orders']))
            self.assertTrue(any(x.get('attachment') for x in r['orders']))
            self.assertTrue(all(x['status']!='PRODUCTION' for x in r['orders']))
    def test_wrong_track(self):
        f,M,A,T,W,S,P,C,size=fixture();T['tracks'][0]['samples'][f['i']]['points_m'][0][0]+=1
        with self.assertRaises(PC.Invalid):N.checked_air(M,A,T,W)
    def test_wrong_attachment(self):
        f,M,A,T,W,S,P,C,size=fixture();a=next(x for x in T['tracks'] if x['mode']=='tether');a['samples'][f['i']]['points_m'][0][0]+=1
        with self.assertRaises(PC.Invalid):N.frame_work(f,M,A,T,W,S,P,C,size)
    def test_missing_precipitation(self):
        f,M,A,T,W,S,P,C,size=fixture();S['compiled']['obligations']=[dict(field='precipitation',id='rain',event='onset')]
        r=N.frame_work(f,M,A,T,W,S,P,C,size)
        self.assertIsNone(r['precipitation']);self.assertTrue(any('without exact native' in x for x in r['holds']))
        self.assertEqual(r['source_obligations'],S['compiled']['obligations'])
    def test_weighted_precipitation_source_phase(self):
        from regress.precipitation import fixture as weather, raw
        D,p=weather(1);t=N.PREC.simulate(raw(D),p)
        i=t['event_schedule'][1]['i'];f,M,A,T,W,S,P,C,size=fixture()
        # Separate numeric collector story, no inherited actors or AIR particles.
        M=D['motion'];f.update(i=i,physical_actors={},drawing_actors={},objects={})
        A={'entities':[]};T={'tracks':[],'wind_events':[]};W=D['wind-field']
        r=N.frame_work(f,M,A,T,W,S,P,C,size,precip=t)
        z=r['precipitation'];self.assertEqual(z['state']['precipitation'],'off')
        self.assertGreater(len(z['weighted_parcels']),0)
        self.assertTrue(all(q['born_i']<i for q in z['weighted_parcels']))
        bad=copy.deepcopy(t);bad['rows'][i]['particles'][0]['id']='invented'
        with self.assertRaises(PC.Invalid):N.frame_work(f,M,A,T,W,S,P,C,size,precip=bad)
    def test_wrong_wind(self):
        f,M,A,T,W,S,P,C,size=fixture();W=copy.deepcopy(W);W['samples'][0]['velocity_mps']=[100,0,0]
        with self.assertRaises(ValueError):N.checked_air(M,A,T,W)
    def test_registered_missing(self):
        import tempfile
        from manifest import Manifest
        from gateset import Ctx
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'work.json').write_text('{}');m=Manifest(p/'manifest.json',project='fixture')
            m.register('work',N.KIND,'work.json',draft=True,shot='s',frames=[0,0])
            c=Ctx(ROOT,dict(name='fixture',stages=[]),p/'work.json',m=m,id='work')
            self.assertEqual(N.gate(c)[0]['verdict'],'FAIL')
    def test_route_and_dept(self):
        from studio import run as R,department_graph as D,studio_app as APP,lineage as L,policy as P,gateset as G,registry as REG
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            ids=['guide','picture','spec','tracks','wind','source'];p=dict(name='original',fps=24,stages=[dict(id=i,department='planning',diagnostic=True,run=['{py}','motion/worker.py'],makes=[dict(id=i,kind=k,path=i+'.json')]) for i,k in zip(ids,N.ROLES)])
            r=dict(id='work',mode=N.KIND,needs=ids,inputs=ids,params=dict(output_id='work',shot='s',i=0,fps=24))
            a=D.extend(p,[r],Path(tmp))['project']['stages'][-1]
            self.assertEqual(R.coordinator_mode(a),N.KIND);self.assertFalse(R.media_stage(a));self.assertTrue(APP.verify_data_graph({'stages':[a]}))
            with self.assertRaises(ValueError):D.extend(p,[dict(r,inputs=ids[::-1])],Path(tmp))
            with self.assertRaises(ValueError):R.coordinator_mode(dict(a,diagnostic=False))
            o=a['makes'][0];w=dict(format=N.RULES,mode=N.KIND,must_register_draft=True,production_eligible=False,authority='PRIVATE_NATIVE_EFFECT_WORK_METADATA_ONLY',scope=dict(rate='24',shot='s',frames=[0,0]),selected=[dict(id=i,kind=k) for i,k in zip(ids,N.ROLES)],output={k:o[k] for k in ('id','kind','path')}|{'sha256':'a'*64})
            f={o['path']:{'sha256':'a'*64}};self.assertTrue(L.environment_matches(a,w,f));self.assertFalse(L.environment_matches(a,dict(w,scope=dict(rate='24',shot='s',frames=[1,1])),f))
            self.assertEqual(G.ROUTES[N.KIND]['native-effect-work'][0],N.gate);self.assertEqual(P.POLICY['gates'][N.KIND]['effect-visual'],'not-built')
            for q in N.REGISTRY:self.assertFalse(REG.checker_problem(q))
if __name__=='__main__':unittest.main()
