"""Actual source parser/plan and deterministic finite wind numeric controls.
No keys, media, sound, physical instrument, provider or actual author approval."""
import sys,copy,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from plan import story,planner,schema as X
from world import approved_wind as A,wind_worker as WW,wind_adapter as W,motion3_air as AIR,source_proof as SP
from finish import production_cels as PC
from motion import worker as MW
from regress.f6_air import fixture as air_fixture
from regress.f6_wind_adapter import COMMIT

def fixture(k,fault=None):
    # Two independently authored source contexts and two native rates.
    text,who,loc,hz=('A guard waits in a yard. The wind blows. The wind stops.','guard','yard',120) if k==0 else ('A clerk waits in a room. The wind settles.','clerk','room',240)
    src=story.text_source(text);reading=story.OfflineReader().read(src);P=planner.make(src,reading=reading,seconds=8)
    scale=hz//24;M,S=air_fixture(hz,8,wind=False,moving=False)
    for q in M['samples']:q['actors'][who]=q['actors'].pop('hero')
    M['objects'][0]['id']=loc;M['surfaces'][0].update(id=loc+'-floor',object=loc)
    for e in S['entities']:
        if 'anchor' in e:e['anchor']['actor']=who
        if 'settle_surface' in e:e['settle_surface']=loc+'-floor'
    by={a['event']:a for a in P['actions'] if a['role']=='told'};sources=[e for e in P['reader']['events'] if e['verb'] in ('gust','calm')]
    source_pin=dict(id='story-'+loc,kind='story-source',version=1,sha256=MW.sha(MW.canon(src)),fp=MW.sha(('story-'+loc).encode()))
    v=[1.,0.,0.] if k==0 else [0.,0.,3.];V=[list(v) for _ in M['samples']];events=[];gusts=[];source_by={}
    if fault!='omitted':
        for n,e in enumerate(sources):
            a=by[e['id']];w=P['timing']['actions'][a['id']];start=w['effect']*scale;end=start+4;eid='native-'+e['id'];typ='gust' if e['verb']=='gust' else 'settle';source_by[eid]=a['prov'];is_last=n==len(sources)-1
            if fault=='early' and is_last:start-=1;end-=1
            old=V[start];new=[4.,0.,0.] if e['verb']=='gust' else [0.,0.,0.] if k==0 else [0.,0.,1.]
            if fault=='direction-only' and is_last:new=[0.,old[0],old[2]] if k==0 else [0.,old[2],0.]
            if fault=='nonzero-stop' and k==0 and is_last:new=[.8,0.,0.]
            events.append(dict(id=eid,kind=typ,i=[start,end],source=e['quote'],reason='original authored model, not measured wind'))
            gusts.append(dict(at_i=start+1,event_id=eid,source='authored field step, not observed motion'))
            for i in range(start+1,len(V)):V[i]=list(new)
            if fault=='foreign-overlap' and is_last:
                # Source event owns direction change only; foreign event
                # within its envelope owns the actual speed reduction.
                v=[0.,old[0],old[2]] if k==0 else [0.,old[2],0.]
                for i in range(start+1,len(V)):V[i]=list(v if i<start+2 else new)
                events.append(dict(id='foreign',kind='wind',i=[start+1,end],source='author-only transition',reason='not the source event'))
                gusts.append(dict(at_i=start+2,event_id='foreign',source='other event owns speed change'))
            if fault=='rebound' and is_last:
                t=end+5;events.append(dict(id='later-unbound',kind='wind',i=[t-1,t+1],source='author-only later field',reason='not a new source wind event'));gusts.append(dict(at_i=t,event_id='later-unbound',source='later invented rebound'))
                for i in range(t,len(V)):V[i]=list(old)
    S['field']=dict(source='explicit authored numerical fixture',samples=[dict(i=i,velocity_mps=v) for i,v in enumerate(V)])
    author=dict(format=WW.AUTHOR,source='fixture explicit no actual measured weather',commit=COMMIT,motion_sha256=W.digest(M),field_sha256=W.digest(S['field']),events=events,gusts=gusts,ramps=[])
    def rec(i,k,d):return dict(id=i,kind=k,version=1,fp=MW.sha(i.encode()),sha256=MW.sha(MW.canon(d)),draft=False)
    raw=rec('author','data',author);assumption=rec('engineering','data',{'fixture':'numeric author assumption'})
    slots,_=SP.slots(author,M['samples_n']-1,{});claims={path:dict(w,relation='engineering-assumption',evidence={'artifact':PC.pin(assumption),'unit':'fixture','claim':'inert'}) for path,w in slots.items()}
    for i,e in enumerate(events):
        if e['id'] not in source_by:continue
        p=source_by[e['id']];claims[f'/events/{i}/source'].update(relation='source-quote',evidence=dict(artifact=source_pin,unit=p['unit'],span=p['span'],quote=p['quote']))
    records={'author':(None,raw),'engineering':(None,assumption),source_pin['id']:(None,dict(source_pin,draft=False))};proof=dict(raw=raw,expected=slots,claims=claims,missing=[])
    return P,reading,M,S,author,proof,source_pin,PC.pin(raw),records

