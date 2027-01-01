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

def aligned(q,S,R,width=48):
    n,req=T.request(q,S,R);shots=req['shots'];text=' '.join('Then' for s in shots);tokens=AL.lexical(text);A=[];B=[];U=[];G=[]
    for i,(s,(x,y,t)) in enumerate(zip(shots,tokens)):
        a=i*width*10;b=a+width*10
        a0=Fraction(a,240);b0=Fraction(b,240);e=a0+Fraction(1,4)
        rat=T.rat
        z=dict(id=s['id'],beat_id=s['beat_id'],source_ids=s['source_ids'],word_range=[i,i+1],native_range=[a,b],time=[rat(a0),rat(b0)],duration=rat(b0-a0),exposure_requests={str(r):dict(frame_range=[a*r//240,b*r//240],frames=(b-a)*r//240,drawing_cadence=None,authority='timing-request-only') for r in (24,48,60)})
        A.append(z);B.append(dict(id=s['beat_id'],source_ids=s['source_ids'],word_range=[i,i+1],native_range=[a,b],shot_ids=[s['id']]))
        U.append(dict(i=i,chars=[x,y],text=t,shot_id=s['id'],beat_id=s['beat_id'],time=[rat(a0),rat(e)],native_exact=[rat(a0*240),rat(e*240)]))
        G.append(dict(id='gap'+str(i),shot_id=s['id'],beat_id=s['beat_id'],time=[rat(e),rat(b0)],native_exact=[rat(e*240),rat(b0*240)],kind='intentional-pause',intent='source context during narrator gap',source_ids=s['source_ids']))
    end=len(shots)*width*10
    return text,dict(format='narration-aligned-timing-1',version=1,authority='timing-only-no-semantic-or-audio-reading-proof',input_sha256=dict(text=W.sha(text.encode()),audio='a'*64,words='b'*64,scope='c'*64,plan=T.sha(req)),duration=T.rat(Fraction(end,240)),hz=[240,1],samples_n=end+1,common_cut_step_native=20,export_frames={str(r):end*r//240 for r in (24,48,60)},shots=A,beats=B,words=U,silence_obligations=G,verdict='PASS',blocking=False,findings=[],timing_witness=dict(status='NEEDS REVIEW',independent_word_time_witness_required=True,independent_verified_transcription_required=True),production_blocking=True)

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
    def test_wrong_source_or_word_or_cut(self):
        with tempfile.TemporaryDirectory() as d:
            q,S,R=fixture(Path(d).resolve(),'fir','Nia','waits',['shop','yard'],['cup','crate']);text,a=aligned(q,S,R)
            for fn in [lambda x:x['input_sha256'].update(plan='0'*64),lambda x:x['shots'][0].update(source_ids=['foreign']),lambda x:x['words'][0].update(text='changed'),lambda x:x['shots'][0]['native_range'].__setitem__(1,471)]:
                b=copy.deepcopy(a);fn(b)
                with self.assertRaises(ValueError):T.fit(q,S,R,text,b)
            text,b=aligned(q,S,R,width=8)
            with self.assertRaises(ValueError):T.fit(q,S,R,text,b)
if __name__=='__main__':unittest.main()
