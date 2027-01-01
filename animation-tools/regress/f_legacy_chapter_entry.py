"""Real chapter entry, existing signed catalog and optional pinned legacy metadata.
No source media decoded or generated; base fixture uses header-only local records."""
import json,unittest
from pathlib import Path
import f_chapter_project_entry as F
from f_chapter_project_entry import j,sha,RB,E,C,RD,T

class LegacyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):F.Tests.setUpClass.__func__(cls)
    @classmethod
    def tearDownClass(cls):F.Tests.tearDownClass.__func__(cls)
    def setUp(self):F.Tests.setUp(self)
    make_manifest=F.Tests.make_manifest
    chapter=F.Tests.chapter
    def prepare(self,*,unknown=False,wrong=False):
        spec=self.chapter()
        legacy={'series_id':'cedar','world_setting':{'location':'room'}}
        if unknown:legacy['research']={'story_so_far':'FUTURE SECRET','sources':[{'url':'https://example.invalid/private'}],'claims':[{'text':'FUTURE SECRET','sources':[0]}]}
        binding=dict(slot='world_setting/location',value_sha256=C.sha_obj('room'),fact_id='future-fact' if wrong else 'current-fact',subject='mira',field='location')
        spec['source']['legacy_research']={'record':j(self.d/'legacy.json',legacy),'bindings':j(self.d/'bindings.json',dict(format='legacy-catalog-bindings-1',bindings=[binding]))}
        return spec
    def go(self,s,when=T):
        b=RB.canon(s);return E.entry(b,sha(b),self.d,trust=self.trust,checked_at=when)
    def test_actual_reader_context_exact_match_and_time_stability(self):
        s=self.prepare();r=self.go(s)
        q=json.loads((self.d/'cedar-reader-request.json').read_bytes());x=q['chapter_context']['world_reference']['legacy_research']
        self.assertEqual(x['matched_catalog_fact_ids'],['current-fact']);self.assertEqual(x['held_slots'],0)
        self.assertEqual(r['source']['legacy_research'],x);RD.chapter_contract(q,q['text'])
        s['name']='later';self.go(s,'2026-12-31T00:01:00Z')
        q2=json.loads((self.d/'later-reader-request.json').read_bytes())
        self.assertEqual(q,q2)
    def test_unverified_future_legacy_data_no_text_exposure(self):
        s=self.prepare(unknown=True,wrong=True);r=self.go(s)
        q=json.loads((self.d/'cedar-reader-request.json').read_bytes())
        self.assertIn({'code':'LEGACY_RESEARCH_CONTEXT_UNRESOLVED'},q['chapter_context']['unresolved'])
        self.assertEqual(q['chapter_context']['world_reference']['legacy_research']['matched_catalog_fact_ids'],[])
        self.assertNotIn('FUTURE SECRET',json.dumps(q));self.assertNotIn('future-fact',json.dumps(q));self.assertNotIn('example.invalid/private',json.dumps(q))
        self.assertEqual(r['status'],'BLOCKED');self.assertIsNone(r['candidate_plan'])
    def test_tampered_legacy_pin_refused(self):
        s=self.prepare();Path(s['source']['legacy_research']['record']['path']).write_text('{}')
        with self.assertRaises(ValueError):self.go(s)
        self.assertFalse((self.d/'cedar-reader-request.json').exists())
    def test_catalog_authority_first(self):
        s=self.prepare();s['source']['permission_records']={}
        # If optional legacy is stale but source permission absent, no
        # reader request or legacy parse happens.
        Path(s['source']['legacy_research']['record']['path']).write_text('invalid')
        r=self.go(s);self.assertEqual(r['source']['code'],'SOURCE_PERMISSION_OR_BYTES')
        self.assertFalse((self.d/'cedar-reader-request.json').exists())

if __name__=='__main__':unittest.main()
