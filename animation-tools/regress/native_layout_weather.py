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
    def test_no_precipitation_source_does_not_infer_dry_or_calm(self):
        from regress.f6_motion import fixture as motion
        for k in (0,1):
            P,_,S=motion(k);self.assertFalse([x for x in P['reader']['source_effects'] if x['field']=='precipitation'])
            # Existing authors can explicitly specify uncovered appearance;
            # no rain/calm/dry state is synthesized in this helper.
            N.source_weather(P,{'fixture':'no known weather'},MotionClock(S['hz'],S['samples_n']))
if __name__=='__main__':unittest.main()
