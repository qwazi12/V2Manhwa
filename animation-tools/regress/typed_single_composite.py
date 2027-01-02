"""One source scene, all export ticks, explicitly inert drawing declarations.

The one absent test part is only a topology stand-in. It is not evidence of
absence, returned art, approved layout, production work or a usable plate.
"""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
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
    p,blank,numeric = R.blank_batch(p,h,G(p,h),scene,jid,jobs,picture)
    test.assertEqual([q['params']['job']['id'] for q in blank],[j['id'] for j in jobs['jobs']])
    test.assertTrue(all(q['mode']==R.CD.TRANSPARENT and q['needs']==q['inputs']==[jid]
                        and q['id']=='blank-'+q['params']['job']['id'][:40] for q in blank))
    for mode in (R.IO.SEQ,'returns'):
        graph = G(p,h)
        request = R.next_request(graph,scene,R.selection(graph,jid,numeric))
        test.assertEqual(request['mode'],mode)
        p = DG.extend(p,[request],h)['project']
    return h,p,S.W.repin(p,scope),orders,batches,jobs,picture


class Tests(unittest.TestCase):
    def check_blanks(self,h,p,scope,orders,batches,jobs,picture):
        scene, = orders['scenes']
        by,out,*_ = G(p,h)
        jid, = [s for s,items in out.items() if any(o['kind']==P.JOB_KIND for o in items)]
        first = list(by).index(jid)+1
        base = dict(p,stages=p['stages'][:first])
        blanks = dict(p,stages=p['stages'][:-2])
        def propose(doc,drawings=jobs):
            return R.blank_batch(doc,h,G(doc,h),scene,jid,drawings,picture)
        self.assertEqual(propose(blanks)[:2],(blanks,[]))
        self.assertEqual(propose(p)[:2],(p,[]))
        saved,extra,held = R.after_jobs(None,base,h,R.PC.digest(base),[],G(base,h),
                                        S.W.repin(base,scope),orders,batches)
        self.assertEqual((saved,extra),(base,[]))
        self.assertIn('signed',held[0]['reason'])
        # Mere declarations without a current in-process witness cannot
        # authorize either a transparent worker or a return sequence.
        cel = blanks['stages'][-1]['id']
        empty = SimpleNamespace(path=h/'no-witness.json',d=dict(artifacts={
            jid:J.F.pin(jid,P.JOB_KIND),cel:J.F.pin(cel,P.CEL_KIND)}))
        for i,gate,rule in ((jid,'cel-jobs','PCR-01'),(cel,'visual-art','CELV-01')):
            with self.assertRaisesRegex(ValueError,'current drawing evidence'):
                R._witness(empty,i,gate,rule)
        for fault in ('wrong-parent','swap','missing','stale','guard','duplicate'):
            bad = deepcopy(blanks)
            stages = bad['stages']
            if fault=='wrong-parent':
                stages[-1]['needs'] = stages[-1]['inputs'] = [stages[first-2]['id']]
            elif fault=='swap':
                stages[-2],stages[-1] = stages[-1],stages[-2]
            elif fault=='missing':
                stages.pop()
            elif fault=='stale':
                stages[-1]['makes'][0]['frames'] = [0,1]
            elif fault=='guard':
                stages[first-1]['guard_inputs'].pop()
            else:
                stages.append(deepcopy(stages[-1]))
            with self.subTest(fault=fault),self.assertRaises((ValueError,T.RUN.Invalid)):
                propose(bad)

        refs = dict(parents=jobs['selected_inputs'],guard_parents=jobs['guard_inputs'])
        records = {v['id']:v for pins in refs.values() for v in pins}
        R.job_inputs(jobs,refs,records)
        for key in refs:
            i = refs[key][0]['id']
            with self.assertRaises(ValueError):
                R.job_inputs(jobs,refs,{**records,i:dict(records[i],version=2)})
            with self.assertRaises(ValueError):
                R.job_inputs(jobs,{**refs,key:refs[key][1:]},records)

        # Even a single painted exposure prevents a blank-only return set.
        mixed = deepcopy(P.numeric_view(jobs))
        j = mixed['jobs'][0]
        j.update(state='visible',disposition=R.cel_work_orders.PAINT)
        j['id'] = P.digest({k:v for k,v in j.items() if k not in ('id','uses')})
        work = P.recipe(mixed,jobs['selected_inputs'],jobs['guard_inputs'])
        partial,requests,_ = propose(base,work)
        self.assertEqual([q['params']['job']['id'] for q in requests],
                         [b['id'] for b in mixed['jobs'][1:]])
        with self.assertRaises(ValueError):
            R.selection(G(partial,h),jid,mixed)
        with self.assertRaises(ValueError):
            propose(blanks,work)

    def test_environment_orders_require_complete_current_scope(self):
        h,p,scope,orders,batches,jobs,picture = fixture(self)
        self.check_blanks(h,p,scope,orders,batches,jobs,picture)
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
