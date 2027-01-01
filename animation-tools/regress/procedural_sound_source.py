"""Real original native/source snapshots, no media, no signing keys."""
import sys,json,tempfile,copy,unittest
from unittest.mock import patch
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from f6_motion import fixture,numeric_skeleton,S,STORIES
from finish import procedural_sound_source as PS,sound_editorial as E,sound_coordinator as C
from manifest import Manifest
from plan import story
from world import wind_adapter as WA

class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();root=Path(cls.tmp.name).resolve();cls.docs={}
        bad=('A guard walks quietly along a stone corridor.','A clerk waits by a wooden counter. The clerk looks at a clock with a loud click.')
        for k in (0,1):
            for issue,text in ((False,STORIES[k]),(True,bad[k])):
                out=root/f'{k}-{issue}';out.mkdir();p,l,st=fixture(k,text);name=('tall','small')[k];path=numeric_skeleton(out,name);m,why=S.solve(st,{name:path});assert m is not None,why
                intent=dict(format='audio-intent-1',narration='wordless',effects=True,reason='original diagnostic')
                shots=E.SH.derive(p,st,m,intent);raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,m['samples_n']-1],speed=0.,direction=[1,0,0])]))
                M=Manifest(out/'manifest.json',project='source-metadata-control')
                def put(i,k,d,parents=(),raw=None):
                    f=out/(i+'.json');f.write_bytes(raw if raw is not None else E.W.canon(d));return M.register(i,k,f.name,parents=parents)
                put('source','story-source',p['source']);put('reading','story-reading',story.OfflineReader().read(p['source']),['source']);put('plan','plan-2',p,['source','reading']);put('stage','stage',st,['plan']);put('skeleton','skeleton',None,raw=Path(path).read_bytes());ms=put('motion','motion',m,['stage','skeleton'])['sha256'];put('intent','audio-intent',intent);put('shots','shot-plan',shots,['plan','stage','motion','intent'])
                w=put('wind-source','wind-source',None,['motion'],raw=raw);src=dict(id='wind-source',version=str(w['version']),commit='a'*40,sha256=w['sha256']);contract=dict(format=WA.CONTRACT,source=src,motion_sha256=WA.digest(m),units='m/s',basis='rh-yup-m',hz=m['hz'],samples_n=m['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
                pin=dict(source=src,contract_sha256=WA.digest(contract));wind=dict(raw=raw,pin=pin,contract=contract);put('wind-contract','wind-contract',contract,['motion','wind-source']);put('wind-pin','wind-pin',dict(format='wind-adapter-pin-1',pin=pin),['wind-source','wind-contract']);put('wind-field','wind-field',E.SP.wind_field(m,wind),['wind-source','wind-contract','wind-pin','motion'])
                sk={p['characters'][0]['id']:json.loads(Path(path).read_bytes())};sp=E.SP.build(m,shots,wind,sk,ms);put('sound','sound-plan',sp,['motion','shots','wind-source','wind-contract','wind-pin','wind-field','skeleton'])
                rec={i:(M.file(i).resolve(),a) for i,a in M.d['artifacts'].items()};snap=C.snap(rec,list(rec));cls.docs[k,issue]=(M,rec,snap)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual_two_source_controls(self):
        for k in (0,1):
            _,rec,snap=self.docs[k,False];proof=PS.preflight(snap);self.assertEqual(proof['scope'],[0,720]);self.assertEqual(proof['samples_per_channel'],144000)
            self.assertEqual(len(proof['cue_source_events']),5 if k==0 else 0)
            self.assertTrue(all(len(v)==1 for v in proof['cue_source_events'].values()));self.assertFalse(proof['production_eligible'])
            # Test actual coordinator role boundary and actual source worker
            # metadata path, mocking ONLY downstream sample compute.
            _,_,_=C.roles(rec,list(rec),{'inputs':list(rec)},'sound-stems')
            with patch.object(C.SW,'compute',return_value=({},{})) as synth:
                _,report,_,_=C.SW.from_inputs(snap,production=True);self.assertEqual(report['source_cause_preflight'],proof);synth.assert_called_once()
            self.assertEqual(PS.verify_worker_report(snap,report),proof)
            for mode in ('missing','wrong proof','stale source'):
                q=copy.deepcopy(report)
                if mode=='missing':q.pop('source_cause_preflight')
                elif mode=='wrong proof':q['source_cause_preflight']['source_ledger_sha256']='0'*64
                else:q['input_sha256']['source']='0'*64
                with self.assertRaises(ValueError):PS.verify_worker_report(snap,q)
            print('original',k,'procedure candidate cues',len(proof['cue_source_events']),'source ledger',proof['source_ledger_sha256'])
    def test_explicit_unknown_and_missing_foreign_refused_before_compute(self):
        for k in (0,1):
            _,rec,snap=self.docs[k,True]
            with patch.object(C.SW,'compute',side_effect=AssertionError('no synthesis')) as synth,patch.object(C.SW,'wav_read',side_effect=AssertionError('no audio decode')):
                with self.assertRaisesRegex(ValueError,'unresolved source acoustic/environment'):
                    C.SW.from_inputs(snap,production=True)
                with self.assertRaisesRegex(ValueError,'unresolved source acoustic/environment'):
                    C.roles(rec,list(rec),{'inputs':list(rec)},'sound-stems')
                synth.assert_not_called()
            _,_,good=self.docs[k,False]
            for role in ('source','reading','stage','plan'):
                z=dict(good);z.pop(role)
                with self.assertRaises(ValueError):PS.preflight(z)
            z=copy.deepcopy(good);z['source']['version']+=1
            with self.assertRaises(ValueError):PS.preflight(z)
            z=dict(good);z['source']=self.docs[1-k,False][2]['source']
            with self.assertRaises(ValueError):PS.preflight(z)
if __name__=='__main__':unittest.main()