class Tests(unittest.TestCase):
    def prior(self,k,fault=None):
        P,reading,M,S,a,proof,story_pin,raw,records=fixture(k,fault)
        # Actual existing exact numeric source/transition field validator,
        # deliberately inert claim standing, never a genuine signed approval.
        field=A.authorized_source_fields(M,S,a,proof,raw,records)
        self.assertEqual(field,WW.raw_wind(M,S,a));return P,reading,M,S,a,proof,story_pin,field
    def check(self,q):
        P,r,M,S,a,proof,story_pin,field=q
        return A.source_transition_scope(M,S,a,proof,P,story_pin,reading=r,raw=field)
    def test_two_source_fields_and_prior_false_acceptance(self):
        for k in (0,1):
            with self.subTest(k=k):
                q=self.prior(k);d=self.check(q);self.assertFalse(d['physical_verified']);self.assertFalse(d['acoustic_silence_verified']);self.assertFalse(d['production_release'])
                rows=d['events'];self.assertEqual(len(rows),2 if k==0 else 1);self.assertEqual(rows[-1]['terminal_speed_mps'],0. if k==0 else 1.);self.assertEqual(rows[-1]['explicit_stop'],k==0);self.assertEqual(rows[-1]['settled_through_i'],q[2]['samples_n']-1)
                # Existing actual AIR numeric replay for exact source model,
                # source event link adds no simulated material/force authority.
                t=AIR.simulate(q[2],q[3]);self.assertTrue(all(r['verdict']=='PASS' for r in AIR.check(q[2],q[3],t)))
                for fault in ('omitted','direction-only','early','foreign-overlap','rebound',*(('nonzero-stop',) if k==0 else ())):
                    old=self.prior(k,fault) # old exact field replay accepted
                    with self.assertRaises(ValueError,msg=fault):self.check(old)
                old=list(self.prior(k));e=old[4]['events'][-1];path=f'/events/{len(old[4]["events"])-1}/source';cl=old[5]['claims'][path]
                # Source-quote candidate exact string but an unrelated earlier
                # approved engineering attribution is not stable source ID.
                cl['evidence'].update(unit=old[0]['source']['units'][0]['id'])
                with self.assertRaises(PC.Hold):self.check(old)
    def test_source_identity_and_no_phantom_event(self):
        for k in (0,1):
            q=list(self.prior(k));self.assertTrue(self.check(q)['events'])
            p=copy.deepcopy(q[0]);p['places'].append(dict(id='other-location'));X.seal(p);q[0]=p
            with self.assertRaisesRegex(PC.Hold,'spatial scope'):self.check(q)
            q=list(self.prior(k));q[6]=dict(q[6],version=2)
            with self.assertRaises(PC.Hold):self.check(q)
        # No explicit source wind event does not authorize a quoted gust or
        # silence; context engineering field with no source transition is
        # separate, allowed only via actual source proof upstream.
        p,r,M,S,a,proof,sp,field=self.prior(0);src=story.text_source('A guard waits in a yard.');q=planner.make(src,seconds=8);rd=story.OfflineReader().read(src)
        with self.assertRaisesRegex(ValueError,'phantom quoted'):A.source_transition_scope(M,S,a,proof,q,sp,reading=rd,raw=field)
if __name__=='__main__':unittest.main(verbosity=2)
