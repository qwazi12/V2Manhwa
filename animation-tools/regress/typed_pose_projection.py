"""Only unsigned identity fragments. No packet content, approvals or worker calls."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_pose_requests as F
from regress.source_fixture_helpers import pin
from studio import typed_pose_projection as A

TP,PC,I = A.TP,A.PC,A.I


def fragment(test):
    """The partial graph stands only for selected identities, never a live project."""
    home,project,scope,work = F.prepared(test,F.F.B)
    graph,actors,suites,packets = F.fragments(work)
    by,out,_,_,selected,guards = graph
    _,index = TP._index(work,graph)
    bound = TP._bindings(work,graph,actors,index,suites,packets)
    pins = {i:pin(i,out[i][0]['kind'],PC.digest(i)) for i in index}
    for key in bound:
        if not key.startswith(A.PREFIX):
            continue
        old, = bound[key]
        suffix = key[key.index('@'):]
        ids = [bound[stem+suffix][0] for stem in ('pose-observer-job','pose-layer','pose-picture')]
        scope_hash = I.scope_digest(project['name'],'original',*(pins[i] for i in ids))
        sha = pins.pop(old)['sha256']
        q = I.proposal(scope_hash,sha,ids)
        sid = q['id']
        worker,dept,makes = TP.TA.DG.declaration(I.MODE,sid,q['params'])
        by[sid] = dict(id=sid,department=dept,run=['{py}',worker,I.MODE],makes=makes,
                       needs=q['needs'],inputs=q['inputs'],guard_inputs=[],retries=0)
        out[sid] = makes
        pins[sid] = pin(sid,A.AMI.PACKET,sha)
        selected[sid] = {i:(i,out[i][0]) for i in ids}
        guards[sid] = {}
        packets[sid] = packets.pop(old)
        del by[old],out[old]
        for child,row in selected.items():
            if old in row:
                selected[child] = {sid if i==old else i:(sid,makes[0]) if i==old else pair
                                   for i,pair in row.items()}
                for field in ('needs','inputs'):
                    by[child][field] = [sid if i==old else i for i in by[child][field]]
    _,index = TP._index(work,graph)
    bound = TP._bindings(work,graph,actors,index,suites,packets)
    rules = PC.requirements(source_mode=work['source_mode'],cast=sorted(work['actors']),
                            rates=work['rates'],**work['profile'])
    scope = dict(scope,auxiliary=list(index))
    return home,project,(project['name'],'original',scope,rules,graph,bound,pins)


class Tests(unittest.TestCase):
    def test_saved_project_and_canonical_scope_are_independently_pinned(self):
        from studio import chapter_advance as CA, project_factory as PF
        # Exercise the actual successor serialization. These digest fragments
        # carry no signature or permission and never enter a runner context.
        project = dict(name='inert',stages=[dict(id='before'),dict(id='after')])
        base = dict(project,stages=project['stages'][:1])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'project.json'
            path.write_text(PF.canon(base).decode('utf-8'),encoding='utf-8')
            ref = CA.store_next(path,project,PC.sha(path.read_bytes()))
            saved = Path(ref['path']).read_bytes()
        canonical = PC.canon(project)
        self.assertEqual(saved,canonical+b'\n')
        scope = dict(project=project['name'],project_sha256=PC.sha(canonical))
        grant = dict(project=project['name'],project_sha256=ref['sha256'],
                     graph_sha256=I.MA.SG.digest(project))
        self.assertNotEqual(scope['project_sha256'],grant['project_sha256'])
        self.assertIsNone(A._project_pins(project,scope,saved,grant))
        compact = dict(grant,project_sha256=PC.sha(canonical))
        self.assertIsNone(A._project_pins(project,scope,canonical,compact))
        other = dict(project,stages=project['stages'][::-1])
        switched = PF.canon(other)
        for name,doc,contract,raw,pins in (
                ('lost newline',project,scope,canonical,grant),
                ('added newline',project,scope,saved,compact),
                ('foreign byte format',project,scope,saved+b' ',dict(grant,project_sha256=PC.sha(saved+b' '))),
                ('foreign signed bytes',project,scope,switched,dict(grant,project_sha256=PC.sha(switched))),
                ('foreign graph',project,scope,saved,dict(grant,graph_sha256=PC.digest(other))),
                ('changed stage order',other,scope,saved,grant),
                ('substituted scope',project,dict(scope,project_sha256=PC.digest(other)),saved,grant),
                ('file pin as graph',project,dict(scope,project_sha256=ref['sha256']),saved,grant),
                ('foreign name',project,scope,saved,dict(grant,project='foreign'))):
            with self.subTest(name=name),self.assertRaises(ValueError):
                A._project_pins(doc,contract,raw,pins)

    def test_pose_declarations_are_distinct_from_packet_references(self):
        # These fragments have no manifest or real receipts. Only exercise
        # the internal indexing step, never claim that signed replay passed.
        home,project,args = fragment(self)
        _,_,scope,rules,graph,bound,_ = args
        work = A.TA.CSR._current(scope,project['character_order_scope'])
        pose,index = TP._index(work,graph)
        packets = A._inventory(*args)
        before = deepcopy((scope,bound,packets))
        declared = A._declarations(scope,rules,graph,bound,index,packets)
        self.assertEqual(before,(scope,bound,packets))
        self.assertEqual(declared,{k:bound[k] for k in pose if not k.startswith(A.PREFIX)})
        ids = [i for group in declared.values() for i in group]
        self.assertEqual(len(set(ids)),len(ids))
        self.assertFalse(set(ids) & packets['shared_producers'].keys())
        self.assertEqual(set(ids) | packets['shared_producers'].keys(),index.keys())
        self.assertFalse(packets['production_release'] or packets['execution_authorized'])
        self.assertRaises(ValueError,A.checked,None,project,home,scope,rules,
                          stages=[declared],policy=TP.RUN.PL.POLICY)
        who, = scope['cast']
        final, = declared['articulation@'+who]
        keys = ['pose-evidence@'+who+f':{n:02d}' for n,_ in enumerate(TP.P.NC.pose_slots())]
        evidence = [declared[k][0] for k in keys]
        self.assertEqual(list(graph[4][final])[3:],evidence)
        first = evidence[0]
        actors = dict(roles={},shared_producers={})
        data = dict(packets,declarations=declared)
        args = (scope,rules,graph[0],{}, {},set(),actors,data)
        view,workers,owners,report = PC._pose_audit(*args)
        self.assertEqual(view['bindings'],{**scope['bindings'],**declared})
        self.assertEqual(set(view['auxiliary']),packets['shared_producers'].keys())
        self.assertEqual(workers,declared)
        self.assertEqual(set(owners),set(ids))
        self.assertEqual(report['roles'],packets['roles'])
        for slot,bad in [(3,{keys[0]:[first]}),(4,{first:'foreign'}),(5,{first}),
                         (6,dict(actors,shared_producers={first:'foreign'})),
                         (7,dict(data,declarations={})),
                         (0,dict(scope,auxiliary=scope['auxiliary']+[first]))]:
            altered=list(args)
            altered[slot]=bad
            self.assertRaises(ValueError,PC._pose_audit,*altered)
        self.assertEqual(before,(scope,bound,packets))
        packet = next(iter(packets['shared_producers']))
        for attack in ('omit','duplicate','swap','reordered input','missing guard',
                       'hidden','alias','source','manual','extra','retry'):
            s,g,b = deepcopy((scope,graph,bound))
            by,out,_,_,selected,guards = g
            if attack=='omit':
                del b[keys[0]]
            elif attack=='duplicate':
                b[keys[0]].append(first)
            elif attack=='swap':
                b[keys[0]],b[keys[1]] = b[keys[1]],b[keys[0]]
            elif attack=='reordered input':
                # Preserve the dependency set while exchanging two pose slots.
                for field in ('inputs','needs'):
                    row = by[final][field]
                    row[-2],row[-1] = row[-1],row[-2]
                selected[final] = {i:selected[final][i] for i in by[final]['inputs']}
            elif attack=='missing guard':
                guards[first].clear()
            elif attack=='hidden':
                s['auxiliary'].remove(first)
            elif attack=='alias':
                b[keys[0]] = [packet]
            elif attack=='source':
                out[packet][0]['source'] = True
            elif attack=='manual':
                s['bindings'][keys[0]] = [first]
            elif attack=='extra':
                b['pose-evidence@'+who+':99'] = [first]
            elif attack=='retry':
                by[first]['retries'] = False
            with self.subTest(attack=attack),self.assertRaises(ValueError):
                A._declarations(s,rules,g,b,index,packets)

    def test_only_complete_current_slot_references(self):
        home,project,args = fragment(self)
        _,_,scope,rules,graph,bound,pins = args
        before = deepcopy(scope)
        report = A._inventory(*args)
        expected = {k for k in rules if k.startswith(A.PREFIX)}
        self.assertEqual(len(expected),len(scope['cast'])*len(TP.P.NC.pose_slots()))
        self.assertEqual(report['roles'].keys(),expected)
        self.assertEqual(report['shared_producers'],{s:k for k in expected for s in bound[k]})
        self.assertEqual(report['evidence'],{s:pins[s] for s in report['shared_producers']})
        for key in expected:
            self.assertEqual(report['roles'][key]['evidence'],bound[key])
        self.assertFalse(report['execution_authorized'] or report['provider_authorized']
                         or report['production_release'])
        with self.assertRaisesRegex(ValueError,'signed one-scene'):
            A.checked(None,project,home,scope,rules,stages=[report],policy=TP.RUN.PL.POLICY)
        self.assertEqual(before,scope)
        keys = sorted(expected)
        first,other = keys[:2]
        packet, = bound[first]
        second, = bound[other]
        suffix = first[first.index('@'):]
        source, = bound['pose-amodal-source'+suffix]
        mask, = bound['pose-amodal-mask'+suffix]
        for attack in ('omit','repeat','swap','stale event','wrong bytes','wrong pin','other observer',
                       'other layer','other picture','guard','draft','wrong producer','optional role',
                       'source alias','unclassified','already bound','hidden packet','missing source','wrong mask'):
            name,event,s,_,g,b,p = deepcopy(args,{id(rules):rules})
            r = dict(rules)
            by,out,_,_,selected,guards = g
            st = by[packet]
            if attack=='omit':
                del b[first]
            elif attack=='repeat':
                b[first].append(packet)
            elif attack=='swap':
                b[first],b[other] = b[other],b[first]
            elif attack=='stale event':
                event = 'later'
            elif attack=='wrong bytes':
                p[packet]['sha256'] = '0'*64
            elif attack=='wrong pin':
                p[st['inputs'][1]]['version'] += 1
            elif attack.startswith('other '):
                j = ('other observer','other layer','other picture').index(attack)
                st['inputs'][j] = by[second]['inputs'][j]
                st['needs'] = list(st['inputs'])
                selected[packet] = {i:(i,out[i][0]) for i in st['inputs']}
            elif attack=='guard':
                i = st['inputs'][1]
                guards[packet][i] = selected[packet].pop(i)
            elif attack=='draft':
                st['diagnostic'] = True
            elif attack=='wrong producer':
                st['run'][1] = 'other.py'
            elif attack=='optional role':
                r[first] = replace(r[first],optional=True)
            elif attack=='source alias':
                out[packet][0]['source'] = True
            elif attack=='unclassified':
                s['auxiliary'].remove(packet)
            elif attack=='already bound':
                s['bindings'][first] = [packet]
            elif attack=='hidden packet':
                out['extra'] = [dict(id='extra',kind=A.AMI.PACKET)]
            elif attack=='missing source':
                selected[source].pop(packet)
            elif attack=='wrong mask':
                selected[mask][second] = selected[mask].pop(packet)
            with self.subTest(attack=attack),self.assertRaises(ValueError):
                A._inventory(name,event,s,r,g,b,p)

    def test_current_independent_policy_only(self):
        policy = TP.RUN.PL.POLICY
        A._policy(policy)
        for kind,gate in (('articulation-observer-job','observer-job'),
                          ('articulation-pose-amodal-mask','amodal-intake-mask')):
            _,files = TP.RUN.gateset.routed(kind,gate)
            self.assertTrue({'studio/typed_pose_projection.py','studio/typed_pose_requests.py',
                             'studio/typed_pose_intake.py'}<=set(files))
        for attack in ('missing','stale','self','raw'):
            p = deepcopy(policy)
            k,g = A.AMI.PACKET,A.AMI.PACKET_REVIEW
            if attack=='missing':
                del p['gates'][k][g]
            elif attack=='stale':
                p['gates'][k][g] = 'old'
            elif attack=='self':
                p['human'][g] = 'maker'
            else:
                p['raw'] = [*p.get('raw',()),k]
            with self.subTest(attack=attack),self.assertRaises(ValueError):
                A._policy(p)


if __name__=='__main__':
    unittest.main()
