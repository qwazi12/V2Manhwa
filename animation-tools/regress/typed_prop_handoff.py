"""Replay the one-scene prop raster order before admitting a ledger request."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_ledger as F
from studio import chapter_scene_completion as scene_record
from studio import typed_ledger_requests as ledger, typed_prop_render_requests as props


class Tests(unittest.TestCase):
    def test_current_render_request_and_guards(self):
        with tempfile.TemporaryDirectory() as root:
            home = Path(root).resolve()
            p,row,scene,roles,z,specs = F.fixture(home)
            rq,work,layer,raster = [z[k] for k in ('render_request','prop_render_work',
                                                   'prop_layer_scope','prop_raster_requests')]
            def offer(doc):
                graph = F.B.F.graph(doc,home)
                return ledger.request(doc,home,graph,row,scene,F.B.PROFILE,roles,z,specs)

            before = deepcopy(p)
            by,out,_,_,selected,guards = F.B.F.graph(p,home)
            self.assertEqual(offer(p)['inputs'][:4],[rq,raster,work,layer])
            self.assertEqual(p,before)
            self.assertEqual(by[raster]['makes'],[ledger.PR.declaration(raster)])
            self.assertEqual(ledger.RUN.coordinator_mode(by[raster]),ledger.PR.MODE)
            self.assertEqual(list(selected[raster]),[rq,work,layer])
            self.assertFalse(guards[raster])
            self.assertEqual(out[rq][0]['kind'],scene_record.TYPED_PROP['render_request'])
            self.assertEqual(set(guards[rq]),{z[k] for k in props.FR.GUARDS})
            for k in scene_record.GUARDS['render_request']:
                self.assertEqual(guards[rq][z[k]][1]['kind'],scene_record.TYPED_PROP[k])

            # The request remains an ancestor through work and layer in all
            # three cases. Only its own exact selected edge is sufficient.
            for change in ('missing','substituted','guard-only','producer','reordered'):
                bad = deepcopy(p)
                stages = {s['id']:s for s in bad['stages']}
                st = stages[raster]
                if change=='missing':
                    st['needs'].remove(rq)
                    st['inputs'].remove(rq)
                elif change=='substituted':
                    for name in ('needs','inputs'):
                        st[name][st[name].index(rq)] = z['background_layout']
                elif change=='guard-only':
                    st['inputs'].remove(rq)
                    st['guard_inputs'].append(rq)
                elif change=='producer':
                    stages[rq]['run'] = ['{py}','studio/project_factory.py','fixture']
                else:
                    st['inputs'][1:] = [layer,work]
                with self.subTest(change=change),self.assertRaises(ValueError):
                    offer(bad)

            for guard in guards[rq]:
                bad = deepcopy(p)
                request = next(s for s in bad['stages'] if s['id']==rq)
                request['guard_inputs'].remove(guard)
                request['needs'].remove(guards[rq][guard][0])
                with self.subTest(missing_guard=guard),self.assertRaises(ValueError):
                    offer(bad)

            # A second output of the same kind cannot stand in for this scene.
            bad = deepcopy(p)
            join = z['state_join']
            index = next(n for n,s in enumerate(bad['stages']) if s['id']==rq)
            other = 'other-join'
            changed = dict(by[join],id=other,makes=[dict(id=other,kind=out[join][0]['kind'],
                                                          path=other+'.json')])
            request = bad['stages'][index]
            bad['stages'].insert(index,changed)
            for name in ('guard_inputs','needs'):
                request[name][request[name].index(join)] = other
            request['guard_inputs'].sort()
            with self.assertRaises(ValueError):
                offer(bad)


if __name__=='__main__':
    unittest.main(verbosity=2)
