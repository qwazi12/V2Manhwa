"""Exact source group actors and orientation-disguised motion copies, numeric only."""
import copy,math,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R),str(R/'studio')]
from regress.f5_source_population import CASES,grouped
from regress.f5_generality import contract
from regress.f6_motion import numeric_skeleton,S,ST
from regress.f6_plan_world import compile
from plan import planner as P,story
from motion import layout as L
from world import actor_state as A,plan_world as W

def rotate_copy(m,src,dst,yaw):
    # Preserve each distinct source actor ID and world location. A rigid
    # reorientation/translation disguises the exact copied local animation.
    q=(math.cos(yaw/2),0.,math.sin(yaw/2),0.)
    a0=m['samples'][0]['actors'][src]['root']['p'];b0=m['samples'][0]['actors'][dst]['root']['p'];d=A.sub(b0,A.qrot(q,a0))
    for row in m['samples']:
        a=copy.deepcopy(row['actors'][src]);a['root']['q']=list(A.qmul(q,a['root']['q']));a['root']['p']=list(A.add(A.qrot(q,a['root']['p']),d));a['joints']={j:list(A.add(A.qrot(q,v),d)) for j,v in a['joints'].items()};row['actors'][dst]=a
    return m

class Tests(unittest.TestCase):
    def test_actual_distinct_native_group_members_and_offscreen_rotated_copy(self):
        with tempfile.TemporaryDirectory() as td:
            paths={k:numeric_skeleton(Path(td),k) for k in ('small','tall')}
            for text,_,n in CASES:
                p=P.make(story.text_source(text),seconds=5,delivery_rates=(24,48,60));self.assertEqual(p['status'],'COMPLETE',p['unresolved']);g=grouped(p);members=g['members'];self.assertEqual(len(members),n)
                # Same approved model may furnish multiple anonymous roles;
                # distinct placement and independently measured motion still
                # required. Second case uses a different body morphology.
                key='tall' if n==3 else 'small';actors={a['id']:(key,-3.+2*i,0.,30.*i) for i,a in enumerate(p['characters'])};raw,C,ss=contract(p,dict(text=text,actors=actors,props={}),{key:paths[key]});lay=L.generate(raw,C,ss)['layout'];st=ST.from_plan(p,lay);self.assertFalse(ST.problems(st));m,why=S.solve(st,{key:paths[key]});self.assertIsNotNone(m,why)
                end=m['samples_n']-1;directives=dict(format=W.FORMAT,plan_sha256=W.raw_sha(W.canon(p)),stage_sha256=W.raw_sha(W.canon(st)),actors={},props={},air=None)
                for w in actors:
                    a=m['samples'][0]['actors'][w];forward=A.head_dir(m,0,w);point=A.add(a['joints']['head'],A.mul(forward,3.));directives['actors'][w]=[dict(i=[0,end],condition='healthy',intent='synthetic independent waiting directive',attention=dict(kind='point',point_m=list(point)),breathing=True,still_reason='waiting as explicit source',source='independently authored synthetic stationary condition/attention; no real source tissue approval')]
                rec=compile(p,st,directives,m,diagnostic=True);ap=rec['actor_state_plan'];self.assertIsNotNone(ap,rec['unresolved']);self.assertEqual(set(q['id'] for q in ap['cast']),set(actors));self.assertTrue(all(set(r['actors'])==set(actors) for r in m['samples']));source,dest=members[:2]
                # Off-camera visibility does not erase full physical state.
                vis=dict(format=A.VIS,source='synthetic per-actor camera visibility testing',motion_sha256=A.digest(m),actors={w:[dict(i=k,state='out' if w==dest else 'visible') for k in range(end+1)] for w in actors})
                tracks=A.compile_state(m,ap,vis);find=A.check(m,ap,tracks,vis)
                self.assertFalse([x for x in find if x['verdict']=='FAIL'],find)
                self.assertEqual(len(next(t for t in tracks['tracks'] if t['id']==dest)['samples']),end+1)
                bad=rotate_copy(copy.deepcopy(m),source,dest,.6);vis['motion_sha256']=A.digest(bad);check=A.check(bad,ap,A.compile_state(bad,ap,vis),vis)
                self.assertTrue(any(f['rule']=='ACT-06' and f['verdict']=='FAIL' and 'constant-frame rotated copy' in f['observed'] and set(f['entity'].split('|'))=={source,dest} for f in check),check)
                missing=copy.deepcopy(m);del missing['samples'][end//2]['actors'][dest];self.assertEqual(A.verdict(A.check(missing,ap)),'FAIL')
                print('actual source population',len(actors),'native samples',end+1,'offscreen state and rotated-copy fault caught',flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
