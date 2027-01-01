"""Root-scoped derived design files; no arbitrary filesystem fallback."""
from pathlib import Path
SCOPE='registered-project-root'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def root_path(root,p):
    root=Path(root).resolve();p=Path(p);need(p.is_absolute() and p.resolve()==p and p.is_relative_to(root) and p!=root and not any(q.is_symlink() for q in [p,*p.parents]),'file outside exact ordinary current project root')
    return p.relative_to(root).as_posix()
def resolve(root,relative):
    need(root is not None and type(relative) is str and relative and '\\' not in relative and not Path(relative).is_absolute() and '..' not in Path(relative).parts,'exact registered project root and safe relative path required')
    p=Path(root).resolve()/relative;need(root_path(root,p)==relative,'noncanonical or outside registered path');return p
def scoped_base(doc,local,asset_root=None):
    scope=doc.get('path_scope')
    if scope is None:return Path(local)
    need(scope==SCOPE and asset_root is not None,'root-scoped design requires exact registered project root')
    root=Path(asset_root).resolve();need(Path(local).resolve().is_relative_to(root),'design metadata outside registered project root');return root

def normalized_design(d):
    import copy
    z=copy.deepcopy(d);z.pop('approval',None)
    if z.get('path_scope')==SCOPE:
        z.pop('path_scope');
        for a in z['assets']:a['file']=Path(a['file']).name
    return z

def normalized_sheet(s):
    import copy
    z=copy.deepcopy(s);z.pop('approval',None)
    if z.get('path_scope')==SCOPE:
        z.pop('path_scope');
        for a in z['hands']:a['file']=Path(a['file']).name
    return z
