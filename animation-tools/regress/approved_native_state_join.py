"""Actual two native geometry/source numeric controls; no media or authority."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from world import approved_native_state_join as J,actor_state as ACT,visibility_worker as VIS
from plan import story
import f6_continuity_directives as N
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):N.Tests.setUpClass()
    @classmethod
    def tearDownClass(cls):N.Tests.tearDownClass()
    def fixture(self,k):
        p,s,m,c,l,B,u0=N.Tests.controls[k];u=copy.deepcopy(u0);n=m['samples_n'];who=next(iter(l['actors']))
        u['air']=dict(source='independent synthetic rigid material fixture',scope=[dict(id='fixture-effect',kind='rigid',mode='rigid',anchor=None,source='synthetic material fixture',source_sha256='1'*64,fixture=True)],gravity_mps2=[0,-9.81,0],field=dict(source='synthetic calm sample field',samples=[dict(i=i,velocity_mps=[0,0,0]) for i in range(n)]),entities=[dict(id='fixture-effect',kind='rigid',mode='rigid',position_m=[10,0,0],material_source='synthetic material fixture')],coverage=[dict(id=x['id'],effects=['fixture-effect'] if x['id']==who else [],source='synthetic authored effect inventory',fixture=True,none_reason='rigid fixture asset has no moving hair, cloth or particles') for x in s['people']+s['things']+s['objects']])
        w=N.Tests().go(B,u)[0]['world'];want={q['sha256'] for q in m['skeletons'].values()}
        rigs={J.W.sha(x.read_bytes()):x.read_bytes() for x in Path(N.Tests.tmp.name).glob('*.json')};rigs={k:b for k,b in rigs.items() if k in want}
        vis=VIS.derive(m,c,rigs);tracks=ACT.compile_state(m,w['actor_state_plan'],vis)
        read=story.OfflineReader().read(p['source'])
        return [p['source'],read,p,s,m,c,l,w['actor_state_plan'],tracks,vis,w['air_roster'],w['air_spec'],w['tracks']['air'],rigs]
    def test_two_actual_native_state_scopes(self):
        for k in range(2):
            v=self.fixture(k);z=J.numeric(*v)
            self.assertEqual(set(z['actors']),set(v[6]['actors']))
            self.assertFalse(z['physical_verified']);self.assertFalse(z['visual_verified']);self.assertTrue(z['numeric_holds'])
            self.assertEqual(len(z['source_obligation_findings']),len(J.SSE.compile_obligations(v[0],v[2],v[1])['obligations']))
    def test_two_long_quiet_actual_native_controls(self):
        import tempfile
        from plan import planner,continuity_obligations as CO
        from motion import layout as L,stage as ST
        from f5_generality import contract
        from f6_motion import numeric_skeleton,S
        from world import continuity_directives as CD,plan_world as PW,continuity_record as CR
        with tempfile.TemporaryDirectory() as t:
            paths={k:numeric_skeleton(Path(t),k) for k in ('tall','small')}
            for text,who,size in [('In a station, a guard waits.','guard','tall'),('In a yard, a clerk waits.','clerk','small')]:
                p=planner.make(story.text_source(text),delivery_rates=(24,48,60));case=dict(actors={who:(size,0,0,0)},props={});pb,ct,ss=contract(p,case,paths);s=ST.from_plan(p,L.generate(pb,ct,ss)['layout']);m,c,why=S.solve_bundle(s,paths,width=160,height=120);self.assertIsNotNone(m,why)
                l=CO.derive(p);B=[PW.canon(x) for x in (p,s,m,l)]
                u=dict(format=CD.FORMAT,plan_sha256=J.W.sha(B[0]),stage_sha256=J.W.sha(B[1]),ledger_sha256=J.W.sha(B[3]),actors={who:[dict(i=[0,m['samples_n']-1],condition='healthy',breathing=True,source='test authored intent only',fallback_attention={'kind':'point','point_m':[0,1.45,4]},idle_intent='waits in place',still_reason='source wait')]},props={},air=None)
                n=m['samples_n'];u['air']=dict(source='independent synthetic rigid material fixture',scope=[dict(id='fixture-effect',kind='rigid',mode='rigid',anchor=None,source='synthetic material fixture',source_sha256='1'*64,fixture=True)],gravity_mps2=[0,-9.81,0],field=dict(source='synthetic calm sample field',samples=[dict(i=i,velocity_mps=[0,0,0]) for i in range(n)]),entities=[dict(id='fixture-effect',kind='rigid',mode='rigid',position_m=[10,0,0],material_source='synthetic material fixture')],coverage=[dict(id=x['id'],effects=['fixture-effect'] if x['id']==who else [],source='synthetic authored effect inventory',fixture=True,none_reason='rigid fixture asset has no moving hair, cloth or particles') for x in s['people']+s['things']+s['objects']])
                w=CD.compile(*B,PW.canon(u),dict(zip(('plan','stage','motion','ledger','author'),[J.W.sha(x) for x in [*B,PW.canon(u)]])),diagnostic=True)['world']
                wanted={q['sha256'] for q in m['skeletons'].values()};rigs={J.W.sha(x.read_bytes()):x.read_bytes() for x in Path(t).glob('*.json')};rigs={k:b for k,b in rigs.items() if k in wanted};vis=VIS.derive(m,c,rigs);tracks=ACT.compile_state(m,w['actor_state_plan'],vis)
                z=J.numeric(p['source'],story.OfflineReader().read(p['source']),p,s,m,c,l,w['actor_state_plan'],tracks,vis,w['air_roster'],w['air_spec'],w['tracks']['air'],rigs)
                self.assertEqual(z['numeric_holds'],[]);self.assertFalse(z['visual_verified'])
    def test_wrong_camera_presence_and_source(self):
        v=self.fixture(0);q=copy.deepcopy(v);a=next(iter(q[9]['actors']));q[9]['actors'][a][0]['i']=17
        with self.assertRaisesRegex(ValueError,'geometry differs'):J.numeric(*q)
        q=copy.deepcopy(v);q[8]['tracks'][0]['samples'][0]['present']=not q[8]['tracks'][0]['samples'][0]['present']
        with self.assertRaises(ValueError):J.numeric(*q)
        q=copy.deepcopy(v);q[0]['sha256']='0'*64
        with self.assertRaises(ValueError):J.numeric(*q)
if __name__=='__main__':unittest.main(verbosity=2)
