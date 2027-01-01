"""Exact original source + typed native wind and planned voice metadata only."""
import sys,unittest,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress'),str(ROOT/'studio')]
from finish import sound_world_events as W,sound_editorial as E
from world import source_state_effects as SSE,wind_adapter as WA
from plan import story,planner
from f6_air import fixture
from f6_wind_adapter import pin,span

def control(k=0,wrong=None):
    text=('A guard waits in a yard. The wind blows.' if k==0 else 'A sailor waits on a deck. The wind gusts.')
    if wrong=='repeat':text+=' The wind blows.'
    src=story.text_source(text);reading=story.OfflineReader().read(src);p=planner.make(src,seconds=6)
    _,es,ac,_=SSE.event_map(src,p,reading)
    e=next(x for x in es.values() if x['verb']=='gust');t=p['timing']['actions'][ac[e['id']]['id']]
    M,_=fixture(120,6,wind=False,moving=False);a=t['effect']*5;z=a+20
    if wrong=='early':a-=4;z-=4
    if wrong=='late':a+=4;z+=4
    direction=[1,0,0] if k else [0,0,1]
    # Persistent underlying bed across event boundaries; exact source gust
    # rises from 1 m/s to 5, returns to 1, never resets native bed identity.
    w=dict(format='wind-1',spans=[span('before',0,a,1,direction),span('gust',a+1,z-1,5,direction),span('after',z,M['samples_n']-1,1,direction)])
    meta=dict(events=[dict(id='gust-event',kind='gust',i=[a,z],source=e['quote'] if wrong!='quote' else 'unrelated source event',reason='authored numeric candidate')],gusts=[dict(at_i=a+1,event_id='gust-event',source='explicit transition'),dict(at_i=z,event_id='gust-event',source='explicit return')])
    raw,wp,c=pin(M,w,metadata=meta);field=WA.adapt(M,raw,wp,c)
    C=W.MotionClock.from_motion(M)
    cues=[dict(id='wind:'+r['id'],kind='wind',cause=dict(type='wind',id=r['id']),samples=[W.sample(C,i) for i in r['i']]) for r in E.SP.wind_beds(field)]
    slots=[dict(id='narrator-1',kind='narration',samples=[W.sample(C,a+5),W.sample(C,a+10)])]
    return p,M,es,ac,field,cues,slots

