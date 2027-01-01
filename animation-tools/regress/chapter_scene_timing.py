"""Inert exact source/clock controls; no PCM generation or signatures."""
import copy,tempfile,unittest,sys
from pathlib import Path
from unittest.mock import patch
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.chapter_actor_global_boundary import F,header_only
from narration import chapter_scene_timing as T, align as AL
from plan import readings as RD,story
from motion import worker as W

def fixture(root,series,who,verb,places,props):
    with patch.object(F,'png',side_effect=header_only):q=F.fixture(root,series,who,verb,places,props)
    fs,reg=F.envelopes(q,who,verb,places,props)
    R=RD.compare(q['text'],fs,reg,chapter_request=q)['reading'];S=story.text_source(q['text'],'typed story')
    return q,S,R

def aligned(q,S,R,width=48,*,widths=None,silent_scenes=(),beat_windows=None):
    n,req=T.request(q,S,R);shots=req['shots'];speak=[x for x in shots if x['scene'] not in silent_scenes];text=' '.join('Then' for s in speak);tokens=AL.lexical(text);A=[];B=[];U=[];G=[];at=0;word_i=0
    widths=widths or [width]*len(shots)
    for i,(s,nf) in enumerate(zip(shots,widths)):
        a=at;b=a+nf*10;at=b
        a0=Fraction(a,240);b0=Fraction(b,240);e=a0+Fraction(1,4);spoken=s['scene'] not in silent_scenes
        rat=T.rat
        z=dict(id=s['id'],beat_id=s['beat_id'],source_ids=s['source_ids'],word_range=[word_i,word_i+int(spoken)],native_range=[a,b],time=[rat(a0),rat(b0)],duration=rat(b0-a0),exposure_requests={str(r):dict(frame_range=[a*r//240,b*r//240],frames=(b-a)*r//240,drawing_cadence=None,authority='timing-request-only') for r in (24,48,60)})
        A.append(z)
        if B and B[-1]['id']==s['beat_id']:
            g=B[-1];g['source_ids']=list(dict.fromkeys(g['source_ids']+s['source_ids']));g['word_range'][1]=word_i+int(spoken);g['native_range'][1]=b;g['shot_ids'].append(s['id'])
        else:B.append(dict(id=s['beat_id'],source_ids=s['source_ids'],word_range=[word_i,word_i+int(spoken)],native_range=[a,b],shot_ids=[s['id']]))
        if spoken:
            x,y,t=tokens[word_i];U.append(dict(i=word_i,chars=[x,y],text=t,shot_id=s['id'],beat_id=s['beat_id'],time=[rat(a0),rat(e)],native_exact=[rat(a0*240),rat(e*240)]));word_i+=1
        else:e=a0
        G.append(dict(id='gap'+str(i),shot_id=s['id'],beat_id=s['beat_id'],time=[rat(e),rat(b0)],native_exact=[rat(e*240),rat(b0*240)],kind='hold',intent='source context during narrator gap',source_ids=s['source_ids']))
    end=at
    d=dict(format='narration-aligned-timing-1',version=1,authority='timing-only-no-semantic-or-audio-reading-proof',input_sha256=dict(text=W.sha(text.encode()),audio='a'*64,words='b'*64,scope='c'*64,plan=T.sha(req)),duration=T.rat(Fraction(end,240)),hz=[240,1],samples_n=end+1,common_cut_step_native=20,export_frames={str(r):end*r//240 for r in (24,48,60)},shots=A,beats=B,words=U,silence_obligations=G,verdict='PASS',blocking=False,findings=[],timing_witness=dict(status='NEEDS REVIEW',independent_word_time_witness_required=True,independent_verified_transcription_required=True),production_blocking=True)
    if beat_windows is not None:d['chapter_physical_beat_windows']=[dict(x,native_range=w) for x,w in zip(req['physical_beats'],beat_windows)]
    return text,d

class Tests(unittest.TestCase):
    def test_exact_measured_clock_projection(self):
        with tempfile.TemporaryDirectory() as d:
            for args in [('oak','Mira','waits',['shop','yard'],['cup','crate']),('ash','Niko','waits',['hall','garden','station'],['clock','bench','lamp']),('elm','Ivo','waits',['gallery'],['painting'])]:
                q,S,R=fixture(Path(d).resolve(),*args);text,a=aligned(q,S,R);result=T.fit(q,S,R,text,a)
                self.assertEqual(T.verify(q,S,R,text,a,result),result)
                self.assertEqual([r['global_frames'][0] for r in result['scenes']], [0]+[r['global_frames'][1] for r in result['scenes'][:-1]])
                self.assertEqual(sum(len(r['shots']) for r in result['scenes']),len(a['shots']))
                self.assertTrue(result['production_blocking']);self.assertFalse(result['actual_pcm_verified'])
                self.assertTrue(all(r['diegetic_elapsed'] is None for r in result['scenes']))
    def test_multi_beat_and_shot_exact_allocation(self):
        with tempfile.TemporaryDirectory() as d:
            cases=[(('ash','Niko','waits',['hall','hall'],['clock','bench']),[56],[[0,160],[160,560]]),
                   (('pine','Mira','walks',['hall','hall','hall'],['cup','bench','lamp']),[54,54],[[0,240],[240,480],[480,1080]])]
            for args,widths,windows in cases:
                q,S,R=fixture(Path(d).resolve(),*args);text,a=aligned(q,S,R,widths=widths,beat_windows=windows)
                out=T.fit(q,S,R,text,a)
                self.assertEqual(out['scenes'][0]['retimed_plan']['timing']['beats'],{x['beat']:[z//10 for z in x['native_range']] for x in a['chapter_physical_beat_windows']})
                self.assertIn('visual_timing_windows',out['independent_review_scope']);self.assertFalse(out['actual_pcm_verified'])
                for fix in (lambda x:x.pop('chapter_physical_beat_windows'),lambda x:x['chapter_physical_beat_windows'][0]['native_range'].__setitem__(1,91),lambda x:x['chapter_physical_beat_windows'][0].update(source_ids=['foreign'])):
                    bad=copy.deepcopy(a);fix(bad)
                    with self.assertRaises(ValueError):T.fit(q,S,R,text,bad)
    def test_silent_scene_requires_explicit_gap_and_review(self):
        with tempfile.TemporaryDirectory() as d:
            for args in [('oak','Mira','waits',['shop','yard'],['cup','crate']),('elm','Niko','waits',['hall','station','garden'],['clock','bench','lamp'])]:
                q,S,R=fixture(Path(d).resolve(),*args);text,a=aligned(q,S,R,silent_scenes=['scene-002']);out=T.fit(q,S,R,text,a)
                z=out['scenes'][1];self.assertEqual(z['original_word_range'][0],z['original_word_range'][1]);self.assertTrue(z['fragments']);self.assertTrue(all(x['kind']=='NO_NARRATOR_SPEECH_GAP' for x in z['fragments']))
                self.assertEqual(len(out['independent_review_scope']['visual_timing_windows']['silent_shots']),1)
                bad=copy.deepcopy(a);g=next(x for x in bad['silence_obligations'] if x['shot_id'].startswith('scene-002'))
                g['intent']='\u200b'*12
                with self.assertRaises(ValueError):T.fit(q,S,R,text,bad)
                bad=copy.deepcopy(a);g=next(x for x in bad['silence_obligations'] if x['shot_id'].startswith('scene-002'));g['source_ids']=g['source_ids'][:1]
                with self.assertRaises(ValueError):T.fit(q,S,R,text,bad)
    def test_actual_alignment_adapter_canonical_continuation_and_silence(self):
        # Only the bounded PCM-duration primitive is mocked; the actual
        # alignment parser, token/word/source mapping, rational cuts and
        # coverage code run on inert metadata. No audio file/bytes generated.
        with tempfile.TemporaryDirectory() as d:
            cases=[(('pine','Mira','walks',['hall','hall','hall'],['cup','bench','lamp']),[54,54],[[0,240],[240,480],[480,1080]],(),[([0,1],[1,4]),([17,4],[9,2])]),
                   (('oak','Niko','waits',['shop','yard','garden'],['cup','crate','bench']),[48,48,48],None,('scene-002',),[([0,1],[1,4]),([17,4],[9,2])])]
            for args,widths,bw,silent,times in cases:
                q,S,R=fixture(Path(d).resolve(),*args);text,meta=aligned(q,S,R,widths=widths,silent_scenes=silent,beat_windows=bw);tb=text.encode();audio=b'inert input identity, not PCM';h=dict(text=W.sha(tb),audio=W.sha(audio))
                _,Q=T.request(q,S,R);scope=AL.canonical(dict(format='narration-source-scope-1',version=1,source_ids=list(dict.fromkeys(u for s in Q['shots'] for u in s['source_ids']))));h['scope']=W.sha(scope)
                wordrows=[dict(i=i,chars=[a,b],text=t,time=list(times[i])) for i,(a,b,t) in enumerate(AL.lexical(text))]
                words=AL.canonical(dict(format='narration-words-1',version=1,text_sha256=h['text'],audio_sha256=h['audio'],audio_duration=meta['duration'],words=wordrows));h['words']=W.sha(words)
                beats=[]
                for b in meta['beats']:
                    shots=[]
                    for sh in meta['shots']:
                        if sh['beat_id']!=b['id']:continue
                        shots.append(dict(id=sh['id'],source_ids=sh['source_ids'],word_range=sh['word_range'],fixed_silence=sh['time'] if sh['word_range'][0]==sh['word_range'][1] else None))
                    beats.append(dict(id=b['id'],source_ids=b['source_ids'],word_range=b['word_range'],shots=shots))
                gaps=[]
                for i,w in enumerate(wordrows[1:],1):
                    a=Fraction(*wordrows[i-1]['time'][1]);z=Fraction(*w['time'][0]);ids=list(dict.fromkeys(u for sh in meta['shots'] if Fraction(*sh['time'][0])<z and Fraction(*sh['time'][1])>a for u in sh['source_ids']))
                    gaps.append(dict(id=f'gap:{i}',time=[T.rat(a),T.rat(z)],kind='hold',intent='Preserve explicit source visual action',source_ids=ids))
                end=Fraction(*meta['duration']);last=Fraction(*wordrows[-1]['time'][1])
                if last<end:gaps.append(dict(id=f'gap:{len(wordrows)}',time=[T.rat(last),T.rat(end)],kind='hold',intent='Preserve explicit source visual action',source_ids=meta['shots'][-1]['source_ids']))
                plan=AL.canonical(dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':v for k,v in h.items()},beats=beats,silences=gaps));h['plan']=W.sha(plan)
                with patch.object(AL,'wav_duration',return_value=end):
                    if bw is not None:
                        with self.assertRaises(ValueError):AL.align(tb,audio,words,scope,plan,h)
                    out=T.align_chapter(q,S,R,tb,audio,words,scope,plan,h,physical_beat_windows=meta.get('chapter_physical_beat_windows'))
                self.assertEqual(out['input_sha256']['plan'],W.sha(plan));self.assertEqual(out['chapter_request_sha256'],T.sha(Q));self.assertNotEqual(out['input_sha256']['plan'],out['chapter_request_sha256'])
                result=T.fit(q,S,R,text,out);self.assertFalse(result['actual_pcm_verified'])
                T.verify_alignment_plan(Q,out,text,require_actual=True)
                with self.assertRaises(ValueError):T.verify_alignment_plan(Q,meta,text,require_actual=True)
                bad=copy.deepcopy(out);bad['chapter_word_alignment']+=' '
                with self.assertRaises(ValueError):T.fit(q,S,R,text,bad)
                bad=copy.deepcopy(out);bad['chapter_alignment_plan']+=' '
                with self.assertRaises(ValueError):T.fit(q,S,R,text,bad)
                bad=copy.deepcopy(out);bad['chapter_request_sha256']='f'*64
                with self.assertRaises(ValueError):T.fit(q,S,R,text,bad)
    def test_independent_explicit_visual_timing_review_required(self):
        with tempfile.TemporaryDirectory() as d:
            q,S,R=fixture(Path(d).resolve(),'ash','Niko','waits',['hall','hall'],['clock','bench']);text,a=aligned(q,S,R,widths=[56],beat_windows=[[0,160],[160,560]]);out=T.fit(q,S,R,text,a);Q=out['independent_review_scope']
            review=dict(word_observations=[dict(scope=w,decision='WORDS_AND_TIME_CONFIRMED',observed='Inert metadata word fixture') for w in Q['words']],gap_observations=[dict(scope=w,decision='NO_UNTRANSCRIBED_SPEECH',observed='Inert gap metadata fixture') for w in Q['gaps']],claims=[dict(word_range=[0,1],text='Then',decision='NONASSERTIVE_CONNECTIVE',task_ids=[],observed='Inert source connective')],source_dispositions=[dict(task_id=x['id'],decision='VISUAL_CARRY_REQUIRED',word_range=None,shot_id=Q['shots'][0]['id'],observed='Inert visual carry obligation') for x in Q['source_tasks']])
            with self.assertRaises(ValueError):T.validate_review(out,text,review)
            review['visual_timing_windows']=dict(scope=Q['visual_timing_windows'],decision='EXACT_SOURCE_EDITORIAL_VISUAL_TIMING_ACCEPTED',observed='Inert expected visual timing review template')
            self.assertEqual(T.validate_review(out,text,review)['review'],review)
            bad=copy.deepcopy(review);bad['visual_timing_windows']['scope']['physical_beats'][0]['native_range'][1]+=20
            with self.assertRaises(ValueError):T.validate_review(out,text,bad)
    def test_wrong_source_or_word_or_cut(self):
        with tempfile.TemporaryDirectory() as d:
            q,S,R=fixture(Path(d).resolve(),'fir','Nia','waits',['shop','yard'],['cup','crate']);text,a=aligned(q,S,R)
            for fn in [lambda x:x['input_sha256'].update(plan='0'*64),lambda x:x['shots'][0].update(source_ids=['foreign']),lambda x:x['words'][0].update(text='changed'),lambda x:x['shots'][0]['native_range'].__setitem__(1,471)]:
                b=copy.deepcopy(a);fn(b)
                with self.assertRaises(ValueError):T.fit(q,S,R,text,b)
            text,b=aligned(q,S,R,width=8)
            with self.assertRaises(ValueError):T.fit(q,S,R,text,b)
if __name__=='__main__':unittest.main()
