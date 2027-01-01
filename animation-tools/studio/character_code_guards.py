"""Replay the ordinary runner's implicit code guards for a character graph.

This only validates graph membership and implementation pins. Callers still
require the signed source scope, current receipts and independent gates.
Never open a path read from an artifact record or execute a worker.
"""
from dataclasses import dataclass
import os
from pathlib import Path

from studio import production_contract as PC, run as RUN
from studio.code_closure import FrozenClosure

need = PC.need


@dataclass(frozen=True)
class Snapshot:
    semantic: frozenset
    code: frozenset
    _scan: FrozenClosure

    @property
    def closure(self):
        return self.semantic | self.code

    def recheck(self):
        """Freshness fence for source bytes and newly appearing import candidates."""
        self._scan.verify()


def _worker(st):
    """Only a registered, in-process implementation can add invisible guards."""
    mode = RUN.coordinator_mode(st)
    need(mode in RUN.CODE_GUARD_MODES and not st.get('diagnostic') and st.get('cwd','.')=='.',
         'untrusted or non-guarded character predecessor')
    # These unrelated force modes use additional implementation lists in run.py.
    # Never accept an incomplete script-only closure for them.
    need(mode not in (*RUN.GROUND_TURN_FORCE_MODES,RUN.ELEVATED_FORCE_MODE,RUN.SEAT_FORCE_MODE),
         'unsupported non-character implementation roster')
    name = st['run'][1]
    p = RUN.R/name
    need(p.suffix=='.py' and p.is_relative_to(RUN.R) and p==p.resolve() and p.is_file()
         and p.relative_to(RUN.R).as_posix()==name, 'wrong trusted implementation path')
    return p


def _graph(ids,by,out,selected,guards):
    """Walk declared edges, independently of whatever the manifest retained."""
    index = {o['id']:(sid,o) for sid,rows in out.items() for o in rows}
    need(ids and len(index)==sum(map(len,out.values())), 'empty or ambiguous character graph')
    made = {sid:[o['id'] for o in rows] for sid,rows in out.items()}
    edges,workers = {},{}
    todo = list(ids)
    while todo:
        i = todo.pop()
        if i in edges:
            continue
        need(i in index,'undeclared character ancestor')
        sid,o = index[i]
        st = by[sid]
        need(o['kind']!='code' and sid==st['id'],'code cannot supply a character input')
        if 'files' in st:
            need(o.get('source') and not selected[sid] and not guards[sid] and not st.get('needs'),
                 'character source has parents')
            edges[i] = (o['kind'],None,(),set(),{})
            continue
        if sid not in workers:
            workers[sid] = _worker(st)
        need(any(z['id']==i and z['kind']==o['kind'] for z in st['makes']),
             'foreign character stage output')
        # project_structure already moves explicitly selected code into guards.
        chosen = RUN.selected_inputs(st,made)
        available = {x for d in st.get('needs',[]) for x in made[d]}
        direct = [x for x in chosen if index[x][1]['kind']!='code']
        hidden = available-set(direct)
        need(list(selected[sid])==direct and set(guards[sid])==hidden,
             'changed declared character edge')
        explicit = {x:index[x][1] for x in hidden if index[x][1]['kind']=='code'}
        protected = hidden-set(explicit)
        edges[i] = (o['kind'],workers[sid],direct,protected,explicit)
        todo.extend(direct)
        todo.extend(protected)
    return edges,index


def _scripts(edges,index):
    """Share probes across repeated poses in this invocation only."""
    entries = list(dict.fromkeys(w for _,w,_,_,_ in edges.values() if w is not None))
    scan = FrozenClosure(RUN.R,RUN.SKIP)
    forest = scan.walk_many(entries,hashes=True,ignore_syntax=True)
    need(all(q is None or p==q for p,q in scan.probes.items()),'aliased character implementation')
    pins,required = {},{}
    for worker,files in zip(entries,forest):
        need(worker in files,'missing character implementation')
        required[worker] = set()
        for p,digest in files.items():
            need(p.is_relative_to(RUN.R) and p.suffix=='.py','external character implementation')
            i = 'src:'+p.relative_to(RUN.R).as_posix()
            if i in index:
                o = index[i][1]
                need(o.get('source') and o['kind']=='code' and o['path']==str(p)
                     and o.get('hash') in (None,digest),'declared input shadows implicit implementation')
            required[worker].add(i)
            pins[i] = (p,digest)
    return scan,pins,required


def _match(A,root,edges,pins,required):
    from manifest import dependency_refs,record_fingerprint
    need(not (edges.keys() & pins.keys()),'character code aliases a data record')
    for i,(p,h) in pins.items():
        a = A.get(i)
        need(a and a['id']==i and a['kind']=='code' and a['path']==os.path.relpath(p,root)
             and a['sha256']==h and type(a['version']) is int and a['version']>0
             and a['draft'] is False and not dependency_refs(a)
             and all(a.get(k) is None for k in ('draws','shot','frames'))
             and a['fp']==record_fingerprint(a),'missing, stale or untrusted registered implementation')
    for i,(kind,worker,direct,protected,explicit) in edges.items():
        a = A.get(i)
        need(a and a['id']==i and a['kind']==kind and a['draft'] is False
             and type(a['version']) is int and a['version']>0 and a['fp']==record_fingerprint(a),
             'invalid registered character record')
        refs = dependency_refs(a)
        expected = required[worker] if worker else set()
        need(explicit.keys()<=expected and [r['id'] for r in a['parents']]==list(direct)
             and {r['id'] for r in a.get('guard_parents',[])}==protected | expected,
             'wrong selected inputs or missing, extra or foreign implementation guards')
        need(all(r['id'] in A and all(r[k]==A[r['id']][k] for k in r) for r in refs),
             'changed selected or guarded character ancestor')


def verify(m,ids,by,out,selected,guards):
    """Use the actual Manifest snapshot and the graph returned by PC.project_structure."""
    edges,index = _graph(ids,by,out,selected,guards)
    scan,pins,required = _scripts(edges,index)
    _match(m.d['artifacts'],m.root,edges,pins,required)
    snapshot = Snapshot(frozenset(edges),frozenset(pins),scan)
    snapshot.recheck()
    return snapshot
