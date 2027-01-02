"""Pinned inert JSON fixtures only. No paint, execution or judgments."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_prop_render_requests as B, typed_single_layers as L
from studio import typed_auxiliary_requests as T

OA,PC = T.OA,T.PC


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()

    def test_exact_shared_native_clocks_and_shadow_hold(self):
        args = L.fixture()
        _,_,q,F = args[:4]
        _,debt = L.T.recipes(*args)
        groups = T._roster(q,F,debt)
        self.assertEqual(len(groups),8)
        self.assertEqual(sorted(len(uses) for layer,uses in groups.values()),[1]*6+[2,3])
        for bad in (debt[:-1],debt+[debt[0]],[dict(debt[0],i=1),*debt[1:]]):
            with self.assertRaises(ValueError):
                T._roster(q,F,bad)
        key = ('local',0,'shadow')
        layer = dict(kind='shadow',actor='actor')
        design = dict(layer=key[2],shot=key[0],i=0,style=dict(mode='actor-absent'))
        m = F['movement']
        self.assertIn('unavailable',T._requirements(F,key,layer,design))
        m['presence'] = {'actor':[dict(state='absent',i=[0,1])]}
        m['samples'][0]['actors'] = {'actor':{}}
        self.assertIn('unavailable',T._requirements(F,key,layer,design))
        m['samples'][0]['actors'] = {}
        self.assertIsNone(T._requirements(F,key,layer,design))
        self.assertIn(T.FIELD,T._requirements(F,key,layer,None))

    def test_prepare_binds_the_original_design_and_rejects_changes(self):
        from regress import typed_wind_entry as W
        home,spec = W.fixture(self)
        design = dict(format=OA.DESIGN_RULE,layer='effects',shot='shot',i=0,
                      style=dict(mode='finite-foreground-dust',particles=[]),source_note='inert')
        ref = W.F.ref(home,'auxiliary.json',design)
        spec['factory'][T.FIELD] = [ref]
        report,args = W.F.Tests.prepare(self,home,spec)
        _,p,current = W.F.APP.prepared(*args)
        self.assertTrue(current['production_blocking'])
        self.assertEqual(W.F.load(report['outputs']['factory-spec.json'])[T.FIELD],[ref])
        graph = PC.project_structure(p,T.RUN.PL.POLICY,ROOT,home)
        root = T.PREFIX+'000001'
        self.assertEqual(current['inputs'][root[4:]],dict(ref,stage=root,id=graph[1][root][0]['id']))
        W.F.ref(home,'auxiliary.json',dict(design,source_note='changed'))
        with self.assertRaises(ValueError):
            W.F.APP.prepared(*args)

    def test_supplied_design_and_graph_order(self):
        doc,row,scene,roles,z = B.fixture(self.home)
        stages = doc['stages']
        air = next(st for st in stages if st['id']=='air')
        def inert(i,kind,parents):
            stages.insert(stages.index(air),dict(id=i,department='world',needs=parents,
                run=['{py}','studio/project_factory.py','fixture'],
                makes=[dict(id=i,kind=kind,path=i+'.json')]))
        inert('world','world-directives',['motion'])
        inert('roster','air-roster',['world'])
        inert('spec','air-spec',['roster'])
        air['needs'].extend(['spec','roster'])
        stages.append(dict(id='wind',department='world',needs=['air'],
            run=['{py}','studio/project_factory.py','fixture'],
            makes=[dict(id='wind',kind='wind-field',path='wind.json')]))
        design = dict(format=OA.DESIGN_RULE,layer='effects',shot='shot',i=0,
                      style=dict(mode='finite-foreground-dust',particles=[]),source_note='inert metadata')
        path = self.home/'finite.json'
        path.write_text(PC.canon(design).decode('utf8'),encoding='utf8')
        ref = dict(path=str(path),sha256=PC.sha(path.read_bytes()))
        spec = dict(source=dict(format='typed-text'),typed_scene_source_authority=True,
                    typed_scene_pipeline=True,typed_scene_design_profile={},department_profile={})
        spec[T.FIELD] = [ref]
        def source(label,r,kind,*,department,given):
            self.assertTrue(given)
            stages.append(dict(id='src-'+label,department=department,kind=kind,files=[r['path']],
                 assets={r['path']:{'sha256':r['sha256'],'is':'exact caller-pinned '+label}}))
        T.attach(spec,self.home,source)
        T.verify_report(dict(factory=spec),spec)
        with self.assertRaises(ValueError):
            T.verify_report(dict(factory=spec),dict(spec,**{T.FIELD:[]}))
        with self.assertRaises(ValueError):
            T.attach(dict(spec,**{T.FIELD:[ref,ref]}),self.home,source)
        def graph(p):
            return PC.project_structure(p,T.RUN.PL.POLICY,ROOT,self.home)
        def scope(p):
            return dict(auxiliary=[st['id'] for st in p['stages']])
        g = graph(doc)
        i, = T._roots(g,scope(doc))
        key = T._key(design)
        groups = {key:(dict(id='effects',kind='effects'),[dict(rate='24',shot='shot',i=0)])}
        recipes,paints,holds = T._orders(g,scene,B.PROFILE,z,roles,groups,{key:(i,design)},{})
        self.assertEqual(holds,[])
        self.assertEqual(recipes[0]['inputs'][-1],i)
        self.assertIn('projected',recipes[0]['inputs'])
        self.assertFalse(T._orders(g,scene,B.PROFILE,z,roles,groups,{},{} )[0])
        planned = B.DG.extend(doc,recipes+paints,self.home)['project']
        owners = {o['id']:s for s,items in graph(planned)[1].items() for o in items}
        ids = [z['render_request'],recipes[0]['id'],paints[0]['id']]
        raster = T._request('raster',ids,owners,'native-raster-'+PC.digest(ids))
        result = B.DG.extend(planned,[raster],self.home)['project']
        self.assertEqual(T.raster_stages(graph(result),scope(result)),{raster['id']})
        bad = deepcopy(result)
        bad['stages'][-1]['inputs'][1:] = ids[1:][::-1]
        with self.assertRaises(ValueError):
            T.raster_stages(graph(bad),scope(bad))
        path.write_text('{}',encoding='utf8')
        with self.assertRaises(ValueError):
            T._read(str(path),ref['sha256'],self.home)
        saved,pending,held = T.after_layers(None,doc,self.home,PC.digest(doc),[],g,{},None,roles,z,
                                           None,None,[],[])
        self.assertEqual((saved,pending),(doc,[]))
        self.assertIn('signed',held[0]['reason'])


if __name__=='__main__':
    unittest.main(verbosity=2)
