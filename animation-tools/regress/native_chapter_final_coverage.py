"""Catalog-source semantic projection controls, disposable inputs only.
Pure projection is deliberately not a live gate; live() must independently
replay current registered A proof before calling it. No art, audio or release.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import native_chapter_final_coverage as C,obligations as O
from series import approved_chapter_coverage as A,chapter_coverage_record as CH
from regress.a1_series_catalog import Fixture,P1,P2
import keys,registry as REG
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.h=Path(t.name).resolve();self.trust,self.people=keys.make(self.h/'trust',{'owner':'owner','reviewer':'reviewer'})
        self.reg=REG.Registry()
    def data(self,k):
        f=Fixture(self.h/k,k,self.people['owner'],self.trust);p=f.plan()
        if k=='harbor':
            p['events'][0].update(actor='dock-worker',recipient=None,props=['rope']);p['events'][1].update(actor='dock-worker')
        d=dict(format=CH.RULES,production_blocking=True,assembly_sha256=None,coverage=f.cov(),semantic_findings=f.sem(p),downstream=f.downstream())
        return dict(coverage=d,numeric=A.evaluate(d))
    def test_actual_catalog_units_projection_retires_only_source_representation(self):
        for k in ('orchard','harbor'):
            proof=self.data(k);rows=C.units(proof);self.assertEqual(set(rows),C.RULES)
            aliases={'001_001':dict(panel=P1),'001_002':dict(panel=P2)}
            raw=O.problem('STORY NOT SHOWN','001_001','this panel is in the story and the plan neither shows it nor says specifically why it is left out')
            foreign=O.problem('STORY NOT SHOWN','999_999',raw['detail'])
            old=dict(rule='CAT-COV-01',entity='001_001',artifact='plan',role='plan',picture=False,units={'001_001'})
            other=[dict(old,rule='coverage/COV-04'),dict(old,artifact='foreign'),dict(old,picture=True),dict(old,entity='other')]
            P=dict(entities=[],problems=[raw,foreign],obligations=[old,*other])
            wrap=dict(key='disposable-pure-test-no-live-proof',rule=C.WRAPPER)
            Q,answers,consumed=C.project(P,self.reg,'plan','approved',proof,aliases,wrap,[wrap])
            self.assertTrue(all(o in Q['obligations'] for o in other));self.assertNotIn(old,Q['obligations'])
            self.assertEqual(Q['problems'],[foreign]);audit=Q['native_chapter_source_projection'];self.assertEqual(audit['retired_alias_problems'],[raw])
            self.assertFalse(audit['rendered_visual_verified']);self.assertFalse(audit['narration_verified']);self.assertFalse(audit['production_release'])
            self.assertEqual(len(answers),6);self.assertEqual(consumed,{wrap['key']:wrap})
            for o in Q['obligations']:
                if o.get('native_chapter_scope'):self.assertFalse(o['picture']);self.assertEqual(o['role'],'plan')
            self.assertEqual(len(P['obligations']),5);self.assertEqual(P['problems'],[raw,foreign])
            with self.assertRaises(ValueError):C.project(P,self.reg,'plan','approved',proof,aliases,wrap,[wrap,dict(rule='CAT-COV-02',verdict='FAIL')])
    def test_reconcile_uses_wrapper_once_and_preserves_gap(self):
        for k in ('orchard','harbor'):
            proof=self.data(k);aliases={'001_001':dict(panel=P1),'001_002':dict(panel=P2)}
            # This is deliberately a pure mocked wrapper consumer control;
            # C.live in the next test separately rechecks actual provenance.
            raw=dict(key='disposable-pure-wrapper',rule=C.WRAPPER,entity='approved',verdict='PASS',evidence={})
            row=dict(raw,gate='approved-chapter-coverage')
            P=dict(name=k,entities=[],problems=[],obligations=[],files={},seen={},waivers=[])
            Q,a,c=C.project(P,self.reg,'plan','approved',proof,aliases,raw,[row])
            r=O.reconcile(Q,[row],self.reg,native_chapter=(a,c))
            self.assertEqual(len(a),6)
            for x in r['obligations']:
                if (x['rule'],x['entity']) not in a:
                    # Registry gaps for the nominal zero-omission row may
                    # remain. Exact data must not erase that obligation.
                    self.assertEqual(x['rule'],'CAT-COV-04');self.assertTrue(x['gaps']);self.assertEqual(x['state'],O.MISSING);continue
                self.assertEqual(x['state'],O.REVIEW if x['gaps'] else O.MET)
                self.assertEqual(x['original_keys'],[raw['key']])
            for bad in ([],[dict(row,gate='foreign-gate')],[dict(row,not_run='stale')],[dict(row,verdict='FAIL')]):
                q=O.reconcile(Q,bad,self.reg,native_chapter=(a,c))
                self.assertTrue(all(x['state']==O.MISSING for x in q['obligations']))
                self.assertNotEqual(q['verdict'],'PASS')
            q=O.reconcile(Q,[row,row],self.reg,native_chapter=(a,c))
            self.assertNotEqual(q['verdict'],'PASS')
            self.assertTrue(any(x['code'] in ('UNREGISTERED ENTITY','DUPLICATE KEY') for x in q['problems']))
    def test_foreign_duplicate_missing_and_unresolved_catalog_rows(self):
        p=self.data('orchard')
        for mut in (lambda d:d['coverage']['coverage']['findings'].pop(),lambda d:d['coverage']['coverage']['findings'].append(d['coverage']['coverage']['findings'][0]),lambda d:d['coverage']['coverage']['findings'][1]['units'].pop(),lambda d:d['coverage']['downstream']['reader_units'].reverse(),lambda d:d['coverage']['coverage']['findings'][1].update(verdict='FAIL'),lambda d:d['coverage']['coverage']['findings'][3].update(reason={'type':'unknown'})):
            q=copy.deepcopy(p);mut(q)
            with self.assertRaises(ValueError):C.units(q)
    def test_live_registered_source_projection_retains_pending_film(self):
        from regress import native_chapter_coverage as F
        from studio import native_asset_coverage as N
        from unittest.mock import patch
        import manifest as MF
        from policy import POLICY
        f=F.Tests();self.addCleanup(f.doCleanups)
        m,P,r=f.project(('cedar','Mira','walks',['garden','garden'],['cup','crate']),render_mode='bloodshot')
        states={q['stage']:q['state'] for q in r['stages']}
        self.assertIn(states.get(A.KIND),('RAN','CURRENT'),states)
        self.assertTrue(r['release']['blocked'])
        with patch.object(MF.SG,'TRUST',Path(m.trust)):
            pack=O.pack_from_run(m,P,ROOT)
            fs=O.findings_from_run(m,POLICY)
            projection=N.project(m,P,ROOT,POLICY,pack,fs,self.reg)
            plan=O.generate({k:v for k,v in projection['pack'].items() if k!='found'},self.reg)
            plan['problems']+=projection['pack']['found']
            # Demand a precise live cause rather than the production fail-closed fallback.
            C.live(m,P,ROOT,projection['pack'],POLICY,fs,projection,None)
            a,ans,consumed=C.current(m,P,ROOT,projection['pack'],plan,self.reg,POLICY,fs,projection)
            self.assertTrue(ans, (pack.get('native_role_selection'),projection.get('policy_blockers'),states))
            self.assertTrue(consumed)
            self.assertTrue(a['native_chapter_source_projection']['crosswalk'])
            self.assertFalse(a['native_chapter_source_projection']['rendered_visual_verified'])
            self.assertFalse(a['native_chapter_source_projection']['narration_verified'])
            self.assertTrue(any(q.get('role')=='film' for q in a['problems']))
            self.assertTrue(all(q in a['obligations'] for q in plan['obligations'] if q['rule'] not in C.RULES))
            b,_,c=C.current(m,P,ROOT,projection['pack'],plan,self.reg,POLICY,fs+fs,projection)
            self.assertEqual(b,plan);self.assertFalse(c)
            problems,result=O.run_problems(m,P,ROOT,POLICY,registry=self.reg)
            self.assertTrue(result is not None,problems)
            self.assertEqual(result['native_chapter_source_projection']['raw_wrapper'],a['native_chapter_source_projection']['raw_wrapper'])
            self.assertTrue(any(q.get('native_chapter_scope') and q['state'] in (O.MET,O.REVIEW) for q in result['obligations']))
            self.assertTrue(result['native_chapter_source_projection']['raw_wrapper'] in [{k:v for k,v in f.items() if k not in ('gate','not_run')} for f in result['native_policy_evidence']])
            self.assertNotEqual(result['verdict'],'PASS')
if __name__=='__main__':unittest.main(verbosity=2)
