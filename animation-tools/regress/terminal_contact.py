"""Native terminal contact semantics, metadata-only, no rendered images or audio."""
import copy,json,sys,unittest,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'finish'))
import xsheet as XS,soundplan as SP
from rendered import Bad

def fixture(mode='slide'):
    N=241; J=[dict(i=i,actors={'a':dict(joints={'Lfoot':[i/240,0,0]})}) for i in range(N)]
    c=dict(id='contact',a=dict(actor='a',part='Lfoot',patch='Lsole'),b=dict(object='floor',surface='ground'),mode=mode,i=dict(approach=None,acquire=120,hold=[120,240],release=None))
    M=dict(format='motion-3',basis='rh-yup-m',hz=240,samples_n=N,skeletons={'a':{'sha256':'f'*64}},samples=J,presence={},contacts=[c],events=[],surfaces=[dict(id='ground',material='stone')],objects=[])
    S=dict(format='shots-1',shots=[dict(id='s',i=[0,240])],narration=[],dialogue=[]);return M,S

def pin(M):
    W=dict(format='wind-1',spans=[dict(id='calm',i=[0,M['samples_n']-1],speed=0.,direction=[1,0,0])]); b=json.dumps(W).encode();src=dict(id='synthetic',version='1',commit='a'*40,sha256=hashlib.sha256(b).hexdigest());C=dict(format=SP.WA.CONTRACT,source=src,motion_sha256=SP.WA.digest(M),units='m/s',basis='rh-yup-m',hz=M['hz'],samples_n=M['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[]);return dict(raw=b,pin=dict(source=src,contract_sha256=SP.WA.digest(C)),contract=C)

class Cases(unittest.TestCase):
    def test_terminal_hold(self):
        M,S=fixture();P=XS.build(M,S,motion_sha='a'*64);self.assertTrue(all(x['verdict']=='PASS' for x in XS.check(P,M,S,'a'*64)));self.assertEqual([(e['kind'],e['i']) for e in P['events']],[('start',120)]);self.assertEqual([P['rates'][r]['frames_n'] for r in ('24','48','60')],[24,48,60]);self.assertTrue(all(not any(':end:' in i for i in P['rates'][r]['events']) for r in P['rates']))
    def test_null_release_ends_early(self):
        M,S=fixture();M['contacts'][0]['i']['hold']=[120,239];self.assertRaises(Bad,XS.build,M,S);self.assertRaises(Bad,SP.build,M,S,pin(M))
    def test_missing_acquire(self):
        M,S=fixture();M['contacts'][0]['i']['acquire']=None;self.assertRaises(Bad,XS.build,M,S);self.assertRaises(Bad,SP.build,M,S,pin(M))
    def test_slide_to_terminal(self):
        M,S=fixture();W=pin(M);P=SP.build(M,S,W,{},'a'*64);self.assertEqual(P['cues'][0]['bed_i'],[120,240]);self.assertEqual(P['cues'][0]['bed'],[.5,1.]);self.assertTrue(all(x['verdict']=='PASS' for x in SP.check(P,M,S,W,{},'a'*64)));P['cues'][0]['bed_i']=[120,None];self.assertTrue(any(x['verdict']=='FAIL' for x in SP.check(P,M,S,W,{},'a'*64)))
    def test_initial_null_approach(self):
        M,S=fixture('plant');M['contacts'][0]['i'].update(acquire=0,hold=[0,240]);W=pin(M);P=SP.build(M,S,W,{},'a'*64);self.assertFalse(P['cues']);self.assertEqual(P['unheard'][0]['event'],'contact');self.assertIn('already there',P['unheard'][0]['reason']);self.assertTrue(all(x['verdict']=='PASS' for x in SP.check(P,M,S,W,{},'a'*64)))
    def test_real_release(self):
        M,S=fixture();M['contacts'][0]['i'].update(hold=[120,180],release=180);X=XS.build(M,S);self.assertEqual([(e['kind'],e['i']) for e in X['events']],[('start',120),('end',180)]);W=pin(M);P=SP.build(M,S,W,{},'a'*64);self.assertEqual(P['cues'][0]['bed_i'],[120,180]);self.assertTrue(all(x['verdict']=='PASS' for x in SP.check(P,M,S,W,{},'a'*64)))
if __name__=='__main__':unittest.main(verbosity=2)
