"""Inert numeric recipe and graph checks only. No files, approvals or pixels."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_layers as L, typed_prop_render_requests as B
from regress.source_fixture_helpers import pin
from studio import typed_ledger_requests as T, typed_auxiliary_requests as AUX

PC,NW = T.PC,T.NW


def numeric():
    args = L.fixture()
    _,request,q,F = args[:4]
    specs,debt = L.T.recipes(*args)
    for n,(layer,uses) in enumerate(AUX._roster(q,F,debt).values()):
        source = dict(kind=layer['kind'],auxiliary_recipe=pin('recipe-'+str(n),AUX.OA.RECIPE),
                      auxiliary_paint=pin('paint-'+str(n),AUX.OA.PAINT),
                      decoded_bgra_sha256=PC.digest(n))
        specs.append(NW.spec(request,dict(operation='COPY_APPROVED_AUXILIARY_RGBA',source=source),uses))
    pins = {p['id']:p for s in specs for p in s['parents']}
    records = {}
    for spec in specs:
        i = spec['id']
        pins[i] = pin(i,T.RASTER,PC.digest(i))
        records[i] = dict(pins[i],draft=False,parents=[{k:p[k] for k in ('id','version','fp','sha256')}
                                                      for p in spec['parents']])
    return q,F,request,specs,pins,records


def fixture(home):
    """Graph only. A single symbolic background tests selection, never admission."""
    doc,row,scene,roles,z = B.fixture(home)
    plate = pin('plate','plate')
    catalog = pin('catalog','background-plate-catalog')
    for p in (plate,catalog):
        i = p['id']
        doc['stages'].append(dict(id=i,department='layout',needs=[],
             run=['{py}','studio/project_factory.py','fixture'],
             makes=[dict(id=i,kind=p['kind'],path=i+'.json')]))
    recipe = dict(operation='COPY_OR_ADD_OPAQUE_ALPHA',source=dict(kind='background',
                  plate=plate,catalog=catalog))
    frame = T.T.FR.clocks(scene)['24'][0]
    spec = NW.spec(pin(z['render_request'],'renderrequest'),recipe,
                   [dict(frame,layer='background',drawn_i=None)])
    graph = B.F.graph(doc,home)
    p,_,_ = L.T._batch(doc,home,graph,[spec])
    return p,row,scene,roles,z,[spec]


class Tests(unittest.TestCase):
    def test_all_native_layers_must_match(self):
        args = numeric()
        q,F,req,specs,pins,records = args
        result = T.coverage(*args)
        self.assertEqual({k:len(v) for k,v in result['rates'].items()},{'24':2,'48':4,'60':5})
        self.assertTrue(all([l['id'] for l in r['layers']]==q['layers']
                            for group in result['rates'].values() for r in group))
        for rate in ('24','48','60'):
            for fault in ('missing','repeat','clock','stale','draft','alias','parent'):
                ss,pp,rr = deepcopy((specs,pins,records))
                s = next(v for v in ss if v['recipe']['source']['kind']=='effects'
                         and any(u['rate']==rate for u in v['uses']))
                use = next(u for u in s['uses'] if u['rate']==rate)
                if fault=='missing':s['uses'].remove(use)
                if fault=='repeat':s['uses'].append(use)
                if fault=='clock':use['n'] += 1
                if fault=='stale':pp[s['parents'][1]['id']] = dict(s['parents'][1],version=2)
                if fault=='draft':rr[s['id']]['draft'] = True
                if fault=='alias':rr[s['id']]['parents'].reverse()
                if fault=='parent':rr[s['id']]['parents'][1]['version'] += 1
                with self.subTest(rate=rate,fault=fault),self.assertRaises(ValueError):
                    T.coverage(q,F,req,ss,pp,rr)

    def test_direct_empty_graph_and_resume(self):
        with tempfile.TemporaryDirectory() as root:
            home = Path(root).resolve()
            p,row,scene,roles,z,specs = fixture(home)
            def replay(project):
                g = B.F.graph(project,home)
                r = T.request(project,home,g,row,scene,B.PROFILE,roles,z,specs)
                return T.TW._replay(project,home,g,[r],[])
            doc,(req,),_ = replay(p)
            self.assertEqual(req['inputs'],[z[k] for k in ('render_request','prop_raster_requests',
                             'prop_render_work','prop_layer_scope')]+[specs[0]['id']])
            self.assertEqual(replay(doc),(doc,[],[]))
            for key in ('prop_render_work','prop_layer_scope'):
                bad = deepcopy(doc)
                st = bad['stages'][-1]
                for k in ('needs','inputs'):
                    st[k].remove(z[key])
                with self.assertRaises(ValueError):
                    replay(bad)
            bad = deepcopy(p)
            bad['stages'][-1]['inputs'].reverse()
            with self.assertRaises(ValueError):
                replay(bad)
            saved,pending,held = T.after_auxiliary(None,p,home,PC.digest(p),[],None,None,None,roles,
                                                   z,None,None,specs)
            self.assertEqual((saved,pending),(p,[]))
            self.assertIn('signed',held[0]['reason'])


if __name__=='__main__':
    unittest.main(verbosity=2)
