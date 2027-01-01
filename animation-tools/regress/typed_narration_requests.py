"""Typed prepare and declaration replay only, with no recording on disk.

Disposable story/reader JSON, literal timing numbers and a nonexistent audio
reference exercise setup. No signing, manifest, private worker or media read.
"""
from fractions import Fraction
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import reader_stage_requests as R
from studio import typed_narration_requests as T, typed_scene_discovery as D
from narration import align as AL

F, W, RUN = R.F, T.W, T.RUN


def metadata(spec):
    pair = spec['reader_pair']
    raw = Path(spec['source']['ref']['path']).read_text(encoding='utf-8')
    reading = F.RD.compare(raw,[Path(pair[k]['path']).read_bytes() for k in ('first','second')],
                           F.load(pair['register']),review=F.load(spec['reading_review']))['reading']
    src = F.story.text_source(raw,'typed story')
    a = T.SA.compile(src,reading)
    join = T.J.JOIN.compile(src,reading,a,T.SJ.compile(src,reading,a))
    clock = join['clock']
    shots,beats,words = [],[],[]
    for i,s in enumerate(join['narration']['shots']):
        lo,hi = s['native_range']
        span = AL.span(Fraction(lo,240),Fraction(hi,240))
        beat = 'beat'+str(i)
        requests = {}
        for rate in (24,48,60):
            step = 240//rate
            requests[str(rate)] = dict(frame_range=[lo//step,hi//step],frames=(hi-lo)//step,
                                       drawing_cadence=None,authority='timing-request-only')
        shots.append(dict(id=s['id'],beat_id=beat,source_ids=s['source_ids'],word_range=[i,i+1],
                          time=span,native_range=[lo,hi],duration=AL.rat(Fraction(hi-lo,240)),
                          exposure_requests=requests))
        beats.append(dict(id=beat,source_ids=s['source_ids'],shot_ids=[s['id']],
                          word_range=[i,i+1],native_range=[lo,hi]))
        words.append(dict(i=i,chars=[5*i,5*i+4],text='Wait',shot_id=s['id'],beat_id=beat,
                          time=span,native_exact=AL.span(lo,hi)))
    text = ' '.join(w['text'] for w in words)
    pins = {key:W.sha(key.encode()) for key in ('audio','scope','words','plan')}
    pins['text'] = W.sha(text.encode())
    timing = dict(format='narration-aligned-timing-1',version=1,rule_version=AL.VERSION,
                  authority='timing-only-no-semantic-or-audio-reading-proof',input_sha256=pins,
                  duration=AL.rat(Fraction(clock['plan_frames'],24)),hz=[240,1],
                  samples_n=clock['native_samples'],common_cut_step_native=20,export_frames=clock['exports'],
                  beats=beats,shots=shots,words=words,silence_obligations=[],verdict='PASS',blocking=False,
                  findings=[],timing_witness=dict(status='NEEDS REVIEW',provided_alignment_sha256=pins['words'],
                      independent_verified_transcription_required=True,independent_word_time_witness_required=True),
                  production_blocking=True)
    return dict(format=T.G.R.SOURCE+'-1',text=text,alignment=timing)


def fixture(home,scenes,*,mode='spoken',pending=False):
    spec,_ = F.fixture(home,scenes)
    fs,protocol = R.fixture(home,given=spec,pending=pending)
    for key in ('reader_roster','reader_pair','reader_attestations','reading_review'):
        spec[key] = fs[key]
    spec['reader_protocol'] = protocol
    factory = spec['factory']
    profile = F.load(factory['typed_scene_design_profile'])
    profile['production'] = dict(audio_mode=mode,sound_mode='procedural',character_mode='native-generated',
                                 render_mode='ordinary-prop',environment_mode='native-generated')
    factory['typed_scene_design_profile'] = F.ref(home,'profile.json',profile)
    d = metadata(spec)
    factory['narration'] = dict(metadata=F.ref(home,'alignment.json',d),
        audio=dict(path=str(home/'unavailable.wav'),sha256=d['alignment']['input_sha256']['audio']))
    return spec


class Tests(unittest.TestCase):
    def test_prepare_original_private_declarations_only(self):
        for scenes in (F.A,F.B):
            with self.subTest(scenes=len(scenes)):
                home = F.Tests.home(self)
                spec = fixture(home,scenes)
                with patch.object(RUN,'run',side_effect=AssertionError('unexpected execution')), \
                     patch.object(T.G.SM,'read',side_effect=AssertionError('unexpected recording read')):
                    report,args = F.Tests.prepare(self,home,spec)
                    with self.assertRaisesRegex(F.APP.Held,'signed private media scope'):
                        F.APP.prepared(*args)
                self.assertFalse((home/'unavailable.wav').exists())
                ref = report['project']
                project,*_ = RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
                graph = T.PC.project_structure(project,RUN.PL.POLICY,ROOT,home)
                by,out,_,_,selected,guards = graph
                self.assertEqual(T.L.KIND,D.timing_id(graph,'spoken'))
                holds = {x['stage'] for x in report['factory_holds']}
                self.assertTrue({T.G.REVIEW,'SNL-02'}<=holds)
                factory = F.load(report['outputs']['factory-report.json'])
                self.assertNotIn('narration',factory['unapplied_inputs'])
                for role,key,kind in ((T.META,'metadata',T.G.R.SOURCE),(T.AUDIO,'audio',T.G.AUDIO)):
                    n = spec['factory']['narration'][key]
                    root, = out['src-'+role]
                    self.assertEqual((root['path'],root['hash'],root['kind']),(n['path'],n['sha256'],kind))
                    self.assertEqual(factory['inputs'][role],dict(n,id=root['id'],stage='src-'+role))
                for mod,expected in ((T.PN,[T.J.KIND,'src-'+T.META,T.TAI.ROOTS[0]]),
                                     (T.G,[T.PN.KIND,'src-'+T.AUDIO]),
                                     (T.L,[T.G.KIND,T.L.JR.KIND])):
                    sid = mod.KIND
                    self.assertEqual([p for p,_ in selected[sid].values()],expected)
                    self.assertFalse(guards[sid])
                    self.assertIs(by[sid]['diagnostic'],True)
                    self.assertEqual(RUN.coordinator_mode(by[sid]),mod.MODE)
                    self.assertEqual(RUN.media_stage(by[sid]),mod is not T.PN)
                with self.assertRaises(D.MA.Refused):
                    D.MA.narrator_graph_before_read(project,W.canon(project),None,None,
                                                    RUN.coordinator_mode,RUN.MEDIA_MODES)

    def test_wrong_or_missing_sources(self):
        for case in ('missing','swapped','extra','retime','wordless','pending','wrong-audio',
                     'changed-metadata','foreign-cut','false-witness','outside'):
            with self.subTest(case=case):
                home = F.Tests.home(self)
                spec = fixture(home,F.A,pending=case=='pending',mode='wordless' if case=='wordless' else 'spoken')
                n = spec['factory']['narration']
                if case=='missing':
                    n.pop('audio')
                if case=='swapped':
                    n['metadata'],n['audio'] = n['audio'],n['metadata']
                if case=='extra':
                    n['approved'] = True
                if case=='retime':
                    spec['factory']['retime_narration'] = True
                if case=='wrong-audio':
                    n['audio']['sha256'] = 'a'*64
                if case=='changed-metadata':
                    n['metadata']['sha256'] = 'b'*64
                if case=='outside':
                    n['audio']['path'] = str(home/'..'/'unavailable.wav')
                if case in ('foreign-cut','false-witness'):
                    d = F.load(n['metadata'])
                    if case=='foreign-cut':
                        d['alignment']['shots'][0]['source_ids'] = ['foreign']
                    else:
                        d['alignment']['timing_witness']['status'] = 'PASS'
                    n['metadata'] = F.ref(home,'alignment.json',d)
                F.Tests.prepare(self,home,spec,expected=2)

    def test_missing_spoken_input_remains_held(self):
        home = F.Tests.home(self)
        spec = fixture(home,F.B)
        del spec['factory']['narration']
        report,args = F.Tests.prepare(self,home,spec)
        _,project,_ = F.APP.prepared(*args)
        self.assertIn('scene-narration',{x['stage'] for x in report['factory_holds']})
        graph = T.PC.project_structure(project,RUN.PL.POLICY,ROOT,home)
        with self.assertRaises(ValueError):
            D.timing_id(graph,'spoken')


if __name__=='__main__':
    unittest.main(verbosity=2)
