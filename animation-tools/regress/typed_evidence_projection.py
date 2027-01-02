"""Unsigned one-scene declarations only. No issuance or worker execution."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_full_scene_scope as F
from studio import typed_evidence_projection as I

PC,TD,E = I.PC,I.TD,I.E


class Tests(unittest.TestCase):
    def test_current_component_attempt_and_remaining_return_debt(self):
        from gateset import ROUTES
        home,p,s,_,_ = F.fixture(self)
        graph = F.R.graph_for(p,home)
        by,_,_,_,selected,guards = graph
        who, = s['cast']
        role = E.TCT.ROLE+who
        req = PC.requirements(**{k:s[k] for k in (
            'cast','rates','character_mode','render_mode','environment_mode',
            'sound_mode','audio_mode','source_mode')})
        original = deepcopy(s)
        rules,audit = I.project(p,s,home,graph,req)
        self.assertEqual(s,original)
        self.assertEqual({k:rules[k] for k in req},req)
        bound = audit['bindings']
        shared = [*(TD.PREFIX+k for k in E.PA.KINDS),*TD.POSITIONS,TD.PREFLIGHT]
        _,groups = E._groups(req,s)
        keys = [*shared,*(pairs[0][1] for pairs in groups.values())]
        for key in keys:
            sid, = bound[key]
            self.assertIn(sid,s['auxiliary'])
            self.assertNotIn(sid,audit['auxiliary'])
            self.assertEqual(by[sid]['makes'][0]['request_role'],TD.ROLE if key in shared else role)
        # Shared design readiness and later records stay in the dedicated
        # auxiliary roster, separate from all actor-specific obligations.
        late = {sid for sid,st in by.items() for o in st.get('makes',())
                if o.get('request_role')==TD.ROLE and o['kind'] in
                (*E.RD.KINDS,E.AE.KIND,E.RT.KIND,*E.PT.KINDS,*E.PBS.KINDS)}
        self.assertEqual(len(late),len(E.RD.KINDS)+2+len(E.PT.KINDS)+len(E.PBS.KINDS))
        self.assertTrue(late<=set(audit['auxiliary']))
        E._validate(rules,bound,graph,home,audit)
        auth, = bound['component-authorization@'+who]
        content,terminal = (bound[k][0] for k in E.PT.roles(role))
        record,_,charge,settled = (bound[k][0] for k in E.PBS.roles(role))
        self.assertEqual(list(selected[settled]),[auth,terminal,charge,content])
        self.assertEqual(list(guards[record]),[terminal])
        for i in (terminal,content):
            self.assertEqual(list(guards[i]),bound['component-started@'+who])

        report = PC.examine(PC.canon(p),PC.canon(s),PC.digest(s),policy=F.R.RUN.PL.POLICY,
                            routes=ROUTES,root=ROOT,home=home)
        rows = {r['role']:r for r in report['bound_rows']}
        for key in keys:
            sid, = bound[key]
            row = rows[key]
            self.assertEqual((row['stage'],row['selected_inputs'],row['guard_inputs']),
                             (sid,list(selected[sid]),list(guards[sid])))
        faults = report['structural_faults']
        self.assertFalse([f for f in faults if f['code'].startswith('PROVIDER_')
                          and f['code'].endswith('_SCOPE')])
        self.assertEqual([(f['role'],f['stage']) for f in faults
                          if f['code']=='UNCONSUMED_CHARACTER_EVIDENCE'
                          and f['role'].startswith('component-')],[])
        self.assertFalse([f for f in faults if f['code']=='FOREIGN_CHARACTER_SCOPE'])
        self.assertTrue(any(f['code']=='LIVE_CHARACTER_RASTER_UNPROVEN' for f in report['holds']))
        missing = {f['role'] for f in faults if f['code']=='MISSING_ROLE'}
        for prefix in ('component-return-bytes','component-raw','component-batch','component-pack',
                       'component-observation','component-recipe','component-materialized','multiview'):
            role = prefix+'@'+who
            self.assertNotIn(role,missing)
            self.assertIn(role,rows)
            self.assertIn(settled,graph[3][rows[role]['stage']])
        for prefix in ('design-provider-request','design-pack'):
            self.assertIn(prefix+'@'+who,missing)
        self.assertIn('character-sheet@'+who,rows)
        self.assertNotIn('character-sheet@'+who,missing)
        self.assertTrue(any(f['code']=='MISSING_DIRECT_INPUT' and f['role']=='design-observation@'+who for f in faults))
        self.assertTrue(any(f['code']=='AUXILIARY_BYPASS' and f['stage'] in late for f in faults))
        self.assertFalse(report['shape_complete'] or report['production_ready'])
        self.assertIsNone(report['contract'])

        for sid in (auth,settled,bound[TD.PREFLIGHT][0]):
            hidden = dict(s,auxiliary=[i for i in s['auxiliary'] if i!=sid])
            with self.subTest(hidden=sid), self.assertRaises(ValueError):
                I.project(p,hidden,home,graph,req)
        for change in ('foreign','guard','selected','retry','alias'):
            altered = deepcopy(p)
            stages = {st['id']:st for st in altered['stages']}
            if change=='foreign':
                stages[auth]['makes'][0]['request_role'] = role+'-other'
            elif change=='guard':
                # Same kind, wrong request. Keep the runner complement exact.
                other, = [i for i in late if stages[i]['makes'][0]['kind']==E.RT.KIND]
                stages[terminal]['needs'][-1] = other
                stages[terminal]['guard_inputs'] = [other]
            elif change=='selected':
                stages[settled]['inputs'].reverse()
            elif change=='retry':
                stages[bound[TD.PREFLIGHT][0]]['retries'] = False
            else:
                stages[record]['inputs'].append(terminal)
                stages[record]['guard_inputs'] = []
            with self.subTest(change=change), self.assertRaises(ValueError):
                I.project(altered,dict(s,project_sha256=PC.digest(altered)),home,
                          F.R.graph_for(altered,home),req)


if __name__=='__main__':
    unittest.main(verbosity=2)
