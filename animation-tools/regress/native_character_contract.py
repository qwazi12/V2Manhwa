"""Native generated/reused paired role contract and metadata-only path controls.

These are structural declarations and in-memory dummy bytes, not executed art,
observer, provider or owner authorization. Actual character gates still hold.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'finish'),str(R)]
import policy as PL,gateset as GS,run as RUN,department_graph as DG
from studio import production_contract as P,native_character_contract as NC,role_output as RO
from assets import c2_metadata as CM,native_character_reuse as NCR,design_dispatch as DD,design_job_worker as DW
from finish import production_cel_worker as CW

class Controls(unittest.TestCase):
    def test_exact_paired_native_generated_roles_and_45_slots(self):
        q=P.requirements('typed-text','wordless',['hero','friend'],[24,48,60],character_mode='native-generated')
        self.assertEqual(q['reader-work-orders'].direct,('source','source-normalized','reader-roster'));self.assertIn('reader-work-orders',q['reading-comparison'].direct);self.assertIn('reader-work-orders',q['plan'].direct);self.assertEqual(dict(q['reading-comparison'].exact_parent_kinds)['reader-work-orders'],1)
        self.assertEqual(len(NC.pose_slots()),45)
        self.assertEqual(len([i for i in q if i.startswith('pose-evidence@')]),90)
        self.assertEqual(q['character-sheet@hero'].mode,'production')
        self.assertIn('reader-review',q['design-work-orders'].direct)
        self.assertIn('original-design-intent',q['design-work-orders'].direct)
        for actor,other in (('hero','friend'),('friend','hero')):
            a=q['articulation@'+actor];self.assertEqual(dict(a.exact_parent_kinds)['articulation-pose-evidence'],45)
            self.assertEqual(len([x for x in a.direct if x.startswith('pose-evidence@'+actor+':')]),45)
            for rid,v in q.items():
                if NC.actor_of(rid)==actor:
                    self.assertFalse(any(NC.actor_of(x)==other for x in (*v.direct,*v.any_direct,*v.guard_direct,*v.ancestors,*v.any_ancestors)),rid)
            for i in range(45):
                suf=f'@{actor}:{i:02d}';ev=q['pose-evidence'+suf]
                self.assertIn('pose-visible-mask'+suf,ev.direct);self.assertIn('pose-amodal-mask'+suf,ev.direct)
                self.assertIn('pose-renderer-mask'+suf,ev.guard_direct);self.assertNotIn('pose-renderer-mask'+suf,ev.direct)
                am=q['pose-amodal-proof'+suf];self.assertEqual(dict(am.exact_parent_kinds)['articulation-pose-layer'],1)
        self.assertIn('skeleton@hero',q['motion'].direct);self.assertIn('articulation@hero',q['motion'].direct);self.assertIn('character-sheet@hero',q['motion'].direct)
        for name in ('layout','camera','actor-visibility','picture','guides','sound-plan','sound-worker'):
            for actor in ('hero','friend'):
                self.assertIn('skeleton@'+actor,q[name].direct)
                self.assertIn('articulation@'+actor,q[name].guard_direct)
                self.assertNotIn('articulation@'+actor,q[name].direct)
        self.assertEqual(q['motion'].guard_direct,('prop-force-calibration-inputs','swept-body-source-documents','swept-world-source-documents','swept-bearing-source-documents'));self.assertTrue(q['prop-force-calibration-inputs'].optional)
        for actor in ('hero','friend'):
            suf=f'@{actor}:00';packet='pose-amodal-packet'+suf
            self.assertEqual(q[packet].mode,'source')
            self.assertIn(packet,q['pose-amodal-source'+suf].any_direct)
            self.assertIn(packet,q['pose-amodal-mask'+suf].any_direct)
            self.assertNotIn('pose-renderer-mask'+suf,q['pose-amodal-source'+suf].any_direct)
            self.assertEqual(dict(q['pose-amodal-mask'+suf].exact_parent_kinds)['articulation-pose-layer'],1)
        old=P.requirements('typed-text','wordless',['hero','friend'],[24])
        self.assertEqual(old['character-sheet@hero'].mode,'supplied');self.assertNotIn('pose-evidence@hero:00',old)
    def test_native_reuse_current_pose_no_provider_or_legacy_sheet(self):
        q=P.requirements('chapter-package','wordless',['hero','friend'],[24],character_mode='native-reuse')
        self.assertEqual(sum(x.startswith('pose-evidence@') for x in q),2*NC.POSES)
        self.assertFalse(any(x.startswith('design-provider-') or x.startswith('component-provider-') for x in q))
        self.assertEqual(q['character-sheet@hero'].mode,'production')
        self.assertNotIn('asset-pack@hero',q['design-work-orders'].direct)
        self.assertIn('historical-character-archive@hero',q['historical-readoption-jobs@hero'].direct)
        for a in ('hero','friend'):
            p=q['character-reuse-proof@'+a]
            self.assertIn('character-source-context',p.direct);self.assertIn('articulation@'+a,p.direct);self.assertIn('character-reuse-proof@'+a,q['motion'].ancestors)
        self.assertEqual(P.expected_coordinator('character-reuse-proof@hero',character_mode='native-reuse',source_mode='chapter-package'),NCR.MODE)
        with self.assertRaises(ValueError):P.requirements('typed-text','wordless',['hero'],[24],character_mode='native-reuse')
    def fixture(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);home=Path(tmp.name).resolve()
        source=P.sha(b'dummy source');stages=[dict(id='source',department='intake',files=[str(home/'source.txt')],kind='data',assets={str(home/'source.txt'):{'sha256':source}})]
        bindings={'source':['source']};src=P.source_outputs(stages[0],home,PL.POLICY,R)[0]['id']
        # Only paired exact C2 direct declarations are built here. Upstream
        # provider/reviewer/pose/film roles intentionally absent, not hidden
        # or faked; examine must report their missing scope.
        modes=[('c2-package','c2-unsigned-package','assets/c2_package.py','c2-unsigned-package.json'),
               ('design-recipe','character-sheet-recipe','assets/design_adoption.py','character-sheet-recipe.json'),
               ('c2-design-set','c2-design-set','assets/c2_metadata.py','design-set.json'),
               ('c2-model-sheet','c2-model-sheet','assets/c2_metadata.py','model-sheet.json'),
               ('c2-sheet-unsigned','c2-sheet-unsigned','assets/c2_metadata.py','character-sheet-unsigned.json'),
               ('c2-sheet-signature','c2-sheet-signature','assets/c2_metadata.py','character-sheet-signature.json')]
        for actor in ('hero','friend'):
            deps=[]
            for alias,mode,worker,name in modes:
                sid=actor+'-'+alias;role=alias+'@'+actor;bindings[role]=[sid]
                k='c2-unsigned-package' if alias=='c2-package' else 'character-sheet-recipe' if alias=='design-recipe' else mode
                out=dict(id=sid+'-out',kind=k,path=RO.scoped(sid+'-out',name))
                stages.append(dict(id=sid,department='character-design',needs=['source'],inputs=[src],run=['{py}',worker,mode],makes=[out]));deps.append(sid)
            sid=actor+'-sheet';bindings['character-sheet@'+actor]=[sid];o=CM.declaration(CM.FINAL_MODE,sid+'-out');o['path']=RO.scoped(o['id'],o['path'])
            stages.append(dict(id=sid,department='character-design',needs=deps,inputs=[x+'-out' for x in deps],run=['{py}','assets/c2_metadata.py',CM.FINAL_MODE],makes=[o]))
        stages=[z for z in stages if not z['id'].endswith('-sheet')]+[z for z in stages if z['id'].endswith('-sheet')]
        project=dict(name='paired-native-fixture',fps=[24],stages=stages)
        scope=dict(format=P.FORMAT,project=project['name'],project_sha256=P.sha(P.canon(project)),source_mode='typed-text',source_sha256=source,audio_mode='wordless',cast=['hero','friend'],rates=[24],bindings=bindings,auxiliary=[],character_mode='native-generated')
        return home,project,scope
    def report(self,home,project,scope):
        raw=P.canon(project);scope['project_sha256']=P.sha(raw);s=P.canon(scope)
        return P.examine(raw,s,P.sha(s),policy=PL.POLICY,routes=GS.ROUTES,root=R,home=home)
    def test_actual_structural_pair_and_missing_foreign_guard_only_legacy(self):
        home,p,s=self.fixture();r=self.report(home,p,s)
        self.assertFalse(r['production_ready']);self.assertFalse(r['shape_complete']) # intentionally omitted actual upstream/downstream role proof
        self.assertFalse([x for x in r['structural_faults'] if x['role'] in ('character-sheet@hero','character-sheet@friend')],r['structural_faults'][:8])
        def mutate(fn):
            P0,S0=copy.deepcopy(p),copy.deepcopy(s);st=next(z for z in P0['stages'] if z['id']=='hero-sheet');fn(st,S0);return self.report(home,P0,S0)['structural_faults']
        # actor-paired typed roles are exact, not any matching kind.
        def foreign(st,s):
            st['needs'][st['needs'].index('hero-c2-design-set')]='friend-c2-design-set';st['inputs'][st['inputs'].index('hero-c2-design-set-out')]='friend-c2-design-set-out'
        self.assertTrue(any(x['role']=='character-sheet@hero' and x['code']=='MISSING_DIRECT_INPUT' for x in mutate(foreign)))
        def guard(st,s):
            st['inputs'].remove('hero-c2-design-set-out');st['guard_inputs']=['hero-c2-design-set-out']
        self.assertTrue(any(x['role']=='character-sheet@hero' and x['code']=='REQUIRED_ARTIFACT_SELECTION' for x in mutate(guard)))
        def legacy(st,s):
            for k in ('needs','inputs','run','makes'):st.pop(k)
            st.update(files=[str(home/'legacy-sheet.json')],kind='character-sheet')
        self.assertTrue(any(x['role']=='character-sheet@hero' and x['code']=='NO_EXECUTABLE_STAGE' for x in mutate(legacy)))
        self.assertTrue(any(x['role']=='character-sheet@hero' and x['code']=='MISSING_ROLE' for x in mutate(lambda st,s:s['bindings'].pop('character-sheet@hero'))))
    def test_repeated_exact_scoped_design_job_publish_metadata_only(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            for mode,kind,worker,func,base in (('design-jobs','design-job-set',RUN.DESIGN_JOB_WORKER,DW.run_jobs,'design-jobs.json'),('design-art-jobs','design-art-job-set',RUN.DESIGN_ART_WORKER,DD.stage_jobs,'design-art-jobs.json')):
                for actor in ('hero','friend'):
                    name=mode+'-'+actor;out=DG.declaration(mode,'stage',{'output_id':name,'scoped':True})[2][0];self.assertEqual(out['path'],RO.scoped(name,base))
                    self.assertEqual(RUN.coordinator_mode(dict(id='stage',inputs=['a'],run=['{py}',worker,mode],makes=[out])),mode)
                    p=root/name;doc={'jobs':[],'fixture_metadata_only':True}
                    with patch.object(CW,'attempt_folder',return_value=p),patch.object(CW,'selected_tree',return_value=(object(),object(),{})),patch.object(CW,'snapshot_same'),patch.object(DW,'prepare',return_value=(object(),object(),{},doc)),patch.object(DD,'derive_selected',return_value=doc):
                        receipt=func(object(),root,{},[],output=p,declared=out,code_only=False)
                    self.assertEqual(receipt['output']['path'],out['path']);self.assertTrue((p/out['path']).is_file());self.assertFalse(receipt['provider_authorized']);self.assertFalse(receipt['production_release'])
                    bad=dict(out,path='arbitrary/design-art-jobs.json')
                    with self.assertRaises(ValueError):func(object(),root,{},[],output=p,declared=bad,code_only=False)
if __name__=='__main__':unittest.main(verbosity=2)
