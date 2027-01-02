"""Metadata only. No commands, grants, real receipts or image files."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import run
from motion import preview_execution as PX, preview_technical as T
from regress.source_fixture_helpers import pin


class Tests(unittest.TestCase):
    def test_current_receipt_header_and_order_only(self):
        # Exercise the producer's JSON projection on deliberately inert records.
        for rate in (24,48,60):
            plan_pin = pin('plan',T.KIND)
            frames = [dict(n=n,i=n*(240//rate),shot='test',geometry_sha256=T.BP.digest([n,rate]))
                      for n in range(2)]
            plan = dict(backend=pin('backend',T.BACKEND),alignment_scope=frames)
            measured = dict(child_receipt_sha256='0'*64,
                            outputs=[dict(r,readbacks={},measurement_meta={}) for r in frames])
            receipt = PX.receipt(plan,plan_pin,plan['backend'],{},{},{},measured,'receipt',{})
            self.assertEqual(receipt['format'],PX.RULES)
            T.check_execution_scope(receipt,'receipt',plan,plan_pin)
            for fault in ('old','other','plan','backend','rate','missing','repeated','reversed','release'):
                changed = deepcopy(receipt)
                if fault=='old': changed['format']='native-preview-render-execution-1'
                if fault=='other': changed['execution_id']='different'
                if fault in ('plan','backend'): changed[fault]['version']+=1
                if fault=='rate': changed['outputs'][1]['i']+=1
                if fault=='missing': changed['outputs'].pop()
                if fault=='repeated': changed['outputs'][1]=changed['outputs'][0]
                if fault=='reversed': changed['outputs'].reverse()
                if fault=='release': changed['production_release']=True
                with self.subTest(rate=rate,fault=fault),self.assertRaises(ValueError):
                    T.check_execution_scope(changed,'receipt',plan,plan_pin)


if __name__=='__main__':
    unittest.main()
