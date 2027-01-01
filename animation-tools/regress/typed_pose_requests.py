"""Prepare both typed stories, then inspect inert declaration fragments only.

External names stand for unresolved inputs. No fragment is a project, a
registered job or an approval. No signer, media or worker is invoked.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import stage_one_coverage as S, design_work_inputs as D
from studio import typed_pose_requests as T

P, TA, PC, F = T.P, T.TA, T.PC, S.F


def prepared(test,story):
    home = F.Tests.home(test)
    spec,_ = F.fixture(home,story)
    if story==F.B:
        S.add_action(home,spec)
    spec,_ = D.entry(home,given=spec)
    report,args = F.Tests.prepare(test,home,spec)
    _,project,_ = F.APP.prepared(*args)
    scope = F.load(report['outputs']['production-scope.json'])
    work = TA.CSR._current(scope,project['character_order_scope'])
    return home,project,scope,work


def fragments(work):
    """Use the production request builder and DG output schema. Retain
    just the native pose edges, with no fictitious producer for any input.
    """
    by,out,selected,guards = {},{},{},{}
    actors,suites,outputs,packets = {},{},{},{}
    for who,order in work['actors'].items():
        def put(key,o):
            out[o['id']] = [o]
            outputs.setdefault(key,[]).append((o['id'],o))

        def external(key):
            kind, = dict(work['roles'][key]['kinds'])
            i = 'missing-'+PC.digest(key)[:24]
            put(key,dict(id=i,kind=kind))
            if not key.startswith('pose-'):
                actors[key] = [i]

        def declare(key,params):
            rule = work['roles'][key]
            values = {k:outputs[k] for k in rule['direct']+rule['any_direct']}
            protected = {k:outputs[k] for k in rule['guard_direct']}
            q = P._request(rule,order['order_sha256'],values,protected,params)
            i = q['id']
            worker,dept,makes = TA.DG.declaration(q['mode'],i,q['params'])
            selected[i] = {j:(j,out[j][0]) for j in q['inputs']}
            guards[i] = {j:(j,out[j][0]) for j in q['needs'] if j not in selected[i]}
            by[i] = dict(id=i,department=dept,run=['{py}',worker,q['mode']],makes=makes,
                         needs=q['needs'],inputs=q['inputs'],guard_inputs=sorted(guards[i]),retries=0)
            put(key,makes[0])

        for stem in ('assembly-jobs','component-observation','component-materialized','skeleton','character-sheet'):
            external(stem+'@'+who)
        declare('pose-calibration@'+who,dict(job=PC.digest([who,'calibration'])))
        suites[who] = {}
        for n,pose in enumerate(P.NC.pose_slots()):
            job = PC.digest([who,pose])
            group = dict(actor=order['subject']['asset_actor'],side='C',part='body',
                         job=PC.digest([who,pose,'group']))
            suites[who][pose] = (dict(job=job),{P._unit(group):group})
            suffix = '@'+who+f':{n:02d}'
            declare('pose-plan'+suffix,dict(job=job))
            declare('pose-layer'+suffix,group)
            declare('pose-picture'+suffix,dict(job=job))
            declare('pose-renderer-mask'+suffix,group)
            declare('pose-observer-job'+suffix,dict(job=job))
            declare('pose-observer-acquisition'+suffix,dict(job=job))
            declare('pose-visible-mask'+suffix,dict(job=job,unit=P._unit(group)))
            declare('pose-observer-response'+suffix,dict(job=job))
            declare('pose-observer-return'+suffix,dict(job=job))
            # An unresolved external reference only. No packet or mask exists.
            packet = 'absent-'+job[:24]
            by[packet] = dict(id=packet,kind=P.AMI.PACKET,files=[packet+'.json'],department=TA.TD.DEPT)
            put('pose-amodal-packet'+suffix,dict(id=packet,kind=P.AMI.PACKET,source=True,hash=PC.digest(packet)))
            packets[packet] = outputs['pose-observer-job'+suffix][0][0]
            for stem in ('pose-amodal-source','pose-amodal-mask','pose-amodal-proof'):
                declare(stem+suffix,dict(job=group['job']))
            declare('pose-observation'+suffix,dict(job=job))
            declare('pose-evidence'+suffix,dict(scoped=True))
        declare('articulation@'+who,dict(scoped=True))
    return (by,out,None,None,selected,guards),actors,suites,packets


class Tests(unittest.TestCase):
    def test_prepared_orders_cannot_replace_a_signed_assembly(self):
        for story in (F.A,F.B):
            h,p,s,work = prepared(self,story)
            before = deepcopy(p)
            with self.assertRaisesRegex(ValueError,'current production manifest'):
                T.checked(None,p,h,s,[],None)
            self.assertEqual(p,before)
            graph = PC.project_structure(p,T.RUN.PL.POLICY,ROOT,h)
            rules,index = T._index(work,graph)
            self.assertFalse(index)
            for who in s['cast']:
                ordered = [r for r in rules.values() if r['actor']==who]
                self.assertEqual([r['pose'] for r in ordered if r['coordinator']==P.PR.PLAN],
                                 list(P.NC.pose_slots()))
                self.assertEqual(ordered[-1]['id'],'articulation@'+who)
                blocked,requests = P._propose(who,ordered,s['bindings'],None,'no approval')
                self.assertFalse(requests)
                self.assertIn('articulation@'+who,blocked)
                self.assertFalse(any(r['execution_authorized'] for r in blocked.values()))

    def test_all_slots_follow_current_source_and_assembly(self):
        _,_,s,work = prepared(self,F.A)
        graph,actors,suites,packets = fragments(work)
        rules,index = T._index(work,graph)
        bound = T._bindings(work,graph,actors,index,suites,packets)
        self.assertEqual(len(index),len(rules))
        self.assertEqual(set(index),{i for k,v in bound.items() if k in rules for i in v})
        for who in s['cast']:
            for n,pose in enumerate(P.NC.pose_slots()):
                suffix = '@'+who+f':{n:02d}'
                i, = bound['pose-renderer-mask'+suffix]
                layer, = bound['pose-layer'+suffix]
                self.assertIn(layer,graph[4][i])
                d = graph[1][i][0]['draws']
                self.assertEqual(d['actor'],work['actors'][who]['subject']['asset_actor'])
                self.assertEqual(d['item'],suites[who][pose][1][P._unit(d)]['job'])
                evidence, = bound['pose-evidence'+suffix]
                self.assertEqual(set(graph[5][evidence]),{i})
                self.assertNotIn(i,graph[4][evidence])
                final, = bound['articulation@'+who]
                self.assertIn(evidence,graph[4][final])

        a,b = s['cast']
        def one(stem,who=a,n=0):
            return bound[stem+'@'+who+f':{n:02d}'][0]
        mask = one('pose-renderer-mask')
        evidence = one('pose-evidence')
        for fault in ('other-actor','other-pose','guard-only-layer','wrong-job','draft','aliased-assembly',
                      'missing-guard','selected-renderer','wrong-observer','omitted-pose'):
            changed,roots,units,links = deepcopy((graph,actors,suites,packets))
            by,out,_,_,selected,guards = changed
            if fault=='draft':
                by[mask]['diagnostic'] = True
            elif fault=='missing-guard':
                guards[evidence].clear()
            elif fault=='selected-renderer':
                selected[evidence][mask] = guards[evidence].pop(mask)
            elif fault=='wrong-observer':
                links[one('pose-amodal-packet')] = one('pose-observer-job',b)
            elif fault=='omitted-pose':
                selected[bound['articulation@'+a][0]].pop(evidence)
            elif fault=='aliased-assembly':
                roots['assembly-jobs@'+b] = roots['assembly-jobs@'+a]
            elif fault=='wrong-job':
                group, = units[a][P.NC.pose_slots()[0]][1].values()
                group['job'] = '0'*64
            else:
                layer = one('pose-layer')
                old = selected[mask].pop(layer)
                if fault=='guard-only-layer':
                    guards[mask][layer] = old
                else:
                    other = one('pose-layer',b) if fault=='other-actor' else one('pose-layer',a,1)
                    selected[mask][other] = (other,out[other][0])
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                _,changed_index = T._index(work,changed)
                T._bindings(work,changed,roots,changed_index,units,links)


if __name__=='__main__':
    unittest.main()
