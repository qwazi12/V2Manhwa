"""One source scene, all export ticks, explicitly inert drawing declarations.

The one absent test part is only a topology stand-in. It is not evidence of
absence, returned art, approved layout, production work or a usable plate.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_cels as B, typed_single_state as S, typed_cel_returns as J
from studio import typed_composite_requests as T

C,R,P,DG,G = T.C,T.R,T.P,T.R.DG,S.G


def standins(graph,scene,jid):
    """Produce disposable JSON jobs for one absent part on the actual shot grid."""
    _,sample,_ = J.fixture()
    numeric = P.numeric_view(sample)
    actor, = scene['actors']
    selected = [J.F.pin(i,o['kind']) for i,(_,o) in graph[4][jid].items()]
    guards = [J.F.pin(i,o['kind']) for i,(_,o) in graph[5][jid].items()]
    kinds = {p['kind']:p for p in selected}
    numeric.update(inputs={k:kinds[v] for k,v in P.CEL.ROLES.items()},shots=kinds['shot-plan'],
                   painter_model=kinds['data'],packs={actor:kinds['asset-pack']})
    part = dict(numeric['jobs'][0],actor=actor,design=numeric['packs'][actor],
                painter_model=numeric['painter_model'])
    ticks = {}
    for row in T.DS.frame_scopes(scene):
        for tick in range(row['start'],row['stop'],row['step']):
            ticks.setdefault(tick,[]).append(dict(rate=str(row['fps']),shot=row['shot'],
                                                   i=tick,frame=tick//row['step']))
    numeric['jobs'] = []
    for tick,uses in sorted(ticks.items()):
        j = dict(part,i=tick,shot=uses[0]['shot'],uses=uses)
        j['id'] = P.digest({k:v for k,v in j.items() if k not in ('id','uses')})
        numeric['jobs'].append(j)
    picture = dict(actors={actor:dict(parts=[dict(id=part['layer'],name=part['part'],side=part['side'])])})
    jobs = P.recipe(numeric,selected,guards)
    return jobs,picture


def fixture(test):
    h,p,scope,orders,batches = B.fixture(test)
    h,p,scope,orders = S.fixture(test,(h,p,scope,orders))
    p,requests,holds = T.ST.global_batch(p,h,G(p,h),scope,orders)
    test.assertFalse(holds)
    test.assertEqual([q['mode'] for q in requests],[T.ST.GLOBAL])
    p,requests,_ = C.batch(p,h,G(p,h),S.W.repin(p,scope),orders,batches)
    test.assertEqual([q['mode'] for q in requests],[C.INTENT,'jobs'])
    jid = requests[-1]['id']
    scene, = orders['scenes']
    jobs,picture = standins(G(p,h),scene,jid)
    numeric = R.coverage(scene,jobs,picture)
    blank = []
    for n,j in enumerate(numeric['jobs']):
        sid = 'inert-blank-'+str(n)
        blank.append(dict(id=sid,mode=R.CD.TRANSPARENT,needs=[jid],inputs=[jid],
                          params=dict(output_id=sid,job=j)))
    p = DG.extend(p,blank,h)['project']
    for mode in (R.IO.SEQ,'returns'):
        graph = G(p,h)
        request = R.next_request(graph,scene,R.selection(graph,jid,numeric))
        test.assertEqual(request['mode'],mode)
        p = DG.extend(p,[request],h)['project']
    return h,p,S.W.repin(p,scope),orders,batches,jobs,picture


class Tests(unittest.TestCase):
    def test_environment_orders_require_complete_current_scope(self):
        h,p,scope,orders,batches,jobs,picture = fixture(self)
        def propose(doc,drawings=jobs):
            return T.batch(doc,h,G(doc,h),S.W.repin(doc,scope),orders,batches,drawings,picture)
        doc,requests,holds = propose(p)
        self.assertEqual([q['mode'] for q in requests],list(T.MODES.values()))
        self.assertEqual(doc['stages'][:-4],p['stages'])
        self.assertTrue(any('reviewer' in hold['reason'] for hold in holds))
        stages = doc['stages'][-4:]
        graph = G(doc,h)
        row, = scope[C.TP.FIELD]
        local = [row[k] for k in ('plan','stage','motion','camera')]
        self.assertEqual(stages[0]['inputs'][2:6],local)
        self.assertEqual(stages[0]['inputs'][1],T.SA.SOURCE)
        self.assertEqual(stages[1]['inputs'],[stages[0]['id']])
        self.assertEqual(stages[2]['inputs'][-2:],[stages[0]['id'],stages[1]['id']])
        self.assertEqual(stages[3]['inputs'][0],stages[2]['id'])
        self.assertEqual(stages[3]['inputs'][-1],stages[1]['id'])
        self.assertTrue(all(not graph[5][st['id']] and not st.get('diagnostic') for st in stages))
        ref = S.F.ref(h,'inert-layout-graph.json',doc)
        loaded,*_ = T.RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
        self.assertEqual(propose(loaded),(doc,[],holds))
        current = S.W.repin(doc,scope)
        saved,extra,held = T.after_returns(None,doc,h,ref['sha256'],[],graph,current,orders,batches)
        self.assertEqual((saved,extra),(doc,[]))
        self.assertIn('signed',held[0]['reason'])

        stale = deepcopy(jobs)
        stale['inputs']['plan']['id'] = 'stale-picture'
        with self.assertRaises(ValueError):
            propose(p,stale)
        with self.assertRaises(ValueError):
            propose(dict(p,stages=p['stages'][:-1]))
        for fault in ('design','stale-output','missing-result'):
            bad = deepcopy(doc)
            req,result,layout,work = bad['stages'][-4:]
            if fault=='design':
                sid, = scope['bindings']['character-source-context']
                req['needs'][1] = sid
                req['inputs'][1] = graph[1][sid][0]['id']
            elif fault=='stale-output':
                work['makes'][0]['path'] = 'stale.json'
            else:
                layout['inputs'].pop()
                layout['needs'].pop()
            with self.subTest(fault=fault),self.assertRaises((ValueError,T.RUN.Invalid)):
                propose(bad)


if __name__=='__main__':
    unittest.main(verbosity=2)
