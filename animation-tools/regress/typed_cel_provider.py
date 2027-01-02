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


def partition_fixture(mixed=True):
    """Inert two-actor, two-shot metadata with a second batch in the first shot."""
    P,W = T.P,T.C.W
    numeric,_,guards,*_ = F.E.data()
    template, = numeric['jobs']
    rates,actors = [24,48,60],['first','second']
    scene = dict(scene='test-scene',source_plan_sha256=PC.digest('plan-only'),actors=actors,
                 clock=dict(rates=rates,native_samples=361,editorial_offset_native=0),shots=[])
    inputs = {k:F.E.pin(k,kind,PC.digest(k)) for k,kind in P.CEL.ROLES.items()}
    numeric.update(inputs=inputs,shots=F.E.pin('shots','shot-plan'),jobs=[],
                   packs={a:F.E.pin('pack-'+a,'asset-pack',PC.digest(a)) for a in actors})
    picture = dict(format='picture-plan-2',size=[16,16],expected={str(r):[] for r in rates},
                   shots=[],fps=[[r,1] for r in rates],
                   actors={a:dict(parts=[dict(id='hand-'+a,name='hand',side='L')]) for a in actors},
                   **{k:dict(sha256=inputs[k]['sha256']) for k in ('motion','camera','xsheet')})
    for start,end,shot in ((0,340,'first-cut'),(340,360,'second-cut')):
        picture['shots'].append(dict(id=shot,i=[start,end]))
        scene['shots'].append(dict(id=shot,native_range=[start,end],editorial_native_range=[start,end],
                              exports={str(r):[start//(240//r),end//(240//r)] for r in rates}))
        for i in range(start,end):
            uses = [dict(rate=str(r),frame=i//(240//r),i=i,shot=shot) for r in rates if i%(240//r)==0]
            if not uses:
                continue
            parts = []
            for actor in actors:
                layer = 'hand-'+actor
                j = dict(template,actor=actor,layer=layer,shot=shot,i=i,drawn_i=i,
                         design=numeric['packs'][actor],uses=deepcopy(uses))
                if mixed and i==start:
                    j.update(disposition='TRANSPARENT_ONLY',state='absent',expected=None,
                             drawing=None,drawn_i=None,geometry=None)
                else:
                    j['expected'] = dict(id=layer,actor=actor,name='hand',side='L',layer=layer,
                                         state='visible',drawn_i=i)
                    parts.append(j['expected'])
                j['id'] = P.digest({k:v for k,v in j.items() if k not in ('id','uses')})
                numeric['jobs'].append(j)
            for u in uses:
                picture['expected'][u['rate']].append(dict(n=u['frame'],i=i,shot=shot,parts=deepcopy(parts)))
    inputs['plan']['sha256'] = W.sha(W.canon(picture)+b'\n')
    selected = [*inputs.values(),numeric['shots'],numeric['painter_model'],*numeric['packs'].values()]
    jobs = P.recipe(numeric,selected,guards)
    pin = F.E.pin('typed-jobs',P.JOB_KIND,W.sha(W.canon(jobs)+b'\n'))
    return scene,pin['id'],jobs,picture,pin


class Tests(unittest.TestCase):
    def test_large_paint_partitions_held(self):
        for mixed in (True,False):
            args = partition_fixture(mixed)
            _,jid,jobs,_,_ = args
            plan = T.partition_plan(*args)
            self.assertEqual(plan['status'],'HELD')
            for k in ('provider_authorized','spend_authorized','media_authorized',
                      'execution_authorized','release_authorized','production_release'):
                self.assertIs(plan[k],False)
            self.assertEqual(plan['blank'],4 if mixed else 0)
            self.assertEqual(plan['paint'],288-plan['blank'])
            groups = plan['paint_work_orders']
            self.assertEqual([len(q['jobs']) for q in groups],[128,7,128,7,7,7] if mixed else [128,8,128,8,8,8])
            self.assertEqual(len({q['work_order'] for q in groups}),6)
            for q in groups:
                self.assertIs(q['provider_authorized'],False)
                self.assertIs(q['spend_authorized'],False)
            paint = sorted(i for q in groups for i in q['jobs'])
            blanks = [q['params']['job']['id'] for q in plan['transparent_requests']]
            self.assertEqual(sorted(paint+blanks),sorted(j['id'] for j in jobs['jobs']))
            self.assertEqual(T.partition_plan(*args,replay=plan),plan)
            with self.assertRaises(ValueError):
                T._paint(jobs,jid,paint)

    def test_partition_plan_tampering(self):
        args = partition_fixture()
        plan = T.partition_plan(*args)
        for change in ('omit','duplicate','exchange','clock','actor','cut','blank','authority','pin'):
            other = deepcopy(plan)
            groups = other['paint_work_orders']
            a,b = groups[0]['jobs'],groups[-1]['jobs']
            if change=='omit': groups.pop()
            if change=='duplicate': a[-1] = a[0]
            if change=='exchange': a[0],b[0] = b[0],a[0]
            if change=='clock': groups[0]['job_scope_sha256'] = PC.digest('other clock')
            if change=='actor': groups[0]['actor'] = groups[-1]['actor']
            if change=='cut': groups[0]['shot'] = groups[-1]['shot']
            if change=='blank': other['transparent_requests'].pop()
            if change=='authority': groups[-1]['provider_authorized'] = True
            if change=='pin': other['job_set']['version'] += 1
            with self.subTest(change=change),self.assertRaises(ValueError):
                T.partition_plan(*args,replay=other)

    def test_partition_scope_attacks(self):
        P,W = T.P,T.C.W
        scene,jid,jobs,picture,pin = partition_fixture()
        with self.assertRaises(ValueError):
            T.partition_plan(scene,jid,jobs,picture,dict(pin,sha256=PC.digest('stale')))
        for change in ('omit','exchange','clock','rate','wrong-picture','wrong-shot','missing-blank'):
            numeric = P.numeric_view(deepcopy(jobs))
            roster = numeric['jobs']
            j = next(j for j in roster if j['i']==20)
            if change=='omit': roster.pop()
            if change=='exchange': roster[2],roster[3] = roster[3],roster[2]
            if change=='clock': j['uses'][0]['frame'] += 1
            if change=='rate': j['uses'].pop()
            if change=='wrong-picture': j['expected']['side'] = 'R'
            if change=='wrong-shot': j['shot'] = 'second-cut'
            if change=='missing-blank': roster.pop(0)
            j['id'] = P.digest({k:v for k,v in j.items() if k not in ('id','uses')})
            forged = P.recipe(numeric,jobs['selected_inputs'],jobs['guard_inputs'])
            with self.subTest(change=change),self.assertRaises(ValueError):
                T.partition_plan(scene,jid,forged,picture,dict(pin,sha256=W.sha(W.canon(forged)+b'\n')))
        changed = deepcopy(scene)
        changed['shots'][1]['exports']['60'][0] -= 1
        with self.assertRaises(ValueError):
            T.partition_plan(changed,jid,jobs,picture,pin)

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
