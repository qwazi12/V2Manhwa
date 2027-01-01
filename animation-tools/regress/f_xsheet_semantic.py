"""Source-to-exposure numerical controls, deliberately no media."""
import sys,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from finish import xsheet as XS,cel_performance_binding as CB
from plan import story,planner
from motion import worker as W
H='a'*64

def fixture(text):
    p=planner.make(story.text_source(text,'typed story'),delivery_rates=(24,48,60))
    n=p['timing']['frames']*10+1
    cast={a['id'] for a in p['characters']}
    cuts=[dict(id=q['id'],i=[i*10 for i in q['f']]) for q in p['shots']]
    # Deliberately stationary skeleton joints: the source semantic event must
    # change the exposure even though the body drift checker sees no movement.
    M=dict(format='motion-3',hz=[240,1],samples_n=n,samples=[dict(i=i,actors={a:{'joints':{'head':[0,1.7,0],'Lhand':[0,1,0],'Rhand':[0,1,0]}} for a in cast}) for i in range(n)],skeletons={a:{} for a in cast})
    S=dict(format='shots-1',shots=cuts,parents=dict(plan=p['plan_sha256'],motion=W.sha(W.canon(M))))
    return p,M,S
class Tests(unittest.TestCase):
    def test_two_source_stories(self):
        for text in ('In a park, Ada and Ben wait. They exchange a relieved look.','In a hall, Cora and Dean wait. Cora smiles. Dean looks at Cora.'):
            p,M,S=fixture(text);X=XS.build(M,S,motion_sha=H,source_plan=p);Y=XS.build(M,S,motion_sha=H)
            self.assertGreater(sum(len(d) for d in X['drawings'].values()),sum(len(d) for d in Y['drawings'].values()))
            self.assertTrue(all(x['verdict']=='PASS' for x in XS.check(X,M,S,H,source_plan=p)))
            for r in X['source_semantics']['boundaries']:
                self.assertIn(r['i'],[d['i'] for d in X['drawings'][r['actor']] if d['shot']==r['shot']])
            for rate in (24,48,60):
                for f in X['rates'][str(rate)]['frames']:
                    for a,d in f['show'].items():
                        self.assertEqual(d,XS.shown(X,a,f['i']//10*10,f['shot']))
    def test_stale_held_drawing_detected(self):
        p,M,S=fixture('In a park, Ada and Ben wait. They exchange a relieved look.')
        X=XS.build(M,S,motion_sha=H,source_plan=p);Y=XS.build(M,S,motion_sha=H)
        Y['source_semantics']=copy.deepcopy(X['source_semantics'])
        self.assertTrue(any(x['rule']=='XS-08' and x['verdict']=='FAIL' and 'held stale' in x['observed'] for x in XS.check(Y,M,S,H,source_plan=p)))
        self.assertTrue(any(x['rule']=='XS-08' and x['verdict']=='NEEDS REVIEW' for x in XS.check(X,M,S,H)))
        self.assertTrue(all(x['verdict']=='PASS' for x in XS.check(XS.build(M,S,motion_sha=H),M,S,H)))
    def test_wrong_source_and_dialogue(self):
        p,M,S=fixture('In a park, Ada and Ben wait. They exchange a relieved look.')
        q,_,_=fixture('In a hall, Cora and Dean wait. Cora smiles. Dean looks at Cora.')
        with self.assertRaisesRegex(XS.Bad,'foreign source'):XS.build(M,S,motion_sha=H,source_plan=q)
        with self.assertRaisesRegex(XS.Bad,'diegetic'):XS.build(M,dict(S,source_speech={'mode':'diegetic_dialogue'}),motion_sha=H,source_plan=p)
if __name__=='__main__':unittest.main()
