"""Two unrelated exact consecutive local source metadata fixtures; existing
header-only source fixtures + disposable permission keys only. No model,
image inspection, media execution or production state approval."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from series import recurring_state_scope as RS,catalog as CAT
from plan import readings as RD
from plan.source_population_work import parse,canon
from chapter_panel_state_scope import reseal
import series_research_continuity as FX
from series import source_text
class Tests(unittest.TestCase):
    def setUp(self):
        self.f=FX.Tests();self.f.setUp();self.addCleanup(self.f.doCleanups)
    def pair(self,series,who,field,old,new):
        _,pair=self.f.pair(series,who,field,old,new)
        q=[source_text.source_text(Path(x['source']['path']).read_bytes(),'chapter-package')[1] for x in pair]
        return q[1],q[0],pair
    def panel_rows(self,d,field):
        return sorted([x for x in d['occurrences'] if x['field']==field],key=lambda x:x['key']['panel'])
    def test_actual_canonical_source_pairs(self):
        for args in [('cedar','Nia','costume','gray coat','blue coat'),('elm','Sol','injury','bandaged wrist','healed wrist')]:
            cur,old,_=self.pair(*args);a,b=canon(cur),canon(old);d=RS.compare(a,b)
            self.assertEqual(d['status'],'HOLD');self.assertFalse(d['previous_approval_independently_verified']);self.assertFalse(d['production_eligible']);self.assertEqual(d['previous_chapter'],1);self.assertEqual(d['chapter'],2)
            first,missing=self.panel_rows(d,args[2]);self.assertEqual(first['status'],'EXPLICIT_CURRENT_SOURCE_SUPERSESSION_CANDIDATE');self.assertEqual(first['previous_context_facts'][0]['value'],args[3]);self.assertEqual(first['current_panel_claims'][0]['value'],args[4]);self.assertEqual(first['supersession_paths'][0]['chain'],['claim-2','claim-1']);self.assertEqual(missing['status'],'CURRENT_STATE_NOT_ESTABLISHED_NO_HISTORICAL_CARRY')
            self.assertTrue(all(x['selected_state'] is None and not x['physical_transition_proven'] and not x['prior_approval_transferred'] for x in d['occurrences']))
            self.assertTrue(RS.verify(a,b,canon(d)))
    def test_source_contradiction_identity_future_and_forged_output(self):
        cur,old,_=self.pair('amber','Oren','condition','injured','recovered')
        def catalog(q):return q['chapter_context']['world_reference']['catalog_as_of']
        def repin(q):
            a=catalog(q);a['answer_sha256']=CAT.sha_obj({k:v for k,v in a.items() if k!='answer_sha256'});return reseal(q)
        q=copy.deepcopy(cur);a=catalog(q);next(x for x in a['facts'] if x['id']=='claim-2')['supersedes']=None;d=RS.compare(repin(q),canon(old));self.assertEqual(self.panel_rows(d,'condition')[0]['status'],'UNSUPPORTED_OR_CONTRADICTED_STATE_CHANGE_REVIEW')
        q=copy.deepcopy(cur);a=catalog(q);next(x for x in a['superseded'] if x['id']=='claim-1')['value']='rewritten';d=RS.compare(repin(q),canon(old));self.assertIn('PREVIOUS_CATALOG_ASSERTION_MISSING_OR_REWRITTEN',{v['code'] for v in d['holds']});self.assertEqual(self.panel_rows(d,'condition')[0]['status'],'PRIOR_SOURCE_STATE_HISTORY_CHANGED')
        q=copy.deepcopy(cur);a=catalog(q);new=next(x for x in a['facts'] if x['id']=='claim-2');fork=copy.deepcopy(new);fork['id']='competing-successor';a['facts'].append(fork);d=RS.compare(repin(q),canon(old));self.assertEqual(self.panel_rows(d,'condition')[0]['status'],'UNSUPPORTED_OR_CONTRADICTED_STATE_CHANGE_REVIEW')
        q=copy.deepcopy(cur);c=q['chapter_context'];e=c['registry_context']['amber:oren'];e['name']=None;d=RS.compare(reseal(q),canon(old));self.assertIn('RECURRING_IDENTITY_REVIEW_REQUIRED',{v['code'] for v in d['holds']});self.assertTrue(all(x['status']=='UNRESOLVED_RECURRING_OCCURRENCE_IDENTITY' for x in self.panel_rows(d,'condition')))
        q=copy.deepcopy(cur);c=q['chapter_context'];e=c['registry_context']['amber:oren'];e['evidence']=[x for x in e['evidence'] if x['chapter']==2];d=RS.compare(reseal(q),canon(old));self.assertIn('RECURRING_IDENTITY_REVIEW_REQUIRED',{v['code'] for v in d['holds']})
        q=copy.deepcopy(cur);a=catalog(q);next(x for x in a['facts'] if x['id']=='claim-2')['spans'][0]['chapter']=3
        with self.assertRaises(ValueError):RS.compare(repin(q),canon(old))
        with self.assertRaisesRegex(RS.Refused,'preceding'):RS.compare(canon(old),canon(cur))
        q=copy.deepcopy(cur);c=q['chapter_context'];c['edition']='foreign'
        with self.assertRaisesRegex(RS.Refused,'foreign'):RS.compare(reseal(q),canon(old))
        d=RS.compare(canon(cur),canon(old));d['occurrences'][0]['selected_state']='recovered'
        with self.assertRaises(RS.Refused):RS.verify(canon(cur),canon(old),canon(d))
if __name__=='__main__':unittest.main(verbosity=2)
