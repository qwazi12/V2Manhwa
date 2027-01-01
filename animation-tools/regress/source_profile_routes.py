"""Actual trusted source-normalization profile and source/reader scope tests.
Every signer, raw reader and source in this suite is disposable test data;
no live provider, user signature or production publication.
"""
import copy,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import production_contract as PC,source_normalization as SN,run as RUN
from plan import story,readings as RD,planner as PP
from motion import worker as W
from manifest import Manifest
import manifest as MF,keys,gateset as GS
T='2026-12-31T00:00:00Z'
def attach_accountability(p,m,people):
    # Raw source/reader/register/review artifacts have already been registered
    # by the actual first ordinary runner. Create only disposable test signatures
    # using separate reader keys and exact live artifact identity, then register
    # the new source root before the fixture owner signs complete source scope.
    from studio import reader_attestation as RA
    P=json.loads(p.read_bytes());st=next(s for s in P['stages'] if s['id']=='reading-normalization');source=next(s for s in P['stages'] if s['id']=='source-normalization')['inputs'][0];by={}
    for i in st['inputs']:
        if m.d['artifacts'].get(i,{}).get('kind')!='data' or i==source:continue
        doc=W.exact_json(m.file(i).read_bytes(),'fixture actual registered source');by.setdefault(doc['format'],[]).append(i)
    d=RA.create(m,source,by[RD.REGISTER][0],by[RD.FORMAT],by['reading-review-1'][0],[people['reader-a'],people['reader-b']],people['reviewer']);path=p.parent/'reader-accountability.json';raw=W.canon(d);path.write_bytes(raw)
    i='src:'+path.name;m.register(i,'data',os.path.relpath(path,m.root),draft=False,note='disposable independently signed reader accountability source');sid='reader-accountability';P['stages'].insert(P['stages'].index(st),dict(id=sid,department='intake',kind='data',files=[str(path)],assets={str(path):{'sha256':W.sha(raw),'is':'disposable signed independent reader accountability'}}))
    for s in P['stages']:
        if s.get('run',[])[-1:] in (['normalize-reading'],['compile-plan']):s['needs'].append(sid);s['inputs'].append(i)
    p.write_bytes(W.canon(P));return d
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.h=Path(t.name).resolve();self.trust,self.people=keys.make(self.h/'keys',{'owner':'owner','reviewer':'reviewer','reader-a':'reader','reader-b':'reader'})
        self.home=self.h/'project';self.home.mkdir()
    def source_fixture(self):
        text='A guard waits.';home=self.home
        p=home/'source.txt';p.write_text(text);reg=RD.new_register(text);files=[]
        for prefix in ('a','b'):
            # Two distinct sealed *synthetic* reader envelopes emulate actual
            # approved-only metadata path without invoking any real model.
            doc=dict(format=RD.FORMAT,reader='reader-'+prefix,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=[dict(id=prefix+'person',type='entity',unit='000_001',quote='A guard',what='person',name='guard'),dict(id=prefix+'event',type='event',unit='000_001',quote='waits',actor=prefix+'person',verb='wait')]);raw=W.canon(doc);RD.register(reg,raw,text,T);files.append(raw)
        comp=RD.compare(text,files,reg);P=PP.make(story.text_source(text,'typed story'),reading=comp['reading'],delivery_rates=(24,48,60));review=RD.review(P,self.people['reviewer'],'disposable fixture independent source comparison review')
        inputs={'source':text.encode(),'first':files[0],'second':files[1],'register':W.canon(reg),'review':W.canon(review)};st=[]
        for i,raw in inputs.items():
            path=home/(i+'.txt' if i=='source' else i+'.json');path.write_bytes(raw);st.append(dict(id=i,department='intake',kind='data',files=[str(path)],assets={str(path):{'sha256':W.sha(raw),'is':'disposable synthetic source evidence'}}))
        ids={s['id']:'src:'+Path(s['files'][0]).name for s in st}
        st.append(dict(id='source-normalization',department='intake',needs=['source'],inputs=[ids['source']],run=['{py}','studio/source_normalization.py','normalize-source'],makes=[dict(id=SN.SOURCE,kind=SN.SOURCE,path='story-source.json')]))
        st.append(dict(id='reading-normalization',department='planning',needs=['source','source-normalization','first','second','register','review'],inputs=[ids['source'],SN.SOURCE,*[ids[i] for i in ('first','second','register','review')]],run=['{py}','studio/source_normalization.py','normalize-reading'],makes=[dict(id=SN.READING,kind=SN.READING,path='story-reading.json')]))
        P=dict(name='source-profile-test',source=dict(origin='disposable synthetic normalization source scope'),fps=[24],stages=st);p=home/'project.json';p.write_bytes(W.canon(P));return p,ids
    def test_approved_only_ordinary_normalization_and_independent_review(self):
        p,ids=self.source_fixture();out=self.home/'out'
        # First real ordinary runner must refuse source without an exact owner
        # grant. All code/raw roots are then signed by a disposable owner.
        with patch.object(MF.SG,'TRUST',Path(self.trust)):
            r,_=RUN.run(p,out,quiet=True);self.assertTrue(r['release']['blocked']);m=Manifest(out/'manifest.json',project='source-profile-test',trust=self.trust);self.assertNotIn(SN.SOURCE,m.d['artifacts']);bundle=attach_accountability(p,m,self.people);m.source('disposable synthetic normalization source scope',True,by=self.people['owner'])
            r,_=RUN.run(p,out,quiet=True)
        m=Manifest(out/'manifest.json',project='source-profile-test',trust=self.trust);states={x['stage']:x for x in r['stages']};self.assertTrue(r['release']['blocked'])
        for k in ('source-normalization','reading-normalization'):self.assertIn(states[k]['state'],('RAN','CURRENT'),(states[k], (out/'logs'/f'{k}.log').read_text() if (out/'logs'/f'{k}.log').is_file() else 'no log'))
        self.assertFalse(m.d['artifacts'][SN.SOURCE]['draft']);self.assertFalse(m.d['artifacts'][SN.READING]['draft']);self.assertTrue(all(x['signed']['event'] in m.d.get('events',{}) for x in [*bundle['readers'],bundle['reviewer']]))
        for i,f in [(SN.SOURCE,SN.source_gate),(SN.READING,SN.reading_gate)]:self.assertTrue(all(x['verdict']=='PASS' for x in f(GS.Ctx(ROOT,{},m.file(i),m=m,id=i))))
        from studio import obligations as O
        pack=O.pack_from_run(m,json.loads(p.read_bytes()),ROOT);self.assertIn(SN.SOURCE,pack['artifacts']['story']);self.assertIn(SN.READING,pack['artifacts']['story']);self.assertFalse({SN.SOURCE,SN.READING}&{x['id'] for x in pack['assets']});self.assertFalse(any(x['code']=='WRONG KIND' for x in pack['found']))
        # Wrong-format typed story, even with same selected raw source, cannot
        # shrink the visual roster or become canonical story evidence.
        wrong=out/'wrong-story.json';wrong.write_text('{"format":"reading-1"}');m.register('wrong-story',SN.SOURCE,wrong.name,parents=[ids['source']],draft=True)
        self.assertTrue(any(x['code']=='WRONG KIND' and x['about']=='wrong-story' for x in O.pack_from_run(m,json.loads(p.read_bytes()),ROOT)['found']));self.assertEqual(SN.source_gate(GS.Ctx(ROOT,{},wrong,m=m,id='wrong-story'))[0]['verdict'],'FAIL')
        # Simulate an old standalone verification record whose verdict was
        # persisted but newly accepted signed events were not. This is only a
        # disposable test manifest. An identical re-witness now must persist
        # the exact events before publishing its current gate witness.
        from policy import POLICY
        events=[x['signed']['event'] for x in [*bundle['readers'],bundle['reviewer']]];prior_record=m.verdict(SN.READING,'normalize-reading',POLICY['gates'][SN.READING]['normalize-reading']);disk=json.loads(m.path.read_bytes())
        for e in events:disk['events'].pop(e)
        m.path.write_bytes(W.canon(disk));m=Manifest(out/'manifest.json',project='source-profile-test',trust=self.trust)
        result=GS.run_gates(m,SN.READING,POLICY,GS.Ctx(ROOT,json.loads(p.read_bytes()),m.file(SN.READING),m=m,id=SN.READING));self.assertEqual(result['normalize-reading'],'PASS');self.assertEqual(m.verdict(SN.READING,'normalize-reading',POLICY['gates'][SN.READING]['normalize-reading']),prior_record)
        fresh=Manifest(m.path,project=m.project,trust=self.trust);self.assertTrue(all(e in fresh.d['events'] for e in events));event=bundle['readers'][0]['signed']['event'];who=bundle['readers'][0]['signed']['by'];signer=self.people[who]
        # Independent fresh process attempts a real different signed decision
        # reusing the exact consumed reader event id. No test key escapes temp.
        code='''import sys;sys.path.insert(0,sys.argv[1]);import signer as SG;from manifest import Manifest; m=Manifest(sys.argv[2],project="source-profile-test",trust=sys.argv[3]);s=SG.Signer(sys.argv[4],sys.argv[5]);F=SG.facts("reader-accountability-reading",project=m.project,artifact="different",signer=s.principal,key_id=s.id,event=sys.argv[6],time="2026-12-31T00:00:00Z",decision="attest-exact-source-reading-scope",evidence="different-facts");why=SG.counts(F,s.sign(SG.canon(F)),m.trust,"reader",m.ledger());print(why);raise SystemExit(0 if "replay" in why else 2)'''
        proc=subprocess.run([sys.executable,'-c',code,str(ROOT/'studio'),str(m.path),str(self.trust),str(signer.key),who,event],capture_output=True,text=True,timeout=30);self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr);self.assertIn('replay',proc.stdout)
        # A copied compiled comparison is not accountable without the exact
        # selected attestation; putting signatures on a guard-only edge does
        # not satisfy the current raw reader evidence role.
        a=m.d['artifacts'][SN.READING];parents=[x['id'] for x in a['parents']];guards=[x['id'] for x in a.get('guard_parents',[])];att='src:reader-accountability.json';self.assertIn(att,parents)
        for label,g in [('missing-attestation',guards),('guard-only-attestation',guards+[att])]:
            q=out/(label+'.json');q.write_bytes(m.file(SN.READING).read_bytes());m.register(label,SN.READING,q.name,parents=[i for i in parents if i!=att],guard_parents=g,draft=False);self.assertTrue(any(x['verdict']=='FAIL' for x in SN.reading_gate(GS.Ctx(ROOT,{},q,m=m,id=label))))
        # Same signed event reused for different facts in the persistent project
        # ledger must fail even though source bytes and registered refs match.
        event=bundle['readers'][0]['signed']['event'];disk=m.path.read_bytes();bad_disk=json.loads(disk);bad_disk['events'][event]='0'*64;m.path.write_bytes(W.canon(bad_disk));bad_m=Manifest(m.path,project=m.project,trust=self.trust);self.assertTrue(any(x['verdict']=='FAIL' for x in SN.reading_gate(GS.Ctx(ROOT,{},bad_m.file(SN.READING),m=bad_m,id=SN.READING))));m.path.write_bytes(disk);m=Manifest(m.path,project=m.project,trust=self.trust);self.assertTrue(all(x['verdict']=='PASS' for x in SN.reading_gate(GS.Ctx(ROOT,{},m.file(SN.READING),m=m,id=SN.READING))))
        # Current reviewer revocation independently invalidates exact original
        # reading even though all artifact bytes still match.
        (Path(self.trust)/'revoked').write_text(Path(str(self.people['reviewer'].key)+'.pub').read_text());self.assertTrue(any(x['verdict']=='FAIL' for x in SN.reading_gate(GS.Ctx(ROOT,{},m.file(SN.READING),m=m,id=SN.READING))))
    def test_source_profile_scope_matches_actual_registered_chapter_route(self):
        for character in ('supplied','native-generated','native-reuse'):
            for audio in ('wordless','spoken'):
                req=PC.requirements('chapter-package',audio,['hero'],[24],character_mode=character)
                self.assertEqual(set(req['source-normalized'].direct),{'source','character-source-context'});self.assertEqual(dict(req['source-normalized'].exact_parent_kinds),{'data':1,'chapter-source-record':1})
                self.assertIn('chapter-panels',req['character-source-context'].direct);self.assertEqual(req['series-research'].kinds,(('series-research',1),));self.assertEqual(set(req['series-research'].direct),{'source','character-source-context'})
                r=req['original-plan' if audio=='spoken' else 'plan'];self.assertIn('series-research',r.direct);self.assertNotIn('plan-candidate',r.direct);self.assertNotIn('chapter-panels',r.direct);self.assertEqual(dict(r.exact_parent_kinds),{'data':5 if character!='supplied' else 6,'story-source':1,'story-reading':1,'chapter-source-record':1,'series-research':1,'series-research-continuity':1,**({'reader-work-orders':1,'reader-reveal-set':1,'reader-reveal-register':1,'reader-reveal-comparison':1} if character!='supplied' else {})})
                self.assertIn('reader-review',req['reading-comparison'].direct);self.assertEqual(dict(req['reading-comparison'].exact_parent_kinds),{'data':5 if character!='supplied' else 6,'story-source':1,**({'reader-work-orders':1,'reader-reveal-set':1,'reader-reveal-register':1,'reader-reveal-comparison':1} if character!='supplied' else {})})
                if audio=='spoken':self.assertEqual(set(req['plan'].direct),set(r.direct)|{'reviewed-narration-timing'})
        # Actual ordinary authorized chapter input/source/reading/plan graph,
        # intentionally draft fixture: same exact direct profile roles except
        # absent live independent reading reviewer; no extra raw panel.
        import f5_scene_assembly_routes as F
        f=F.Tests('test_actual_factory_two_chapters');f.setUp();self.addCleanup(f.doCleanups);h,r=f.entry('cedar','Mira','walks',['garden','garden'],['cup','crate']);P=json.loads(Path(r['project']['path']).read_bytes());P['stages']=P['stages'][:next(i for i,s in enumerate(P['stages']) if s['id']=='plan')+1];path=h/'normalized-source-plan.json';path.write_bytes(W.canon(P));r['project']=dict(path=str(path),sha256=W.sha(path.read_bytes()));out,rep=f.run_entry(h,r);m=Manifest(out/'manifest.json',project='cedar',trust=f.trust)
        n=m.d['artifacts'][SN.SOURCE];self.assertEqual({m.d['artifacts'][i['id']]['kind'] for i in n['parents']},{'data','chapter-source-record'});self.assertEqual(SN.source_gate(GS.Ctx(ROOT,{},m.file(SN.SOURCE),m=m,id=SN.SOURCE))[0]['verdict'],'PASS')
        read=m.d['artifacts'][SN.READING];self.assertEqual([x['verdict'] for x in SN.reading_gate(GS.Ctx(ROOT,{},m.file(SN.READING),m=m,id=SN.READING))],['PASS','NEEDS REVIEW'])
        plan=m.d['artifacts']['plan'];self.assertTrue(plan['draft']);self.assertTrue(rep['release']['blocked']);self.assertEqual(sorted(m.d['artifacts'][i['id']]['kind'] for i in plan['parents'] if m.d['artifacts'][i['id']]['kind']!='code'),sorted(['data']*5+['story-source','story-reading','chapter-source-record','series-research']))
        # Actual independent gate refuses extra panel or research selected as
        # another source, guard-only or missing current source record, even
        # when a producer copies the exact normalized source bytes.
        parents=[i['id'] for i in n['parents']];csr=next(i for i in parents if m.d['artifacts'][i]['kind']=='chapter-source-record');panel=next(i for i,a in m.d['artifacts'].items() if a['kind']=='panel');research='series-research'
        for label,pa,g in [('extra-panel',parents+[panel],[]),('extra-research',parents+[research],[]),('missing-record',[i for i in parents if i!=csr],[]),('guard-only-record',[i for i in parents if i!=csr],[csr])]:
            p=out/(label+'.json');p.write_bytes(m.file(SN.SOURCE).read_bytes());m.register(label,SN.SOURCE,p.name,parents=pa,guard_parents=g,draft=True);self.assertEqual(SN.source_gate(GS.Ctx(ROOT,{},p,m=m,id=label))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
