"""One present actor from receiver declarations to the visibility hold.

All pins and prospective measurements are inert labels. No media, receipts,
observer, real approvals, shadow paint, rendered scene or release.
"""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_calibrated_requests as C, typed_shadow_intent as I
from regress.source_fixture_helpers import pin
from series import original_source_record as OS
from studio import typed_auxiliary_requests as AUX, typed_scene_clip_requests as V

T,R,PC,graph = C.T,C.R,C.PC,C.graph
O,CA = I.T,C.CA


def fixture(test,home):
    # Reuse the same two-view numeric data and its original receiver graph.
    # Install the descriptors before proposing the first receiver measurement.
    initial,a = C.B.fixture(home)
    symbolic,c = C.fixture(home)
    roots,installed = T._inventory(graph(symbolic,home))
    test.assertFalse(installed)
    test.assertEqual(set(roots),set(c['scopes']))
    for k in ('scene','profile','z','package'):
        test.assertEqual(a[k],c[k])
    scene,z = a['scene'],a['z']
    orders = dict(scenes=[scene],profile=a['profile'])
    clocks = [(int(rate),f['shot'],f['i']) for rate,rows in R.S.ER.FR.clocks(scene).items()
              for f in rows]
    test.assertEqual(list(dict.fromkeys(k[0] for k in clocks)),[24,48,60])
    test.assertEqual(list(sorted(c['parts'])),[(*k,'part') for k in clocks])
    refs = [dict(path=o['path'],sha256=o['hash']) for o in roots.values()]
    spec = dict(source=dict(format='typed-text'),typed_scene_pipeline=True,
                typed_scene_source_authority=True,department_profile={},typed_scene_design_profile={},
                fps=initial['fps'],**{T.FIELD:refs})
    p = dict(initial,source=dict(origin=OS.ORIGIN,note='TEST ONLY unsigned declarations'),stages=[])
    def source(label,r,kind,*,given,department):
        test.assertTrue(given)
        path = r['path']
        p['stages'].append(dict(id='src-'+label,department=department,kind=kind,files=[path],
            assets={path:{'is':'exact caller-pinned '+label,'sha256':r['sha256']}}))
    T.attach(spec,p,home,orders,source)
    p['stages'].extend(initial['stages'])
    test.assertEqual(T.declarations(p,home),refs)
    original = list(p['stages'][:len(refs)])
    prior = [dict(scope=scene['scene'],reason='Unsigned receiver fixture only')]
    fake = SimpleNamespace(project=p['name'],approved=True)
    g = graph(p,home)
    saved,pending,held = R.after_package(fake,p,home,PC.digest(p),[],g,{},orders,a['roles'],
        z,a['F'],a['specs'],a['groups'],a['designs'],[],a['pins'],a['package'],prior)
    test.assertEqual((saved,pending,held[:-1]),(p,[],prior))
    test.assertEqual(held[-1]['scope'],'typed-receiver')

    def receiver(doc,role):
        g = graph(doc,home)
        batches,bound,found,holds = R._orders(g,**a)
        doc,qs,_ = R._replay(doc,home,g,batches,bound)
        test.assertEqual(qs,batches[role])
        return doc,found,holds

    for role in (R.RAW,R.RECEIVER):
        p,found,holds = receiver(p,role)
        test.assertFalse(found)
        test.assertIn('calibrated actor references',holds[0]['reason'])
    test.assertEqual(p['stages'][len(refs):],symbolic['stages'][len(refs):])
    with test.assertRaises(T.C.A.MA.Refused):
        T.current(fake,p,home,PC.digest(p),[],graph(p,home),{},scene,a['profile'],
                  z,a['package'],c['parts'],c['actors'],[],c['pins'])

    def calibrate(doc):
        g = graph(doc,home)
        sources,installed = T._inventory(g)
        groups,bound = T._batches(g,roots=sources,**c)
        return T._replay(doc,home,g,installed,groups,bound)

    for mode in (CA.JOB,CA.VIEW,CA.REF):
        p,pairs = calibrate(p)
        test.assertEqual([q['mode'] for q in pairs[1::2]],
                         [mode]*len(clocks)*(1 if mode==CA.REF else 2))
    for role in (R.COVER,R.DEPTH):
        p,found,holds = receiver(p,role)
        test.assertEqual((set(found),holds),(set(c['parts']),[]))
    g = graph(p,home)
    batches,bound,found,holds = R._orders(g,**a)
    test.assertEqual(R._replay(p,home,g,batches,bound)[:2],(p,[]))
    args = {k:a[k] for k in ('z','scene','profile','package','groups','designs','F')}
    groups,frames = O._orders(g,**args,batches=batches,refs=found)
    test.assertEqual(list(frames),clocks)
    for batch in groups:
        p,pending,_ = O._replay(p,home,graph(p,home),groups)
        test.assertEqual(pending,batch)
    visibility = O._visibility_requests(graph(p,home),scene,frames)
    groups.append(visibility)
    p,pending,_ = O._replay(p,home,graph(p,home),groups)
    test.assertEqual(pending,visibility)
    test.assertEqual(p['stages'][:len(original)],original)
    test.assertEqual(T.declarations(p,home),refs)
    test.assertEqual(calibrate(p),(p,[]))
    g = graph(p,home)
    test.assertEqual(O._replay(p,home,g,groups)[:2],(p,[]))
    saved,pending,held = O.after_metrics(fake,p,home,PC.digest(p),[],g,{},orders,z,a['F'],
        a['groups'],a['designs'],a['package'],batches,found,[],a['pins'],prior)
    test.assertEqual((saved,pending,held[:-1]),(p,[],prior))
    test.assertEqual(held[-1]['scope'],'typed-occlusion')
    test.assertNotIn('shadow_plan',held[-1])
    return p,a,c,found,frames,visibility


