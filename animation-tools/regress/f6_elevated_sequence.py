"""Exact source alternating multi-elevation contacts, two unrelated numeric rigs.
No source approval or media. A second step does not reset the background foot.
"""
import copy,tempfile,unittest,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'motion'),str(ROOT/'regress'),str(ROOT/'studio')]
from f6_elevated_step import fixture as old_fixture,F
from motion import elevated_step as ES,stage as ST,solve as S
def fixture(root,k,short_body=False):
    _,L,path,_=old_fixture(root,k);name='tall' if k==0 else 'small'
    txt=('A guard waits by a step in a hall. The guard steps up onto the step. The guard steps up onto a stair.' if k==0 else 'A gardener waits by a stair in a garden. The gardener steps up onto the stair. The gardener steps up onto a step.')
    P=F.planner.make(F.story.text_source(txt),seconds=8,delivery_rates=(24,48,60));assert not P['unresolved'],P['unresolved']
    who=P['characters'][0]['id'];A=[a for a in P['actions'] if a['verb']=='step'];ground=P['opening']['people'][who]['support'];first,second=[a['target'] for a in A]
    old=next(iter(L['people'].values()));op=copy.deepcopy(old);op['surface']=ground;L['people']={who:op};
    if k==1 and not short_body:
        # Distinct independent synthetic adult morphology (not stretching an
        # existing source actor): narrower pelvis, longer leg fraction, smaller
        # feet and independent mass. The short/broad rig remains a fault case.
        body=dict(F.F.BODIES['tall'],height=1.65,hips=.046,shin=.26,thigh=.255,foot=.108,bulk=.9);offsets=F.F.offsets(body);widths=F.F.widths(body);radius=widths['foot']/2;env={}
        for side0 in 'LR':
            for part in ('foot','toes'):
                x=np.array(offsets[side0+'heel'] if part=='foot' else [0.,0.,0.],float);y=np.array(offsets[side0+'ball'] if part=='foot' else offsets[side0+'toe'],float);x[1]+=radius;y[1]+=radius
                env[side0+part]=dict(a_m=x.tolist(),b_m=y.tolist(),radius_m=radius,evidence=dict(kind='synthetic',source='independent adult fixture foot material envelope',sha256='e'*64))
        sd=F.SK.build(dict(character='fixture-adult2',id='fixture-adult2-sheet',version=1,fixture=True,height=body['height'],offsets=offsets,widths=widths,foot_envelopes=env),'0'*64);sd['mass_kg']=58;path=str(root/'adult2.json');F.SK.save(sd,path);op['skeleton']='adult2'
    surfs=list(L['surfaces'].values());L['surfaces']={ground:surfs[0],first:surfs[1]}
    # Explicit independently authored finite staggered treads,
    # with distinct closed solids bolted to exact original ground plane.
    r=copy.deepcopy(next(iter(L['requests'].values()))['params']['elevated_step']);side=r['foot'];other='R' if side=='L' else 'L';rot=F.SK.root_matrix(op['facing']);tr=np.asarray(L['objects'][0]['p']);sk=F.SK.load(path);half=abs(sk.offset['Lhip'][0])
    # Fixture treads are independently measured to contain the full material
    # toe/heel envelope, not just ankle or nominal sole rectangle.
    sole_fwd=sk.patches[side+'sole']['center'][2];radius=sk.parts[side+'toes']['radius'];fore=sk.offset[side+'ball'][2]+sk.offset[side+'toe'][2]-sole_fwd+radius
    back=sole_fwd-sk.offset[side+'heel'][2]+sk.parts[side+'foot']['radius']
    # Staggered source-named treads: lateral solid separation permits
    # alternating foot support without inventing a heel-roll primitive.
    # Measure full foot width and depth before positioning each block.
    z0=.035;z2=.055 if not short_body else -.02+fore+back+.026;top=.11 if k==0 else .075 if short_body else .10
    def surf(y,z0,z1,x0,x1):return [[x0,y,z0],[x0,y,z1],[x1,y,z1],[x1,y,z0]]
    height=.065 if k==1 and not short_body else surfs[1]['local'][0][1];initial=rot@np.array([0.,0.,-.02])+tr;op['at']=initial[[0,2]].tolist()
    L['surfaces'][ground]['local']=surf(0.,-1.5,.7,-.8,.8)
    def target_x(foot):
        w=max(sk.parts[foot+'foot']['radius'],sk.parts[foot+'toes']['radius']);r0=max(w,sk.parts[foot+'shin']['radius']);return (half if short_body and foot==other else half+w+r0+.025)*(1 if foot=='L' else -1)
    def tread(y,z,foot):
        x=target_x(foot);w=max(sk.parts[foot+'foot']['radius'],sk.parts[foot+'toes']['radius'])+.01
        return surf(y,z-back-.012,z+fore+.012,x-w,x+w)
    L['surfaces'][first]['local']=tread(height,z0,side)
    upper=copy.deepcopy(L['objects'][1]);upper['id']='upper2';L['objects'].append(upper)
    L['surfaces'][second]=dict(object='upper2',local=tread(top,z2,other),friction=dict(value=.7,source='explicit synthetic second staggered tread'))
    r['sole_center_m']=(rot@np.array([target_x(side),height,z0])+tr).tolist()
    target=rot@np.array([target_x(other),top,z2])+tr
    r.update(rig_sha256=__import__('hashlib').sha256(Path(path).read_bytes()).hexdigest(),normal_capacity_N={s:sk.data['mass_kg']*20. for s in 'LR'},format=ES.FORMAT2,plan_sha256=P['plan_sha256'],action=A[0]['id'],actor=who,source_surface=ground,destination_surface=first,previous_action=None,other_surface=ground,base_surface=ground)
    r2=copy.deepcopy(r);r2.update(action=A[1]['id'],destination_surface=second,foot=other,previous_action=A[0]['id'],other_surface=first,sole_center_m=target.tolist())
    L['requests']={a['id']:dict(params=dict(elevated_step=q)) for a,q in zip(A,(r,r2))}
    return P,L,path,A
