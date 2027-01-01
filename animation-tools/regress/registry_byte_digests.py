"""Byte-bound static dependency audit/receipt checks. No worker/media."""
import ast,hashlib,os,sys,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
import registry as REG
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.r=Path(self.t.name).resolve();(self.r/'pkg').mkdir()
        (self.r/'pkg/a.py').write_text('import b\n');(self.r/'pkg/b.py').write_text('x=1\n');(self.r/'pkg/c.py').write_text('x=2\n')
    def test_actual_same_size_and_mtime_import_change(self):
        a=self.r/'pkg/a.py';old=a.stat();before=REG.digest('pkg/a.py',self.r)
        a.write_text('import c\n');os.utime(a,ns=(old.st_atime_ns,old.st_mtime_ns))
        after=REG.digest('pkg/a.py',self.r);self.assertNotEqual(before,after)
        self.assertIn((self.r/'pkg/c.py').resolve(),REG.rests_on(a,self.r));self.assertNotIn((self.r/'pkg/b.py').resolve(),REG.rests_on(a,self.r))
        a.write_text('import b\n');os.utime(a,ns=(old.st_atime_ns,old.st_mtime_ns));self.assertEqual(before,REG.digest('pkg/a.py',self.r))
    def test_exact_closure_hash_and_newly_resolved_dependency(self):
        before=REG.Digests(self.r);a=before['pkg/a.py'];sha=lambda p:hashlib.sha256((self.r/p).read_bytes()).hexdigest()
        expected=hashlib.sha256(('pkg/a.py '+sha('pkg/a.py')+'\npkg/b.py '+sha('pkg/b.py')).encode()).hexdigest()
        self.assertEqual(a,expected);self.assertEqual(len(before.nodes),2)
        before['pkg/b.py'];self.assertEqual(len(before.nodes),2)
        (self.r/'b.py').write_text('y=8\n');after=REG.Digests(self.r);self.assertNotEqual(a,after['pkg/a.py'])
    def test_receipt_rechecks_actual_bytes(self):
        rec=REG.receipt('pkg/a.py',[],['pkg/b.py','pkg/c.py'],root=self.r)
        b=self.r/'pkg/b.py';st=b.stat();b.write_text('x=9\n');os.utime(b,ns=(st.st_atime_ns,st.st_mtime_ns))
        now=REG.receipt('pkg/a.py',[],['pkg/b.py','pkg/c.py'],root=self.r)
        self.assertNotEqual(rec['suite_digest'],now['suite_digest']);self.assertNotEqual(rec['checkers']['pkg/b.py'],now['checkers']['pkg/b.py']);self.assertEqual(rec['checkers']['pkg/c.py'],now['checkers']['pkg/c.py'])
    def test_actual_utf8_function_segment_and_metadata_changed(self):
        f=self.r/'pkg/a.py';src='def test_α():\n    return "R-ONE"\n';f.write_text(src)
        self.assertEqual(REG.functions(f)['test_α'],ast.get_source_segment(src,ast.parse(src).body[0]))
        with patch.object(REG,'R',self.r):
            row=dict(checker='pkg/a.py:test_α',token='R-ONE');self.assertEqual(REG.checker_problem(row),'')
            self.assertEqual(REG.test_exists('a:test_α',{'a':'pkg/a.py'}),'')
            st=f.stat();f.write_text(src.replace('test_α','test_β').replace('R-ONE','R-TWO'));os.utime(f,ns=(st.st_atime_ns,st.st_mtime_ns))
            self.assertIn('no function',REG.checker_problem(row));self.assertIn('no such test',REG.test_exists('a:test_α',{'a':'pkg/a.py'}))
    def test_reach_batch_cache_does_not_reuse_wrong_route_files(self):
        f=lambda:None
        with patch.object(REG,'where',return_value=('fixture.py','route')),patch.object(REG,'references',return_value=(set(),{'one.py','two.py'})) as r:
            cache={};wc={};x=REG.reach([f],['a/one.py'],cache,wc);y=REG.reach([f],['b/two.py'],cache,wc)
            self.assertEqual(x,{('fixture.py','route'),('a/one.py','*')})
            self.assertEqual(y,{('fixture.py','route'),('b/two.py','*')})
            self.assertEqual(r.call_count,1)
    def test_static_test_index_matches_original_unicode_prefix_and_missing(self):
        a=self.r/'pkg/a.py'
        a.write_text('def test_α():pass\n"some words: label"\n"some other words-extra"\n"prefix—value"\n"prefix_name"\n"prefix-extra"\n')
        suites={'f':'pkg/a.py','f2':'pkg/missing.py','other':'pkg/b.py'}
        with patch.object(REG,'R',self.r):
            idx=REG.StaticTestIndex(self.r,suites)
            for ref in ('f:test_α','f:test_','f:some_words','f:some other words','f:prefix','f:prefix_name','f:wrong','f:', 'f2:wrong','not:named','f:some words#note'):
                self.assertEqual(idx.one(ref),REG.test_exists(ref,suites))
            with patch.object(REG,'SUITES',suites):
                # Existing own_test default test_exists captures canonical suites,
                # so use independently explicit original per-suite matcher.
                for name in ('test_α','some_words','prefix','wrong'):
                    found=any(not REG.test_exists(k+':'+name,suites) for k in suites if k.startswith('f'))
                    self.assertEqual(idx.own(name)=='',found)
            idx.verify()
    def test_static_test_index_rejects_reverted_source_and_appearing_suite(self):
        a=self.r/'pkg/a.py';a.write_text('def test_control():pass\n')
        idx=REG.StaticTestIndex(self.r,{'f':'pkg/a.py','f2':'pkg/new.py'})
        self.assertEqual(idx.one('f:test_control'),'');self.assertNotEqual(idx.one('f2:test_control'),'')
        st=a.stat();a.write_text('def test_changed():pass\n');a.write_text('def test_control():pass\n')
        os.utime(a,ns=(st.st_atime_ns,st.st_mtime_ns))
        with self.assertRaises(ValueError):idx.verify()
        fresh=REG.StaticTestIndex(self.r,{'f':'pkg/a.py','f2':'pkg/new.py'})
        fresh.one('f:test_control');fresh.one('f2:test_control');(self.r/'pkg/new.py').write_text('def test_control():pass\n')
        with self.assertRaises(ValueError):fresh.verify()
        latest=REG.StaticTestIndex(self.r,{'f':'pkg/a.py','f2':'pkg/new.py'})
        self.assertEqual(latest.one('f2:test_control'),'');latest.verify()
    def test_route_script_index_retains_exact_declared_duplicate_basenames(self):
        a=lambda:None
        b=lambda:None
        def refs(fn):
            return ({b},{'x.py','ignored.py'}) if fn is a else ({a},{'x.py','y.py'})
        def where(fn):
            return ('fixture.py','a' if fn is a else 'b')
        with patch.object(REG,'where',side_effect=where),patch.object(REG,'references',side_effect=refs):
            shared={};positions={}
            first=REG.reach([a],['alpha/x.py','beta/x.py','alpha/y.py','unreferenced.py'],shared,positions)
            self.assertEqual(first,{('fixture.py','a'),('fixture.py','b'),('alpha/x.py','*'),('beta/x.py','*'),('alpha/y.py','*')})
            second=REG.reach([a],['gamma/ignored.py'],shared,positions)
            self.assertEqual(second,{('fixture.py','a'),('fixture.py','b'),('gamma/ignored.py','*')})
if __name__=='__main__':unittest.main(verbosity=2)
