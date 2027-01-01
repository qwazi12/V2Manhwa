"""Actual ordinary authorized source reader work orders (data-only fixtures).
No provider, network, media, read execution or real signer enrollment.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import reader_work_orders as RO,project_factory as PF,run as RUN,source_normalization as SN
from plan import readings as RD,reader_launch as RL,story,planner as PP
from motion import worker as W
from manifest import Manifest
import manifest as MF,gateset as GS,keys
T='2026-12-31T00:00:00Z'
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.h=Path(t.name).resolve();self.trust,self.people=keys.make(self.h/'keys',{'owner':'owner','reviewer':'reviewer'});self.home=self.h/'project';self.home.mkdir()
    def ref(self,p,raw):p.write_bytes(raw);return dict(path=str(p),sha256=W.sha(raw))
    def roster(self,home):return self.ref(home/'reader-roster.json',W.canon(dict(format=RO.ROSTER,readers=[dict(principal='reader-a',kind='person'),dict(principal='reader-b',kind='person')])))
    def actual(self,home,spec,trust,owner):
        raw=PF.canon(spec);r=PF.create(raw,W.sha(raw),home);P=r['project'];P['stages']=P['stages'][:next(i for i,x in enumerate(P['stages']) if x['id']==RO.KIND)+1]
        for s in P['stages']:s.pop('diagnostic',None)
        self.assertFalse(any('reader-first' in s['id'] or 'reader-second' in s['id'] for s in P['stages']));p=home/'reader-jobs-project.json';p.write_bytes(W.canon(P));out=home/'reader-jobs-out'
        with patch.object(MF.SG,'TRUST',Path(trust)):
            rep,_=RUN.run(p,out,quiet=True);m=Manifest(out/'manifest.json',project=P['name'],trust=trust);self.assertNotIn(RO.KIND,m.d['artifacts']);m.source(P['source']['origin'],True,by=owner)
            rep,_=RUN.run(p,out,quiet=True)
        m=Manifest(out/'manifest.json',project=P['name'],trust=trust);states={x['stage']:x for x in rep['stages']};log=out/'logs'/f'{RO.KIND}.log';self.assertIn(states[RO.KIND]['state'],('RAN','CURRENT'),(states[RO.KIND],log.read_text()[-3000:] if log.is_file() else ''));self.assertTrue(rep['release']['blocked']);self.assertFalse(m.d['artifacts'][RO.KIND]['draft'])
        c=GS.Ctx(ROOT,P,m.file(RO.KIND),m=m,id=RO.KIND);self.assertEqual(RO.gate(c)[0]['verdict'],'PASS');d=json.loads(m.file(RO.KIND).read_bytes());a,b=d['jobs'];self.assertNotEqual(a['id'],b['id']);self.assertEqual(RO.payload(d,a['id']),RO.payload(d,b['id']));self.assertEqual(RO.payload(d,a['id']),RL.canon(d['request']));self.assertTrue(all(d[x] is False for x in ('provider_authorized','reading_completed','blind_timing_proved','accountability_recorded','production_release')));self.assertTrue(all(j['provider_authorized'] is False for j in d['jobs']))
        # Same source and roster but producer changes a reader request or job.
        bad=copy.deepcopy(d);bad['jobs'][1]['request_sha256']='0'*64;q=out/'changed-job.json';q.write_bytes(W.canon(bad));pa=[x['id'] for x in m.d['artifacts'][RO.KIND]['parents']];m.register('changed-job',RO.KIND,q.name,parents=pa,draft=False);self.assertEqual(RO.gate(GS.Ctx(ROOT,P,q,m=m,id='changed-job'))[0]['verdict'],'FAIL')
        # Unknown source/roster role held before any job payload is produced.
        r=d['roster']['id'];q=out/'guard-roster.json';q.write_bytes(m.file(RO.KIND).read_bytes());m.register('guard-roster',RO.KIND,q.name,parents=[i for i in pa if i!=r],guard_parents=[r],draft=False);self.assertEqual(RO.gate(GS.Ctx(ROOT,P,q,m=m,id='guard-roster'))[0]['verdict'],'FAIL')
        return m,P,d
    def test_actual_typed_source_pair(self):
        text='In a station, a clerk waits.';spec=dict(format=PF.FORMAT,name='typed-reader-jobs',source=dict(format='typed-text',ref=self.ref(self.home/'source.txt',text.encode())),reader_roster=self.roster(self.home),fps=[24,48,60]);m,P,d=self.actual(self.home,spec,self.trust,self.people['owner']);self.assertEqual(d['request'],RD.request(text));self.assertEqual(d['source_mode'],'typed-text');self.assertIsNone(d['chapter_source']);self.assertRaises(ValueError,RO.roster,dict(format=RO.ROSTER,readers=[dict(principal='Reader-A',kind='person'),dict(principal='reader_a',kind='person')]))
        # Actual raw fixture returns prepared separately and registered only
        # after work orders exist. No reader signing is done; the unsigned
        # recipe binds exact raw source/return/register/review for later signers.
        raw=[];reg=RD.new_register(text)
        for pfx in ('a','b'):
            v=dict(format=RD.FORMAT,reader='reader-'+pfx,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=[dict(id=pfx+'place',type='entity',unit='000_001',quote='a station',what='place',name='station'),dict(id=pfx+'actor',type='entity',unit='000_001',quote='a clerk',what='person',name='clerk'),dict(id=pfx+'event',type='event',unit='000_001',quote='waits',actor=pfx+'actor',verb='wait',places=[['in',pfx+'place']])]);b=W.canon(v);raw.append(b);RD.register(reg,b,text,T)
        R=RD.compare(text,raw,reg)['reading'];p=PP.make(story.text_source(text,'typed story'),reading=R,delivery_rates=(24,48,60));review=RD.review(p,self.people['reviewer'],'disposable fixture exact semantic reader review, not actual reader signature')
        for i,b in [('reader-a',raw[0]),('reader-b',raw[1]),('register',W.canon(reg)),('review',W.canon(review))]:
            f=m.root/(i+'.json');f.write_bytes(b);m.register(i,'data',f.name,draft=False)
        # Added raw roots require fresh owner source scope, not stale reuse.
        self.assertFalse(m.source_ok());m.source(P['source']['origin'],True,by=self.people['owner']);recipe=RO.unsigned_accountability(GS.Ctx(ROOT,P,m.file(RO.KIND),m=m,id=RO.KIND),m,RO.KIND,['reader-a','reader-b'],'register','review');self.assertEqual(recipe['authority'],'UNSIGNED_EXACT_SIGNING_INPUTS_ONLY');self.assertEqual(recipe['request_sha256'],d['request_sha256']);self.assertFalse(recipe['reading_approved']);self.assertTrue(all(x['signature'] is None for x in recipe['readers']+[recipe['reviewer']]));self.assertEqual({x['job_id'] for x in recipe['readers']},{j['id'] for j in d['jobs']})
    def test_actual_chapter_pair(self):
        import f5_scene_assembly_routes as F
        f=F.Tests();f.setUp();self.addCleanup(f.doCleanups);h,r=f.entry('cedar','Mira','walks',['garden','garden'],['cup','crate']);spec=json.loads(Path(r['outputs']['factory-spec.json']['path']).read_bytes());spec.pop('reader_pair',None);spec.pop('reading_review',None);spec.pop('plan',None);spec.pop('chapter_coverage',None);spec['reader_roster']=self.roster(h)
        m,P,d=self.actual(h,spec,f.trust,f.people['owner']);source=json.loads(m.file(d['source']['id']).read_bytes());self.assertEqual(d['request'],source['request']);self.assertEqual(d['source_mode'],'chapter-package');self.assertIsNotNone(d['chapter_source']);self.assertEqual(len(d['request']['chapter_context']['panels']),2);self.assertTrue(d['request']['chapter_context']['registry_context']);self.assertEqual(d['request']['request_sha256'],source['request_sha256'])
        out=m.root;c=d['chapter_source']['id'];pa=[x['id'] for x in m.d['artifacts'][RO.KIND]['parents']];bad=out/'guard-chapter.json';bad.write_bytes(m.file(RO.KIND).read_bytes());m.register('guard-chapter',RO.KIND,bad.name,parents=[i for i in pa if i!=c],guard_parents=[c],draft=False);self.assertEqual(RO.gate(GS.Ctx(ROOT,P,bad,m=m,id='guard-chapter'))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
