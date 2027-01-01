"""Closed source-only turn qualification routing. No real media or keys."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
import run as RUN,policy,gateset
from motion import grounded_turn_force_authority as G
from gates import bodies
class Tests(unittest.TestCase):
    def test_exact_worker_policy_and_guarded_scope(self):
        for mode,key,rules in ((G.DIAG_WORK,G.DG,G.DIAG_RULES),(G.WORK,G.WG,G.WORK_RULES),(G.REVIEW,G.QG,G.REVIEW_RULES),(G.KIND,G.SG,G.RULES)):
            st=dict(run=['{py}',G.WORKER,mode],inputs=['dummy-source'],makes=[G.declaration(mode,'turn-work')],diagnostic=mode==G.DIAG_WORK)
            self.assertEqual(RUN.coordinator_mode(st),mode);self.assertIn(mode,RUN.CODE_GUARD_MODES);self.assertNotIn(mode,RUN.MEDIA_MODES)
            self.assertEqual(policy.POLICY['gates'][mode][key],rules)
            self.assertEqual(gateset.ROUTES[mode][key][1],G.required_code(mode))
            for bad in (dict(st,diagnostic=not st['diagnostic']),dict(st,cwd='elsewhere'),dict(st,inputs=['x','x']),dict(st,makes=[dict(st['makes'][0],path='foreign.json')])):
                with self.assertRaises(ValueError):RUN.coordinator_mode(bad)
        st=dict(run=['{py}',G.WORKER,G.WORK],inputs=['rig'],guard_inputs=['articulation'],makes=[G.declaration(G.WORK,'turn-work')])
        self.assertEqual(RUN.articulation_guard_worker(st),G.WORK);self.assertEqual(bodies.GUARDED_RIG_OUTPUTS[G.WORK],{G.WORK})
        self.assertEqual(policy.POLICY['human'][G.RG],'reviewer');self.assertEqual(policy.POLICY['human'][G.OG],'owner')
        for mode in (G.DIAG_WORK,G.REVIEW,G.KIND):
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,run=['{py}',G.WORKER,mode],makes=[G.declaration(mode,'turn-work')],diagnostic=mode==G.DIAG_WORK))
    def test_low_level_release_guard_keeps_turn_force_held_without_evidence(self):
        """Guard-only metadata, no film, promotion, or real owner key."""
        import tempfile
        from manifest import Manifest,guard,Blocked
        from regress.keys import make
        with tempfile.TemporaryDirectory() as d:
            h=Path(d).resolve();trust,sign=make(h/'disposable',{'fixture-owner':'owner'})
            for k,label in enumerate(('clerk','courier')):
                home=h/label;home.mkdir();m=Manifest(home/'manifest.json',project=label,trust=trust)
                def put(i,kind,data,parents=()):
                    f=home/(i+'.json');f.write_bytes(G.W.canon(data));m.register(i,kind,f.name,parents=parents)
                put('source','data',{'source':label})
                put('stage','stage',{'requests':[{'id':'action','params':{'grounded_target_turn':{'actor':label}}}]},['source'])
                put('motion','motion',{'actor':label},['stage'])
                m.source('DISPOSABLE test-only metadata',True,sign['fixture-owner'])
                pol=dict(raw=['data','stage','motion'],gates={},human={})
                self.assertFalse(m.problems(['motion'],pol));self.assertTrue(m.source_ok())
                with self.assertRaises(Blocked) as exc:guard(m,['motion'],pol,'release')
                self.assertTrue(any(x['code']=='GROUNDED TURN FORCE SOURCE HOLD' and x['artifact']=='motion' for x in exc.exception.problems))
                put('stage','stage',{'requests':[{'id':'action','params':{}}]},['source'])
                put('motion','motion',{'actor':label},['stage'])
                self.assertFalse(guard(m,['motion'],pol,'release'))
if __name__=='__main__':unittest.main()
