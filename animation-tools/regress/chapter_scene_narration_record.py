"""Pure canonical chapter narrator review controls; no real PCM or signatures."""
import copy,tempfile,unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.chapter_scene_timing import fixture,aligned
from narration import chapter_scene_narration_record as N,chapter_scene_timing as T
from series import chapter_scene_asset_source as C
from motion import worker as W
from regress.scene_intrinsic_binding import pin
from fractions import Fraction

class Tests(unittest.TestCase):
    def test_exact_review_scope_rejects_foreign_word_or_audio(self):
        with tempfile.TemporaryDirectory() as td:
            for args in [('oak','Mira','waits',['shop','yard'],['cup','crate']),('ash','Niko','waits',['hall'],['clock'])]:
                q,S,R=fixture(Path(td).resolve(),*args);text,a=aligned(q,S,R);sc=C.source_scope(q,S,R);wp=pin('work',C.WORK)
                work=dict(scene_scope=sc,jobs=C.jobs(sc),source_event='disposable',source=pin('source','data'),reading=pin('reading','story-reading'))
                nat,_=T.request(q,S,R)
                req=N.source_scope(q,S,R,work,wp,dict(format='audio-intent-1',narration='spoken',effects=True),dict(text=text,alignment=a),pin('intent','audio-intent'),pin('metadata',N.R.SOURCE),'disposable','d'*64,dict(source_plan_sha256=nat['source_plan_sha256']))
                Q=req['review_scope'];n=Q['total_samples'];dt=Fraction(n,48000)
                pcm=dict(raw_sha256=a['input_sha256']['audio'],pcm_sha256='e'*64,channels=1,rate=48000,width=2,samples_per_channel=n,duration=T.rat(dt))
                rv=dict(word_observations=[dict(scope=x,decision='WORDS_AND_TIME_CONFIRMED',observed='Synthetic metadata assertion only') for x in Q['words']],gap_observations=[dict(scope=x,decision='NO_UNTRANSCRIBED_SPEECH',observed='Synthetic metadata assertion only') for x in Q['gaps']],claims=[],source_dispositions=[])
                for i,w in enumerate(Q['words']):rv['claims'].append(dict(word_range=[i,i+1],text=w['word']['text'],decision='NONASSERTIVE_CONNECTIVE',task_ids=[],observed='Synthetic connective utterance'))
                for task in Q['source_tasks']:
                    sh=next(x for x in Q['shots'] if task['unit'] in x['source_ids']);rv['source_dispositions'].append(dict(task_id=task['id'],decision='VISUAL_CARRY_REQUIRED',word_range=None,shot_id=sh['id'],observed='Synthetic pending source visual carry'))
                speaker=dict(decision='INDEPENDENTLY_CONFIRMED_NON_DIEGETIC_NARRATOR_ONLY',observed='Synthetic reviewer template only')
                rp=pin('request',N.REQUEST);ap=dict(pin('audio',N.AUDIO),sha256=pcm['raw_sha256'])
                row=N.reviewer_row(req,rp,ap,text,pcm,rv,speaker)
                self.assertEqual(row['witness']['timing_sha256'],req['timing']['timing_sha256'])
                self.assertFalse(req['actual_pcm_verified']);self.assertFalse(req['independent_review_verified'])
                for fix in [lambda v:v['word_observations'][0]['scope']['word'].update(text='wrong'),lambda v:v['source_dispositions'].pop(),lambda v:v['claims'][0].update(text='wrong')]:
                    bad=copy.deepcopy(rv);fix(bad)
                    with self.assertRaises(ValueError):N.reviewer_row(req,rp,ap,text,pcm,bad,speaker)
                with self.assertRaises(ValueError):N.reviewer_row(req,rp,dict(ap,sha256='f'*64),text,pcm,rv,speaker)
    def test_no_private_scope(self):
        with self.assertRaises(Exception):N.stage_metadata(None,None,None,[],[],None,N.declaration(N.NARRATOR,'narrator'),mode=N.NARRATOR,approved_media=False)
if __name__=='__main__':unittest.main()
