"""Exercise both actual setup graphs without creating a return or a grant.

Only the pre-existing disposable reader ceremony signs test metadata. The
advance entry sees an unsigned document and an empty folder. No worker runs.
"""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import setup_design_frontier as DF, setup_standstill as ST, typed_stage_requests as T
from studio import character_batch_requests as CB, typed_actor_requests as TA
from studio import typed_metric_discovery as TMD

F, PC, TD, TR, SP = DF.F, DF.PC, DF.TD, TA.TR, DF.SP


def design_metadata(test,home,project,scope,graph):
    """Compile exactly the declared original dispatch using test-only pins."""
    products = ST.records(project,scope,home,{})
    request,multi = DF.request(home,project,scope,products,graph)
    inputs,pins = SP.decode_request(request)
    wp,work = SP.document(inputs['source_work'],DF.SAS.WORK,pins)
    op,owner = SP.document(inputs['owner_intent'],TD.OA.KIND,pins)
    _,out,_,_,selected,guards = graph
    root, = out[TD.DISPATCH]
    dispatch = PC.strict(F.APP.read(root['path'],root['hash'],home))
    i,h = root['id'],root['hash']
    dp = dict(id=i,kind='data',version=1,sha256=h,fp=PC.digest(['TEST_ONLY',TD.DISPATCH,i,h,[],[]]))
    test.assertEqual(list(selected[TD.JOB]),[wp['id'],op['id'],work['source']['id'],i])
    test.assertFalse(guards[TD.JOB] or selected[TD.DISPATCH] or guards[TD.DISPATCH])
    jobs = TD.DD.scene_recipe(work,wp,owner,op,work['source'],dispatch,dp)
    return jobs,TA.A.source_actors(work,owner),multi


class Tests(unittest.TestCase):
    def check_unsigned_advance(self,home,result):
        """Reach RUN.run itself. Neither an invalid pin nor a graph error counts."""
        project = home/'successor.json'
        digest = result['project_sha256']
        self.assertEqual(PC.sha(project.read_bytes()),digest)
        auth = F.ref(home,'unsigned.json',{})
        out = home/'advance'
        out.mkdir()
        stream = io.StringIO()
        # The denial-only tripwire cannot produce a success or an approval.
        with patch.object(T.RUN,'_run',side_effect=AssertionError('worker loop')), redirect_stdout(stream):
            rc = F.APP.main(['advance-chapter','--project',str(project),'--project-sha256',digest,
                             '--authorization',auth['path'],'--authorization-sha256',auth['sha256'],
                             '--out',str(out)])
        self.assertEqual(rc,3,stream.getvalue())
        row = json.loads(stream.getvalue())
        self.assertEqual((row['project_sha256'],row['runner_exit'],row['continuation']),(digest,3,None))
        self.assertFalse(row['production_ready'] or row['release_authorized'])
        self.assertTrue(row['release']['blocked'])
        self.assertFalse(row['release']['source_authorised'])
        problem, = row['release']['problems']
        self.assertEqual(problem['code'],'MEDIA_AUTHORITY_BLOCKED')
        self.assertIn('prepare and sign the exact current project source',problem['detail'])
        self.assertFalse(list(out.iterdir()) or list(home.glob('*.next-*.json')))
        self.assertEqual(PC.sha(project.read_bytes()),digest)

    def story(self,scenes):
        home,_,_,_,_,base,initial = DF.prepare(self,scenes,ST.relocate)
        result = T.Tests.compose(self,home,base,initial,128)
        self.assertFalse(result['limit_reached'])
        self.check_unsigned_advance(home,result)
        project,scope = result['project'],result['scope']
        graph = PC.project_structure(project,T.RUN.PL.POLICY,ROOT,home)
        jobs,(cast,authors),multi = design_metadata(self,home,project,scope,graph)
        self.assertEqual(multi,scenes==F.A)
        targets = TA.requirements(jobs)
        self.assertEqual([r['source_entity'] for r in targets],sorted(cast))
        self.assertEqual(sorted(cast),scope['cast'])
        orders = project['character_order_scope']['actors']
        for r in targets:
            who = r['source_entity']
            self.assertEqual(r['work_job'],orders[who]['canonical_job'])
            self.assertEqual(r['actor'],cast[who]['subject']['asset_actor'])
            self.assertEqual(r['state'],authors[who]['state'])
            self.assertCountEqual(list(r['jobs']),CB._roles(cast[who]['requirements']))
            self.assertNotIn(r['output_id'],graph[0])
        self.assertCountEqual([i for r in targets for i in r['jobs'].values()],
                              [j['id'] for j in jobs['jobs']])
        if multi:
            recovered = TA.runtime_scope(project,home)
            checks,bound = TD.context(project,recovered,{},graph,home)
            self.assertEqual(recovered['project_sha256'],result['project_sha256'])
            self.assertEqual(recovered['cast'],scope['cast'])
            self.assertIn(TD.ROLE,bound)
            pending, = TR.offers(project,recovered,checks,bound,graph,home)
            self.assertEqual((pending['role'],pending['blocker'],pending['proposal']),
                             (TR.SOURCE,'CURRENT_SETTLED_DESIGN_REQUIRED',None))
        # A full set of target roles cannot satisfy the real adoption and
        # articulation selector used in the signed continuation.
        self.assertTrue(TMD.applies(project))
        with self.assertRaisesRegex(ValueError,'one final articulation for every adopted actor'):
            TMD.selection(graph)
        self.assertNotIn(TR.PACK,graph[0])
        return project,jobs

    def test_real_setup_targets_cannot_cross_sources_or_advance_unsigned(self):
        project,jobs = self.story(F.A)
        _,foreign = self.story(F.B)
        TD.subject(project,jobs,[j['id'] for j in jobs['jobs']])
        with self.assertRaisesRegex(ValueError,'stale design source or dispatch pin'):
            TD.subject(project,foreign,[j['id'] for j in foreign['jobs']])


if __name__=='__main__':
    unittest.main(verbosity=2)
