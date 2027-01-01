"""Data-only signed fixture; inert PCM placeholder, no codec/read/write of audio."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from narration import source_review as R,align as AL
from plan import planner,story,schema
from manifest import Manifest
from keys import make
from motion import worker as W
def raw(v):return W.canon(v)
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);D=Path(t.name);D1=D/'project';D1.mkdir()
        trust,self.signers=make(D/'keys-test',{'owner':'owner','reviewer':'reviewer'})
        self.m=Manifest(D1/'manifest.json','fixture',trust=trust);m=self.m
        text='In a shop, a clerk walks. The clerk stops.'
        s=story.text_source(text);rd=story.OfflineReader().read(s);p=planner.make(s,reading=rd)
        units=[u['id'] for u in s['units']];tokens=AL.lexical(text);split=6;self.assertEqual(len(tokens),9)
        # Metadata only, no decodable or playable bytes.
        b=dict(text=text.encode(),audio=b'INERT-ORIGINAL-PCM-TEST-PLACEHOLDER')
        rows=[]
        for i,(a,z,w) in enumerate(tokens):
            start=Fraction(1,4)+Fraction(i,3) if i<split else Fraction(13,4)+Fraction(i-split,3)
            rows.append(dict(i=i,chars=[a,z],text=w,time=AL.span(start,start+Fraction(1,3))))
        words=dict(format='narration-words-1',version=1,text_sha256=W.sha(b['text']),audio_sha256=W.sha(b['audio']),audio_duration=6,words=rows)
        b['words']=raw(words);b['scope']=raw(dict(format='narration-source-scope-1',version=1,source_ids=units))
        shots=[]
        for i,(a,z) in enumerate([(0,split),(split,len(tokens))]):
            bid=p['beats'][i]['id'];shots.append(dict(id=bid,source_ids=[units[i]],word_range=[a,z],shots=[dict(id='take-'+str(i+1),source_ids=[units[i]],word_range=[a,z],fixed_silence=None)]))
        gaps=[]
        for i,(a,z,uid) in enumerate([(Fraction(0),Fraction(1,4),[units[0]]),(Fraction(9,4),Fraction(13,4),units),(Fraction(17,4),Fraction(6),[units[1]])]):
            gaps.append(dict(id='gap:'+str([0,6,9][i]),time=AL.span(a,z),kind='hold',intent='Maintain visual continuity',source_ids=uid))
        b['plan']=raw(dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':W.sha(b[k]) for k in ('text','audio','words','scope')},beats=shots,silences=gaps))
        def reg(i,kind,data,parents=()):
            f=D1/(i+'.bin');f.write_bytes(data);m.register(i,kind,f.name,parents=parents)
        reg('raw','data',text.encode());reg('source','story-source',raw(s),['raw']);reg('reader','story-reading',raw(rd),['source']);reg('original','plan-2',schema.canon(p).encode(),['source','reader'])
        for k,v in b.items():reg(k,R.T.AUDIO if k=='audio' else 'data',v)
        reg('nset','narration',raw(dict(format='narration-set-1',**{k:W.sha(v) for k,v in b.items()})),list(b))
        m.source('synthetic data only',True,self.signers['owner'],'not actual speech')
        self.args=('nset','original','source','reader')
        self.addCleanup(patch.stopall)
        patch.object(AL,'wav_duration',return_value=Fraction(6)).start()
        patch.object(R,'pcm_proof',return_value=dict(raw_sha256=W.sha(b['audio']),pcm_sha256='9'*64,channels=1,rate=48000,width=2,samples_per_channel=288000,duration=[6,1])).start()
        self.base,al,_,_,_,*_=R.scope(m,*self.args)
        self.review=dict(word_observations=[dict(scope=x,decision='WORDS_AND_TIME_CONFIRMED',observed='Synthetic independent word observation') for x in self.base['words']],gap_observations=[dict(scope=x,decision='NO_UNTRANSCRIBED_SPEECH',observed='Synthetic independent gap observation') for x in self.base['gaps']],claims=[],source_dispositions=[])
        for a,z,u in [(0,6,units[0]),(6,9,units[1])]:
            ids=[x['id'] for x in self.base['source_tasks'] if x['unit']==u]
            self.review['claims'].append(dict(word_range=[a,z],text=text[tokens[a][0]:tokens[z-1][1]],decision='SUPPORTED_ASSERTION',task_ids=ids,observed='Synthetic exact source claim review'))
        self.review['source_dispositions']=[dict(task_id=x['id'],decision='NARRATED',word_range=[0,6] if x['unit']==units[0] else [6,9],shot_id=None,observed='Synthetic source disposition review') for x in self.base['source_tasks']]
    def sign(self,who='reviewer'):
        e=R.row(self.m,*self.args,self.review)
        self.m.record('nset',R.GATE,'PASS',[e],rule_version=R.RULES,by=self.signers[who])
        return e
    def test_signed_control(self):
        self.assertIsNone(R.verify(self.m,'nset'))
        from gates import voice
        from types import SimpleNamespace
        self.addCleanup(patch.stopall)
        patch.object(voice.AL,'wav_duration',return_value=Fraction(6)).start()
        ctx=SimpleNamespace(m=self.m,id='nset',file=self.m.file('nset'))
        self.assertEqual([x['verdict'] for x in voice.timing(ctx) if x['rule']=='NAR-03'],['NEEDS REVIEW'])
        e=self.sign();self.assertEqual(R.verify(self.m,'nset'),e)
        self.assertEqual([x['verdict'] for x in voice.timing(ctx) if x['rule']=='NAR-03'],['PASS'])
        d=R.derive(self.m,*self.args);self.assertEqual(d['format'],R.FORMAT);self.assertEqual(d['visual_carry'],[])
        from types import SimpleNamespace
        f=self.m.root/'reviewed.json';f.write_bytes(raw(d))
        self.m.register('timing',R.KIND,f.name,parents=[x['id'] for x in d['inputs'].values()])
        ctx=SimpleNamespace(m=self.m,id='timing',file=f)
        self.assertEqual(R.gate(ctx)[0]['verdict'],'PASS')
        f.write_bytes(raw({**d,'authority':'RELEASE'}))
        self.assertEqual(R.gate(ctx)[0]['verdict'],'FAIL')
    def test_owner_not_reviewer(self):
        self.sign('owner')
        with self.assertRaisesRegex(ValueError,'independent reviewer'):R.verify(self.m,'nset')
    def test_reject_missing_and_wrong_claim(self):
        for mutate in (lambda r:r['word_observations'].pop(),lambda r:r['gap_observations'].pop(),lambda r:r['claims'][0].update(text='unspoken claim'),lambda r:r['claims'][0]['task_ids'].append(r['claims'][1]['task_ids'][0]),lambda r:r['source_dispositions'].pop()):
            q=copy.deepcopy(self.review);mutate(q)
            with self.assertRaises(ValueError):R.row(self.m,*self.args,q)
    def test_changed_original_bytes(self):
        self.sign();self.m.file('audio').write_bytes(b'changed inert data')
        with self.assertRaises(ValueError):R.verify(self.m,'nset')
if __name__=='__main__':unittest.main(verbosity=2)
