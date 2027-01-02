"""Inert one-scene metadata only. No quote, request issuance or actual proof."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import typed_paint_route as F
from regress.production_cels import pin as inert_pin

T,S,R = F.T,F.S,F.R
PC,V = T.PC,T.PTI.V


def fixture(home):
    args,jobs,_,pin,blanks = F.fixture(home)
    m,doc = args[:2]
    # Keep the job producer and its real transparent declarations. Reuse
    # only the four original input declarations from the smaller graph.
    other,scope,_,_,_ = F.F.fixture(home)
    doc.update(source=other['source'],character_order_scope=other['character_order_scope'])
    scope['auxiliary'] = [s['id'] for s in doc['stages']]
    doc['stages'].extend(s for s in other['stages'] if s['id'] in T.PTI.ROOTS.values())
    scope['project_sha256'] = PC.digest(doc)
    graph = T.E.TR._graph(doc,home)
    pins = {i:T.P.pin(a) for i,a in m.d['artifacts'].items()}
    for key in T.TOOLS:
        o, = graph[1][T.PTI.ROOTS[key]]
        pins[o['id']] = inert_pin(o['id'],o['kind'],o['hash'])
    approved = sorted(j['id'] for j in jobs['jobs'] if j['disposition']==S.C.PAINT)
    rows = S.sequence(jobs,pin,approved)
    req = PC.requirements('typed-text','wordless',sorted(jobs['packs']),doc['fps'],
                          character_mode='native-generated',render_mode='ordinary-prop')
    return dict(project=doc,home=home,graph=graph,scope=scope,req=req,jobs=jobs,
                pin=pin,approved=approved,rows=rows,pins=pins),blanks


def prepare(a):
    return T._large(**a,bound=a['scope']['bindings'])


def with_proofs(a,items):
    """Declare validation metadata. Pins are test data, never signed witnesses."""
    doc = R.DG.extend(a['project'],items,a['home'])['project']
    scope = deepcopy(a['scope'])
    pins = dict(a['pins'])
    for st in doc['stages'][len(a['project']['stages']):]:
        o, = st['makes']
        scope['bindings'][o['role']] = [st['id']]
        pins[o['id']] = inert_pin(o['id'],o['kind'],PC.digest(st))
    scope['project_sha256'] = PC.digest(doc)
    return dict(a,project=doc,scope=scope,pins=pins,graph=T.E.TR._graph(doc,a['home']))


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a,blanks = fixture(Path(tmp.name).resolve())
        self.assertEqual((len(blanks),len(self.a['approved']),len(self.a['rows'])),(4,284,6))

    def test_original_tools_only_and_unsigned_stop(self):
        a = self.a
        items,held = prepare(a)
        self.assertIsNone(held)
        self.assertEqual(items,[T.PS._proof(k,[T.PTI.ROOTS[k]],a['graph'][1]) for k in T.TOOLS])
        self.assertTrue(all(i['mode']==V.MODE for i in items))
        half = with_proofs(a,items[:2])
        self.assertEqual(prepare(half),(items[2:],None))
        self.assertFalse(any(R.RUN.media_stage(s) for s in half['project']['stages'][-2:]))
        for choice in (a,half,with_proofs(a,items)):
            p = choice['project']
            d,q,holds = T.pending(None,p,a['home'],PC.digest(p),p['stages'],choice['graph'],
                                  choice['scope'],{},a['pin']['id'],a['jobs'],paint_rows=a['rows'])
            self.assertEqual((d,q),(p,[]))
            self.assertNotIn('request_projection',holds[0])

    def test_held_native_identities(self):
        a = with_proofs(self.a,prepare(self.a)[0])
        before = deepcopy(a['project'])
        pending,held = prepare(a)
        self.assertEqual((pending,held['status']),([],'HELD'))
        self.assertTrue(all(held[k] is False for k in ('media_authorized','spend_authorized',
             'execution_authorized','provider_authorized','production_release','release_authorized')))
        self.assertEqual(S.projection(**a,replay=held),([],held))
        bound = {**a['scope']['bindings'],T.C.JOBS:[a['pin']['id']]}
        previous = None
        for item,row in zip(held['stage_digests'],a['rows'],strict=True):
            rid = row['request_id']
            q = T.PRQ.proposal(T.ROLE,a['req'],bound,a['graph'],output_id=rid)
            # Compare independent projections against the *same unissued*
            # base. No second request is admitted to an existing chain.
            doc = R.DG.extend(before,[q],a['home'])['project']
            st = doc['stages'][-1]
            self.assertEqual(item,dict(request_id=rid,predecessor=previous,stage_sha256=S.G.digest(st)))
            self.assertEqual(st['guard_inputs'],sorted(bound[k][0] for k in T.TOOLS))
            self.assertEqual(st['inputs'][1:-len(T.TOOLS)],a['graph'][0][a['pin']['id']]['inputs'])
            self.assertTrue(T.PRQ.validate_binding(T.ROLE,st,a['req'],bound,
                                                  T.E.TR._graph(doc,a['home']),a['home']))
            previous = S.PBS._ids(T.ROLE,rid)[S.PBS.SETTLEMENT]
        self.assertEqual(a['project'],before)
        self.assertFalse(any(o.get('role')==T.ROLE for st in before['stages'] for o in st.get('makes',())))

    def test_serial_identity_is_only_the_first_exact_slot(self):
        a = with_proofs(self.a,prepare(self.a)[0])
        jid = a['pin']['id']
        bound = {**a['scope']['bindings'],T.C.JOBS:[jid]}
        def declared(rid):
            req = T.PRQ.proposal(T.ROLE,a['req'],bound,a['graph'],job_stage=jid,output_id=rid)
            doc = R.DG.extend(a['project'],[req],a['home'])['project']
            scope = dict(a['scope'],project_sha256=PC.digest(doc),
                         auxiliary=a['scope']['auxiliary']+[req['id']])
            return doc,scope,T.E.TR._graph(doc,a['home'])
        first = a['rows'][0]['request_id']
        p,scope,g = declared(first)
        args = [a['jobs'],a['pin'],a['approved'],a['rows']]
        self.assertEqual(T._first_id(g,*args),first)
        # Static declarations carry no signed roster. Neither those nor
        # an unsigned continuation can opt into serial request recognition.
        with self.assertRaises(ValueError):
            T.context(p,scope,a['req'],g,a['home'],scope['bindings'])
        reply = T.pending(None,p,a['home'],PC.digest(p),[],g,scope,{},jid,a['jobs'],paint_rows=a['rows'])
        self.assertEqual(reply[:2],(p,[]))
        self.assertNotIn('proposed_request',reply[2][0])
        for rid in (a['rows'][1]['request_id'],None,'request-'+PC.digest('foreign')[:40]):
            with self.subTest(rid=rid),self.assertRaises(ValueError):
                T._first_id(declared(rid)[2],*args)
        for index,value in ((1,dict(a['pin'],version=2)),(2,a['approved'][:-1]),
                            (3,a['rows'][:-1]),(3,list(reversed(a['rows'])))):
            changed = list(args)
            changed[index] = value
            with self.subTest(index=index),self.assertRaises(ValueError):
                T._first_id(g,*changed)

    def test_exact_sequence_and_unaliased_inputs(self):
        a = self.a
        first,second,*rest = a['rows']
        for bad in ([second,first,*rest],[first,first,*rest],[second,*rest],
                    [first,dict(second,predecessor=None),*rest],a['rows'][:-1]):
            with self.assertRaises(ValueError):
                prepare(dict(a,rows=bad))
        with self.assertRaises(ValueError):
            prepare(dict(a,approved=first['jobs']))
        with self.assertRaises(ValueError):
            T._paint(a['jobs'],a['pin']['id'],a['approved'])
        key = T.TOOLS[0]
        src, = a['graph'][1][T.PTI.ROOTS[key]]
        for i in (src['id'],a['jobs']['selected_inputs'][0]['id'],a['jobs']['guard_inputs'][0]['id']):
            pins = deepcopy(a['pins'])
            pins[i]['sha256'] = PC.digest('different')
            with self.assertRaises(ValueError):
                prepare(dict(a,pins=pins))
        scope = deepcopy(a['scope'])
        scope['bindings'][key+'-input'] = scope['bindings'][T.TOOLS[1]+'-input']
        with self.assertRaises(ValueError):
            prepare(dict(a,scope=scope))

    def test_missing_swapped_or_changed_proofs(self):
        a = with_proofs(self.a,prepare(self.a)[0])
        _,held = prepare(a)
        one,two = [a['scope']['bindings'][k][0] for k in T.TOOLS[:2]]
        substituted = deepcopy(a['scope'])
        substituted['bindings'][T.TOOLS[0]] = [two]
        with self.assertRaises(ValueError):
            prepare(dict(a,scope=substituted))
        pins = dict(a['pins'])
        del pins[one]
        with self.assertRaises(ValueError):
            prepare(dict(a,pins=pins))
        pins[one] = pins[two]
        with self.assertRaises(ValueError):
            prepare(dict(a,pins=pins))
        pins[one] = dict(a['pins'][one],version=2)
        with self.assertRaises(ValueError):
            S.projection(**dict(a,pins=pins),replay=held)
        with self.assertRaises(ValueError):
            S.projection(**self.a,replay=held)
        stale = deepcopy(held)
        stale['stage_digests'][1]['stage_sha256'] = stale['stage_digests'][0]['stage_sha256']
        with self.assertRaises(ValueError):
            S.projection(**a,replay=stale)


if __name__=='__main__':
    unittest.main()
