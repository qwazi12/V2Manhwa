"""One-scene preview declarations only. No worker, approval, media or trust."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import department_stage_bindings as F
from studio import typed_preview_acceptance as A

DB, PC = F.DB, F.PC


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare

    def test_exact_local_guards_and_unsigned_refusal(self):
        args = F.Tests.fixture(self)
        proposed = DB.preview(**args)
        project = proposed['project']
        batch = DB.preview(**dict(args,project=project))
        graph = PC.project_structure(project,F.PL.POLICY,ROOT,args['home'])
        orders = dict(profile=args['profile'],scenes=[args['scene']])
        roots = {k:p['id'] for k,p in batch['roots'].items() if k!='guides'}
        guides = [batch['roots']['guides']['id']]
        def select(b=batch, source=roots):
            return A.selection(graph,orders,[b],guides,source)

        actual = select()
        from studio import typed_review_handoff as H
        self.assertEqual(set(H.preview_roster(project)),set(actual))
        from copy import deepcopy
        run = A.D.RUN
        media = [s['id'] for s in project['stages'] if 'run' in s and run.coordinator_mode(s) in run.MEDIA_MODES]
        grant = dict(stages=H.MA.roster(project,media,run.coordinator_mode,run.MEDIA_MODES))
        H.preview_grant(project,grant)
        checked = set()
        for n,item in enumerate(grant['stages']):
            if item['mode'] in checked:
                continue
            checked.add(item['mode'])
            for fault in ('missing','stale'):
                altered = deepcopy(grant)
                if fault=='missing':
                    altered['stages'].pop(n)
                else:
                    altered['stages'][n]['declaration_sha256'] = '0'*64
                with self.subTest(mode=item['mode'],fault=fault),self.assertRaises(ValueError):
                    H.preview_grant(project,altered)
        for fault in ('missing','duplicate','moved-frame'):
            doc = deepcopy(project)
            stages = {st['id']:st for st in doc['stages']}
            first,second = list(actual)[:2]
            if fault=='missing':
                doc['stages'].remove(stages[first])
            elif fault=='duplicate':
                doc['stages'].append(stages[first])
            else:
                for key in ('inputs','needs'):
                    stages[first][key][-1] = stages[second][key][-1]
            with self.subTest(scope=fault),self.assertRaises(ValueError):
                H.preview_roster(doc)
        self.assertEqual(set(actual),set(batch['acceptance_guard_ids']))
        self.assertEqual({(x['rate'],x['pose']) for x in actual.values()},
                         {(r,p) for r in (24,48,60) for p in ('physical','drawing')})
        self.assertEqual(len(actual),6)
        for i,x in actual.items():
            self.assertEqual(x['frames'],list(range(batch['frame_counts'][x['rate']])))
            self.assertEqual(x['guide'],guides[0])
            self.assertEqual(x['plan'],next(iter(graph[4][i])))
        ids = batch['acceptance_guard_ids']
        for bad in (proposed,dict(batch,scene='other'),dict(batch,source_plan_sha256='0'*64),
                    dict(batch,acceptance_guard_ids=ids[:-1]),
                    dict(batch,acceptance_guard_ids=[ids[0],*ids[:-1]])):
            with self.assertRaises(ValueError):
                select(bad)
        bound = batch['bindings']
        for prefix in ('preview-technical-plan','preview-acceptance','preview-alignment',
                       'preview-visual-judgement'):
            physical, drawing = prefix+'@24:physical', prefix+'@24:drawing'
            for replacement in (bound[drawing],bound[physical][:-1],bound[prefix+'@60:physical']):
                with self.subTest(role=prefix), self.assertRaises(ValueError):
                    select(dict(batch,bindings={**bound,physical:replacement}))
        a,b = 'preview-request@24:physical','preview-request@24:drawing'
        swapped = {**roots,a:roots[b],b:roots[a]}
        with self.assertRaises(ValueError):
            select(dict(batch,roots={**batch['roots'],a:batch['roots'][b],b:batch['roots'][a]}),swapped)
        # A complete graph and correct guard IDs cannot stand in for a live receipt.
        held = A.after_previews(None,project,args['home'],PC.digest(project),[],graph,{},orders,[batch])
        self.assertEqual(held['status'],'HELD')
        self.assertIn('signed typed preview',held['holds'][0]['reason'])
        self.assertIsNone(held['next_project'])
        self.assertFalse(held['production_ready'] or held['release_authorized'] or held['executed_next_graph'])


if __name__=='__main__':
    unittest.main()
