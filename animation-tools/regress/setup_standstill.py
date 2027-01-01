"""Stage 1 standstill through prepare + repeated next-metadata at 24, 48 and 60.

The test never supplies a stage, order, binding or stage command. Only sealed
test records for actually declared metadata are possible. The planner takes
no simulated manifest, so an unobserved result remains explicitly unreached.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from regress import stage_one_coverage as S, design_work_inputs as D, typed_stage_requests as T
from regress.setup_standin_refusal import assert_refused
from regress.setup_reader_inputs import signed_inputs
from studio import production_contract as PC, setup_shortfall as M, run as RUN
from studio import provider_stage_requests as PS

F=S.F
SUMMARY=[]
SNAPSHOT=ROOT/'verification'/'setup-standstill.json'


def parents(r,required):
    return sorted(set(r.direct+r.guard_direct+r.ancestors+r.any_direct+r.any_ancestors) & required)


def records(project,scope,home,previous):
    """Bind only data outputs to the actual selected and guard hashes.

    Never create a supposed piece of media or consumer-approved record. No
    result is fed to a real worker, gate or signer as a production artifact.
    """
    graph=PC.project_structure(project,RUN.PL.POLICY,ROOT,home)
    by,out,_,_,selected,guards=graph
    claims={sid:k for k,ids in scope['bindings'].items() for sid in ids}
    found={}
    pending=set(by)
    while pending:
        ready=sorted(i for i in pending if pending.isdisjoint(by[i].get('needs',[])))
        PC.need(ready,'cyclic setup')
        for sid in ready:
            pending.remove(sid)
            stage=by[sid]
            if 'files' in stage:
                for o in out[sid]:
                    PC.need(o['source'] and PC.hash_ok(o['hash']),'unpinned source')
                    found[o['id']]=dict(id=o['id'],kind=o['kind'],sha256=o['hash'])
                continue
            PC.need(not RUN.media_stage(stage),'media boundary '+sid)
            for o in out[sid]:
                PC.need(Path(o['path']).suffix=='.json','unsupported non-JSON output '+o['kind'])
                def edges(rows):
                    return [dict(id=i,kind=found[i]['kind'],sha256=found[i]['sha256']) for i in rows]
                body=dict(format='setup-standin-1',id=o['id'],kind=o['kind'],stage=sid,
                          role=claims.get(sid),parents=edges(selected[sid]),guards=edges(guards[sid]),
                          authority='TEST_ONLY',execution_authorized=False,production_release=False)
                if body['role']=='source-normalized':
                    root,=body['parents']
                    item,=out[scope['bindings']['source'][0]]
                    raw=Path(item['path']).read_bytes()
                    PC.need(PC.sha(raw)==root['sha256']==scope['source_sha256'],'foreign source')
                    body['value']=F.story.text_source(raw.decode(),'typed story')
                found[o['id']]=dict(body,sha256=PC.digest(body))
    PC.need(all(found.get(k)==v for k,v in previous.items()),'previous graph records changed')
    return found


def partition(audit,req,rows,setup,profile):
    """Classify the actual frontier. Never infer a successful future offer."""
    roles=audit['roles']
    required=set(roles)
    missing={k for k,r in roles.items() if not r['stage_ids']}
    causes={k:sorted(set(parents(req[k],required)) & missing) for k in missing}
    affected=defaultdict(set)
    for role in missing:
        todo=causes[role].copy()
        while todo:
            dependency=todo.pop()
            if role not in affected[dependency]:
                affected[dependency].add(role)
                todo.extend(causes[dependency])
    providers=PS.role_kinds(req)
    result={}
    for name in sorted(missing):
        rule=req[name]
        row=rows.get(name,{})
        status=row.get('status','NO_PROPOSAL')
        planner=PC.expected_coordinator(name,source_mode='typed-text',**profile)
        local=[s['roles'][name] for s in setup if name in s['roles']]
        blocked=causes[name]
        reason=row.get('blocker') or status
        if rule.mode in M.INPUT:
            state='held_by_policy'
            reason='required supplied input'
        elif rule.mode=='diagnostic':
            state='outside_stage_1'
            reason='diagnostic only'
        elif name in providers and not rule.workers and not planner:
            state='no_planner'
        elif blocked:
            state='not_reached'
        elif status in ('WAIT_CURRENT_APPROVAL','SOURCE_OR_REVIEW_REQUIRED','SIGNED_MEDIA_SCOPE_REQUIRED',
                        'MEDIA_AUTHORIZATION_REQUIRED','DRAFT_ONLY'):
            state='held_by_policy'
        elif status in ('WAIT_LOCAL_PLAN','DECLARATION_HELD','EXACT_DECLARATION_HELD'):
            state='planner_refused'
            reason=row.get('blocker') or row.get('detail') or status
        elif not rule.workers and not planner:
            state='no_planner'
        elif status in ('WAIT_DEPENDENCIES','WAIT_EXACT_ANCESTRY'):
            state='planner_refused'
        elif any(r['status']=='MEDIA_AUTHORIZATION_REQUIRED' for r in local):
            state='held_by_policy'
            reason='current signed worker authorization'
        else:
            state='no_planner'
        result[name]=dict(state=state,reason=reason,requires=blocked,downstream=len(affected[name]))
    PC.need(set(result)==missing,'unclassified contract role')
    counts=Counter(r['state'] for r in result.values())
    by_impact=sorted((k for k,r in result.items() if r['state'] in ('no_planner','planner_refused')),
                     key=lambda k:(-result[k]['downstream'],k))
    groups=defaultdict(list)
    for role,r in result.items():
        groups[(r['state'],r['reason'])].append(role)
    ordered=[dict(role=k,downstream=result[k]['downstream']) for k in by_impact]
    details=[dict(state=state,reason=why,roles=names)
             for (state,why),names in sorted(groups.items())]
    return dict(counts={k:counts[k] for k in ('no_planner','planner_refused','held_by_policy',
                'outside_stage_1','not_reached')},blocking_order=ordered,groups=details)


def relocate(home, value):
    if isinstance(value,list):return [relocate(home,x) for x in value]
    if type(value) is not dict:return value
    if set(value)=={'path','sha256'}:
        src=Path(value['path'])
        raw=src.read_bytes()
        target=home/src.name
        PC.need(PC.sha(raw)==value['sha256'] and (not target.exists() or target.read_bytes()==raw),
                'changed or aliased reader source')
        return F.ref(home,src.name,raw)
    return {k:relocate(home,v) for k,v in value.items()}


class Tests(unittest.TestCase):
    def story(self,story,scenes):
        home=F.Tests.home(self)
        spec,_=F.fixture(home,scenes)
        if scenes==F.B:
            S.add_action(home,spec)
        spec,profile=D.entry(home,given=spec)
        report,args=F.Tests.prepare(self,home,spec)
        _,project,_=F.APP.prepared(*args)
        signed=signed_inputs(self,home,spec,project)
        home=F.Tests.home(self)
        spec=relocate(home,signed)
        report,args=F.Tests.prepare(self,home,spec)
        _,project,_=F.APP.prepared(*args)
        scope=F.load(report['outputs']['production-scope.json'])
        self.assertEqual(scope['rates'],[24,48,60])
        self.assertIn('reading-comparison',scope['bindings'])
        audit=M.measure(*args)
        self.assertEqual(audit['distinct']['missing_orders'],0)
        self.assertTrue(all(not r['missing_order_scenes'] for r in audit['roles'].values()))
        products=records(project,scope,home,{})
        rounds=[]
        for _ in range(len(audit['roles'])+1):
            result=T.Tests.compose(self,home,project,scope,1)
            new=result['project']
            stages=project['stages']
            self.assertEqual(new['stages'][:len(stages)],stages)
            self.assertEqual([s['id'] for s in new['stages'][len(stages):]],
                             [x['stage'] for x in result['added']])
            products=records(new,result['scope'],home,products)
            project,scope=new,result['scope']
            if not result['added']:
                self.assertFalse(result['limit_reached'])
                break
            rounds.append([r['role'] for r in result['added']])
        else:
            self.fail('automatic setup did not reach a fixed point')
        self.assertEqual(result['project_sha256'],audit['project_sha256'])
        self.assertEqual(result['scope_sha256'],audit['scope_sha256'])
        self.assertFalse(any(x.get('proposal') or x.get('proposals') for x in result['remaining']))
        source,=[v for v in products.values() if v.get('role')=='source-normalized']
        assert_refused(self,home,project,scope,source)
        req=PC.requirements('typed-text',cast=scope['cast'],rates=scope['rates'],**profile['production'])
        rows={r['role']:r for r in result['remaining']}
        self.assertEqual(len(rows),len(result['remaining']))
        decision=partition(audit,req,rows,report['department_stage_setup']['scenes'],profile['production'])
        self.assertEqual(sum(decision['counts'].values()),audit['distinct']['missing_stages']+
                         audit['distinct']['missing_inputs'])
        unbound=[k for g in decision['groups'] for k in g['roles']]
        self.assertEqual(len(unbound),len(set(unbound)))
        bound=sorted(set(audit['roles'])-set(unbound))
        self.assertEqual(set(bound),{k for k,r in audit['roles'].items() if r['stage_ids']})
        for rate in scope['rates']:
            self.assertTrue(any(req[k].rate==rate for k in audit['roles']))
        self.assertTrue({'reader-work-orders','reading-comparison','source-normalized'}<=set(bound))
        if scenes==F.A:
            self.assertEqual(rows['plan']['status'],'WAIT_LOCAL_PLAN')
        else:
            self.assertIn('design-work-orders',bound)
        summary=dict(story=story,rates=scope['rates'],rounds=rounds,offered=bound,
                     inputs=[k for k in bound if req[k].mode in M.INPUT],
                     missing_orders=audit['distinct']['missing_orders'],**decision)
        c=decision['counts']
        SUMMARY.append(story+' rates=24,48,60 rounds='+str(len(rounds))+' offered='+str(len(bound))+
                       ' '+' '.join(k+'='+str(v) for k,v in c.items()))
        return summary

    def test_automatic_setup_to_standstill(self):
        data=[self.story('two',F.A),self.story('one',F.B)]
        report=dict(format='setup-standstill-1',measurement='metadata declarations only',
                    tests_only=True,manual_count_after_all_dependencies=None,stories=data)
        if not SNAPSHOT.exists() or json.loads(SNAPSHOT.read_text(encoding='utf-8'))!=report:
            with tempfile.NamedTemporaryFile(mode='w',suffix='.json',prefix='setup-standstill-',delete=False) as f:
                json.dump(report,f,sort_keys=True,indent=1)
                f.write('\n')
                SUMMARY.append(f.name)
            if SNAPSHOT.exists():
                self.fail('setup evidence changed. Review the new role partitions in '+f.name)


if __name__=='__main__':
    result=unittest.main(verbosity=2,exit=False).result
    if result.wasSuccessful():
        for row in SUMMARY:print(row)
    sys.exit(0 if result.wasSuccessful() else 1)

