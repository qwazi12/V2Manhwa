"""Loads a shot plan (or a scene) from the path it is given. No tool has a plan of its own built in: the project says which one."""
import sys,importlib.util,hashlib; from pathlib import Path
def load(path):
    p=Path(path).resolve()
    if not p.is_file(): sys.exit(f'no such plan or scene file: {path}')
    if str(p.parent) not in sys.path: sys.path.insert(0,str(p.parent))
    sp=importlib.util.spec_from_file_location('plan_'+hashlib.sha1(str(p).encode()).hexdigest()[:8],p); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
def args(n,usage):
    if len(sys.argv)<=n: sys.exit('usage: python3 '+usage)
    return sys.argv[1:]
