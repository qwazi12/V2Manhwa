"""Actual independent original-source reader/plan + numeric weather transport.
No renderer, audio, files or media. World collector is explicit synthetic author
metric proxy; the source's actors/aperture and complete native motion remain HOLD.
"""
import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from world import precipitation as R,wind_adapter as W
from f5_source_plan_effects import make,weather,entity,event

def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def source(k):
    if not k:return weather()
    return ('A mason stands on a terrace. Rain falls. Rain stops. Water drips.',[
        entity('mason',1,'A mason','person','mason'),entity('terrace',1,'a terrace','place','terrace'),
        event('standing',1,'stands','wait','mason',places=[['on','terrace']]),
        event('shower',2,'Rain falls','rain','world'),event('end',3,'Rain stops','rain_stop','world'),event('drip',4,'Water drips','runoff','world')])
def fixture(k=0,second_place=False):
    text,records=source(k)
    if second_place:
        text+=' A clerk waits in a room.'
        records += [entity('clerk',5,'A clerk','person','clerk'),entity('room',5,'a room','place','room'),event('other',5,'waits','wait','clerk',places=[['in','room']])]
    reading,plan=make(text,records);src=plan['source'];N=plan['timing']['frames']*10+1
    sid=plan['places'][0]['surfaces'][0]['id'];floor=1. if k else 0.
    m=dict(format='motion-3',basis='rh-yup-m',hz=240,samples_n=N,samples=[dict(i=i,actors={}) for i in range(N)],objects=[dict(id='collector',static=True,transforms=[dict(p=[0,floor,0],q=[1,0,0,0])])],surfaces=[dict(id=sid,object='collector',local=[[-2,0,-2],[-2,0,2],[2,0,2],[2,0,-2]])])
    ws=dict(format='wind-1',spans=[dict(id='authored-constant',i=[0,N-1],speed=1. if k else 0.,direction=[1,0,0])])
    ref=dict(id='fixture:wind-source',version='1',commit='a'*40,sha256=R.sha(enc(ws)))
    C=dict(format=W.CONTRACT,source=ref,motion_sha256=W.digest(m),units='m/s',basis='rh-yup-m',hz=240,samples_n=N,span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
    pin=dict(format='wind-adapter-pin-1',pin=dict(source=ref,contract_sha256=W.digest(C)));wf=W.adapt(m,enc(ws),pin['pin'],C)
    D=dict(zip(list(R.KINDS)[:-1],(src,reading,plan,m,ws,C,pin,wf)));pins={a:dict(id='fixture:'+a,kind=R.KINDS[a],version=1,fp='b'*64,sha256=R.sha(enc(b))) for a,b in D.items()}
    aa={a['event']:a for a in plan['actions'] if a['role']=='told'};schedule=[]
    for e in plan['reader']['source_effects']:
        if e.get('field') not in ('precipitation','residual_water'):continue
        T=plan['timing']['actions'][aa[e['event']]['id']];schedule.append(dict(event=e['event'],i=T['effect']*10,source=e['source'],rate_kg_m2_s=.02 if e['verb']=='rain' else 0.))
    D['spec']=dict(format='precipitation-spec-1',authority='AUTHOR_INFERRED_CANDIDATE',parents=copy.deepcopy(pins),source_assumption='original fixture author metric collector and weighted mass-flux assumptions; no actor/world approval',receiver_surface=sid,receiver_model='finite-horizontal-open-column-collector',receiver_material=dict(name='stone',source='fixture authored impermeable reservoir surface',model='impermeable-retained-water-candidate'),emitter=dict(bounds_xz_m=[-.5,-.5,.5,.5],height_above_receiver_m=.5 if k else .3,cells_xz=[2,1],emit_every_ticks=10,initial_velocity_mps=[0,-.5,0],source='fixture author footprint'),drop=dict(material='liquid-water',material_source='fixture authored water surrogate',representative_mass_kg=.00001,drag_kg_s=.00005),gravity_mps2=[0,-9.81,0],initial_receiver_kg=0.,schedule=schedule,drain=dict(model='first-order-retained-water-outlet',surface=sid,outlet_m=[0,floor,0],rate_s_inv=.6,source='fixture inferred drain reservoir'))
    pins['spec']=dict(id='fixture:spec',kind=R.KINDS['spec'],version=1,fp='b'*64,sha256=R.sha(enc(D['spec'])))
    return D,pins
def raw(D):return {k:enc(v) for k,v in D.items()}
def repin(D,p,k):
    p[k]['sha256']=R.sha(enc(D[k]))
    if k!='spec':D['spec']['parents'][k]=copy.deepcopy(p[k]);p['spec']['sha256']=R.sha(enc(D['spec']))
class Tests(unittest.TestCase):
    def test_actual_typed_sources_mass_and_cessation(self):
        for k in (0,1):
            D,p=fixture(k);r=R.simulate(raw(D),p);self.assertEqual(R.verify(raw(D),p,r),'NEEDS REVIEW')
            a,b,c=[x['i'] for x in r['event_schedule']]
            self.assertGreater(len(r['births']),0);self.assertTrue(all(a<=x['born_i']<b and x['flux_interval'][1]<=b for x in r['births']))
            self.assertTrue(all(x['precipitation']=='off' and x['flux_kg_m2_s']==0 for x in r['rows'][b:]))
            self.assertGreater(r['rows'][b]['airborne_kg'],0)
            self.assertGreater(r['rows'][-1]['drained_kg'],r['rows'][c]['drained_kg'])
            self.assertTrue(all(x['i'][0]>=c and x['mass_kg']>0 for x in r['outlet_discharge']))
            self.assertAlmostEqual(sum(x['mass_kg'] for x in r['outlet_discharge']),r['rows'][-1]['drained_kg'],places=12)
            self.assertTrue(all(abs(x['balance_error_kg'])<1e-10 for x in r['rows']))
            self.assertTrue(any(x['step_i']>=b for x in r['collector_arrivals']))
            self.assertEqual(D['plan']['status'],'BLOCKED');self.assertFalse(r['release'])
            self.assertEqual(len(r['rows']),D['motion']['samples_n'])
    def test_wind_direction_is_transport_not_rain(self):
        D,p=fixture(1);r=R.simulate(raw(D),p);birth={x['id']:x for x in r['births']}
        first=r['collector_arrivals'][0];self.assertGreater(first['position_m'][0],birth[first['id']]['position_m'][0])
        # Wind persists after rain cessation; it creates no birth.
        self.assertTrue(all(x['born_i']<r['event_schedule'][1]['i'] for x in r['births']))
    def test_no_forged_event_or_early_onset(self):
        for which in ('missing','early','forged','stopflux','wrongquote'):
            D,p=fixture()
            if which=='missing':D['spec']['schedule'].pop()
            elif which=='early':D['spec']['schedule'][0]['i']=0
            elif which=='forged':D['spec']['schedule'][0]['event']='unknown'
            elif which=='stopflux':D['spec']['schedule'][1]['rate_kg_m2_s']=.01
            else:D['spec']['schedule'][0]['source']['quote']='invented'
            repin(D,p,'spec')
            with self.subTest(which=which),self.assertRaises(R.Refused):R.simulate(raw(D),p)
    def test_exact_source_effect_clock_and_scene_local_collector(self):
        from world import precipitation_coordinator as C
        def author(D):
            spec={k:v for k,v in D['spec'].items() if k!='parents'}
            return C.author(enc(D['source']),enc(D['reading']),enc(D['plan']),enc(dict(format='precipitation-authoring-1',spec=spec)))
        for k in (0,1):
            D,p=fixture(k);self.assertTrue(author(D));self.assertFalse(R.simulate(raw(D),p)['release'])
            for idx in range(3):
                for shift in (-1,1):
                    d,q=copy.deepcopy(D),copy.deepcopy(p);d['spec']['schedule'][idx]['i']+=shift;repin(d,q,'spec')
                    with self.subTest(scene=k,event=idx,shift=shift):
                        with self.assertRaisesRegex(R.Refused,'exact authored source action effect tick'):R.simulate(raw(d),q)
                        with self.assertRaisesRegex(R.Refused,'exact authored source action effect tick'):author(d)
            d,q=fixture(k,second_place=True);self.assertEqual(len(d['plan']['places']),2)
            with self.assertRaisesRegex(R.Refused,'scene-local world'):R.simulate(raw(d),q)
            with self.assertRaisesRegex(R.Refused,'scene-local world'):author(d)

    def test_stale_and_missing_material(self):
        D,p=fixture();D['motion']['surfaces'][0]['local'][0][0]=-3
        with self.assertRaises(R.Refused):R.simulate(raw(D),p)
        D,p=fixture();D['spec']['drop']['material_source']='';repin(D,p,'spec')
        with self.assertRaises(R.Refused):R.simulate(raw(D),p)
    def test_receiver_and_outlet_foreign(self):
        D,p=fixture();D['spec']['drain']['outlet_m']=[3,0,0];repin(D,p,'spec')
        with self.assertRaises(R.Refused):R.simulate(raw(D),p)
        D,p=fixture();D['spec']['emitter']['bounds_xz_m']=[-3,-.5,.5,.5];repin(D,p,'spec')
        with self.assertRaises(R.Refused):R.simulate(raw(D),p)
    def test_tampered_trajectory_or_mass(self):
        D,p=fixture();r=R.simulate(raw(D),p);r['births'][0]['position_m'][1]+=1
        with self.assertRaises(R.Refused):R.verify(raw(D),p,r)
        D,p=fixture();r=R.simulate(raw(D),p);r['rows'][-1]['drained_kg']+=1
        with self.assertRaises(R.Refused):R.verify(raw(D),p,r)
if __name__=='__main__':unittest.main()
