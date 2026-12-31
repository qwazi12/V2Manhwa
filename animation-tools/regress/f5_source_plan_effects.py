"""Source-grounded physical semantic boundaries, no geometry/render/provider."""
import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from plan import planner as P, readings as R, story, schema as X
from world import source_state_effects as S
T='2026-12-31T00:00:00Z'
def rec(i,k,u,q,**x):return dict(id=i,type=k,unit=f'000_{u:03}',quote=q,**x)
def entity(i,u,q,k,name):return rec(i,'entity',u,q,what=k,name=name)
def event(i,u,q,verb,actor,**x):return rec(i,'event',u,q,verb=verb,actor=actor,**x)
def ref(i,u,q,x):return rec(i,'reference',u,q,means=[x])
def reading(text,records):
    ids={r['id'] for r in records}
    def rename(v):
        if isinstance(v,str) and v in ids:return 'b'+v
        if isinstance(v,list):return [rename(x) for x in v]
        if isinstance(v,dict):return {k:rename(x) for k,x in v.items()}
        return v
    # Only record IDs/typed links are renamed, not plain source values.
    b=[]
    for r in records:
        z=copy.deepcopy(r);z['id']='b'+z['id']
        for k in ('actor','target','of','when','cause','effect','first','second','giver','receiver'):
            if k in z:z[k]=rename(z[k])
        for k in ('means','among','moves'):
            if k in z:z[k]=rename(z[k])
        if 'places' in z:z['places']=[[w,rename(i)] for w,i in z['places']]
        b.append(z)
    raws=[json.dumps(dict(format=R.FORMAT,reader=n,kind='person',recorded_as='fixture',made_at=T,source_sha256=R.sha_bytes(text.encode()),records=L)).encode() for n,L in [('A',records),('B',b)]]
    reg=R.new_register(text)
    for raw in raws:R.register(reg,raw,text,T)
    return R.compare(text,raws,reg)['reading']
def make(t,rs):
    r=reading(t,rs);p=P.make(story.text_source(t,'typed story'),reading=r)
    return r,p
def gripping():
    t='A potter already holds a cup in a room. The potter loses grip on the cup because a gust blows.'
    rows=[entity('potter',1,'A potter','person','potter'),entity('cup',1,'a cup','thing','cup'),entity('room',1,'a room','place','room'),
        event('holding',1,'holds','hold','potter',target='cup',already=True,how=['already'],places=[['in','room']]),
        ref('r1',2,'The potter','potter'),ref('r2',2,'the cup','cup'),
        event('gust',2,'gust blows','gust','world'),
        event('loss',2,'loses grip','forced_release','potter',target='cup',places=[['on','cup']]),
        rec('cause1','cause',2,'because',cause='gust',effect='loss')]
    # Exact actor/target and causal relation; no voluntary release.
    return t,rows
def weather():
    t='A gardener opens a gate in a yard. Rain falls. Rain stops. Water drips.'
    rows=[entity('gardener',1,'A gardener','person','gardener'),entity('gate',1,'a gate','thing','gate'),entity('yard',1,'a yard','place','yard'),
        event('aperture',1,'opens','open','gardener',target='gate',places=[['in','yard']]),
        event('precip',2,'Rain falls','rain','world'),event('cessation',3,'Rain stops','rain_stop','world'),
        event('residual',4,'Water drips','runoff','world')]
    return t,rows
