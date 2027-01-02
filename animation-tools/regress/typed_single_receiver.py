"""Synthetic declarations only. No reference evidence, approvals, media or observers."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_shadow as B
from studio import typed_receiver_requests as T

PC,CA,DG = T.PC,T.CA,T.TW.DG


def fixture(home):
    doc,args = B.fixture(home)
    graph = B.B.F.graph(doc,home)
    requests,_ = T.S.shadow_requests(graph,**args)
    req, = requests
    i = args['package'] = req['id']
    args['pins'][i] = dict(id=i,kind=T.S.EP.E.KIND,version=1,fp='b'*64,sha256=PC.digest(req))
    return DG.extend(doc,requests,home)['project'],args


def with_reference_declarations(home,doc,args):
    """Inert topology, deliberately without a registered/signed measurement."""
    p = deepcopy(doc)
    z = args['z']
    raster, = [r for r in args['specs'] if r['recipe']['source']['kind']=='part']
    cel = raster['recipe']['source']['cel']['id']
    base = [z['render_request'],args['package'],raster['id'],cel,z['picture'],z['camera']]
    requests = []
    for n,u in enumerate(raster['uses']):
        clock = dict(fps=int(u['rate']),shot=u['shot'],i=u['i'],logical=u['layer'])
        views = []
        for view in ('a','b'):
            tag = str(n)+view
            parents = []
            for name,kind in [('job',CA.JOB),('delivery',CA.DELIVERY),('intention',CA.VIEW_REQUEST)]:
                sid = name+tag
                parents.append(sid)
                p['stages'].append(dict(id=sid,department='quality',needs=[],
                    run=['{py}','studio/project_factory.py','fixture'],
                    makes=[dict(id=sid,kind=kind,path=sid+'.json')]))
            i = 'view'+tag
            views.append(i)
            requests.append(dict(id=i,mode=CA.VIEW,inputs=parents,needs=parents,
                                 params=dict(output_id=i,view=view,**clock)))
        inputs = [*base,*views]
        for mode,tag in ((CA.REF_REQUEST,'ask'),(CA.REF,'ref')):
            i = tag+str(n)
            requests.append(dict(id=i,mode=mode,inputs=inputs,needs=inputs,
                                 params=dict(output_id=i,**clock)))
            inputs = [*inputs,i]
    return DG.extend(p,requests,home)['project']


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.doc,self.args = fixture(self.home)

    def propose(self,p):
        graph = B.B.F.graph(p,self.home)
        batches,bound,refs,holds = T._orders(graph,**self.args)
        doc,requests,_ = T._replay(p,self.home,graph,batches,bound)
        return doc,requests,refs,holds

    def test_receiver_all_rates_and_no_invented_viewpoint(self):
        raw,requests,refs,holds = self.propose(self.doc)
        expected = [(int(r),f['shot'],f['i']) for r,rows in T.S.ER.FR.clocks(self.args['scene']).items()
                    for f in rows]
        self.assertEqual(len(expected),11)
        self.assertEqual(refs,{})
        self.assertIn('calibrated actor references',holds[0]['reason'])
        self.assertEqual([r['mode'] for r in requests],[T.EV.RAW_KIND]*len(expected))
        self.assertEqual([T._key(s['makes'][0]) for s in raw['stages'][-len(expected):]],
                         [(*clock,T.EV.BACKGROUND) for clock in sorted(expected)])
        for r in requests:
            self.assertEqual(r['inputs'],[self.args['z']['render_request'],self.args['package']])
        second,measurements,_,_ = self.propose(raw)
        self.assertEqual(len(measurements),2*len(expected))
        for r,a,b in zip(requests,measurements[::2],measurements[1::2]):
            self.assertEqual((a['mode'],b['mode']),(T.MR.KIND,T.EV.OBS_KIND))
            self.assertEqual(a['inputs'],[*r['inputs'],r['id']])
            self.assertEqual(b['inputs'],[*a['inputs'],a['id']])
        replay,pending,_,still = self.propose(second)
        self.assertEqual((replay,pending,still),(second,[],holds))

    def test_package_pin_and_exact_source_selection_required(self):
        i = self.args['package']
        bad = deepcopy(self.doc)
        bad['stages'][-1]['inputs'].reverse()
        with self.assertRaises(ValueError):
            self.propose(bad)
        self.args['pins'].pop(i)
        with self.assertRaises(ValueError):
            self.propose(self.doc)

    def test_unsigned_no_progress_no_missing_prior_hold(self):
        a = self.args
        p = self.doc
        graph = B.B.F.graph(p,self.home)
        prior = [dict(scope='local',reason='Source-shadow instrument unavailable')]
        result,qs,holds = T.after_package(None,p,self.home,PC.digest(p),[],graph,{},None,a['roles'],
            a['z'],a['F'],a['specs'],a['groups'],a['designs'],[],a['pins'],a['package'],prior)
        self.assertEqual((result,qs,holds[:1]),(p,[],prior))
        self.assertIn('signed',holds[-1]['reason'])

    def test_measurements_select_the_same_calibrated_reference_and_coverage(self):
        p = with_reference_declarations(self.home,self.doc,self.args)
        first,qs,refs,holds = self.propose(p)
        self.assertEqual((len(refs),holds),(11,[]))
        cover = [q for q in qs if q['mode']==T.N.COVER]
        self.assertEqual(len(cover),11)
        second,next_q,_,_ = self.propose(first)
        depth = [q for q in next_q if q['mode']==T.N.DEPTH]
        self.assertEqual(len(depth),11)
        for c,d in zip(cover,depth):
            o = c['params']
            key = o['fps'],o['shot'],o['i'],o['logical']
            self.assertEqual(c['inputs'][4],refs[key])
            self.assertEqual(d['inputs'][:-1],[*c['inputs'][:2],c['id'],self.args['package'],refs[key]])
        self.assertEqual(self.propose(second)[1],[])

    def test_changed_rate_or_consumer_and_unpaired_requests_are_refused(self):
        raw = self.propose(self.doc)[0]
        full = self.propose(raw)[0]
        for fault in ('raw','unpaired','consumer','rate','duplicate'):
            p = deepcopy(full)
            stages = p['stages']
            if fault=='raw':
                next(x for x in stages if 'run' in x and
                     x['makes'][0]['kind']==T.EV.RAW_KIND)['makes'][0]['logical']='foreign'
            elif fault=='unpaired':
                stages.pop()
            elif fault=='consumer':
                stages[-1]['inputs'][:2] = stages[-1]['inputs'][:2][::-1]
            elif fault=='rate':
                stages[-2]['makes'][0]['fps']=24
            else:
                stages[-1]['makes'][0]['id']='other'
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                self.propose(p)

    def test_duplicate_view_reference_and_foreign_clock(self):
        p = with_reference_declarations(self.home,self.doc,self.args)
        for fault in ('view','clock','pose'):
            bad = deepcopy(p)
            stages = {s['id']:s for s in bad['stages']}
            if fault=='view':
                stages['view0b']['makes'][0]['view']='a'
            elif fault=='clock':
                stages['ref0']['makes'][0]['frames']=[1,1]
            else:
                for i in ('ref0','ask0'):
                    s=stages[i]
                    s['inputs'][0],s['inputs'][1]=s['inputs'][1],s['inputs'][0]
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                self.propose(bad)


if __name__=='__main__':
    unittest.main(verbosity=2)
