"""Symbolic candidate DAG only. No executable, file bytes, grant or approval."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_ledger as L
from studio import typed_candidate_requests as T

B,PC = L.B,T.PC


def descriptors(home,supplied):
    refs = {}
    for role in supplied:
        filename = role if role==T.EXE else role+'.json'
        refs[role] = dict(path=str(home/filename),sha256=PC.digest(role))
    s = dict(source=dict(format='typed-text'),typed_scene_source_authority=True,
             typed_scene_pipeline=True,typed_scene_design_profile={},department_profile={})
    if refs:
        s[T.FIELD] = refs
    return s


def fixture(home,supplied=T.ROOTS):
    p,row,scene,roles,z,specs = L.fixture(home)
    s = descriptors(home,supplied)
    def inert(label,ref,kind,*,given,department):
        if not given:
            raise ValueError('only a registered source declaration is valid')
        path = ref['path']
        p['stages'].append(dict(id='src-'+label,department=department,kind=kind,files=[path],
                   assets={path:{'sha256':ref['sha256'],'is':'exact caller-pinned '+label}}))
    T.attach(s,inert)
    g = B.F.graph(p,home)
    req = T.L.request(p,home,g,row,scene,B.PROFILE,roles,z,specs)
    doc,_,_ = T.L.TW._replay(p,home,g,[req],[])
    scope = {T.L.T.R.TP.FIELD:[row],'bindings':{}}
    return doc,scope,dict(scenes=[scene],profile=B.PROFILE),roles,z,req['id'],specs


def orders(home,p,scope,*args):
    scope = dict(scope,auxiliary=[st['id'] for st in p['stages']])
    return T._orders(p,home,B.F.graph(p,home),scope,*args)


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()

    def test_empty_completion_selects_six_exact_parents(self):
        home = self.home
        p,*args = fixture(home)
        qs,n,missing,roots = orders(home,p,*args)
        self.assertEqual((n,missing),(0,[]))
        self.assertEqual([r['mode'] for r in qs],[T.PP.SCENE,T.NF.MODE,T.RT.KIND,
                          T.PP.CANDIDATE,T.PP.PROOF,T.PA.ALL])
        doc = B.DG.extend(p,qs,home)['project']
        self.assertEqual(orders(home,doc,*args),(qs,6,[],roots))
        scene,force,backend,candidate,readback,complete = qs
        self.assertEqual(complete['inputs'],[candidate['id'],args[3]['prop_raster_requests'],
                         force['id'],args[4],readback['id'],roots[T.PA.CAP]])
        self.assertEqual(backend['inputs'][-2:],[roots[T.EXE],roots[T.RUNTIME]])
        self.assertEqual(readback['inputs'][-1],roots[T.VISIBLE])
        for count in (1,2,3,4,5):
            prefix = dict(doc,stages=doc['stages'][:len(p['stages'])+count])
            self.assertEqual(orders(home,prefix,*args),(qs,count,[],roots))
        for i in range(6):
            bad = deepcopy(doc)
            for key in ('inputs','needs'):
                bad['stages'][-1][key].pop(i)
            with self.subTest(omitted=i),self.assertRaises(ValueError):
                orders(home,bad,*args)
        for operation in ('clock','alias','duplicate','draft'):
            bad = deepcopy(doc)
            stages = bad['stages']
            if operation=='clock':stages[-1]['inputs'].reverse()
            if operation=='alias':
                st = next(s for s in stages if s['id']==T.PREFIX+T.VISIBLE)
                st['id'] = 'other'
                stages[-2]['needs'][-1] = 'other'
            if operation=='duplicate':
                stages.append(dict(stages[-1],id='other',makes=[T.PA.declaration(T.PA.ALL,'other')]))
            if operation=='draft':stages[-3]['diagnostic'] = True
            with self.subTest(operation=operation),self.assertRaises(ValueError):
                orders(home,bad,*args)
        saved,pending,held = T.after_ledger(None,p,home,PC.digest(p),[],B.F.graph(p,home),*args)
        self.assertEqual((saved,pending),(p,[]))
        self.assertIn('signed',held[0]['reason'].lower())

    def test_drawing_observer_cannot_replace_a_renderer_observer(self):
        doc,scope,*args = fixture(self.home,[T.CEL_OBSERVER,T.EXE,T.RUNTIME])
        graph = B.F.graph(doc,self.home)
        frozen = dict(scope,auxiliary=list(graph[0]))
        root = T.PREFIX+T.CEL_OBSERVER
        expected = T.IO.CAP+':'+T.CEL_OBSERVER
        self.assertEqual(T._roots(graph,frozen)[T.CEL_OBSERVER],expected)
        qs,_,missing,roots = orders(self.home,doc,scope,*args)
        self.assertEqual(missing,[T.VISIBLE])
        self.assertNotIn(T.CEL_OBSERVER,roots)
        self.assertTrue(all(expected not in q['inputs'] for q in qs))
        for patch in (dict(department='visual-qc'),dict(kind=T.NRA.CAP),dict(diagnostic=True)):
            bad = deepcopy(graph)
            bad[0][root].update(patch)
            with self.assertRaises(ValueError):
                T._roots(bad,frozen)
        with self.assertRaises(ValueError):
            T._roots(graph,dict(frozen,bindings={T.CEL_OBSERVER:[root]}))

    def test_prepare_keeps_unenrolled_descriptors_blocked(self):
        from regress import typed_wind_entry as W
        home,spec = W.fixture(self)
        refs = {k:W.F.ref(home,k+'.json',dict(inert=True,role=k)) for k in (T.VISIBLE,T.PA.CAP,T.CEL_OBSERVER)}
        spec['factory'][T.FIELD] = refs
        report,args = W.F.Tests.prepare(self,home,spec)
        _,project,current = W.F.APP.prepared(*args)
        self.assertTrue(current['production_blocking'])
        self.assertEqual(W.F.load(report['outputs']['factory-spec.json'])[T.FIELD],refs)
        for key in refs:
            entry = current['inputs'][(T.PREFIX+key)[4:]]
            self.assertEqual(entry['sha256'],refs[key]['sha256'])
        W.F.ref(home,T.VISIBLE+'.json',dict(changed=True))
        with self.assertRaises(ValueError):
            W.F.APP.prepared(*args)

    def test_missing_original_roles_and_stale_entry(self):
        for role,count in ((T.EXE,2),(T.RUNTIME,2),(T.VISIBLE,4),(T.PA.CAP,5)):
            supplied = set(T.ROOTS)-{role}
            p,*args = fixture(self.home,supplied)
            qs,n,missing,roots = orders(self.home,p,*args)
            self.assertEqual((len(qs),n,missing),(count,0,[role]))
            self.assertNotIn(role,roots)
        s = descriptors(self.home,T.ROOTS)
        T.verify_report(dict(factory=s),s)
        stale = deepcopy(s)
        stale[T.FIELD][T.RUNTIME]['sha256'] = PC.digest('foreign')
        with self.assertRaises(ValueError):
            T.verify_report(dict(factory=s),stale)
        stale[T.FIELD][T.RUNTIME] = stale[T.FIELD][T.VISIBLE]
        with self.assertRaises(ValueError):
            T.validate_spec(stale)


if __name__=='__main__':
    unittest.main(verbosity=2)
