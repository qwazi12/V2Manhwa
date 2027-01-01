"""Actual original source reader + canonical numeric AIR controls; no media."""
import sys,unittest,copy
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parent)]
from plan import story,planner
from world import source_ambient_response as R,motion3_air as A,wind_adapter as W
from f6_air import fixture
from f6_wind_adapter import pin,span

def setup(kind='dust',frozen=False,early=False,rigid=False):
    sentence=('A guard walks along a stone corridor. The wind scatters dust.' if kind=='dust'
        else 'A gardener walks along a path. The wind scatters leaves.')
    src=story.text_source(sentence);reading=story.OfflineReader().read(src);plan=planner.make(src,seconds=6)
    o=R.obligations(src,plan,reading)[0]
    m,s=fixture(120,6,wind=False,moving=False)
    if rigid:m['things']={kind:{'mass_kg':1}}
    e=copy.deepcopy(s['entities'][3]);e.update(id='parcel01',kind=kind,initial_position_m=[0,0,0],initial_velocity_mps=[0,0,0])
    if frozen:e['drag_kg_s']=0
    s['entities']=[e]
    if kind=='leaf':
        q=copy.deepcopy(e);q.update(id='parcel02',initial_position_m=[.1,0,0]);s['entities'].append(q)
    a=o['effect_frame']*5-int(early);z=a+20
    raw,p,c=pin(m,dict(format='wind-1',spans=[span('before',0,a,0),span('pulse',a+1,z-1,8,[0,1,0]),span('after',z,m['samples_n']-1,0)]),
      metadata=dict(events=[dict(id='gust',kind='gust',i=[a,z],source=o['source']['quote'],reason='explicit hypothetical wind candidate')],gusts=[dict(at_i=a+1,event_id='gust',source='hypothetical'),dict(at_i=z,event_id='gust',source='hypothetical')]))
    s['field']=W.adapt(m,raw,p,c);tracks=A.simulate(m,s)
    args=(src,plan,reading,m,s,tracks,raw,p,c)
    refs=dict(zip(('source','plan','reading','motion','spec','tracks'),map(A.digest,args[:6])))
    refs.update(wind_pin=A.digest(p),wind_contract=A.digest(c))
    req=dict(format=R.FORMAT,pins=refs,bindings=[dict(event=o['event'],subject=kind,wind_event='gust',parcels=[e['id'] for e in s['entities']],assumption='AUTHOR_INFERRED_REPRESENTATIVE_PARCELS')])
    return args,req

class AmbientTests(unittest.TestCase):
    def derive(self,args,req):return R.derive(*args,req,A.digest(req))
    def test_actual_two_original_sources(self):
        for kind in ('dust','leaf'):
            a,r=setup(kind);p=self.derive(a,r)
            self.assertEqual(p['rows'][0]['numeric'],'MEASURED_MODEL_GUST_RESPONSE')
            self.assertEqual(R.check(*a,r,A.digest(r),receipt=p)['verdict'],'NEEDS REVIEW')
            self.assertFalse(p['production_eligible'])
    def test_frozen_and_early(self):
        a,r=setup(frozen=True);p=self.derive(a,r)
        self.assertEqual(R.check(*a,r,A.digest(r),receipt=p)['verdict'],'FAIL')
        a,r=setup(early=True)
        with self.assertRaisesRegex(ValueError,'onset'):self.derive(a,r)
    def test_stale_wrong_role_missing_and_rigid(self):
        a,r=setup();p=self.derive(a,r);s=copy.deepcopy(r)
        s['bindings'][0]['subject']='foreign'
        self.assertEqual(R.check(*a,s,A.digest(s),receipt=p)['verdict'],'FAIL')
        self.assertEqual(R.check(*a,s,A.digest(r),receipt=p)['verdict'],'FAIL')
        s=copy.deepcopy(r);s['bindings']=[]
        self.assertEqual(self.derive(a,s)['rows'][0]['numeric'],'UNBOUND_OR_UNSUPPORTED')
        a,r=setup(rigid=True);self.assertEqual(self.derive(a,r)['rows'][0]['numeric'],'HOLD_COMPETING_RIGID_IDENTITY')
    def test_tampered_trajectory_and_no_implicit_contact(self):
        a,r=setup();p=self.derive(a,r);a=list(copy.deepcopy(a))
        a[5]['tracks'][0]['samples'][270]['points_m'][0][1]+=1
        r['pins']['tracks']=A.digest(a[5])
        self.assertEqual(R.check(*a,r,A.digest(r),receipt=p)['verdict'],'FAIL')
        src=story.text_source('A clerk steps on the floor. Dust rises.')
        plan=planner.make(src,seconds=6)
        self.assertEqual(R.obligations(src,plan,story.OfflineReader().read(src)),[])

if __name__=='__main__':unittest.main()
