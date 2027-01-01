"""Two exact compared-reader sources and finite native layout metadata.
No real light measurement, pixels, signing keys, actual art or provider."""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress.f5_source_plan_effects import make,entity,event,ref
from grey3d.motion3_clock import MotionClock
from world import native_layout_authoring as N,background_plan as B,source_proof as SP

def fixture(k):
    if k==0:
        t='A clerk waits in a room. The room darkens.'
        records=[entity('clerk',1,'A clerk','person','clerk'),entity('room',1,'a room','place','room'),event('wait',1,'waits','wait','clerk',places=[['in','room']],already=True),ref('r2',2,'The room','room'),event('dark',2,'darkens','darken','world')]
        loc,mat,prop='room','plaster','shutter'
    else:
        t='A gardener waits in a yard. The sky darkens.'
        records=[entity('gardener',1,'A gardener','person','gardener'),entity('yard',1,'a yard','place','yard'),event('wait',1,'waits','wait','gardener',places=[['in','yard']],already=True),event('sky_dark',2,'The sky darkens','darken','world')]
        loc,mat,prop='yard','clay','canopy'
    reading,P=make(t,records);clock=MotionClock(240,P['timing']['frames']*10+1);a=next(a for a in P['actions'] if a['event'] and a['verb']=='darken');f=P['timing']['actions'][a['id']];start,effect=[10*v for v in (f['f'][0],f['effect'])]
    # Actual B.Layout metric state track with a separate authored moving set
    # surface. Its motion is NOT claimed as the source of darkness.
    size=1. if k==0 else 1.7;plane=[[-size,-size,0.],[size,-size,0.],[size,size,0.],[-size,size,0.]]
    def tr(p):return dict(p=p,q=[1.,0.,0.,0.])
    M=dict(format='motion-3',basis='rh-yup-m',hz=240,samples_n=clock.samples_n,skeletons={},samples=[dict(i=i,actors={}) for i in range(clock.samples_n)],objects=[dict(id='receiver',static=True,transforms=[tr([0.,0.,0.])]),dict(id=prop,static=False,transforms=[tr([size*.01*min(max(i-start,0),effect-start),0.,2.*size]) for i in range(clock.samples_n)])],surfaces=[dict(id='wall-face',object='receiver',material=mat,local=plane),dict(id='moving-face',object=prop,material='wood' if k==0 else 'canvas',local=plane)])
    shots=[dict(id=s['id'],i=[10*v for v in s['f']]) for s in P['shots']];pic=dict(format='picture-plan-2',size=[32,20],fps=[24],shots=shots)
    cam=dict(format='camera-1',samples={s['id']:[dict(i=i,matrix=[[20.,0.,16.,0.],[0.,20.,10.,0.],[0.,0.,1.,0.]]) for i in range(*s['i'])] for s in shots})
    L=dict(format=B.LAYOUT,scene='fixture-'+loc,parents={},locations=[dict(id=loc,palette={r['material']:[90,100,110] for r in M['surfaces']},sky=None,states=[dict(i=i,id='same-state',weather='weather-unmeasured',lighting='steady-authored') for i in range(clock.samples_n)])],objects=[dict(id='receiver',role='set-static',location=loc),dict(id=prop,role='set-dynamic',location=loc)],surface_materials={s['id']:s['material'] for s in M['surfaces']},anchors=[],shots=[dict(id=s['id'],location=loc) for s in shots])
    return P,L,M,pic,cam,clock,start,effect

