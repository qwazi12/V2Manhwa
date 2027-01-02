"""Only unsigned identity fragments. No packet content, approvals or worker calls."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import sys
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
