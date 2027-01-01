"""No pixel IO: legacy observer testing protocol cannot activate real enrollment."""
import unittest
from pathlib import Path
from unittest.mock import patch
from studio import observe as A
class Tests(unittest.TestCase):
    def test_real_enrollment_cannot_activate_legacy_launcher_or_settle(self):
        for name in ('first-observer','second-observer'):
            with self.subTest(name=name),patch.object(A.OB,'enrollment',return_value=dict(entry={'version':'fixture'},origin='real',reason='numeric sentinel only')),patch.object(A.OB,'_testing',return_value=True),patch.object(A.OB,'begin',side_effect=AssertionError('must not run')),patch.object(Path,'read_bytes',side_effect=AssertionError('must not read')):
                with self.assertRaisesRegex(A.OB.Refused,'test-only'):A.look(None,name,'never.png','.',{}, {},['x'],record_receipt=False)
                rec={'observed':{'source':'observer','receipt':{'observer':name}},'image':{'path':'never.png'}}
                self.assertEqual(A.settle(None,rec,'.',bound={'scope':name},units=['x'],clock={'fps':24}),(rec,False))
    def test_lent_regression_origin_is_required_and_never_opens_media_here(self):
        for origin,testing,expected in [('test',True,True),('test',False,False),('unavailable',True,False),('real',True,False)]:
            with self.subTest(origin=origin,testing=testing),patch.object(A.OB,'enrollment',return_value=dict(entry={'version':'fixture'} if origin!='unavailable' else None,origin=origin,reason='symbolic fixture')),patch.object(A.OB,'_testing',return_value=testing):
                self.assertIs(A._fixture_observer('numeric'),expected)
if __name__=='__main__':unittest.main()
