"""Pure numeric source-role and data-only graph validation. No media/key IO."""
import sys,unittest,copy
from unittest.mock import patch
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from studio import run as RUN,production_contract as P,department_graph as DG,studio_app as APP
from world import native_background_coverage as B,environment_art_returns as A
from render import native_environment_package as S
import f_environment_art_jobs as F
H='a'*64
class Tests(unittest.TestCase):
    def setUp(self):
        f=F.Tests();f.setUp();self.work=f.work()
        self.plates=[];seen=set()
        for j in self.work['jobs']:
            if j['scope']['role']!='background':continue
            for u in j['uses']:
                key=(u['shot'],u['i'])
                if key in seen:continue
                seen.add(key);self.plates.append(dict(shot=u['shot'],i=u['i'],scope=j['scope'],uses=j['uses'],use=u,plate={'id':str(key),'sha256':H},observation={'id':j['id']}))
    def test_all_rates_and_exact_view_roster(self):
        rows=B.roster(self.work,self.plates)
        self.assertEqual(sum(len(x['uses']) for x in rows),22)
        self.assertEqual(len(rows),len(self.plates))
        self.assertEqual({x['rate'] for r in rows for x in r['uses']},{'24','48','60'})
    def test_missing_duplicate_foreign_view(self):
        for p in (self.plates[:-1],self.plates+[self.plates[0]]):
            with self.assertRaises(ValueError):B.roster(self.work,p)
        p=copy.deepcopy(self.plates);p[0]['scope']['palette']={}
        with self.assertRaisesRegex(ValueError,'geometry'):B.roster(self.work,p)
    def test_static_view_art_flicker_refused(self):
        p=copy.deepcopy(self.plates)
        same=[v for v in p if v['observation']==p[0]['observation']]
        self.assertGreater(len(same),1)
        same[1]['plate']['sha256']='b'*64
        with self.assertRaisesRegex(ValueError,'changed artwork'):B.roster(self.work,p)
    def test_source_rate_swap(self):
        p=copy.deepcopy(self.plates);p[0]['use']={**p[0]['use'],'rate':'120'}
        with self.assertRaisesRegex(ValueError,'rate'):B.roster(self.work,p)
    def test_native_and_legacy_profiles(self):
        for src,mode in [('typed-text','native-generated'),('chapter-package','native-generated'),('chapter-package','native-reuse')]:
            q=P.requirements(src,'wordless',['a'],[24,48,60],character_mode=mode)
            for r in ('environment-art-work-orders','environment-art-jobs','environment-art-observation','environment-props','native-environment-surface-package','background-plates','background-catalog','background-requests','background-observation'):
                self.assertIn(r,q)
            self.assertEqual(P.expected_coordinator('background-catalog',character_mode=mode),'environment-plate-catalog')
            self.assertEqual(P.expected_coordinator('background-observation',character_mode=mode),'native-background-observation')
            self.assertIn('environment-art-work-orders',q['background-observation'].direct)
            for k in ('environment-tool-provider-model','environment-tool-provider-command'):
                self.assertIn(k+'-input',q['environment-provider-request'].direct)
                self.assertIn(k,q['environment-provider-request'].guard_direct)
                self.assertEqual(q[k].direct,(k+'-input',))
            self.assertNotIn('art-provider-command-input',q['environment-provider-request'].direct)
            self.assertNotIn('art-provider-command',q['environment-provider-request'].direct)
            self.assertIn('environment-art-work-orders',q['environment-provider-request'].direct)
            self.assertTrue(q['environment-art-jobs'].many)
            self.assertTrue(q['environment-pack'].many)
            self.assertIn('environment-art-jobs',q['environment-pack'].any_direct)

        old=P.requirements('typed-text','wordless',['a'],[24],character_mode='supplied')
        self.assertNotIn('environment-art-work-orders',old);self.assertIn('background-projection',old)
    def test_closed_routes_signed_media(self):
        for mode,n in ((S.MODE,4),(B.PLAN,6),(B.OBS,7)):
            worker,department,o=DG.declaration(mode,'stage',{'output_id':'asset'})
            st=dict(id='stage',department=department,run=['{py}',worker,mode],inputs=[str(j) for j in range(n)],makes=o)
            self.assertEqual(RUN.coordinator_mode(st),mode)
            self.assertIn(mode,RUN.MEDIA_MODES);self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES)
            with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[st]})
            st['inputs']=[]
            with self.assertRaises(ValueError):RUN.coordinator_mode(st)
    def test_no_read_without_media_scope(self):
        with patch.object(S.CW,'selected_tree') as selected,patch.object(S.MA,'active') as active:
            with self.assertRaises(ValueError):S.stage(None,None,None,[],[],None,{},approved_media=False)
            active.assert_not_called();selected.assert_not_called()
        with patch.object(B.CW,'selected_tree') as selected,patch.object(B.MA,'active') as active:
            with self.assertRaises(ValueError):B.stage(None,None,None,[],[],None,{},mode=B.OBS,approved_media=False)
            active.assert_not_called();selected.assert_not_called()
if __name__=='__main__':unittest.main()
