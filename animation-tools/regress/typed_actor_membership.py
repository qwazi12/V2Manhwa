"""Unsigned metadata only. No signatures, candidate images or provider work."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_actor_requests as F, typed_design_requests as D
from regress import typed_single_actor_setup as setup
from studio import typed_actor_membership as membership

TA,PC = F.T,F.PC


class Tests(unittest.TestCase):
    def test_shared_return_against_current_scene_work(self):
        home,result = setup.projection(self)
        jobs,inputs = D.design_document(result['project'],home,result['scope'],with_inputs=True)
        work,owner = (PC.strict(inputs[k]['raw']) for k in ('source_work','owner_intent'))
        cast,authors = TA.A.source_actors(work,owner)
        who, = cast
        self.assertIn('eyes-open',cast[who]['requirements']['expressions'])
        def checked(doc):
            pack,pins = F._data(doc)
            actors = TA._complete(doc,pack,pins)
            return actors,cast,authors,doc,pins[TA.SI.MODE]
        self.assertTrue(membership.verify(*checked(jobs)))

        # Even a freshly rehashed and internally complete pack must still
        # match the actual source, expression roster and owner choices.
        for fault in ('missing','extra','mentions','requirements','owner'):
            doc = deepcopy(jobs)
            rows = doc['jobs']
            row, = [j for j in rows if j['role']=='expression:eyes-open']
            if fault=='missing':
                rows.remove(row)
            elif fault=='extra':
                rows.append(dict(row,role='expression:foreign'))
            elif fault=='mentions':
                row['source_spans'] = [dict(test_only='other story')]
            elif fault=='requirements':
                row['requirements_sha256'] = PC.digest(['other requirements'])
            else:
                pin, = [p for p in doc['references'] if p['id']==TA.SI.MODE]
                pin['version'] += 1
            for j in rows:
                j['id'] = PC.digest({k:v for k,v in j.items() if k!='id'})
            rows.sort(key=lambda j:j['id'])
            doc['jobs_sha256'] = PC.digest({k:v for k,v in doc.items() if k!='jobs_sha256'})
            replay = checked(doc)
            with self.subTest(fault=fault),self.assertRaises(PC.ContractError):
                membership.verify(*replay)


if __name__=='__main__':
    unittest.main(verbosity=2)
