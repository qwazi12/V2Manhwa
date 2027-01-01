"""Source reads and in-memory graph pins only. No projects opened or commands run."""
from copy import deepcopy
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from studio import production_contract as PC, department_graph as DG, run as RUN
from studio import character_code_guards as CG
from manifest import record_fingerprint

OUT = ROOT/'out'/'unregistered-example'


def record(i,kind,digest,path,parents=(),guards=()):
    a = dict(id=i,kind=kind,path=path,sha256=digest,version=1,draft=False,
             parents=list(parents),guard_parents=list(guards))
    a['fp'] = record_fingerprint(a)
    return a


def ref(a):
    return {k:a[k] for k in ('id','version','fp','sha256')}


def graph():
    # The role data never exists on disk. Only stage and edge identities are needed.
    stages = [dict(id=k,department='intake',kind='data',files=[k+'.json']) for k in ('selected','protected')]
    ids = [RUN.stage_artifact_ids(s,ROOT)[0] for s in stages]
    for sid,mode in [('work','design-jobs'),('candidate','design-art-jobs')]:
        worker,dept,makes = DG.declaration(mode,sid,dict(output_id=sid))
        st = dict(id=sid,department=dept,run=['{py}',worker,mode],makes=makes)
        if sid=='work':
            st.update(needs=['selected','protected'],inputs=ids[:1],guard_inputs=ids[1:])
        else:
            st.update(needs=['work'],inputs=['work'])
        stages.append(st)
    p = dict(name='metadata',stages=stages)
    by,out,_,_,selected,guards = PC.project_structure(p,RUN.PL.POLICY,ROOT,ROOT)
    return by,out,selected,guards


class CharacterCodeGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = graph()
        by,out,selected,guards = cls.graph
        cls.edges,_ = CG._graph(['candidate'],*cls.graph)
        cls.pins,cls.required = {},{}
        A = {}
        for sid,st in by.items():
            o, = out[sid]
            i = o['id']
            if 'files' in st:
                A[i] = record(i,o['kind'],PC.digest(i),o['path'])
                continue
            # Independently obtain the ordinary runner's one-entry closure.
            worker = ROOT/st['run'][1]
            code = set()
            for p in RUN.closure(worker,{}):
                if p.suffix!='.py' or not p.is_relative_to(ROOT):
                    raise ValueError('unexpected script scope')
                j = RUN.stage_artifact_ids(dict(files=[str(p)]),ROOT)[0]
                if j not in cls.pins:
                    digest = PC.sha(p.read_bytes())
                    cls.pins[j] = (p,digest)
                    A[j] = record(j,'code',digest,os.path.relpath(p,OUT))
                code.add(j)
            cls.required[worker] = code
            A[i] = record(i,o['kind'],PC.digest(i),o['path'],[ref(A[x]) for x in selected[sid]],
                          [ref(A[x]) for x in list(guards[sid])+sorted(code)])
        cls.records = A
        cls.script = 'src:'+by['candidate']['run'][1]

    def reject(self,A):
        with self.assertRaises(ValueError):
            CG._match(A,OUT,self.edges,self.pins,self.required)

    def test_ordinary_runner_closure_matches_registered_ancestors(self):
        snapshot = CG.verify(SimpleNamespace(root=OUT,d=dict(artifacts=self.records)),['candidate'],*self.graph)
        self.assertIn(self.script,snapshot.code)
        self.assertEqual(snapshot.code,set(self.pins))
        self.assertEqual(snapshot.semantic,set(self.edges))
        self.assertEqual(snapshot.closure,set(self.records))
        self.assertFalse(snapshot.code & snapshot.semantic)
        self.assertIn('src:selected.json',snapshot.semantic)
        self.assertIn('src:protected.json',snapshot.semantic)
        snapshot.recheck()

    def test_missing_root_and_missing_import(self):
        imported = next(i for i in self.pins if i!=self.script)
        for i in (self.script,imported):
            A = dict(self.records)
            del A[i]
            self.reject(A)

    def test_missing_guard_on_one_output_with_registered_file_intact(self):
        for sid in ('candidate','work'):
            A = deepcopy(self.records)
            a = A[sid]
            a['guard_parents'].pop()
            a['fp'] = record_fingerprint(a)
            if sid=='work':
                A['candidate']['parents'] = [ref(a)]
                A['candidate']['fp'] = record_fingerprint(A['candidate'])
            self.reject(A)

    def test_foreign_extra_code_and_data_guards(self):
        for kind in ('code','data'):
            A = deepcopy(self.records)
            extra = 'src:unrelated.py'
            A[extra] = record(extra,kind,PC.digest(extra),'unrelated.py')
            a = A['candidate']
            a['guard_parents'].append(ref(A[extra]))
            a['fp'] = record_fingerprint(a)
            self.reject(A)

    def test_code_cannot_be_selected_or_duplicate(self):
        for move in (True,False):
            A = deepcopy(self.records)
            a = A['candidate']
            g = a['guard_parents'].pop() if move else a['guard_parents'][0]
            if move:
                a['parents'].append(g)
                a['fp'] = record_fingerprint(a)
            else:
                a['guard_parents'].append(g)
            self.reject(A)

    def test_changed_metadata_even_with_recomputed_edges(self):
        for patch in (dict(sha256=PC.digest('different')),dict(path='../other.py'),dict(kind='data'),
                      dict(draft=True),dict(id='src:alias.py'),dict(shot='foreign'),
                      dict(parents=[ref(self.records['src:selected.json'])])):
            A = deepcopy(self.records)
            changed = A[self.script]
            changed.update(patch)
            changed['fp'] = record_fingerprint(changed)
            for sid in ('work','candidate'):
                a = A[sid]
                a['guard_parents'] = [ref(changed) if g['id']==self.script else g for g in a['guard_parents']]
                if sid=='candidate':
                    a['parents'] = [ref(A['work'])]
                a['fp'] = record_fingerprint(a)
            self.reject(A)

    def test_stale_or_wrong_digest_on_edge(self):
        for patch in (dict(version=2),dict(sha256=PC.digest('different')),dict(fp=PC.digest('changed'))):
            A = deepcopy(self.records)
            a = A['candidate']
            a['guard_parents'][0].update(patch)
            a['fp'] = record_fingerprint(a)
            self.reject(A)

    def test_guard_cannot_replace_the_selected_source(self):
        A = deepcopy(self.records)
        a = A['work']
        a['parents'][0],a['guard_parents'][0] = a['guard_parents'][0],a['parents'][0]
        a['fp'] = record_fingerprint(a)
        A['candidate']['parents'] = [ref(a)]
        A['candidate']['fp'] = record_fingerprint(A['candidate'])
        self.reject(A)

    def test_untrusted_and_aliased_workers_are_rejected(self):
        for path in ('other.py','./'+RUN.DESIGN_ART_WORKER,'../worker.py'):
            g = deepcopy(self.graph)
            g[0]['candidate']['run'][1] = path
            with self.assertRaises(ValueError):
                CG._graph(['candidate'],*g)
        for patch in (dict(cwd='assets'),dict(diagnostic=True)):
            g = deepcopy(self.graph)
            g[0]['candidate'].update(patch)
            with self.assertRaises(ValueError):
                CG._graph(['candidate'],*g)

    def test_conflicting_code_declaration_is_not_a_second_root(self):
        g = deepcopy(self.graph)
        by,out,selected,guards = g
        by['other'] = dict(id='other',kind='data',files=[by['candidate']['run'][1]])
        out['other'] = [dict(id=self.script,kind='data',path=str(ROOT/RUN.DESIGN_ART_WORKER),source=True)]
        selected['other'],guards['other'] = {},{}
        with self.assertRaises(PC.ContractError):
            CG.verify(SimpleNamespace(root=OUT,d=dict(artifacts=self.records)),['candidate'],*g)

    def test_explicit_code_cannot_enlarge_the_runner_closure(self):
        for name in (RUN.DESIGN_ART_WORKER,'unrelated.py'):
            by,_,_,_ = deepcopy(self.graph)
            by['candidate']['inputs'].append('src:'+name)
            by['candidate']['needs'].append('explicit')
            root = dict(id='explicit',kind='code',department='intake',files=[name])
            p = dict(name='metadata',stages=[root,*by.values()])
            stages,outs,_,_,selected,guards = PC.project_structure(p,RUN.PL.POLICY,ROOT,ROOT)
            edges,_ = CG._graph(['candidate'],stages,outs,selected,guards)
            if name==RUN.DESIGN_ART_WORKER:
                CG._match(self.records,OUT,edges,self.pins,self.required)
            else:
                with self.assertRaises(PC.ContractError):
                    CG._match(self.records,OUT,edges,self.pins,self.required)


if __name__=='__main__':
    unittest.main()