class Cases(unittest.TestCase):
    def test_two_original_source_persistent_beds(self):
        for k in (0,1):
            a=control(k);q=W.wind_source_links(*a);self.assertEqual(len(a[-2]),1)
            r=q['source_links'][0];self.assertEqual(r['status'],'HOLD_EXACT_MODEL_TRANSITION_NOT_ACOUSTIC')
            self.assertEqual(r['field_event'],'gust-event');self.assertEqual(r['field_scope'][0],r['source_effect_i'])
            s=r['cue_links'][0]['scope'];self.assertEqual(s['voice_intersections'][0]['slot'],'narrator-1')
            self.assertEqual(len(s['outside_declared_voice_slots']),2)
            self.assertFalse(s['quiet_verified']);self.assertFalse(q['production_eligible'])
            self.assertGreater(s['candidate_sample_window'][0],a[-2][0]['samples'][0])
            self.assertEqual(q['unbound_bed_cues'],[a[-2][0]['id']])
            self.assertEqual(q['wholly_unbound_bed_cues'],[])
            b=q['bed_coverage'][0]
            self.assertFalse(b['fully_source_bound']);lo,hi=s['candidate_sample_window'];start,end=b['samples']
            self.assertEqual([x['samples'] for x in b['fragments']],[[start,lo],[lo,hi],[hi,end]])
            self.assertEqual([x['source_event_ids'] for x in b['fragments']],[[],[r['source_event']],[]])
            self.assertTrue(all(not x['scheduled'] and x['continuous_bed_no_restart'] for x in b['fragments']))
    def test_multiple_source_gusts_single_persistent_bed(self):
        for text in ('A guard waits in a yard. The wind blows. The wind gusts.',
                     'A sailor waits on a deck. The wind gusts. The wind blows.'):
            src=story.text_source(text);reading=story.OfflineReader().read(src);p=planner.make(src,seconds=6)
            _,events,actions,_=SSE.event_map(src,p,reading);M,_=fixture(120,6,wind=False,moving=False)
            gusts=[e for e in events.values() if e['verb']=='gust'];self.assertEqual(len(gusts),2)
            spans=[];ev=[];changes=[];cursor=0;scopes=[]
            for j,e in enumerate(gusts):
                T=p['timing']['actions'][actions[e['id']]['id']];a=T['effect']*5;b=a+4
                self.assertLess(cursor,a);self.assertLessEqual(b,T['f'][1]*5)
                spans.extend([span('prior'+str(j),cursor,a,1),span('rise'+str(j),a+1,b-1,4)])
                eid='gust'+str(j);ev.append(dict(id=eid,kind='gust',i=[a,b],source=e['quote'],reason='numeric author candidate'))
                changes.extend([dict(at_i=a+1,event_id=eid,source='rise'),dict(at_i=b,event_id=eid,source='settle')]);cursor=b;scopes.append([a,b])
            spans.append(span('tail',cursor,M['samples_n']-1,1))
            raw,wp,c=pin(M,dict(format='wind-1',spans=spans),metadata=dict(events=ev,gusts=changes));field=WA.adapt(M,raw,wp,c)
            C=W.MotionClock.from_motion(M);cues=[dict(id='wind:'+r['id'],kind='wind',cause=dict(type='wind',id=r['id']),samples=[W.sample(C,i) for i in r['i']]) for r in E.SP.wind_beds(field)]
            self.assertEqual(len(cues),1);out=W.wind_source_links(p,M,events,actions,field,cues,[])
            row=out['bed_coverage'][0];parts=row['fragments'];self.assertEqual(len(parts),5)
            self.assertEqual([x['source_event_ids'] for x in parts],[[],[gusts[0]['id']],[],[gusts[1]['id']],[]])
            self.assertEqual(out['unbound_bed_cues'],[cues[0]['id']]);self.assertFalse(row['fully_source_bound'])
            self.assertTrue(all(parts[j]['samples'][1]==parts[j+1]['samples'][0] for j in range(len(parts)-1)))
            # Wrong quote leaves the second occurrence and the tail held,
            # not silently owned by first gust merely sharing the bed ID.
            bad=copy.deepcopy(ev);bad[1]['source']='unrelated source transition'
            raw,wp,ct=pin(M,dict(format='wind-1',spans=spans),metadata=dict(events=bad,gusts=changes));wrong=W.wind_source_links(p,M,events,actions,WA.adapt(M,raw,wp,ct),cues,[])
            self.assertEqual([x['source_event_ids'] for x in wrong['bed_coverage'][0]['fragments']],[[],[gusts[0]['id']],[]])
            self.assertEqual(wrong['unbound_bed_cues'],[cues[0]['id']])
    def test_overlapping_wrong_source_clock_does_not_link(self):
        for fault in ('quote','early','late','repeat'):
            q=W.wind_source_links(*control(wrong=fault));self.assertTrue(all(not r['cue_links'] for r in q['source_links']),fault)
            self.assertTrue(q['unbound_bed_cues']);self.assertFalse(q['quiet_verified'])
    def test_foreign_transition_cannot_supply_source_gust_or_settle(self):
        # Actual independent source parser/planner and exact canonical
        # numeric wind adapter. No actual audio, sound synthesis or listening.
        for k,text,verb,kind in [(0,'A guard waits in a yard. The wind blows.','gust','gust'),(1,'A sailor waits on a deck. The wind calms.','calm','settle')]:
            src=story.text_source(text);reading=story.OfflineReader().read(src);p=planner.make(src,seconds=6)
            _,es,ac,_=SSE.event_map(src,p,reading);e=next(x for x in es.values() if x['verb']==verb);t=p['timing']['actions'][ac[e['id']]['id']]
            M,_=fixture(120,6,wind=False,moving=False);a=t['effect']*5;z=a+4
            self.assertLessEqual(z,t['f'][1]*5)
            sid='source-wind';other='unrelated-model';N=M['samples_n']-1
            events=[dict(id=sid,kind=kind,i=[a,z],source=e['quote'],reason='authored candidate'),dict(id=other,kind='wind',i=[a+2,z],source='separate author event',reason='unrelated speed change')]
            gusts=[dict(at_i=a+1,event_id=sid,source='direction-only source transition')]
            ramps=[]
            spans=[span('before',0,a,2,[1,0,0]),span('direction-only',a+1,a+2,2,[0,0,1])]
            if k==0:
                spans.append(span('foreign-increase',a+3,N,4,[0,0,1]))
                gusts.append(dict(at_i=a+3,event_id=other,source='foreign speed rise'))
            else:
                spans.extend([span('foreign-ramp-mid',a+3,a+3,1,[0,0,1]),span('foreign-calm',z,N,0,[0,0,1])])
                ramps=[dict(id='foreign-ramp',i=[a+2,z],event_id=other,source='foreign speed decrease',start_velocity_mps=[0,0,2],end_velocity_mps=[0,0,0])]
            def run(own):
                md=dict(events=copy.deepcopy(events),gusts=copy.deepcopy(gusts),ramps=copy.deepcopy(ramps))
                if own:
                    md['events'].pop()
                    for x in md['gusts']+md['ramps']:x['event_id']=sid
                raw,wp,c=pin(M,dict(format='wind-1',spans=spans),metadata=md);field=WA.adapt(M,raw,wp,c)
                C=W.MotionClock.from_motion(M);cues=[dict(id='wind:'+r['id'],kind='wind',cause=dict(type='wind',id=r['id']),samples=[W.sample(C,i) for i in r['i']]) for r in E.SP.wind_beds(field)]
                return W.wind_source_links(p,M,es,ac,field,cues,[])
            wrong=run(False);row=wrong['source_links'][0]
            self.assertEqual(row['status'],'HOLD_UNBOUND_SOURCE_WIND');self.assertIsNone(row['field_event']);self.assertEqual(row['cue_links'],[])
            self.assertIn('foreign native wind transition',row['reason']);self.assertEqual(row['foreign_transition_ticks'],[a+3] if k==0 else [a+3,z])
            self.assertTrue(wrong['unbound_bed_cues']);self.assertFalse(wrong['quiet_verified'])
            good=run(True);row=good['source_links'][0]
            self.assertEqual(row['status'],'HOLD_EXACT_MODEL_TRANSITION_NOT_ACOUSTIC');self.assertEqual(row['field_event'],sid)
            self.assertFalse(good['production_eligible']);self.assertFalse(good['quiet_verified'])
    def test_exact_voice_protection_and_no_quiet_claim(self):
        w=W.protect_candidate_window([100,300],[dict(id='a',kind='narration',samples=[0,150]),dict(id='b',kind='dialogue',samples=[200,400])],400)
        self.assertEqual(w['outside_declared_voice_slots'],[[150,200]])
        self.assertEqual([q['samples'] for q in w['voice_intersections']],[[100,150],[200,300]])
        self.assertFalse(w['quiet_verified'])
        self.assertFalse(W.protect_candidate_window(None,[],400)['quiet_verified'])
        with self.assertRaises(ValueError):W.protect_candidate_window([0,300],[dict(id='a',kind='narration',samples=[0,150]),dict(id='b',kind='dialogue',samples=[149,200])],400)
    def test_weather_tail_and_voice_window(self):
        import runpy
        F=runpy.run_path(str(ROOT/'regress/precipitation.py'))
        for k in (0,1):
            D,p=F['fixture'](k);raw=F['raw'](D);t=W.PR.simulate(raw,p);rows=W.weather_candidate(raw,p,t)
            tail=rows[1];a,b=tail['possible_receiver_activity'];self.assertGreaterEqual(a,tail['source_sample']);self.assertGreater(b,a)
            N=W.sample(W.MotionClock.from_motion(D['motion']),D['motion']['samples_n']-1)
            protected=W.protect_candidate_window([a,b],[dict(id='narrator',kind='narration',samples=[a,b])],N)
            self.assertEqual(protected['outside_declared_voice_slots'],[]);self.assertFalse(protected['quiet_verified'])
    def test_weather_model_clock_not_source_effect(self):
        import runpy
        F=runpy.run_path(str(ROOT/'regress/precipitation.py'))
        for k in (0,1):
            D,p=F['fixture'](k);raw=F['raw'](D)
            old=W.weather_candidate(raw,p,W.PR.simulate(raw,p))
            self.assertTrue(all(r['source_effect_aligned'] and r['model_event_sample']==r['source_sample'] for r in old))
            # Each model timing remains a valid authored diagnostic within
            # its source action; it must not masquerade as the source effect.
            offsets=(1,-1,2)
            for q,shift in zip(D['spec']['schedule'],offsets):q['i']+=shift
            F['repin'](D,p,'spec');raw=F['raw'](D);track=W.PR.simulate(raw,p)
            rows=W.weather_candidate(raw,p,track)
            for a,b,shift in zip(old,rows,offsets):
                self.assertEqual(a['source_sample'],b['source_sample'])
                self.assertEqual(a['source_effect_i'],b['source_effect_i'])
                self.assertEqual(b['model_event_sample']-b['source_sample'],shift*200)
                self.assertEqual(b['model_event_i'],b['native_i'])
                self.assertEqual(b['model_minus_source_samples'],shift*200)
                self.assertFalse(b['source_effect_aligned'])
                self.assertEqual(b['status'],'HOLD_WEATHER_MODEL_CLOCK_DIFFERS_FROM_SOURCE')
                if b['possible_receiver_activity']:
                    self.assertGreaterEqual(b['possible_receiver_activity'][0],b['model_event_sample'])
            # No shifted schedule is repaired, and a forged track fails.
            self.assertEqual([q['i'] for q in track['event_schedule']],[r['model_event_i'] for r in rows])
            bad=copy.deepcopy(track);bad['event_schedule'][1]['i']+=1
            with self.assertRaises(ValueError):W.weather_candidate(raw,p,bad)
    def test_calm_does_not_mean_silence(self):
        src=story.text_source('A guard waits in a yard. The wind calms.');r=story.OfflineReader().read(src);p=planner.make(src,seconds=6)
        _,es,ac,_=SSE.event_map(src,p,r);e=next(x for x in es.values() if x['verb']=='calm');a=p['timing']['actions'][ac[e['id']]['id']]['effect']*5
        M,_=fixture(120,6,wind=False,moving=False)
        w=dict(format='wind-1',spans=[span('before',0,a,4),span('after',a+1,720,0)])
        raw,wp,c=pin(M,w,metadata=dict(events=[dict(id='settle',kind='settle',i=[a,a+1],source=e['quote'],reason='authored candidate')],gusts=[dict(at_i=a+1,event_id='settle',source='authored')]))
        f=WA.adapt(M,raw,wp,c);out=W.wind_source_links(p,M,es,ac,f,[],[])
        q=out['source_links'][0];self.assertEqual(q['status'],'HOLD_EXACT_MODEL_TRANSITION_NOT_ACOUSTIC');self.assertEqual(q['cue_links'],[]);self.assertFalse(q['quiet_verified'])
if __name__=='__main__':unittest.main()