def held_checks(test,home,p,a,refs,frames,visibility):
    """Only inert pin identities are supplied to the pure obligation projection."""
    g = graph(p,home)
    batches,_,found,holds = R._orders(g,**a)
    test.assertEqual((found,holds),(refs,[]))
    pins = dict(a['pins'])
    for items in g[1].values():
        for o in items:
            digest = o.get('hash',PC.digest(['TEST ONLY',o]))
            pins.setdefault(o['id'],pin(o['id'],o['kind'],digest))

    def plan(project=p,current=pins,designs=a['designs'],replay=None):
        return O.held_shadow_plan(project,home,graph(project,home),a['z'],a['scene'],a['profile'],
            a['package'],batches,refs,a['groups'],designs,a['F'],current,replay=replay)

    before = PC.digest(p)
    held = plan()
    test.assertEqual(held,plan(replay=held))
    test.assertEqual(held['status'],'HELD')
    for field in ('qualified','paint_authorized','production_release'):
        test.assertIs(held[field],False)
    test.assertNotIn(str(home).encode(),PC.canon(held))
    test.assertNotIn(b'source_note',PC.canon(held))
    proof = {clock:q['id'] for clock,q in zip(frames,visibility[1::2],strict=True)}
    seen = set()
    for key,row in zip(sorted(a['groups']),held['bindings'],strict=True):
        layer,uses = a['groups'][key]
        i,d = a['designs'][key]
        test.assertEqual(row['design_scope_sha256'],PC.digest([pins[i],d,layer]))
        for u,r in zip(uses,row['uses'],strict=True):
            clock = int(u['rate']),u['shot'],u['i']
            test.assertEqual((r['fps'],r['frame'],r['i']),(clock[0],u['n'],u['i']))
            test.assertEqual(r['occlusion_pin_sha256'],PC.digest(pins[frames[clock][1]]))
            test.assertEqual(r['visibility_pin_sha256'],PC.digest(pins[proof[clock]]))
            test.assertNotIn(clock,seen)
            seen.add(clock)
    test.assertEqual(seen,set(frames))
    k = next(iter(frames))
    other = next(j for j in frames if j[1:]==k[1:] and j[0]!=k[0])
    x,y = proof[k],proof[other]
    design_id = next(iter(a['designs'].values()))[0]
    for fault in ('missing','swap','duplicate','stale','wrong_depth','wrong_design'):
        current = deepcopy(pins)
        if fault=='missing':del current[x]
        if fault=='swap':current[x],current[y] = current[y],current[x]
        if fault=='duplicate':current[y] = current[x]
        if fault=='stale':current[x]['version'] += 1
        if fault=='wrong_depth':current[frames[k][1]]['fp'] = 'c'*64
        if fault=='wrong_design':current[design_id]['sha256'] = 'f'*64
        with test.subTest(fault=fault),test.assertRaises(ValueError):
            plan(current=current,replay=held)
    for fault in ('partial','foreign_native_tick','swapped_noc','repeated_visibility'):
        bad = deepcopy(p)
        by = {st['id']:st for st in bad['stages']}
        if fault=='partial':bad['stages'].pop()
        if fault=='foreign_native_tick':by[x]['makes'][0]['frames'] = [1,1]
        if fault=='swapped_noc':
            for field in ('needs','inputs'):
                by[x][field][1] = frames[other][1]
        if fault=='repeated_visibility':by[y]['makes'][0]['id'] = x
        with test.subTest(fault=fault),test.assertRaises(ValueError):
            plan(project=bad)
    changed = deepcopy(a['designs'])
    first,second = list(changed)[:2]
    changed[first],changed[second] = changed[second],changed[first]
    with test.assertRaises(ValueError):
        plan(designs=changed)
    changed = deepcopy(held)
    changed['bindings'][0]['uses'].reverse()
    with test.assertRaises(ValueError):
        plan(replay=changed)
    test.assertEqual(PC.digest(p),before)


