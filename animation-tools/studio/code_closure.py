"""Conservative static local module closure shared by runner and observer.

Keep the old broad bare-name scan for legacy imports; qualified package imports
also pin their exact candidate module and package initializers. The scanner is
not an executable import resolver. Never follow an imported path outside the
repository or the external explicitly supplied script's own directory.
"""
import ast,hashlib
from pathlib import Path

from functools import lru_cache

@lru_cache(maxsize=512)
def parsed_imports(raw):
    """Cache syntax only, keyed by exact file bytes. No filesystem result,
    path permission, artifact version, digest or approval is cached.
    """
    tree=ast.parse(raw);names=set();qualified=set();relative=[]
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            for a in node.names:
                names.add(a.name.split('.')[0]);qualified.add(a.name)
        elif isinstance(node,ast.ImportFrom):
            if node.level:
                prefix=node.module.split('.') if node.module else []
                for tail in ([],*([a.name] for a in node.names if a.name!='*')):
                    if prefix or tail:relative.append((node.level,tuple(prefix+tail)))
            elif node.module:
                names.add(node.module.split('.')[0]);qualified.add(node.module)
                qualified.update(node.module+'.'+a.name for a in node.names if a.name!='*')
    return tuple(sorted(names)),tuple(sorted(qualified)),tuple(relative)

def _dirs(root,skip):
    return tuple(sorted(x for x in root.iterdir() if x.is_dir() and x.name not in skip and not x.name.startswith('.')))

def _candidates(p,root,dirs,parsed):
    names,qualified,relative=parsed
    for d in (p.parent,*dirs):
        for n in sorted(names):yield d/(n+'.py')
    for n in sorted(qualified):
        bits=n.split('.')
        for d in (root,p.parent):
            for i in range(1,len(bits)+1):
                base=d.joinpath(*bits[:i]);yield base/'__init__.py';yield base.with_suffix('.py')
    for level,bits in relative:
        base=p.parent
        for _ in range(level-1):base=base.parent
        for i in range(1,len(bits)+1):
            path=base.joinpath(*bits[:i]);yield path/'__init__.py';yield path.with_suffix('.py')

def imports(p,root,skip=()):
    p=Path(p).resolve();root=Path(root).resolve()
    # Standalone callers still read exact bytes and fresh paths each time.
    parsed=parsed_imports(p.read_bytes());found=set();allowed={root,p.parent}
    for q in _candidates(p,root,_dirs(root,skip),parsed):
        if not q.is_file():continue
        q=q.resolve()
        if q.is_file() and q.suffix=='.py' and any(b in q.parents for b in allowed):found.add(q)
    return sorted(found)

class ClosureChanged(ValueError):
    """Source/import candidates changed within one static traversal."""

def _stamp(path):
    s=path.stat();return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode)

class FrozenClosure:
    """One exact closure traversal, not an approval or persistent cache.
    Reuse only identical filesystem probes within it. Recheck positive and
    negative paths and exact source byte digests before returning results.
    """
    def __init__(self,root,skip=()):
        self.root=Path(root).resolve();self.skip=tuple(skip);self.dirs=_dirs(self.root,self.skip)
        self.probes={};self.sources={};self.resolved={}
    def resolve(self,p):
        if p not in self.resolved:self.resolved[p]=p.resolve()
        return self.resolved[p]
    def _probe(self,p):
        if not p.is_file():return None
        q=p.resolve()
        return q if q.is_file() else None
    def children(self,p,raw):
        found=set();allowed={self.root,p.parent}
        for candidate in _candidates(p,self.root,self.dirs,parsed_imports(raw)):
            if candidate not in self.probes:self.probes[candidate]=self._probe(candidate)
            q=self.probes[candidate]
            if q is not None and q.suffix=='.py' and any(b in q.parents for b in allowed):found.add(q)
        return sorted(found)
    def walk(self,path,seen,*,hashes=False,ignore_syntax=False):
        todo=[Path(path)]
        while todo:
            p=self.resolve(todo.pop())
            if p in seen or not p.is_file() or p.suffix!='.py':continue
            before=_stamp(p);raw=p.read_bytes();h=hashlib.sha256(raw).hexdigest()
            if _stamp(p)!=before:raise ClosureChanged(f'{p}: script changed during closure read')
            self.sources[p]=(before,h)
            if isinstance(seen,set):seen.add(p)
            else:seen[p]=h if hashes else 1
            try:children=self.children(p,raw)
            except SyntaxError:
                if not ignore_syntax:raise
                continue
            todo.extend(reversed(children))
        self.verify()
        return seen
    def walk_many(self,paths,*,hashes=False,ignore_syntax=False):
        """One fresh multi-entry analysis, same per-entry traversal order.
        Memoize first-read immutable child lists only within this invocation;
        verify every recorded source/probe/stamp before exposing any result.
        Existing walk() calls keep their own independent verification.
        """
        if self.sources or self.probes or self.resolved:
            raise ValueError('multi-entry traversal requires a fresh closure')
        children={};out=[]
        for path in paths:
            seen={};todo=[Path(path)]
            while todo:
                p=self.resolve(todo.pop())
                if p in seen:continue
                if p not in children:
                    # Input files were selected by the caller; missing root or
                    # resolved candidates are never silently skipped here.
                    if not p.is_file() or p.suffix!='.py':
                        raise ClosureChanged(f'{p}: selected script disappeared during multi-entry closure')
                    before=_stamp(p);raw=p.read_bytes();h=hashlib.sha256(raw).hexdigest()
                    if _stamp(p)!=before:raise ClosureChanged(f'{p}: script changed during closure read')
                    self.sources[p]=(before,h)
                    try:children[p]=self.children(p,raw)
                    except SyntaxError:
                        if not ignore_syntax:raise
                        children[p]=[]
                seen[p]=self.sources[p][1] if hashes else 1
                todo.extend(reversed(children[p]))
            out.append(seen)
        self.verify()
        return out
    def verify(self):
        if _dirs(self.root,self.skip)!=self.dirs:raise ClosureChanged('import search directories changed during closure')
        for p,q in self.probes.items():
            if self._probe(p)!=q:raise ClosureChanged(f'{p}: import candidate changed during closure')
        for p,q in self.resolved.items():
            if p.resolve()!=q:raise ClosureChanged(f'{p}: script path changed during closure')
        for p,(stamp,h) in self.sources.items():
            try:
                current=_stamp(p);raw=p.read_bytes();after=_stamp(p)
            except OSError as e:raise ClosureChanged(f'{p}: script unavailable during closure verification') from e
            if current!=stamp or after!=stamp or hashlib.sha256(raw).hexdigest()!=h:raise ClosureChanged(f'{p}: script identity/bytes changed during closure')
        if _dirs(self.root,self.skip)!=self.dirs:raise ClosureChanged('import search directories changed at closure end')

def closure(path,root,skip=(),seen=None):
    """Return exact files found in a newly verified static traversal."""
    return FrozenClosure(root,skip).walk(path,set() if seen is None else seen)
