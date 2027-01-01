"""Native exact prop and weather candidate metadata only, no audio/media."""
import copy,sys,tempfile,unittest,runpy,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from finish import sound_world_events as W,sound_editorial as E,reviewed_sound as Q
from world import source_state_effects as SSE
P=runpy.run_path(str(R/'regress'/'precipitation.py'))
from f6_prop_transport import source
import f6_motion as F
class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.h=Path(cls.tmp.name);cls.prop=[]
        # Two different original source identities/hand/load tracks.
        for k in (0,1):
            st,rig,p,l,w=source(k,cls.h);m,why=F.S.solve(st,{st['people'][0]['skeleton']:rig});assert m is not None,why
            _,es,ac,_=SSE.event_map(p['source'],p,None);cls.prop.append((p,st,m,es,ac,json.loads(Path(rig).read_bytes())))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_actual_controlled_placements(self):
        for p,st,m,es,ac,sk in self.prop:
            r=W.controlled_placements(p,st,m,es,ac);self.assertEqual(len(r),1);q=r[0];self.assertEqual(q['contact_velocity_mps'],0);self.assertEqual(q['status'],'NO_IMPULSE_IN_SUPPORTED_NUMERIC_MODEL');self.assertGreater(q['support_normal_N_end'],0);self.assertEqual(len(q['source_events']),5);self.assertEqual(len(q['native_object_events']),6)
            print(q['actor'],q['prop'],q['contact_i'],q['contact_sample'],q['support_material'],q['support_normal_N_end'])
    def test_actual_editorial_controlled_dispositions(self):
        from world import wind_adapter as WA
        from finish import sound_assets as A
        for p,st,m,es,ac,sk in self.prop:
            I=dict(format='audio-intent-1',narration='wordless',effects=True,reason='original numerical diagnostic')
            S=E.SH.derive(p,st,m,I);raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,m['samples_n']-1],speed=0.,direction=[1,0,0])]))
            pin=dict(id='fixture',version='1',commit='a'*40,sha256=E.W.sha(raw));contract=dict(format=WA.CONTRACT,source=pin,motion_sha256=WA.digest(m),units='m/s',basis='rh-yup-m',hz=m['hz'],samples_n=m['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
            wind=dict(raw=raw,pin=dict(source=pin,contract_sha256=WA.digest(contract)),contract=contract);skels={next(iter(m['skeletons'])):sk};ms=E.W.sha(E.W.canon(m));sound=E.SP.build(m,S,wind,skels,ms)
            ed=E.build_ledger(p['source'],p,None,st,m,S,I,sound,ms,wind,skels)
            rows=A.bind(ed,{},[]);tasks=Q.obligations(ed,{},rows)
            q=ed['controlled_placements'][0];self.assertTrue(all(x.get('controlled_placement')==q['id'] for x in ed['source_events'] if x['id'] in q['source_events']))
            self.assertTrue(all(next(t for t in tasks if t['id']=='object:'+i)['allowed']==['NO_ADDED_IMPACT_CONTROLLED_LOAD_TRANSFER'] for i in q['native_object_events']))
            self.assertTrue(all(next(t for t in tasks if t['id']=='source:'+i)['allowed']==['NO_ADDED_IMPACT_CONTROLLED_PROP_ACTION'] for i in q['source_events']))
            print('controlled review',q['actor'],'unresolved',[(t['id'],t['reason']) for t in tasks if not t['allowed']])
    def test_false_onset_material_or_load(self):
        p,st,m,es,ac,sk=self.prop[0]
        for fault in ('onset','material','load'):
            q=copy.deepcopy(m);g=next(iter(q['supported_grips'].values()));t=q['things'][g['object']]
            if fault=='onset':next(x for x in t['events'] if x['kind']=='prop_placed')['i']+=1
            elif fault=='material':next(x for x in q['surfaces'] if x['id']==g['transport']['destination_surface'])['material']='invented'
            else:t['transport_load_track'][g['transport']['phases']['lower'][1]]['support_normal_N']+=1
            with self.subTest(fault=fault),self.assertRaises(ValueError):W.controlled_placements(p,st,q,es,ac)
    def test_weather_two_unrelated_and_false_timing(self):
        for k in (0,1):
            D,p=P['fixture'](k);raw=P['raw'](D);t=W.PR.simulate(raw,p);r=W.weather_candidate(raw,p,t);self.assertEqual([x['kind'] for x in r],['rain','rain_stop','runoff']);self.assertTrue(all(x['status']=='HOLD_DIAGNOSTIC_WEATHER_ACOUSTICS' for x in r));self.assertGreaterEqual(r[0]['possible_receiver_activity'][0],r[0]['source_sample']);self.assertGreater(r[1]['poststop_receiver_arrival_count'],0);self.assertGreaterEqual(r[2]['possible_receiver_activity'][0],r[2]['source_sample'])
            print(k,[(x['kind'],x['source_sample'],x.get('possible_receiver_activity'),x.get('last_possible_receiver_sample')) for x in r])
            bad=copy.deepcopy(t);bad['collector_arrivals'][0]['step_i']-=1
            with self.assertRaises(ValueError):W.weather_candidate(raw,p,bad)
if __name__=='__main__':unittest.main()
