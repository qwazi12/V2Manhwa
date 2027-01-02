"""Static declarations for two typed story graphs. Temporary text and JSON only.

All metric and actor data are inert. No actual rig, pose, media, signatures,
private worker calls or approvals are made. RUN.load reads back declarations.
"""
from copy import deepcopy
import contextlib
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from regress import typed_metric_requests as TM
from regress.source_fixture_helpers import pin
from studio import typed_layout_requests as T

LM, SP, W, F, RUN = T.LM, T.SP, T.W, TM.F, T.RUN


def fixture(test,home,scenes,*,metric=None):
    project, package, pins = TM.fixture(test,home,scenes) if metric is None else metric
    prior = TM.T.continuation(project,home,package,pins)
    project = prior['project']
    _, design = SP.document(package['source_work'],T.SAS.WORK,pins)
    _, author = SP.document(package['owner_intent'],T.A.OA.KIND,pins)
    jobs, choices = T.A.source_actors(design,author)
    spec = F.load({'path':home/'spec.json'})
    text = Path(spec['source']['ref']['path']).read_text(encoding='utf8')
    pair = spec['reader_pair']
    source = F.story.text_source(text,'typed story')
    reading = F.RD.compare(text,[Path(pair[k]['path']).read_bytes() for k in ('first','second')],
                           F.load(pair['register']),review=F.load(spec['reading_review']))['reading']

    def record(i, kind, doc):
        raw = W.canon(doc)+b'\n'
        p = pin(i,kind,W.sha(raw))
        if i in pins:
            test.assertEqual(pins[i],p)
        pins[i] = p
        return dict(pin=deepcopy(p),raw=raw)

    inputs = dict(source_work=package['source_work'],normalized=record('story-source','story-source',source),
                  reading=record('story-reading','story-reading',reading),
                  prop_binding=None,prop_geometry=None,metric_documents=[])
    rows = []
    # The metric planner supplies one ordered package per canonical actor.
    # Discover it without relying on the short IDs of the original fixture.
    actor_stage, = [st for st in project['stages'] if st['id']==prior['actor_binding']]
    recipients = sorted(j['subject']['canonical_entity'] for j in jobs.values())
    members = actor_stage['inputs'][3:]
    width = len(T.A.ROLES)
    test.assertEqual(len(members),width*len(recipients))
    for who,j in sorted(jobs.items()):
        start = width*recipients.index(j['subject']['canonical_entity'])
        assets = {k:pins[i] for k,i in zip(T.A.ROLES,members[start:start+width],strict=True)}
        test.assertEqual({k:p['kind'] for k,p in assets.items()},T.A.ROLES)
        subject = {k:v for k,v in j['subject'].items() if k!='kind'}
        rows.append(dict(**subject,source_work_job=j['job_id'],state=choices[who]['state'],
                         height_m=choices[who]['metric']['height_m'],source_geometry_sha256=assets['rig']['sha256'],
                         pose_count=len(TM.T.pose_slots()),**assets))
    dp = inputs['source_work']['pin']
    actor = dict(format=T.A.RULES,source_work=dp,source_authority=design['source_authority'],
                 source=design['source'],source_event=design['source_event'],actors=rows,
                 owner_intent=package['owner_intent']['pin'],metric_placement=False,
                 physical_state_verified=False,provider_authorized=False,production_release=False,
                 authority='APPROVED_CURRENT_SOURCE_ACTOR_INTRINSIC_IDENTITY_AND_RIG_ONLY_NO_PLACEMENT_OR_PHYSICAL_STATE')
    inputs['actor_binding'] = record(prior['actor_binding'],T.A.KIND,actor)
    combined = SP.I.combine(design,dp,actor,inputs['actor_binding']['pin'])
    inputs['intrinsic'] = record(prior['intrinsic'],SP.I.KIND,combined)
    work = SP.M.compile(source,reading,design['normalized'],design['reading'],design,dp,combined,
                        inputs['intrinsic']['pin'])
    inputs['metric_work'] = record(prior['metric_work'],SP.M.KIND,work)

    def root(label,doc):
        sid = 'local-'+str(n)+'-'+label
        ref = F.ref(home,sid+'.json',W.canon(doc)+b'\n')
        path = ref['path']
        st = dict(id=sid,department='intake',kind='data',files=[path],
                  assets={path:{'sha256':ref['sha256'],'is':'inert documentary source fixture'}})
        project['stages'].append(st)
        i, = RUN.stage_artifact_ids(st,home)
        inputs['metric_documents'].append(record(i,'data',doc))
        return i

    for n,(job,scene) in enumerate(zip(work['scenes'],SP.SA.compile(source,reading)['scenes'])):
        a, = job['actor_intrinsics']
        who = a['source_entity']
        surface = scene['plan']['places'][0]['surfaces'][0]['id']
        kit = dict(format=LM.LA.LA.FORMAT,source='disposable measured room '+str(n),clearance_m=.03,
                   objects=[dict(id='floor',static=True,p=[0,0,0],q=[1,0,0,0])],
                   surfaces={surface:dict(object='floor',local=[[-7,0,-7],[-7,0,7],[7,0,7],[7,0,-7]],
                                          friction=dict(value=.8,source='fixture'),source='fixture')},
                   anchors={'start':dict(surface=surface,polygon_xz=[[-1,-1],[-1,1],[1,1],[1,-1]],
                                         role='entry',source='fixture')},routes={},
                   default_facing={'start':dict(bearing_deg=0.)},action_bindings={})
        # Raised places require an independently measured lower surface.
        # Account for every surface before enumerating calibration leaves.
        for index,other in enumerate(scene['plan']['places'][0]['surfaces'][1:],1):
            name = 'support-'+str(index)
            kit['objects'].append(dict(id=name,static=True,p=[0,-3*index,0],q=[1,0,0,0]))
            kit['surfaces'][other['id']] = dict(kit['surfaces'][surface],object=name)
        binding = dict(format=LM.LA.LR.FORMAT,bindings={who:'rig'},rig_sha256={'rig':a['rig']['sha256']})
        intent = LM.intent(work,job)
        values, leaves = {}, []
        for role, data in [('kit',kit),('bindings',binding),('props',dict(props={}))]:
            for path,v in LM.LA.leaves(data):
                values[role+path] = v
                leaves.append(dict(role=role,path=path,measurement=role+path))
        unit = scene['source']['units'][0]
        cal = root('cal',dict(format=LM.LA.CAL,origin='disposable synthetic measurements only',
            basis='rh-yup-m',units=W.UNITS,source_unit=unit['id'],quote=unit['text'],
            span=[0,len(unit['text'])],method='surveyed-metric',values=values,scene_intent=intent))
        claims = dict(format=LM.LA.CLAIMS,fields=[dict(r,calibration=cal) for r in leaves])
        root('packet',dict(format=LM.PACKET,intent=intent,kit=root('kit',kit),binding=root('binding',binding),
                           claims=root('claims',claims),calibrations=[cal]))
    return project,inputs,pins


