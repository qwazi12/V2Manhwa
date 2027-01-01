"""Exact source dialogue/nonverbal obligations and actual source-native checks.
Temporary reviewer keys and inert metadata placeholders only; no audio/codec,
art or provider invocation. Independent source-reader controls are disposable.
"""
import copy,json,os,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from motion import source_performance as SP,narrator_disposition as ND,layout as L,stage as ST,worker as W
from plan import story,planner,schema as X,readings as RD
from finish import production_cels as PC
from f5_generality import contract
from f6_motion import S,numeric_skeleton
import tempfile
def intent(mode='narrator_only',narration='spoken'):
    return dict(format='audio-intent-1',narration=narration,effects=True,reason='exact disposable original source intent',source_speech=mode)
def source(text):
    s=story.text_source(text);r=story.OfflineReader().read(s);p=planner.make(s,reading=r,delivery_rates=(24,48,60));return s,r,p
CASES=('In a shop, a clerk waits and says "Hello" to a customer. The customer nods.',
       'In a station, a guard shouts "Stop" to a courier. The courier looks at the guard.')
class Tests(unittest.TestCase):
    def test_two_unrelated_source_roles_and_modes(self):
        for text,who,target,verb in zip(CASES,('clerk','guard'),('customer','courier'),('nod','look')):
            s,r,p=source(text);self.assertFalse(p['unresolved'])
            d=SP.obligations(p,s,r,intent());a,b=d['events'];self.assertEqual((a['actor'],a['source_addressees']), (who,[target]));self.assertEqual(b['actor'],target);self.assertEqual(b['verb'],verb);self.assertEqual(a['reactions'][0]['response'],b['action']);self.assertEqual(a['reactions'][0]['response_f'],b['frame_window']);self.assertEqual(a['reactions'][0]['response_authority'],'EXACT_SOURCE');self.assertFalse(a['no_diegetic_lip_authorized'])
            for m,n in [('diegetic_dialogue','spoken'),('silent_source','wordless'),(None,'spoken')]:
                x=SP.obligations(p,s,r,intent(m,n));self.assertFalse(x['events'][0]['no_diegetic_lip_authorized'])
                self.assertEqual(x['events'][1]['source_treatment'],'NONVERBAL_SOURCE_BODY_EXPRESSION_REQUIRED_NO_DIEGETIC_LIP_INFERRED')
            self.assertFalse(d['physical_motion_approved']);self.assertFalse(d['audio_approved']);self.assertFalse(d['production_release'])
        s,r,p=source('In a hall, a guard listens to a messenger. The messenger says "Go" to the guard.')
        d=SP.obligations(p,s,r,intent('diegetic_dialogue'));self.assertEqual(d['events'][0]['source_treatment'],'NONVERBAL_LISTENING_REQUIRES_ACTUAL_TIMED_PERCEPTION_AND_BODY_NO_FAKE_GAZE');self.assertTrue(d['source_holds'])
    def test_source_recipient_and_reaction_reseal_refused(self):
        s,r,p=source(CASES[0]);speech=next(a['id'] for a in p['actions'] if a['verb']=='speak')
        def a(x):return next(v for v in x['actions'] if v['id']==speech)
        faults=[lambda x:a(x).update(target='clerk'),lambda x:a(x).update(words='Goodbye'),lambda x:a(x).update(recipient='clerk'),lambda x:x['reactions'].clear(),lambda x:x['reactions'][0].update(actor='clerk'),lambda x:x['reactions'][0].update(by=speech),lambda x:x['reader']['events'][1].update(target='clerk')]
        for f in faults:
            q=copy.deepcopy(p);f(q);q=X.seal(q)
            with self.assertRaises(Exception):SP.obligations(q,s,r,intent())
    def test_actual_native_narrator_scope_and_faults(self):
        from narrator_body import fixture_record
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();paths={k:numeric_skeleton(root,k) for k in ('small','tall')}
            case=dict(text=CASES[0],actors={'clerk':('small',-1,0,75),'customer':('tall',1,1,240)},props={})
            s,r,p=source(case['text']);raw,ct,ss=contract(p,case,paths);nd=fixture_record(p,raw);nraw=ND.canon(nd)
            d=SP.obligations(p,s,r,intent());rows=SP.apply_treatment(d,p,nd);self.assertFalse(rows[0]['no_diegetic_lip_authorized']);self.assertIn('CANDIDATE',rows[0]['source_treatment'])
            layout=L.generate(raw,ct,ss,narrator_disposition=nraw)['layout'];stage=ST.from_plan(p,layout,narrator_disposition=nraw)
            self.assertFalse(ST.problems(stage));m,c,why=S.solve_bundle(stage,paths,width=160,height=120);self.assertIsNotNone(m,why)
            result=SP.native_proof(d,p,stage,m,rows,nd);self.assertEqual(result[0]['native_i'],[v*10 for v in result[0]['frame_window']]);self.assertTrue(result[0]['native_state_recorded']);self.assertTrue(result[1]['native_state_recorded']);self.assertFalse(result[0]['no_diegetic_lip_authorized'])
            for change in (lambda q:next(v for v in q['requests'] if v['verb']=='narrator_recount').update(target={'person':'clerk'}),lambda q:next(v for v in q['requests'] if v['verb']=='narrator_recount').update(recipient='clerk'),lambda q:next(v for v in q['requests'] if v['verb']=='nod').update(i=[0,1])):
                z=copy.deepcopy(stage);change(z);mm=copy.deepcopy(m);mm['parents']['stage']=SP.sha(z)
                with self.assertRaises(Exception):SP.native_proof(d,p,z,mm,rows,nd)
            bad=copy.deepcopy(m);bad['samples'][result[0]['native_i'][0]]['actors'].pop('customer')
            with self.assertRaises(Exception):SP.native_proof(d,p,stage,bad,rows,nd)
            # Separate source diegetic obligation is not cleared by narrator
            # candidate. Current metric source path explicitly refuses
            # unreviewed diegetic speech instead of synthesizing idle.
            die=SP.obligations(p,s,r,intent('diegetic_dialogue'))
            with self.assertRaises(Exception):SP.apply_treatment(die,p,nd)
            with self.assertRaises(L.ReviewRequired):L.generate(raw,ct,ss)
            # Actual unrelated nonverbal native data with no speech: exact
            # nod request and source addressee, no invented lip requirement.
            text='In a station, a courier nods to a guard.'
            cs=dict(text=text,actors={'courier':('small',-1,0,45),'guard':('tall',1,1,225)},props={})
            s,r,p=source(text);pb,ct,ss=contract(p,cs,paths);lo=L.generate(pb,ct,ss)['layout'];st=ST.from_plan(p,lo);m2,c2,why=S.solve_bundle(st,paths,width=160,height=120);self.assertIsNotNone(m2,why)
            n=SP.obligations(p,s,r,intent(None,'wordless'));proof=SP.native_proof(n,p,st,m2,SP.apply_treatment(n,p));self.assertEqual(proof[0]['source_addressees'],['guard']);self.assertTrue(proof[0]['native_state_recorded']);self.assertFalse(proof[0]['no_diegetic_lip_authorized'])
    def test_current_signed_narrator_source_witness_not_owner_or_stale(self):
        from narrator_body_review import Tests as BodyFixture
        from narration import source_review as SR
        from gateset import Ctx
        import gateset as GS,policy as PL
        f=BodyFixture();f.setUp();self.addCleanup(f.doCleanups)
        m=f.m;e=ND.body_review_row(m,**f.args);m.record('body',ND.GATE,'PASS',[e],rule_version=ND.RULES,by=f.keys['reviewer'])
        d=ND.prepare_registered(m,**f.args);raw=ND.canon(d);p=f.reg('disposition',ND.KIND,raw,[*f.body_parents,'body'],True)
        # Actual registered current machine gate replays both independent
        # signed witnesses. PCM structure is INERT fixture metadata only,
        # as explicitly patched by BodyFixture, never real audio.
        for i in ('timing','disposition'):
            verdict=GS.run_gates(m,i,PL.POLICY,Ctx(ROOT,{},m.file(i),m=m,id=i));self.assertNotIn('FAIL',verdict.values(),verdict)
        R={'plan-2':'accepted-plan','audio-intent':'intent','story-source':'source','story-reading':'reader'}
        rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
        self.assertEqual(SP.current_narrator(m,rec,'disposition',R),d)
        old=m.verdict('body',ND.GATE,ND.RULES);m.record('body',ND.GATE,'PASS',old['evidence'],rule_version=ND.RULES,by=f.keys['owner'])
        with self.assertRaises(Exception):SP.current_narrator(m,rec,'disposition',R)
        # Same exact source bytes with newer signed but changed review cannot
        # authorize old source/body disposition by its still-current fp.
        m.record('body',ND.GATE,'PASS',[e],rule_version=ND.RULES,by=f.keys['reviewer'])
        changed=copy.deepcopy(m.verdict('nset',SR.GATE,SR.RULES)['evidence']);changed[0]['witness']['review']['claims'][0]['observed']='Synthetic different independent source meaning review'
        m.record('nset',SR.GATE,'PASS',changed,rule_version=SR.RULES,by=f.keys['reviewer'])
        with self.assertRaises(Exception):SP.current_narrator(m,rec,'disposition',R)
    def test_actual_signed_source_requirement_stage(self):
        from source_profile_routes import Tests as SrcFixture,T as TT,attach_accountability
        from studio import source_normalization as SN,run as RUN
        from manifest import Manifest
        import manifest as MF,gateset as GS
        f=SrcFixture();f.setUp();self.addCleanup(f.doCleanups);p,ids=f.source_fixture();P=json.loads(p.read_bytes())
        text='A clerk waits in a shop. The clerk says "Hello" to a customer. The customer nods.'
        register=RD.new_register(text);raws=[]
        for x in ('a','b'):
            def ent(id,quote,what,name,u):return dict(id=x+id,type='entity',unit=u,quote=quote,what=what,name=name)
            records=[ent('place','a shop','place','shop','000_001'),ent('person','A clerk','person','clerk','000_001'),ent('other','a customer','person','customer','000_002'),dict(id=x+'wait',type='event',unit='000_001',quote='waits',actor=x+'person',verb='wait',places=[['in',x+'place']]),dict(id=x+'refp',type='reference',unit='000_002',quote='The clerk',means=[x+'person'],among=[x+'person']),dict(id=x+'talk',type='event',unit='000_002',quote='says "Hello"',actor=x+'person',target=x+'other',verb='speak',says='Hello',places=[['to',x+'other']]),dict(id=x+'ref',type='reference',unit='000_003',quote='The customer',means=[x+'other'],among=[x+'other']),dict(id=x+'nod',type='event',unit='000_003',quote='nods',actor=x+'other',verb='nod')]
            d=dict(format=RD.FORMAT,reader='reader-'+x,kind='person',recorded_as='live',made_at=TT,source_sha256=W.sha(text.encode()),records=records);raw=W.canon(d);RD.register(register,raw,text,TT);raws.append(raw)
        comparison=RD.compare(text,raws,register);self.assertFalse(comparison['reading']['unresolved']);plan=planner.make(story.text_source(text,'typed story'),reading=comparison['reading'],delivery_rates=(24,48,60))
        review=RD.review(plan,f.people['reviewer'],'Disposable exact independent source performance comprehension')
        inputs={'source':text.encode(),'first':raws[0],'second':raws[1],'register':W.canon(register),'review':W.canon(review)}
        for st in P['stages']:
            if st['id'] in inputs:
                path=Path(st['files'][0]);raw=inputs[st['id']];path.write_bytes(raw);st['assets'][str(path)]['sha256']=W.sha(raw)
        af=f.home/'audio-intent.json';af.write_bytes(W.canon(intent()));aid='audio-intent:audio-intent'
        P['stages'].append(dict(id='intent',department='planning',kind='audio-intent',files=[str(af)],assets={str(af):{'sha256':W.sha(af.read_bytes()),'is':'disposable source treatment choice metadata only'}}))
        P['stages'].append(dict(id='plan',department='planning',needs=['source','first','second','register','review','source-normalization','reading-normalization'],inputs=[ids['source'],SN.SOURCE,SN.READING,*[ids[i] for i in ('first','second','register','review')]],run=['{py}','studio/source_normalization.py','compile-plan'],makes=[dict(id='plan',kind='plan-2',path='plan.json')]))
        selected=['plan',SN.SOURCE,SN.READING,aid];o=SP.declaration(SP.KIND,'performance');t=SP.declaration(SP.TREAT,'treatment')
        P['stages'].append(dict(id='performance-stage',department='planning',needs=['plan','source-normalization','reading-normalization','intent'],run=['{py}',SP.WORKER,SP.KIND],inputs=selected,makes=[o],diagnostic=False))
        P['stages'].append(dict(id='treatment-stage',department='motion',needs=['plan','source-normalization','reading-normalization','intent','performance-stage'],run=['{py}',SP.WORKER,SP.TREAT],inputs=[*selected,'performance'],makes=[t],diagnostic=True))
        p.write_bytes(W.canon(P));out=f.home/'out'
        with patch.object(MF.SG,'TRUST',Path(f.trust)):
            RUN.run(p,out,quiet=True);m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);self.assertNotIn('plan',m.d['artifacts']);attach_accountability(p,m,f.people);P=json.loads(p.read_bytes());m.source(P['source']['origin'],True,by=f.people['owner']);r,_=RUN.run(p,out,quiet=True)
        m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust)
        from policy import POLICY
        states={v['stage']:v for v in r['stages']};self.assertIn('plan',m.d['artifacts'],states)
        v=m.verdict('plan','plan',POLICY['gates']['plan-2']['plan']);self.assertIsNotNone(v)
        reviews=[(x['rule'],x['entity'],x.get('observed')) for x in v['evidence'] if x['verdict']=='NEEDS REVIEW']
        print('actual source performance plan',v['verdict'],reviews,flush=True);self.assertEqual(v['verdict'],'PASS',reviews)
        self.assertFalse(m.d['artifacts']['plan']['draft'])
        print('actual composed performance stages',[(k, states[k]) for k in ('performance-stage','treatment-stage')],flush=True)
        for k in ('performance-stage','treatment-stage'):
            self.assertIn(states[k]['state'],('RAN','CURRENT'),states[k])
        raw=m.file('performance').read_bytes();d=json.loads(raw);self.assertEqual(d['obligations']['events'][0]['source_addressees'],['aother']);self.assertEqual(d['obligations']['events'][0]['reactions'][0]['response_verb'],'nod')
        rows=m.verdict('treatment','source-treatment',SP.T_RULES)['evidence'];self.assertEqual({r['rule']:r['verdict'] for r in rows},{'SPT-01':'PASS','SPT-02':'NEEDS REVIEW'},rows)
        self.assertTrue(m.d['artifacts']['treatment']['draft']);self.assertFalse(json.loads(m.file('treatment').read_bytes())['source_only_no_lip_policy'])
        for label,pa,guards in [('omit-source',[i for i in selected if i!=SN.SOURCE]+['performance'],[]),('guard-source',[i for i in selected if i!=SN.SOURCE]+['performance'],[SN.SOURCE])]:
            q=out/(label+'.json');q.write_bytes(m.file('treatment').read_bytes());m.register(label,SP.TREAT,q.name,parents=pa,guard_parents=guards,draft=True)
            self.assertEqual(GS.run_gates(m,label,POLICY,GS.Ctx(ROOT,P,q,m=m,id=label))['source-treatment'],'FAIL')
        # Guard-only source reading cannot provide the independent exact role.
        bad=m.root/'wrong-performance.json';bad.write_bytes(raw);m.register('wrong-performance',SP.KIND,bad.name,parents=[i for i in selected if i!=SN.READING],guard_parents=[SN.READING],draft=False)
        self.assertEqual(SP.gate(GS.Ctx(ROOT,P,bad,m=m,id='wrong-performance'))[0]['verdict'],'FAIL')
        forged=copy.deepcopy(d);forged['obligations']['events'][0]['no_diegetic_lip_authorized']=True;bad=m.root/'fake-performance.json';bad.write_bytes(W.canon(forged)+b'\n');m.register('fake-performance',SP.KIND,bad.name,parents=selected,draft=False)
        self.assertEqual(SP.gate(GS.Ctx(ROOT,P,bad,m=m,id='fake-performance'))[0]['verdict'],'FAIL')

if __name__=='__main__':unittest.main(verbosity=2)
