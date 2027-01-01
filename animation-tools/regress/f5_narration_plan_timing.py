"""Data-only exact pre-motion narration constraints; no generated audio."""
import copy,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from plan import planner as P,story,schema as X
from narration import plan_timing as N
from narration import align as AL
def rat(x):q=Fraction(x);return [q.numerator,q.denominator]
def span(a,b):return [rat(a),rat(b)]
def fixture(text='In a shop, a clerk walks. The clerk stops.',lengths=(2,3)):
    p=P.make(story.text_source(text));at=0;S=[];B=[];W=[];G=[]
    for i,(beat,d) in enumerate(zip(p['beats'],lengths)):
        end=at+d;sid='take-'+str(i+1);bid=beat['id'];u=beat['units']
        # Frozen synthetic metadata only; not an assertion of actual narration.
        t=Fraction(at)+Fraction(1,4);v=t+Fraction(1,4)
        W.append(dict(i=i,shot_id=sid,beat_id=bid,time=span(t,v),text='word'))
        for a,b in ((at,t),(v,end)):
            G.append(dict(id='gap-'+str(len(G)),shot_id=sid,beat_id=bid,time=span(a,b),source_ids=u,kind='hold',intent='Maintain visual continuity'))
        n=[int(at*240),int(end*240)]
        S.append(dict(id=sid,beat_id=bid,source_ids=u,word_range=[i,i+1],native_range=n,time=span(at,end),duration=rat(d),exposure_requests={str(r):dict(frame_range=[n[0]//(240//r),n[1]//(240//r)],frames=(n[1]-n[0])//(240//r),drawing_cadence=None,authority='timing-request-only') for r in (24,48,60)}))
        B.append(dict(id=bid,shot_ids=[sid],source_ids=u,word_range=[i,i+1],native_range=n));at=end
    al=dict(format='narration-aligned-timing-1',version=1,authority='timing-only-no-semantic-or-audio-reading-proof',input_sha256={k:'1'*64 for k in ('text','audio','words','scope','plan')},duration=rat(at),hz=rat(240),samples_n=int(at*240)+1,common_cut_step_native=20,export_frames={str(r):int(at*r) for r in (24,48,60)},shots=S,beats=B,words=W,silence_obligations=G,verdict='PASS',blocking=False,findings=[],timing_witness=dict(status='NEEDS REVIEW',independent_word_time_witness_required=True,independent_verified_transcription_required=True),production_blocking=True)
    return p,al
def compile(p,a,**replace):
    x=X.canon(p).encode();y=AL.canonical(a);pins=dict(plan=N.sha(x),alignment=N.sha(y),source=p['source']['sha256']);pins.update(replace)
    return N.compile_plan(x,y,pins)
class Tests(unittest.TestCase):
    def test_controls(self):
        for text in ('In a shop, a clerk walks. The clerk stops.','In a garden, a gardener nods. The gardener smiles.'):
            p,a=fixture(text);q,r=compile(p,a)
            self.assertEqual(q['actions'],p['actions'])
            self.assertEqual(q['timing']['frames'],120)
            self.assertEqual([(s['id'],s['f']) for s in q['shots']],[('take-1',[0,48]),('take-2',[48,120])])
            self.assertEqual(r['status'],'NEEDS REVIEW');self.assertTrue(r['production_blocking'])
            self.assertEqual(r['silence_obligations'],a['silence_obligations'])
            self.assertEqual(compile(p,a),(q,r))
            self.assertFalse([f for f in X.check(q) if f['verdict'] in ('FAIL','NEEDS REVIEW')])
    def test_actual_cli_and_replay(self):
        p,a=fixture();x=X.canon(p).encode();y=AL.canonical(a);pins=dict(plan=N.sha(x),alignment=N.sha(y),source=p['source']['sha256'])
        with tempfile.TemporaryDirectory() as d:
            D=Path(d);(D/'p').write_bytes(x);(D/'a').write_bytes(y)
            cmd=[sys.executable,str(ROOT/'narration/plan_timing.py'),'--plan',str(D/'p'),'--alignment',str(D/'a'),'--plan-sha',pins['plan'],'--alignment-sha',pins['alignment'],'--source-sha',pins['source'],'--out',str(D/'out'),'--receipt',str(D/'r')]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            q,r=(D/'out').read_bytes(),(D/'r').read_bytes();self.assertTrue(N.verify(x,y,pins,q,r)['production_blocking'])
            with self.assertRaises(N.Refused):N.verify(x,y,pins,q+b' ',r)
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0);self.assertEqual((D/'out').read_bytes(),q)
    def test_wrong_export_metadata(self):
        p,a=fixture();a['shots'][0]['exposure_requests']['60']['frames']-=1
        with self.assertRaises(N.Refused):compile(p,a)
    def test_stale(self):
        p,a=fixture()
        for k in ('plan','alignment','source'):
            with self.assertRaises(N.Refused):compile(p,a,**{k:'0'*64})
    def test_wrong_source_shot(self):
        p,a=fixture();a['beats'][0]['source_ids']=a['shots'][0]['source_ids']=['000_002']
        for q in a['silence_obligations'][:2]:q['source_ids']=['000_002']
        with self.assertRaises(N.Refused):compile(p,a)
    def test_gap(self):
        p,a=fixture();a['silence_obligations'].pop()
        with self.assertRaises(N.Refused):compile(p,a)
    def test_word_crosses_cut(self):
        p,a=fixture();a['words'][0]['time']=span(1,3)
        with self.assertRaises(N.Refused):compile(p,a)
    def test_no_fake_witness(self):
        p,a=fixture();a['timing_witness']['status']='PASS'
        with self.assertRaises(N.Refused):compile(p,a)
    def test_constrained_impossible(self):
        p,a=fixture('In a garden, a gardener walks and stops. The gardener smiles.',lengths=(Fraction(5,4),3))
        # Exact integer sample indices even for half-second duration.
        for row in a['shots']+a['beats']:row['native_range']=[int(z) for z in row['native_range']]
        a['samples_n']=int(a['samples_n'])
        with self.assertRaisesRegex(N.Refused,'no verified feasible'):compile(p,a)
if __name__=='__main__':unittest.main(verbosity=2)
