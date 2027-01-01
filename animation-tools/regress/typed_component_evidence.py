"""Whole-cast C3 requests in an inert CLI graph. No private data or execution."""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_component_transport as F
from studio import typed_component_evidence as E

T,TA,PC,entry = E.TCT,E.TA,E.PC,F.F.entry


def fixture(test):
    p,h,s,*metadata = F.fixture(test)
    result = T.continuation(p,h,s,*metadata)
    doc = result['project']
    return doc,h,TA.runtime_scope(doc,h),*metadata


def projected(test):
    cls = type(test)
    if '_projection' not in vars(cls):
        p,h,s,*metadata = fixture(test)
        before = deepcopy((p,s))
        result = E.continuation(p,h,s,*metadata,limit=len(E.KINDS))
        test.assertEqual(before,(p,s))
        cls._projection = (p,h,s,metadata,result)
        cls.addClassCleanup(delattr,cls,'_projection')
    return deepcopy(cls._projection)


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare
    next_metadata = F.Tests.next_metadata
    compose = F.Tests.compose
    prepared = F.Tests.prepared

    def test_ordinary_composition_and_hold(self):
        p,h,s,metadata,result = projected(self)
        self.assertFalse(any(result[k] for k in ('can_execute','actual_source_grant_verified',
                           'provider_authorized','production_release','media_authorized','release_authorized')))
        self.assertEqual(len(s['cast']),2)
        doc = result['project']
        self.assertEqual(doc['stages'][:len(p['stages'])],p['stages'])
        self.assertEqual(len(result['requests']),len(E.KINDS)*len(s['cast']))
        self.assertFalse(any(TA.RUN.media_stage(st) for st in doc['stages'][len(p['stages']):]))
        a = entry.ref(h,'transport.json',p)
        b = entry.ref(h,'evidence-requests.json',dict(format=TA.DG.RULES,requests=result['requests']))
        target = h/'actor-evidence.json'
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as err:
            rc = entry.APP.main(['compose','--project',a['path'],'--project-sha256',a['sha256'],
                                 '--requests',b['path'],'--requests-sha256',b['sha256'],'--output',str(target)])
        self.assertEqual(rc,0,err.getvalue())
        self.assertEqual(PC.strict(target.read_bytes()),doc)
        pending = self.next_metadata(h,p,s)
        held, = [r for r in pending['roles'] if r['role']=='component-tool-'+E.PA.KINDS[0]]
        self.assertEqual(held['blocker'],'SIGNED_ACTOR_CONTINUATION_REQUIRED')
        self.assertFalse(held.get('proposals') or held.get('proposal') or held['provider_authorized'])
        with self.assertRaises(ValueError):
            E.checked(None,p,h,s,[],{})
        self.assertFalse(list(h.rglob('*.png')))

    def test_exact_actor_parents_and_resume(self):
        p,h,s,metadata,result = projected(self)
        doc = result['project']
        scope = TA.runtime_scope(doc,h)
        self.assertEqual(s['bindings'],scope['bindings'])
        self.assertNotIn('plan',scope['bindings'])
        self.assertTrue({q['id'] for q in result['requests']}<=set(scope['auxiliary']))
        by = E.TR._graph(doc,h)[0]
        stages = result['actor_stages']
        def one(k):
            sid, = stages[k]
            return sid
        names = [T.ROLE+w for w in s['cast']]
        for k in E.PA.KINDS:
            ids = stages['component-tool-'+k]
            self.assertEqual([by[i]['inputs'] for i in ids],[[one(n)] for n in names])
        for name in names:
            rid = one(name)
            who = name.removeprefix(T.ROLE)
            job = one(T.TC.BATCH+who)
            ex,_,ready = map(one,E.RD.roles(name))
            aid = one('component-authorization@'+who)
            start = one('component-started@'+who)
            content,term = map(one,E.PT.roles(name))
            record,source,charge,settlement = map(one,E.PBS.roles(name))
            self.assertEqual(by[aid]['inputs'],[job,rid,one('component-budget@'+who),
                one('component-preflight@'+who),ready,one('component-ledger@'+who)])
            self.assertEqual(by[start]['inputs'],[aid,ex])
            self.assertEqual(by[content]['inputs'],[aid,job])
            self.assertEqual(by[term]['inputs'],[aid,content])
            for i in (content,term):
                self.assertEqual(by[i]['guard_inputs'],[start])
            self.assertEqual(by[record]['guard_inputs'],[term])
            self.assertEqual(by[source]['inputs'],[aid,rid,record])
            self.assertEqual(by[charge]['inputs'],[aid,term,source])
            self.assertEqual(by[settlement]['inputs'],[aid,term,charge,content])
            self.assertEqual(len({by[i]['makes'][0]['request_id'] for i in
                             (ex,ready,aid,start,content,term,record,source,charge,settlement)}),1)
        resumed = E.continuation(doc,h,scope,*metadata)
        self.assertEqual((resumed['project'],resumed['requests']),(doc,[]))
        partial = dict(doc,stages=doc['stages'][:-len(names)])
        resumed = E.continuation(partial,h,TA.runtime_scope(partial,h),*metadata)
        self.assertEqual(resumed['requests'],result['requests'][-len(names):])
        self.assertEqual(doc,resumed['project'])

    def test_cross_actor_and_incomplete_evidence(self):
        p,h,s,metadata,result = projected(self)
        for fault in ('partial','swapped','start','terminal','billing','retry','duplicate','draft'):
            with self.subTest(fault=fault),self.assertRaises((ValueError,KeyError,TA.RUN.Invalid)):
                doc = deepcopy(result['project'])
                first = len(p['stages'])
                added = doc['stages'][first:]
                def pair(kind):
                    left,right = [s for s in added if s['makes'][0]['kind']==kind]
                    return left,right
                if fault=='partial':
                    doc['stages'].pop()
                elif fault=='swapped':
                    a,b = pair(E.PA.KINDS[0])
                    a['needs'],a['inputs'] = b['needs'],b['inputs']
                elif fault=='start':
                    a,b = pair(E.RT.KIND)
                    a['needs'][1],a['inputs'][1] = b['needs'][1],b['inputs'][1]
                elif fault in ('terminal','billing'):
                    a,b = pair(E.PT.TERMINAL if fault=='terminal' else E.PBS.RECORD)
                    a['needs'][-1],a['guard_inputs'] = b['needs'][-1],b['guard_inputs']
                elif fault=='retry':
                    pair(E.RT.KIND)[0]['retries']=1
                elif fault=='duplicate':
                    a,b = pair(E.PBS.SETTLEMENT)
                    a['makes'][0]['request_role'] = b['makes'][0]['request_role']
                else:
                    pair(E.AE.KIND)[0]['diagnostic']=True
                scope = TA.runtime_scope(doc,h)
                E.continuation(doc,h,scope,*metadata)


if __name__=='__main__':
    unittest.main()
