"""Source-driven stationary two-foot jump and landing, numeric fixtures only."""
import copy,hashlib,tempfile,unittest,sys
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parent))
from pathlib import Path
from regress import f6_elevated_step as E
from motion import grounded_jump as J,solve as S,stage as ST
F=E.F
def fixture(root,k):
    _,_,rig,_=E.fixture(root,k)
    name='tall' if k==0 else 'small'
    txt='A guard waits in a corridor. The guard jumps up.' if k==0 else 'A gardener waits in a garden. The gardener jumps up.'
    P=F.planner.make(F.story.text_source(txt),seconds=5,delivery_rates=(24,48,60));assert not P['unresolved'],P['unresolved'];who=P['characters'][0]['id'];a=next(x for x in P['actions'] if x['verb']=='jump');surf=P['opening']['people'][who]['support'];pos=[0.,0.,0.] if k==0 else [2.,.18,-1.]
    L=dict(people={who:dict(skeleton=name,at=[pos[0],pos[2]],surface=surf,facing=0. if k==0 else 90.)},surfaces={surf:dict(object='platform',friction=dict(value=.8,source='synthetic fixture'),local=[[-1.,0.,-1.],[-1.,0.,1.],[1.,0.,1.],[1.,0.,-1.]])},objects=[dict(id='platform',static=True,p=pos,q=[1.,0.,0.,0.])],requests={})
    L['requests'][a['id']]=dict(params=dict(grounded_jump=dict(format=J.FORMAT,plan_sha256=P['plan_sha256'],rig_sha256=hashlib.sha256(Path(rig).read_bytes()).hexdigest(),actor=who,action=a['id'],surface=surf,flight_frames=5 if k==0 else 3,transition_frames=10 if k==0 else 7,compression_m=.045 if k==0 else .02,normal_capacity_N={'L':1500.,'R':1500.},evidence=dict(kind='synthetic-fixture',sha256='e'*64,description='independent short stationary jump metric fixture'))))
    return P,L,ST.from_plan(P,L),{name:rig},a
class Tests(unittest.TestCase):
    def test_two_actual_source_jumps(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                h=Path(d)/str(k);h.mkdir();p,l,s,r,a=fixture(h,k)
                self.assertFalse(ST.problems(s),ST.problems(s));M,why=S.solve(s,r);print('jump',k,'PASS' if M else why,flush=True)
                self.assertIsNotNone(M,why)
                if k==1:
                    older=copy.deepcopy(l);q=older['requests'][a['id']]['params']['grounded_jump'];q.update(flight_frames=4,transition_frames=10,compression_m=.03)
                    refused,err=S.solve(ST.from_plan(p,older),r);self.assertIsNone(refused,err);self.assertTrue(any('ankle flex' in x['why'] for x in err),err)
                z=M['solver']['grounded_jump_witness'][a['id']];self.assertEqual(z['status'],'PROVISIONAL_NUMERIC_JUMP');self.assertFalse(z['production_eligible']);self.assertEqual(M['solver']['independent_native_checks']['failed'],0)
                for fps in (24,48,60):self.assertEqual(len(F.MotionClock.from_motion(M).full_export(fps)),5*fps)
                from world import plan_world as PW
                from f6_plan_world import compile
                who=a['actor'];end=s['samples_n']-1
                directives=dict(format=PW.FORMAT,plan_sha256=PW.raw_sha(PW.canon(p)),stage_sha256=PW.raw_sha(PW.canon(s)),actors={who:[dict(i=[0,end],condition='healthy',intent='source jump',attention=dict(kind='point',point_m=[0.,1.,3.]),breathing=True,still_reason='quiet before or after jump',source='numeric fixture')]},props={},air=None)
                w=compile(p,s,directives,M,diagnostic=True);self.assertIsNotNone(w['actor_state_plan'],w['unresolved'])
                rows=w['actor_state_plan']['cast'][0]['states'];self.assertTrue(any(v['action']=='grounded_jump' for v in rows));self.assertFalse(any(v['action']=='walk' for v in rows))
                tampered=copy.deepcopy(M);tampered['contacts']=[v for v in tampered['contacts'] if not (v.get('a',{}).get('actor')==who and v['a'].get('patch')=='Lsole' and v.get('mode')=='plant' and v['i']['hold'][0]==z['landing_i'])]
                with self.assertRaises(ValueError):J.measure(tampered,s,h)

    def test_strict_canonical_library_and_source_jump_family(self):
        from motion import worker as W
        for name in ('actions.json','lexicon.json'):
            W.exact_json((Path(__file__).resolve().parents[1]/'plan'/name).read_bytes(),name)
        with tempfile.TemporaryDirectory() as d:
            p,l,s,r,a=fixture(Path(d),0)
            original=l['requests'][a['id']]['params']['grounded_jump']
            for txt in ('A guard waits in a corridor. The guard jumps over a stool.','A guard waits in a corridor. The guard leaps up.'):
                p=F.planner.make(F.story.text_source(txt),seconds=5,delivery_rates=(24,48,60))
                self.assertFalse(p['unresolved'],p['unresolved']);a=next(x for x in p['actions'] if x['verb']=='jump')
                metric=copy.deepcopy(original);metric.update(plan_sha256=p['plan_sha256'],actor=a['actor'],action=a['id'],surface=p['opening']['people'][a['actor']]['support'])
                with self.assertRaises(ValueError):J.source(p,a,metric)
    def test_invalid_source_calibration(self):
        with tempfile.TemporaryDirectory() as d:
            p,l,s,r,a=fixture(Path(d),0)
            for key,val in (('flight_frames',True),('rig_sha256','0'*64),('surface','foreign'),('normal_capacity_N',{'L':1.,'R':1.}),('compression_m',.5)):
                q=copy.deepcopy(l);q['requests'][a['id']]['params']['grounded_jump'][key]=val
                M,why=S.solve(ST.from_plan(p,q),r);self.assertIsNone(M,(key,why))
if __name__=='__main__':unittest.main()
