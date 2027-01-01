"""Actual registered original initial weather facts, no audio/media/keys."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from f6_motion import fixture,numeric_skeleton,S
from motion import stage as ST
from finish import sound_editorial as E,procedural_sound_source as PS,sound_coordinator as CO,reviewed_sound as RS
from studio.manifest import Manifest
from plan import story
from world import wind_adapter as WA

def actual(h,text,name):
    p,l,_=fixture(0,text);who=p['characters'][0]['id'];l['people'][who]['skeleton']=name
    st=ST.from_plan(p,l);assert not p['unresolved'] and not st['unresolved']
    path=numeric_skeleton(h,name);m,why=S.solve(st,{name:path});assert m is not None,why
    A=dict(format='audio-intent-1',narration='wordless',effects=True,reason='numeric original control')
    sh=E.SH.derive(p,st,m,A);raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,m['samples_n']-1],speed=0.,direction=[1,0,0])]))
    rec=Manifest(h/'manifest.json',project='original weather source control')
    def put(i,k,d,parents=(),raw=None):
        f=h/(i+'.json');f.write_bytes(raw if raw is not None else E.W.canon(d));return rec.register(i,k,f.name,parents=parents)
    put('source','story-source',p['source']);put('reading','story-reading',story.OfflineReader().read(p['source']),['source']);put('plan','plan-2',p,['source','reading'])
    put('stage','stage',st,['plan']);put('skeleton','skeleton',None,raw=Path(path).read_bytes());ms=put('motion','motion',m,['stage','skeleton'])['sha256']
    put('intent','audio-intent',A);put('shots','shot-plan',sh,['plan','stage','motion','intent'])
    w=put('wind-source','wind-source',None,['motion'],raw=raw);src=dict(id='wind-source',version=str(w['version']),commit='a'*40,sha256=w['sha256'])
    contract=dict(format=WA.CONTRACT,source=src,motion_sha256=WA.digest(m),units='m/s',basis='rh-yup-m',hz=m['hz'],samples_n=m['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
    pin=dict(source=src,contract_sha256=WA.digest(contract));wind=dict(raw=raw,pin=pin,contract=contract)
    put('wind-contract','wind-contract',contract,['motion','wind-source']);put('wind-pin','wind-pin',dict(format='wind-adapter-pin-1',pin=pin),['wind-source','wind-contract']);put('wind-field','wind-field',E.SP.wind_field(m,wind),['wind-source','wind-contract','wind-pin','motion'])
    sk={who:json.loads(Path(path).read_bytes())};sp=E.SP.build(m,sh,wind,sk,ms);put('sound','sound-plan',sp,['motion','shots','wind-source','wind-contract','wind-pin','wind-field','skeleton'])
    r={i:(rec.file(i).resolve(),a) for i,a in rec.d['artifacts'].items()};return p,CO.snap(r,list(r)),rec

class Tests(unittest.TestCase):
    def test_two_weather_fact_controls(self):
        with tempfile.TemporaryDirectory() as d:
            for j,(text,name,value) in enumerate([('A guard waits in a yard in the rain.','tall','rain'),('A clerk waits in a hall in a storm.','small','storm')]):
                h=Path(d)/str(j);h.mkdir();p,snap,manifest=actual(h,text,name)
                D=E.selected(snap);self.assertFalse(D['cues'])
                obs=[q for q in E.SSE.compile_obligations(p['source'],p,None)['obligations'] if q['field']=='weather_fact']
                self.assertEqual(len(obs),1);self.assertEqual(obs[0]['value'],value)
                weather=[x for x in D['environment'] if x['field']=='weather_fact']
                self.assertEqual(len(weather),1)
                q=weather[0];self.assertEqual(q['id'],obs[0]['id']);self.assertEqual(q['source'],obs[0]['source'])
                self.assertIsNone(q['event']);self.assertEqual(q['status'],'HOLD')
                self.assertEqual(q['source_phase'],'initial');self.assertIsNone(q['acoustic_onset_sample']);self.assertFalse(q['quiet_verified'])
                self.assertEqual(q['scheduled_cues'],[])
                from finish import source_acoustic_coverage as AC
                ed,docs,source,units,events,actions,obligations=AC.native_docs(snap)
                C=AC.coverage(ed,docs,source,units,events,actions,obligations)
                context=next(x for x in C['context_obligations'] if x['id']==q['id'])
                self.assertTrue(context['requires_sound_context_review']);self.assertEqual(context['existing_environment_task'],'environment:'+q['id'])
                self.assertIsNone(context['acoustic_onset_sample']);self.assertFalse(context['quiet_verified'])
                self.assertEqual(next(t for t in RS.obligations(D,{},[]) if t['id']=='environment:'+q['id'])['allowed'],[])
                with self.assertRaisesRegex(ValueError,'unresolved source acoustic/environment obligation'):PS.preflight(snap)
                self.assertFalse(D['production_eligible'])
                from gateset import Ctx
                file=h/'editorial.json'
                def check(v):
                    file.write_bytes(E.W.canon(v));manifest.register('editorial',E.KIND,file.name,parents=list(snap),draft=True)
                    return E.gate(Ctx(R,{},file,m=manifest,id='editorial'))
                self.assertEqual([f['verdict'] for f in check(D)],['PASS','NEEDS REVIEW'])
                forged=copy.deepcopy(D);forged['environment']=[x for x in forged['environment'] if x['id']!=q['id']]
                self.assertEqual(check(forged)[0]['verdict'],'FAIL')
                # Paired plain source: same actor/rig/location and calm numeric
                # wind field, without the source weather fact.
                h=Path(d)/('plain'+str(j));h.mkdir();plain=text.split(' in the rain')[0]+'.' if j==0 else text.split(' in a storm')[0]+'.'
                _,good,_=actual(h,plain,name);P=PS.preflight(good);self.assertFalse(P['production_eligible']);self.assertEqual(P['cue_source_events'],{})

if __name__=='__main__':unittest.main(verbosity=2)
