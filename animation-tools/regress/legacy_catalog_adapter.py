"""Actual catalog/permission controls; entirely synthetic JSON, disposable keys."""
import copy,json,tempfile,unittest
from pathlib import Path
from a1_series_catalog import Fixture,keys,T,LATER,digest,C
from series import legacy_catalog_adapter as A

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();p=Path(self.tmp.name).resolve()
        self.trust,self.people=keys.make(p/'keys',{'owner':'owner'})
        self.f=Fixture(p/'orchard','orchard',self.people['owner'],self.trust)
        self.b={'series_id':'orchard','canonical_title':'Original story','characters':[{'name':'Synthetic','aliases':['Alias'],'visual_cues':'blue'}],
                'research':{'sources':[{'url':'https://example.invalid/private','tier':'official'}],'claims':[{'text':'future secret only', 'sources':[0]}],'story_verified':True}}
        self.binding={'slot':'characters/0/visual_cues','value_sha256':C.sha_obj('blue'),'fact_id':'early','subject':'actor','field':'color'}
    def tearDown(self):self.tmp.cleanup()
    def runit(self,**kw):
        raw=json.dumps(self.b).encode()
        defaults=dict(series_id='orchard',chapter=1,at=T,checked_at=T,catalog=self.f.c,catalog_sha=self.f.c['catalog_sha256'],manifests=self.f.manifests,resolver=self.f.resolver(),verify=self.f.verify,bindings=[self.binding])
        defaults.update(kw);return A.compare(raw,digest(raw),**defaults)
    def test_exact_existing_fact_and_no_leak(self):
        r=self.runit();self.assertEqual(r['status'],'NEEDS REVIEW');self.assertEqual([x['catalog_fact'] for x in r['rows'] if x['catalog_fact']],['early'])
        self.assertEqual(len(r['assets']),1);self.assertNotIn('future secret',json.dumps(r));self.assertNotIn('https://',json.dumps(r))
        self.assertEqual(r,self.runit())
    def test_incomplete_prior_inventory(self):
        with self.assertRaises(A.AdapterError):self.runit(chapter=2,manifests=self.f.manifests[1:])
    def test_invalid_hash_or_scope(self):
        with self.assertRaises(A.AdapterError):self.runit(catalog_sha='0'*64)
        with self.assertRaises(A.AdapterError):self.runit(series_id='foreign')
        with self.assertRaises(A.AdapterError):self.runit(checked_at='2026-12-01T00:00:00Z')
    def test_ambiguous_alias_and_wrong_value(self):
        self.b['characters'].append({'name':'Alias'})
        self.assertFalse(any(x['catalog_fact'] for x in self.runit()['rows']))
        self.b['characters'].pop();x=dict(self.binding,subject='other')
        self.assertFalse(any(y['catalog_fact'] for y in self.runit(bindings=[x])['rows']))
    def test_future_and_conflict(self):
        x=dict(self.binding,fact_id='future',field='secret')
        self.assertFalse(any(y['catalog_fact'] for y in self.runit(bindings=[x])['rows']))
        C.add_fact(self.f.c,'other','actor','color','red',[C.span(self.f.c,1,'page001_panel_002')])
        self.assertFalse(any(y['catalog_fact'] for y in self.runit()['rows']))
    def test_asset_and_source_staleness(self):
        Path(self.f.map[self.f.c['assets'][0]['locator']]).write_text('changed')
        self.assertEqual(self.runit()['assets'],[])
        Path(self.f.manifests[0]['pages'][0]['path']).write_text('changed')
        r=self.runit();self.assertFalse(r['complete_source_inventory']);self.assertFalse(any(x['catalog_fact'] for x in r['rows']))
    def test_revoke_now(self):
        C.revoke(self.f.c,'grant','owner',LATER,'original test revocation')
        r=self.runit(checked_at=LATER);self.assertFalse(r['complete_source_inventory']);self.assertFalse(r['assets'])
    def test_unbound_and_advisory(self):
        self.assertFalse(any(x['catalog_fact'] for x in self.runit(bindings=[])['rows']))
        with self.assertRaises(A.AdapterError):self.runit(bindings=[dict(self.binding,slot='research/claims/0')])
        self.b['research']['claims'][0]['sources']=[99]
        with self.assertRaises(A.AdapterError):self.runit()
    def test_unverified_permission(self):
        with self.assertRaises(A.AdapterError):self.runit(verify=lambda _:True)

if __name__=='__main__':unittest.main()