class Tests(unittest.TestCase):
    def test_present_actor_keeps_the_same_pose_and_never_grants_shadow_paint(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            p,a,c,refs,frames,visibility = fixture(self,home)
            held_checks(self,home,p,a,refs,frames,visibility)
            g = graph(p,home)
            by,selected = g[0],g[4]
            used = set()
            for clock,ask,proof in zip(frames,visibility[::2],visibility[1::2],strict=True):
                key = (*clock,'part')
                rq,noc,light = frames[clock]
                ref = refs[key]
                raster,cel = c['parts'][key]
                self.assertEqual(list(selected[light])[-2],ref)
                self.assertEqual(list(selected[ref])[:4],[rq,a['package'],raster,cel])
                _,cov,depth = list(selected[noc])[-3:]
                self.assertEqual(list(selected[cov])[-2],ref)
                self.assertEqual(list(selected[depth])[2:5],[cov,a['package'],ref])
                views = list(selected[ref])[6:-1]
                deliveries = [list(selected[v])[1] for v in views]
                self.assertEqual(len(set(deliveries)),2)
                self.assertTrue(used.isdisjoint(deliveries))
                for i in deliveries:
                    d = c['scopes'][i]
                    self.assertEqual((d['fps'],d['shot'],d['i'],d['logical']),key)
                used.update(deliveries)
                self.assertEqual(ask['inputs'],frames[clock])
                self.assertEqual(proof['inputs'],[*frames[clock],ask['id']])
            self.assertEqual(used,set(c['scopes']))
            # Even a complete declaration graph conveys no approval.
            ask,proof = visibility[:2]
            packet,_,_ = I.envelope(by[ask['id']]['makes'][0],by[proof['id']]['makes'][0],ask['inputs'])
            intent = dict(packet['intent'],owner={'decision':'PASS'},reviewer={'decision':'PASS'})
            with self.assertRaisesRegex(I.S.PC.Invalid,'untrusted/stale'):
                I.S.OP.signatures(SimpleNamespace(project=p['name']),intent,I.S.facts)
            for key,(layer,_) in a['groups'].items():
                self.assertTrue(AUX._requirements(a['F'],key,layer,a['designs'][key][1]))
            self.assertFalse(any(o['kind'] in (*AUX.OA.MODES,V.SB.RENDERED)
                                 for items in g[1].values() for o in items))
            # The visibility roster has the same clock as a rendered scene.
            # Its requests cannot serve as a candidate or as frame proofs.
            native = [f for group in V.FR.clocks(a['scene']).values() for f in group]
            outputs = [q['id'] for q in visibility[1::2]]
            self.assertEqual([(int(f['rate']),f['shot'],f['i']) for f in native],list(frames))
            ids = next(iter(frames.values()))
            with self.assertRaises(ValueError):
                V.proofs(g,a['scene'],ids,native,outputs)
            saved,pending,held = V.after_frames(None,p,home,PC.digest(p),[],g,{},
                dict(scenes=[a['scene']],profile=a['profile']),a['roles'],a['z'],ids,native,outputs)
            self.assertEqual((saved,pending,held[0]['scope']),(p,[],'typed-clips'))
            # Same tick at a different rate must not supply the part reference.
            first = next(iter(refs))
            other = next(k for k in refs if k[1:]==first[1:] and k[0]!=first[0])
            bad = deepcopy(p)
            st = next(s for s in bad['stages'] if s['id']==refs[first])
            wrong = list(selected[refs[other]])[6]
            for field in ('inputs','needs'):
                st[field][6] = wrong
            with self.assertRaises(ValueError):
                R._orders(graph(bad,home),**a)
            self.assertFalse(list(home.iterdir()))


if __name__=='__main__':
    unittest.main()
