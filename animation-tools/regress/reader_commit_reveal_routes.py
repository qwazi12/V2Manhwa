"""Ordinary phase-separated reader protocol, disposable keys and authored data only."""
import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import reader_commit_reveal as RC,reader_work_orders as RO,source_normalization as SN,reader_attestation as RA,project_factory as PF,run as RUN
from plan import readings as RD,planner as PP,story
from motion import worker as W
from manifest import Manifest
import keys,manifest as MF,gateset as GS
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.h=Path(t.name).resolve();self.trust,self.people=keys.make(self.h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'});self.home=self.h/'project';self.home.mkdir();self.out=self.home/'out';self.path=self.home/'project.json';self.text='In a station, a clerk waits.'
        source=self.ref('source.txt',self.text.encode());roster=self.ref('roster.json',W.canon(dict(format=RO.ROSTER,readers=[dict(principal='reader-a',kind='person'),dict(principal='reader-b',kind='person')])));spec=dict(format=PF.FORMAT,name='reader-protocol-route',source=dict(format='typed-text',ref=source),reader_roster=roster,fps=[24,48,60]);raw=PF.canon(spec);self.P=PF.create(raw,W.sha(raw),self.home)['project'];self.P['stages']=self.P['stages'][:next(i for i,s in enumerate(self.P['stages']) if s['id']==RO.KIND)+1]
        for s in self.P['stages']:s.pop('diagnostic',None)
    def ref(self,name,raw):
        p=self.home/name;p.write_bytes(raw);return dict(path=str(p),sha256=W.sha(raw))
    def given(self,label,raw):
        r=self.ref(label+'.json',raw);i='src:'+label+'.json';sid='src-'+label;self.P['stages'].append(dict(id=sid,department='intake',kind='data',files=[r['path']],assets={r['path']:{'sha256':r['sha256'],'is':'exact disposable protocol input'}}));return sid,i
    def stage(self,mode,needs,inputs,*,worker='studio/reader_commit_reveal.py',kind=None,output=None):
        k=kind or mode;p=output or RC.PATHS[mode];self.P['stages'].append(dict(id=mode,department='intake' if mode not in ('normalize-reading','compile-plan') else 'planning',needs=needs,inputs=inputs,run=['{py}',worker,mode],makes=[dict(id=k,kind=k,path=p)]))
    def run_now(self,*,approve=True):
        self.path.write_bytes(W.canon(self.P))
        with patch.object(MF.SG,'TRUST',Path(self.trust)):
            r,_=RUN.run(self.path,self.out,quiet=True);m=Manifest(self.out/'manifest.json',project=self.P['name'],trust=self.trust)
            if approve and not m.source_ok():m.source(self.P['source']['origin'],True,by=self.people['owner']);r,_=RUN.run(self.path,self.out,quiet=True)
        self.m=Manifest(self.out/'manifest.json',project=self.P['name'],trust=self.trust);self.rep=r;return self.m
    def assert_stage(self,stage,artifact,gate):
        row=next(x for x in self.rep['stages'] if x['stage']==stage);log=self.out/'logs'/f'{stage}.log';self.assertIn(row['state'],('RAN','CURRENT'),(row,log.read_text()[-3000:] if log.is_file() else '',[(x['stage'],x['state'],x.get('why')) for x in self.rep['stages'] if x['state'] not in ('RAN','CURRENT')],(self.out/'logs'/'reader-commitment-set.log').read_text()[-3000:] if (self.out/'logs'/'reader-commitment-set.log').is_file() else ''));self.assertFalse(self.m.d['artifacts'][artifact]['draft']);c=GS.Ctx(ROOT,self.P,self.m.file(artifact),m=self.m,id=artifact);self.assertTrue(all(x['verdict']=='PASS' for x in gate(c)),gate(c));return json.loads(self.m.file(artifact).read_bytes())
    def context(self):return GS.Ctx(ROOT,self.P,self.m.path,m=self.m,id=None)
    def responses(self,order):
        ans={}
        for p,j in zip(('a','b'),order['jobs']):
            ans[j['id']]=W.canon(dict(format=RD.FORMAT,reader=j['reader'],kind=j['kind'],recorded_as='live',made_at=RC.now(),source_sha256=W.sha(self.text.encode()),records=[dict(id=p+'place',type='entity',unit='000_001',quote='a station',what='place',name='station'),dict(id=p+'actor',type='entity',unit='000_001',quote='a clerk',what='person',name='clerk'),dict(id=p+'event',type='event',unit='000_001',quote='waits',actor=p+'actor',verb='wait',places=[['in',p+'place']])]))
        return ans
    def test_actual_ordinary_protocol(self):
        self.run_now();order=self.assert_stage(RO.KIND,RO.KIND,RO.gate);raws=self.responses(order);cs=[];ci=[]
        for n,j in enumerate(order['jobs']):
            b=RC.signing_commitment(self.context(),self.m,RO.KIND,j['id'],W.sha(raws[j['id']]));doc=RC.sign_for_test_or_explicit_reader(b,self.people[j['reader']],'commitment');s,i=self.given('commit-'+str(n),RC.raw_document(doc));cs.append(s);ci.append(i)
        self.stage(RC.COMMIT_SET,[RO.KIND,*cs],[RO.KIND,*ci]);self.run_now();pair=self.assert_stage(RC.COMMIT_SET,RC.COMMIT_SET,RC.gate);self.assertTrue(any(k.startswith('rcr:pair:') for k in self.m.d['events']));self.assertFalse(any(k.startswith('src:response-') for k in self.m.d['artifacts']))
        rs=[];ri=[];ps=[];pi=[]
        # Generate both reveal recipes while current owner scope still matches
        # the durable accepted phase-one artifact, before adding raw roots.
        docs=[RC.sign_for_test_or_explicit_reader(RC.signing_reveal(self.context(),self.m,RC.COMMIT_SET,j['id']),self.people[j['reader']],'reveal') for j in order['jobs']]
        for n,(j,doc) in enumerate(zip(order['jobs'],docs)):
            s,i=self.given('reveal-'+str(n),RC.raw_document(doc));rs.append(s);ri.append(i);s,i=self.given('response-'+str(n),raws[j['id']]);ps.append(s);pi.append(i)
        self.stage(RC.REVEAL_SET,[RC.COMMIT_SET,*rs,*ps],[RC.COMMIT_SET,*ri,*pi]);self.stage(RC.REGISTER_KIND,[RC.REVEAL_SET],[RC.REVEAL_SET]);self.stage(RC.COMPARISON_KIND,[RC.REVEAL_SET],[RC.REVEAL_SET]);self.run_now();rev=self.assert_stage(RC.REVEAL_SET,RC.REVEAL_SET,RC.gate);reg=self.assert_stage(RC.REGISTER_KIND,RC.REGISTER_KIND,RC.gate);comp=self.assert_stage(RC.COMPARISON_KIND,RC.COMPARISON_KIND,RC.gate);self.assertEqual([r['did'] for r in reg['entries']],['registered','registered','opened','opened']);self.assertEqual(comp['disagreements'],[]);self.assertEqual(rev['pair_sha256'],pair['pair_sha256']);self.assertFalse(rev['semantic_approved']);self.assertTrue(self.rep['release']['blocked']);self.assertTrue(any(k.startswith('rcr:reveal-pair:') for k in self.m.d['events']))
        # Actual ordinary normalization cannot substitute raw register for the
        # committed/revealed protocol; the separate independent review still owed.
        p=PP.make(story.text_source(self.text,'typed story'),reading=comp['reading'],delivery_rates=(24,48,60));review=RD.review(p,self.people['reviewer'],'disposable independent review after both exact reveals');rvs,rvi=self.given('review',W.canon(review));self.run_now();bind=RC.binding(self.context(),self.m,RO.KIND,RC.REVEAL_SET,RC.REGISTER_KIND,RC.COMPARISON_KIND,pi);src=order['source']['id'];att=RA.create(self.m,src,RC.REGISTER_KIND,pi,rvi,[self.people['reader-a'],self.people['reader-b']],self.people['reviewer'],work_order=RO.KIND,protocol=bind,ctx=self.context());ats,ati=self.given('accountability',W.canon(att));ids=[src,'story-source',RO.KIND,*pi,rvi,ati,RC.REVEAL_SET,RC.REGISTER_KIND,RC.COMPARISON_KIND];deps=['src-story','source-normalization',RO.KIND,*ps,rvs,ats,RC.REVEAL_SET,RC.REGISTER_KIND,RC.COMPARISON_KIND];self.stage('normalize-reading',deps,ids,worker='studio/source_normalization.py',kind='story-reading',output='story-reading.json');self.run_now();R=self.assert_stage('normalize-reading','story-reading',SN.reading_gate);self.assertFalse(R['unresolved']);self.assertTrue(self.rep['release']['blocked'])
if __name__=='__main__':unittest.main(verbosity=2)
