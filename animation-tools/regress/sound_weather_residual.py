"""Repeated original source precipitation, exact numeric collector clocks only."""
import sys,copy,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
import precipitation as P
from f5_source_plan_effects import entity,event
from finish import sound_world_events as SW

def source(k):
    actor,place=('gardener','yard') if k==0 else ('mason','terrace')
    text=f'A {actor} stands in a {place}. Rain falls. Rain stops. Rain falls again. Rain stops again. Water drips.'
    rows=[entity(actor,1,'A '+actor,'person',actor),entity(place,1,'a '+place,'place',place),event('standing',1,'stands','wait',actor,places=[['in',place]]),
      event('rain1',2,'Rain falls','rain','world'),event('stop1',3,'Rain stops','rain_stop','world'),event('rain2',4,'Rain falls again','rain','world'),event('stop2',5,'Rain stops again','rain_stop','world'),event('drip',6,'Water drips','runoff','world')]
    return text,rows
class Tests(unittest.TestCase):
    def test_two_repeated_source_precipitation_phases(self):
        for k in (0,1):
            with self.subTest(source=k),patch.object(P,'source',source):D,p=P.fixture(k)
            D['spec']['emitter']['height_above_receiver_m']=4.
            P.repin(D,p,'spec');raw=P.raw(D);t=SW.PR.simulate(raw,p);rows=SW.weather_candidate(raw,p,t)
            self.assertEqual([r['kind'] for r in rows],['rain','rain_stop','rain','rain_stop','runoff'])
            first,second=rows[1],rows[3];restart=rows[2]
            self.assertEqual(first['model_precipitation_phase_i'][1],restart['model_event_i'])
            self.assertTrue(all(v['sample']<=first['model_precipitation_phase_samples'][1] for v in first['phase_receiver_arrivals']))
            # Actual old first episode droplets survive the second rain stop.
            self.assertGreater(second['phase_arrival_source_counts'].get('rain1',0),0)
            self.assertGreater(second['phase_arrival_source_counts'].get('rain2',0),0)
            self.assertEqual(second['poststop_receiver_arrival_count'],sum(second['phase_arrival_source_counts'].values()))
            self.assertTrue(all(r['status']=='HOLD_DIAGNOSTIC_WEATHER_ACOUSTICS' for r in rows))
            roster=[v for r in rows if r['kind']!='runoff' for v in r['phase_receiver_arrivals']]
            self.assertEqual(len(roster),len(t['collector_arrivals']))
            self.assertEqual({v['parcel'] for v in roster},{v['id'] for v in t['collector_arrivals']})
            self.assertEqual(len({v['parcel'] for v in roster}),len(roster))
            birth={b['id']:b['source_event'] for b in t['births']}
            self.assertTrue(all(birth[v['parcel']]==v['source_rain_event'] for v in roster))
            for r in (first,second):
                self.assertTrue(not r['possible_receiver_activity'] or r['possible_receiver_activity'][1]<=r['model_precipitation_phase_samples'][1])
            for r in rows[:-1]:
                cuts=r['proposed_source_shot_fragments'];a,b=r['model_precipitation_phase_samples']
                self.assertEqual(cuts[0]['samples'][0],a);self.assertEqual(cuts[-1]['samples'][1],b)
                self.assertTrue(all(x['samples'][1]==y['samples'][0] for x,y in zip(cuts,cuts[1:])))
                self.assertTrue(all(x['no_new_cue'] for x in cuts));self.assertFalse(r['actual_camera_or_scene_receiver_verified'])
            self.assertTrue(any(len(r['proposed_source_shot_fragments'])>1 for r in rows[:-1]))
            self.assertGreater(restart['phase_arrival_source_counts'].get('rain1',0),0)
            # Changing an arrival's source birth or phase timing in an exact
            # model track must fail its independent PR replay first.
            for field in ('birth','arrival'):
                bad=copy.deepcopy(t)
                if field=='birth':bad['births'][0]['source_event']='rain2'
                else:bad['collector_arrivals'][0]['step_i']+=1
                with self.assertRaises(ValueError):SW.weather_candidate(raw,p,bad)
            print('actual source',k,'off phase counts',first['phase_arrival_source_counts'],second['phase_arrival_source_counts'],'restart carryover',restart['phase_arrival_source_counts'])
if __name__=='__main__':unittest.main(verbosity=2)
