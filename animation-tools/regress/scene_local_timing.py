"""Original source-speech metadata: distinct scenes, same quoted words,
never narrator-as-actor. No native speech solve, keys, media or audio."""
import sys,copy,unittest
from pathlib import Path
from fractions import Fraction as F
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from f5_source_plan_effects import reading,event,entity,ref
from plan import story,story_scene_assembly as SA,story_scene_jobs as J,story_scene_join as JOIN
from narration import scene_local_timing as L,scene_narration_projection as P,align as AL
from regress.scene_narration_projection import review
from motion import worker as W

def fixture(k):
    a,b,c,d,u,v=('Nia','Sol','shop','hall','Hello','Goodbye') if k==0 else ('Ivo','Uma','station','courtyard','Hello','Hello')
    if k==0:
        text=f'In a {c}, {a} says "{u}" to {b}. In a {d}, {a} says "{v}" to {b}.'
        second=[ref('r2',2,a,'a1'),ref('r3',2,b,'b1'),event('s2',2,'says','speak','a1',places=[['in','p2'],['to','b1']],target='b1',says=v)]
    else:
        text=f'In a {c}, {a} says "{u}" to {b}. In a {d}, Tess says "{v}" to Rui.'
        second=[entity('a2',2,'Tess','person','Tess'),entity('b2',2,'Rui','person','Rui'),event('s2',2,'says','speak','a2',places=[['in','p2'],['to','b2']],target='b2',says=v)]
    rows=[entity('p1',1,'a '+c,'place',c),entity('a1',1,a,'person',a),entity('b1',1,b,'person',b),event('s1',1,'says','speak','a1',places=[['in','p1'],['to','b1']],target='b1',says=u),entity('p2',2,'a '+d,'place',d),*second]
    r=reading(text,rows);src=story.text_source(text,'typed story');assembly=SA.compile(src,r);jobs=J.compile(src,r,assembly);join=JOIN.compile(src,r,assembly,jobs)
    # Narrator reads exact source quote words, but no audio bytes or actual
    # speaker approval exists. The inert metadata duration comes from the
    # source clock; never make a fake native speech motion solve.
    tx=u+'. '+v+'.';tok=AL.lexical(tx);words=[];beats=[];gaps=[];previous=F(0)
    for n,s in enumerate(join['narration']['shots']):
        lo,hi=[F(x,240) for x in s['native_range']];x=lo+F(1,4);y=hi-F(1,4);a0,b0,w=tok[n]
        words.append(dict(i=n,chars=[a0,b0],text=w,time=AL.span(x,y)))
        refs=s['source_ids'] if n==0 else join['narration']['shots'][n-1]['source_ids']+s['source_ids']
        gaps.append(dict(id='gap:'+str(n),time=AL.span(previous,x),kind='hold',intent='Exact original editorial source',source_ids=refs));previous=y
        beats.append(dict(id='beat'+str(n),source_ids=s['source_ids'],word_range=[n,n+1],shots=[dict(id=s['id'],source_ids=s['source_ids'],word_range=[n,n+1],fixed_silence=None)]))
    gaps.append(dict(id='gap:'+str(len(words)),time=AL.span(previous,hi),kind='hold',intent='Exact original editorial source',source_ids=s['source_ids']))
    raw=dict(text=tx.encode(),audio=b'INERT METADATA NO AUDIO')
    raw['words']=W.canon(dict(format='narration-words-1',version=1,text_sha256=W.sha(raw['text']),audio_sha256=W.sha(raw['audio']),audio_duration=[hi.numerator,hi.denominator],words=words))
    raw['scope']=W.canon(dict(format='narration-source-scope-1',version=1,source_ids=join['narration']['source_ids']))
    raw['plan']=W.canon(dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':W.sha(raw[k]) for k in ('text','audio','words','scope')},beats=beats,silences=gaps))
    with patch.object(AL,'wav_duration',return_value=hi):
        aligned=AL.align(*(raw[k] for k in ('text','audio','words','scope','plan')),{k:W.sha(v) for k,v in raw.items()})
    Q=P.request(src,r,assembly,jobs,join,aligned,tx);w=review(Q,tx)
    # Narrator merely reads the original quoted words. Actual source action
    # semantic coverage is still independently reviewed fixture metadata.
    intent=dict(format='audio-intent-1',narration='spoken',effects=True,reason='No actual media fixture',source_speech='narrator_only' if k==0 else 'diegetic_dialogue')
    return src,r,assembly,jobs,join,Q,aligned,tx,w,intent

class Tests(unittest.TestCase):
    def test_source_local_narrator_never_actor_voice(self):
        for k in (0,1):
            args=fixture(k);v=L.source_projection(*args);self.assertFalse(v['independent_review_verified']);self.assertFalse(v['production_eligible']);self.assertFalse(v['retimed'])
            left,right=v['scenes'];self.assertEqual(left['original_samples'][1],right['original_samples'][0])
            self.assertTrue(all(q['original_narrator_fragments'] for q in v['scenes']))
            speakers=[s['source_speaker_obligations'][0] for s in v['scenes']]
            for scene,z in zip(v['scenes'],speakers):
                self.assertEqual([x['original']['text'] for x in scene['original_narrator_fragments'] if x['kind']=='NARRATOR_WORD'],[z['source_utterance']])
                self.assertIsNone(z['actual_diegetic_local_samples']);self.assertIsNone(z['actual_diegetic_phones']);self.assertFalse(z['actor_mouth_authorized'])
                self.assertFalse(z['narrator_words_reused_as_actor_voice']);self.assertFalse(scene['local_native_motion_verified']);self.assertIsNone(scene['narrator_world_position'])
                self.assertEqual(z['status'],'NARRATOR_ONLY_NO_ACTOR_VOICE_REQUEST' if k==0 else 'HOLD_SEPARATE_INDEPENDENT_LOCAL_SPEAKER_WORD_PHONE_ALIGNMENT_REQUIRED')
            self.assertEqual(speakers[0]['actor']==speakers[1]['actor'],k==0)
            for f in ('foreign-source','join','source-task','word','claim','intent','scene-native'):
                q=copy.deepcopy(list(args))
                if f=='foreign-source':q[0]['units'][0]['text']='foreign'
                elif f=='join':q[4]['cuts'][0]['native_tick']+=1
                elif f=='source-task':q[5]['source_tasks'].pop()
                elif f=='word':q[6]['words'][0]['text']='wrong'
                elif f=='claim':q[8]['review']['claims'][0]['task_ids'].append(q[8]['review']['claims'][1]['task_ids'][0])
                elif f=='intent':q[9].pop('source_speech')
                else:q[2]['scenes'][0]['plan']['timing']['samples_n']+=1
                with self.subTest(source=k,fault=f),self.assertRaises(ValueError):L.source_projection(*q)
            print(k,[x['original_samples'] for x in v['scenes']],[(x['actor'],x['source_utterance'],x['status']) for x in speakers])
    def test_no_scope_before_source_access(self):
        with patch.object(L.TREE,'selected_tree',side_effect=AssertionError('private tree access without scope')),patch.object(L.G,'gate',side_effect=AssertionError('global original narrator replay without scope')):
            self.assertEqual(L.stage_metadata(None,None,None,None,None,None,None)['authority'],'CODE_ONLY_NO_OUTPUT')
            with self.assertRaises(L.MA.Refused):L.stage_metadata(None,None,None,None,None,None,None,code_only=False)
            with self.assertRaises(L.MA.Refused):L.derive(None,None,None,None,None,None)
if __name__=='__main__':unittest.main(verbosity=2)
