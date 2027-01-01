"""Cold-import actual all supported role graphs, data-only; zero stage execution."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
# Deliberately import the contract before gates or runner. This used to reveal
# a native optical→source-art→runner→gates→partially initialized dispatch cycle.
import production_contract as C
class Tests(unittest.TestCase):
    def test_every_supported_profile_no_missing_or_cyclic_role(self):
        for mode,src in [('supplied','typed-text'),('supplied','chapter-package'),('native-generated','typed-text'),('native-generated','chapter-package'),('native-reuse','chapter-package')]:
            for render in ('bloodshot','optical'):
                for audio in ('wordless','spoken'):
                    r=C.requirements(src,audio,['guard','clerk'],[24,48,60],sound_mode='local-sfx',character_mode=mode,render_mode=render)
                    done=set();stack=[]
                    def visit(k):
                        if k in done:return
                        self.assertIn(k,r);self.assertNotIn(k,stack,stack+[k]);stack.append(k);v=r[k]
                        for d in (*v.direct,*v.guard_direct,*v.ancestors,*v.any_direct,*v.any_ancestors):visit(d)
                        stack.pop();done.add(k)
                    for k in r:visit(k)
                    self.assertEqual(done,set(r))
                    if mode!='supplied':
                        self.assertIn('reader-work-orders',r)
                        for role in ('reader-commitment-documents','reader-reveal-documents','reader-commitment-set','reader-reveal-set','reader-reveal-register','reader-reveal-comparison'):
                            self.assertFalse(r[role].optional)
                        self.assertNotIn('reader-register',r)
                        self.assertEqual(dict(r['reader-commitment-documents'].kinds),{'data':2})
                        self.assertEqual(dict(r['reading-comparison'].exact_parent_kinds),{'data':5,'story-source':1,'reader-work-orders':1,'reader-reveal-set':1,'reader-reveal-register':1,'reader-reveal-comparison':1})
                        self.assertIn('reader-reveal-register',r['design-work-orders'].direct);self.assertIn('native-obligation-intent',r['render-request'].guard_direct);self.assertFalse(r['native-obligation-intent'].optional);self.assertIn('source-performance-requirements',r['render-request'].guard_direct);self.assertFalse(r['source-performance-requirements'].optional)
                        self.assertIn('approved-continuity-compile',r['world-directives'].guard_direct)
                        self.assertIn('wind-transition-evidence',r['wind-field'].direct)
                        self.assertIn('prop-render-work',r)
    def test_native_light_authoring_reuses_exact_ancestor_not_late_raw_source(self):
        for source in ('typed-text','chapter-package'):
            for profile in ('bloodshot','optical','ordinary-prop'):
                r=C.requirements(source,'wordless',['actor'],[24,48,60],character_mode='native-generated',render_mode=profile);v=r['optical-light-design-intent']
                self.assertEqual(v.mode,'production');self.assertEqual(dict(v.kinds),{'environment-light-authoring-request':1});self.assertEqual(v.direct,('background-layout','world-directive-evidence'))
                anc=C.closure(r,{i:set(q.direct+q.ancestors+q.any_direct+q.any_ancestors+q.guard_direct) for i,q in r.items()});self.assertIn('world-directive-evidence',anc['background-layout']);self.assertNotIn('optical-light-design-intent',anc['background-layout'])
                self.assertEqual(r['optical-light-design'].direct,('background-layout','optical-light-design-intent','world-directive-evidence'))
                from studio import optical_profile as OPT
                if profile=='optical':
                    for role in ('optical-source-frame','optical-source-proof'):
                        self.assertIn('world-directive-evidence',r[role].direct)
                        self.assertNotIn('world-source-evidence',r[role].direct+r[role].any_direct)
                self.assertTrue(OPT.exact_roles('optical-light-design-intent',['background-layout','world-source-evidence'],native=True));self.assertTrue(OPT.exact_roles('optical-light-design',['background-layout','environment-light-authoring-request','world-source-evidence'],native=True));self.assertFalse(OPT.exact_roles('optical-light-design',['background-layout','environment-light-intent','world-source-evidence'],native=True))
                self.assertEqual(dict(r['optical-physical-light-intent'].kinds),{'optical-physical-light-request':1});self.assertEqual(r['optical-physical-light-intent'].mode,'production')
                kinds=[*OPT.L.BASE,OPT.CA.REF];self.assertTrue(OPT.exact_roles('optical-physical-light-intent',kinds,native=True));self.assertTrue(OPT.exact_roles('optical-physical-light-proof',[*kinds,'optical-physical-light-request'],native=True));self.assertFalse(OPT.exact_roles('optical-physical-light-proof',[*kinds,OPT.L.INTENT],native=True))
        old=C.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='supplied',render_mode='optical')['optical-light-design-intent'];self.assertEqual(old.mode,'supplied');self.assertEqual(dict(old.kinds),{'environment-light-intent':1})
    def test_reuse_requires_real_chapter_profile(self):
        with self.assertRaises(ValueError):C.requirements('typed-text','spoken',['guard'],[24,48,60],character_mode='native-reuse')
if __name__=='__main__':unittest.main(verbosity=2)
