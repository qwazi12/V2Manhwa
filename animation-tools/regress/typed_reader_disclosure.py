"""Inert negative cases. No enrolled identities, signed fixtures or raw reads."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import typed_reader_disclosure as D


class Tests(unittest.TestCase):
    def test_gap_and_premature_completion(self):
        roots = {'a','b'}
        base = roots|{D.R.SN.SOURCE,D.ORDER,D.PAIR}
        for subset in ([D.PRODUCTS[1]],[D.PRODUCTS[0],D.PRODUCTS[2]],['other']):
            with self.assertRaises(ValueError):
                D._progress(base|set(subset),roots,True)
        for n in range(3):
            with self.assertRaises(ValueError):
                D._progress(base|set(D.PRODUCTS[:n]),roots,False)
        with self.assertRaises(ValueError):
            D._progress((base|set(D.PRODUCTS))-{D.PAIR},roots,False)

    def test_aliased_candidate_refused_lexically(self):
        home = Path('/inert')
        def root(role,files):
            return dict(id='src-'+role,kind='data',files=files,
                        assets={f:dict(sha256=D.PC.sha(f.encode())) for f in files})
        first,second = D.V.RS.PAIR
        stages = [{}]*6+[root(D.P.REVEALS,['/inert/a.json','/inert/b.json']),
                         root(first,['/inert/A.json']),root(second,['/inert/d.json'])]+[{}]*3
        with patch.object(Path,'resolve',side_effect=AssertionError('early path resolution')):
            with self.assertRaises(ValueError):
                D._pins(dict(stages=stages),dict(stages=stages[:4]),
                        dict(stages=stages[:6]),home,home/'out')

    def test_wrong_signed_filename_or_response_order(self):
        pins = [D.V._Pin('/inert/'+x+'.json',D.PC.sha(x.encode())) for x in 'abcd']
        roots = {p.path:dict(id=p.path,path=p.path,kind='data',sha256=p.sha256) for p in pins}
        commits = [dict(response_sha256=p.sha256) for p in pins[2:]]
        with patch.object(Path,'read_bytes',side_effect=AssertionError('early response read')):
            with self.assertRaises(ValueError):
                D._subjects(roots,pins[:2],pins[2:][::-1],commits)
            roots[pins[0].path]['sha256'] = pins[2].sha256
            with self.assertRaises(ValueError):
                D._subjects(roots,pins[:2],pins[2:],commits)

    def test_foreign_registered_order_cannot_open_response(self):
        class Inert:
            d = dict(artifacts={D.ORDER:dict(id=D.ORDER,path='../raw.json')})
        with patch.object(Path,'read_bytes',side_effect=AssertionError('early response read')):
            with self.assertRaises(ValueError):
                D._published(Inert(),D.ORDER,D.P.RO.PATH,{})

    def test_unsigned_inventory_stops_before_hashing(self):
        class Inert:
            trust = D.SG.PINNED.resolve()
            d = dict(releases=[],source=dict(scope={},authorised=False))
            def source_scope(self):
                raise AssertionError('premature source hashing')
        with self.assertRaises(ValueError):
            D._owner(Inert(),{},True)

    def test_partial_or_rolled_back_journal(self):
        pair = dict(scope={},work_order={},accepted_at='2027-01-01T00:00:00Z')
        docs = [dict(job_id=i,signed=dict(event=i)) for i in ('one','two')]
        for events,accepted in (({},True),({'one':'pending'},False),
                                ({'rcr:foreign':'wrong'},False)):
            with self.assertRaises(ValueError):
                D._slots(events,pair,docs,docs,accepted)


if __name__=='__main__':
    unittest.main()
