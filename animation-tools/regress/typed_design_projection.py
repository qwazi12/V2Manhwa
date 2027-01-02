"""Static audit of the original provider request against temporary text pins.

The component request shares its tool family. It must not acquire a binding
from the shared design request, nor may a request convey any approval.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_full_scene_scope as F
from studio import typed_design_projection as I, provider_stage_requests as PS

PC,TD,PRQ = I.PC,I.TD,I.PRQ


class Tests(unittest.TestCase):
    def test_only_original_request_with_exact_tool_proofs(self):
        from gateset import ROUTES
        h,p,s,_,_ = F.fixture(self)
        graph = F.R.graph_for(p,h)
        by,out = graph[:2]
        req = PC.requirements(**{k:s[k] for k in (
            'cast','rates','character_mode','render_mode','environment_mode',
            'sound_mode','audio_mode','source_mode')})
        original = deepcopy(s)
        sid, = [i for i,st in by.items() if any(
            o['kind']==PRQ.KIND and o.get('role')==TD.ROLE for o in st.get('makes',()))]
        other = {i for i,items in out.items() if i!=sid and any(o['kind']==PRQ.KIND for o in items)}
        self.assertTrue(other)
        self.assertTrue(any(o.get('role','').startswith(F.TC.ROLE) for i in other
                            for o in by[i]['makes']))
        rules,audit = I.project(p,s,h,graph,req)
        self.assertEqual(s,original)
        self.assertNotIn(TD.ROLE,req)
        self.assertEqual(audit['bindings'][TD.ROLE],[sid])
        self.assertNotIn(sid,audit['auxiliary'])
        self.assertTrue(other<=set(audit['auxiliary']))
        self.assertEqual(rules[TD.ROLE].guard_direct,TD.TOOLS)
        self.assertFalse(rules[TD.ROLE].optional)
        self.assertEqual([audit['bindings'][k][0] for k in rules[TD.ROLE].direct],
                         [stage for stage,_ in graph[4][sid].values()])
        self.assertEqual(list(PS.request_faults(rules,audit['bindings'],graph,h)),
                         [(PRQ.KIND,'unbound or foreign provider request stage '+i)
                          for i in by if i in other])

        report = PC.examine(PC.canon(p),PC.canon(s),PC.digest(s),
            policy=F.R.RUN.PL.POLICY,routes=ROUTES,root=ROOT,home=h)
        row, = [r for r in report['bound_rows'] if r['role']==TD.ROLE]
        self.assertEqual((row['stage'],row['selected_inputs']),(sid,by[sid]['inputs']))
        self.assertCountEqual(row['guard_inputs'],by[sid]['guard_inputs'])
        self.assertEqual(len(row['guard_inputs']),len(TD.TOOLS))
        faults = report['structural_faults']
        self.assertFalse(any(f['role']==TD.ROLE or f['stage']==sid for f in faults))
        who, = s['cast']
        role = F.TC.ROLE+who
        component, = [i for i in other if by[i]['makes'][0]['role']==role]
        self.assertIn((role,component),[(r['role'],r['stage']) for r in report['bound_rows']])
        self.assertFalse(any(f['stage']==component or f['code']=='PROVIDER_REQUEST_SCOPE'
                             and f['detail'].endswith(' '+component) for f in faults))
        foreign = other-{component}
        self.assertTrue(foreign<={f['stage'] for f in faults if f['code']=='AUXILIARY_BYPASS'})
        self.assertTrue(all(any(f['code']=='PROVIDER_REQUEST_SCOPE' and
                                f['detail'].endswith(' '+i) for f in faults) for i in foreign))
        self.assertFalse(report['shape_complete'] or report['production_ready'])
        self.assertIsNone(report['contract'])

        hidden = dict(s,auxiliary=[i for i in s['auxiliary'] if i!=sid])
        with self.assertRaises(ValueError):
            I.project(p,hidden,h,graph,req)
        for change in ('retry','originals','guard'):
            with self.subTest(change=change):
                altered = deepcopy(p)
                stage, = [st for st in altered['stages'] if st['id']==sid]
                if change=='retry':
                    stage['retries'] = 1
                elif change=='originals':
                    selected = stage['inputs']
                    selected[-1],selected[-2] = selected[-2],selected[-1]
                else:
                    stage['guard_inputs'].reverse()
                with self.assertRaises(ValueError):
                    I.project(altered,dict(s,project_sha256=PC.digest(altered)),h,
                              F.R.graph_for(altered,h),req)


if __name__=='__main__':
    unittest.main(verbosity=2)
