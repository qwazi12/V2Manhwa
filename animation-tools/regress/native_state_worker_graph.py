"""Existing native state data workers, exact ordinary declarations and role scopes."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import department_graph as DG,run as RUN,role_output as RO,production_contract as PC,policy as PL
from world import air_model_qualification as AQ,approved_native_state_join as J
from motion import worker as W

def graph(n):
    stages=[];requests=[]
    for k in range(n):
        j=str(k)
        rows={'motion':'motion','camera':'camera','rig':'skeleton','art':'articulation','plan':'plan-2','stage':'stage','actor-plan':'actor-state-plan','air-roster':'air-roster','air-spec':'air-spec','air-cal':AQ.KIND}
        for i,kind in rows.items():
            name=i+'-'+j;stages.append(dict(id=name,department='world',needs=[],run=['{py}','fixture.py'],makes=[dict(id=name,kind=kind,path=name+'.json')]))
        def q(mode,inputs,guards=()):
            i=mode+'-'+j;requests.append(dict(id=i,mode=mode,needs=[x+'-'+j for x in (*inputs,*guards)],inputs=[x+'-'+j for x in inputs],params={'output_id':i,'scoped':True}))
        q('actor-visibility',['motion','camera','rig'],['art'])
        q('actor-state-tracks',['plan','stage','motion','actor-plan','actor-visibility'])
        q('air-tracks',['motion','stage','air-roster','air-spec','air-cal'])
    return dict(name='native state graph fixture',fps=[24,48,60],stages=stages),requests

class Tests(unittest.TestCase):
    def test_exact_scoped_native_track_graph(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            for n in (1,2):
                p,q=graph(n);r=DG.extend(p,q,h)['project'];out=r['stages'][-3*n:]
                self.assertEqual(len({x['makes'][0]['path'] for x in out}),3*n)
                self.assertTrue(all(not x.get('diagnostic') for x in out))
                self.assertTrue(all(x['makes'][0]['path']==RO.scoped(x['makes'][0]['id'],DG.NATIVE_TRACK_MODES[x['makes'][0]['kind']][2]) for x in out))
                self.assertTrue(all(x['run'][-2:]==['--output-id',x['makes'][0]['id']] for x in out))
                self.assertEqual(RUN.articulation_guard_worker(out[0]),'visibility')
                self.assertEqual(out[0]['guard_inputs'],['art-0'])
                self.assertEqual(set(out[1]['inputs']),{'plan-0','stage-0','motion-0','actor-plan-0','actor-visibility-0'})
                self.assertEqual(set(out[2]['inputs']),{'motion-0','stage-0','air-roster-0','air-spec-0','air-cal-0'})
                self.assertEqual({x['makes'][0]['kind'] for x in out[:3]},{J.ROLES[k] for k in ('actor-tracks','visibility','air-tracks')})
                for j in range(3):
                    bad=copy.deepcopy(q);bad[j]['inputs'].pop()
                    with self.assertRaises(ValueError):DG.extend(p,bad,h)
                self.assertFalse(DG.extend(p,q,h)['release_authorized'])
    def test_scoped_worker_output_uses_exact_atomic_paths(self):
        # Actual CLI entrypoint publication from precomputed inert numerical
        # output (no native solve or production proof fabricated here).
        from world import visibility_worker as VIS,track_worker as T
        from unittest.mock import patch
        from contextlib import redirect_stdout
        import io
        with tempfile.TemporaryDirectory() as d:
            home=Path(d).resolve()
            for module,mode,args in ((VIS,'actor-visibility',[]),(T,'actor-state-tracks',['--mode','actors']),(T,'air-tracks',['--mode','air'])):
                for j in ('first','second'):
                    out=home/(mode+'-'+j);out.mkdir();name=mode+'.json';raw=b'{"inert":true}\n'
                    argv=['worker','--inputs','inert','--output',str(out),'--output-id',mode+'-'+j]+args
                    with patch.object(sys,'argv',argv),patch.object(W,'snapshot',return_value=(None,'x',{})),patch.object(W,'fresh'),patch.object(module,'build',return_value={name:raw}):
                        self.assertEqual(module.main(),0)
                    self.assertEqual((out/RO.scoped(mode+'-'+j,name)).read_bytes(),raw)
                    self.assertEqual(len(list(out.rglob('*.json'))),1)
if __name__=='__main__':unittest.main(verbosity=2)
