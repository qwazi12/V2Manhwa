"""Exact dual-reader-shaped synthetic original stories; no media or approval."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from plan import source_location_state as LS,story,readings as RD,planner as PP,schema as X,story_scene_assembly as SA
from studio import capability_preflight as CP
from motion import worker as W
T='2027-01-01T06:00:00Z'
A='In a hall, Nia waits. Nia enters a kitchen. Nia waits in the kitchen.'
B='In a station, Ivo waits. Ivo leaves the station. Ivo walks to a garden. Ivo enters the garden. Ivo waits in the garden.'
def pair(k):
    txt=(A,B)[k]
    def rows(p):
        z=[]
        def put(id,ty,u,q,**kw):z.append(dict(id=p+id,type=ty,unit=f'000_{u:03d}',quote=q,**kw))
        def ent(id,u,q,k,n):put(id,'entity',u,q,what=k,name=n)
        def ref(id,u,q,to):put(id,'reference',u,q,means=[p+to],among=[p+to])
        def ev(id,u,q,v,target=None,places=()):
            put(id,'event',u,q,verb=v,actor=p+'actor',places=[[prep,p+pl] for prep,pl in places],**({'target':p+target} if target else {}))
        name,origin,dest=('Nia','hall','kitchen') if k==0 else ('Ivo','station','garden')
        ent('origin',1,'a '+origin,'place',origin);ent('actor',1,name,'person',name);ev('wait1',1,'waits','wait',places=[('in','origin')])
        if k==0:
            ref('actor2',2,name,'actor');ent('dest',2,'a '+dest,'place',dest);ev('entry',2,'enters','enter','dest')
            ref('actor3',3,name,'actor');ref('dest3',3,'the '+dest,'dest');ev('wait2',3,'waits','wait',places=[('in','dest')])
        else:
            ref('actor2',2,name,'actor');ref('origin2',2,'the '+origin,'origin');ev('exit',2,'leaves','leave','origin')
            ref('actor3',3,name,'actor');ent('dest',3,'a '+dest,'place',dest);ev('travel',3,'walks','walk','dest',places=[('to','dest')])
            ref('actor4',4,name,'actor');ref('dest4',4,'the '+dest,'dest');ev('entry',4,'enters','enter','dest')
            ref('actor5',5,name,'actor');ref('dest5',5,'the '+dest,'dest');ev('wait2',5,'waits','wait',places=[('in','dest')])
        return z
    reg=RD.new_register(txt);files=[]
    for p in 'ab':
        raw=W.canon(dict(format=RD.FORMAT,reader='reader-'+p,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(txt.encode()),records=rows(p)));RD.register(reg,raw,txt,T);files.append(raw)
    c=RD.compare(txt,files,reg);return txt,story.text_source(txt,'typed story'),c['reading'],dict(responses=files,register=reg)
class Tests(unittest.TestCase):
    def test_two_exact_compared_source_location_transitions(self):
        for k in (0,1):
            txt,s,r,pr=pair(k);self.assertFalse(r['unresolved'],r['unresolved'])
            p=PP.make(s,reading=r,delivery_rates=(24,48,60));d=LS.derive(s,r,p)
            self.assertTrue(d['independent_reading_shape']);self.assertFalse(d['physical_transport_verified']);self.assertFalse(d['production_ready'])
            actor=next(x['id'] for x in r['entities'] if x['kind']=='character');origin,dest=[x['id'] for x in r['entities'] if x['kind']=='place']
            scope=d['actors'][actor];events=scope['events']
            self.assertEqual(events[0]['after']['place'],origin)
            e=next(q for q in events if q['kind']=='EXPLICIT_SOURCE_ENTRY');self.assertEqual(e['after']['place'],dest);self.assertEqual(scope['final']['place'],dest)
            self.assertIsNone(e['after']['metric_support']);self.assertIsNone(e['after']['physical_presence'])
            self.assertTrue(any(z['role']=='target' and z['entity']==dest for z in e['explicit_source_words']))
            self.assertEqual(e['clock']['native_effect'],p['timing']['actions'][e['clock']['action']]['effect']*10)
            self.assertEqual(X.View(p).end['people'][actor]['support'],p['opening']['world']['ground'],'legacy global metric support is not symbolic location')
            if k:
                exit=next(q for q in events if q['kind']=='EXPLICIT_SOURCE_EXIT');travel=next(q for q in events if q['kind']=='NAMED_TRAVEL_TARGET_NOT_ARRIVAL')
                self.assertEqual(exit['after']['kind'],'OUTSIDE_NAMED_PLACE');self.assertIsNone(exit['after']['place'])
                self.assertEqual(travel['after']['destination'],dest);self.assertIsNone(travel['after']['place'])
                self.assertEqual(e['before']['kind'],'TRANSIT_TARGET_UNRESOLVED')
            # Existing separated scene/native solver still refuses this
            # unbound cross-room path: new symbolic scope isn't admission.
            with self.assertRaises(ValueError):SA.compile(s,r)
            bad=copy.deepcopy(r);entry=next(q for q in bad['events'] if q['verb']=='enter');entry['target']=origin
            with self.assertRaises(ValueError):LS.derive(s,bad)
            bad=copy.deepcopy(r);entry=next(q for q in bad['events'] if q['verb']=='enter');bad['account']=[q for q in bad['account'] if not(q.get('event')==entry['id'] and q.get('how')=='target')]
            with self.assertRaises(ValueError):LS.derive(s,bad)
    def test_actor_locations_not_inherited_from_other_actor_or_camera(self):
        from typed_story_scene_assembly import A as text,pair as split_pair
        s,r,*_=split_pair(text);d=LS.derive(s,r);places={e['name']:e['id'] for e in r['entities'] if e['kind']=='place'}
        actors={e['name']:e['id'] for e in r['entities'] if e['kind']=='character'}
        self.assertEqual(d['actors'][actors['nia']]['final']['place'],places['greenhouse'])
        self.assertEqual(d['actors'][actors['sol']]['events'][0]['before']['kind'],'UNKNOWN')
        self.assertEqual(d['actors'][actors['oren']]['events'][0]['before']['kind'],'UNKNOWN')
        self.assertEqual(d['actors'][actors['oren']]['final']['place'],places['workshop'])
        self.assertFalse(d['physical_transport_verified'])
    def test_capability_preflight_exact_symbolic_holds_no_native_plan(self):
        for k in (0,1):
            txt,s,r,pr=pair(k);h=CP.sha(CP.canonical(dict(responses=[CP.sha(x) for x in pr['responses']],register=pr['register'])))
            d=CP.probe(txt.encode(),CP.sha(txt.encode()),'typed-text',pair=pr,pair_sha256=h)
            self.assertEqual(d['source_location_scope']['authority'],'SOURCE_SYMBOLIC_LOCATION_ONLY')
            self.assertTrue(any(q['feature']=='source-location-transition' and q['status']=='BLOCKED' for q in d['demands']))
            self.assertFalse(d['production_ready'])
    def test_registered_location_scope_gate_reproduces_and_refuses_invented_support(self):
        import tempfile
        from manifest import Manifest
        from studio import capability_record as C
        from f_world_record_worker import entries
        import gateset as GS,policy as PL
        for k in (0,1):
            txt,s,r,pair0=pair(k)
            with tempfile.TemporaryDirectory() as td:
                root=Path(td).resolve();m=Manifest(root/'manifest.json',project='source-location-diagnostic')
                for i,b in [('source',txt.encode()),('reader-a',pair0['responses'][0]),('reader-b',pair0['responses'][1]),('reader-reg',W.canon(pair0['register']))]:
                    f=root/(i+'.data');f.write_bytes(b);m.register(i,'data',f.name,draft=True)
                readers=['reader-a','reader-b','reader-reg'];ids=['source',*readers]
                d=C.derive(entries(m,ids),'source','typed-text',readers=readers)
                self.assertEqual(d['report']['source_location_scope']['authority'],'SOURCE_SYMBOLIC_LOCATION_ONLY')
                f=root/'cap.json';f.write_bytes(W.canon(d));m.register('cap',C.KIND,f.name,parents=ids,draft=True);ctx=GS.Ctx(ROOT,{},f,m=m,id='cap')
                self.assertEqual(GS.run_gates(m,'cap',PL.POLICY,ctx)['inventory'],'NEEDS REVIEW')
                bad=copy.deepcopy(d);actor=next(iter(bad['report']['source_location_scope']['actors'].values()));actor['final']['metric_support']='invented-floor'
                f.write_bytes(W.canon(bad));m.register('cap',C.KIND,f.name,parents=ids,draft=True)
                self.assertEqual(GS.run_gates(m,'cap',PL.POLICY,ctx)['inventory'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
