"""Data/code only: package-submodule dependency pinning; no media."""
import hashlib,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'studio'))
import run,observer
from studio.code_closure import imports
class Tests(unittest.TestCase):
    def test_actual_qualified_worker_in_both_exact_closures(self):
        p=R/'motion/layout.py';want=R/'motion/worker.py'
        self.assertIn(want.resolve(),run.closure(p,{}))
        self.assertIn(want.resolve(),observer.files_of(p))
        import repair
        self.assertEqual(Path(repair.__file__).resolve(),(R/'studio/repair.py').resolve())
    def test_submodule_edit_invalidates_and_escaped_symlink_is_not_followed(self):
        with tempfile.TemporaryDirectory(prefix='qualified-closure-') as d:
            h=Path(d).resolve();a=h/'project';a.mkdir();p=a/'main.py';p.write_text('from pkg import sub\nimport pkg.other\n');q=a/'pkg';q.mkdir();u=q/'sub.py';u.write_text('X=1\n');v=q/'other.py';v.write_text('Y=2\n');init=q/'__init__.py';init.write_text('P=0\n');foreign=h/'foreign.py';foreign.write_text('SECRET=3\n');(q/'escape.py').symlink_to(foreign);p.write_text(p.read_text()+'from pkg import escape\n')
            before={x:hashlib.sha256(x.read_bytes()).hexdigest() for x in imports(p,a)}
            self.assertEqual(set(before),{u,v,init});u.write_text('X=42\n');after={x:hashlib.sha256(x.read_bytes()).hexdigest() for x in imports(p,a)}
            self.assertNotEqual(before[u],after[u]);self.assertEqual(before[v],after[v]);self.assertNotIn(foreign,after)
if __name__=='__main__':unittest.main(verbosity=2)
