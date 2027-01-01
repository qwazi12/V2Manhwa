"""Actual native numeric two-story weather exposure and immutable registered replay."""
import copy,importlib.util,json,sys,tempfile,unittest,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from manifest import Manifest
import gateset as GS,policy as PL
from finish import native_effect_work as NEW
from world import precipitation_exposure as E,precipitation_record as R,precipitation as P,wind_adapter as W
from f_world_record_worker import entries
from f5_source_plan_effects import make,entity,event
import f6_motion as F
def enc(x):return F.S.text(x).encode()
def actual(k,h):
    who='guard' if k==0 else 'mason';place='yard' if k==0 else 'terrace'
    text=f'A {who} waits '+('by a crate ' if k else '')+f'in a {place}. Rain falls. Rain stops. Water drips.'
    rows=[entity(who,1,'A '+who,'person',who),entity(place,1,'a '+place,'place',place),event('waiting',1,'waits','wait',who,places=[['in',place]]),event('rain',2,'Rain falls','rain','world'),event('stop',3,'Rain stops','rain_stop','world'),event('runoff',4,'Water drips','runoff','world')]
    if k:rows.insert(2,entity('crate',1,'a crate','thing','crate'))
    r,p=make(text,rows);p=F.planner.make(p['source'],reading=r,delivery_rates=(24,48,60));sid=p['places'][0]['surfaces'][0]['id'];rig=F.numeric_skeleton(h,'tall' if k==0 else 'small')
    layout=dict(people={who:dict(skeleton='rig',at=[0,0],surface=sid,facing=0)},surfaces={sid:dict(object='platform',friction=dict(value=.8,source='synthetic engineering fixture'),local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]])},objects=[dict(id='platform',static=True,p=[0,0,0],q=[1,0,0,0])],requests={a['id']:dict(target=dict(point=[0,0,0])) for a in p['actions'] if a['actor']==who})
    if k:layout['things']={'crate':dict(shape=dict(kind='box',size=[.3,.4,.3]),mass=dict(value=2,source='numeric source fixture'),at=dict(surface=sid,p=[.7,0]))}
    stage=F.ST.from_plan(p,layout);assert not stage['unresolved'], stage['unresolved']
    m,why=F.S.solve(stage,{'rig':rig});assert m is not None,why
    assert p['status']=='BLOCKED' and len([x for x in stage['declared'] if x['field'].startswith('requests.') and x['field'].endswith('.weather_obligation')])==3
    src=p['source'];N=m['samples_n'];M=Manifest(h/'manifest.json','native-precipitation')
    ids={k:'fixture:'+k for k in P.KINDS};ids.update(stage='fixture:stage',rig='fixture:rig',track='fixture:track')
    def reg(key,kind,obj,parents):
        f=h/(key+'.json');f.write_bytes(obj if isinstance(obj,bytes) else enc(obj));M.register(ids[key],kind,f.name,[ids[x] for x in parents],draft=True)
    reg('source','story-source',src,[]);reg('reading','story-reading',r,['source']);reg('plan','plan-2',p,['source','reading']);reg('rig','skeleton',Path(rig).read_bytes(),[])
    reg('stage','stage',stage,['plan','rig']);reg('motion','motion',m,['plan','stage','rig'])
    ws=dict(format='wind-1',spans=[dict(id='authored-constant',i=[0,N-1],speed=0.,direction=[1,0,0])]);reg('wind-source','wind-source',ws,['motion'])
    ref=dict(id=ids['wind-source'],version='1',commit='a'*40,sha256=M.d['artifacts'][ids['wind-source']]['sha256'])
    C=dict(format=W.CONTRACT,source=ref,motion_sha256=W.digest(m),units='m/s',basis='rh-yup-m',hz=m['hz'],samples_n=N,span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
    pin=dict(format='wind-adapter-pin-1',pin=dict(source=ref,contract_sha256=W.digest(C)));wf=W.adapt(m,enc(ws),pin['pin'],C)
    reg('wind-contract','wind-contract',C,['motion','wind-source']);reg('wind-pin','wind-pin',pin,['wind-source','wind-contract']);reg('wind-field','wind-field',wf,['motion','wind-source','wind-contract','wind-pin'])
    pins={a:R.REC.pin(ids[a],entries(M,[ids[a]])) for a in P.KINDS if a!='spec'}
    by={a['event']:a for a in p['actions'] if a['role']=='told'};schedule=[dict(event=e['event'],i=p['timing']['actions'][by[e['event']]['id']]['effect']*10,source=e['source'],rate_kg_m2_s=.02 if e['verb']=='rain' else 0.) for e in p['reader']['source_effects']]
    bounds=[2.,2.,3.,3.] if k==0 else [-.15,-.15,.9,.15]
    spec=dict(format='precipitation-spec-1',authority='AUTHOR_INFERRED_CANDIDATE',parents=pins,source_assumption='explicit fixture engineered finite collector only',receiver_surface=sid,receiver_model='finite-horizontal-open-column-collector',receiver_material=dict(name=(m['surfaces'][0].get('material') or 'stone') if m['surfaces'][0].get('material')!='not stated' else 'stone',source='fixture candidate only',model='impermeable-retained-water-candidate'),emitter=dict(bounds_xz_m=bounds,height_above_receiver_m=2.3,cells_xz=[2,1] if k else [1,1],emit_every_ticks=15,initial_velocity_mps=[0,-.5,0],source='fixture authored finite emitter'),drop=dict(material='liquid-water',material_source='fixture engineering',representative_mass_kg=.00001,drag_kg_s=.00005),gravity_mps2=[0,-9.81,0],initial_receiver_kg=0.,schedule=schedule,drain=dict(model='first-order-retained-water-outlet',surface=sid,outlet_m=[0,0,0],rate_s_inv=.6,source='fixture collector'))
    ids['intent']='fixture:intent';reg('intent','data',dict(format='precipitation-authoring-1',spec={k:v for k,v in spec.items() if k!='parents'}),[])
    roots=[a for a in P.KINDS if a!='spec']
    specraw=R.build(entries(M,[ids[a] for a in roots+['intent']]),diagnostic=True,emit='spec')['precipitation-spec.json']
    reg('spec','precipitation-spec',specraw,roots+['intent'])
    g=GS.run_gates(M,ids['spec'],PL.POLICY,GS.Ctx(ROOT,{},M.file(ids['spec']),m=M,id=ids['spec']))
    assert g['spec']=='NEEDS REVIEW',M.verdict(ids['spec'],'spec')['evidence']
    assert any(f['rule']=='PPT-01' and f['verdict']=='PASS' for f in M.verdict(ids['spec'],'spec')['evidence'])
    ids.pop('intent')
    tr=R.build(entries(M,[ids[a] for a in P.KINDS]),diagnostic=True)['precipitation-tracks.json'];reg('track',R.TRACK,tr,list(P.KINDS))
    return M,ids,p,stage
class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.f=[]
        for k in (0,1):
            h=Path(cls.tmp.name).resolve()/str(k);h.mkdir();cls.f.append(actual(k,h))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_actual_source_native(self):
        for k,(m,ids,p,s) in enumerate(self.f):
            selected=list(ids.values());obj=E.selected(entries(m,selected))
            self.assertGreater(obj['weighted_parcel_samples'],0);self.assertEqual(obj['possible_interception_samples']>0,bool(k));self.assertTrue(obj['receiver_contacts']);self.assertFalse(obj['production_eligible'])
            if k:self.assertTrue(any('prop:crate' in q['possible_interceptors'] for q in obj['possible_interceptions']));self.assertTrue(any('crate' in q['possible_prop_support'] for q in obj['receiver_contacts']))
            tr=json.loads(m.file(ids['track']).read_bytes());i=obj['possible_interceptions'][0]['i'] if k else 0
            q=NEW.weather_exposure(tr,obj,i);self.assertEqual(q['status'],'HOLD_DIAGNOSTIC_EXPOSURE');self.assertEqual(bool(q['possible_interceptions']),bool(k))
            self.assertEqual(NEW.weather_exposure(tr,None,i)['status'],'HOLD')
            with self.assertRaises(ValueError):NEW.weather_exposure(tr,dict(obj,transport_sha256='0'*64),i)
            snap=m.root/'exposure-inputs.json';snap.write_bytes(E.W.canon(entries(m,selected)));out=m.root/'exposure-output'
            proc=subprocess.run([sys.executable,str(ROOT/'world/precipitation_exposure.py'),'--inputs',str(snap),'--output',str(out),'--diagnostic'],cwd=ROOT,capture_output=True,text=True,timeout=180);self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
            f=out/'precipitation-exposure.json';m.register('expose',E.KIND,str(f.relative_to(m.root)),selected,draft=True)
            g=GS.run_gates(m,'expose',PL.POLICY,GS.Ctx(ROOT,{},f,m=m,id='expose'));self.assertEqual(g['exposure'],'NEEDS REVIEW',m.verdict('expose','exposure')['evidence'])
            self.assertTrue(any(x['rule']=='PPE-01' and x['verdict']=='PASS' for x in m.verdict('expose','exposure')['evidence']))
    def test_foreign_and_forged_scope(self):
        m,ids,p,s=self.f[0];selected=list(ids.values());data=entries(m,selected)
        with self.assertRaises(ValueError):E.selected({i:v for i,v in data.items() if i!=ids['rig']})
        bad=copy.deepcopy(data);bad[ids['motion']]['parents']=[z for z in bad[ids['motion']]['parents'] if z['id']!=ids['stage']]
        with self.assertRaises(ValueError):E.selected(bad)
        obj=E.selected(data);obj['possible_interception_samples']+=1;f=m.root/'forged.json';f.write_bytes(enc(obj));m.register('forged',E.KIND,f.name,selected,draft=True)
        self.assertEqual(GS.run_gates(m,'forged',PL.POLICY,GS.Ctx(ROOT,{},f,m=m,id='forged'))['exposure'],'FAIL')
        with self.assertRaises(ValueError):E.build(data,diagnostic=False)
if __name__=='__main__':unittest.main(verbosity=2)
