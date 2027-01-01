"""Unit boundary of local registry-only deferral; nothing is settled.
Actual live source projection is independently tested by the ordinary
chapter runner suite. This exercises forged/negative shape rejection only.
"""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from studio import native_chapter_final_coverage as C
class Tests(unittest.TestCase):
    def fixture(self,r):
        na=r=='CAT-COV-04';u=[] if na else ['page001_panel_001'];unit='omission' if na else 'panel'
        f=dict(rule=r,key='nested',unit=unit,units=u,verdict='NOT APPLICABLE' if na else 'PASS',evidence=dict(kind='measured'))
        if na:f['reason']=dict(type='no-omissions')
        w=dict(rule=C.WRAPPER,key='wrapper',verdict='PASS',entity='cover',units=['cover'],evidence=dict(kind='measured',artifact='cover'))
        gaps=['NOT RUN: genuine catalog test receipt missing'];reg=type('Registry',(),{'gaps':{r:gaps}})()
        scope=dict(plan='p',coverage='cover',nested_key='nested',unit=unit)
        o=dict(id='obligation',rule=r,entity=f'native-chapter-source/cover/{r}',role='plan',artifact='cover',picture=False,units=set(u),unit=unit,required=len(u),state='MISSING' if na else 'NEEDS REVIEW',gaps=gaps,why=gaps,native_chapter_scope=scope,judged=0,reviewed=0,excused=0,extra=[],duplicate=[],missing=u)
        if not na:o['original_keys']=['wrapper']
        audit=dict(authority='EXACT_INDEPENDENT_CANONICAL_SOURCE_EDIT_PLAN_ONLY',plan='p',coverage='cover',coverage_sha256='exact-proof',crosswalk={'001_001':{'panel':'page001_panel_001'}},raw_catalog_findings=[f],raw_wrapper=w,rendered_visual_verified=False,narration_verified=False,production_release=False)
        res=dict(native_chapter_source_projection=audit,native_chapter_consumed_keys=['wrapper'],obligations=[o],verdict='NEEDS REVIEW')
        projection=dict(chapter_scope=dict(authority='CURRENT_APPROVED_CHAPTER_COVERAGE_SELECTED_GUARD',plan='p',coverage='cover',coverage_sha256='exact-proof',source_panel_crosswalk=audit['crosswalk']))
        raw=[dict(w,gate='approved-chapter-coverage',not_run='')]
        return o,res,projection,reg,raw
    def query(self,fixture,**kw):
        args=dict(construction='source-continuity-requirements',inputs=['p','cover'],far={'p','cover'},kinds={'plan-2','approved-chapter-coverage'});args.update(kw)
        return C.defer_source_registry(*fixture,**args)
    def test_only_local_registry_gap_retained_not_settled(self):
        for r in ('CAT-COV-01','CAT-COV-04'):
            f=self.fixture(r);before=copy.deepcopy(f[:3])
            for mode in ('source-continuity-requirements','approved-source-continuity'):
                q=self.query(f,construction=mode);self.assertTrue(q);self.assertEqual(q['authority'],'LOCAL_SOURCE_ONLY_REGISTRY_GAP_DEFERRED_NOT_SETTLED')
            self.assertEqual(f[:3],before)
            for bad in (dict(inputs=None),dict(construction='native-stage'),dict(construction='approved-chapter-coverage'),dict(far={'p'}),dict(kinds={'plan-2','motion'}),dict(kinds={'plan-2','rendered'}),dict(kinds={'plan-2','film'})):
                self.assertIsNone(self.query(f,**bad))
    def test_exact_actual_wrapper_scope_and_negative_hold(self):
        for r in ('CAT-COV-01','CAT-COV-04'):
            for change in ('failed','nonregistry','duplicate','stale','consumed','rawfault','mixed','wrong_scope','foreign','missing','nested','wrong_unit'):
                f=self.fixture(r);o,res,projection,reg,raw=f
                if change=='failed':o['state']='FAILED'
                elif change=='nonregistry':o['why']=['actual measurement missing']
                elif change=='duplicate':res['obligations'].append(copy.deepcopy(o))
                elif change=='stale':raw[0]['not_run']='not current'
                elif change=='consumed':res['native_chapter_consumed_keys']=[]
                elif change=='rawfault':raw.append(dict(rule=r,verdict='FAIL'))
                elif change=='mixed':raw.append(copy.deepcopy(raw[0]))
                elif change=='wrong_scope':projection['chapter_scope']['coverage_sha256']='foreign'
                elif change=='foreign':o['artifact']='foreign'
                elif change=='missing':raw.clear()
                elif change=='nested':res['native_chapter_source_projection']['raw_catalog_findings'][0]['verdict']='NEEDS REVIEW'
                elif change=='wrong_unit':o['units'].add('foreign')
                self.assertIsNone(self.query(f),change)
if __name__=='__main__':unittest.main(verbosity=2)
