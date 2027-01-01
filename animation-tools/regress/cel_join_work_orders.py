"""Pure declaration graph controls, no media or provider."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from studio import cel_join_work_orders as J,department_graph as DG
from finish import production_cels as P,production_cel_delivery as D,cel_independent_observer as O
import runpy;fixture=runpy.run_path(str(R/'regress'/'cel_return_work_orders.py'))['fixture']
from studio import cel_return_work_orders as A
class Tests(unittest.TestCase):
    def graph(self,h):
        o,x,t,b,sw,pins,prod=fixture();p=dict(name='original-test',fps=[24,48,60],render_mode='bloodshot',stages=[])
        bind={}
        # Exact inert declaration metadata only; no attempt to run a fixture
        # or grant a live role to any of these synthetic producers.
        p['stages'].append(dict(id=prod['job_set'],department='drawing',needs=[],inputs=[],run=['{py}','finish/production_cel_worker.py','jobs'],makes=[dict(id=pins['job_set']['id'],kind=P.JOB_KIND,path='production-cel-jobs.json')]))
        bind['cel-jobs']=[prod['job_set']]
        for k in A.ROLE:
            if k=='job_set':continue
            p['stages'].append(dict(id=prod[k],department='drawing',needs=[],inputs=[],run=['{py}','fixture-metadata.py'],makes=[dict(id=pins[k]['id'],kind=pins[k]['kind'],path=k+'.json')]))
            bind[A.ROLE[k]]=[prod[k]]
        cap=dict(id='observer',kind=O.CAP,version=1,fp='1'*64,sha256='2'*64)
        cp='independent-observer';p['stages'].append(dict(id=cp,department='drawing',needs=[],inputs=[],run=['{py}','fixture-metadata.py'],makes=[dict(id=cap['id'],kind=O.CAP,path='observer.json')]))
        bind['cel-observer-capability']=[cp]
        q=A.propose(o,x,t,b,sw,pins,prod,observer=(cap,cp))
        p=DG.extend(p,q['requests'],h)['project'];bind.update(q['bindings'])
        return p,dict(bindings=bind),o,pins['job_set']['id']
    def test_complete_and_idempotent(self):
        with tempfile.TemporaryDirectory() as t:
            p,s,o,j=self.graph(Path(t));r=J.build(p,s,o,j,Path(t))
            self.assertEqual(r['status'],'DECLARATIONS_COMPLETE_NOT_MEDIA_APPROVED')
            self.assertEqual([q['mode'] for q in r['requests']],[O.SEQ,'returns']);self.assertFalse(r['media_authorized'])
            ext=DG.extend(p,r['requests'],Path(t))['project'];s['bindings'].update(r['bindings'])
            r2=J.build(ext,s,o,j,Path(t));self.assertFalse(r2['requests']);self.assertEqual(len(r2['existing_stages']),2)
    def test_foreign_observer_and_alias_producer_refused(self):
        with tempfile.TemporaryDirectory() as t:
            p,s,o,j=self.graph(Path(t));q=copy.deepcopy(s);q['bindings']['cel-observer-capability']=[]
            with self.assertRaisesRegex(ValueError,'scoped independent observer'):J.build(p,q,o,j,Path(t))
            q=copy.deepcopy(s);q['bindings']['art-authorization']=q['bindings']['cel-observer-capability']
            with self.assertRaisesRegex(ValueError,'aliases another'):J.build(p,q,o,j,Path(t))
            q=copy.deepcopy(s);alt=dict(id='observer-alternate',department='drawing',needs=[],inputs=[],run=['{py}','fixture-metadata.py'],makes=[dict(id='observer-alternate-artifact',kind=O.CAP,path='alternate-observer.json')]);p2=copy.deepcopy(p);p2['stages'].insert(1,alt);q['bindings']['cel-observer-capability']=['observer-alternate']
            with self.assertRaisesRegex(ValueError,'foreign or non-scoped'):J.build(p2,q,o,j,Path(t))
    def test_missing_observer_and_wrong_role_block(self):
        with tempfile.TemporaryDirectory() as t:
            p,s,o,j=self.graph(Path(t));q=copy.deepcopy(s);q['bindings']['cel-observed']=[]
            z=J.build(p,q,o,j,Path(t));self.assertEqual(z['status'],'HOLD_INCOMPLETE_DECLARATIONS');self.assertEqual(len(z['missing_observations']),1)
            q=copy.deepcopy(s);q['bindings']['cel-transparent']=q['bindings']['cel-painted']
            with self.assertRaisesRegex(ValueError,'wrong exact cel mode'):J.build(p,q,o,j,Path(t))
            q=copy.deepcopy(s);q['bindings']['cel-painted']+=q['bindings']['cel-painted']
            with self.assertRaises(ValueError):J.build(p,q,o,j,Path(t))
if __name__=='__main__':unittest.main()
