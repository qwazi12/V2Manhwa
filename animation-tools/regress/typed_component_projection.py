"""Declaration-only cast replay with unsigned local data and no worker calls."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_full_scene_scope as F
from studio import typed_component_projection as I, provider_stage_requests as PS

PC,TD,TC = I.PC,I.TD,I.TC


class Tests(unittest.TestCase):
    def test_request_and_job_keep_native_obligations(self):
        from gateset import ROUTES
        home,p,s,_,_ = F.fixture(self)
        graph = F.R.graph_for(p,home)
        by,out,_,_,selected,guards = graph
        who, = s['cast']
        role,job = I.TCT.ROLE+who,TC.BATCH+who
        sid, = [i for i,st in by.items() if any(o.get('role')==role for o in st.get('makes',()))]
        producer = by[sid]['needs'][0]
        req = PC.requirements(**{k:s[k] for k in (
            'cast','rates','character_mode','render_mode','environment_mode',
            'sound_mode','audio_mode','source_mode')})
        original = deepcopy(s)
        rules,audit = I.project(p,s,home,graph,req)
        self.assertEqual(s,original)
        self.assertEqual({k:rules[k] for k in req},req)
        self.assertEqual(audit['bindings'][job],[producer])
        self.assertEqual(audit['bindings'][role],[sid])
        self.assertEqual(set(s['auxiliary'])-set(audit['auxiliary']),
                         {producer,sid,TD.JOB,TD.SAS.SOURCE,TD.SAS.WORK,TD.SI.MODE,TD.DISPATCH,
                          *audit['bindings'][TD.ROLE]})
        self.assertEqual(list(selected[sid])[:-len(TD.TOOLS)],[producer,*by[producer]['inputs']])
        self.assertCountEqual(guards[sid],[out[audit['bindings'][k][0]][0]['id'] for k in TD.TOOLS])
        self.assertEqual(list(PS.request_faults(rules,audit['bindings'],graph,home)),[])

        report = PC.examine(PC.canon(p),PC.canon(s),PC.digest(s),policy=F.R.RUN.PL.POLICY,
                            routes=ROUTES,root=ROOT,home=home)
        row, = [r for r in report['bound_rows'] if r['role']==role]
        self.assertEqual((row['stage'],row['selected_inputs']),(sid,by[sid]['inputs']))
        self.assertCountEqual(row['guard_inputs'],by[sid]['guard_inputs'])
        faults = report['structural_faults']
        self.assertFalse(any(f['role']==role or f['stage']==sid or f['code']=='PROVIDER_REQUEST_SCOPE'
                             for f in faults))
        self.assertFalse(any(f['code']=='MISSING_DIRECT_INPUT' and f['role']==job for f in faults))
        for key in ('character-source-context','original-design-intent'):
            parent, = s['bindings'][key]
            self.assertIn(out[parent][0]['id'],selected[producer])
        self.assertFalse(any(f['code']=='MISSING_ROLE' and f['role']=='character-sheet@'+who for f in faults))
        sheet = by[producer]['needs'][0]
        self.assertIn(sheet,audit['auxiliary'])
        self.assertFalse(any(f['code']=='AUXILIARY_BYPASS' and f['stage']==sheet for f in faults))
        self.assertIn(('character-sheet@'+who,sheet),[(r['role'],r['stage']) for r in report['bound_rows']])
        self.assertTrue(any(f['code']=='MISSING_DIRECT_INPUT' and f['role']=='design-recipe@'+who for f in faults))
        self.assertFalse(report['shape_complete'] or report['production_ready'])
        self.assertIsNone(report['contract'])

        for i in (sid,producer):
            hidden = dict(s,auxiliary=[k for k in s['auxiliary'] if k!=i])
            with self.assertRaises(ValueError):
                I.project(p,hidden,home,graph,req)
        for change in ('foreign','guard','job','retry','view'):
            altered = deepcopy(p)
            stages = {st['id']:st for st in altered['stages']}
            request = stages[sid]
            if change=='foreign':
                request['makes'][0]['role'] = I.TCT.ROLE+'other-'+who
            elif change=='guard':
                request['guard_inputs'].reverse()
            elif change=='job':
                request['inputs'][0] = TD.JOB
            elif change=='retry':
                request['retries'] = False
            else:
                view = stages[stages[producer]['needs'][-1]]
                view['retries'] = 1
            with self.subTest(change=change),self.assertRaises(ValueError):
                I.project(altered,dict(s,project_sha256=PC.digest(altered)),home,
                          F.R.graph_for(altered,home),req)


if __name__=='__main__':
    unittest.main(verbosity=2)
