"""Conservative static local module closure shared by runner and observer.

Keep the old broad bare-name scan for legacy imports; qualified package imports
also pin their exact candidate module and package initializers. The scanner is
not an executable import resolver. Never follow an imported path outside the
repository or the external explicitly supplied script's own directory.
"""
import ast
from pathlib import Path

def imports(p,root,skip=()):
    p=Path(p).resolve();root=Path(root).resolve();tree=ast.parse(p.read_bytes())
    names=set();qualified=set();relative=[]
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            for a in node.names:
                names.add(a.name.split('.')[0]);qualified.add(a.name)
        elif isinstance(node,ast.ImportFrom):
            if node.level:
                # A relative import can move only within the pinned repository
                # (or the explicitly supplied external script directory).
                base=p.parent
                for _ in range(node.level-1):base=base.parent
                prefix=node.module.split('.') if node.module else []
                for tail in ([],*([a.name] for a in node.names if a.name!='*')):
                    if prefix or tail:relative.append((base,prefix+tail))
            elif node.module:
                names.add(node.module.split('.')[0]);qualified.add(node.module)
                qualified.update(node.module+'.'+a.name for a in node.names if a.name!='*')
    dirs=[p.parent,*sorted(x for x in root.iterdir() if x.is_dir() and x.name not in skip and not x.name.startswith('.'))]
    found=set();allowed={root,p.parent}
    def record(q):
        # Most broad bare-name and qualified candidates do not exist. Avoid
        # resolving every nonexistent candidate; for real files retain the
        # same canonical containment and file check (including symlinks).
        if not q.is_file():return
        q=q.resolve()
        if q.is_file() and q.suffix=='.py' and any(b in q.parents for b in allowed):found.add(q)
    for d in dirs:
        for n in sorted(names):record(d/(n+'.py'))
    for n in sorted(qualified):
        bits=n.split('.')
        for d in (root,p.parent):
            for i in range(1,len(bits)+1):
                base=d.joinpath(*bits[:i]);record(base/'__init__.py');record(base.with_suffix('.py'))
    for base,bits in relative:
        for i in range(1,len(bits)+1):
            path=base.joinpath(*bits[:i]);record(path/'__init__.py');record(path.with_suffix('.py'))
    return sorted(found)

def closure(path,root,skip=(),seen=None):
    """Return exact files found. Caller controls digest/readback and scope."""
    seen=set() if seen is None else seen;p=Path(path).resolve()
    if p in seen or not p.is_file() or p.suffix!='.py':return seen
    seen.add(p)
    for q in imports(p,root,skip):closure(q,root,skip,seen)
    return seen
