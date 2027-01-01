"""Exact signed media permission. Disposable keys, no media/codec/provider."""
import copy,datetime,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import keys,run as R
from manifest import Manifest
from studio import media_authority as A,signer as SG
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.d=Path(self.t.name).resolve()
        self.trust,self.people=keys.make(self.d/'keys',{'owner':'owner','reviewer':'reviewer'})
        self.out=self.d/'out';self.out.mkdir();self.m=Manifest(self.out/'manifest.json','fixture',trust=self.trust)
        (self.out/'story.txt').write_text('metadata only')
        self.m.register('source','data','story.txt');self.m.source('fixture',True,by=self.people['owner'],note='disposable source')
        self.project=dict(name='fixture',fps=[24,48,60],stages=[dict(id='finish',run=['{py}',R.MUX_WORKER,'master'],inputs=['source'],makes=[dict(id='final',kind='film',path='masters/24/master.mov',fps=24)])])
        self.raw=SG.canon(self.project);self.now=datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    def grant(self,who='owner',ids=['finish'],tools=None):
        i=self.now.strftime('%Y-%m-%dT%H:%M:%SZ');e=(self.now+datetime.timedelta(minutes=5)).strftime('%Y-%m-%dT%H:%M:%SZ')
        p=A.payload(self.m,self.project,self.raw,ids,tools,i,e,R.coordinator_mode,R.MEDIA_MODES)
        k=self.people[who]
        d=dict(payload=p,by=k.principal,key_id=k.id,event='fixture-media-'+who,time=i)
        d['sig']=k.sign(SG.canon(A.facts(p,d)))
        return d
    def test_no_boolean_scope_any_media_mode(self):
        with patch.object(R,'_run',side_effect=AssertionError('worker invoked')):
            rep,code=R.run(self.d/'missing.json',self.out,quiet=True,approved_media=True)
            self.assertEqual(code,3);self.assertEqual(rep['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
        for mode in R.MEDIA_MODES:
            with self.subTest(mode=mode),self.assertRaisesRegex(A.Refused,'no independently signed'):
                R.coordinator_call(mode,self.m,self.project,[],[],None,approved_media=True)
    def test_actual_disposable_owner_signature_and_stage_token(self):
        d=self.grant()
        self.assertEqual(A.verify(self.m,self.project,self.raw,d,None,R.coordinator_mode,R.MEDIA_MODES,now=self.now),d['payload'])
        with A.scope(d,self.raw,None,R.coordinator_mode,R.MEDIA_MODES):
            with self.assertRaisesRegex(A.Refused,'pinned enrolled production trust'):
                with A.stage_scope(self.m,self.project,'master',self.project['stages'][0]['makes'][0]):self.fail('fixture registry cannot create real media scope')
            with self.assertRaises(A.Refused):A.active('master')
        with self.assertRaises(A.Refused):A.active('master')
    def test_reviewer_tampering_stage_and_expiry_refused(self):
        d=self.grant('reviewer')
        with self.assertRaises(A.Refused):A.verify(self.m,self.project,self.raw,d,None,R.coordinator_mode,R.MEDIA_MODES,now=self.now)
        d=self.grant();wrong=copy.deepcopy(d);wrong['payload']['stages'][0]['mode']='raster'
        with self.assertRaises(A.Refused):A.verify(self.m,self.project,self.raw,wrong,None,R.coordinator_mode,R.MEDIA_MODES,now=self.now)
        with self.assertRaises(A.Refused):A.verify(self.m,self.project,self.raw,d,None,R.coordinator_mode,R.MEDIA_MODES,now=self.now+datetime.timedelta(minutes=6))
        with self.assertRaises(A.Refused):A.verify(self.m,self.project,self.raw+b' ',d,None,R.coordinator_mode,R.MEDIA_MODES,now=self.now)
        with self.assertRaises(A.Refused):A.verify(self.m,self.project,self.raw,d,{'fake':'changed tools'},R.coordinator_mode,R.MEDIA_MODES,now=self.now)
        (self.out/'story.txt').write_text('changed source')
        with self.assertRaises(A.Refused):A.verify(self.m,self.project,self.raw,d,None,R.coordinator_mode,R.MEDIA_MODES,now=self.now)
if __name__=='__main__':unittest.main()
