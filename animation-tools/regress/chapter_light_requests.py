"""Source-only chapter light routing. No worker runs or approval records."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'regress'), str(ROOT/'studio'), str(ROOT)]
from regress import chapter_pipeline_requests as F
from regress.source_fixture_helpers import pin
from studio import chapter_light_requests as LR, chapter_pipeline_requests as CP
from studio import lineage as LN, role_output as RO
from render import environment_frame_plan as E, native_light_authoring as NL
from motion import worker as W
from plan import schema as X


def proposal(home, args):
    g,data,inputs = F.fixture(home,args)
    inputs['audio_intent'] = F.intent(g,'wordless')
    # Static expected metadata shape from the existing continuation fixture.
    # There is no manifest, grant, actual source check or accepted design.
    w = CP.M.compile_scope(*data)
    w['actual_source_coverage_verified'] = True
    w['scope_sha256'] = X.sha({k:v for k,v in w.items() if k!='scope_sha256'})
    pp = g.stage('metric-work',CP.M.WORKER,CP.M.MODE,CP.M.declaration('metric-work'),
                 ['source-work','actor','environment','prop'])
    inputs['metric_work'] = g.doc(pp,w)
    inputs['segment_model'] = g.raw('model','data',W.sha(W.MODEL.read_bytes()),W.MODEL)
    inputs['metric_documents'] = {}
    inputs['world_evidence'] = {}
    for z in w['scenes']:
        key = z['scene']
        inputs['metric_documents'][key] = [g.raw(key+'-doc-'+str(i)) for i in range(5)]
        # Given, unopened document pins only. No author or reviewer decisions.
        inputs['world_evidence'][key] = {name:g.raw(key+'-'+name) for name in (
            'continuity_author_source','continuity_author_review',
            'world_directive_source','world_directive_review')}
    return g,data[3],inputs,CP.continuation(g.p,g.h,inputs,g.pins)


def projection(z, work, pins, metric):
    origin = next(r for r in work['scene_scope']['scenes'] if r['scene']==z['scene'])
    p = dict(origin='canonical-chapter-panels',scene=z['scene'],runtime=pins[z['runtime_plan']],
             metric_return=pins[z['local_metric']],work=pins[metric],source_event=work['source_event'],
             source=work['normalized'],reading=work['reading'],chapter_source=work['source'],
             chapter_record=work['chapter_record'],source_units=origin['source_units'],
             source_panels=origin['panel_ids'],source_panel_roles=origin['panel_roles'])
    sources = sorted([work['normalized'],pins[z['light_world_evidence']]],key=lambda q:q['id'])
    return dict(format=NL.RULES,layout=pins[z['background_layout']],sources=sources,
                source_projection=p,source_grant=dict(event=work['source_event']),
                source_claim_count=1,source_claims_sha256='7'*64,
                states=[dict(location='local',state='day',lighting='synthetic')],
                authority='CURRENT_LAYOUT_AUTHORING_REQUIREMENTS_ONLY',
                physical_light_verified=False,production_release=False)


class Tests(unittest.TestCase):
    def test_exact_static_request_design_and_hold(self):
        with tempfile.TemporaryDirectory() as t:
            for args in [('oak','Mira','waits',['shop','yard'],['cup','crate']),
                         ('ash','Niko','waits',['hall'],['clock'])]:
                g,work,inputs,out = proposal(Path(t).resolve(),args)
                self.assertEqual(len(out['scenes']),len(args[3]))
                by = {s['id']:s for s in out['project']['stages']}
                self.assertFalse(out['can_execute'])
                self.assertFalse(out['production_release'])
                paths = set()
                for z in out['scenes']:
                    self.assertEqual(z['world_evidence'],z['light_world_evidence'])
                    layout = z['background_layout']
                    refs = sorted([work['normalized']['id'],z['world_evidence']])
                    a,b = z['light_request'],z['light']
                    self.assertEqual(by[a]['inputs'],[layout,*refs])
                    self.assertEqual(by[b]['inputs'],[layout,a,*refs])
                    self.assertEqual(by[a]['makes'],[NL.declaration(a)])
                    self.assertEqual(by[b]['makes'],[dict(id=b,kind=E.LIGHT,path=RO.scoped(b,E.LIGHT_PATH))])
                    self.assertEqual(CP.RUN.coordinator_mode(by[a]),NL.REQUEST)
                    self.assertEqual(CP.RUN.coordinator_mode(by[b]),E.LIGHT)
                    paths.update(by[i]['makes'][0]['path'] for i in (a,b))
                self.assertEqual(len(paths),2*len(args[3]))
                repeat = CP.continuation(out['project'],g.h,inputs,g.pins)
                self.assertEqual(repeat['requests'],[])
                def forbidden(*unused):
                    self.fail('an unwitnessed proposal cannot supply a current lighting request')
                held = LR.registered(None,out['project'],out,work,g.pins,forbidden)
                self.assertEqual(set(held['lighting']),set(inputs['world_evidence']))
                for record in held['lighting'].values():
                    self.assertEqual(record['status'],'HELD')
                    self.assertIn('independently signed',record['reason'])
                absent = copy.deepcopy(inputs)
                last = out['scenes'][-1]['scene']
                absent['world_evidence'][last].pop('world_directive_review')
                incomplete = CP.continuation(g.p,g.h,absent,g.pins)
                self.assertTrue(any(h['scope']==last and 'lighting' in h['reason']
                                    for h in incomplete['holds']))
                for z in incomplete['scenes']:
                    self.assertEqual('light' in z,z['scene']!=last)
                    self.assertEqual('light_request' in z,z['scene']!=last)

    def test_wrong_evidence_and_ambiguous_reuse(self):
        with tempfile.TemporaryDirectory() as t:
            g,work,inputs,out = proposal(Path(t).resolve(),
                ('maple','Mira','waits',['shop','yard'],['cup','crate']))
            a,b = out['scenes']
            pins = dict(g.pins)
            for stage in out['project']['stages']:
                for o in stage.get('makes',[]):
                    pins.setdefault(o['id'],pin(o['id'],o['kind']))
            metric = out['global_roles']['metric_work']
            req,other = [projection(z,work,pins,metric) for z in (a,b)]
            grant = req['source_grant']
            LR.request_scope(a,work,pins,req,grant)
            for k in ('scene','runtime','metric_return','source_units','source_panels','source_panel_roles'):
                swapped = dict(req,source_projection=dict(req['source_projection'],
                               **{k:other['source_projection'][k]}))
                with self.subTest(field=k), self.assertRaises(ValueError):
                    LR.request_scope(a,work,pins,swapped,grant)
            for wrong in (dict(layout=other['layout']),dict(sources=other['sources']),
                          dict(sources=req['sources'][::-1]),dict(states=req['states']*2),
                          dict(source_grant=dict(event='elsewhere')),dict(source_claim_count=0),
                          dict(physical_light_verified=True),dict(production_release=True)):
                with self.subTest(field=next(iter(wrong))), self.assertRaises(ValueError):
                    LR.request_scope(a,work,pins,dict(req,**wrong),grant)
            for change in ('duplicate','swapped','guard-only','unscoped'):
                project = copy.deepcopy(out['project'])
                stage = next(s for s in project['stages'] if s['id']==b['light'])
                if change=='duplicate':
                    alias = 'another-light'
                    _,_,outputs = CP.DG.declaration(E.LIGHT,alias,dict(output_id=alias,scoped=True))
                    project['stages'].append(dict(stage,id=alias,makes=outputs))
                elif change=='swapped':
                    for field in ('inputs','needs'):
                        keys = stage[field]
                        keys[keys.index(b['world_evidence'])] = a['world_evidence']
                elif change=='guard-only':
                    stage['inputs'].remove(b['world_evidence'])
                else:
                    stage['makes'][0]['path'] = E.LIGHT_PATH
                with self.subTest(change=change), self.assertRaises(ValueError):
                    CP.continuation(project,g.h,inputs,g.pins)

    def test_native_worker_receipt_is_bound_to_actual_rosters(self):
        selected = [pin('layout','background-layout'),pin('request',NL.REQUEST),
                    pin('story','story-source'),pin('world',LR.WSP.KIND)]
        inputs = sorted(selected,key=lambda p:p['id'])
        guards = [pin('src:render/environment_frame_plan.py','code')]
        worker,dept,makes = CP.DG.declaration(E.LIGHT,'light',dict(output_id='light',scoped=True))
        stage = dict(id='light',department=dept,run=['{py}',worker,E.LIGHT],makes=makes,
                     inputs=[p['id'] for p in selected],needs=[p['id'] for p in selected])
        o = makes[0]
        files = {o['path']:dict(bytes=123,sha256='8'*64)}
        w = dict(format=E.RULES,mode=E.LIGHT,output=dict(o,sha256='8'*64),
                 selected=selected,guards=guards,source_intent=selected[1],states=1,
                 physical_light_approved=False,production_eligible=False,
                 authority='SIGNED_AUTHOR_LIGHT_DESIGN_ONLY')
        self.assertTrue(LN.environment_matches(stage,w,files,inputs,guards))
        self.assertFalse(LR.native_receipt(stage,w,files))
        self.assertFalse(LN.environment_matches(stage,w,files,inputs,[]))
        self.assertFalse(LN.environment_matches(stage,w,files,inputs[1:],guards))
        self.assertFalse(LN.environment_matches(stage,w,{o['path']:dict(bytes=0,sha256='8'*64)},inputs,guards))
        for wrong in (dict(source_intent=selected[0]),dict(states=True),dict(physical_light_approved=True),
                      dict(production_eligible=True),dict(output=dict(o,sha256='9'*64)),
                      dict(selected=selected[:2]+selected[2:][::-1]),dict(extra=True)):
            self.assertFalse(LN.environment_matches(stage,dict(w,**wrong),files,inputs,guards))
        for role,index,field,value in (('selected',2,'version',2),('guards',0,'fp','9'*64),
                                       ('selected',1,'kind','environment-light-intent')):
            bad = copy.deepcopy(w)
            bad[role][index][field] = value
            self.assertFalse(LN.environment_matches(stage,bad,files,inputs,guards))


if __name__=='__main__':
    unittest.main()
