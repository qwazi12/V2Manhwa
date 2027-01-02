"""Inert typed request topology and clocks only. No renderer or approvals."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_performance as F
from studio import typed_render_requests as T

PC,RP = T.PC,T.RP


def graph(p,home):
    return PC.project_structure(p,T.RUN.PL.POLICY,ROOT,home)


def fixture(home):
    p,row,scene = F.fixture(home)
    g = graph(p,home)
    perf,react = F.T._orders(g,row,scene,F.PROFILE,{'skeleton@actor':['rig']})
    doc = F.DG.extend(p,[perf,react],home)['project']
    def inert(i,kind,*parents):
        doc['stages'].append(dict(id=i,department='layout',needs=list(parents),
             run=['{py}','studio/project_factory.py','fixture'],
             makes=[dict(id=i,kind=kind,path=i+'.json')]))
    inert('pack','asset-pack')
    inert('binding','data','rig','pack')
    row['stages']['actor_binding'] = 'binding'
    inert('camera','camera','ordinary','stage','motion')
    row['camera'] = 'camera'
    row['stages']['camera'] = 'camera'
    inert('air','air-tracks','motion')
    inert('cuts','shot-plan','ordinary','stage','motion')
    inert('sheet','xsheet','motion','cuts','ordinary')
    inert('picture','picture-plan','motion','camera','sheet','rig')
    inert('sound','sound-plan','motion','cuts','rig')
    inert('expect','native-obligation-intent','ordinary','motion','sheet','picture','sound')
    inert('jobs',T.C.P.JOB_KIND,'motion','camera','sheet','picture','cuts','pack')
    inert('returns',T.C.P.RETURN_KIND,'jobs')
    common = ['ordinary','stage','motion','camera','tracks','air']
    inert('prop','prop-continuity-production',*common)
    inert('join','approved-native-state-join',*common,'prop')
    inert('views','background-requests','motion','camera','picture')
    inert('observed','background-observation','motion','camera','picture','views')
    roles = dict(background_observation='observed',background_requests='views',environment_props=[])
    return doc,row,scene,roles,perf['id'],react['id']


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.doc,self.row,self.scene,self.roles,self.perf,self.react = fixture(self.home)

    def offer(self,p):
        g = graph(p,self.home)
        q,guards = T.request(g,self.row,self.scene,F.PROFILE,self.roles,self.perf,self.react)
        return T.TW._replay(p,self.home,g,[q],[]),guards

    def test_current_selection_and_unsigned_hold(self):
        (p,requests,holds),guards = self.offer(self.doc)
        q, = requests
        self.assertEqual((q['mode'],holds),(RP.MODE,[]))
        self.assertEqual(q['inputs'],['motion','camera','sheet','picture','pack'])
        self.assertEqual(guards,['prop','returns','observed','join','expect',self.perf,self.react])
        self.assertEqual(p['stages'][-1]['guard_inputs'],sorted(guards))
        self.assertEqual(self.offer(p),((p,[],[]),guards))
        saved,pending,held = T.after_performance(None,p,self.home,PC.digest(p),[],graph(p,self.home),
                                                {},{},self.roles,self.perf,self.react)
        self.assertEqual((saved,pending),(p,[]))
        self.assertIn('signed',held[0]['reason'])

    def test_missing_guard_swapped_plan_and_foreign_background(self):
        (doc,_,_),guards = self.offer(self.doc)
        for g in guards:
            p = deepcopy(doc)
            stage = p['stages'][-1]
            stage['needs'].remove(g)
            stage['guard_inputs'].remove(g)
            with self.subTest(guard=g),self.assertRaises(ValueError):
                self.offer(p)
        for fault in ('background','substitute','duplicate','draft','foreign-plan'):
            p = deepcopy(doc)
            by = {s['id']:s for s in p['stages']}
            st = p['stages'][-1]
            if fault=='background':
                by['observed']['needs'].remove('picture')
            elif fault=='substitute':
                st['needs'][st['needs'].index(self.perf)] = F.T.ORIGINAL
                st['guard_inputs'][st['guard_inputs'].index(self.perf)] = F.T.ORIGINAL
            elif fault=='duplicate':
                p['stages'].append(dict(st,id='other',makes=[dict(id='other',kind=RP.KIND,path='other.json')]))
            elif fault=='draft':
                by['returns']['diagnostic'] = True
            else:
                by['sheet']['needs'][-1] = 'design'
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                self.offer(p)

    def test_exact_frame_clocks_and_current_pins(self):
        (doc,_,_),_ = self.offer(self.doc)
        ids = doc['stages'][-1]['inputs']
        kinds = ('motion','camera','xsheet','picture-plan','asset-pack')
        pins = {i:dict(id=i,kind=k,version=1,fp='b'*64,sha256=PC.digest(i)) for i,k in zip(ids,kinds)}
        def ref(i):
            pin = dict(pins[i])
            pin['fingerprint'] = pin.pop('fp')
            return pin
        rates = {}
        for r,step in ((24,10),(48,5),(60,4)):
            frames = [dict(n=t//step,i=t,shot='shot') for t in range(0,20,step)]
            rates[str(r)] = dict(fps=[r,1],frames_n=len(frames),frames=frames)
        q = dict(project=doc['name'],format=RP.RQ.FORMAT,version=RP.RQ.VERSION,rates=rates,
                 may=RP.RQ.MAY,may_not=RP.RQ.MAY_NOT,inputs=dict(movement=ref('motion'),
                 camera=ref('camera'),xsheet=ref('sheet'),layerplan=ref('picture'),designs=[ref('pack')]))
        T.coverage(self.scene,q,doc['name'],ids,pins)
        for r in rates:
            changed = deepcopy(q)
            changed['rates'][r]['frames'].reverse()
            with self.subTest(rate=r),self.assertRaises(ValueError):
                T.coverage(self.scene,changed,doc['name'],ids,pins)
        pins['pack']['version'] += 1
        with self.assertRaises(ValueError):
            T.coverage(self.scene,q,doc['name'],ids,pins)


if __name__=='__main__':
    unittest.main(verbosity=2)