class Tests(unittest.TestCase):
    def test_current_local_metric_declarations(self):
        for story in (F.A,F.B):
            home = F.Tests.home(self)
            project, inputs, pins = fixture(self,home,story)
            before = deepcopy(project)
            result = T.continuation(project,home,inputs,pins)
            self.assertEqual(project,before)
            self.assertFalse(any(result[k] for k in ('actual_source_grant_verified','can_execute',
                             'media_authorized','provider_authorized','production_release')))
            self.assertEqual([q['mode'] for q in result['requests']],list(LM.MODES)*len(story))
            for n,b in enumerate(result['scene_bindings']):
                review, returned = result['requests'][2*n:2*n+2]
                self.assertEqual(review['inputs'][0],inputs['metric_work']['pin']['id'])
                self.assertEqual(set(review['inputs'][1:-2]),{e['pin']['id']
                                 for e in inputs['metric_documents'][n*5:n*5+5]})
                self.assertEqual(review['inputs'][-2:],['actor-'+str(n)+'-'+k for k in ('rig','articulation')])
                self.assertEqual(returned['inputs'],[b['metric_review']])
                self.assertEqual(returned['id'],b['metric_return'])

            def encode(env):
                return None if env is None else dict(pin=env['pin'],raw_utf8=env['raw'].decode())
            args = {k:encode(v) for k,v in inputs.items() if k!='metric_documents'}
            args['metric_documents'] = [encode(v) for v in reversed(inputs['metric_documents'])]
            request = dict(format=SP.REQUEST_FORMAT,source_event='inert-event',current_pins=pins,inputs=args)
            p = F.ref(home,'after-metric-work.json',project)
            q = F.ref(home,'layout-inputs.json',request)
            output = home/'layouts.json'
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                rc = F.APP.main(['continue-scene','--project',p['path'],'--project-sha256',p['sha256'],
                                 '--request',q['path'],'--request-sha256',q['sha256'],'--output',str(output)])
            self.assertEqual(rc,0,stderr.getvalue())
            report = W.exact_json(stdout.getvalue().encode(),'static continuation report')
            self.assertFalse(report['release_authorized'] or report['media_authorized'])
            actual, *_ = RUN.load(output,None,expected_project_sha=report['project_sha256'])
            self.assertEqual(actual,result['project'])
            self.assertTrue(all(RUN.media_stage(s) for s in actual['stages'][-len(result['requests']):]))
            self.assertEqual(T.continuation(actual,home,inputs,pins)['requests'],[])
            with self.assertRaises(ValueError):
                SP.decode_request(dict(request,source_event='foreign'))

    def test_wrong_roots_or_scene_hold_every_request(self):
        home = F.Tests.home(self)
        base = fixture(self,home,F.A)
        for fault in ('packet','missing','duplicate','rig','claim','calibration','scene','stale','guard','source'):
            with self.subTest(fault=fault):
                project, inputs, pins = deepcopy(base)
                docs = inputs['metric_documents']
                stages = {s['id']:s for s in project['stages']}
                if fault in ('packet','missing'):
                    docs.pop(-1 if fault=='packet' else -2)
                    held = T.continuation(project,home,inputs,pins)
                    self.assertIsNone(held['project'])
                    self.assertEqual(held['requests'],[])
                    continue
                if fault=='duplicate':
                    docs.append(docs[0])
                if fault=='stale':
                    pins['actor-1-articulation']['version'] += 1
                if fault=='guard':
                    st = stages[inputs['metric_work']['pin']['id']]
                    st['guard_inputs'] = [st['inputs'].pop()]
                if fault=='source':
                    project['source']['origin'] = 'unrelated'
                if fault in ('rig','claim','calibration','scene'):
                    n = {'rig':2, 'claim':3, 'calibration':0, 'scene':4}[fault]
                    env = docs[n]
                    doc = W.exact_json(env['raw'],'current document')
                    if fault=='rig':
                        doc['rig_sha256']['rig'] = pins['actor-1-rig']['sha256']
                    if fault=='claim':
                        doc['fields'].pop()
                    if fault=='calibration':
                        doc['scene_intent'] = W.exact_json(docs[5]['raw'],'foreign calibration')['scene_intent']
                    if fault=='scene':
                        doc['binding'] = docs[7]['pin']['id']
                    previous = env['raw']
                    env['raw'] = W.canon(doc)+b'\n'
                    i = env['pin']['id']
                    st = stages['local-0-'+('cal','kit','binding','claims','packet')[n]]
                    path = Path(st['files'][0])
                    F.ref(home,path.name,env['raw'])
                    st['assets'][str(path)]['sha256'] = pins[i]['sha256'] = env['pin']['sha256'] = W.sha(env['raw'])
                with self.assertRaises(ValueError):
                    T.continuation(project,home,inputs,pins)
                if fault in ('rig','claim','calibration','scene'):
                    F.ref(home,path.name,previous)


if __name__=='__main__':
    unittest.main(verbosity=2)
