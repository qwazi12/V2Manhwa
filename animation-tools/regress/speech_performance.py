"""Exact supplied speech fixture with inert PCM placeholder and disposable
reviewer keys, native numerical source plan, no media/voice/codec/provider."""
import sys,copy,tempfile,unittest
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import speech_performance as SP,shot_plan as SH,performance_exposure as PE,xsheet as XS
from narration import source_review as SR,align as AL
from plan import planner,story,schema
from motion import worker as W,layout as L
from manifest import Manifest
from keys import make
from f6_motion import numeric_skeleton,S,ST
from f5_generality import contract
def raw(x):return W.canon(x)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();d=Path(cls.tmp.name).resolve();cls.paths={k:numeric_skeleton(d,k) for k in ('small','tall')}
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);home=Path(t.name).resolve();d=home/'project';d.mkdir()
        trust,self.keys=make(home/'test-keys',{'owner':'owner','reviewer':'reviewer'});m=Manifest(d/'manifest.json','speech-fixture',trust=trust);self.m=m
        text='In a shop, a clerk says "Hello" to a customer.';s=story.text_source(text);rd=story.OfflineReader().read(s);p=planner.make(s,reading=rd)
        self.p=p;event=SP.roster(p)[0];self.event=event;u=event['unit'];sid=event['shot'];word='Hello';b=dict(text=word.encode(),audio=b'INERT_SUPPLIED_VOICE_REFERENCE_ONLY')
        b['words']=raw(dict(format='narration-words-1',version=1,text_sha256=W.sha(b['text']),audio_sha256=W.sha(b['audio']),audio_duration=2,words=[dict(i=0,chars=[0,5],text=word,time=AL.span(Fraction(1,4),Fraction(3,4)))]))
        b['scope']=raw(dict(format='narration-source-scope-1',version=1,source_ids=[u]))
        b['plan']=raw(dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':W.sha(b[k]) for k in ('text','audio','words','scope')},beats=[dict(id=p['beats'][0]['id'],source_ids=[u],word_range=[0,1],shots=[dict(id=sid,source_ids=[u],word_range=[0,1],fixed_silence=None)])],silences=[dict(id='gap:'+str(i),time=AL.span(a,z),kind='hold',intent='Maintain source visual continuity',source_ids=[u]) for i,(a,z) in enumerate([(0,Fraction(1,4)),(Fraction(3,4),2)])]))
        def reg(i,k,v,parents=(),draft=False):
            f=d/(i+'.json');f.write_bytes(v if type(v) is bytes else raw(v));m.register(i,k,f.name,parents=parents,draft=draft);return f
        self.reg=reg;reg('raw','data',text.encode());reg('source','story-source',s,['raw']);reg('reader','story-reading',rd,['source']);reg('original','plan-2',schema.canon(p).encode(),['source','reader'])
        for k,v in b.items():reg(k,SR.T.AUDIO if k=='audio' else 'data',v)
        reg('nset','narration',dict(format='narration-set-1',**{k:W.sha(v) for k,v in b.items()}),list(b))
        m.source('original fixture metadata',True,self.keys['owner'])
        self.addCleanup(patch.stopall);patch.object(AL,'wav_duration',return_value=Fraction(2)).start();patch.object(SR,'pcm_proof',return_value=dict(raw_sha256=W.sha(b['audio']),pcm_sha256='a'*64,channels=1,rate=48000,width=2,samples_per_channel=96000,duration=[2,1])).start()
        self.args=('nset','original','source','reader');base,al,*_=SR.scope(m,*self.args);self.base=base;self.al=al
        eid='event:'+event['event'];self.review=dict(word_observations=[dict(scope=x,decision='WORDS_AND_TIME_CONFIRMED',observed='Synthetic supplied word observation') for x in base['words']],gap_observations=[dict(scope=x,decision='NO_UNTRANSCRIBED_SPEECH',observed='Synthetic gap observation') for x in base['gaps']],claims=[dict(word_range=[0,1],text=word,decision='SUPPORTED_ASSERTION',task_ids=[eid],observed='Synthetic exact source event claim')],source_dispositions=[dict(task_id=x['id'],decision='NARRATED' if x['id']==eid else 'VISUAL_CARRY_REQUIRED',word_range=[0,1] if x['id']==eid else None,shot_id=None if x['id']==eid else sid,observed='Synthetic reviewed source disposition') for x in base['source_tasks']])
        self.diegetic=dict(**self.review,diegetic=[dict(event=event['event'],actor=event['actor'],word_range=[0,1],observed='Synthetic independently observed exact actor voice role',phones=[dict(word=0,phone=phone,samples=[12000+i*6000,12000+(i+1)*6000],viseme=v,observed='Synthetic independently measured phone span') for i,(phone,v) in enumerate([('HH','C'),('AH0','AI'),('L','L'),('OW1','O')])])])
    def sign(self,review):
        e=SR.row(self.m,*self.args,review);self.m.record('nset',SR.GATE,'PASS',[e],rule_version=SR.RULES,by=self.keys['reviewer']);return SR.derive(self.m,*self.args)
    def build(self,review,mode):
        intent=dict(format='audio-intent-1',narration='spoken',effects=True,reason='Explicit original speech treatment fixture',source_speech=mode);self.reg('intent','audio-intent',intent)
        self.m.source('original fixture metadata including explicit speech intent',True,self.keys['owner'])
        ret=self.sign(review);p=ret['plan'];self.reg('timing',SR.KIND,ret,[x['id'] for x in ret['inputs'].values()]);self.reg('plan-accepted','plan-2',p,['source','reader','timing'])
        case=dict(text=p['source']['units'][0]['text'],actors={'clerk':('small',-1,0,75),'customer':('tall',1,1,240)},props={})
        pb,ct,ss=contract(p,case,self.paths)
        # Existing real source-to-layout route currently refuses source
        # speak. Do not mutate its action to idle to create a fake solve.
        with self.assertRaisesRegex(ValueError,'unsupported action/body.*speak'):L.generate(pb,ct,ss)
        # Explicit synthetic native lifecycle/clock control for the
        # independent speech metadata contract only; no body solve or art.
        term=self.al['samples_n']-1;actors=[a['id'] for a in p['characters']]
        st=dict(format='stage-1',source=dict(plan_sha256=p['plan_sha256']),shots=[dict(id=s['id'],i=[x*10 for x in s['f']]) for s in p['shots']])
        m=dict(format='motion-3',hz=240,samples_n=term+1,parents=dict(stage=W.sha(W.canon(st))),presence={a:[dict(i=[0,term],state='present')] for a in actors},samples=[dict(i=i,actors={a:{} for a in actors}) for i in range(term+1)])
        cam=None;self.reg('stage','stage',st,['plan-accepted']);self.reg('motion','motion',m,['stage'])
        return p,st,m,cam,intent
    def test_actual_source_diagnostic(self):
        p,st,m,cam,intent=self.build(self.diegetic,'diegetic_dialogue')
        ids=['plan-accepted','stage','motion','intent','nset'];out=SP.derive_registered(self.m,ids)
        self.assertTrue(out['tracks'],out);self.assertFalse(out['audio_authorized']);self.assertFalse(out['production_eligible'])
        rows=next(iter(out['tracks'].values()));self.assertEqual({r['actor'] for r in rows},{'clerk'});self.assertEqual({r['viseme'] for r in rows},{'C','AI','L','O'})
        from gateset import Ctx
        path=self.reg('speech','speech-performance-draft',out,ids,True);r=SP.gate(Ctx(ROOT,{},path,m=self.m,id='speech'))
        self.assertEqual([x['verdict'] for x in r],['PASS','NEEDS REVIEW'])
        # Regression/run.py is an older executable numeric regression.
        # Pin the actual studio runner entry, never resolve it from a
        # mutable regression import path (fixture modules insert sys.path).
        import importlib.util
        entry=ROOT/'studio/run.py';spec=importlib.util.spec_from_file_location('run',entry)
        RUN=sys.modules.get('run')
        if RUN is None or Path(RUN.__file__).resolve()!=entry:
            RUN=importlib.util.module_from_spec(spec);sys.modules['run']=RUN;spec.loader.exec_module(RUN)
        import gateset as GS,policy as PL
        from studio import department_graph as DG
        result=GS.run_gates(self.m,'speech',PL.POLICY,Ctx(ROOT,{},path,m=self.m,id='speech'))
        self.assertEqual(result['speech-performance'],'NEEDS REVIEW')
        worker,dept,makes=DG.declaration('speech-performance','speech',{'output_id':'speech'})
        stage=dict(id='speech',department=dept,run=['{py}',worker,'speech-performance'],inputs=ids,makes=makes,diagnostic=True)
        self.assertEqual(RUN.coordinator_mode(stage),'speech-performance');self.assertFalse(RUN.media_stage(stage))
        bad=copy.deepcopy(m);bad['samples'][80]['actors'].pop('clerk')
        blocked=SP.native(p,bad,self.base,self.al,self.diegetic)
        self.assertFalse(blocked['tracks']);self.assertTrue(any('presence' in r['reason'] for r in blocked['holds']))
        with self.assertRaises(ValueError):SH.derive(p,st,m,intent,aligned=self.al)
    def test_wrong_phone_actor_timing(self):
        for mutate in (lambda r:r['diegetic'][0].update(actor='customer'),lambda r:r['diegetic'][0]['phones'][0].update(viseme='O'),lambda r:r['diegetic'][0]['phones'][0].update(samples=[12001,18000]),lambda r:r['diegetic'][0]['phones'].pop(),lambda r:r['diegetic'][0].update(word_range=[0,2])):
            q=copy.deepcopy(self.diegetic);mutate(q)
            with self.assertRaises(ValueError):SR.row(self.m,*self.args,q)
    def test_narrator_only(self):
        p,st,m,cam,intent=self.build(self.review,'narrator_only');sh=SH.derive(p,st,m,intent,aligned=self.al)
        self.assertFalse(sh['dialogue']);self.assertEqual(sh['source_speech']['mouth'],'NO_DIEGETIC_LIP_SYNC')
        # Independent actual shot gate replay of the signed source scope;
        # motion remains synthetic and upstream production gates not approved.
        from gateset import Ctx
        ids=['plan-accepted','stage','motion','intent','nset',*SR.T.ROLES]
        E={i:dict(path=str(self.m.file(i)),kind=self.m.d['artifacts'][i]['kind'],version=self.m.d['artifacts'][i]['version'],fingerprint=self.m.d['artifacts'][i]['fp'],sha256=self.m.d['artifacts'][i]['sha256'],parents=self.m.d['artifacts'][i]['parents'],draws=None,draft=False) for i in ids}
        doc,_=SH.compile_entries(E,dict(plan='plan-accepted',stage='stage',motion='motion',intent='intent'),'nset')
        path=self.reg('shots','shot-plan',doc,ids)
        self.assertTrue(all(r['verdict']=='PASS' for r in SH.gate(Ctx(ROOT,{},path,m=self.m,id='shots'))))
        # Actual unrelated numerical source->face fixture with narrator-only
        # metadata, no voice bytes. Verify expression intact, no mouth sync.
        from f5_performance_exposure import fixture,CASES,compile as face_compile
        import json
        data,packs=fixture(CASES[0],self.paths);sourceplan=json.loads(data['plan']);source_shots=json.loads(data['shots']);source_shots['narration']=[dict(id='narration:fixture',text='A narrator recounts the scene.',i=source_shots['shots'][0]['i'])]
        source_shots['source_speech']=SP.treatment(sourceplan,{'source_speech':'narrator_only','narration':'spoken'})
        data['shots']=PE.canon(source_shots);data['xsheet']=PE.canon(XS.build(json.loads(data['motion']),source_shots,motion_sha=PE.digest(data['motion'])))
        pe,_=face_compile(data,packs)
        self.assertTrue(all(r['mouth_policy']=='NO_DIEGETIC_LIP_SYNC_KEEP_SOURCE_EXPRESSION' for track in pe['tracks'].values() for r in track))
        self.assertTrue(any(d['role']=='relief' for rows in pe['drawings'].values() for d in rows))
        disposition=SP.reviewed_narrator(self.m,'plan-accepted','intent','nset');self.assertEqual(disposition['events'][0]['body_authority'],'NONE');self.assertEqual(disposition['events'][0]['reviewed_source_disposition']['decision'],'NARRATED')
        d=SP.derive_registered(self.m,['plan-accepted','stage','motion','intent','nset']);self.assertEqual(d['authority'],'NARRATOR_ONLY_NO_LIP_SYNC');self.assertFalse(d['tracks'])
        with self.assertRaises(ValueError):SH.derive(p,st,m,{k:v for k,v in intent.items() if k!='source_speech'},aligned=self.al)
if __name__=='__main__':unittest.main(verbosity=2)
