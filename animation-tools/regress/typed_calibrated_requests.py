"""Declaration shapes only. Source paths are unused labels, no files or approvals."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_receiver as B
from regress.typed_single_render_request import graph
from studio import typed_calibrated_requests as T

PC,CA,R = T.PC,T.CA,B.T


def fixture(home):
    p,a = B.fixture(home)
    # Preserve the signed route's required order, without authorizing any
    # observations. Only graph declarations are supplied to the pure planner.
    for _ in range(2):
        g = graph(p,home)
        groups,bound,_,_ = R._orders(g,**a)
        p,_,_ = R._replay(p,home,g,groups,bound)
    z,scene,pins = a['z'],a['scene'],a['pins']
    targets,_ = T.S._targets(scene,a['groups'],a['designs'],a['F'])
    _,actors,parts,_ = R._parts(a['F'],a['specs'],targets)
    scopes = {}
    for n,(key,(raster,cel)) in enumerate(sorted(parts.items())):
        fps,shot,tick,layer = key
        parents = [z['render_request'],a['package'],raster,cel,z['picture'],z['camera'],
                   z['packs'][0],z['background_layout']]
        for view in ('test-a','test-b'):
            sid = 'inert-'+str(n)+view
            file = str(home/(sid+'.png'))
            stage = dict(id=sid,files=[file],department='quality',kind=CA.DELIVERY,
                         assets={file:{'sha256':PC.digest(sid),'is':'inert declaration only'}})
            p['stages'].insert(0,stage)
            o, = PC.source_outputs(stage,home,R.RUN.PL.POLICY,ROOT)
            i = o['id']
            pins[i] = dict(id=i,kind=CA.DELIVERY,version=1,fp=PC.digest(i),sha256=o['hash'])
            scopes[i] = dict(scene=scene['scene'],source_plan_sha256=scene['source_plan_sha256'],
                             actor=actors[layer],fps=fps,shot=shot,i=tick,logical=layer,view=view,
                             inputs=[pins[j] for j in parents],delivery=pins[i])
    return p,dict(scene=scene,profile=a['profile'],z=z,package=a['package'],parts=parts,
                  actors=actors,scopes=scopes,pins=pins)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.home = Path(temp.name).resolve()
        cls.doc,cls.args = fixture(cls.home)

    def propose(self,p,**changes):
        g = graph(p,self.home)
        roots,installed = T._inventory(g)
        groups,bound = T._batches(g,roots=roots,**(self.args|changes))
        return T._replay(p,self.home,g,installed,groups,bound)

    def test_pairs_and_replay(self):
        p = self.doc
        n = len(self.args['parts'])
        self.assertEqual({key[0] for key in self.args['parts']},{24,48,60})
        for first,second,count in ((CA.CAMERA_REQUEST,CA.JOB,2*n),
                                    (CA.VIEW_REQUEST,CA.VIEW,2*n),(CA.REF_REQUEST,CA.REF,n)):
            p,requests = self.propose(p)
            self.assertEqual([q['mode'] for q in requests],[first,second]*count)
            for a,b in zip(requests[::2],requests[1::2]):
                self.assertEqual(b['inputs'],[*a['inputs'],a['id']])
                self.assertEqual(b['params'],dict(a['params'],output_id=b['id']))
                if first==CA.REF_REQUEST:
                    self.assertEqual(len(a['inputs']),8)
                if first==CA.VIEW_REQUEST:
                    d = self.args['scopes'][a['inputs'][1]]
                    self.assertTrue(all(v==d[k] for k,v in a['params'].items() if k!='output_id'))
        self.assertEqual(self.propose(p),(p,[]))
        a = self.args
        self.assertEqual(set(R._references(graph(p,self.home),a['parts'],a['z'],a['package'])),
                         set(a['parts']))
        self.assertFalse(list(self.home.glob('*.png')))

    def test_no_missing_stale_invented_or_aliased_view(self):
        for fault in ('missing','rate','bool_tick','actor','scene','source','stale','delivery','view','part','pack'):
            scopes = deepcopy(self.args['scopes'])
            x,y = list(scopes)[:2]
            d = scopes[x]
            if fault=='missing':del scopes[x]
            if fault=='rate':d['fps']=60
            if fault=='bool_tick':d['i']=False
            if fault=='actor':d['actor']='other'
            if fault=='scene':d['scene']='foreign'
            if fault=='source':d['source_plan_sha256']='0'*64
            if fault=='stale':d['inputs'][3]['version']+=1
            if fault=='delivery':d['delivery']=scopes[y]['delivery']
            if fault=='view':d['view']=scopes[y]['view']
            if fault=='part':d['logical']='wrong'
            if fault=='pack':d['inputs'][6]=d['inputs'][5]
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                self.propose(self.doc,scopes=scopes)

    def test_no_hidden_or_changed_declarations(self):
        p,_ = self.propose(self.doc)
        p,_ = self.propose(p)
        for fault in ('partial','wrong_delivery','clock','repeated'):
            bad = deepcopy(p)
            stages = bad['stages']
            if fault=='partial':stages.pop()
            if fault=='clock':stages[-1]['makes'][0]['frames']=[700,700]
            if fault=='wrong_delivery':
                for a,b in ((-1,-3),(-2,-4)):
                    for k in ('inputs','needs'):
                        stages[a][k][1],stages[b][k][1] = stages[b][k][1],stages[a][k][1]
            if fault=='repeated':
                for s in stages[:2]:
                    s['assets'][s['files'][0]]['sha256']='1'*64
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                self.propose(bad)

    def test_no_unsigned_successor(self):
        g = graph(self.doc,self.home)
        a = self.args
        with self.assertRaises(T.C.A.MA.Refused):
            T.current(None,self.doc,self.home,PC.digest(self.doc),[],g,{},a['scene'],a['profile'],
                      a['z'],a['package'],a['parts'],a['actors'],[],{})


if __name__=='__main__':
    unittest.main(verbosity=2)
