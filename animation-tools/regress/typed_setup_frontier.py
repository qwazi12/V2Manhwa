"""Compare unsigned setup declarations with the actual advance-story stop.

The existing standstill fixture uses disposable reader records only. Its
composed graph cannot authorize a source, a design return or a private run.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import setup_standstill as ST, typed_story_advance as public

PC,TR = ST.PC,public.T.TR


class Tests(unittest.TestCase):
    def frontier(self,scenes):
        home,_,_,_,args,base,scope = ST.DF.prepare(self,scenes,ST.relocate)
        entry = dict(path=args[0],sha256=args[1])
        report = dict(path=str(args[2]),sha256=args[3])
        # Use next-metadata's actual output, including auxiliary declarations
        # which do not enter the legacy canonical-role counts.
        fixed = ST.T.Tests.compose(self,home,base,scope,128)
        self.assertFalse(fixed['limit_reached'])
        self.assertEqual(fixed['scope']['rates'],[24,48,60])
        self.assertTrue(TR.applies(fixed['project']))
        pending, = [r for r in fixed['remaining'] if r['role']==TR.SOURCE]
        self.assertEqual((pending['status'],pending['blocker'],pending['proposal']),
                         ('EXACT_DECLARATION_HELD','CURRENT_SETTLED_DESIGN_REQUIRED',None))
        self.assertTrue(pending['auxiliary'])
        self.assertNotIn(TR.SOURCE,fixed['scope']['bindings'])

        def command(*extra):
            return public.Tests.command(self,entry,'--report-sha256',report['sha256'],*extra)

        first = command()
        self.assertIn('owner-signed source manifest',first['reason'])
        self.assertEqual(first['report'],report)
        project = first['project']
        saved = Path(project['path'])
        raw = public.APP.FACTORY.canon(fixed['project'])
        self.assertEqual(saved.read_bytes(),raw)
        self.assertEqual(project['sha256'],PC.sha(raw))
        self.assertTrue(project['requires_fresh_exact_scope'])
        self.assertEqual(PC.rates_of(PC.strict(raw)),[24,48,60])
        out = home/'empty-frontier'
        out.mkdir()
        resume = ['--project',str(saved),'--project-sha256',project['sha256'],'--out',str(out)]
        again = command(*resume)
        self.assertIn('registered owner-signed source manifest',again['reason'])
        for key in ('holds','project','report'):
            self.assertEqual(again[key],first[key])
        for row in (first,again):
            self.assertNotIn('continuation',row)
            self.assertNotIn('runner_exit',row)
            self.assertIn(dict(scope=TR.SOURCE,code=pending['blocker'],reason=pending['detail']),
                          row['holds'])
            self.assertIn((TR.SOURCE,'DESIGN_EXECUTOR_NOT_ENROLLED'),
                          [(h['scope'],h['code']) for h in row['holds']])
            if scenes==ST.F.A:
                plan, = [r for r in fixed['remaining'] if r['role']=='plan']
                self.assertEqual(plan['status'],'WAIT_LOCAL_PLAN')
                self.assertIn(dict(scope='plan',code=plan['status'],reason=plan['detail'],
                                   missing=plan['missing']),row['holds'])
                self.assertNotIn('setup_scope',row)
            else:
                self.assertEqual(row['setup_scope'],dict(fixed['scope'],project_sha256=project['sha256']))
                self.assertEqual(row['setup_scope_sha256'],PC.digest(row['setup_scope']))
                self.assertNotIn('setup_local_plan',row)

        # Even a correctly pinned copy of this exact saved graph is not a
        # grant. Reject the substitution before producing any continuation.
        denied = command(*resume,'--authorization',str(saved),'--authorization-sha256',project['sha256'])
        self.assertIn('cannot substitute for original source approval',denied['reason'])
        for key in ('project','runner_exit','continuation'):
            self.assertNotIn(key,denied)
        self.assertEqual(list(out.iterdir()),[])
        self.assertEqual(list(home.glob('project.next-*.json')),[saved])
        for ref in (entry,report,project):
            self.assertEqual(PC.sha(Path(ref['path']).read_bytes()),ref['sha256'])

    def test_one_scene(self):
        self.frontier(ST.F.B)

    def test_two_scenes(self):
        self.frontier(ST.F.A)


if __name__=='__main__':
    unittest.main(verbosity=2)
