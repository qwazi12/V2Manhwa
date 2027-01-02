"""Inert one-scene drawing declarations. No dispatch, issuer, approval or worker."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import typed_painted_handoff as F
from studio import typed_cel_provider as T

E,PC,PTI,R = T.E,T.PC,T.PTI,T.R


def fixture(home):
    p,g,jobs,ids = F.fixture()
    jid = ids['job_set']
    p['stages'] = p['stages'][:list(g[0]).index(jid)+1]
    p.update(source={'origin':PTI.ORIGIN},character_order_scope={})
    scope = dict(source_mode='typed-text',character_mode='native-generated',audio_mode='wordless',
                 render_mode='ordinary-prop',rates=p['fps'],bindings={},
                 auxiliary=[st['id'] for st in p['stages']])
    for key in T.TOOLS:
        dept,kind = PTI.V.ROLES[key]
        sid = PTI.ROOTS[key]
        path = home/(key+'.json')
        raw = PC.canon(dict(inert=key))
        path.write_bytes(raw)
        f = str(path)
        p['stages'].append(dict(id=sid,kind=kind,department=dept,files=[f],
            assets={f:{'sha256':PC.sha(raw),'is':'exact caller-pinned '+key+'-input'}}))
        scope['bindings'][key+'-input'] = [sid]
    scope['project_sha256'] = PC.digest(p)
    req = PC.requirements('typed-text','wordless',['person'],p['fps'],
                           character_mode='native-generated',render_mode='ordinary-prop')
    return p,scope,req,jid,jobs


def inspect(p,home,scope,req,jid):
    g = E.TR._graph(p,home)
    bound = T.context(p,scope,req,g,home,scope['bindings'])
    proofs = T._tools(p,scope,req,g,home)
    E._validate(req,bound,g,home,scope)
    return T._next(p,home,g,scope,req,bound,jid,proofs,manifest=None),bound


class Tests(unittest.TestCase):
    def test_paint_scope(self):
        _,_,jobs,ids = F.fixture()
        jid = ids['job_set']
        paint = sorted(j['id'] for j in jobs['jobs'] if j['disposition']==R.cel_work_orders.PAINT)
        self.assertTrue(paint)
        self.assertEqual(T._paint(jobs,jid,paint),paint)
        for bad in (paint[:-1],paint+paint,[PC.digest('foreign')]):
            with self.assertRaises(ValueError):
                T._paint(jobs,jid,bad)
        stale = deepcopy(jobs)
        stale['jobs'][0]['i'] += 1
        with self.assertRaises(ValueError):
            T._paint(stale,jid,paint)

    def test_unsigned_declarations(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            p,scope,req,jid,jobs = fixture(home)
            def held():
                doc,qs,holds = T.pending(None,p,home,None,[],E.TR._graph(p,home),scope,{},jid,jobs)
                self.assertEqual((doc,qs),(p,[]))
                self.assertEqual(holds[0]['scope'],'typed-cel-provider')
            held()
            wrong = deepcopy(scope)
            del wrong['bindings'][T.TOOLS[0]+'-input']
            with self.assertRaises(ValueError):
                inspect(p,home,wrong,req,jid)
            for kinds in ([PTI.V.KIND]*len(T.TOOLS),[T.PRQ.KIND],*([k] for k in E.KINDS)):
                old = deepcopy(scope)
                qs,bound = inspect(p,home,scope,req,jid)
                self.assertEqual(old,scope)
                self.assertEqual(len(qs),len(kinds))
                doc = R.DG.extend(p,qs,home)['project']
                added = doc['stages'][len(p['stages']):]
                self.assertEqual([s['makes'][0]['kind'] for s in added],kinds)
                self.assertTrue(all(s['department']=='drawing' and not R.RUN.media_stage(s) for s in added))
                for st in added:
                    o, = st['makes']
                    if o['kind']==PTI.V.KIND:
                        scope['bindings'][o['role']] = [st['id']]
                    else:
                        self.assertEqual(o.get('request_role',o.get('role')),T.ROLE)
                        scope['auxiliary'].append(st['id'])
                p = doc
                scope['project_sha256'] = PC.digest(p)
            qs,bound = inspect(p,home,scope,req,jid)
            self.assertEqual(qs,[])
            self.assertNotIn(T.ROLE,scope['bindings'])
            self.assertNotIn(T.C.JOBS,scope['bindings'])
            self.assertEqual(bound[T.C.JOBS],[jid])
            rid, = bound[T.ROLE]
            g = E.TR._graph(p,home)
            self.assertEqual(g[0][rid]['inputs'],[jid,*g[4][jid],*(g[1][PTI.ROOTS[t]][0]['id']
                                                                 for t in T.TOOLS)])
            self.assertEqual(set(g[5][rid]),{'auto-'+t for t in T.TOOLS})
            held()
            # The request may also be inspected during actor replay, when
            # there is no local plan argument yet. Its profile still applies.
            for bad in (dict(scope,render_mode='optical'),dict(scope,rates=[24]),
                        dict(scope,auxiliary=scope['auxiliary']+['auto-'+T.TOOLS[0]]),
                        dict(scope,auxiliary=scope['auxiliary']+[PTI.ROOTS[T.TOOLS[0]]])):
                with self.assertRaises(ValueError):
                    T.context(p,bad,req,g,home,bad['bindings'])
            optical = dict(p,render_mode='optical')
            with self.assertRaises(ValueError):
                T.context(optical,dict(scope,render_mode='optical',project_sha256=PC.digest(optical)),
                          req,E.TR._graph(optical,home),home,scope['bindings'])

            bad = deepcopy(scope)
            bad['auxiliary'].remove(rid)
            with self.assertRaises(ValueError):
                inspect(p,home,bad,req,jid)
            for fault in ('alias','wrong','swapped','guard','foreign','duplicate','missing'):
                with self.subTest(fault=fault):
                    doc,s = deepcopy(p),deepcopy(scope)
                    by = {st['id']:st for st in doc['stages']}
                    st = by[rid]
                    if fault=='alias':
                        s['bindings'][T.ROLE] = [rid]
                    if fault=='wrong':
                        st['makes'][0]['role'] = 'environment-provider-request'
                    if fault=='swapped':
                        st['inputs'][-2:] = st['inputs'][-2:][::-1]
                    if fault=='guard':
                        st['guard_inputs'].pop()
                    if fault=='foreign':
                        doc['stages'][-1]['makes'][0]['request_role'] = 'scene-design-provider-request'
                    if fault=='duplicate':
                        doc['stages'].append(deepcopy(doc['stages'][-1]))
                    if fault=='missing':
                        doc['stages'].remove(by[bound['art-budget'][0]])
                    s['project_sha256'] = PC.digest(doc)
                    with self.assertRaises((ValueError,R.RUN.Invalid)):
                        inspect(doc,home,s,req,jid)


if __name__=='__main__':
    unittest.main()
