"""Inert refusal cases. No media, grants, key material or runner invocation."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import typed_reader_private as P


class Tests(unittest.TestCase):
    def test_unsigned_graph_refused_before_entry_or_product_access(self):
        home = Path('/inert')
        mode = P.TR.DR.SOURCE_KIND
        worker,kind = P.MA.ORDINARY_SCENE_PRIVATE[mode]
        stage = dict(id=P.TR.SOURCE+'-placeholder',run=['{py}',worker,mode],
                     makes=[dict(kind=kind,id='placeholder')])
        with patch.object(Path,'read_bytes',side_effect=AssertionError('early input read')), \
             patch.object(P.E,'rebuild',side_effect=AssertionError('early factory replay')):
            for stages in ([],[stage]):
                for auth in (None,{},(None,None),({},None),({'payload':{}},None)):
                    with self.subTest(stages=len(stages),auth=auth), self.assertRaises(ValueError):
                        P.rebuild({},home,{},home/'out',project=dict(name='inert',stages=stages),
                                  ref={},authority=auth,entry_spec='',entry_sha256='',report_sha256='')

    def test_no_reordering_or_interleaving_private_return_groups(self):
        groups = dict(source=[dict(id='a'),dict(id='b')],raw=[dict(id='x'),dict(id='y')])
        for ids,pending in (('','source'),('b a','raw'),('a','raw'),('a b z','raw'),
                            ('a b a','raw'),('a b x',None),('a b y x',None),
                            ('a b x z y',None),('a b x y a',None)):
            with self.subTest(ids=ids,pending=pending), self.assertRaises(ValueError):
                P._order([dict(id=i) for i in ids.split()],groups,pending)

    def test_setup_inventory_and_physical_identity_are_immutable(self):
        i,j = 'src:story.txt','src:worker.py'
        old = ({i:(Path('/inert/story.txt'),'data','a'*64)}, {i:(False,None)},
               {i:'a'*64}, {i:dict(device=1,inode=1)})
        for change in ('missing','alias','bytes','inode','path','extra-root'):
            paths,meta,hashes,physical = current = deepcopy(old)
            paths[j] = (Path('/inert/worker.py'),'code',None)
            hashes[j] = 'b'*64
            physical[j] = dict(device=1,inode=2)
            if change=='missing':
                for table in current:del table[i]
            elif change=='alias':
                physical[j] = physical[i]
            elif change=='inode':
                physical[i]['inode'] = 3
            elif change=='bytes':
                hashes[i] = 'c'*64
                paths[i] = (paths[i][0],'data',hashes[i])
            elif change=='path':
                paths[i] = (Path('/inert/other.txt'),'data',hashes[i])
            else:
                paths[j] = (Path('/inert/extra.json'),'data',hashes[j])
                meta[j] = (False,None)
            with self.subTest(change=change), self.assertRaises(ValueError):
                P._inventory(old,current)


if __name__=='__main__':
    unittest.main()
