"""Dummy local source bytes and metadata-only controls. No audio or codecs."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
from finish import sound_assets as A
from manifest import Manifest
import gateset as GS
import keys
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.h=Path(self.tmp.name).resolve();self.m=Manifest(self.h/'manifest.json',project='original metadata fixture');self.put('proof','data',None,raw=b'Original fixture rights declaration; dummy bytes, no actual asset clearance.')
        self.put('blob','local-sfx-source',None,raw=b'not a media file; original inert dummy fixture')
        self.rights=dict(format='local-sfx-rights-1',asset_sha256=self.ref('blob')['sha256'],basis='USER_ORIGINAL_AUTHORIZED',grantor='synthetic owner fixture',title='fixture declaration',issued_on='2026-01-01',scope=dict(commercial=True,synchronization=True,redistribution=True,territory='worldwide',expiry=None),attribution=None,proof=self.ref('proof'))
        self.put('rights','data',self.rights)
        self.E=dict(format='sound-editorial-1',authority='SOURCE_AND_NATIVE_EDITORIAL_WORK_ORDERS_ONLY',sample_rate=48000,rates=[24,48,60],samples_per_channel=48000,source_events=[],environment=[],object_events=[],cues=[dict(id='step',kind='footstep',material='stone',cause=dict(type='contact',id='foot',i=5,phase='acquire'),samples=[1000,5800],status='CANDIDATE_EXACT_CAUSE',reasons=[],voice_overlap=[])])
        self.put('editorial','sound-editorial',self.E)
        a=dict(id='step-01',blob=self.ref('blob'),rights=self.ref('rights'),class_='footstep',material='stone',supplied_by='synthetic fixture owner',original_locator='local authorized fixture',acquired_on='2026-01-02',duration_samples=9600,onset_sample=240)
        a['class']=a.pop('class_');self.Q=dict(format=A.REQUEST,editorial=self.ref('editorial'),assets=[a],assignments=[dict(cue='step',asset='step-01',asset_offset_samples=240)])
        self.put('request','data',self.Q)
    def put(self,i,k,d,raw=None,parents=(),draft=False,guards=()):
        p=self.h/(i+('.txt' if i=='proof' else '.bin' if i=='blob' else '.json'));p.write_bytes(A.W.canon(d) if raw is None else raw);self.m.register(i,k,p.name,parents=parents,draft=draft,guard_parents=guards)
    def ref(self,i):
        a=self.m.d['artifacts'][i];return {k:a[k] for k in ('id','version','fp','sha256')}
    def entries(self):
        return {i:dict(path=str(self.m.file(i)),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draws=a.get('draws'),draft=bool(a.get('draft'))) for i,a in self.m.d['artifacts'].items() if i!='out'}
    def test_exact_registered_metadata(self):
        D=A.selected(self.entries());self.assertFalse(D['production_eligible']);self.assertEqual(D['bindings'][0]['film_samples'],[1000,5800]);self.assertEqual(D['bindings'][0]['asset_samples'],[240,5040]);self.assertEqual(D['bindings'][0]['status'],'HOLD')
        self.assertIn('unmeasured/unsupported local PCM structure; no verified duration',D['catalog'][0]['issues'])
        ids=list(self.entries());self.put('out',A.KIND,D,parents=ids,draft=True);c=GS.Ctx(R,{},self.m.file('out'),m=self.m,id='out')
        self.assertEqual([x['verdict'] for x in A.gate(c)],['PASS','NEEDS REVIEW'])
        self.assertIn('source scope missing',A.gate(c)[1]['observed'])
        # Tampering output cannot pass replay.
        D['bindings'][0]['status']='CANDIDATE_LOCAL_BINDING';self.put('out',A.KIND,D,parents=ids,draft=True);self.assertEqual(A.gate(c)[0]['verdict'],'FAIL')
        self.put('out',A.KIND,D,parents=[i for i in ids if i!='blob'],guards=['blob'],draft=True);self.assertEqual(A.gate(c)[0]['verdict'],'FAIL')
    def test_mock_only_candidate_and_overlap(self):
        # No actual WAV is constructed. Simulate a valid measured PCM header
        # solely to exercise candidate offset arithmetic, never media authority.
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        with patch.object(A,'pcm_header',return_value=meta):
            D=A.selected(self.entries())
            self.assertEqual(D['bindings'][0]['status'],'CANDIDATE_LOCAL_BINDING');self.assertTrue(D['bindings'][0]['requires_independent_listening']);self.assertFalse(D['production_eligible'])
            E=copy.deepcopy(self.E);E['cues'][0]['voice_overlap']=['narrator'];B=A.bind(E,{x['id']:x for x in D['catalog']},self.Q['assignments'])
            self.assertEqual(B[0]['status'],'HOLD')
    def test_required_attribution_registered_hold(self):
        from finish import reviewed_sound as RS,local_sfx_mix as L
        text='Credit: Original fixture creator — exact line.\nLicense fixture'
        r=copy.deepcopy(self.rights);r['attribution']=text;self.put('rights','data',r)
        Q=copy.deepcopy(self.Q);Q['assets'][0]['rights']=self.ref('rights');self.put('request','data',Q)
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        with patch.object(A,'pcm_header',return_value=meta):
            D=A.selected(self.entries());b=D['bindings'][0];q=D['attribution_requirements'][0]
            self.assertEqual(q['text'],text);self.assertEqual(q['rights'],self.ref('rights'));self.assertEqual(q['proof'],self.ref('proof'));self.assertIsNone(q['verified_delivery'])
            self.assertEqual(q['cues'],['step']);self.assertEqual(b['status'],'HOLD')
            cat={a['id']:a for a in D['catalog']};ed=dict(self.E,unheard=[],voice_slots=[])
            tasks=RS.obligations(ed,cat,D['bindings']);self.assertEqual(next(x for x in tasks if x['id'].startswith('attribution:'))['allowed'],[])
            with self.assertRaisesRegex(ValueError,'delivery attribution unfulfilled'):L.plan_data(D,ed)
            ids=list(self.entries());self.put('out',A.KIND,D,parents=ids,draft=True);c=GS.Ctx(R,{},self.m.file('out'),m=self.m,id='out')
            self.assertEqual(A.gate(c)[0]['verdict'],'PASS')
            rows=A.binding_rights_gate(c);self.assertTrue(any(x['entity'].startswith('attribution:') and x['verdict']=='NEEDS REVIEW' for x in rows))
            bad=copy.deepcopy(D);bad['attribution_requirements']=[];self.put('out',A.KIND,bad,parents=ids,draft=True)
            self.assertEqual(A.gate(c)[0]['verdict'],'FAIL')
    def test_missing_or_forged_credit_terms(self):
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        with patch.object(A,'pcm_header',return_value=meta):
            d=A.selected(self.entries());self.assertEqual(d['attribution_requirements'],[])
            cat={a['id']:a for a in d['catalog']};b=copy.deepcopy(d['bindings']);b[0]['attribution_requirement']['verified_delivery']='forged credit'
            with self.assertRaisesRegex(ValueError,'attribution obligation'):A.attribution_requirements(cat,b)
            r=copy.deepcopy(self.rights);del r['attribution'];self.put('rights','data',r)
            Q=copy.deepcopy(self.Q);Q['assets'][0]['rights']=self.ref('rights');self.put('request','data',Q)
            with self.assertRaises(ValueError):A.selected(self.entries())
    def test_faults(self):
        for change in ('duplicate','phantom','music','foreign_material','overrun','wrong_onset','stale'):
            Q=copy.deepcopy(self.Q)
            if change=='duplicate':Q['assignments']*=2
            if change=='phantom':Q['assignments'][0]['cue']='invented'
            if change=='music':Q['assets'][0]['class']='music'
            if change=='foreign_material':Q['assets'][0]['material']='metal'
            if change=='overrun':Q['assignments'][0]['asset_offset_samples']=9600
            if change=='wrong_onset':Q['assignments'][0]['asset_offset_samples']=0
            if change=='stale':Q['assets'][0]['blob']['sha256']='a'*64
            self.put('request','data',Q)
            if change in ('duplicate','phantom','music','stale'):
                with self.assertRaises(ValueError):A.selected(self.entries())
            else:self.assertEqual(A.selected(self.entries())['bindings'][0]['status'],'HOLD')
    def test_rights_and_byte_identity(self):
        r=copy.deepcopy(self.rights);r['asset_sha256']='b'*64;self.put('rights','data',r);Q=copy.deepcopy(self.Q);Q['assets'][0]['rights']=self.ref('rights');self.put('request','data',Q)
        with self.assertRaisesRegex(ValueError,'another file'):A.selected(self.entries())
    def test_source_gate(self):
        c=GS.Ctx(R,{},self.m.file('blob'),m=self.m,id='blob')
        self.assertEqual(A.source_gate(c)[0]['verdict'],'NEEDS REVIEW')
        self.m.file('blob').write_bytes(b'changed local dummy')
        self.assertEqual(A.source_gate(c)[0]['verdict'],'FAIL')
    def test_source_signed_review(self):
        # Reuse inert test metadata with a separate disposable trust registry.
        # PCM structure is mocked only, no audio generated, no real approval.
        o=self.h/'separate-project';o.mkdir();trust,people=keys.make(self.h/'throwaway',{'owner':'owner','reviewer':'reviewer'})
        m=Manifest(o/'manifest.json','original source review fixture',trust=trust)
        for i in ('blob','proof','rights'):
            b=self.m.d['artifacts'][i];p=o/self.m.file(i).name;p.write_bytes(self.m.file(i).read_bytes());m.register(i,b['kind'],p.name)
        m.source('inert fixture source scope',True,by=people['owner'])
        asset=self.Q['assets'][0];C=GS.Ctx(R,{},m.file('blob'),m=m,id='blob')
        meta=dict(rate=48000,channels=1,samples_per_channel=9600,encoding='PCM16LE_RIFF_WAVE')
        with patch.object(A,'pcm_header',return_value=meta):
            self.assertEqual(A.source_gate(C)[0]['verdict'],'PASS')
            self.assertEqual(A.source_review_gate(C)[0]['verdict'],'NEEDS REVIEW')
            for k,g,rv,who in [('rights','source-rights',A.SOURCE_RIGHTS,'owner'),('listening','source-listening',A.SOURCE_LISTEN,'reviewer')]:
                e=A.source_review_row(m,'blob',asset,k);m.record('blob',g,'PASS',[e],rv,by=people[who])
            self.assertEqual(A.source_review_gate(C)[0]['verdict'],'PASS',A.source_review_gate(C));self.assertTrue(A.verify_source_reviews(m,asset))
            bad=dict(asset,material='metal')
            with self.assertRaisesRegex(ValueError,'another asset'):A.verify_source_reviews(m,bad)
            e=A.source_review_row(m,'blob',asset,'listening');m.record('blob','source-listening','PASS',[e],A.SOURCE_LISTEN,by=people['owner'])
            self.assertEqual(A.source_review_gate(C)[0]['verdict'],'FAIL')
            # Restore independently signed listening but change/re-register
            # source rights evidence; old source scope cannot authorize.
            m.record('blob','source-listening','PASS',[e],A.SOURCE_LISTEN,by=people['reviewer'])
            m.file('proof').write_text('changed documentary claim');m.register('proof','data',m.file('proof').name)
            self.assertEqual(A.source_review_gate(C)[0]['verdict'],'FAIL')
    def test_unassigned_and_no_generic_sound(self):
        self.Q['assignments']=[];self.put('request','data',self.Q);D=A.selected(self.entries());self.assertEqual(D['bindings'][0]['status'],'HOLD');self.assertIsNone(D['bindings'][0]['asset'])
        self.Q['assets']=[];self.Q['assignments']=[];self.assertIsNone(A.pcm_header(b'not wave'))
if __name__=='__main__':unittest.main()
