"""C3 transport declarations over inert metadata from the real typed entry.

The two actor fixture uses text-only non-executable tool pins. There are no
signatures, calls, assets, reservations, approvals or authority substitutes.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_component_requests as F
from studio import typed_component_transport as T

PC,TD,TA,TC,PRQ = T.PC,T.TD,T.TA,T.TC,T.PRQ


def fixture(test):
    p,h,s,*evidence = F.fixture(test)
    early = T.continuation(p,h,s,*evidence)
    test.assertEqual({q['mode'] for q in early['requests']},{'design-art-jobs'})
    doc = early['project']
    return doc,h,TA.runtime_scope(doc,h),*evidence


def inert_batch(project,h,request,pins,state):
    """Only enough job metadata to test coverage and subject checks."""
    graph = TC.TR._graph(project,h)
    who = request['params']['role'].removeprefix(T.ROLE)
    subject = TD._cast(project)[who]['subject']
    rows = []
    for role in ('component-a','component-b'):
        row = dict(subject=dict(kind='character',canonical_entity=subject['canonical_entity'],
                                actor=subject['asset_actor']),role=role,side='C',state=state,
                   independent_component_art=True,disposition=TC.CJ.DISPOSITION)
        rows.append(dict(row,id=T.DD.AD.digest(row)))
    from studio import typed_component_inputs as TCI
    job,*selected = request['inputs']
    ids = selected[:-len(TD.TOOLS)]
    doc = dict(format=T.DD.FORMAT,version=T.DD.RULES,provider_authorized=False,production_release=False,
               authority=TC.CJ.AUTHORITY,art_approved=False,
               jobs=sorted(rows,key=lambda j:j['id']),intent=pins[ids[3]],work_order=pins[ids[2]],
               references=[pins[i] for i in sorted(TCI.references(graph[0],graph[0][job]))],
               component_basis=dict(state=state,sheet=pins[ids[0]],skeleton=pins[ids[1]],
                                    candidate_recipe=pins[ids[2]],source_record=pins[TC.SAS.SOURCE],
                                    original_intent=TA.A.auth(pins[TC.SI.MODE])))
    doc['jobs_sha256'] = PC.digest(doc)
    current = deepcopy(pins)
    for sid in [job,*(TD.PTI.ROOTS[t] for t in TD.TOOLS)]:
        o, = graph[1][sid]
        digest = o['hash'] if sid!=job else PC.sha(TA.W.canon(doc)+b'\n')
        current[o['id']] = dict(id=o['id'],kind=o['kind'],fp=PC.digest(sid),version=1,sha256=digest)
    return doc,[row['id'] for row in doc['jobs']],current


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare
    next_metadata = F.Tests.next_metadata
    compose = F.Tests.compose
    prepared = F.Tests.prepared

    def test_current_actor_requests(self):
        p,h,s,*evidence = fixture(self)
        before = deepcopy((p,s))
        plan = T.continuation(p,h,s,*evidence)
        self.assertEqual(before,(p,s))
        self.assertFalse(any(plan[k] for k in ('can_execute','actual_source_grant_verified',
                          'provider_authorized','production_release','media_authorized','release_authorized')))
        self.assertEqual(len(s['cast']),2)
        self.assertEqual([q['params']['role'] for q in plan['requests']],[T.ROLE+w for w in s['cast']])
        doc = plan['project']
        graph = TC.TR._graph(doc,h)
        by,out = graph[:2]
        self.assertEqual(doc['stages'][:-2],p['stages'])
        def original(key):
            i, = s['bindings'][key]
            return out[i][0]['id']
        for who,q in zip(s['cast'],plan['requests']):
            sid, = plan['actor_stages'][T.ROLE+who]
            job, = plan['actor_stages'][TC.BATCH+who]
            st = by[sid]
            self.assertEqual(st['inputs'],[job,*by[job]['inputs'],*(original(k+'-input') for k in TD.TOOLS)])
            self.assertEqual(st['guard_inputs'],sorted(original(k) for k in TD.TOOLS))
            self.assertEqual(st['makes'],[PRQ.declaration(**q['params'])])
            self.assertTrue(PRQ.validate_inputs(st,by,graph[4][sid],h))
            self.assertFalse(TA.RUN.media_stage(st))
        scope = TA.runtime_scope(doc,h)
        self.assertEqual(scope['bindings'],s['bindings'])
        self.assertNotIn('plan',scope['bindings'])
        resumed = T.continuation(doc,h,scope,*evidence)
        self.assertEqual((resumed['requests'],resumed['project']),([],doc))
        partial = deepcopy(doc)
        partial['stages'].pop()
        last = T.continuation(partial,h,TA.runtime_scope(partial,h),*evidence)
        self.assertEqual((last['requests'],last['project']),(plan['requests'][1:],doc))
        with self.assertRaises(ValueError):
            T.checked(None,p,h,s,[],{})

    def test_foreign_or_stale_declarations(self):
        p,h,s,*evidence = fixture(self)
        plan = T.continuation(p,h,s,*evidence)
        for fault in ('actor','intent','proof','source','substitute','renamed','tool','stale','duplicate'):
            with self.subTest(fault=fault),self.assertRaises((ValueError,KeyError,TA.RUN.Invalid)):
                d = deepcopy(plan['project'])
                a,b = d['stages'][-2:]
                if fault=='actor':
                    a['makes'][0]['role']=b['makes'][0]['role']
                if fault=='intent':
                    a['needs'][4],a['inputs'][4]=b['needs'][4],b['inputs'][4]
                if fault=='proof':
                    a['guard_inputs'].pop()
                if fault=='source':
                    a['inputs'][6]=a['inputs'][4]
                if fault=='substitute':
                    a['inputs'][-1],a['guard_inputs'][0]=a['guard_inputs'][0],a['inputs'][-1]
                if fault=='renamed':
                    a['id']='other-actor'
                if fault=='tool':
                    a['inputs'][-1],a['inputs'][-2]=a['inputs'][-2],a['inputs'][-1]
                if fault=='duplicate':
                    d['stages'].append(deepcopy(a))
                scope = s if fault=='stale' else TA.runtime_scope(d,h)
                T.continuation(d,h,scope,*evidence)

    def test_exact_job_coverage(self):
        p,h,s,jobs,pack,pins,recipes = fixture(self)
        plan = T.continuation(p,h,s,jobs,pack,pins,recipes)
        q,other = plan['requests']
        who = s['cast'][0]
        role = q['params']['role']
        doc,units,current = inert_batch(p,h,q,pins,recipes[who]['state'])
        selected = q['inputs']
        T.complete(role,p,doc,units,selected,current)
        # Fresh hashes cannot turn a boolean into an integer artifact version.
        for group,k in (('component_basis','sheet'),('component_basis','original_intent'),('references',0)):
            bad = deepcopy(doc)
            bad[group][k]['version'] = True
            bad['jobs_sha256'] = PC.digest({k:v for k,v in bad.items() if k!='jobs_sha256'})
            now = deepcopy(current)
            now[selected[0]]['sha256'] = PC.sha(TA.W.canon(bad)+b'\n')
            with self.subTest(group=group,key=k),self.assertRaises(ValueError):
                T.complete(role,p,bad,units,selected,now)
        for fault in ('missing','order','repeat','actor','source','intent','view','tool','job','missing-tool'):
            with self.subTest(fault=fault),self.assertRaises((ValueError,KeyError)):
                ask = list(units)
                now = deepcopy(current)
                identity = role
                if fault=='missing':
                    ask.pop()
                elif fault=='order':
                    ask.reverse()
                elif fault=='repeat':
                    ask.append(ask[-1])
                elif fault=='actor':
                    identity = other['params']['role']
                elif fault=='missing-tool':
                    del now[selected[-1]]
                elif fault=='view':
                    now[selected[8]]['version']+=1
                else:
                    i = {'source':6,'intent':4,'tool':-2,'job':0}[fault]
                    now[selected[i]]['sha256']=PC.digest('foreign')
                T.complete(identity,p,doc,ask,selected,now)


if __name__=='__main__':
    unittest.main()
