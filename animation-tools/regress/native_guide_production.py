"""Approved-input numerical guide boundary; no actual source art or renderer.

Positive numerical replay explicitly mocks independent source/pose witnesses;
real unsigned/unapproved registered fixtures are refused. No production gate
or visual evidence is fabricated by these tests outside disposable fixtures.
"""
import sys,unittest,json,copy,os
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'finish')]
from finish import native_guides as G,native_guide_worker as W,production_cel_worker as CW,production_cels as PC
import run as RUN,gateset as GS,policy as PL,bodies as B,department_graph as DG,studio_app as APP
from motion import preview_proof as PRV
from studio import production_contract as P
# Resolve existing regression fixture by exact file rather than bare module.
import importlib.util
spec=importlib.util.spec_from_file_location('_native_guide_numeric_fixture',R/'regress/native_guides.py');F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)

class Controls(unittest.TestCase):
    def fixture(self,which=0):
        f=F.Tests();f.setUp();self.addCleanup(f.tearDown);orig=F.fixture
        def shape(n):
            S,M,sk,w,prop=orig(n);sk.pop('fixture');return S,M,sk,w,prop
        with patch.object(F,'fixture',side_effect=shape):f.setup_story(which)
        m=f.m;rig=m.d['artifacts']['sk'];f.put('art','articulation',dict(format='articulation-2',skeleton=PC.pin(rig)),['sk'])
        selected=f.parents;guards=['art'];out=dict(id='guide',kind=W.KIND,path=W.PATH)
        st=dict(id='guide',department='layout',run=['{py}',W.COMMAND,W.MODE],needs=[],inputs=selected,guard_inputs=guards,makes=[out]);project={'name':m.project,'stages':[st]}
        live,c,rec=CW.selected_tree(m,R,project,selected,guards)
        a=dict(id='guide',parents=[dict(id=i) for i in selected],guard_parents=[dict(id=i) for i in guards],draft=False)
        return f,live,c,rec,a,out,project
    def test_two_actual_numeric_replays_with_simulated_input_approval(self):
        docs=[]
        for n in (0,1):
            f,m,c,rec,a,out,project=self.fixture(n)
            # This explicitly tests rederivation and registration plumbing,
            # never asserts actual enrolled visual/source permission.
            with patch.object(PC,'approved'),patch.object(B,'guarded_articulation',return_value=True):
                d=W.derive(c,m,rec,a);docs.append(d);self.assertFalse(d['production_eligible']);self.assertEqual(d['authority'],W.AUTH)
                self.assertTrue(d['numerical_guide_approved_inputs']);self.assertEqual([p['id'] for p in d['registered_scope']['guards']],['art'])
                path=f.base/W.PATH;path.write_bytes(G.CEL.canonical(d));f.m.register('guide',W.KIND,path.name,parents=f.parents,guard_parents=['art'])
                gctx=GS.Ctx(R,project,path,m=f.m,id='guide');rows=G.gate(gctx)
                self.assertEqual({r['rule']:r['verdict'] for r in rows},{'NGD-01':'PASS','NGD-02':'PASS'})
                # PVP remains unwaivable without actual independently verified renderer.
                PVP=PRV.guide_renderer_gate(gctx);self.assertTrue(any(r['rule']=='PVP-05' and r['verdict']=='NEEDS REVIEW' for r in PVP),PVP)
            rows=G.gate(gctx);self.assertEqual(rows[0]['verdict'],'FAIL') # forged record without real approvals
        self.assertNotEqual(docs[0]['frames'][0]['objects'],docs[1]['frames'][0]['objects'])
    def test_unapproved_missing_foreign_draft_and_stale_guards(self):
        f,m,c,rec,a,out,project=self.fixture()
        with self.assertRaises((ValueError,RuntimeError)):W.derive(c,m,rec,a)
        with patch.object(PC,'approved'):
            with self.assertRaises(ValueError):W.derive(c,m,rec,dict(a,guard_parents=[]))
            with self.assertRaises(ValueError):W.derive(c,m,rec,dict(a,draft=True))
            with self.assertRaises(ValueError):W.derive(c,m,rec,a) # exact current independently witnessed ART absent
        with patch.object(PC,'approved'),patch.object(B,'guarded_articulation',return_value=True):
            with self.assertRaises(ValueError):W.derive(c,m,rec,dict(a,parents=a['parents']+[dict(id='art')],guard_parents=[]))
        f.m.file('art').write_text('{}')
        with self.assertRaises(ValueError):CW.selected_tree(f.m,R,project,f.parents,['art'])
    def test_actual_metadata_stage_publication_with_simulated_review_only(self):
        f,m,c,rec,a,out,project=self.fixture()
        path=f.base/'.staging'/('test-'+str(os.getpid()))/'guide-1';path.mkdir(parents=True)
        # Actual staging and exact immutable metadata publication; signatures
        # and independent ART witness mocked explicitly for this test only.
        with patch.object(PC,'approved'),patch.object(B,'guarded_articulation',return_value=True),patch.object(type(m),'source_ok',return_value=True):
            receipt=W.stage(m,R,project,f.parents,['art'],path,out,code_only=False)
            self.assertTrue((path/W.PATH).is_file());self.assertFalse(receipt['production_release']);self.assertFalse(receipt['provider_authorized'])
            self.assertEqual(json.loads((path/W.PATH).read_bytes()),W.derive(c,m,rec,a))
        with self.assertRaises(ValueError):W.stage(m,R,project,f.parents,['art'],path,out,code_only=False)
    def test_closed_route_no_media_or_cli_promotion(self):
        _,_,_,_,_,out,project=self.fixture();st=project['stages'][0]
        self.assertEqual(RUN.coordinator_mode(st),W.MODE);self.assertEqual(RUN.articulation_guard_worker(st),'guides');self.assertTrue(APP.verify_data_graph(project));self.assertNotIn(W.MODE,RUN.MEDIA_MODES)
        self.assertEqual(DG.declaration(W.MODE,'guide',{'output_id':'guide'})[2],[out]);self.assertEqual(P.expected_coordinator('guides',character_mode='native-generated'),W.NUMERICAL_MODE)
        for change in ({'diagnostic':True},{'guard_inputs':[]},{'makes':[dict(out,path='outside.json')]}):
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,**change))
        self.assertEqual(RUN.coordinator_mode(dict(st,run=['{py}','finish/native_guides.py','--inputs','{inputs}','--output','{stage}','--diagnostic'])),None)
        with self.assertRaises(ValueError):G.snapshot_worker('missing','missing',diagnostic=False)
if __name__=='__main__':unittest.main(verbosity=2)