class Tests(unittest.TestCase):
    def test_two_actual_two_step_sequences(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                h=Path(d)/str(k);h.mkdir();p,l,rig,A=fixture(h,k);s=ST.from_plan(p,l);self.assertFalse(ST.problems(s),ST.problems(s))
                M,why=S.solve(s,{s['people'][0]['skeleton']:rig});print('multi elevated',k,'PASS' if M else why,flush=True);self.assertIsNotNone(M,why)
                self.assertEqual(M['solver']['independent_native_checks']['failed'],0);who=A[0]['actor'];obs=F.temporal.Motion(M,h);K=F.support.Contacts(obs);self.assertTrue({'upper','upper2'}<=set(K.solids))
                for a in A:
                    req=next(x for x in s['requests'] if x['id']==a['id']);r=req['params']['elevated_step'];other='R' if r['foot']=='L' else 'L';land=req['phases']['swing'][1];z=M['solver']['elevated_step_witness'][a['id']]
                    self.assertEqual(z['landing_i'],land);self.assertTrue(all(v['upper_N']==0 for v in z['loads'] if v['i']<land));self.assertGreater(z['loads'][-1]['upper_N'],0.)
                    self.assertTrue(any(c['a'].get('patch')==other+'sole' and c['b'].get('surface')==r['other_surface'] and c['i']['hold'][0]<=req['i'][0] and c['i']['hold'][1]>=req['i'][1] for c in M['contacts']))
                for fps in (24,48,60):self.assertEqual(len(F.MotionClock.from_motion(M).full_export(fps)),8*fps)
                from world import plan_world as PW
                from f6_plan_world import compile
                end=s['samples_n']-1;D=dict(format=PW.FORMAT,plan_sha256=PW.raw_sha(PW.canon(p)),stage_sha256=PW.raw_sha(PW.canon(s)),actors={who:[dict(i=[0,end],condition='healthy',intent='source successive elevated steps',attention=dict(kind='point',point_m=[0.,1.,3.]),breathing=True,still_reason='standing before/after exact stepping',source='numeric fixture')]},props={},air=None)
                rep=compile(p,s,D,M,diagnostic=True);self.assertIsNotNone(rep['actor_state_plan'],rep['unresolved']);states=rep['actor_state_plan']['cast'][0]['states'];self.assertTrue(any(x['action']=='elevated_step' for x in states));self.assertFalse(any(x['action']=='walk' for x in states))
    def test_short_broad_body_reach_and_overlapping_treads_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p,l,rig,A=fixture(Path(d),1,short_body=True);s=ST.from_plan(p,l);M,why=S.solve(s,{s['people'][0]['skeleton']:rig});self.assertIsNone(M);self.assertTrue(any('step target too far' in x['why'] for x in why),why)
            h=Path(d)/'overlap';h.mkdir();p,l,rig,A=fixture(h,0);q=copy.deepcopy(l);u=q['surfaces'][A[0]['target']]['local'];v=q['surfaces'][A[1]['target']]['local'];q['surfaces'][A[1]['target']]['local']=[[x,v[0][1],z] for x,_,z in u];s=ST.from_plan(p,q);self.assertTrue(any('intersect' in x for x in ST.problems(s)));M,why=S.solve(s,{s['people'][0]['skeleton']:rig});self.assertIsNone(M,why)
    def test_wrong_foot_support_predecessor_or_stale_source_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p,l,rig,A=fixture(Path(d),0)
            for key,val in (('foot',l['requests'][A[0]['id']]['params']['elevated_step']['foot']),('other_surface','foreign'),('previous_action',None),('plan_sha256','0'*64),('destination_surface',A[0]['target'])):
                q=copy.deepcopy(l);q['requests'][A[1]['id']]['params']['elevated_step'][key]=val
                s=ST.from_plan(p,q);M,why=S.solve(s,{s['people'][0]['skeleton']:rig});self.assertIsNone(M,(key,why))
if __name__=='__main__':unittest.main()
