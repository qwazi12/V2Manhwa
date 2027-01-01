"""Exact runner alias across package and legacy test-module import order.
No source stage, media or subprocess other than source-only import controls.
"""
import os,sys,subprocess,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
class Tests(unittest.TestCase):
    def test_package_then_regression_path(self):
        self.check('from studio import run as A')
    def test_legacy_then_package(self):
        self.check('import run as A')
    def check(self,first):
        code=f"""import sys
from pathlib import Path
R=Path({str(R)!r})
sys.path[:0]=[str(R/'studio'),str(R)]
{first}
sys.path.insert(0,str(R/'regress'))
import lineage as L
from studio import run as B
import run as C
assert A is B is C is L.RUN
assert Path(A.__file__).resolve()==R/'studio/run.py'
assert A.gateset is L.GS
"""
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
        p=subprocess.run([sys.executable,'-c',code],cwd=R,env=env,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
if __name__=='__main__':unittest.main(verbosity=2)
