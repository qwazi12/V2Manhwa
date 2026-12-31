"""Pure metadata semantic scope tests, no film/video or provider invocation."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R/'film'),str(R)]
import semantic_on_record as G
from f6_motion import fixture
from manifest import Manifest
import gateset as GS
def case(k,rate=24):
    p,_,s=fixture(k); M=dict(format='motion-3',hz=s['hz'],samples_n=s['samples_n'],skeletons={x['id']:{} for x in s['people']},things={x['id']:{} for x in s['things']},samples=[])
    shots=dict(format='shots-1',shots=[dict(id=x['id'],i=x['i']) for x in s['shots']])
    step=240//rate; frames=[]
    for q in shots['shots']:
        frames.extend(dict(n=i//step,i=i,shot=q['id']) for i in range(*q['i'],step))
    req=dict(format='render-1',rates={str(rate):dict(fps=[rate,1],frames_n=len(frames),frames=frames)})
    return p,shots,req,M,rate
class Tests(unittest.TestCase):
    def test_scope_two_unrelated_stories(self):
        for k in (0,1):
            for r in (24,48,60):
                E=G.scope(*case(k,r));self.assertTrue(E);self.assertEqual(len(set(x['id'] for x in E)),len(E));self.assertTrue(all(x['rate']==r for x in E));self.assertTrue(any(x['kind']=='actor-continuity' for x in E))
    def test_missing_actor(self):
        p,s,r,m,f=case(0);m['skeletons']={}
        with self.assertRaises(ValueError):G.scope(p,s,r,m,f)
    def test_missing_prop(self):
        p,s,r,m,f=case(1);m['things']={}
        with self.assertRaises(ValueError):G.scope(p,s,r,m,f)
    def test_wrong_rate_or_duplicate_observation(self):
        p,s,r,m,f=case(0);r['rates']['24']['frames'][0]['n']=True
        with self.assertRaises(ValueError):G.scope(p,s,r,m,f)
        E=G.scope(*case(0));e=E[0];row=dict(id=e['id'],scope_sha256=G.sha(e),verdict='PASS',observed='mock observed only',defects=[])
        with self.assertRaises(ValueError):G.observation_scope(E,[row,row])
        row['scope_sha256']='f'*64
        with self.assertRaises(ValueError):G.observation_scope(E,[row])
    def test_partial_observation_never_complete(self):
        E=G.scope(*case(0));e=E[0];row=dict(id=e['id'],scope_sha256=G.sha(e),verdict='PASS',observed='mock observed only',defects=[])
        missing,seen=G.observation_scope(E,[row]);self.assertEqual(len(missing),len(E)-1)
        row['defects']=['identity wrong']
        with self.assertRaises(ValueError):G.observation_scope(E,[row])
    def test_missing_technical_witness(self):
        p,s,r,m,f=case(0)
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder);man=Manifest(d/'manifest.json',project='data-only semantic fixture')
            for i,k,o in (('plan','plan-2',p),('shots','shot-plan',s),('render','renderrequest',r),('motion','motion',m)):
                q=d/(i+'.json');q.write_text(json.dumps(o));man.register(i,k,q.name,draft=True)
            q=d/'candidate.txt';q.write_text('synthetic metadata ONLY; no video file')
            man.register('candidate','film',q.name,parents=['plan','shots','render','motion'],draft=True)
            ctx=GS.Ctx(d,{'stages':[{'makes':[{'id':'candidate','fps':24}]}]},q,m=man,id='candidate')
            for f in (G.sequence,G.shot):
                F=f(ctx);self.assertTrue(F);self.assertTrue(all(x['verdict']=='NEEDS REVIEW' and x['evidence']['kind']=='declared' for x in F),F)
if __name__=='__main__':unittest.main(verbosity=2)