class Tests(unittest.TestCase):
    def check(self,P,L,M,pic,cam,clock):
        B.Layout(M,L,pic,cam,clock,B.export_rate(24),32,20)
        N.source_weather(P,L,clock);N.source_lighting(P,L,clock)
    def claims(self,P,L,clock,pic,exact_event=False):
        # Previously accepted exact source-linked author choices for every
        # field, even the unchanged lighting across the told darkening.
        units={u['id']:u for u in P['source']['units']};u=P['source']['units'][0]['id'];text=units[u]['text'];first={u:0};scope={s['id']:[s['i'][0],s['i'][1] if s['i'][1]==clock.terminal_i else s['i'][1]-1] for s in pic['shots']}
        want,values=N.expected(L,clock.terminal_i,scope);src=dict(id='story',kind='story-source',version=1,fp='a'*64,sha256=P['source']['sha256'])
        pkt=dict(format=N.PACKET,request={},author='fixture',layout=L,claims=[dict(**v,relation='engineering-assumption',evidence=dict(artifact=src,unit=u,span=[0,len(text)],quote=text,method='author-choice',units=SP.field_units(key,values[key]),reason='fixture author stated appearance only')) for key,v in want.items()])
        if exact_event:
            for r in N.source_light_transitions(P,clock):
                p=r['source'];first[p['unit']]=r['start_i']
                for claim in pkt['claims']:
                    part=claim['path'].split('/');i=claim['scope'][0]
                    if len(part)==5 and part[1]=='locations' and part[3]=='states' and L['locations'][int(part[2])]['states'][i]['lighting'] in (r['darkening'],r['darkened_relative']):
                        claim['evidence'].update({key:p[key] for key in ('unit','span','quote')})
        rows=N.claims(pkt,dict(context={'story':src}),{},clock,units,first,scope,{})[1];self.assertEqual(set(rows),set(want));return dict(ledger={'format':N.RESULT+'-2'},claims=rows)
    def test_two_explicit_source_transitions_and_claims(self):
        for k in (0,1):
            P,L,M,pic,cam,clock,start,effect=fixture(k);self.assertTrue(P['reader']['events']);self.assertEqual(P['status'],'BLOCKED')
            # Reproduce previous source false acceptance without a real
            # owner signature: actual geometric layout and all author claims
            # accepted, precipitation-specific source check did nothing.
            B.Layout(M,L,pic,cam,clock,B.export_rate(24),32,20);self.claims(P,L,clock,pic);N.source_weather(P,L,clock)
            with self.assertRaisesRegex(N.Hold,'explicit source-relative'):N.source_lighting(P,L,clock)
            r=N.source_light_transitions(P,clock)[0];self.assertEqual([r['start_i'],r['effect_i']],[start,effect]);self.assertEqual(r['authority'],'SYMBOLIC_RELATIVE_SOURCE_CHANGE_ONLY')
            # Test actual request writer shape; upstream numeric context and
            # source grant explicitly mocked, not genuine approved evidence.
            ctx={x:x for x in ('story-source','plan-2','stage','motion','camera','picture-plan','world-directives','source-record')};rec={x:(None,dict(id=x,kind=x,version=1,fp='a'*64,sha256='b'*64)) for x in ctx};units={u['id']:u for u in P['source']['units']};first={P['source']['units'][0]['id']:0,r['source']['unit']:start}
            with patch.object(N,'numeric_context',return_value=(ctx,{},dict(plan=P),clock,units,first,{},M,cam,pic,{})),patch.object(N,'grant',return_value={'test':'not actual grant'}):
                req=N.request(None,None,rec,[],[])
                self.assertEqual(req['format'],N.REQUEST+'-2');self.assertEqual(req['obligations']['lighting_transitions'],[r]);self.assertFalse(req['production_release'])
            for q in L['locations'][0]['states']:
                if q['i']>=start:q.update(id='during' if q['i']<effect else 'after',lighting=r['darkening'] if q['i']<effect else r['darkened_relative'])
            self.check(P,L,M,pic,cam,clock)
            no_event=self.claims(P,L,clock,pic)
            with self.assertRaisesRegex(ValueError,'must cite its exact'):N.source_lighting_claims(L,[r],no_event['claims'])
            proof=self.claims(P,L,clock,pic,exact_event=True);N.source_lighting_claims(L,[r],proof['claims'])
            # Exact source art requests use current state and finite geometry,
            # not a cached same-view pre-event plate. No art is created.
            from world import environment_art_jobs as EJ
            work=EJ.recipe(M,cam,pic,L,proof,{},stage=None,tracks=None)
            uses={u['i']:(j,u) for j in work['jobs'] for u in j['uses']}
            a,b,c=uses[start-10],uses[start],uses[effect]
            self.assertEqual([b[0]['scope']['state']['lighting'],c[0]['scope']['state']['lighting']],[r['darkening'],r['darkened_relative']]);self.assertEqual(len({x[0]['scope_sha256'] for x in (a,b,c)}),3)
            self.assertNotEqual(b[1]['source_claims_sha256'],c[1]['source_claims_sha256']);self.assertNotEqual(b[0]['scope']['surfaces'],c[0]['scope']['surfaces']);self.assertFalse(work['production_release'])
            # Material IDs remain exact source bindings, not a changed
            # reflectance or wetness claim from the darkening event.
            self.assertEqual([v['material'] for v in b[0]['scope']['surfaces']],[v['material'] for v in c[0]['scope']['surfaces']]);self.assertEqual(b[0]['scope']['palette'],c[0]['scope']['palette'])
            for i,bad in ((start-1,r['darkening']),(start,r['darkened_relative']),(effect,r['darkening']),(clock.terminal_i,'steady-authored'),(effect,'source-darkened:'+'0'*64)):
                wrong=copy.deepcopy(L);wrong['locations'][0]['states'][i].update(id='wrong-'+str(i),lighting=bad)
                self.assertRaises(ValueError,self.check,P,wrong,M,pic,cam,clock)
            wrong=copy.deepcopy(L);wrong['locations'].append(dict(copy.deepcopy(wrong['locations'][0]),id='other-location'));wrong['shots'].append(dict(id='other-view',location='other-location'))
            with self.assertRaisesRegex(N.Hold,'explicit spatial scope'):N.source_lighting(P,wrong,clock)
            for mutate in (lambda p:p['reader']['events'].pop(),lambda p:next(a for a in p['actions'] if a['event']==r['event'])['prov'].update(quote='foreign'),lambda p:next(f for f in p['world']['facts'] if f['id']=='fact_'+r['event']).update(value='gust')):
                p=copy.deepcopy(P);mutate(p)
                with self.assertRaises(ValueError):N.source_light_transitions(p,clock)
    def test_reserved_markers_without_source_not_authority(self):
        for k in (0,1):
            P,L,*_,clock,start,effect=fixture(k);r=N.source_light_transitions(P,clock)[0]
            q=copy.deepcopy(P);q['reader']['events']=[e for e in q['reader']['events'] if e['verb']!='darken'];q['actions']=[a for a in q['actions'] if a['verb']!='darken'];q['world']['facts']=[f for f in q['world']['facts'] if f.get('value')!='darken']
            # No source lighting assertion is not measured darkness/daylight.
            N.source_lighting(q,L,clock)
            L['locations'][0]['states'][0]['lighting']=r['darkened_relative']
            with self.assertRaisesRegex(ValueError,'phantom source'):N.source_lighting(q,L,clock)
if __name__=='__main__':unittest.main(verbosity=2)
