"""Exact source acoustic-language preservation: native numerical fixtures only."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from f6_motion import fixture,numeric_skeleton,S
from finish import sound_editorial as E, reviewed_sound as RS
from world import wind_adapter as WA

# Resolved native controls. The distinct explicit loud-click noun below
# remains a source-only ambiguity, not a fabricated native prop/action.
NATIVE_ACOUSTIC_TEXTS=('A guard walks quietly along a stone corridor.','A clerk waits by a wooden counter. The clerk looks at a clock quietly.')
UNRESOLVED_ACOUSTIC_TEXT='A clerk waits by a wooden counter. The clerk looks at a clock with a loud click.'

class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();root=Path(cls.tmp.name);cls.docs=[]
        for k,text in enumerate(NATIVE_ACOUSTIC_TEXTS):
            p,l,st=fixture(k,text);name=('tall','small')[k];path=numeric_skeleton(root,name);m,why=S.solve(st,{name:path});assert m is not None,why
            sk={p['characters'][0]['id']:json.loads(Path(path).read_bytes())};intent=dict(format='audio-intent-1',narration='wordless',effects=True,reason='original diagnostic')
            shots=E.SH.derive(p,st,m,intent);raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,m['samples_n']-1],speed=0.,direction=[1,0,0])]))
            src=dict(id='wind-source',version='1',commit='a'*40,sha256=E.W.sha(raw));contract=dict(format=WA.CONTRACT,source=src,motion_sha256=WA.digest(m),units='m/s',basis='rh-yup-m',hz=m['hz'],samples_n=m['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
            wind=dict(raw=raw,pin=dict(source=src,contract_sha256=WA.digest(contract)),contract=contract);sha=E.W.sha(E.W.canon(m));sp=E.SP.build(m,shots,wind,sk,sha)
            cls.docs.append(dict(source=p['source'],plan=p,reading=None,stage=st,motion=m,shots=shots,intent=intent,sound=sp,motion_sha=sha,wind=wind,skeletons=sk))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_real_native_source_units(self):
        for k,F in enumerate(self.docs):
            D=E.build_ledger(**F);rows=[r for r in D['environment'] if r['field']=='source_acoustic_language'];self.assertEqual(len(rows),1)
            q=rows[0];self.assertEqual([r['quote'].lower() for r in q['source_spans']],['quietly'])
            unit=next(u for u in F['source']['units'] if u['id']==q['source_unit'])
            for hit in q['source_spans']:self.assertEqual(unit['text'][slice(*hit['span'])],hit['quote'])
            self.assertEqual(q['source_text_sha256'],E.W.sha(unit['text'].encode()))
            self.assertTrue(q['related_source_actions']);self.assertTrue(all(x['intersecting_native_shots'] for x in q['related_source_actions']));self.assertEqual(len(D['cues']),len(F['sound']['cues']))
            self.assertEqual(q['status'],'HOLD');self.assertIsNone(q['acoustic_onset_sample']);self.assertFalse(q['quiet_verified']);self.assertEqual(q['scheduled_cues'],[])
            if k==0:self.assertTrue(any(c['kind']=='footstep' for c in D['cues']))
            else:self.assertTrue(any(x['verb']=='look' and x['family']=='no_intrinsic_sound' for x in D['source_events']))
            print('actual original source',k,'clock',D['scope'],'source spans',q['source_spans'],'native cue count',len(D['cues']))
    def test_unresolved_literal_click_never_solves_or_schedules(self):
        p,_,st=fixture(1,UNRESOLVED_ACOUSTIC_TEXT)
        self.assertTrue(any('a loud click' in x['words'] for x in p['unresolved']))
        self.assertTrue(any(x['field']=='plan.unresolved.000_002' for x in st['unresolved']))
        path=numeric_skeleton(Path(self.tmp.name),'small');m,why=S.solve(st,{'small':path})
        self.assertIsNone(m);self.assertTrue(why)
        units={u['id']:u for u in p['source']['units']}
        r=E.acoustic_source_obligations(units,[])
        self.assertEqual(len(r),1);q=r[0]
        self.assertEqual([x['quote'] for x in q['source_spans']],['loud','click'])
        self.assertEqual(q['status'],'HOLD');self.assertEqual(q['scheduled_cues'],[]);self.assertIsNone(q['acoustic_onset_sample'])
        self.assertIsNone(q['audible_source']);self.assertFalse(q['quiet_verified'])
    def test_no_waiver_or_fabricated_timing(self):
        for F in self.docs:
            D=E.build_ledger(**F);rows=[dict(cue=c['id'],asset=None,status='HOLD',reasons=['no source asset']) for c in D['cues']]
            T=RS.obligations(D,{},rows);tasks=[t for t in T if t['id'].startswith('environment:source-acoustics:')]
            self.assertEqual(len(tasks),1);self.assertEqual(tasks[0]['allowed'],[])
            for x in D['source_events']:
                if x.get('source_acoustic_holds'):self.assertEqual(next(t['allowed'] for t in T if t['id']=='source:'+x['id']),[])
            bad=copy.deepcopy(F);bad['source']['units'][0]['text']+=' noisy'
            with self.assertRaises(ValueError):E.build_ledger(**bad)
        # Unit-only evidence (no typed event) remains an explicit unbound
        # hold; independent raw meaning review must precede any cue timing.
        q=E.acoustic_source_obligations({'u':{'text':'The bell rang, then fell silent.'}},[])[0]
        self.assertEqual([x['quote'] for x in q['source_spans']],['rang','silent']);self.assertEqual(q['related_source_actions'],[]);self.assertIsNone(q['acoustic_end_sample'])
        self.assertEqual(E.acoustic_source_obligations({'u':{'text':'A clerk looks at a clock.'}},[]),[])
if __name__=='__main__':unittest.main()
