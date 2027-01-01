"""Original source weather semantics on paired finite numeric layout fixtures.
No real weather/material measurement, media, observer or production approval.
"""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress.precipitation import fixture,raw
from world import native_layout_authoring as N,background_plan as B,precipitation as PREC,source_proof as SP
from grey3d.motion3_clock import MotionClock
from motion import worker as W

class Tests(unittest.TestCase):
    def test_two_source_weather_layout_states(self):
        for k in (0,1):
            D,pins=fixture(k);P=D['plan'];M=copy.deepcopy(D['motion']);clock=MotionClock.from_motion(M)
            self.assertEqual(P['status'],'BLOCKED') # source physical execution remains unresolved
            transport=PREC.simulate(raw(D),pins);events=transport['event_schedule'];a,b,c=[r['i'] for r in events]
            self.assertTrue(a<b<c<clock.terminal_i)
            self.assertGreater(transport['rows'][b]['airborne_kg'],0)
            loc=P['places'][0]['id'];sid=M['surfaces'][0]['id'];M['surfaces'][0]['material']='fixture-stone'
            # Numerical camera/receiver metadata only. Actual source native
            # motion/render is not asserted by this collector fixture.
            shot_rows=[dict(id=s['id'],i=[10*x for x in s['f']]) for s in P['shots']]
            pic=dict(format='picture-plan-2',size=[32,20],fps=[24,48,60],shots=shot_rows)
            cam=dict(format='camera-1',samples={s['id']:[dict(i=i,matrix=[[20.,0.,16.,0.],[0.,20.,10.,0.],[0.,0.,1.,0.]]) for i in range(*s['i'])] for s in shot_rows})
            def labels(i):return ('unmeasured-prehistory' if i<a else 'rain' if i<b else 'precipitation-off')
            l=dict(format=B.LAYOUT,scene='fixture-scene',parents={},locations=[dict(id=loc,palette={'fixture-stone':[80,90,100]},sky=None,states=[dict(i=i,id=labels(i),weather=labels(i),lighting='fixture-day') for i in range(clock.samples_n)])],objects=[dict(id='collector',location=loc,role='set-static')],surface_materials={sid:'fixture-stone'},anchors=[],shots=[dict(id=s['id'],location=loc) for s in shot_rows])
            def check(L):
                B.Layout(M,L,pic,cam,clock,B.export_rate(24),32,20)
                N.source_weather(P,L,clock)
            check(l)
            # Existing exact field claims alone accepted wrong persistent
            # weather under explicit engineering assumptions, even though
            # source independently declares cessation. No live signature.
            units={u['id']:u for u in P['source']['units']};u=P['source']['units'][0]['id'];text=units[u]['text'];first={u:0}
            shot_scope={s['id']:[s['i'][0],s['i'][1] if s['i'][1]==clock.terminal_i else s['i'][1]-1] for s in shot_rows}
            for when,badlabel in [(a,'precipitation-off'),(b,'rain'),(c,'rain'),(clock.terminal_i,'rain')]:
                wrong=copy.deepcopy(l);r=wrong['locations'][0]['states'][when];r.update(id='bad-'+str(when),weather=badlabel)
                B.Layout(M,wrong,pic,cam,clock,B.export_rate(24),32,20)
                expected,values=N.expected(wrong,clock.terminal_i,shot_scope)
                src=dict(id='story',kind='story-source',version=1,fp='a'*64,sha256='b'*64)
                pkt=dict(format=N.PACKET,request={},author='fixture',layout=wrong,claims=[dict(**v,relation='engineering-assumption',evidence=dict(artifact=src,unit=u,span=[0,len(text)],quote=text,method='author-choice',units=SP.field_units(key,values[key]),reason='fixture authored assumption, not actual source weather')) for key,v in expected.items()])
                N.claims(pkt,dict(context={'story':src}),{},clock,units,first,shot_scope,{})
                with self.assertRaisesRegex(ValueError,'contradicts exact source effect'):check(wrong)
            for when,badlabel,why in [(a-1,'rain','before exact source onset'),(a,'wind-calm','explicit precipitation state required'),(b,'clear','explicit precipitation state required')]:
                wrong=copy.deepcopy(l);r=wrong['locations'][0]['states'][when];r.update(id='bad-'+str(when),weather=badlabel)
                with self.assertRaisesRegex(N.Hold,why):check(wrong)
            # Rain stopped is not a claim of dryness: continued independently
            # modeled residual water survives this symbolic off state.
            self.assertGreater(transport['rows'][-1]['drained_kg'],0)
            self.assertEqual(l['locations'][0]['states'][c]['weather'],'precipitation-off')
            wrong=copy.deepcopy(l);wrong['locations'].append(dict(copy.deepcopy(wrong['locations'][0]),id='other-room'));wrong['shots'][-1]['location']='other-room'
            with self.assertRaisesRegex(N.Hold,'explicit spatial scope'):check(wrong)
    def test_opening_continuation_not_late_source_backdated_weather_or_light(self):
        from regress.f5_source_plan_effects import make,entity,event
        def data(k,kind,late=False,second_place=False):
            who,loc=('guard','yard') if k==0 else ('mason','terrace')
            weather=kind=='rain';change='Rain already falls.' if weather else 'The sky already darkens.'
            action=f'A {who} waits in a {loc}.';units=[action,change] if late else [change,action];a=1 if late else 2;e=2 if late else 1
            rows=[entity(who,a,'A '+who,'person',who),entity(loc,a,'a '+loc,'place',loc),event('wait',a,'waits','wait',who,places=[['in',loc]]),event('change',e,'already falls' if weather else 'already darkens',kind,'world',already=True,how=['already'])]
            if weather:units.append('Rain stops.');rows.append(event('end',3,'Rain stops','rain_stop','world'))
            if second_place:
                units.append('A clerk waits in a room.');u=len(units);rows.extend([entity('clerk',u,'A clerk','person','clerk'),entity('room',u,'a room','place','room'),event('other',u,'waits','wait','clerk',places=[['in','room']])])
            rows.sort(key=lambda z:z['unit']);reading,P=make(' '.join(units),rows);C=MotionClock(240,P['timing']['frames']*10+1)
            act=next(a for a in P['actions'] if a['event']=='change');effect=P['timing']['actions'][act['id']]['effect']*10
            self.assertEqual(P['timing']['actions'][act['id']]['f'][0],0) # planner already bookkeeping != source prehistory
            if weather:
                stop=next(a for a in P['actions'] if a['event']=='end');stop_i=P['timing']['actions'][stop['id']]['effect']*10
                state=lambda i:dict(i=i,id='rain' if i<stop_i else 'off',weather='rain' if i<stop_i else 'precipitation-off',lighting='unmeasured-light')
            else:
                # Exact event marker recipe, independent of the function that
                # must now refuse an unresolved late continuing source scope.
                h=W.sha(W.canon(dict(event=act['event'],action=act['id'],source=act['prov'])))
                state=lambda i:dict(i=i,id='darkening' if i<effect else 'darkened',weather='unmeasured-weather',lighting=('source-darkening:' if i<effect else 'source-darkened:')+h)
            M=dict(format='motion-3',basis='rh-yup-m',hz=240,samples_n=C.samples_n,samples=[dict(i=i,actors={}) for i in range(C.samples_n)],objects=[dict(id='receiver',static=True,transforms=[dict(p=[0,0,0],q=[1,0,0,0])])],surfaces=[dict(id='floor',object='receiver',material='stone',local=[[-1,0,-1],[-1,0,1],[1,0,1],[1,0,-1]])])
            shots=[dict(id=s['id'],i=[10*x for x in s['f']]) for s in P['shots']]
            pic=dict(format='picture-plan-2',size=[32,20],fps=[24],shots=shots);cam=dict(format='camera-1',samples={s['id']:[dict(i=i,matrix=[[20.,0.,16.,0.],[0.,20.,10.,0.],[0.,0.,1.,0.]]) for i in range(*s['i'])] for s in shots})
            L=dict(format=B.LAYOUT,scene='fixture-'+loc,parents={},locations=[dict(id=loc,palette={'stone':[80,90,100]},sky=None,states=[state(i) for i in range(C.samples_n)])],objects=[dict(id='receiver',location=loc,role='set-static')],surface_materials={'floor':'stone'},anchors=[],shots=[dict(id=s['id'],location=loc) for s in shots])
            B.Layout(M,L,pic,cam,C,B.export_rate(24),32,20)
            return P,L,C,shots
        for k in (0,1):
            for kind,check in [('rain',N.source_weather),('darken',N.source_lighting)]:
                P,L,C,shots=data(k,kind);self.assertGreater(len(shots),1);check(P,L,C)
                self.assertEqual(P['status'],'BLOCKED') # no actual weather/lighting/physical approval
                cut=shots[1]['i'][0];wrong=copy.deepcopy(L);row=wrong['locations'][0]['states'][cut];row.update(id='camera-reset',**({'weather':'unmeasured-weather'} if kind=='rain' else {'lighting':'unmeasured-light'}))
                with self.subTest(scene=k,kind=kind,case='cut-reset'),self.assertRaises(N.Hold):check(P,wrong,C)
                P,L,C,_=data(k,kind,late=True)
                with self.subTest(scene=k,kind=kind,case='late'),self.assertRaisesRegex(N.Hold,'cannot backdate to opening'):check(P,L,C)
                P,L,C,_=data(k,kind,second_place=True);self.assertEqual(len(P['places']),2)
                with self.subTest(scene=k,kind=kind,case='source-second-place'),self.assertRaisesRegex(N.Hold,'explicit spatial scope'):check(P,L,C)

    def test_no_precipitation_source_does_not_infer_dry_or_calm(self):
        from regress.f6_motion import fixture as motion
        for k in (0,1):
            P,_,S=motion(k);self.assertFalse([x for x in P['reader']['source_effects'] if x['field']=='precipitation'])
            # Existing authors can explicitly specify uncovered appearance;
            # no rain/calm/dry state is synthesized in this helper.
            N.source_weather(P,{'fixture':'no known weather'},MotionClock(S['hz'],S['samples_n']))
if __name__=='__main__':unittest.main()
