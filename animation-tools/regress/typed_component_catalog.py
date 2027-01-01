"""Use the ordinary typed entry, then compose only unexecuted declarations.

Two actors with distinct inert C3 metadata. No live receipt, approved
observation, signature, asset, provider or materialization is created.
"""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_component_returns as F, typed_component_requests as C
from studio import typed_component_catalog as T

TA,PC,CC,entry = T.TA,T.PC,T.CC,C.entry


class Tests(unittest.TestCase):
    home = C.Tests.home
    prepare = C.Tests.prepare
    next_metadata = C.Tests.next_metadata
    compose = C.Tests.compose
    prepared = C.Tests.prepared

    def test_current_actor_catalogs_and_refusals(self):
        p,h,s,plan,pins = F.fixture(self)
        before = deepcopy((p,s,plan,pins))
        result = T._propose(p,h,s,plan,pins)
        self.assertEqual((p,s,plan,pins),before)
        self.assertFalse(any(result[k] for k in ('can_execute','provider_authorized','production_release',
                          'media_authorized','release_authorized','actual_source_grant_verified')))
        with self.assertRaises(ValueError):
            T.checked(None,p,h,s,[],{})
        doc = result['project']
        self.assertEqual(doc['stages'][:len(p['stages'])],p['stages'])
        # CLI compose replays DG and RUN.load on a new JSON file only.
        base = entry.ref(h,'catalog-base.json',p)
        requests = entry.ref(h,'catalog-requests.json',dict(format=TA.DG.RULES,requests=result['requests']))
        output = h/'catalog-project.json'
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as err:
            rc = entry.APP.main(['compose','--project',base['path'],'--project-sha256',base['sha256'],
                 '--requests',requests['path'],'--requests-sha256',requests['sha256'],'--output',str(output)])
        self.assertEqual(rc,0,err.getvalue())
        self.assertEqual(PC.strict(output.read_bytes()),doc)
        self.assertFalse(list(h.rglob('*.png')))
        roles = result['actor_stages']
        by,out,_,anc,selected,guards = TA.TR._graph(doc,h)
        expected = []
        for who in s['cast']:
            def one(stem):
                return T.CB._one(roles[stem+'@'+who])
            job,pack,sheet,rig = (one(k) for k in ('component-art-jobs','component-pack','character-sheet','skeleton'))
            observation,recipe,multi = (one(k) for k in ('component-observation','component-recipe','multiview'))
            parts = roles['component-materialized@'+who]
            items = plan['component_packs'][who]['items']
            self.assertEqual(len(parts),len(items))
            self.assertEqual(list(selected[observation]),[job,pack,sheet,rig])
            self.assertEqual(list(selected[recipe]),[job,pack,sheet,rig,observation])
            self.assertEqual(list(selected[multi]),[recipe,*parts])
            self.assertEqual(TA.RUN.coordinator_mode(by[observation]),TA.GO.C3)
            self.assertEqual(TA.RUN.coordinator_mode(by[recipe]),CC.RECIPE_KIND)
            self.assertEqual(TA.RUN.coordinator_mode(by[multi]),CC.MULTI_KIND)
            for i,row in zip(parts,items):
                raw = row['raw']['id']
                self.assertIn(raw,anc[pack])
                self.assertEqual(list(selected[i]),[recipe,raw])
                self.assertEqual(out[i][0]['path'],CC.filename(dict(id=row['job'])))
                self.assertTrue(TA.RUN.media_stage(by[i]))
            expected.extend([observation,recipe,*parts,multi])
            self.assertNotIn('design-adoption@'+who,roles)
        self.assertEqual([q['id'] for q in result['requests']],expected)
        self.assertTrue(all(not guards[i] for i in expected))
        self.assertEqual(len(expected),len(set(expected)))

        def resume(project):
            return T._propose(project,h,TA.runtime_scope(project,h),dict(plan,project=project),pins)
        self.assertEqual(resume(doc)['requests'],[])
        partial = dict(doc,stages=doc['stages'][:-1])
        last = resume(partial)
        self.assertEqual((last['requests'],last['project']),(result['requests'][-1:],doc))
        a,b = s['cast']
        for fault in ('missing','swapped-pack','wrong-rig','foreign-raw','repeated','reordered',
                      'stale-batch','stale-raw','opaque','duplicate-pixels','wrong-state','hidden-approval'):
            changed,current = deepcopy(plan),deepcopy(pins)
            # Refresh the pack hash so the structural checks still have to
            # reject the change.
            packs = changed['component_packs']
            roster = changed['actor_stages']
            rows = packs[a]['items']
            if fault=='missing': rows.pop()
            if fault=='swapped-pack': packs[a],packs[b] = packs[b],packs[a]
            if fault=='wrong-rig': roster['skeleton@'+a] = roster['skeleton@'+b]
            if fault=='foreign-raw': rows[0]['raw'] = packs[b]['items'][0]['raw']
            if fault=='repeated': rows[-1] = rows[0]
            if fault=='reordered': rows.reverse()
            if fault=='stale-batch': rows[0]['batch']['version'] = True
            if fault=='stale-raw': rows[0]['raw']['fp'] = '0'*64
            if fault=='opaque': rows[0]['measurement']['channels'] = 3
            if fault=='duplicate-pixels':
                rows[0]['measurement']['decoded_pixel_sha256'] = packs[b]['items'][0]['measurement']['decoded_pixel_sha256']
            if fault=='wrong-state': changed['measurements'][0]['state'] += '-changed'
            if fault=='hidden-approval': packs[a]['art_approved'] = True
            for who,pack in packs.items():
                i, = roster['component-pack@'+who]
                current[i]['sha256'] = PC.sha(TA.W.canon(pack)+b'\n')
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                T._propose(p,h,s,changed,current)
        bad = deepcopy(doc)
        part = roles['component-materialized@'+a][0]
        st, = [st for st in bad['stages'] if st['id']==part]
        st['guard_inputs'] = [st['inputs'].pop()]
        with self.assertRaises((ValueError,TA.RUN.Invalid)):
            resume(bad)


if __name__=='__main__':
    unittest.main()
