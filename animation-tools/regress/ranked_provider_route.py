"""Exact closed diagnostic rank-provider route only; no renderer or media."""
import sys,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from studio import run as R,department_graph as D,studio_app as A,policy as P,gateset as G,registry as REG,lineage as LIN
from render import ranked_candidate as RC,candidate_coordinator as CC
def declaration():
    return dict(id='rank-provider',department='render',diagnostic=True,needs=['q','rank','exe'],inputs=['req','ledger','exe'],guard_inputs=[],
        run=['{py}',R.CANDIDATE_WORKER,'rank-provider'],makes=[dict(id='provider',kind=RC.PROVIDER,path=RC.PROVIDER_PATH)])
class Test(unittest.TestCase):
    def test_exact_metadata_mode(self):
        s=declaration();self.assertEqual(R.coordinator_mode(s),'rank-provider');self.assertFalse(R.media_stage(s))
        self.assertEqual(R.coordinator_execution('rank-provider'),'in-process-depth-rank')
        self.assertIn('rank-provider',R.CODE_GUARD_MODES);self.assertNotIn('rank-provider',R.MEDIA_MODES)
        self.assertTrue(A.verify_data_graph({'stages':[s]}))
    def test_no_rank_candidate_execution(self):
        s=declaration();s['run'][2]='rank-candidate';s['makes'][0].update(kind=RC.CANDIDATE,path=RC.CANDIDATE_PATH)
        with self.assertRaises(ValueError):R.coordinator_mode(s)
        with self.assertRaises(A.Held):A.verify_data_graph({'stages':[s]})
        # Any other diagnostic command cannot smuggle a media-bearing candidate
        # receipt type through the data-only app.
        s['run']=['{py}','motion/worker.py'];self.assertTrue(R.media_stage(s))
        with self.assertRaises(A.Held):A.verify_data_graph({'stages':[s]})
        self.assertNotIn('rank-candidate',R.MEDIA_MODES)
    def test_bad_mode_and_draft_contract(self):
        for f in (lambda x:x.update(diagnostic=False),lambda x:x.update(inputs=['req','ledger']),lambda x:x['makes'][0].update(path='out.json'),lambda x:x['makes'][0].update(draft=False)):
            s=declaration();f(s)
            with self.assertRaises((ValueError,TypeError)):R.coordinator_mode(s)
    def test_closed_dispatch(self):
        s=declaration()
        with patch.object(CC,'staged_ranked_provider',return_value={'must_register_draft':True}) as meta,patch.object(CC,'staged_ranked_candidate',side_effect=AssertionError('never execute')),patch.object(CC.RW,'render',side_effect=AssertionError('never render')):
            v=R.coordinator_call('rank-provider',None,{},s['inputs'],[],None,declared=s['makes'][0],approved_media=False)
            self.assertTrue(v['must_register_draft']);meta.assert_called_once()
            self.assertFalse(meta.call_args.kwargs['code_only'])
            with self.assertRaises((ValueError,KeyError)):R.coordinator_call('rank-candidate',None,{},s['inputs'],[],None,declared=s['makes'][0],approved_media=True)
    def test_department_exact_role_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Structurally declared source outputs only; never invoke these
            # placeholder producer stages or claim source approval.
            p=dict(name='rank route fixture',fps=[24,48,60],stages=[
                dict(id=id,department='planning',diagnostic=True,run=['{py}','motion/worker.py'],
                     makes=[dict(id=art,kind=kind,path=id+'.json')])
                for id,art,kind in [('q','req','renderrequest'),('rank','ledger','depth-ranked-layer-ledger'),('exe','exe','bloodshot-executable')]])
            req=dict(id='rank-provider',mode='rank-provider',needs=['q','rank','exe'],inputs=['req','ledger','exe'],params={'output_id':'provider'})
            stage=D.extend(p,[req],Path(tmp))['project']['stages'][-1]
            self.assertTrue(stage['diagnostic']);self.assertEqual(R.coordinator_mode(stage),'rank-provider')
            for bad in (dict(req,inputs=['req','exe','ledger']),dict(req,mode='rank-candidate')):
                with self.assertRaises(ValueError):D.extend(p,[bad],Path(tmp))
    def test_registered_routes_and_holds(self):
        for kind,gate,fn in [(RC.PROVIDER,'rank-provider',RC.provider_gate),(RC.CANDIDATE,'rank-candidate-pixels',RC.candidate_gate)]:
            self.assertIn(kind,P.POLICY['internal']);self.assertEqual(P.POLICY['gates'][kind][gate],RC.RULES)
            self.assertEqual(P.POLICY['gates'][kind]['ranked-runtime'],'not-built')
            self.assertEqual(G.ROUTES[kind][gate][0],fn)
        self.assertEqual(P.POLICY['gates'][RC.CANDIDATE]['production-visual'],'not-built')
        self.assertIn('ranked_candidate',REG.SUITES)
        for row in RC.REGISTRY:self.assertFalse(REG.checker_problem(row))
    def test_provider_receipt_must_be_draft(self):
        s=declaration();o=s['makes'][0];files={o['path']:{'sha256':'1'*64,'bytes':10}};w=dict(format=RC.RULES,mode='rank-provider',must_register_draft=True,production_eligible=False,
            authority='RANKED_PROVIDER_PLAN_ONLY_NO_EXECUTION',holds=['ranked runtime unavailable'],guards=[],selected=[dict(id=id,kind=kind,version=1,fp='a'*64,sha256='b'*64) for id,kind in [('req','renderrequest'),('ledger','depth-ranked-layer-ledger'),('exe','bloodshot-executable')]],
            output=dict(o,sha256='1'*64))
        self.assertTrue(LIN.depth_rank_matches(s,w,files,w['selected'],[]))
        for patch_ in ({'must_register_draft':False},{'production_eligible':True},{'holds':[]},{'authority':'PRODUCTION'},{'selected':[]},{'output':dict(o,sha256='2'*64)}):
            self.assertFalse(LIN.depth_rank_matches(s,dict(w,**patch_),files,w['selected'],[]))
if __name__=='__main__':unittest.main()
