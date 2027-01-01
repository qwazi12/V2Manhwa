"""Independent numeric preview code/role controls. No actual renderer,
provider, image file or media generated. Dummy byte backend descriptor never
executed; exact registry approvals explicitly mocked only for numeric shape.
"""
import copy,sys,tempfile,json
from pathlib import Path
from unittest.mock import patch
import unittest,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'finish'),str(R/'regress')]
from motion import preview_technical as T,preview_alignment as A,blender_preview_worker as BP
from finish import native_guides as G,native_guide_worker as GW,production_cel_worker as CW,production_cels as PC
from studio import production_contract as P,role_output as RO
import policy as PL,gateset as GS,run as RUN,bodies as B,department_graph as DG,studio_app as APP
import importlib.util
spec=importlib.util.spec_from_file_location('_fixture_guide_controls',R/'regress/native_guide_production.py');F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
class Controls(unittest.TestCase):
    def fixture(self):
        control=F.Controls();f,m,c,rec,a,out,project=control.fixture(0);self.addCleanup(control.doCleanups)
        out=dict(out,kind=G.NUMERICAL_KIND);project['stages'][0]['run']=['{py}',GW.COMMAND,GW.NUMERICAL_MODE];project['stages'][0]['makes']=[out];a['kind']=G.NUMERICAL_KIND
        with patch.object(PC,'approved'),patch.object(B,'guarded_articulation',return_value=True):d=GW.derive(c,m,rec,a)
        f.m.register('guide',G.NUMERICAL_KIND, self.put(f,'qualified-guide.json',d).name,parents=f.parents,guard_parents=['art'])
        exe=f.base/'blender-dummy';exe.write_bytes(b'dummy no process');exe.chmod(0o700)
        b=dict(format=T.BACKEND_RULE,executable=dict(path=str(exe),sha256=BP.sha(exe)),engines=['WORKBENCH'],worker_sha256=BP.sha(Path(BP.__file__)),alignment_sha256=BP.sha(Path(A.__file__)))
        f.put('backend',T.BACKEND,b);f.put('request','data',dict(format=BP.REQUEST,rate=24,pose='physical',engine='WORKBENCH'))
        selected=['guide','backend','request'];out=dict(id='technical',kind=T.KIND,path=RO.scoped('technical',T.PATH),fps=24)
        project['stages'].append(dict(id='technical',department='layout',run=['{py}',T.COMMAND,T.MODE],inputs=selected,makes=[out]));project['fps']=[24]
        live,c,rec=CW.selected_tree(f.m,R,project,selected,[])
        a=dict(id='technical',kind=T.KIND,parents=[dict(id=i) for i in selected],guard_parents=[],draft=False)
        return f,live,c,rec,a,out,project,d
    def put(self,f,name,d):
        p=f.base/name;p.write_bytes(BP.canon(d));return p
    def test_backend_bytes(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t).resolve()/'backend';p.write_bytes(b'dummy fixture only');p.chmod(0o700)
            d=dict(format=T.BACKEND_RULE,executable=dict(path=str(p),sha256=BP.sha(p)),engines=['WORKBENCH'],worker_sha256=BP.sha(Path(BP.__file__)),alignment_sha256=BP.sha(Path(A.__file__)))
            self.assertEqual(T.backend_scope(d),d);p.write_bytes(b'wrong')
            with self.assertRaises(ValueError):T.backend_scope(d)
    def test_exact_plan_with_simulated_approved_inputs(self):
        f,m,c,rec,a,out,project,g=self.fixture()
        with patch.object(PC,'approved'),patch.object(B,'guarded_articulation',return_value=True):
            d=T.derive(c,m,rec,a);self.assertEqual(d['scene']['guide']['kind'],G.NUMERICAL_KIND);self.assertFalse(d['production_release']);self.assertTrue(d['alignment_scope']);self.assertEqual(d['scene']['pose'],'physical')
            f.put('technical',T.KIND,d,['guide','backend','request']);rows=T.gate(GS.Ctx(R,project,f.m.file('technical'),m=f.m,id='technical'));self.assertEqual(rows[0]['verdict'],'PASS')
        self.assertEqual(T.gate(GS.Ctx(R,project,f.m.file('technical'),m=f.m,id='technical'))[0]['verdict'],'FAIL')
    def test_wrong_or_stale_plan_scope(self):
        f,m,c,rec,a,out,project,g=self.fixture()
        with self.assertRaises(ValueError):T.derive(c,m,rec,a)
        with patch.object(PC,'approved'),patch.object(B,'guarded_articulation',return_value=True):
            with self.assertRaises(ValueError):T.derive(c,m,rec,dict(a,parents=a['parents'][:2]))
        f.m.file('backend').write_text('{}')
        with self.assertRaises(ValueError):CW.selected_tree(f.m,R,project,['guide','backend','request'],[])
    def test_independent_array_alignment(self):
        f,m,c,rec,a,out,project,g=self.fixture();camera=g['frames'][0]['camera'];T0=np.array(camera['matrix_world']);W0,H0=camera['resolution']
        def box(name,z):
            v=[[-.3,-.3,-z],[.3,-.3,-z],[.3,.3,-z],[-.3,.3,-z]];v=[(T0@np.r_[x,1.])[:3].tolist() for x in v];return dict(id=name,primitive='finite_polygon',vertices_blender_m=v,face=[0,1,2,3])
        frame=dict(camera=camera,primitives=[box('near',2.),box('far',3.)]);L,Z,known,roster=A.expected_frame(frame,[W0,H0]);self.assertGreater(np.count_nonzero((L==roster['near'])&known),1)
        joint_world=(T0@np.array([0.,0.,-2.,1.]))[:3];j={'a::head':dict(world_m=[float(joint_world[0]),float(joint_world[2]),float(-joint_world[1])],pixel=[W0/2,H0/2],depth_m=2.,state='inside')}
        kw=dict(roster=roster,depth_convention='camera-forward-metres');self.assertEqual(A.compare(frame,[W0,H0],j,L,Z,j,**kw)['verdict'],'PASS')
        loc=tuple(np.argwhere((L==roster['near'])&known)[0]);bad=L.copy();bad[loc]=roster['far'];self.assertEqual(A.compare(frame,[W0,H0],j,bad,Z,j,**kw)['verdict'],'FAIL')
        dz=Z.copy();dz[loc]+=.15;self.assertEqual(A.compare(frame,[W0,H0],j,L,dz,j,**kw)['verdict'],'FAIL')
        j2=copy.deepcopy(j);j2['a::head']['pixel'][0]+=10;self.assertEqual(A.compare(frame,[W0,H0],j,L,Z,j2,**kw)['verdict'],'FAIL')
        self.assertFalse(A.compare(frame,[W0,H0],j,L,Z,j,**kw)['production_eligible'])
    def test_native_drawing_guard_rejects_missing_or_foreign_preview(self):
        f,m,c,rec,a,out,project,g=self.fixture()
        f.put('c2','c2-unsigned-package',{});f.put('pack','asset-pack',{},['c2'])
        selected=['motion','camera','xsheet','plan','pack']
        def scope(guards):
            live,c,rec=CW.selected_tree(f.m,R,project,selected,guards)
            a=dict(parents=[dict(id=i) for i in selected],guard_parents=[dict(id=i) for i in guards]);return live,c,rec,a
        for guards in ([],['guide']):
            live,c,rec,a=scope(guards)
            with self.assertRaises(ValueError):T.require_drawing_guard(c,live,rec,a)
        # This metadata-only boundary test does NOT sign or accept preview
        # records. Real PC.approved is required before this helper in runtime.
        pin=PC.pin(f.m.d['artifacts']['guide'])
        f.put('one',T.ACCEPT,dict(format='native-preview-acceptance-1',guide=pin,rate=24,pose='physical',authority='PRIVATE_MEASURED_PREVIEW_ALIGNMENT_ONLY'),['guide'])
        live,c,rec,a=scope(['one'])
        with self.assertRaises(ValueError):T.require_drawing_guard(c,live,rec,a)
        wrong=dict(pin,id='foreign');f.put('wrong',T.ACCEPT,dict(format='native-preview-acceptance-1',guide=wrong,rate=24,pose='drawing',authority='PRIVATE_MEASURED_PREVIEW_ALIGNMENT_ONLY'),['guide'])
        live,c,rec,a=scope(['one','wrong'])
        with self.assertRaises(ValueError):T.require_drawing_guard(c,live,rec,a)
    def test_alignment_no_media_scope_stops_before_registered_byte_lookup(self):
        from types import SimpleNamespace
        out=dict(id='alignment',kind=T.ALIGN,path=T.PATHS[T.ALIGN],fps=24)
        c=SimpleNamespace(id='alignment',project={'stages':[dict(run=['{py}',T.COMMAND,T.ALIGN],makes=[out])]},m=None)
        with patch.object(T.NG.CEL,'parent_scope',side_effect=AssertionError('must not read any bytes')) as lookup,patch.object(T,'rows',side_effect=lambda *a,**k:(a[2],a[3])):
            result=T.alignment_gate(c)
            self.assertEqual(result[0],'NEEDS REVIEW')
            self.assertIn('signed preview read permission',result[1])
            lookup.assert_not_called()
        self.assertIn(T.ALIGN,RUN.PRIVATE_GATE_READ_MODES)
    def test_acceptance_requires_actual_alignment(self):
        f,m,c,rec,a,out,project,g=self.fixture();q=P.requirements('typed-text','wordless',['hero'],[24,48,60],character_mode='native-generated')
        self.assertEqual(q['guides'].kinds,((G.NUMERICAL_KIND,1),));self.assertEqual(len(q['cel-jobs'].guard_direct),6)
        self.assertTrue(all(x.startswith('preview-acceptance@') for x in q['cel-jobs'].guard_direct));self.assertIn('motion/preview_execution.py',q['preview-render-execution@24:physical'].workers)
        self.assertEqual(PL.POLICY['gates'][G.KIND]['renderer'],__import__('motion.preview_proof',fromlist=['RULES']).RULES)
        self.assertEqual(PL.POLICY['gates'][T.RENDER]['actual-renderer-execution'],__import__('motion.preview_execution',fromlist=['RULES']).RULES);self.assertNotIn('renderer',PL.POLICY['gates'][G.NUMERICAL_KIND])
        self.assertTrue(RUN.media_stage(dict(makes=[dict(kind=T.LABEL,path='labels.npy')])));st=project['stages'][-1];self.assertEqual(RUN.coordinator_mode(st),T.MODE);self.assertTrue(APP.verify_data_graph(dict(stages=[st])))
        with self.assertRaises(ValueError):T.acceptance(c,m,rec,dict(parents=[]))
        self.assertIn(T.ALIGN,RUN.MEDIA_MODES);self.assertNotIn(T.MODE,RUN.MEDIA_MODES)
if __name__=='__main__':unittest.main(verbosity=2)