class Tests(unittest.TestCase):
    def test_initial_held_prop_distinct_from_forced_loss(self):
        r,p=make(*gripping())
        self.assertEqual(p['opening']['things']['cup']['held_by'],'potter')
        own=p['reader']['initial_ownership'];self.assertEqual(own[0]['authority'],'SOURCE_EXPLICIT')
        told={a['event']:a for a in p['actions'] if a['role']=='told'}
        self.assertEqual(told['loss']['verb'],'forced_release')
        self.assertEqual(told['loss']['target'],'cup')
        self.assertEqual(told['loss']['because_of'],told['gust']['id'])
        self.assertEqual(p['status'],'BLOCKED')
        self.assertTrue(any(x['field']=='forced_grip_loss' and x['physical_status']=='HOLD' for x in p['reader']['source_effects'] if 'field' in x))
        self.assertFalse(P.validate_source_effects(p,r))
        c=S.compile_obligations(p['source'],p,r)
        self.assertTrue(any(x['field']=='prop_owner' and x['starts_at']==0 and x['value']=='potter' and not x['plan_conflict'] for x in c['obligations']))
    def test_aperture_rain_stop_and_runoff_are_distinct(self):
        r,p=make(*weather())
        e={x['event']:x for x in p['reader']['source_effects'] if 'event' in x}
        self.assertEqual([e[k]['field'] for k in ('aperture','precip','cessation','residual')],['aperture','precipitation','precipitation','residual_water'])
        self.assertEqual([e[k]['value'] for k in ('aperture','precip','cessation','residual')],['open','rain','off','continuing'])
        self.assertNotIn('calm',{a['verb'] for a in p['actions'] if a['role']=='told'})
        self.assertEqual(p['status'],'BLOCKED')
        self.assertFalse(P.validate_source_effects(p,r))
    def test_tampered_event_target_owner_or_hold_rejected(self):
        r,p=make(*gripping())
        mutants=[
            lambda q:q['actions'].remove(next(a for a in q['actions'] if a['event']=='loss')),
            lambda q:next(a for a in q['actions'] if a['event']=='loss').update(target=None),
            lambda q:q['opening']['things']['cup'].update(held_by=None),
            lambda q:q['reader']['initial_ownership'].clear(),
            lambda q:q['reader']['source_effects'].clear(),
            lambda q:q['reader']['relations'].clear(),
            lambda q:q.update(unresolved=[],status='COMPLETE')]
        for mutate in mutants:
            q=copy.deepcopy(p);mutate(q);X.seal(q)
            self.assertTrue(P.validate_source_effects(q,r),q)
    def test_exact_state_and_temporal_source_spans_are_retained(self):
        t='A potter already holds a cup in a room. The potter sits before the potter stands.'
        rows=[entity('potter',1,'A potter','person','potter'),entity('cup',1,'a cup','thing','cup'),entity('room',1,'a room','place','room'),
              event('holding',1,'holds','hold','potter',target='cup',already=True,how=['already'],places=[['in','room']]),
              rec('state1','state',1,'already holds a cup',of='potter',about='holding',value='cup',when='start'),
              ref('r1',2,'The potter','potter'),ref('r2',2,'the potter','potter'),
              event('sit',2,'sits','sit','potter'),event('rise',2,'stands','rise','potter'),
              rec('order1','order',2,'before',first='sit',second='rise',relation='before')]
        r,p=make(t,rows)
        self.assertEqual(p['opening']['things']['cup']['held_by'],'potter')
        rel={x['type']:x for x in p['reader']['relations'] if x['type'] in ('state','order')}
        units={u['id']:u['text'] for u in p['source']['units']}
        for x in rel.values():self.assertEqual(units[x['unit']][slice(*x['span'])],x['quote'])
        self.assertEqual(rel['order']['relation'],'before');self.assertEqual(rel['state']['when'],'start')
        self.assertFalse(P.validate_source_effects(p,r))
        q=copy.deepcopy(p);q['reader']['relations']=[x for x in q['reader']['relations'] if x['type']!='order'];X.seal(q)
        self.assertIn('source state/cause/order relation ledger differs',P.validate_source_effects(q,r))
    def test_inferred_precondition_not_explicit_start(self):
        text='A nurse gives a boy a cup in a room.'
        r=story.OfflineReader().read(story.text_source(text,'typed story'))
        p=P.make(story.text_source(text,'typed story'),reading=r)
        self.assertTrue(p['reader']['initial_ownership'])
        self.assertTrue(all(x['authority']=='INFERRED_PRECONDITION' for x in p['reader']['initial_ownership']))
    def test_precipitation_calm_substitution_and_missing_cause_block(self):
        t,rs=weather();t=t.replace('Rain falls','Rain eases');rs[3:]=[event('bad',2,'Rain eases','calm','world')]
        # Exact source-grounding refuses misclassified precipitation.
        r=reading(t,rs);self.assertFalse(any(e['verb']=='calm' for e in r['events']))
        t,rs=gripping();rs=rs[:-1]
        r,p=make(t,rs)
        self.assertTrue(any(e['verb']=='forced_release' for e in r['events'])) # preserve told loss, not invented cause
        self.assertTrue(any('external force' in x['why'] for x in r['unresolved']))
        self.assertEqual(p['status'],'BLOCKED')
        loss=next(x for x in p['reader']['source_effects'] if x.get('event')=='loss')
        self.assertEqual(loss['causes'],[]);self.assertEqual(loss['physical_status'],'HOLD')
if __name__=='__main__':unittest.main(verbosity=2)
