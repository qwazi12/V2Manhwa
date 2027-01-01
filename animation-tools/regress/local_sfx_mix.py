"""Numerical array / metadata controls only. Never execute codec or create sound."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
from finish import local_sfx_mix as L,sound_assets as A
import sound_worker as SW
from manifest import Manifest
import keys
class Tests(unittest.TestCase):
    def fixture(self):
        pin=dict(id='original',version=1,fp='a'*64,sha256='b'*64);rights=dict(id='rights',version=1,fp='c'*64,sha256='d'*64);cause=dict(type='contact',id='heel',i=1)
        c=dict(id='one',kind='footstep',status='CANDIDATE_EXACT_CAUSE',reasons=[],voice_overlap=[],samples=[2,5],cause=cause)
        a=dict(id='asset',blob=pin,rights=rights,class_='footstep',issues=[],measured_pcm=dict(samples_per_channel=5),onset_sample=1);a['class']=a.pop('class_');a['rights_record']=dict(format='local-sfx-rights-1',asset_sha256=pin['sha256'],attribution=None,proof=dict(id='proof',version=1,fp='e'*64,sha256='f'*64));a['attribution_requirement']=A.attribution_record(a)
        d=dict(format=A.FORMAT,authority='LOCAL_BYTES_AND_EDITORIAL_CANDIDATES_ONLY',samples_per_channel=8,sample_rate=48000,rates=[24,48,60],catalog=[a],bindings=[dict(cue='one',asset='asset',status='CANDIDATE_LOCAL_BINDING',reasons=[],asset_source=pin,rights_source=rights,cause=cause,film_samples=[2,5],asset_samples=[1,4],attribution_requirement=a['attribution_requirement'])],attribution_requirements=[],unresolved=[])
        e=dict(samples_per_channel=8,sample_rate=48000,rates=[24,48,60],cues=[c],voice_slots=[dict(id='narrator',samples=[5,8])])
        v=np.array([[0,0]]*5+[[11,12]]*3,dtype='<i2');z=np.array([[1],[2],[3],[4],[5]],dtype='<i2')
        return d,e,v,z
    def test_numeric(self):
        d,e,v,z=self.fixture();P=L.plan_data(d,e);r=L.numerical_mix(P,{'original':z},v)
        self.assertEqual(r['mix'].tolist(),[[0,0],[0,0],[2,2],[3,3],[4,4],[11,12],[11,12],[11,12]])
        self.assertEqual(r['voice'].tolist(),v.tolist());self.assertFalse(P['production_eligible']);self.assertEqual(P['cues'][0]['asset_samples'],[1,4])
        # Ordinary worker has explicit new route, refusal before any source access.
        with patch.object(L,'derive') as x:
            with self.assertRaisesRegex(ValueError,'build-only'):SW.compute_local(None,None,None,approved_media=False)
            x.assert_not_called()
    def test_faults(self):
        for fault in ('missing','duplicate','early','overlap','held','music','material'):
            d,e,v,z=self.fixture()
            if fault=='missing':d['bindings']=[]
            if fault=='duplicate':d['bindings']*=2
            if fault=='early':d['bindings'][0]['asset_samples']=[0,3]
            if fault=='overlap':e['voice_slots'][0]['samples']=[4,8]
            if fault=='held':d['bindings'][0]['status']='HOLD'
            if fault=='music':d['catalog'][0]['class']='music'
            if fault=='material':e['cues'][0]['material']='stone';d['catalog'][0]['material']='wood'
            with self.assertRaises(ValueError):L.plan_data(d,e)
        d,e,v,z=self.fixture();P=L.plan_data(d,e)
        with self.assertRaises(ValueError):L.numerical_mix(P,{},v)
        z[:]=32767
        with self.assertRaisesRegex(ValueError,'clips'):L.numerical_mix(P,{'original':z},v)
    def test_signed_exact_owner_and_independent_reviewer(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();o=h/'out';o.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','reviewer':'reviewer'});m=Manifest(o/'manifest.json','synthetic metadata',trust=trust)
            def put(i,k,d,parents=()):
                p=o/(i+'.json');p.write_bytes(A.W.canon(d));m.register(i,k,p.name,parents=parents)
            put('original','local-sfx-source',{'dummy':True});put('rights','data',{'claim':'fixture'})
            d,e,_,_=self.fixture();d['catalog'][0].update(material='stone',supplied_by='fixture',original_locator='fixture',acquired_on='2026-01-01',duration_samples=5);d['parents']={i:dict(kind=m.d['artifacts'][i]['kind']) for i in ('original','rights')};put('binding',A.KIND,d,['original','rights'])
            m.source('inert local fixture only',True,by=people['owner'])
            def make(kind,principal):
                S=people[principal];r=dict(format=L.REVIEW,kind=kind,payload=L.review_payload(m,'binding',d,kind),by=S.principal,key_id=S.id,event=kind+'-unique',time='fixture-test-time')
                F=L.review_facts(m,'binding',d,kind,r);r['sig']=S.sign(L.SG.canon(F));put(kind+'-review','data',r,['binding'])
            make('rights','owner');make('listening','reviewer');reviews=dict(rights='rights-review',listening='listening-review')
            with patch.object(A,'verify_source_reviews',return_value=True):L.authorization(m,'binding',d,reviews)
            bad=copy.deepcopy(d);bad['bindings'][0]['asset_samples']=[0,3]
            with patch.object(A,'verify_source_reviews',return_value=True),self.assertRaisesRegex(ValueError,'stale'):L.authorization(m,'binding',bad,reviews)
            make('listening','owner')
            with patch.object(A,'verify_source_reviews',return_value=True),self.assertRaisesRegex(ValueError,'separately enrolled'):L.authorization(m,'binding',d,reviews)
if __name__=='__main__':unittest.main()
