"""Unsigned request metadata. No instrument, measurements, media or grants."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'gates'),str(ROOT/'render')]
from studio import run as RUN
from render import source_shadow_proof as S, optical_light_request as R, native_light_authoring as NL

L=S.L


def fixture(rate):
    base=['render','package','environment','noc','camera','light','part']
    ids=[*base,'request']
    parents=lambda items:[dict(id=i) for i in items]
    rec={i:(None,dict(id=i,kind=k,draft=False,parents=[]))
         for i,k in zip(ids,[*L.BASE,L.CA.REF,R.KIND])}
    rec['request'][1]['parents']=parents(base)
    rec['proof']=(None,dict(id='proof',kind=L.KIND,draft=False,parents=parents(ids)))
    request=R.declaration('request',rate,'s',20)
    proof=L.declaration(dict(id='proof',kind=L.KIND,path='optical-light/proof.json',
                             fps=rate,shot='s',frames=[20,20],logical='all'))
    shadow=S.declaration(dict(proof,id='shadow',kind=S.KIND,path='source-shadow/shadow.json'))
    stage=dict(id='proof',run=['{py}',L.WORKER,L.KIND],inputs=ids,makes=[proof])
    ctx=SimpleNamespace(project=dict(stages=[stage]))
    m=SimpleNamespace(source_ok=lambda:False,verdict=lambda *args:None)
    data=dict(format=R.RULES,request=request,output=proof,instrument_enrolled=False,
              physical_light_verified=False,production_release=False)
    return (m,ctx,rec,ids,proof),(m,ctx,rec,['render','noc','proof','intent'],shadow),data


class Tests(unittest.TestCase):
    def setUp(self):
        forbidden=patch.object(L,'exact_frame_sources',side_effect=AssertionError('no source access'))
        forbidden.start()
        self.addCleanup(forbidden.stop)

    def test_native_request_replayed_before_geometry(self):
        self.assertFalse(S.CAPABILITIES)
        self.assertFalse(L.CAPABILITIES)
        for rate in (24,48,60):
            light,shadow,request=fixture(rate)
            self.assertNotIn('measurement',request)
            with self.subTest(rate=rate),patch.object(S.RPV,'jd',return_value=request), \
                    patch.object(R,'response',wraps=R.response) as response:
                for fn,args in ((S.registered_geometry,shadow),(L.qualify,light)):
                    with self.assertRaisesRegex(S.PC.Hold,'owner source grant'):
                        fn(*args)
                    response.assert_called_once_with(*light)
                    response.reset_mock()

    def test_stale_or_unsigned_response_stops_both_readers(self):
        light,shadow,request=fixture(24)
        # Isolate only the request reconstruction. Keep the real producer
        # input, freshness and verdict checks. No authorization is issued.
        with patch.object(S.RPV,'jd',return_value=request),patch.object(R,'context',return_value=request):
            for fn,args in ((S.registered_geometry,shadow),(L.qualify,light)):
                with self.assertRaisesRegex(S.PC.Hold,'owner/reviewer'):
                    fn(*args)
                with patch.object(R,'context',return_value=dict(request,format='stale')):
                    with self.assertRaisesRegex(ValueError,'stale or foreign'):
                        fn(*args)
            light[2]['request'][1]['parents'].reverse()
            with self.assertRaisesRegex(ValueError,'exact derived'):
                S.registered_geometry(*shadow)

    def test_wrong_clock_or_receiver_stops_before_response(self):
        _,shadow,_=fixture(48)
        with patch.object(R,'response',side_effect=AssertionError('no response access')):
            for change in (dict(fps=24),dict(shot='foreign'),dict(frames=[40,40])):
                with self.assertRaisesRegex(ValueError,'rate/tick'):
                    S.registered_geometry(*shadow[:-1],dict(shadow[-1],**change))
            shadow[3][1]='foreign'
            with self.assertRaisesRegex(ValueError,'another native receiver'):
                S.registered_geometry(*shadow)

    def test_legacy_detached_intent_refused_for_native_designs(self):
        light,shadow,_=fixture(60)
        light[2]['request'][1]['kind']=L.INTENT
        for fmt in (NL.FORMAT,NL.LOCAL_FORMAT):
            with self.subTest(fmt=fmt),patch.object(S.RPV,'jd',return_value=dict(format=fmt)) as read:
                for fn,args in ((S.registered_geometry,shadow),(L.qualify,light)):
                    with self.assertRaisesRegex(ValueError,'late native physical-light request'):
                        fn(*args)
                    read.assert_called_once_with(light[2],'light')
                    read.reset_mock()


if __name__=='__main__':
    unittest.main()
