"""Static data-only profile controls; no renderer/media/source reads."""
import sys,tempfile,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'finish'),str(R)]
from studio import production_contract as P,optical_profile as O,department_graph as DG
from film import ordinary_prop_master as PM,ordinary_prop_playback as PB
import policy as PL,gateset as GS

class T(unittest.TestCase):
    def test_two_distinct_native_profiles(self):
        for source,character,audio,sound,cast in [('typed-text','native-generated','spoken','procedural',['clerk','guest']),('chapter-package','native-reuse','wordless','local-sfx',['porter'])]:
            q=P.requirements(source,audio,cast,[24,48,60],sound,character,'ordinary-prop')
            self.assertTrue(all(not q[k].optional for k in ('environment-props','ordinary-prop-render-candidate','ordinary-prop-amodal-complete','native-prop-contact-force-proof','ordinary-prop-actor-sequence-semantics','ordinary-prop-rendered')))
            self.assertTrue(all(k not in q for k in ('layer-ledger','render-candidate','observed-render','film@24','mux-intent@48')))
            for r in (24,48,60):
                for k in PM.MODES:
                    v=q[f'{k}@{r}'];self.assertFalse(v.optional);self.assertEqual(v.rate,r)
                    self.assertIn(f'ordinary-prop-visual-video@{r}',v.direct)
                    self.assertIn('ordinary-prop-rendered',v.direct)
                for k in PB.MODES:
                    v=q[f'{k}@{r}'];self.assertFalse(v.optional);self.assertEqual(v.rate,r)
                self.assertIn(f'{PM.DECODED}@{r}',q[f'{PB.JOB}@{r}'].direct)
                self.assertIn(f'{PB.REVIEW}@{r}',q[f'{PB.OWNER_JOB}@{r}'].direct)
                for v in (q[f'{PB.JOB}@{r}'],q['ordinary-prop-actor-frame-semantics'],q['ordinary-prop-actor-sequence-semantics']):
                    self.assertEqual('narration' in v.direct,audio=='spoken');self.assertNotIn('narration-audio',v.direct);self.assertNotIn('narration-text',v.direct)
            self.assertEqual('typed-story-scene-assembly' in q,source=='typed-text')
            old=P.requirements(source,audio,cast,[24,48,60],sound,character,'bloodshot')
            optical=P.requirements(source,audio,cast,[24,48,60],sound,character,'optical')
            self.assertNotIn('ordinary-prop-rendered',old);self.assertNotIn('ordinary-prop-rendered',optical)
            self.assertIn('layer-ledger',old);self.assertIn('layer-ledger',optical)
    def test_subsets_and_mixed_kind(self):
        for args in [('typed-text','wordless',['a'],[24],'procedural','native-generated','ordinary-prop'),('typed-text','wordless',['a'],[24,48,60],'procedural','supplied','ordinary-prop')]:
            with self.assertRaises(ValueError):P.requirements(*args)
        for profile,kind in [('bloodshot',PM.DECODED),('optical',PM.INTENT),('ordinary-prop','film'),('ordinary-prop','rendered'),('ordinary-prop','bloodshotlayers')]:
            self.assertTrue(O.profile_issues({'render_mode':profile,'stages':[{'id':'wrong','makes':[{'kind':kind}]}]}))
        for kind in ('bloodshot-runtime-observation','bloodshot-executable','bloodshot-raster','native-render-observer-capability'):
            self.assertFalse(O.profile_issues({'render_mode':'ordinary-prop','stages':[{'id':'common','makes':[{'kind':kind}]}]}))
    def test_actual_partial_native_graph_refuses_missing_chain_and_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp);src=str(home/'story.txt');h=P.sha(b'inert control')
            st=dict(id='source',department='intake',files=[src],kind='data',assets={src:{'sha256':h}})
            p=dict(name='partial-prop',render_mode='ordinary-prop',fps=[24,48,60],stages=[st])
            s=dict(format=P.FORMAT,project=p['name'],source_mode='typed-text',source_sha256=h,audio_mode='wordless',cast=['guard'],rates=[24,48,60],bindings={'source':['source']},auxiliary=[],character_mode='native-generated',render_mode='ordinary-prop')
            def report():
                raw=P.canon(p);s['project_sha256']=P.sha(raw);ss=P.canon(s)
                return P.examine(raw,ss,P.sha(ss),policy=PL.POLICY,routes=GS.ROUTES,root=R,home=home)
            q=report();self.assertFalse(q['production_ready']);faults=q['structural_faults']
            self.assertTrue(any(x['code']=='MISSING_ROLE' and x['role']==PM.DECODED+'@48' for x in faults))
            self.assertTrue(any(x['code']=='MISSING_REQUIRED_PROP_EVIDENCE' and x['role']=='ordinary-prop-amodal-complete' for x in faults))
            self.assertFalse(any(x['role']=='film@24' for x in faults))
            p['stages'].append(dict(id='legacy',department='final',run=['{py}','film/mux_coordinator.py','master'],needs=['source'],makes=[dict(id='legacy-film',kind='film',path='legacy.mov',fps=24)]))
            self.assertTrue(any(x['code']=='MIXED_RENDER_PROFILE' for x in report()['structural_faults']))
    def test_exact_actual_department_master_declarations(self):
        for mode in (*PM.MODES,*PB.MODES):
            obj=PM if mode in PM.MODES else PB
            for rate in (24,48,60):
                worker,dept,outputs=DG.declaration(mode,'s',{'output_id':'o','fps':rate})
                self.assertEqual((worker,dept,outputs),(obj.WORKER,'final',[obj.declaration(mode,'o',rate)]))
        with self.assertRaises(ValueError):DG.declaration(PM.INTENT,'s',{'output_id':'o','fps':30})
    def test_diagnostic_story_declaration(self):
        from plan import story_scene_record as SR
        self.assertEqual(DG.declaration(SR.MODE,'s',{'output_id':'o'}),(SR.WORKER,'planning',[SR.declaration('o')]))

if __name__=='__main__':unittest.main()
