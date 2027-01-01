"""Actual inert canonical chapter native-state recurrence and source-panel
documentary work, not current source grant or signed physical/visual review.
"""
import copy,unittest,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import chapter_global_state_admission as A,chapter_recurrence_review as R
from regress.chapter_global_state_admission import fixture,doc
class Tests(unittest.TestCase):
    def test_actual_chapter_recurrence_work(self):
        with tempfile.TemporaryDirectory() as t:
            for label,actor,locations,props in (('pine','Nia',['gallery','yard'],['clock','pail']),('fir','Sol',['station','hall','station'],['cup','lamp','bench'])):
                h=Path(t).resolve()/label;h.mkdir();a=fixture(h,label,actor,locations,props);d=A.scope(*a);cg,_,work=a[:3];w=d['chapter_recurrence_work']
                self.assertEqual(w,R.work(d,cg,work));self.assertFalse(w['source_panel_coverage_verified']);self.assertTrue(w['local_review_debts']);self.assertTrue(w['rows']);self.assertTrue(w['review_contract']['required'])
                self.assertEqual(len([q for q in w['rows'] if q['role']=='entity']),len(locations)-1);self.assertEqual(len([q for q in w['rows'] if q['role']=='location']),1 if label=='fir' else 0)
                for q in w['rows']:
                    self.assertTrue(q['documentary_identity_evidence_complete']);self.assertTrue(q['previous']['panel_evidence'] and q['current']['panel_evidence']);self.assertIsNone(q['source_explicit_elapsed']);self.assertIsNone(q['actual_transport']);self.assertIsNone(q['actual_diegetic_elapsed']);self.assertFalse(q['actual_physical_state_transfer_verified']);self.assertIsNone(q['source_causal_state_change']);self.assertFalse(q['actual_documentary_review_verified'])
                    self.assertTrue(all(c['diegetic_elapsed'] is None and c['transport'] is None for c in q['crossed_source_cuts']))
                review=dict(rows=[dict(scope=q,decision='INDEPENDENT_CHAPTER_CANONICAL_DOCUMENTARY_IDENTITY_ONLY_NO_STATE_TIME_OR_TRANSFER',observed='Disposable documentary scope schema observation only.') for q in w['rows']],observed='Disposable exact panel identity work response; no actual approval.')
                result=R.validate_decisions(w,review);self.assertTrue(result['documentary_scope_only']);self.assertFalse(result['production_release']);self.assertFalse(result['actual_physical_state_transfer_verified'])
                self.assertRaises(ValueError,R.review_witness,d,doc('state',A.KIND,d),cg,work,review)
                for f in ('panel-hash','missing','wrong-scope','elapsed','transfer','wrong-decision'):
                    z=copy.deepcopy(review)
                    if f=='panel-hash':z['rows'][0]['scope']['previous']['panel_evidence'][0]['crop_sha256']='e'*64
                    elif f=='missing':z['rows'].pop()
                    elif f=='wrong-scope':z['rows'][0]['scope']['current']['local_join']['id']='foreign'
                    elif f=='elapsed':z['rows'][0]['scope']['source_explicit_elapsed']=3
                    elif f=='transfer':z['rows'][0]['scope']['actual_transport']='invented'
                    else:z['rows'][0]['decision']='APPROVE_ACTUAL_PHYSICAL_CAUSE'
                    with self.subTest(fault=f):self.assertRaises(ValueError,R.validate_decisions,w,z)
                for f in ('panel','role','endpoint','omitted','foreign-source','forged-travel'):
                    z=copy.deepcopy(d)
                    if f=='panel':z['scenes'][0]['source_panel_roles'][0]['analysis_sha256']='d'*64
                    elif f=='role':z['scenes'][0]['source_occurrences'][0]['canonical_id']='foreign'
                    elif f=='endpoint':z['source_identity_transitions'][0]['before']['local_entity']='foreign'
                    elif f=='omitted':z['source_identity_transitions'].clear()
                    elif f=='foreign-source':z['source_event']='foreign'
                    else:z['source_identity_transitions'][0]['physical_transfer']='invented'
                    with self.subTest(fault=f):self.assertRaises(ValueError,R.work,z,cg,work)
                print('actual chapter documentary recurrence work',label,'rows',len(w['rows']),'actual physical/time/state proof held',flush=True)
    def test_no_recurrence_does_not_require_documentary_identity_review(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();a=fixture(h,'elm','Mira',['gallery'],['clock']);d=A.scope(*a);w=d['chapter_recurrence_work'];self.assertEqual(w['rows'],[]);self.assertFalse(w['review_contract']['required']);self.assertTrue(w['local_review_debts']);self.assertFalse(w['production_release'])
if __name__=='__main__':unittest.main(verbosity=2)
