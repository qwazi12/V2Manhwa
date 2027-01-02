"""Cross-actor substitutions at the return-to-catalog boundary, using JSON only."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_component_returns as F
from studio import typed_component_catalog as T


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare
    next_metadata = F.Tests.next_metadata
    compose = F.Tests.compose
    prepared = F.Tests.prepared

    def test_return_ancestry_and_measurement_bounds(self):
        project,home,scope,plan,pins = F.fixture(self)
        a,b = scope['cast']
        roles = plan['actor_stages']
        source = T.returns.SOURCE+'@'
        raw = T.returns.RAW+'@'
        pack_id, = roles[T.returns.PACK+'@'+a]
        self.assertTrue(T._propose(project,home,scope,plan,pins)['requests'])

        # Swapping only the claimed role must fail even with a genuine graph.
        changed = deepcopy(plan)
        changed['actor_stages'][source+a] = roles[source+b]
        with self.subTest(fault='source-roster'),self.assertRaises(ValueError):
            T._propose(project,home,scope,changed,pins)

        # Preserve the output and producer IDs but silently select a sibling's
        # returned source as the input of the first actor's raw worker.
        altered = deepcopy(project)
        by = {s['id']:s for s in altered['stages']}
        stage = by[roles[raw+a][0]]
        for key in ('needs','inputs'):
            self.assertEqual(stage[key][-1],roles[source+a][0])
            stage[key][-1] = roles[source+b][0]
        with self.subTest(fault='source-edge'),self.assertRaises((ValueError,T.TA.RUN.Invalid)):
            T._propose(altered,home,T.TA.runtime_scope(altered,home),dict(plan,project=altered),pins)

        # Refresh the document pin. The measurement itself must be possible
        # under the same bounds as the existing design return worker.
        width,height = plan['component_packs'][a]['items'][0]['measurement']['canvas']
        for field,value in (('visible_pixels',15),('visible_pixels',width*height+1),
                            ('bytes',True),('bytes',32),('bytes',32*1024*1024+1)):
            changed,current = deepcopy(plan),deepcopy(pins)
            pack = changed['component_packs'][a]
            pack['items'][0]['measurement'][field] = value
            current[pack_id]['sha256'] = T.PC.sha(T.TA.W.canon(pack)+b'\n')
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                T._propose(project,home,scope,changed,current)


if __name__=='__main__':
    unittest.main()
