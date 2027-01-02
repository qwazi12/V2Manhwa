"""Inert text and JSON through advance-story. No executable or signing fixture."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_story_advance as A
from studio import typed_source_continuity as C


class Tests(unittest.TestCase):
    def test_only_pinned_tool_roles_in_unsigned_inventory(self):
        home,spec = A.fixture(self)
        image = A.F.ref(home,'renderer.txt',b'Inert renderer reference.')
        spec['factory'][C.CA.FIELD] = {C.CA.EXE:image}
        entry = A.F.ref(home,'original-entry.json',spec)
        initial = A.Tests.command(self,entry)
        ref = initial['project']
        doc = A.F.load(ref)
        out = home/'owner-review'
        out.mkdir()
        args = ['--report-sha256',initial['report']['sha256'],'--project',ref['path'],
                '--project-sha256',ref['sha256'],'--out',str(out)]
        provider = C.PTI.ROOTS['design-tool-provider-executable']
        art = C.PTI.ROOTS['art-provider-executable']
        expected = {provider:'PDR-01',art:'PDR-01',C.RENDER_STAGE:'BSE-01'}
        slots,holds = C.inspect(doc,home,out)
        self.assertEqual(slots,set(expected))
        self.assertEqual({r['stage']:r['rule'] for r in holds},expected)
        self.assertTrue(all(r['code']=='INERT_EXECUTABLE_SOURCE' for r in holds))
        stages = {s['id']:s for s in doc['stages']}
        self.assertNotIn('src-audio-intent',slots)
        self.assertEqual(stages['src-audio-intent']['kind'],'audio-intent')
        for sid in slots:
            p = Path(stages[sid]['files'][0])
            self.assertFalse(p.stat().st_mode & 0o111)

        first = A.Tests.command(self,entry,*args,'--prepare-source')
        self.assertIn('source_inventory',first,first.get('reason'))
        row = first['source_inventory']
        self.assertEqual(row['tool_holds'],holds)
        self.assertFalse(row['source_on_record'] or row['execution_authorized'] or
                         row['media_authorized'] or row['provider_authorized'])
        saved = (out/'manifest.json').read_bytes()
        data = C.PC.strict(saved)
        self.assertIs(data['source']['authorised'],False)
        for sid in slots:
            s = stages[sid]
            f, = s['files']
            a = data['artifacts'][s['kind']+':'+Path(f).stem]
            self.assertEqual(a['sha256'],s['assets'][f]['sha256'])
            self.assertEqual((out/a['path']).resolve(),Path(f))
        again = A.Tests.command(self,entry,*args,'--prepare-source')
        self.assertEqual(again['source_inventory'],row)
        with self.assertRaises(ValueError):
            A.T._data_manifest(doc,home,out)

        for case in ('role','kind','alias','duplicate','pin','path','department'):
            bad = deepcopy(doc)
            by = {s['id']:s for s in bad['stages']}
            renderer = by[C.RENDER_STAGE]
            if case=='role':by[provider]['id'] = 'other-tool'
            if case=='kind':renderer['kind'] = 'audio-intent'
            if case=='alias':
                renderer['files'] = by[provider]['files']
                f, = renderer['files']
                renderer['assets'] = {f:{'sha256':by[provider]['assets'][f]['sha256'],
                                          'is':'exact caller-pinned '+C.RENDER_STAGE[4:]}}
            if case=='duplicate':bad['stages'].append(deepcopy(renderer))
            if case=='pin':renderer['assets'][image['path']]['sha256'] = '0'*64
            if case=='path':by[art]['assets'][by[art]['files'][0]]['is'] = 'other input'
            if case=='department':renderer['department'] = 'intake'
            with self.subTest(case=case),self.assertRaises(ValueError):
                C.inspect(bad,home,out)
        with patch.object(C.RUN,'media_signature',return_value=True),self.assertRaises(ValueError):
            C.inspect(doc,home,out)
        p = Path(image['path'])
        p.write_text('Replaced inert descriptor.')
        with self.assertRaises(ValueError):
            C.inspect(doc,home,out)
        self.assertNotIn('source_inventory',A.Tests.command(self,entry,*args,'--prepare-source'))
        self.assertEqual((out/'manifest.json').read_bytes(),saved)


if __name__=='__main__':
    unittest.main()
