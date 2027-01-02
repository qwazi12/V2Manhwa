"""Inert graph and empty-roster packets. No execution, art or approvals."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_render_request as F
from studio import typed_prop_render_requests as T

PROFILE,PC,DG = F.F.PROFILE,T.PC,T.E.DG


def fixture(home):
    p,row,scene,roles,perf,react = F.fixture(home)
    stages = p['stages']
    def inert(i,kind,parents):
        stages.insert(-2,dict(id=i,department='layout',needs=parents,
            run=['{py}','studio/project_factory.py','fixture'],makes=[dict(id=i,kind=kind,path=i+'.json')]))
    inert('proof',T.L.WSP.KIND,['source-normalization'])
    inert('layout','background-layout',['motion','camera','picture'])
    inert('layout-result',T.L.NLA.RESULT,['proof'])
    inert('env',T.E.EJ.KIND,['layout','motion','camera','picture','stage','tracks','layout-result'])
    for st in stages[-2:]:
        st['needs'].extend(['layout','env'])
    q,_ = T.R.request(F.graph(p,home),row,scene,PROFILE,roles,perf,react)
    refs = ['proof','source-normalization']
    req = dict(id='prompt',mode=T.L.NL.REQUEST,needs=['layout',*refs],inputs=['layout',*refs],
               params=dict(output_id='prompt'))
    selection = ['layout','prompt',*refs]
    light = dict(id='light',mode=T.L.E.LIGHT,needs=selection,inputs=selection,
                 params=dict(output_id='light',scoped=True))
    p = DG.extend(p,[q,req,light],home)['project']
    z = dict(scene=row['scene'],plan=row['plan'],stage='stage',motion='motion',camera='camera',
             picture='picture',actor_tracks='tracks',background_layout='layout',
             background_layout_result='layout-result',environment_art_work='env',
             world_evidence='proof',light_world_evidence='proof',wind_evidence='other',
             light_request='prompt',light='light',render_request=q['id'])
    orders,z = T._orders(F.graph(p,home),row,scene,PROFILE,roles,z)
    return DG.extend(p,orders,home)['project'],row,scene,roles,z


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.doc,self.row,self.scene,self.roles,self.z = fixture(self.home)

    def propose(self,p):
        g = F.graph(p,self.home)
        qs,z = T._orders(g,self.row,self.scene,PROFILE,self.roles,self.z)
        return T.R.TW._replay(p,self.home,g,qs,[])

    def test_empty_prop_scope_keeps_guard_and_all_three_orders(self):
        doc,z = self.doc,self.z
        work,layer,raster = doc['stages'][-3:]
        self.assertEqual(z['prop_count'],0)
        self.assertEqual(work['inputs'],[z['render_request'],'layout','prop','stage','tracks'])
        self.assertEqual(layer['inputs'],[z['render_request'],work['id']])
        self.assertEqual(raster['inputs'],[*layer['inputs'],layer['id']])
        for count in range(4):
            p = dict(doc,stages=doc['stages'][:len(doc['stages'])-count])
            proposed,qs,holds = self.propose(p)
            self.assertEqual((proposed,len(qs),holds),(doc,count,[]))
        unchanged,qs,holds = T.after_light(None,doc,self.home,PC.digest(doc),[],F.graph(doc,self.home),
                                           {},{},self.roles,z)
        self.assertEqual((unchanged,qs),(doc,[]))
        self.assertIn('signed',holds[0]['reason'])

    def test_changed_native_guard_lighting_duplicate_and_wrong_source(self):
        for fault in ('physics','light','draft','hidden','duplicate','substitute'):
            p = deepcopy(self.doc)
            work,layer,raster = p['stages'][-3:]
            if fault=='physics':
                work['inputs'].remove('prop')
                work['needs'].remove('prop')
            elif fault=='light':
                p['stages'][-4]['inputs'][2:] = ['source-normalization','proof']
            elif fault=='draft':
                next(s for s in p['stages'] if s['id']=='returns')['diagnostic'] = True
            elif fault=='hidden':
                p['stages'].append(dict(id='extra',department='layout',needs=[],
                     run=['{py}','studio/project_factory.py','fixture'],
                     makes=[dict(id='extra',kind=T.E.EAR.PROP_KIND,path='extra.json')]))
            elif fault=='duplicate':
                p['stages'].append(dict(raster,id='other',makes=[T.P.PR.declaration('other')]))
            else:
                layer['makes'][0]['path'] = 'other.json'
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                self.propose(p)
        self.scene['props'] = ['missing']
        with self.assertRaises(ValueError):
            self.propose(self.doc)

    def test_ledger_empty_path_requires_both_direct_sources_and_real_base(self):
        from studio import typed_layer_requests as layers
        from render import ordinary_prop_ledger as ledger
        p = deepcopy(self.doc)
        z = self.z
        def inert(i,kind):
            p['stages'].append(dict(id=i,department='layout',needs=[],
                run=['{py}','studio/project_factory.py','fixture'],
                makes=[dict(id=i,kind=kind,path=i+'.json')]))
        inert('base',layers.RASTER)
        ids = [z[k] for k in ('render_request','prop_raster_requests','prop_render_work',
                               'prop_layer_scope')]+['base']
        def extend(chosen):
            q = dict(id='ledger',mode=ledger.MODE,needs=chosen,inputs=chosen,
                     params=dict(output_id='ledger'))
            return DG.extend(p,[q],self.home)['project']['stages'][-1]
        self.assertEqual(extend(ids)['inputs'],ids)
        for i in ids:
            with self.subTest(i=i),self.assertRaises(ValueError):
                extend([j for j in ids if j!=i])
        inert('copy',T.P.PR.ORDINARY_RAW)
        self.assertEqual(extend(ids[:2]+['base','copy'])['inputs'],ids[:2]+['base','copy'])
        with self.assertRaises(ValueError):
            extend(ids+['copy'])
        with self.assertRaises(ValueError):
            extend(ids[:2]+['base','prop','layout'])

    def test_exact_empty_registered_clock(self):
        z = self.z
        pins = {o['id']:dict(id=o['id'],kind=o['kind'],version=1,fp='a'*64,sha256=PC.digest(o))
                for st in self.doc['stages'] for o in st['makes']}
        refs = dict(request=pins[z['render_request']],layout=pins['layout'],physics=pins['prop'],
                    stage=pins['stage'],tracks=pins['tracks'],motion=pins['motion'],camera=pins['camera'],
                    picture=pins['picture'],xsheet=pins['sheet'],art=[])
        work = dict(format=T.P.PW.RULES,authority='SOURCE_BOUND_NUMERIC_PROP_WORK_NO_RASTER',
                    inputs=refs,holds=[],production_release=False,all_numeric_orders_known=True,
                    prop_role_roster=[],rows=[])
        frames = [f for rows in T.FR.clocks(self.scene).values() for f in rows]
        q = dict(request=refs['request'],work=pins[z['prop_render_work']])
        layer = dict(q,format=T.P.LS.RULES,authority='PROP_LAYER_WORK_SCOPE_ONLY_NO_PIXEL_OR_RELEASE_APPROVAL',
                     production_release=False,frames=[dict(f,units=[],holds=[]) for f in frames])
        raster = dict(format=T.P.PR.RULES,profile=T.P.PR.request_profile(self.doc),production_release=False,provider_authorized=False,
                      authority='PROP_RASTER_REQUESTS_ONLY_NO_MEDIA_RENDER_OR_READBACK_APPROVAL',
                      inputs=dict(q,layer_scope=pins[z['prop_layer_scope']]),declarations=[],
                      frames=[dict(clock=f,ordinary_holds=[],props=[],ordinary_deferred_auxiliary=[],
                               base_order=['background'],ordinary_numeric_order=['background']) for f in frames])
        docs = [work,layer,raster]
        def check(d):
            T.coverage(self.doc,self.scene,z,[],pins,d)
        check(docs)
        for fault in ('foreign','missing','hold','reorder','stale'):
            d = deepcopy(docs)
            if fault=='foreign':d[2]['declarations'].append('missing')
            if fault=='missing':d[1]['frames'].pop()
            if fault=='hold':d[2]['frames'][0]['ordinary_holds'].append('unknown')
            if fault=='reorder':d[2]['frames'].reverse()
            if fault=='stale':d[0]['inputs']['physics']['version'] += 1
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                check(d)


if __name__=='__main__':
    unittest.main(verbosity=2)
