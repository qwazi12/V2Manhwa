"""Actual disposable enrolled reader commit/reveal, authorized original source.
No provider, real keys, actual independent reading session or media.
"""
import copy,datetime,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import reader_commit_reveal as RC,reader_work_orders as RO,source_normalization as SN,signer as SG
from plan import readings as RD
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
import keys
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.h=Path(t.name).resolve();self.trust,self.people=keys.make(self.h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'});self.h=self.h/'project';self.h.mkdir();self.m=Manifest(self.h/'manifest.json',project='reader-protocol',trust=self.trust);self.P={'name':self.m.project,'stages':[]};self.c=Ctx(ROOT,self.P,self.m.path,m=self.m,id=None);self.text='In a station, a clerk waits.'
        self.data('source',self.text.encode());self.data('roster',dict(format=RO.ROSTER,readers=[dict(principal='reader-a',kind='person'),dict(principal='reader-b',kind='person')]));src=SN.derive_source(SN._rows(self.m,['source']),'source');self.write('normalized',SN.SOURCE,src,['source']);self.authorize();d=RO.derive(self.c,self.m,SN._rows(self.m,['source','roster','normalized']),diagnostic=False);self.write('order',RO.KIND,d,['source','roster','normalized']);self.d=d;self.assertEqual(RO.gate(self.ctx('order'))[0]['verdict'],'PASS')
    def authorize(self):self.m.source('disposable exact authorized reader input roots',True,by=self.people['owner']);self.assertTrue(self.m.source_ok())
    def ctx(self,i):return Ctx(ROOT,self.P,self.m.file(i),m=self.m,id=i)
    def write(self,i,kind,v,parents=(),draft=False):
        p=self.h/(i+'.json');p.write_bytes(v if isinstance(v,bytes) else RC.raw_document(v));self.m.register(i,kind,p.name,parents=parents,draft=draft);return self.m.file(i)
    def data(self,i,v):return self.write(i,'data',v)
    def response(self,j,copy_records=False,made_at=None):
        p='a' if j['reader']=='reader-a' or copy_records else 'b';return W.canon(dict(format=RD.FORMAT,reader=j['reader'],kind=j['kind'],recorded_as='live',made_at=made_at or RC.now(),source_sha256=W.sha(self.text.encode()),records=[dict(id=p+'place',type='entity',unit='000_001',quote='a station',what='place',name='station'),dict(id=p+'actor',type='entity',unit='000_001',quote='a clerk',what='person',name='clerk'),dict(id=p+'event',type='event',unit='000_001',quote='waits',actor=p+'actor',verb='wait',places=[['in',p+'place']])]))
    def phase1(self,*,copy_records=False,raw_time=None):
        self.raws={j['id']:self.response(j,copy_records,raw_time) for j in self.d['jobs']};self.commits=[]
        for j in self.d['jobs']:
            b=RC.signing_commitment(self.c,self.m,'order',j['id'],W.sha(self.raws[j['id']]));self.commits.append(RC.sign_for_test_or_explicit_reader(b,self.people[j['reader']],'commitment'))
        for i,b in zip(('commit-a','commit-b'),self.commits):self.data(i,b)
        self.authorize();at=RC.now();ledger=dict(self.m.ledger());d=RC.commitment_set(self.c,self.m,'order',['commit-a','commit-b'],accepted_at=at,checked_at=RC.now(),ledger=ledger);self.write('pair',RC.COMMIT_SET,d,['order','commit-a','commit-b']);self.assertRaisesRegex(ValueError,'durably accepted',RC.signing_reveal,self.c,self.m,'pair',self.d['jobs'][0]['id']);self.assertEqual(RC.gate(self.ctx('pair'))[0]['verdict'],'PASS');self.m.keep_events();self.pair=d;return d
    def phase2(self,*,early=False):
        self.reveals=[]
        for j in self.d['jobs']:
            b=RC.signing_reveal(self.c,self.m,'pair',j['id']);s=self.people[j['reader']];self.reveals.append(RC.sign_for_test_or_explicit_reader(b,s,'reveal',at=self.pair['accepted_at'] if early else None))
        for i,b in zip(('reveal-a','reveal-b'),self.reveals):self.data(i,b)
        for i,j in zip(('response-a','response-b'),self.d['jobs']):self.data(i,self.raws[j['id']])
        self.authorize();self.at=RC.now()
    def accept(self,read=None):return RC.revealed_pair(self.c,self.m,'pair',['reveal-a','reveal-b'],['response-a','response-b'],accepted_at=self.at,checked_at=RC.now(),ledger=dict(self.m.ledger()),read_response=read)
    def test_actual_pair(self):
        self.phase1();self.assertNotIn('response-a',self.m.d['artifacts']);self.phase2();reads=[]
        def loader(i):reads.append(i);return self.m.file(i).read_bytes()
        d,reg,comp=self.accept(loader);self.assertEqual(reads,['response-a','response-b']);self.assertEqual([r['did'] for r in reg['entries']],['registered','registered','opened','opened']);self.assertEqual(len({r['file_sha256'] for r in reg['entries'][:2]}),2);self.assertEqual(comp['disagreements'],[]);self.assertFalse(d['semantic_approved']);self.assertFalse(d['blind_timing_proved']);self.assertFalse(d['production_release'])
        self.write('revealed',RC.REVEAL_SET,d,['pair','reveal-a','reveal-b','response-a','response-b']);self.assertEqual(RC.gate(self.ctx('revealed'))[0]['verdict'],'PASS');self.m.keep_events();self.write('register',RC.REGISTER_KIND,reg,['revealed']);self.write('comparison',RC.COMPARISON_KIND,comp,['revealed']);self.assertEqual(RC.gate(self.ctx('register'))[0]['verdict'],'PASS');self.assertEqual(RC.gate(self.ctx('comparison'))[0]['verdict'],'PASS')
        from studio import obligations as O
        pack=O.pack_from_run(self.m,self.P,ROOT);self.assertFalse({'pair','revealed','register','comparison'}&{x['id'] for x in pack['assets']});self.assertFalse(any(x.get('format') in (RC.RULES,RD.REGISTER,'readings-compared-1') for x in pack['story']))
        self.write('wrong-source-kind',RC.COMMIT_SET,dict(d,kind=RC.REVEAL_SET),['order','commit-a','commit-b']);pack=O.pack_from_run(self.m,self.P,ROOT);self.assertTrue(any(x['code']=='WRONG KIND' and x['about']=='wrong-source-kind' for x in pack['found']))
    def test_actual_accountable_protocol_reading_and_plan(self):
        from studio import reader_attestation as RA,plan_compilation as AP
        from plan import planner as PP,story
        self.phase1();self.phase2();d,reg,comp=self.accept();self.write('revealed',RC.REVEAL_SET,d,['pair','reveal-a','reveal-b','response-a','response-b']);self.assertEqual(RC.gate(self.ctx('revealed'))[0]['verdict'],'PASS');self.m.keep_events();self.write('register',RC.REGISTER_KIND,reg,['revealed']);self.write('comparison',RC.COMPARISON_KIND,comp,['revealed'])
        plan=PP.make(story.text_source(self.text,'typed story'),reading=comp['reading'],delivery_rates=(24,48,60));rev=RD.review(plan,self.people['reviewer'],'actual independent disposable reviewer over current exact reading comparison');self.data('review',rev);self.authorize();readers=['response-a','response-b'];binding=RC.binding(self.c,self.m,'order','revealed','register','comparison',readers);self.assertTrue(RC.protocol_required(self.m,'order',self.P));self.assertRaisesRegex(ValueError,'requires exact signed',RA.context,self.m,'source','register',readers,'review','order')
        att=RA.create(self.m,'source','register',readers,'review',[self.people['reader-a'],self.people['reader-b']],self.people['reviewer'],work_order='order',protocol=binding,ctx=self.c);self.data('attestation',att);self.authorize();self.assertTrue(RA.verify(self.m,att,'source','register',readers,'review',ledger={},work_order='order',protocol=binding,ctx=self.c))
        ids=['source','normalized','order',*readers,'review','attestation','revealed','register','comparison'];E=SN._rows(self.m,ids);src,R=SN._reading_proof(self.c,self.m,E,diagnostic=False);self.assertFalse(R['unresolved']);self.write('reading',SN.READING,R,ids);self.assertEqual([x['verdict'] for x in SN.reading_gate(self.ctx('reading'))],['PASS','PASS']);self.m.keep_events()
        self.P['fps']=[24,48,60];full=ids+['reading'];p=AP.derive(self.c,self.m,SN._rows(self.m,full),diagnostic=False);self.assertEqual(p['status'],'COMPLETE');self.write('compiled',AP.KIND,p,full);self.assertEqual(AP.gate(self.ctx('compiled'))[0]['verdict'],'PASS')
        # Dropping the matching typed protocol or substituting a raw-root copy
        # of the exact standard register is not a legitimate old route.
        self.data('legacy-reg-copy',reg);self.authorize();old=[i for i in ids if i not in ('revealed','register','comparison')]+['legacy-reg-copy'];self.assertRaisesRegex(ValueError,'must be directly selected',SN._reading_proof,self.c,self.m,SN._rows(self.m,old),diagnostic=False)
        self.assertRaises(ValueError,RA.verify,self.m,att,'source','register',readers,'review',ledger={},work_order='order',protocol=dict(binding,pair_sha256='0'*64),ctx=self.c)
        self.assertRaisesRegex(ValueError,'must be directly selected',SN._reading_proof,self.c,self.m,SN._rows(self.m,[i for i in ids if i!='comparison']),diagnostic=False)
    def test_coverage_bootstrap_only_exact_future_reading(self):
        import obligations as O
        detail='no list of what happens (reading-1, made from this story) is on record, so actions the plan drops would not be missed'
        row=O.problem('STORY NOT READ','story',detail);pack={'story':[{'format':'story-source-1'}]}
        self.assertTrue(O.bootstrap_reading_obligation(row,pack,'normalize-reading',['source','order']))
        self.assertFalse(O.bootstrap_reading_obligation(row,pack,'compile-plan',['source','order']))
        self.assertFalse(O.bootstrap_reading_obligation(row,pack,'normalize-reading',None))
        self.assertFalse(O.bootstrap_reading_obligation(dict(row,detail='a reading on record was made from another version of the story'),pack,'normalize-reading',['source']))
        self.assertFalse(O.bootstrap_reading_obligation(row,{'story':[{'format':'reading-1','unresolved':[1]}]},'normalize-reading',['source']))
    def test_native_gate_rejects_entirely_omitted_protocol(self):
        # Actual registered source, raw responses and legacy register, no
        # phase1/2 objects whatsoever. Source owner uses disposable fixture.
        reg=RD.new_register(self.text);readers=[]
        for i,j in enumerate(self.d['jobs']):
            raw=self.response(j);RD.register(reg,raw,self.text,RC.now());name='legacy-reader-'+str(i);self.data(name,raw);readers.append(name)
        self.data('legacy-register',reg);self.authorize()
        ids=['source','normalized','order',*readers,'legacy-register']
        self.assertFalse(RC.protocol_required(self.m,'order',self.P))
        self.P['stages']=[dict(run=['{py}','motion/approved_native.py','approved-native-stage'])]
        self.assertTrue(RC.protocol_required(self.m,'order',self.P));self.assertTrue(RC.protocol_required(self.m,None,self.P))
        with self.assertRaisesRegex(ValueError,'must be directly selected'):SN._reading_proof(self.c,self.m,SN._rows(self.m,ids),diagnostic=False)
        self.write('forged-reading',SN.READING,{},ids)
        self.assertTrue(any(x['verdict']=='FAIL' and 'must be directly selected' in str(x.get('observed','')) for x in SN.reading_gate(self.ctx('forged-reading'))))
    def test_phase_faults(self):
        self.phase1();self.phase2(early=True);reads=[]
        with self.assertRaisesRegex(ValueError,'early reveal|clock'):self.accept(lambda i:reads.append(i))
        self.assertEqual(reads,[])
        self.phase2();self.assertEqual(self.accept()[0]['pair_sha256'],self.pair['pair_sha256'])
        # Changing raw bytes, even freshly re-registered with an owner scope,
        # cannot make them match the already verified signed response hash.
        self.data('response-a',self.m.file('response-a').read_bytes()+b' ');self.authorize();self.at=RC.now();self.assertRaisesRegex(ValueError,'hash',self.accept);self.data('response-a',self.raws[self.d['jobs'][0]['id']]);self.authorize();self.at=RC.now()
        # Both reveal stamp validation before any semantic raw loader call.
        bad=copy.deepcopy(self.reveals[1]);bad['pair_sha256']='f'*64;self.data('reveal-b',bad);self.authorize();self.at=RC.now();reads=[];self.assertRaises(ValueError,self.accept,lambda i:reads.append(i));self.assertEqual(reads,[])
        # Future timestamp and independently registered stale changed commitment
        # invalidate the pair even when the raw response files did not change.
        self.data('reveal-b',self.reveals[1]);self.authorize();self.at=RC.now();self.assertRaisesRegex(ValueError,'future',RC.verify_reveals,self.c,self.m,'pair',['reveal-a','reveal-b'],accepted_at='2099-01-01T00:00:00Z',checked_at=RC.now(),ledger={})
        b=copy.deepcopy(self.commits[1]);b['response_sha256']='0'*64;self.data('commit-b',b);self.authorize();self.at=RC.now();self.assertRaises(ValueError,self.accept)
    def test_copied_records_refused(self):
        self.phase1(copy_records=True);self.phase2();self.assertRaisesRegex(ValueError,'not independent|copy',self.accept)
    def test_foreign_and_clock_faults(self):
        self.phase1();b=copy.deepcopy(self.commits[1]);body={k:v for k,v in b.items() if k!='signed'};body['scope']=dict(body['scope'],project='foreign-project');self.data('commit-b',RC.sign_for_test_or_explicit_reader(body,self.people[body['reader']],'commitment'));self.authorize();self.assertRaisesRegex(ValueError,'foreign',RC.commitment_set,self.c,self.m,'order',['commit-a','commit-b'],accepted_at=RC.now(),checked_at=RC.now(),ledger={})
        body={k:v for k,v in b.items() if k!='signed'};self.data('commit-b',RC.sign_for_test_or_explicit_reader(body,self.people[body['reader']],'commitment',at='2020-01-01T00:00:00Z'));self.authorize();self.assertRaisesRegex(ValueError,'clock',RC.commitment_set,self.c,self.m,'order',['commit-a','commit-b'],accepted_at=RC.now(),checked_at=RC.now(),ledger={})
    def test_duplicate_hash_and_single_key_under_two_names(self):
        self.phase1();a,b=self.commits;body={k:v for k,v in b.items() if k!='signed'};body['response_sha256']=a['response_sha256'];self.data('commit-b',RC.sign_for_test_or_explicit_reader(body,self.people[body['reader']],'commitment'));self.authorize();self.assertRaisesRegex(ValueError,'copied raw response',RC.commitment_set,self.c,self.m,'order',['commit-a','commit-b'],accepted_at=RC.now(),checked_at=RC.now(),ledger={})
        # Deliberate disposable enrollment fault: both distinct principals use
        # one key. Independently valid signatures are still not independent.
        first=self.people[a['reader']];second=b['reader'];path=Path(self.trust)/'allowed_signers';public=Path(str(first.key)+'.pub').read_text().strip();path.write_text(path.read_text()+'\n'+second+' '+public+'\n');alias=SG.Signer(first.key,second);body={k:v for k,v in b.items() if k!='signed'};self.data('commit-b',RC.sign_for_test_or_explicit_reader(body,alias,'commitment'));self.authorize();self.assertRaisesRegex(ValueError,'reused signing key',RC.commitment_set,self.c,self.m,'order',['commit-a','commit-b'],accepted_at=RC.now(),checked_at=RC.now(),ledger={})
    def test_interrupted_phase_publication_recovers_exact_timestamp(self):
        # Reproduce durable accepted-event write before the artifact is
        # registered (crash/restart); the worker must not choose a new now().
        order=self.d['jobs'];raw={j['id']:self.response(j) for j in order}
        docs=[RC.sign_for_test_or_explicit_reader(RC.signing_commitment(self.c,self.m,'order',j['id'],W.sha(raw[j['id']])),self.people[j['reader']],'commitment') for j in order]
        for label,b in zip(('commit-a','commit-b'),docs):self.data(label,b)
        self.authorize();ids=['order','commit-a','commit-b'];at=RC.stage_acceptance_time(self.c,self.m,RC.COMMIT_SET,ids);ledger=dict(self.m.ledger());d=RC.derive_selected(self.c,self.m,RC.COMMIT_SET,ids,accepted_at=at,checked_at=RC.now(),ledger=ledger);RC.merge_events(self.m.ledger(),ledger);self.m.keep_events();self.assertNotIn('pair',self.m.d['artifacts']);self.m=Manifest(self.m.path,project=self.m.project,trust=self.trust);self.c=Ctx(ROOT,self.P,self.m.path,m=self.m,id=None);retry=RC.stage_acceptance_time(self.c,self.m,RC.COMMIT_SET,ids);self.assertEqual(retry,at);self.assertEqual(RC.raw_document(RC.derive_selected(self.c,self.m,RC.COMMIT_SET,ids,accepted_at=retry,checked_at=RC.now(),ledger=dict(self.m.ledger()))),RC.raw_document(d))
        self.write('pair',RC.COMMIT_SET,d,ids);self.assertEqual(RC.gate(self.ctx('pair'))[0]['verdict'],'PASS');self.m.keep_events();self.pair=d;self.raws=raw;self.phase2();ids=['pair','reveal-a','reveal-b','response-a','response-b'];t=RC.stage_acceptance_time(self.c,self.m,RC.REVEAL_SET,ids);ledger=dict(self.m.ledger());r=RC.derive_selected(self.c,self.m,RC.REVEAL_SET,ids,accepted_at=t,checked_at=RC.now(),ledger=ledger);RC.merge_events(self.m.ledger(),ledger);self.m.keep_events();self.assertNotIn('revealed',self.m.d['artifacts']);self.m=Manifest(self.m.path,project=self.m.project,trust=self.trust);self.c=Ctx(ROOT,self.P,self.m.path,m=self.m,id=None);retry=RC.stage_acceptance_time(self.c,self.m,RC.REVEAL_SET,ids);self.assertEqual(retry,t);self.assertEqual(RC.raw_document(RC.derive_selected(self.c,self.m,RC.REVEAL_SET,ids,accepted_at=retry,checked_at=RC.now(),ledger=dict(self.m.ledger()))),RC.raw_document(r))
        # Partial or altered accepted-time journal cannot be silently repaired
        # from wall time, even though all signed reader docs remain valid.
        partial=dict(self.m.ledger());key=next(k for k in partial if k.startswith(RC.time_prefix(d,'pair')));partial.pop(key);self.assertRaisesRegex(ValueError,'partial',RC.recover_time,partial,d,'pair');broken=dict(self.m.ledger());broken[key]='0'*64;self.assertRaisesRegex(ValueError,'changed',RC.recover_time,broken,d,'pair')
    def test_first_commit_slots_durable_and_immutable(self):
        self.phase1();self.m.keep_events();fresh=Manifest(self.m.path,project=self.m.project,trust=self.trust);self.assertTrue(any(k.startswith('rcr:pair:') for k in fresh.ledger()));self.m=fresh;self.c=Ctx(ROOT,self.P,self.m.path,m=self.m,id=None)
        self.assertEqual(RC.gate(self.ctx('pair'))[0]['verdict'],'PASS')
        old=self.commits[1];body={k:v for k,v in old.items() if k!='signed'};body['response_sha256']='9'*64;new=RC.sign_for_test_or_explicit_reader(body,self.people[body['reader']],'commitment');self.data('commit-b',new);self.authorize();self.assertRaisesRegex(ValueError,'immutable',RC.commitment_set,self.c,self.m,'order',['commit-a','commit-b'],accepted_at=RC.now(),checked_at=RC.now(),ledger={})
    def test_raw_creation_after_commit_refused(self):
        self.phase1(raw_time='2099-01-01T00:00:00Z');self.phase2();self.assertRaisesRegex(ValueError,'creation',self.accept)
    def test_commit_key_and_replay_faults(self):
        self.phase1();b=copy.deepcopy(self.commits[1]);body={k:v for k,v in b.items() if k!='signed'};# wrong key even though enrolled under its own name
        z=dict(by=body['reader'],key_id=self.people['reader-a'].id,event=b['signed']['event'],time=RC.now());bad=dict(body,signed=dict(z,sig=self.people['reader-a'].sign(SG.canon(RC.signed_facts(body,z,'commitment')))));self.data('commit-b',bad);self.authorize();self.assertRaises(ValueError,RC.commitment_set,self.c,self.m,'order',['commit-a','commit-b'],accepted_at=RC.now(),checked_at=RC.now(),ledger={})
        self.data('commit-b',b);self.authorize();ledger={b['signed']['event']:'a'*64};self.assertRaisesRegex(ValueError,'replay',RC.commitment_set,self.c,self.m,'order',['commit-a','commit-b'],accepted_at=RC.now(),checked_at=RC.now(),ledger=ledger)
if __name__=='__main__':unittest.main(verbosity=2)
