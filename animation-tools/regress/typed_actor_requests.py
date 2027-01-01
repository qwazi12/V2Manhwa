"""Inert typed source JSON, synthetic pins and graph declarations only.

No payload is decoded, no signer or private worker is invoked. The structural
measurement fixture deliberately lacks the geometry for an actual C2 recipe.
"""
from copy import deepcopy
import contextlib
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_design_requests as D, typed_return_requests as F
from studio import typed_actor_requests as T

TD,TR,DD,DR,GO,PC = T.TD,T.TR,T.DD,T.DR,T.GO,T.PC


def _data(jobs):
    def pin(i,kind,doc=None):
        digest = PC.digest(i) if doc is None else PC.sha(PC.canon(doc)+b'\n')
        return dict(id=i,kind=kind,version=1,fp=PC.digest([i,digest]),sha256=digest)
    pins = {p['id']:p for p in [jobs['intent'],jobs['work_order'],*jobs['references']]}
    pins[T.SAS.SOURCE] = pin(T.SAS.SOURCE,T.SAS.SOURCE)
    jp = pins[TD.JOB] = pin(TD.JOB,DD.JOB_KIND,jobs)
    bp = pins[TR.BATCH] = pin(TR.BATCH,DD.RETURN_KIND)
    rows = []
    for j in jobs['jobs']:
        i = TR.raw_id(j['id'])
        r = pins[i] = pin(i,DD.RAW_KIND)
        rows.append((j,r,dict(canvas=j['canvas'],sha256=r['sha256'],
                              decoded_pixel_sha256=PC.digest(['inert',j['id']]))))
    pack = DR.complete_document(jp,jobs,[(bp,rows)])
    pins[TR.PACK] = pin(TR.PACK,DR.PACK_KIND,pack)
    return pack,pins


def _measurements(jobs,pack,pins):
    inputs = sorted([pins[TD.JOB],pins[TR.PACK],pins[T.SAS.SOURCE],*jobs['references']],
                    key=lambda p:p['id'])
    raw = {x['job']:x['raw'] for x in pack['items']}
    entries = []
    for target in T.requirements(jobs):
        roles,extra = [],{}
        for role,i in target['jobs'].items():
            roles.append(dict(role=role,job=i,raw=raw[i]))
            if role.startswith('foot:'):
                extra[role] = dict(ankle=[1,1],heel=[2,2],toe=[3,3])
            if role.startswith('expression:'):
                extra[role] = dict(left_eye=[1,1],right_eye=[2,2],mouth_center=[3,3])
        identity = {k:target[k] for k in ('actor','canonical_entity','state')}
        obs = dict(format=T.DA.OBS,pack=pins[TR.PACK],job_set=pins[TD.JOB],roles=roles,**identity)
        packet = dict(format=GO.INPUT,mode=GO.C2,inputs=inputs,observation=obs,supplemental_landmarks=extra)
        entries.append(dict(output_id=target['output_id'],packet=packet))
    return dict(format=T.FORMAT,entries=entries),inputs


