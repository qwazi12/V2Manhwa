"""Public setup only, disposable reader fixture and inert JSON tool inputs."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import setup_standstill as S, typed_story_advance as A
from studio import typed_multi_setup as M


class Tests(unittest.TestCase):
    def test_advance_preserves_separate_worlds_and_actual_debt(self):
        home,spec,_,report,args,_,_ = S.DF.prepare(self,S.F.A,S.relocate)
        entry = dict(path=args[0],sha256=args[1])
        resume = ['--report-sha256',args[3]]
        with patch.object(M,'prepare',wraps=M.prepare) as replay:
            first = A.Tests.command(self,entry,*resume)
        self.assertIn('setup_local_plan',first,first.get('reason'))
        replay.assert_called_once()
        _,_,orders,result = replay.call_args.args
        self.assertIn('owner-signed',first['reason'])
        held = first['setup_local_plan']
        self.assertEqual(held['status'],'WAIT_LOCAL_PLAN')
        self.assertIn(held['status'],[r['code'] for r in first['holds']])
        self.assertIsNone(held['proposal'])
        self.assertIn(M.TP.TL.OP.MODE,held['missing'])
        self.assertEqual(held['layout_missing'],['typed_layout_inputs','src-segment-model'])
        original, = [x for x in result['remaining'] if x['role']=='plan']
        self.assertEqual(M.PC.canon(held),M.PC.canon(dict(original,layout_missing=held['layout_missing'])))
        work = held['local_work']
        a,b = work['scenes']
        self.assertNotEqual(a['actor_jobs'],b['actor_jobs'])
        self.assertNotEqual(a['location_design_job'],b['location_design_job'])
        self.assertEqual(a['native_range'][1],b['native_range'][0])
        self.assertEqual(b['native_range'][1]+1,work['clock']['native_samples'])
        self.assertEqual(set(work['clock']['exports']),{'24','48','60'})
        self.assertFalse(work['execution_authorized'] or work['release_authorized'])
        p = first['project']
        again = A.Tests.command(self,entry,*resume,'--project',p['path'],'--project-sha256',p['sha256'])
        self.assertEqual(again['setup_local_plan'],held)
        self.assertEqual(again['project'],p)

        def reject(r):
            with self.assertRaises(ValueError):
                M.prepare(home,report,orders,r)

        for field in ('actor_jobs','location','native_range','metric_request','source_units'):
            with self.subTest(field=field):
                r = deepcopy(result)
                plan, = [x for x in r['remaining'] if x['role']=='plan']
                left,right = plan['local_work']['scenes']
                self.assertNotEqual(left[field],right[field])
                right[field] = left[field]
                reject(r)
        r = deepcopy(result)
        plan, = [x for x in r['remaining'] if x['role']=='plan']
        plan.pop('local_work')
        reject(r)
        r = deepcopy(result)
        plan, = [x for x in r['remaining'] if x['role']=='plan']
        plan['layout_missing'] = []
        reject(r)
        r = deepcopy(result)
        r['scope']['bindings']['plan'] = r['scope']['bindings']['source']
        r['scope_sha256'] = M.PC.digest(r['scope'])
        reject(r)
        wrong = deepcopy(orders)
        wrong['scenes'].reverse()
        with self.assertRaises(ValueError):M.prepare(home,report,wrong,result)
        Path(spec['source']['ref']['path']).write_text('different',encoding='utf-8')
        self.assertNotIn('project',A.Tests.command(self,entry,*resume))

    def test_original_layout_roots_are_checked_before_reporting(self):
        from regress import typed_layout_inputs as intake
        # Real prepare with the existing unsigned, inert layout fixture.
        # Its synthetic documents never serve as physical approval.
        old,home = S.F.Tests.home(self),S.F.Tests.home(self)
        _,packet,_ = intake.L.fixture(self,old,S.F.B)
        spec = intake.entry(home,S.F.B,packet['metric_documents'])
        report,args = S.F.Tests.prepare(self,home,spec)
        _,project,_ = S.F.APP.prepared(*args)
        self.assertEqual(M.layout_missing(home,report,project),[])
        altered = deepcopy(project)
        model, = [s for s in altered['stages'] if s['id']=='src-segment-model']
        altered['stages'].remove(model)
        with self.assertRaises(ValueError):
            M.layout_missing(home,report,altered)
        Path(spec['factory']['typed_layout_inputs'][0]['path']).write_text('{}',encoding='utf-8')
        with self.assertRaises(ValueError):
            M.layout_missing(home,report,project)
        entry = dict(path=args[0],sha256=args[1])
        refusal = A.Tests.command(self,entry,'--report-sha256',args[3])
        self.assertNotIn('project',refusal)
        self.assertNotIn('setup_local_plan',refusal)


if __name__=='__main__':
    unittest.main()
