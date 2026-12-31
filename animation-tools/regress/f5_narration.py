"""Offline synthetic A4 narration timing fixtures. No actual speech generated.
Run PYTHONDONTWRITEBYTECODE=1 python3 regress/f5_narration.py.
"""
import copy
import hashlib
import io
import json
import os
import subprocess
import struct
import sys
import tempfile
import unittest
import wave
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'narration'))
import align as A


def raw(d):return json.dumps(d,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def wav(duration=Fraction(2),rate=24000):
    n=int(duration*rate);out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(bytes(2*n))
    return out.getvalue()
def r(x):
    q=Fraction(x);return [q.numerator,q.denominator]
def time(a,b):return [r(a),r(b)]


def fixture():
    text=b'A boy runs home.'
    audio=wav()
    times=[(Fraction(11,100),Fraction(3,10)),(Fraction(2,5),Fraction(3,5)),(Fraction(11,10),Fraction(13,10)),(Fraction(7,5),Fraction(8,5))]
    spans=[(0,1,'A'),(2,5,'boy'),(6,10,'runs'),(11,15,'home')]
    words=dict(format='narration-words-1',version=1,text_sha256=sha(text),audio_sha256=sha(audio),audio_duration=2,
               words=[dict(i=i,chars=[a,b],text=w,time=time(t,u)) for i,((a,b,w),(t,u)) in enumerate(zip(spans,times))])
    scope=dict(format='narration-source-scope-1',version=1,source_ids=['source/one','source/two'])
    plan=dict(format='narration-semantic-plan-1',version=1,text_sha256=sha(text),audio_sha256=sha(audio),words_sha256=sha(raw(words)),scope_sha256=sha(raw(scope)),
              beats=[dict(id='beat-1',source_ids=['source/one'],word_range=[0,2],shots=[dict(id='shot-1',source_ids=['source/one'],word_range=[0,2],fixed_silence=None)]),
                     dict(id='beat-2',source_ids=['source/two'],word_range=[2,4],shots=[dict(id='shot-2',source_ids=['source/two'],word_range=[2,4],fixed_silence=None)])],
              silences=[dict(id=f'gap:{i}',time=time(a,b),kind='hold' if i%2 else 'connective-action',intent='Maintain authored visual continuity',source_ids=['source/one' if i<3 else 'source/two'])
                        for i,(a,b) in enumerate(zip([Fraction(0)]+[u for _,u in times],[t for t,_ in times]+[Fraction(2)])) if a<b])
    return text,audio,words,scope,plan


def pack(text,audio,words,scope,plan,rebind=True):
    words,scope,plan=copy.deepcopy(words),copy.deepcopy(scope),copy.deepcopy(plan)
    if rebind:
        words['text_sha256']=sha(text);words['audio_sha256']=sha(audio)
        plan.update(text_sha256=sha(text),audio_sha256=sha(audio),words_sha256=sha(raw(words)),scope_sha256=sha(raw(scope)))
    data=dict(text=text,audio=audio,words=raw(words),scope=raw(scope),plan=raw(plan))
    return tuple(data.values()),{k:sha(v) for k,v in data.items()}


class Tests(unittest.TestCase):
    def setUp(self):self.parts=fixture()
    def run_align(self,*parts,rebind=True,hz=240):
        args,pins=pack(*(parts or self.parts),rebind=rebind)
        return A.align(*args,pins,hz)
    def test_01_exact_native_and_all_rate_exports(self):
        out=self.run_align()
        self.assertEqual(out['verdict'],'PASS')
        self.assertFalse(out['blocking'])
        self.assertTrue(out['production_blocking'])
        self.assertEqual(out['timing_witness']['status'],'NEEDS REVIEW')
        self.assertTrue(out['timing_witness']['independent_verified_transcription_required'])
        self.assertEqual(out['samples_n'],481)
        self.assertEqual(out['common_cut_step_native'],20)
        self.assertEqual(out['export_frames'],{'24':48,'48':96,'60':120})
        self.assertEqual([s['native_range'] for s in out['shots']],[[0,200],[200,480]])
        for fps in (24,48,60):
            ranges=[s['exposure_requests'][str(fps)]['frame_range'] for s in out['shots']]
            self.assertEqual(ranges,[[0,200*fps//240],[200*fps//240,2*fps]])
        self.assertEqual([w['text'] for w in out['words']],['A','boy','runs','home'])
        self.assertEqual(out['words'][0]['native_exact'][0],[132,5])
        self.assertEqual(out['authority'],'timing-only-no-semantic-or-audio-reading-proof')
    def test_02_replay_and_word_silence_partition(self):
        out=self.run_align()
        self.assertEqual(A.canonical(out),A.canonical(self.run_align()))
        intervals=sorted([tuple(Fraction(*x) for x in row['time']) for row in out['words']+out['silence_obligations']])
        self.assertEqual(intervals[0][0],0)
        self.assertEqual(intervals[-1][1],2)
        self.assertTrue(all(a[1]==b[0] for a,b in zip(intervals,intervals[1:])))
        pieces=[s for s in out['silence_obligations'] if s['id']=='gap:2']
        self.assertEqual([s['shot_id'] for s in pieces],['shot-1','shot-2'])
        self.assertTrue(all(s['kind']=='connective-action' for s in pieces))
    def test_03_same_source_consecutive_multiple_shots_allowed(self):
        text,audio,w,s,p=fixture()
        p['beats'][0]['shots']=[dict(id='shot-1a',source_ids=['source/one'],word_range=[0,1],fixed_silence=None),
                                dict(id='shot-1b',source_ids=['source/one'],word_range=[1,2],fixed_silence=None)]
        out=self.run_align(text,audio,w,s,p)
        self.assertEqual([x['shot_id'] for x in out['words']],['shot-1a','shot-1b','shot-2','shot-2'])
        self.assertEqual(out['shots'][0]['native_range'],[0,80])
    def test_04_explicit_silent_shot_is_exact_and_source_bound(self):
        text,audio,w,s,p=fixture()
        p['beats'][0]['shots'].append(dict(id='silence-shot',source_ids=['source/one'],word_range=[2,2],fixed_silence=time(Fraction(2,3),1)))
        out=self.run_align(text,audio,w,s,p)
        self.assertEqual([x['native_range'] for x in out['shots']],[[0,160],[160,240],[240,480]])
        self.assertEqual(out['shots'][1]['word_range'],[2,2])
        self.assertEqual([x['kind'] for x in out['silence_obligations'] if x['shot_id']=='silence-shot'],['connective-action'])
    def test_05_wrong_pins_and_stale_alignment_plan_links(self):
        args,pins=pack(*self.parts)
        for key in pins:
            wrong={**pins,key:'0'*64}
            with self.subTest(key=key),self.assertRaises(A.AlignmentError):A.align(*args,wrong)
        for what in ('words','plan'):
            text,audio,w,s,p=fixture()
            (w if what=='words' else p)['audio_sha256']='0'*64
            with self.assertRaises(A.AlignmentError):self.run_align(text,audio,w,s,p,rebind=False)
    def test_06_word_omission_duplication_reordering_invention(self):
        for fault in ('omit','duplicate','swap','text','offset','id'):
            text,audio,w,s,p=fixture()
            if fault=='omit':w['words'].pop()
            elif fault=='duplicate':w['words'].append(copy.deepcopy(w['words'][0]))
            elif fault=='swap':w['words'][0],w['words'][1]=w['words'][1],w['words'][0]
            elif fault=='text':w['words'][1]['text']='girl'
            elif fault=='offset':w['words'][1]['chars']=[1,5]
            else:w['words'][1]['i']=0
            with self.subTest(fault=fault),self.assertRaises(A.AlignmentError):self.run_align(text,audio,w,s,p)
    def test_07_bad_word_time(self):
        for t in (time(Fraction(1,5),Fraction(2,5)),time(Fraction(4,5),Fraction(5,2)),[.4,.6],time(1,Fraction(1,2)),[[0,1],[0,1]]):
            text,audio,w,s,p=fixture();w['words'][1]['time']=t
            with self.subTest(t=t),self.assertRaises(A.AlignmentError):self.run_align(text,audio,w,s,p)
    def test_08_omitted_or_reordered_sources_block(self):
        text,audio,w,s,p=fixture();s['source_ids'].append('source/forgotten')
        with self.assertRaisesRegex(A.AlignmentError,'omitted or reordered source'):self.run_align(text,audio,w,s,p)
        for values in (['source/unknown'],['source/two','source/one'],['source/one','source/one']):
            text,audio,w,s,p=fixture();p['beats'][0]['source_ids']=values
            with self.assertRaises(A.AlignmentError):self.run_align(text,audio,w,s,p)
    def test_09_beats_shots_word_coverage_and_id_uniqueness(self):
        for fault in ('beat_range','shot_range','duplicate_shot','duplicate_beat','unknown_shot_source','empty_shot'):
            text,audio,w,s,p=fixture()
            if fault=='beat_range':p['beats'][1]['word_range']=[1,4]
            elif fault=='shot_range':p['beats'][0]['shots'][0]['word_range']=[0,1]
            elif fault=='duplicate_shot':p['beats'][1]['shots'][0]['id']='shot-1'
            elif fault=='duplicate_beat':p['beats'][1]['id']='beat-1'
            elif fault=='unknown_shot_source':p['beats'][0]['shots'][0]['source_ids']=['source/two']
            else:p['beats'][0]['shots'][0]['word_range']=[0,0]
            with self.subTest(fault=fault),self.assertRaises(A.AlignmentError):self.run_align(text,audio,w,s,p)
    def test_10_missing_or_unjustified_silence_obligation(self):
        for fault in ('omit','duplicate','altered_time','blank','invent_kind','source'):
            text,audio,w,s,p=fixture()
            if fault=='omit':p['silences'].pop()
            elif fault=='duplicate':p['silences'][1]=copy.deepcopy(p['silences'][0])
            elif fault=='altered_time':p['silences'][0]['time']=time(0,Fraction(1,10))
            elif fault=='blank':p['silences'][0]['intent']=''
            elif fault=='invent_kind':p['silences'][0]['kind']='pad'
            else:p['silences'][0]['source_ids']=[]
            with self.subTest(fault=fault),self.assertRaises(A.AlignmentError):self.run_align(text,audio,w,s,p)
    def test_11_impossible_cut_inside_word_not_rounded(self):
        text,audio,w,s,p=fixture()
        w['words'][2]['time']=time(Fraction(61,100),Fraction(13,10))
        p['silences'][2]['time']=time(Fraction(3,5),Fraction(61,100))
        with self.assertRaisesRegex(A.AlignmentError,'no common frame boundary'):self.run_align(text,audio,w,s,p)
    def test_12_exact_zero_silence_cut_is_allowed_when_frame_aligned(self):
        text,audio,w,s,p=fixture()
        w['words'][1]['time']=time(Fraction(2,5),Fraction(2,3))
        w['words'][2]['time']=time(Fraction(2,3),Fraction(13,10))
        p['silences']=[x for x in p['silences'] if x['id']!='gap:2']
        result=self.run_align(text,audio,w,s,p)
        self.assertEqual(result['shots'][0]['native_range'],[0,160])
    def test_13_orphan_silence_shot_or_unaligned_fixed_cut_blocks(self):
        for fixed in (time(Fraction(1,2),Fraction(3,4)),time(Fraction(61,100),1),time(Fraction(2,3),Fraction(119,100)),None):
            text,audio,w,s,p=fixture()
            p['beats'][0]['shots'].append(dict(id='silent',source_ids=['source/one'],word_range=[2,2],fixed_silence=fixed))
            with self.subTest(fixed=fixed),self.assertRaises(A.AlignmentError):self.run_align(text,audio,w,s,p)
    def test_14_overlong_spoken_shot_flags_review_not_pass(self):
        text,audio,w,s,p=fixture()
        w['words'][1]['time']=time(Fraction(2,5),Fraction(1,2))
        w['words'][2]['time']=time(Fraction(1,2),Fraction(13,10))
        p['silences']=[x for x in p['silences'] if x['id']!='gap:2']
        out=self.run_align(text,audio,w,s,p)
        self.assertEqual(out['verdict'],'NEEDS REVIEW')
        self.assertTrue(out['blocking'])
        self.assertEqual(out['findings'][0]['rule'],'COV-07')
        self.assertEqual(out['findings'][0]['words_per_second'],[4,1])
    def test_15_audio_duration_and_rate_never_rounded(self):
        text,audio,w,s,p=fixture();w['audio_duration']=[199,100]
        with self.assertRaisesRegex(A.AlignmentError,'actual PCM duration'):self.run_align(text,audio,w,s,p)
        text,audio,w,s,p=fixture();audio=wav(Fraction(201,100));w['audio_duration']=[201,100]
        with self.assertRaises(A.AlignmentError):self.run_align(text,audio,w,s,p)
        with self.assertRaises(A.AlignmentError):self.run_align(hz=100)
    def test_16_wav_non_pcm_truncated_and_unmeasured_not_accepted(self):
        for audio in (b'not audio',wav()[:-4],b'',b'RIFF'):
            text,_,w,s,p=fixture()
            with self.subTest(audio=audio[:10]),self.assertRaises(A.AlignmentError):self.run_align(text,audio,w,s,p)
    def test_17_lexical_unicode_marks_exact_and_ambiguous_symbols_block(self):
        self.assertEqual([x[2] for x in A.lexical("L’été co-operates. e\u0301 42")],['L’été','co-operates','e\u0301','42'])
        with self.assertRaises(A.AlignmentError):A.lexical('Pay $10')
    def test_18_duplicate_json_fields_and_schema_drift_fail(self):
        args,pins=pack(*self.parts)
        args=list(args);args[2]=args[2].replace(b'"version":1',b'"version":1,"version":1')
        pins['words']=sha(args[2])
        with self.assertRaises(A.AlignmentError):A.align(*args,pins)
        text,audio,w,s,p=fixture();p['beats'][0]['shots'][0]['implicit_padding']=True
        with self.assertRaises(A.AlignmentError):self.run_align(text,audio,w,s,p)
    def test_19_consistent_but_forged_time_is_not_independent_alignment_proof(self):
        # Both the original synthetic fixture and this changed but internally
        # consistent witness use the same silent audio. Clock arithmetic alone
        # cannot distinguish them and must never authorize production.
        text,audio,w,s,p=fixture()
        w['words'][0]['time']=time(Fraction(12,100),Fraction(3,10))
        p['silences'][0]['time']=time(0,Fraction(12,100))
        out=self.run_align(text,audio,w,s,p)
        self.assertEqual(out['verdict'],'PASS')
        self.assertTrue(out['production_blocking'])
        self.assertEqual(out['timing_witness']['status'],'NEEDS REVIEW')
        self.assertTrue(out['timing_witness']['independent_word_time_witness_required'])
        self.assertNotEqual(out['input_sha256']['words'],self.run_align()['input_sha256']['words'])
    def test_20_cli_entrypoint_reads_pins_and_writes_only_stdout(self):
        args,pins=pack(*self.parts)
        with tempfile.TemporaryDirectory() as tmp:
            cmd=[sys.executable,str(ROOT/'narration/align.py')]
            for k,v in zip(pins,args):
                path=Path(tmp)/k;path.write_bytes(v);cmd.extend(['--'+k,str(path),'--'+k+'-sha256',pins[k]])
            p=subprocess.run(cmd,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            self.assertEqual(p.returncode,0,p.stderr.decode())
            self.assertEqual(json.loads(p.stdout),self.run_align())
            cmd[-1]='0'*64
            p=subprocess.run(cmd,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
            self.assertEqual(p.returncode,1);self.assertEqual(p.stdout,b'')
            self.assertIn(b'BLOCKED',p.stderr)

    def test_21_astra_four_freshly_pinned_malformed_wavs_block(self):
        baseline=self.run_align()
        self.assertEqual(baseline['duration'],[2,1])
        self.assertTrue(baseline['production_blocking'])
        text,audio,words,scope,plan=fixture()
        self.assertEqual(len(audio),96044)
        self.assertEqual(audio[36:40],b'data')
        def patched(raw,at,fmt,value):
            data=bytearray(raw);struct.pack_into('<'+fmt,data,at,value);return bytes(data)
        odd=patched(patched(audio+b'X\0',4,'I',96038),40,'I',96001)
        bads={'partial frame and separate RIFF pad':odd,
              'wrong block align':patched(audio,32,'H',4),
              'wrong byte rate':patched(audio,28,'I',24000),
              'RIFF extent beyond EOF':patched(audio,4,'I',96040)}
        for name,bad in bads.items():
            with self.subTest(name=name):
                # Fresh source pin, matching alignment and plan fingerprints:
                # hash validation cannot substitute for PCM format validation.
                with self.assertRaises(A.AlignmentError):
                    self.run_align(text,bad,words,scope,plan)

    def test_22_riff_extents_padding_and_duplicate_chunks(self):
        _,audio,_,_,_=fixture()
        def chunk(name,data,pad=b'\0'):
            return name+struct.pack('<I',len(data))+data+(pad if len(data)%2 else b'')
        def riff(*chunks):
            body=b'WAVE'+b''.join(chunks)
            return b'RIFF'+struct.pack('<I',len(body))+body
        fmt=audio[12:36]; data=audio[36:]
        # A real, odd-length metadata chunk with correct pad leaves audio unchanged.
        good=riff(fmt,chunk(b'JUNK',b'abc'),data)
        self.assertEqual(A.wav_duration(good),2)
        for bad in (
            riff(fmt,chunk(b'JUNK',b'abc',b'X'),data),
            riff(fmt,chunk(b'JUNK',b'abc',b''),data),
            riff(fmt,data,fmt),riff(fmt,data,data),riff(data,fmt),
            riff(fmt,data)+b'extra',
            riff(fmt,data,b'abcd'),
            riff(fmt,data,chunk(b'slnt',struct.pack('<I',1))),
            riff(fmt,data,chunk(b'LIST',b'wavl'+chunk(b'data',b'xx'))),
            riff(fmt,data,chunk(b'LIST',b'INFO'+chunk(b'data',b'xx'))),
            riff(fmt,data,chunk(b'fact',struct.pack('<I',1))),
            riff(fmt,data,chunk(b'fact',struct.pack('<I',48000)),chunk(b'fact',struct.pack('<I',48000))),
        ):
            with self.subTest(length=len(bad)),self.assertRaises(A.AlignmentError):
                A.wav_duration(bad)
        fact=chunk(b'fact',struct.pack('<I',48000))
        metadata=chunk(b'LIST',b'INFO'+chunk(b'INAM',b'example title\0'))
        self.assertEqual(A.wav_duration(riff(fmt,fact,metadata,data)),2)

    def test_23_valid_odd_pcm_data_needs_pad_not_extra_sample(self):
        def chunk(name,data,pad=b'\0'):
            return name+struct.pack('<I',len(data))+data+(pad if len(data)%2 else b'')
        def riff(*chunks):
            body=b'WAVE'+b''.join(chunks)
            return b'RIFF'+struct.pack('<I',len(body))+body
        # Three complete 8-bit mono frames. The separate RIFF pad is not audio.
        fmt=chunk(b'fmt ',struct.pack('<HHIIHH',1,1,24000,24000,1,8))
        valid=riff(fmt,chunk(b'data',b'abc'))
        self.assertEqual(A.wav_duration(valid),Fraction(3,24000))
        for missing in (riff(fmt,chunk(b'data',b'abc',b'')),riff(fmt,chunk(b'data',b'abc',b'X'))):
            with self.assertRaises(A.AlignmentError):
                A.wav_duration(missing)

    def test_24_extensible_pcm_independent_valid_format_control(self):
        def chunk(name,data):
            return name+struct.pack('<I',len(data))+data+(b'\0' if len(data)%2 else b'')
        def riff(*chunks):
            body=b'WAVE'+b''.join(chunks);return b'RIFF'+struct.pack('<I',len(body))+body
        guid=bytes.fromhex('0100000000001000800000aa00389b71')
        base=struct.pack('<HHIIHH',0xfffe,2,24000,96000,4,16)
        extension=struct.pack('<HHI',22,16,3)+guid
        data=chunk(b'data',bytes(16))
        self.assertEqual(A.wav_duration(riff(chunk(b'fmt ',base+extension),data)),Fraction(4,24000))
        for ext in (struct.pack('<HHI',22,17,3)+guid,struct.pack('<HHI',22,16,1)+guid,
                    struct.pack('<HHI',22,16,3)+bytes(16)):
            with self.assertRaises(A.AlignmentError):
                A.wav_duration(riff(chunk(b'fmt ',base+ext),data))

    def test_25_silence_requires_intersecting_shot_source_union(self):
        # Gap:2 crosses the cut; references from either intersecting shot
        # are admissible, even though neither source belongs to both fragments.
        text,audio,w,s,p=fixture()
        p['silences'][2]['source_ids']=['source/one','source/two']
        result=self.run_align(text,audio,w,s,p)
        self.assertEqual({x['shot_id'] for x in result['silence_obligations'] if x['id']=='gap:2'},{'shot-1','shot-2'})
        for index,disjoint in ((0,'source/two'),(4,'source/one')):
            text,audio,w,s,p=fixture()
            p['silences'][index]['source_ids']=[disjoint]
            with self.subTest(index=index),self.assertRaisesRegex(A.AlignmentError,'outside union'):
                self.run_align(text,audio,w,s,p)

    def test_26_format_only_intent_does_not_satisfy_visible_minimum(self):
        for intent in ('\u200b'*8,'\u2060'*12,'\u200b'*8+'a','........'):
            text,audio,w,s,p=fixture()
            p['silences'][0]['intent']=intent
            with self.subTest(intent=intent),self.assertRaisesRegex(A.AlignmentError,'visible visual intent'):
                self.run_align(text,audio,w,s,p)
        text,audio,w,s,p=fixture()
        p['silences'][0]['intent']='Hold still through pause.'
        result=self.run_align(text,audio,w,s,p)
        self.assertEqual(result['verdict'],'PASS')
        self.assertTrue(result['production_blocking'])

    def test_27_blank_glyphs_do_not_count_toward_intent(self):
        for glyph in '\u115f\u1160\u3164\uffa0\u2800\u034f\u200d\ufe0f\U000e0100':
            for intent in (glyph*8,'Hold now'+glyph*8):
                parts=fixture();parts[-1]['silences'][0]['intent']=intent
                with self.subTest(intent=repr(intent)),self.assertRaisesRegex(A.AlignmentError,'visible'):
                    self.run_align(*parts)

    def test_28_multilingual_intent_preserves_original_pin_and_text(self):
        parts=fixture();intent='천천히 손을 들어 올린다 \u200d e\u0301'
        parts[-1]['silences'][0]['intent']=intent
        args,pins=pack(*parts);result=A.align(*args,pins)
        self.assertEqual(result['input_sha256']['plan'],sha(args[-1]))
        self.assertEqual(result['silence_obligations'][0]['intent'],intent)
        self.assertTrue(result['production_blocking'])

if __name__=='__main__':unittest.main(verbosity=2)