class Tests(unittest.TestCase):
    home = D.Tests.home
    prepare = D.Tests.prepare
    next_metadata = D.Tests.next_metadata
    compose = D.Tests.compose
    prepared = D.Tests.prepared

    def test_prepared_cast_to_exact_private_declarations(self):
        h,p,s,jobs = F.fixture(self)
        pack,pins = _data(jobs)
        before = deepcopy(p)
        result = T.continuation(p,h,s,jobs,pack,pins)
        self.assertEqual(p,before)
        self.assertFalse(any(result[k] for k in ('can_execute','actual_source_grant_verified',
                          'provider_authorized','production_release','media_authorized','release_authorized')))
        self.assertEqual(len(s['cast']),2)
        self.assertTrue(result['holds'])
        rows = result['actor_stages']
        targets = result['measurements']
        self.assertEqual([r['source_entity'] for r in targets],sorted(s['cast']))
        self.assertEqual(len(result['requests']),sum(2+len(T.SUCCESSORS)+len(r['jobs']) for r in targets))
        by = {st['id']:st for st in result['project']['stages']}
        for target in targets:
            def one(name):
                i, = rows[name+'@'+target['source_entity']]
                return i
            obs,recipe = one('design-observation'),one('design-recipe')
            self.assertEqual(obs,target['output_id'])
            self.assertTrue(T.RUN.media_stage(by[obs]) and T.RUN.media_stage(by[recipe]))
            parents = [TD.JOB,TR.PACK,T.SAS.SOURCE,by[TD.JOB]['inputs'][2],T.SI.MODE]
            self.assertEqual(by[obs]['inputs'],parents)
            self.assertEqual(by[recipe]['inputs'],parents+[obs])
            views = rows['design-view@'+target['source_entity']]
            self.assertEqual([by[v]['inputs'] for v in views],
                             [[recipe,TR.raw_id(i)] for _,i in sorted(target['jobs'].items())])
            self.assertEqual(by[one('c2-package')]['inputs'],[recipe,*views])
            self.assertEqual(by[one('skeleton')]['inputs'],[one('character-sheet')])
            self.assertEqual(by[one('articulation-orders')]['inputs'],[one('character-sheet'),one('skeleton')])
            self.assertIn(one('c2-sheet-signature'),by[one('character-sheet')]['inputs'])
            self.assertNotIn('design-adoption@'+target['source_entity'],rows)
        self.assertEqual(sum(o['kind']==DR.PACK_KIND for st in by.values() for o in st.get('makes',[])),1)
        # Every upstream stage must now pass the actual project loader before composition.
        a = D.F.ref(h,'actor-project.json',p)
        b = D.F.ref(h,'actor-requests.json',dict(format=T.DG.RULES,requests=result['requests']))
        doc = result['project']
        for ref,expected in ((a,p),(D.F.ref(h,'actor-graph.json',doc),doc)):
            loaded,_,_ = T.RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
            self.assertEqual(loaded,expected)
        target = h/'actor-proposal.json'
        stdout,stderr = io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
            rc = D.F.APP.main(['compose','--project',a['path'],'--project-sha256',a['sha256'],
                               '--requests',b['path'],'--requests-sha256',b['sha256'],'--output',str(target)])
        self.assertEqual(rc,0,stderr.getvalue())
        self.assertEqual(PC.strict(target.read_bytes()),doc)
        broken = deepcopy(p)
        settled, = [row for row in broken['stages'] if any(
            o['kind']==DR.EVIDENCE['settlement_attestation'] for o in row.get('makes',()))]
        settled['inputs'].pop()
        wrong = D.F.ref(h,'bad-billing.json',broken)
        with self.assertRaises(T.RUN.Invalid):
            T.RUN.load(wrong['path'],None,expected_project_sha=wrong['sha256'])
        refused = h/'refused.json'
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(stderr):
            rc = D.F.APP.main(['compose','--project',wrong['path'],'--project-sha256',wrong['sha256'],
                               '--requests',b['path'],'--requests-sha256',b['sha256'],'--output',str(refused)])
        self.assertEqual(rc,2,stderr.getvalue())
        self.assertIn('REFUSED:',stderr.getvalue())
        self.assertFalse(refused.exists())
        self.assertEqual(T.after_run(None,p,h,None,s['project_sha256'],[])['status'],'HELD')
        scope = T.runtime_scope(doc,h)
        replay = T.continuation(doc,h,scope,jobs,pack,pins)
        self.assertEqual(replay['requests'],[])
        self.assertEqual(doc,replay['project'])
        with self.assertRaises(ValueError):
            T.checked(None,p,h,s)
        self.assertFalse(list(h.rglob('*.png')))

    def test_actor_packets_share_one_verdict_without_exchanging_evidence(self):
        h,p,s,jobs = F.fixture(self)
        pack,pins = _data(jobs)
        targets = T._complete(jobs,pack,pins)
        bundle,inputs = _measurements(jobs,pack,pins)
        self.assertTrue(T.shared([i['id'] for i in inputs],GO.C2))
        self.assertFalse(T.shared([TD.JOB],GO.C3))
        self.assertFalse(T.shared(['ordinary-singleton'],GO.C2))
        packets = T._entries(bundle,targets,jobs,pack,inputs)
        self.assertEqual(list(packets),[t['output_id'] for t in targets])
        self.assertEqual(len(packets),2)
        # Passing the roster check cannot manufacture owner or anatomy data.
        for packet in packets.values():
            with self.assertRaises(ValueError):
                T._recipe(packet,{},jobs,pack)
        for fault in ('missing','repeated','swapped','identity','wrong raw','missing role',
                      'wrong input','wrong landmark','old singleton','extra'):
            with self.subTest(fault=fault):
                bad = deepcopy(bundle)
                x,y = bad['entries']
                obs = x['packet']['observation']
                if fault=='missing':
                    bad['entries'].pop()
                elif fault=='repeated':
                    bad['entries'][1] = x
                elif fault=='swapped':
                    bad['entries'].reverse()
                elif fault=='identity':
                    x['packet'] = y['packet']
                elif fault=='wrong raw':
                    obs['roles'][0]['raw'] = y['packet']['observation']['roles'][0]['raw']
                elif fault=='missing role':
                    obs['roles'].pop()
                elif fault=='wrong input':
                    x['packet']['inputs'][0]['version'] += 1
                elif fault=='wrong landmark':
                    next(iter(x['packet']['supplemental_landmarks'].values())).clear()
                elif fault=='old singleton':
                    bad = x['packet']
                else:
                    x['approved'] = True
                with self.assertRaises(ValueError):
                    T._entries(bad,targets,jobs,pack,inputs)

    def test_incomplete_or_swapped_original_returns_cannot_unlock_slots(self):
        _,_,_,jobs = F.fixture(self)
        pack,pins = _data(jobs)
        for fault in ('missing','duplicate','wrong raw','wrong batch','unknown role','stale raw',
                      'approved','stale source','stale pack','repeated measurement'):
            with self.subTest(fault=fault):
                bad,current = deepcopy(pack),deepcopy(pins)
                x,y = bad['items'][:2]
                if fault=='missing':
                    bad['items'].pop()
                elif fault=='duplicate':
                    bad['items'][-1] = x
                elif fault=='wrong raw':
                    x['raw'],y['raw'] = y['raw'],x['raw']
                elif fault=='wrong batch':
                    x['batch']['version'] += 1
                elif fault=='unknown role':
                    x['role'] = 'foreign'
                elif fault=='stale raw':
                    current[x['raw']['id']]['fp'] = '0'*64
                elif fault=='approved':
                    bad['art_approved'] = True
                elif fault=='stale source':
                    current[T.SI.MODE]['version'] += 1
                elif fault=='stale pack':
                    current[TR.PACK]['sha256'] = '0'*64
                else:
                    x['measurement']['decoded_pixel_sha256'] = y['measurement']['decoded_pixel_sha256']
                if fault!='stale pack':
                    current[TR.PACK]['sha256'] = PC.sha(PC.canon(bad)+b'\n')
                with self.assertRaises(ValueError):
                    T._complete(jobs,bad,current)

    def test_wrong_reused_stage_and_guard_only_return(self):
        h,p,s,jobs = F.fixture(self)
        pack,pins = _data(jobs)
        plan = T.continuation(p,h,s,jobs,pack,pins)
        for fault in ('guard','wrong actor','duplicate','unknown producer','invented order'):
            with self.subTest(fault=fault):
                doc = deepcopy(plan['project'])
                by = {st['id']:st for st in doc['stages']}
                a,b = sorted(s['cast'])
                view = by[plan['actor_stages']['design-view@'+a][0]]
                other = by[plan['actor_stages']['design-view@'+b][0]]
                if fault=='guard':
                    view['guard_inputs'] = [view['inputs'].pop()]
                elif fault=='wrong actor':
                    view['inputs'][1] = view['needs'][1] = other['inputs'][1]
                elif fault=='duplicate':
                    q = deepcopy(plan['requests'][0])
                    q['id'] = q['params']['output_id'] = 'unauthorized-observation'
                    doc = T.DG.extend(doc,[q],h)['project']
                elif fault=='unknown producer':
                    view['diagnostic'] = True
                else:
                    doc['character_order_scope']['actors'][a]['order_sha256'] = '1'*64
                with self.assertRaises((ValueError,T.RUN.Invalid)):
                    T.continuation(doc,h,s,jobs,pack,pins)

    def test_only_complete_component_inputs_can_propose_guarded_assembly(self):
        h,p,s,jobs = F.fixture(self)
        pack,pins = _data(jobs)
        plan = T.continuation(p,h,s,jobs,pack,pins)
        work = T.CSR._current(s,p['character_order_scope'])
        by = {st['id']:st for st in plan['project']['stages']}
        for who in s['cast']:
            def row(stem):
                i, = plan['actor_stages'][stem+'@'+who]
                return [(i,by[i]['makes'][0])]
            slots = {stem+'@'+who:row(stem) for stem in
                     ('character-sheet','skeleton','design-recipe','articulation-orders')}
            with self.assertRaises((KeyError,ValueError)):
                T._adoption_requests(work,who,deepcopy(slots))
            # Names and kinds only to exercise the native request constructor.
            # Neither these two inputs nor any C3 approvals are registered.
            for stem,kind in [('component-recipe',T.A.CC.RECIPE_KIND),('multiview',T.A.CC.MULTI_KIND)]:
                i = 'inert-'+PC.digest([who,stem])[:30]
                slots[stem+'@'+who] = [(i,dict(id=i,kind=kind))]
            requests = T._adoption_requests(work,who,slots)
            adopt,assembly = requests[-2:]
            self.assertEqual([r['mode'] for r in requests],
                             ['canonical-asset-catalog','canonical-asset-pack',T.A.CC.LINK_KIND,
                              T.DA.ADOPT_KIND,T.A.AP.JOBS])
            self.assertNotIn(adopt['id'],assembly['inputs'])
            self.assertEqual(set(assembly['needs'])-set(assembly['inputs']),{adopt['id']})
            self.assertEqual(len(assembly['inputs']),6)
            self.assertEqual(len(adopt['inputs']),5)
            self.assertIn(row('design-recipe')[0][0],adopt['inputs'])
            self.assertIn(row('articulation-orders')[0][0],assembly['inputs'])


if __name__=='__main__':
    unittest.main()
