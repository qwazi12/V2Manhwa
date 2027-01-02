"""One-scene C3 history, return roster and catalog guards using inert metadata.

No private records, workers, signatures, journal or returned media are created.
Receipt shapes alone must never authorize intake or adoption.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_single_catalog as F, inert_receipt_inputs as C
from studio import typed_settled_replay as history

R,TA,PC = F.R,F.TA,F.PC


class Tests(unittest.TestCase):
    def test_single_actor_history_and_catalog(self):
        home,_,_,project,plan,pins,catalog,_ = F.fixture(self)
        graph = R.TR._graph(project,home)
        selection = R._selection(graph,plan)
        (who,(rid,ids)), = selection.items()
        self.assertEqual(history._scope(project,rid,actor=True),
                         (graph,ids,{i:i for i in ids.values()}))
        self.assertEqual([s['id'] for s in catalog['project']['stages']
                          if any(o.get('role')==R.TCT.ROLE+who for o in s.get('makes',()))],[rid])
        ji = ids['job_set']
        jobs,pack = plan['component_jobs'][who],plan['component_packs'][who]
        inputs = graph[0][rid]['inputs']
        a,d,c = C.records(project['name'],pins[ji],jobs['jobs'])
        current = dict(pins)
        current[rid] = dict(C.pin(rid,R.TD.PRQ.KIND),sha256=a['provider_request_sha256'])
        for row,item in zip(d['files'],pack['items'],strict=True):
            self.assertEqual(row['job'],item['job'])
            row.update({k:item['measurement'][k] for k in ('bytes','sha256')})
        def replay(refs,delivery,bill,actor=True):
            return history._receipts(project,rid,inputs,refs,jobs,a,delivery,bill,actor=actor)
        self.assertEqual(replay(current,d,c),{row['job']:row for row in d['files']})
        with self.assertRaises(ValueError):
            replay(current,d,c,actor=False)
        with self.assertRaises(ValueError):
            history._records(None,project,graph,list(ids.values()),actor=True)
        with self.assertRaises(ValueError):
            F.catalog.checked(None,project,home,TA.runtime_scope(project,home),[],{})

        for change in ('request','job','plan-source','plan-intent','missing','reordered',
                       'repeated','canvas','foreign-charge','over-cap'):
            refs,delivery,bill = deepcopy((current,d,c))
            rows = delivery['files']
            if change=='request':refs[rid]['sha256'] = PC.digest('other')
            if change=='job':refs[ji]['version'] += 1
            if change=='plan-source':refs.pop(inputs[8])
            if change=='plan-intent':refs.pop(inputs[9])
            if change=='missing':rows.pop()
            if change=='reordered':rows.reverse()
            if change=='repeated':rows[1]['sha256'] = rows[0]['sha256']
            if change=='canvas':rows[0]['canvas'] = [1,1]
            if change=='foreign-charge':bill['attempt_id'] = 'other'
            if change=='over-cap':bill['charged_micro'] = a['reservation']['reserved_micro']+1
            with self.subTest(receipt=change),self.assertRaises((ValueError,KeyError)):
                replay(refs,delivery,bill)

        groups,roles = R._groups(project,graph,plan,selection,plan['component_jobs'],pins)
        existing = R._declared(graph,selection)
        self.assertEqual(R.TR.next_group(graph,groups,existing),(None,[]))
        sources,raw,(batch,),(packed,) = [roles[k+'@'+who] for k in R.STEMS.values()]
        direct = [ids[k] for k in R.DR.EVIDENCE]
        self.assertEqual(graph[0][batch]['inputs'],[*direct,*raw])
        self.assertEqual(graph[0][packed]['inputs'],[ji,batch])
        canonical = [ids[k] for k in ('job_set','authorization','terminal_evidence',
                                      'terminal_attestation','charge_evidence','settlement_attestation')]
        self.assertCountEqual(canonical,direct)
        for source,unit,item in zip(sources,raw,pack['items'],strict=True):
            self.assertEqual(graph[0][source]['inputs'],canonical)
            self.assertEqual(graph[0][unit]['inputs'],[*canonical,source])
            self.assertEqual(pins[source]['sha256'],item['raw']['sha256'])
            self.assertNotEqual(pins[source]['id'],item['raw']['id'])
        # An absent last phase is still owed. A hole before it is invalid.
        self.assertEqual(R.TR.next_group(graph,groups,existing-{packed}),
                         (R.TR.PACK,groups[R.TR.PACK]))
        with self.assertRaises(ValueError):
            R.TR.next_group(graph,groups,[*existing,packed])
        for sid in (sources[0],raw[0],batch):
            with self.subTest(missing=sid),self.assertRaises(ValueError):
                R.TR.next_group(graph,groups,existing-{sid})
        for sid,old,new in ((sources[0],direct[-1],direct[-2]),(raw[0],sources[0],sources[1]),
                            (batch,raw[0],raw[1]),(packed,batch,R.TR.BATCH)):
            changed = deepcopy(graph[0][sid])
            for k in ('inputs','needs'):
                changed[k][changed[k].index(old)] = new
            altered = ({**graph[0],sid:changed},*graph[1:])
            with self.subTest(substituted=sid),self.assertRaises(ValueError):
                R.TR.next_group(altered,groups,existing)
        self.assertFalse(catalog['can_execute'] or catalog['provider_authorized'])
        self.assertNotIn('design-adoption@'+who,catalog['actor_stages'])


if __name__=='__main__':
    unittest.main(verbosity=2)
