"""Data-only multi-scene original narrator metadata; no WAV/PCM or keys."""
import copy,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction as F
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from source_scene_sound_join import source,local,SA,J,JOIN,SS
from narration import scene_narration_projection as N,align as AL
from motion import worker as W

def alignment(src,join,*,cross_refs=None):
    text=' '.join(u['text'] for u in src['units']);tok=AL.lexical(text)
    # Two unrelated source contexts use the actual source words, disjoint
    # original intervals, and one original gap split at exact editorial cut.
    lengths=[len(AL.lexical(u['text'])) for u in src['units']]
    shoots=join['narration']['shots'];assert len(shoots)==2
    windows=[[F(v,240) for v in s['native_range']] for s in shoots]
    words=[];beats=[];cursor=0
    for n,(s,num,(a,b)) in enumerate(zip(shoots,lengths,windows)):
        low=a+F(1,4);high=b-F(1,4);dt=F(1,3)
        assert high-low==num*dt
        for i in range(num):
            x,y,t=tok[cursor+i];words.append(dict(i=cursor+i,chars=[x,y],text=t,time=AL.span(low+i*dt,low+(i+1)*dt)))
        beats.append(dict(id='beat'+str(n),source_ids=s['source_ids'],word_range=[cursor,cursor+num],shots=[dict(id=s['id'],source_ids=s['source_ids'],word_range=[cursor,cursor+num],fixed_silence=None)]))
        cursor+=num
    a=windows[0][1];end=windows[-1][1];uids=[u['id'] for u in src['units']]
    gaps=[dict(id=i,time=AL.span(x,y),kind='hold',intent='Maintain exact source editorial scene',source_ids=scope) for i,x,y,scope in [('gap:0',F(0),F(1,4),uids[:1]),('gap:'+str(lengths[0]),a-F(1,4),a+F(1,4),uids if cross_refs is None else cross_refs),('gap:'+str(sum(lengths)),end-F(1,4),end,uids[1:])]]
    b=dict(text=text.encode(),audio=b'INERT METADATA ONLY NO AUDIO')
    b['words']=W.canon(dict(format='narration-words-1',version=1,text_sha256=W.sha(b['text']),audio_sha256=W.sha(b['audio']),audio_duration=int(end),words=words))
    b['scope']=W.canon(dict(format='narration-source-scope-1',version=1,source_ids=uids))
    b['plan']=W.canon(dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':W.sha(b[k]) for k in ('text','audio','words','scope')},beats=beats,silences=gaps))
    with patch.object(AL,'wav_duration',return_value=end):
        al=AL.align(*(b[k] for k in ('text','audio','words','scope','plan')),{k:W.sha(v) for k,v in b.items()})
    assert al['verdict']=='PASS',al
    return text,al
def review(Q,text):
    r=dict(word_observations=[dict(scope=x,decision='WORDS_AND_TIME_CONFIRMED',observed='Synthetic metadata observation only') for x in Q['words']],gap_observations=[dict(scope=x,decision='NO_UNTRANSCRIBED_SPEECH',observed='Synthetic metadata observation only') for x in Q['gaps']],claims=[],source_dispositions=[])
    words=[x['word'] for x in Q['words']]
    for s in Q['shots']:
        w=[x for x in words if x['shot_id']==s['id']];a=w[0]['i'];b=w[-1]['i']+1
        r['claims'].append(dict(word_range=[a,b],text=text[w[0]['chars'][0]:w[-1]['chars'][1]],decision='SUPPORTED_ASSERTION',task_ids=[t['id'] for t in Q['source_tasks'] if t['unit'] in s['source_ids']],observed='Synthetic complete source assertion only'))
    for t in Q['source_tasks']:
        c=next(c for c in r['claims'] if t['id'] in c['task_ids']);r['source_dispositions'].append(dict(task_id=t['id'],decision='NARRATED',word_range=c['word_range'],shot_id=None,observed='Synthetic source disposition only'))
    return N.review_scope(Q,text,r)
class Tests(unittest.TestCase):
    def test_two_actual_scene_clocks(self):
        for k in (0,1):
            with self.subTest(source=k),tempfile.TemporaryDirectory() as d:
                src,r=source(k);a=SA.compile(src,r);j=J.compile(src,r,a);join=JOIN.compile(src,r,a,j)
                inputs=[local(s,q,Path(d),'tall' if k==0 else 'small',False) for s,q in zip(a['scenes'],j['scenes'])]
                for p in inputs:p['audio_intent']['narration']='spoken'
                work=SS.derive(src,r,a,j,join,inputs);text,al=alignment(src,join);Q=N.request(src,r,a,j,join,al,text);w=review(Q,text)
                def run(al=al,work=work,w=w,text=text):return N.project(src,r,a,j,join,al,text,work,w)
                v=run();self.assertFalse(v['independent_review_verified']);self.assertFalse(v['actual_pcm_verified']);self.assertFalse(v['production_eligible']);self.assertFalse(v['retimed'])
                left,right=v['scenes'];self.assertEqual(left['original_samples'][1],right['original_samples'][0]);self.assertEqual(left['local_samples'],right['local_samples'])
                ids=[x['original']['i'] for s in v['scenes'] for x in s['fragments'] if x['kind']=='WORD'];self.assertEqual(ids,list(range(len(Q['words']))))
                both=[x for s in v['scenes'] for x in s['fragments'] if x['original'].get('id')=='gap:'+str(len(AL.lexical(src['units'][0]['text'])))];self.assertEqual(len(both),2);self.assertEqual(both[0]['original_samples'][1],both[1]['original_samples'][0]);self.assertFalse(set(both[0]['local_source_ids'])&set(both[1]['local_source_ids']))
                self.assertIsNone(right['narrator_world_position']);self.assertIsNone(right['diegetic_speaker']);self.assertIsNone(run(w=None)['witness_metadata_sha256'])
                tt,aa=alignment(src,join,cross_refs=[src['units'][0]['id']]);qq=N.request(src,r,a,j,join,aa,tt);rr=review(qq,tt)
                held=run(aa,work,rr,tt)
                self.assertEqual(len(held['scenes'][1]['missing_local_gap_source_fragments']),1)
                self.assertFalse(held['scenes'][1]['acoustic_carry_authorized']);self.assertFalse(held['scenes'][1]['sfx_authorized']);self.assertIsNone(held['scenes'][1]['actual_scene_silence'])
                self.assertEqual(held['gap_ownership'],qq['gap_ownership'])

                for fault in ('cut','word','gap','scene','offset','claim','witness','text','wordless'):
                    aa=copy.deepcopy(al);ww=copy.deepcopy(work);rr=copy.deepcopy(w);tt=text
                    if fault=='cut':aa['shots'][0]['native_range'][1]+=10
                    elif fault=='word':aa['words'][0]['text']='foreign'
                    elif fault=='gap':aa['silence_obligations'].pop()
                    elif fault=='scene':ww['scenes'].reverse()
                    elif fault=='offset':ww['scenes'][1]['global_sample_scope'][0]+=1
                    elif fault=='claim':rr['review']['claims'][0]['task_ids'].append(rr['review']['claims'][1]['task_ids'][0])
                    elif fault=='witness':rr['scope']['join_sha256']='0'*64
                    elif fault=='text':tt+=' unknown'
                    else:ww['scenes'][0]['local_audio_intent']['narration']='wordless'
                    with self.subTest(fault=fault),self.assertRaises(ValueError):run(aa,ww,rr,tt)
                print(k,[s['original_samples'] for s in v['scenes']],len(ids),[x['original_samples'] for x in both])
if __name__=='__main__':unittest.main(verbosity=2)
