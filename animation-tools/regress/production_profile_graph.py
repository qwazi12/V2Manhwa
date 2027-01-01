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
    def test_reuse_requires_real_chapter_profile(self):
        with self.assertRaises(ValueError):C.requirements('typed-text','spoken',['guard'],[24,48,60],character_mode='native-reuse')
if __name__=='__main__':unittest.main(verbosity=2)
