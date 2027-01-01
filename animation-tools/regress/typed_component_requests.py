"""Two original stories and inert metadata only. No identity, approvals or art.

The static recipe fragments contain only candidate names and pins. In
particular they cannot pass the live owner, private, geometry or pixel gates.
"""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_actor_requests as F
from studio import typed_component_requests as T

PC,TD,TA,TR = T.PC,T.TD,T.TA,T.TR
entry = F.D.F


def fixture(test):
    h,p,s,jobs = F.F.fixture(test)
    pack,pins = F._data(jobs)
    plan = TA.continuation(p,h,s,jobs,pack,pins)
    p,roles = plan['project'],plan['actor_stages']
    s = TA.runtime_scope(p,h)
    by,out = PC.project_structure(p,T.RUN.PL.POLICY,ROOT,h)[:2]

    def pin(sid,digest):
        o, = out[sid]
        pins[o['id']] = dict(id=o['id'],kind=o['kind'],version=1,fp=PC.digest([sid,digest]),sha256=digest)

    recipes = {}
    for target in plan['measurements']:
        who = target['source_entity']
        def one(stem):
            i, = roles[stem+'@'+who]
            return i
        root, = s['bindings'][T.ROLE+who]
        pin(root,out[root][0]['hash'])
        for stem in ('character-sheet','skeleton'):
            pin(one(stem),PC.digest(['missing geometry',one(stem)]))
        bindings = []
        for role,job in sorted(target['jobs'].items()):
            raw = pins[TR.raw_id(job)]
            bindings.append(dict(raw=raw,role=role,job=job,file=TA.DA.viewfile(role),sources=[]))
        for sid in roles['design-view@'+who]:
            pin(sid,pins[by[sid]['inputs'][1]]['sha256'])
        r = recipes[who] = dict(format=TA.DA.RECIPE,actor=target['actor'],state=target['state'],
             canonical_entity=target['canonical_entity'],job_set=pins[TD.JOB],pack=pins[TR.PACK],
             holds=[],art_approved=False,production_release=False,bindings=bindings,
             design_set=dict(assets=[]),character_sheet={})
        pin(one('design-recipe'),PC.sha(T.PF.canon(r)))
    return p,h,s,jobs,pack,pins,recipes


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare
    next_metadata = F.Tests.next_metadata
    compose = F.Tests.compose
    prepared = F.Tests.prepared

    def test_entry(self):
        rosters = []
        for story in (entry.A,[('studio','Kiro'),('harbour','Ana')]):
            h,p,s = self.prepared(story)
            by,out = PC.project_structure(p,T.RUN.PL.POLICY,ROOT,h)[:2]
            actors = TD._cast(p)
            refs = {k:v for k,v in s['bindings'].items() if k.startswith(T.ROLE)}
            self.assertEqual(set(refs),{T.ROLE+who for who in actors})
            rosters.append({v[0] for v in refs.values()})
            self.assertEqual(len(rosters[-1]),len(actors))
            self.assertFalse(rosters[-1].intersection(s['auxiliary']))
            dispatch = PC.strict(T.DWI._root(by,out,h,TD.DISPATCH))
            choices = PC.strict(T.DWI._root(by,out,h,TD.CHOICE))
            for who in actors:
                i, = refs[T.ROLE+who]
                a, = [r for r in choices['subjects'] if r['plan_subject']==who]
                self.assertEqual(i,'src-'+T._label(actors[who]))
                raw = T.DWI._root(by,out,h,i)
                doc = T.CJ.validate_intent(PC.strict(raw))
                self.assertEqual(doc['views'],list(T.CJ.VIEWS))
                self.assertEqual((doc['active_state'],doc['hair']['status']),(a['state'],a['hair']['status']))
                self.assertEqual(doc['hair']['source_fact'],T.SI.MODE)
                self.assertEqual(doc['model'],dispatch['model'])
                self.assertEqual(doc['canvas'],dispatch['canvas'])
                self.assertFalse(doc['props'])
            self.assertFalse(any(k.startswith(T.BATCH) for k in s['bindings']))
            changed = deepcopy(s)
            a,b = sorted(refs)
            changed['bindings'].update({a:refs[b],b:refs[a]})
            self.next_metadata(h,p,changed,status=3)
            self.assertFalse(list(h.rglob('*.png')))
        self.assertTrue(rosters[0].isdisjoint(rosters[1]))

    def test_component_batches(self):
        p,h,s,jobs,pack,pins,recipes = fixture(self)
        before = deepcopy(p)
        result = T.continuation(p,h,s,jobs,pack,pins,recipes)
        self.assertEqual(p,before)
        self.assertFalse(any(result[k] for k in ('can_execute','actual_source_grant_verified',
                          'provider_authorized','production_release','media_authorized','release_authorized')))
        self.assertEqual(len(result['requests']),len(s['cast']))
        by,out = PC.project_structure(result['project'],T.RUN.PL.POLICY,ROOT,h)[:2]
        roles = result['actor_stages']
        for who in s['cast']:
            sid, = roles[T.BATCH+who]
            st = by[sid]
            def one(stem):
                i, = roles[stem+'@'+who]
                return i
            intent, = s['bindings'][T.ROLE+who]
            self.assertEqual(T.RUN.coordinator_mode(st),'design-art-jobs')
            self.assertFalse(T.RUN.media_stage(st) or st['guard_inputs'])
            self.assertEqual(st['needs'][:7],[one('character-sheet'),one('skeleton'),one('design-recipe'),
                                              intent,T.SAS.SOURCE,TD.STORY,T.SI.MODE])
            self.assertEqual(st['inputs'],[out[i][0]['id'] for i in st['needs']])
            refs = st['inputs'][7:]
            self.assertTrue(set(refs)<=set(roles['design-view@'+who]))
            self.assertEqual({pins[i]['sha256'] for i in refs},T.CB._components(recipes[who],None))
            self.assertNotIn('design-adoption@'+who,roles)
        doc = result['project']
        # Older inert predecessors have deliberately absent billing workers.
        # Composition must preserve those refusals until the base is complete.
        a = entry.ref(h,'actors.json',p)
        b = entry.ref(h,'components.json',dict(format=TA.DG.RULES,requests=result['requests']))
        def refusals(item):
            try:
                T.RUN.load(item['path'],None,expected_project_sha=item['sha256'])
            except T.RUN.Invalid as e:
                return e.args[0]
            return []
        faults = refusals(a)
        self.assertEqual(refusals(entry.ref(h,'component-graph.json',doc)),faults)
        target = h/'successor.json'
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as err:
            rc = entry.APP.main(['compose','--project',a['path'],'--project-sha256',a['sha256'],
                                 '--requests',b['path'],'--requests-sha256',b['sha256'],'--output',str(target)])
        if faults:
            self.assertTrue(all('billing' in r or 'charge' in r or 'settled' in r for r in faults),faults)
            self.assertEqual(rc,2,err.getvalue())
            self.assertFalse(target.exists())
        else:
            self.assertEqual(rc,0,err.getvalue())
            self.assertEqual(PC.strict(target.read_bytes()),doc)
        replay = T.continuation(doc,h,TA.runtime_scope(doc,h),jobs,pack,pins,recipes)
        self.assertEqual((replay['requests'],replay['project']),([],doc))
        with self.assertRaises(ValueError):
            T.checked(None,p,h,s,[],{})

    def test_missing_and_swapped_inputs(self):
        p,h,s,jobs,pack,pins,recipes = fixture(self)
        plan = TA.continuation(p,h,s,jobs,pack,pins)
        a,b = sorted(recipes)
        roots = s['bindings']
        for fault in ('actor','source','root','scope','model','view','guard','pin','recipe','raw'):
            with self.subTest(fault=fault),self.assertRaises((ValueError,KeyError)):
                bad = deepcopy(recipes)
                current = deepcopy(pins)
                scope = deepcopy(s)
                source = deepcopy(jobs)
                if fault=='actor':
                    bad[a],bad[b] = bad[b],bad[a]
                elif fault=='source':
                    current[source['references'][0]['id']]['sha256'] = PC.digest('foreign')
                elif fault=='root':
                    del scope['bindings'][T.ROLE+a]
                elif fault=='scope':
                    scope['bindings'][T.ROLE+a] = roots[T.ROLE+b]
                elif fault=='model':
                    source['model']['model']='foreign'
                    source['jobs_sha256']=PC.digest({k:v for k,v in source.items() if k!='jobs_sha256'})
                elif fault=='view':
                    i = plan['actor_stages']['design-view@'+a][0]
                    current[i]['sha256'] = PC.digest('wrong candidate')
                elif fault=='guard':
                    st = next(v for v in p['stages'] if v['id']==roots[T.ROLE+a][0])
                    i = T.RUN.stage_artifact_ids(st,h)[0]
                    del current[i]
                elif fault=='pin':
                    current[plan['actor_stages']['skeleton@'+a][0]] = current[plan['actor_stages']['skeleton@'+b][0]]
                elif fault=='recipe':
                    del bad[a]
                else:
                    # Even a refreshed metadata digest cannot exchange actors' raw views.
                    bad[a]['bindings'][0]['raw']=bad[b]['bindings'][0]['raw']
                    current[plan['actor_stages']['design-recipe@'+a][0]]['sha256']=PC.sha(T.PF.canon(bad[a]))
                T.continuation(p,h,scope,source,pack,current,bad)

    def test_changed_declaration(self):
        p,h,s,jobs,pack,pins,recipes = fixture(self)
        doc = T.continuation(p,h,s,jobs,pack,pins,recipes)['project']
        scope = TA.runtime_scope(doc,h)
        for fault in ('sheet','reference','guard','intent'):
            candidate = deepcopy(doc)
            a,b = candidate['stages'][-2:]
            if fault=='guard':
                a['guard_inputs']=[a['inputs'].pop()]
            else:
                n={'sheet':0,'intent':3,'reference':-1}[fault]
                a['needs'][n]=b['needs'][n]
                a['inputs'][n]=b['inputs'][n]
            with self.subTest(fault=fault),self.assertRaises((ValueError,T.RUN.Invalid)):
                T.continuation(candidate,h,scope,jobs,pack,pins,recipes)


if __name__=='__main__':
    unittest.main()
