"""Unrelated original scene stories, exact independently compared source,
real local plans/metric/native motion/camera, no video/AI provider.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT)]
from plan import readings as RD,story,schema as X,planner as PP,story_scene_assembly as SA
from motion import layout_requirements as Q,worker as W,stage as ST,solve as SOL
from regress.typed_scene_fixture import T,A,B,UNKNOWN,MULTI,pair,metric_fixture as fixture
from regress.source_fixture_helpers import write_text

def exit_pair(name,loc,dest,other,*,explicit=False):
    middle=f'In a {dest}, {name} waits. In the {dest}, {other} waits.' if explicit else f'{name} waits. In a {dest}, {other} waits.'
    text=f'In a {loc}, {name} waits. {name} leaves the {loc}. '+middle
    def rows(p):
        a=[]
        def put(i,k,u,q,**kw):a.append(dict(id=p+i,type=k,unit=f'000_{u:03d}',quote=q,**kw))
        def ent(i,u,q,k,n):put(i,'entity',u,q,what=k,name=n)
        def ref(j,u,q,i):put(j,'reference',u,q,means=[p+i],among=[p+i])
        def ev(i,u,q,v,actor,places=(),target=None):put(i,'event',u,q,verb=v,actor=p+actor,places=[[w,p+x] for w,x in places],**({'target':p+target} if target else {}))
        ent('loc',1,'a '+loc,'place',loc);ent('actor',1,name,'person',name);ev('wait1',1,'waits','wait','actor',[['in','loc']])
        ref('act2',2,name,'actor');ref('loc2',2,'the '+loc,'loc');ev('leave',2,'leaves','leave','actor',target='loc')
        ref('act3',3,name,'actor')
        if explicit:
            ent('otherloc',3,'a '+dest,'place',dest);ev('wait2',3,'waits','wait','actor',[['in','otherloc']]);ref('loc4',4,'the '+dest,'otherloc')
        else:
            ev('wait2',3,'waits','wait','actor');ent('otherloc',4,'a '+dest,'place',dest)
        ent('other',4,other,'person',other);ev('wait3',4,'waits','wait','other',[['in','otherloc']])
        return a
    reg=RD.new_register(text);files=[]
    for p in 'ab':
        raw=W.canon(dict(format=RD.FORMAT,reader='reader-'+p,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=rows(p)))
        RD.register(reg,raw,text,T);files.append(raw)
    C=RD.compare(text,files,reg)
    return story.text_source(text,'typed story'),C['reading'],C

class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.h=Path(t.name)
    def test_two_unrelated_source_local_native_scene_plans(self):
        for ix,text in enumerate((A,B)):
            src,r,comp,_,_=pair(text);self.assertFalse(r['unresolved'],comp);self.assertTrue(SA.requires_scene_assembly(r));d=SA.compile(src,r);self.assertTrue(d['production_blocking']);self.assertEqual(len(d['scenes']),2)
            self.assertEqual([u for s in d['scenes'] for u in s['source_units']],[u['id'] for u in src['units']]);self.assertEqual({x['event'] for x in d['global_actions'] if x['role']=='told'},{e['id'] for e in r['events']});self.assertEqual(d['clock']['native_samples'],10*d['clock']['plan_frames']+1)
            self.assertEqual(d['scenes'][0]['global_frames'][1],d['scenes'][1]['global_frames'][0]);self.assertTrue(all(d['clock']['exports'][str(f)]*24==d['clock']['plan_frames']*f for f in (24,48,60)))
            self.assertEqual(d['narration']['status'],'INDEPENDENT_MEASURED_NARRATION_ALIGNMENT_REQUIRED')
            if ix==0:
                self.assertEqual({c['name'] for c in d['scenes'][0]['plan']['characters']},{'nia','sol'});self.assertEqual({c['name'] for c in d['scenes'][1]['plan']['characters']},{'oren'});self.assertFalse(d['transitions'])
            else:
                self.assertEqual(len(d['transitions']),1);self.assertEqual(d['transitions'][0]['authority'],'SOURCE_IDENTITY_ONLY_NO_TRANSPORT_OR_METRIC_STATE_TRANSFER');self.assertEqual(d['transitions'][0]['entity'],next(c['id'] for c in d['scenes'][0]['plan']['characters']))
            for j,s in enumerate(d['scenes']):
                p=s['plan'];self.assertEqual(s['reading']['recorded_as'],'fixture');self.assertIsNone(s['reading']['review']);self.assertEqual(len(p['places']),1)
                # Actual existing metric/source procurement and optimizer,
                # then actual local native solver and camera. No physical
                # concatenation or shared world roots across the scene edit.
                h=self.h/f'{ix}-{j}';h.mkdir();K,B0,Pr,ss=fixture(p,h);sr,pr=W.canon(s['source']),W.canon(p);req=Q.request(sr,pr)
                self.assertFalse(req['holds'],req['holds']);out,C,L=Q.compare_candidate(req,sr,pr,W.canon(K),W.canon(B0),W.canon(Pr),ss)
                stage=ST.from_plan(p,L['layout']);self.assertFalse(ST.problems(stage));paths={}
                for i,b in ss.items():path=h/(i+'.json');write_text(path,b);paths[i]=path
                motion,cam,why=SOL.solve_bundle(stage,paths,width=160,height=120);self.assertIsNotNone(motion,why);self.assertIsNotNone(cam,why)
                self.assertEqual(set(motion['samples'][0]['actors']),{c['id'] for c in p['characters']});self.assertTrue(cam['diagnostic_only'])
    def test_explicit_departure_disables_inherited_scene_location(self):
        for args in (('Nia','hall','kitchen','Sol'),('Ivo','station','garden','Oren')):
            src,r,comp=exit_pair(*args)
            self.assertFalse(r['unresolved'],comp)
            with self.assertRaisesRegex(ValueError,'explicitly departed'):SA.compile(src,r)
            # Explicit new membership supports a separate editorial scene,
            # never a metric transit or source transport between them.
            src,r,comp=exit_pair(*args,explicit=True)
            self.assertFalse(r['unresolved'],comp);d=SA.compile(src,r)
            self.assertTrue(d['production_blocking']);self.assertEqual(len(d['scenes']),2)
            rows=[q for s in d['scenes'] for u in s['unit_scope'] for q in u['source_location_assertions']]
            exit=next(q for q in rows if q['kind']=='EXPLICIT_SOURCE_EXIT')
            reentry=next(q for q in rows if q['event']==r['events'][2]['id'])
            self.assertEqual(exit['after']['kind'],'OUTSIDE_NAMED_PLACE')
            self.assertEqual(reentry['before']['kind'],'OUTSIDE_NAMED_PLACE')
            self.assertEqual(reentry['after']['place'],d['scenes'][1]['location'])
            self.assertIsNone(reentry['after']['metric_position'])
            self.assertFalse(reentry['physical_motion_verified'])
            self.assertEqual(d['transitions'][0]['authority'],'SOURCE_IDENTITY_ONLY_NO_TRANSPORT_OR_METRIC_STATE_TRANSFER')
    def test_global_native_compiler_refuses_cross_location_teleport(self):
        from studio import plan_compilation as AP
        for source in (A,B):
            s,r,*_=pair(source)
            with self.assertRaisesRegex(ValueError,'multiple source locations require exact separate'):AP.compile_semantics(s,r,{'fps':[24,48,60]})
    def test_unknown_actor_or_cross_scene_physical_relation_holds(self):
        S,R,C,_,_=pair(UNKNOWN);self.assertFalse(R['unresolved'],C);self.assertRaisesRegex(ValueError,'unlocated new actor',SA.compile,S,R)
        S,R,C,_,_=pair(MULTI);self.assertFalse(R['unresolved'],C);self.assertRaisesRegex(ValueError,'uncued new actor',SA.compile,S,R)
        S,R,C,_,_=pair(B)
        bad=copy.deepcopy(R);bad['events'][2]['join']={'type':'during','to':bad['events'][1]['id']}
        self.assertRaisesRegex(ValueError,'straddles',SA.compile,S,bad)
        bad=copy.deepcopy(R);bad['events'][2]['manner']=['in foreign'];self.assertRaises(ValueError,SA.compile,S,bad)
        bad=copy.deepcopy(R);bad['account']=[a for a in bad['account'] if a['unit'] not in ('000_003','000_004') or a.get('entity')!=bad['events'][2]['actor']]
        self.assertRaisesRegex(ValueError,'location source actor word account absent',SA.compile,S,bad)
        self.assertEqual(SA.compile(S,R),SA.compile(S,R))
if __name__=='__main__':unittest.main(verbosity=2)
