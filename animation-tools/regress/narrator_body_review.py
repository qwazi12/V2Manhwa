"""Actual independent disposable reviewer body signature and exact source
narrator scope, inert byte placeholders only; no media codec or synthesis.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import speech_performance as SP
from narration import source_review as SR,align as AL
from plan import planner,story,schema
from motion import worker as W,narrator_disposition as ND,layout as L,stage as ST
from manifest import Manifest
from keys import make
from f5_generality import contract
from f6_motion import numeric_skeleton,S
from narrator_body import fixture_record
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);home=Path(t.name).resolve();d=home/'project';d.mkdir()
        trust,keys=make(home/'keys',{'owner':'owner','reviewer':'reviewer'});self.keys=keys;m=Manifest(d/'manifest.json','body-review-fixture',trust=trust);self.m=m
        text='In a shop, a clerk waits and says "Hello" to a customer.'
        s=story.text_source(text);rd=story.OfflineReader().read(s);p=planner.make(s,reading=rd)
        event=SP.roster(p)[0];u=event['unit'];sid=event['shot'];word='Hello'
        raw=W.canon
        b=dict(text=word.encode(),audio=b'INERT_METADATA_PLACEHOLDER_NOT_RECORDING')
        b['words']=raw(dict(format='narration-words-1',version=1,text_sha256=W.sha(b['text']),audio_sha256=W.sha(b['audio']),audio_duration=3,words=[dict(i=0,chars=[0,5],text=word,time=AL.span(Fraction(1,4),Fraction(3,4)))]))
        b['scope']=raw(dict(format='narration-source-scope-1',version=1,source_ids=[u]))
        b['plan']=raw(dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':W.sha(b[k]) for k in ('text','audio','words','scope')},beats=[dict(id=p['beats'][0]['id'],source_ids=[u],word_range=[0,1],shots=[dict(id=sid,source_ids=[u],word_range=[0,1],fixed_silence=None)])],silences=[dict(id='gap:'+str(i),time=AL.span(a,z),kind='hold',intent='Maintain exact source visual continuity',source_ids=[u]) for i,(a,z) in enumerate([(0,Fraction(1,4)),(Fraction(3,4),3)])]))
        def reg(i,k,v,parents=(),draft=False):
            f=d/(i+'.json');f.write_bytes(v if type(v) is bytes else raw(v));m.register(i,k,f.name,parents=parents,draft=draft);return f
        self.reg=reg;reg('raw','data',text.encode());reg('source','story-source',s,['raw']);reg('reader','story-reading',rd,['source']);reg('original','plan-2',schema.canon(p).encode(),['source','reader'])
        for k,v in b.items():reg(k,SR.T.AUDIO if k=='audio' else 'data',v)
        reg('nset','narration',dict(format='narration-set-1',**{k:W.sha(v) for k,v in b.items()}),list(b))
        reg('intent','audio-intent',dict(format='audio-intent-1',narration='spoken',effects=True,reason='Synthetic exact independent narrator source treatment',source_speech='narrator_only'))
        m.source('synthetic source and inert word metadata fixture',True,keys['owner'])
        self.addCleanup(patch.stopall);patch.object(AL,'wav_duration',return_value=Fraction(3)).start();patch.object(SR,'pcm_proof',return_value=dict(raw_sha256=W.sha(b['audio']),pcm_sha256='a'*64,channels=1,rate=48000,width=2,samples_per_channel=144000,duration=[3,1])).start()
        args=('nset','original','source','reader');base,al,*_=SR.scope(m,*args);eid='event:'+event['event']
        review=dict(word_observations=[dict(scope=x,decision='WORDS_AND_TIME_CONFIRMED',observed='Synthetic exact word/time observation') for x in base['words']],gap_observations=[dict(scope=x,decision='NO_UNTRANSCRIBED_SPEECH',observed='Synthetic gap observation') for x in base['gaps']],claims=[dict(word_range=[0,1],text=word,decision='SUPPORTED_ASSERTION',task_ids=[eid],observed='Synthetic reviewed source speech assertion')],source_dispositions=[dict(task_id=x['id'],decision='NARRATED' if x['id']==eid else 'VISUAL_CARRY_REQUIRED',word_range=[0,1] if x['id']==eid else None,shot_id=None if x['id']==eid else sid,observed='Synthetic independent source disposition') for x in base['source_tasks']])
        e=SR.row(m,*args,review);m.record('nset',SR.GATE,'PASS',[e],rule_version=SR.RULES,by=keys['reviewer'])
        ret=SR.derive(m,*args);self.p=ret['plan'];reg('timing',SR.KIND,ret,[x['id'] for x in ret['inputs'].values()]);reg('accepted-plan','plan-2',self.p,['source','reader','timing'])
        sp=SP.reviewed_narrator(m,'accepted-plan','intent','nset');self.plan_raw=m.file('accepted-plan').read_bytes()
        body=fixture_record(self.p,self.plan_raw)['body_review'];body['source_speech_sha256']=ND.sha(ND.canon(sp))
        self.body=body;self.body_parents=[q['id'] for q in sp['inputs'].values()];reg('body',ND.BODY,body,self.body_parents)
        self.args=dict(plan_id='accepted-plan',intent_id='intent',nset='nset',body_id='body')
        self.paths={k:numeric_skeleton(home,k) for k in ('small','tall')}
    def test_exact_independent_body_signature_then_actual_source_native(self):
        with self.assertRaisesRegex(ValueError,'missing/stale exact independent'):ND.prepare_registered(self.m,**self.args)
        e=ND.body_review_row(self.m,**self.args)
        self.m.record('body',ND.GATE,'PASS',[e],rule_version=ND.RULES,by=self.keys['owner'])
        with self.assertRaisesRegex(ValueError,'independent body review signature'):ND.prepare_registered(self.m,**self.args)
        self.m.record('body',ND.GATE,'PASS',[e],rule_version=ND.RULES,by=self.keys['reviewer'])
        d=ND.prepare_registered(self.m,**self.args);raw=ND.canon(d)
        self.assertTrue(ND.verify_registered(self.m,raw,**self.args));self.assertFalse(d['production_eligible'])
        self.assertEqual(ND.selected(self.m,[*self.body_parents,'body']),d)
        from gateset import Ctx
        path=self.reg('disposition',ND.KIND,raw,[*self.body_parents,'body'],True)
        f=ND.gate(Ctx(ROOT,{},path,m=self.m,id='disposition'))
        self.assertEqual([x['verdict'] for x in f],['PASS','NEEDS REVIEW'],f)
        with self.assertRaises(ValueError):ND.selected(self.m,[q for q in [*self.body_parents,'body'] if q!='timing'])
        case=dict(text=self.p['source']['units'][0]['text'],actors={'clerk':('small',-1,0,75),'customer':('tall',1,1,240)},props={})
        _,ct,ss=contract(self.p,case,self.paths);ct['plan_sha256']=W.sha(self.plan_raw)
        layout=L.generate(self.plan_raw,ct,ss,narrator_disposition=raw)['layout'];st=ST.from_plan(self.p,layout,narrator_disposition=raw)
        self.assertFalse(ST.problems(st));m,c,why=S.solve_bundle(st,self.paths,width=160,height=120);self.assertIsNotNone(m,why)
        self.assertTrue(any(x['action']=='narrator_recount' for x in m['state']['clerk']))
        # Actual typed component path replays selected disposition in both
        # the motion worker and the independent native gate; raw/guard-only
        # substitution and a foreign marker are refused.
        from studio import native_gates as NG,run as RUN
        from motion import worker as MW
        layout_full=L.generate(self.plan_raw,ct,ss,narrator_disposition=raw)
        f=self.reg('layout','metric-layout',layout_full,['accepted-plan','disposition'],True)
        A=self.m.d['artifacts']
        def entry(i):
            a=A[i]
            return dict(path=str(self.m.file(i)),kind=a['kind'],draft=a['draft'],draws=a.get('draws'),parents=a['parents'],fingerprint=a['fp'],sha256=a['sha256'],version=a['version'])
        E={i:entry(i) for i in ('accepted-plan','disposition','layout')}
        for name in ('living_continuity.py','narrator_disposition.py'):
            E['code-'+name]=dict(kind='code',path=str(ROOT/'motion'/name),draws=None)
        E['code-continuity']=dict(kind='code',path=str(ROOT/'plan'/'continuity_obligations.py'),draws=None)
        _,_,_,actual,_=MW.stage_data(E,'accepted-plan','layout',True)
        self.assertEqual(actual,st)
        for mutate in ('missing','wrong-kind','not-diagnostic'):
            q=copy.deepcopy(E)
            if mutate=='missing':del q['disposition']
            if mutate=='wrong-kind':q['disposition']['kind']='data'
            with self.assertRaises(ValueError):MW.stage_data(q,'accepted-plan','layout',mutate!='not-diagnostic')
        self.assertEqual(NG.narrator_input(Ctx(ROOT,{},f,m=self.m,id='layout'),self.p,self.m.file('accepted-plan'),layout_full['layout']),raw)
        dec=dict(id='result',kind=ND.KIND,path='narrator-disposition.json')
        # Candidate proposes only existing exact source body or cutaway.
        # No added raw source root and no reviewer approval can be inferred.
        candidate=ND.body_candidate(self.m,self.body_parents)
        self.reg('candidate-body',ND.BODY,candidate,self.body_parents)
        cand_args=dict(self.args,body_id='candidate-body')
        with self.assertRaises(ValueError):ND.prepare_registered(self.m,**cand_args)
        self.assertEqual(ND.body_review_row(self.m,**cand_args)['rule'],'NBD-01')
        c_cfg=dict(run=['{py}','motion/narrator_disposition.py','candidate'],inputs=self.body_parents,makes=[dict(id='candidate',kind=ND.BODY,path='narrator-body-review.json')])
        self.assertEqual(RUN.coordinator_mode(c_cfg),ND.BODY)
        with self.assertRaises(ValueError):RUN.coordinator_mode(dict(c_cfg,diagnostic=True))
        cfg=dict(run=['{py}','motion/narrator_disposition.py','build'],diagnostic=True,inputs=[*self.body_parents,'body'],makes=[dec])
        self.assertEqual(RUN.coordinator_mode(cfg),ND.KIND)
        for badcfg in (dict(cfg,diagnostic=False),dict(cfg,inputs=cfg['inputs'][:-1])):
            with self.assertRaises(ValueError):RUN.coordinator_mode(badcfg)
        # New legitimate body version invalidates old approval and derived
        # source record, without mutating any original source bytes.
        changed=copy.deepcopy(self.body);changed['events'][0]['reason']='New independent body direction not reviewed'
        old=self.m.file('body');original=old.read_bytes()
        fresh=old.parent/'body-revised.json';fresh.write_bytes(ND.canon(changed))
        self.m.register('body',ND.BODY,fresh.name,parents=self.body_parents)
        with self.assertRaises(ValueError):ND.verify_registered(self.m,raw,**self.args)
        self.assertEqual(old.read_bytes(),original)
if __name__=='__main__':unittest.main(verbosity=2)
