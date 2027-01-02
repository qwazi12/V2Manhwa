"""Prepare and continue synthetic stories through ordinary JSON declarations only.

The inputs are text, measured-shape metadata and the existing segment-model JSON.
No worker execution, authorization, signing, enrollment or private source read.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_layout_inputs as I, typed_local_requests as L
from regress import typed_stage_requests as S
from regress.source_fixture_helpers import pin
from studio import typed_plan_bindings as B

F, W, SP, RUN, PC = I.F, I.W, I.SP, I.RUN, B.PC


def fixture(test,story=F.A):
    old,home = F.Tests.home(test),F.Tests.home(test)
    prior,packet,pins = I.L.fixture(test,old,story)
    spec = I.entry(home,story,reversed(packet['metric_documents']))
    report,args = F.Tests.prepare(test,home,spec)
    _,prepared,_ = F.APP.prepared(*args)
    scope = F.load(report['outputs']['production-scope.json'])
    before = F.load(dict(path=old/'setup-project.json'))
    commands = I.relocate_pose_history(home,prior['stages'][len(before['stages']):])
    project = dict(prepared,stages=prepared['stages']+commands)
    layout = B.advance(project,home,packet,pins)
    test.assertEqual([q['mode'] for q in layout['requests']],list(SP.LM.MODES)*len(story))
    project = layout['project']
    graph = PC.project_structure(project,RUN.PL.POLICY,ROOT,home)
    inputs = local_packet(graph,layout,packet,pins)
    existing = {s['id'] for s in prepared['stages']}
    scope['project_sha256'] = PC.digest(project)
    scope['auxiliary'].extend(i for i in graph[0] if i not in existing)
    return home,project,scope,inputs,pins


def local_packet(graph,layout,packet,pins):
    """Inert layout returns for the declared metric graph. No stage or grant is issued."""
    out = graph[1]
    for items in out.values():
        for o in items:
            if o.get('source'):
                pins[o['id']] = pin(o['id'],o['kind'],o['hash'])
    audio, = out['src-audio-intent']
    model, = out['src-segment-model']
    inputs = dict(metric_work=packet['metric_work'],intrinsic=packet['intrinsic'],
                  metric_returns=[],segment_model=pins[model['id']],narrator_timing=None,
                  audio_intent=dict(pin=pins[audio['id']],raw=Path(audio['path']).read_bytes()))
    wp,work = SP.document(inputs['metric_work'],SP.M.KIND,pins)
    _,source = SP.document(packet['normalized'],'story-source',pins)
    _,reading = SP.document(packet['reading'],'story-reading',pins)
    assembly = SP.SA.compile(source,reading)
    for row,job,scene in zip(layout['scene_bindings'],work['scenes'],assembly['scenes']):
        # Documentary-shaped test controls only. No real layout or review is issued.
        i = row['metric_review']
        pins[i] = pin(i,SP.LM.REVIEW)
        proof = dict(scene=row['scene'],intent=SP.LM.intent(work,job),source_plan=scene['plan'],
                     stage=dict(samples_n=job['native_range'][1]-job['native_range'][0]+1))
        value = dict(format=SP.LM.AR,source_event=work['source_event'],work=wp,proof=proof,
                     authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',review=pins[i],
                     physical_state_verified=False,physical_support_verified=False,production_release=False)
        raw = W.canon(value)+b'\n'
        i = row['metric_return']
        pins[i] = pin(i,SP.LM.RETURN,W.sha(raw))
        inputs['metric_returns'].append(dict(scene=row['scene'],record=dict(pin=deepcopy(pins[i]),raw=raw)))
    return inputs


class Tests(unittest.TestCase):
    def test_two_locations_reach_closed_graph_without_claiming_approval(self):
        h,p,s,d,pins = fixture(self)
        result = B.advance(p,h,d,pins,scope=s)
        self.assertEqual(L.Tests.declared(self,h,p,d,pins),result['project'])
        self.assertFalse(result['actual_source_grant_verified'] or result['can_execute']
                         or result['production_release'] or result['media_authorized'])
        updated,scope = result['project'],result['scope']
        self.assertEqual(PC.scope_data(PC.canon(scope),PC.digest(scope),PC.canon(updated),updated),scope)
        self.assertFalse(set(B.GLOBAL)&set(scope['bindings']))
        rows = scope[B.FIELD]
        self.assertEqual(len(rows),2)
        graph = PC.project_structure(updated,RUN.PL.POLICY,ROOT,h)
        self.assertEqual(len(B.verify_scope(updated,scope,h,graph)),2*len(B.LOCAL))
        for r,x in zip(rows,result['ordinary_scenes']):
            self.assertEqual(r['scene'],x['scene'])
            self.assertEqual(r['plan'],x['plan'])
            for k,mode in B.MODES.items():
                st = graph[0][r['stages'][k]]
                self.assertEqual(RUN.coordinator_mode(st),mode)
                self.assertTrue(RUN.media_stage(st))
                self.assertFalse(st.get('diagnostic'))
        again = B.advance(updated,h,d,pins,scope=scope)
        self.assertEqual(again['requests'],[])
        self.assertEqual(again['scope'],scope)
        with self.assertRaises(ValueError):
            B.verify_scope(updated,scope,h,graph,manifest={'untrusted':True})

    def test_department_consumers_and_guarded_resume(self):
        from studio import department_stage_requests as DS, project_factory as PF
        h,p,s,d,pins = fixture(self)
        result = B.advance(p,h,d,pins,scope=s)
        doc,scope = result['project'],result['scope']
        source = F.load(dict(path=h/'setup-entry-report.json'))
        orders = F.load(source['outputs']['department-orders.json'])
        def prepare(project,s,roster=orders):
            return DS.prepare(project,h,roster,W.sha(PF.canon(roster)),
                              scope=(PC.canon(s),PC.digest(s)))
        report = prepare(doc,scope)
        self.assertFalse(report['execution_authorized'] or report['production_ready']
                         or report['media_authorized'] or report['production_release'])
        kinds = ('source-continuity-requirements','actor-visibility')
        batch = [q for q in report['bundle']['requests'] if q['mode'] in kinds]
        self.assertEqual(len(batch),2*len(scope[B.FIELD]))
        graph = B.DG.extend(doc,batch,h)['project']
        by,out,_,_,selected,guards = PC.project_structure(graph,RUN.PL.POLICY,ROOT,h)
        for local,scene in zip(scope[B.FIELD],report['scenes']):
            self.assertEqual(local['scene'],scene['scene'])
            self.assertEqual({k:v['stage'] for k,v in scene['local_inputs'].items()},local['stages'])
            self.assertIsNone(scene['roles']['plan']['proposal'])
            self.assertIsNone(scene['roles']['shots']['proposal'])
            cont,vis = [scene['roles'][k]['proposal'] for k in kinds]
            self.assertEqual(cont['inputs'],[local['plan']])
            camera = local['stages']['camera']
            rigs = [i for i,(_,o) in selected[camera].items() if o['kind']=='skeleton']
            self.assertEqual(vis['inputs'],[local['motion'],local['camera'],*rigs])
            self.assertEqual(set(guards[vis['id']]),set(guards[camera]))
            self.assertTrue(guards[camera])
            for q in (cont,vis):
                st = by[q['id']]
                self.assertFalse(st.get('diagnostic') or RUN.media_stage(st))
                self.assertEqual(list(selected[q['id']]),q['inputs'])
        # Existing proposals remain auxiliary for the global contract. Reconstruct
        # the same declarations on resume without inventing a singleton plan.
        saved = dict(scope,project_sha256=PC.digest(graph),
                     auxiliary=[*scope['auxiliary'],*[q['id'] for q in batch]])
        again = prepare(graph,saved)
        self.assertFalse([q for q in again['bundle']['requests'] if q['mode'] in kinds])
        for scene in again['scenes']:
            for k in kinds:
                self.assertEqual(scene['roles'][k]['status'],'DECLARED_NOT_APPROVED')
        for fault in ('reverse','offset','foreign-plan','omit-guard','order-seal'):
            bad = deepcopy(orders)
            a,b = bad['scenes']
            if fault=='reverse':bad['scenes'].reverse()
            if fault=='offset':b['clock']['editorial_offset_native']=0
            if fault=='foreign-plan':b['source_plan_sha256']=a['source_plan_sha256']
            r = next(o for o in a['orders'] if o['role']=='actor-visibility')
            if fault=='omit-guard':r['dependencies']['guards'].clear()
            if fault=='order-seal':r['order_sha256']='f'*64
            bad['orders_sha256']=DS.X.sha({k:v for k,v in bad.items() if k!='orders_sha256'})
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                prepare(doc,scope,bad)
        changed = deepcopy(graph)
        st = next(x for x in changed['stages'] if x['id']==vis['id'])
        st['guard_inputs'] = []
        with self.assertRaises((ValueError,RUN.Invalid)):
            prepare(changed,dict(saved,project_sha256=PC.digest(changed)))

    def test_preview_requires_the_same_scene_and_current_actor_scope(self):
        h,p,s,d,pins = fixture(self)
        result = B.advance(p,h,d,pins,scope=s)
        doc,scope = result['project'],result['scope']
        pair = (PC.canon(scope),PC.digest(scope))
        graph = PC.project_structure(doc,RUN.PL.POLICY,ROOT,h)
        orders = F.load(F.load(dict(path=h/'setup-entry-report.json'))['outputs']['department-orders.json'])
        keys = ('plan','stage','actor_binding','motion','camera')
        for r,record in zip(scope[B.FIELD],d['metric_returns']):
            raw = W.canon(W.exact_json(record['record']['raw'],'fixture')['proof']['source_plan'])
            for k in keys:
                i = r[k]
                o, = graph[1][r['stages'][k]]
                pins[i] = pin(i,o['kind'],W.sha(raw if k=='plan' else i.encode()))
        a,b = scope[B.FIELD]
        raw = W.canon(W.exact_json(d['metric_returns'][0]['record']['raw'],'fixture')['proof']['source_plan'])
        plan = dict(pin=pins[a['plan']],raw=raw)
        selected = {k:pins[a[k]] for k in keys}
        def bind(p,selection,scope_pair=pair):
            return B.preview_binding(doc,h,graph,orders['profile'],orders['scenes'][0],
                pins,p,dict(ordinary_scene_scope=selection),scope=scope_pair)
        self.assertEqual(bind(plan,selected),a['scene'])
        for k in keys:
            with self.subTest(foreign=k),self.assertRaises(ValueError):
                bind(plan,dict(selected,**{k:pins[b[k]]}))
        with self.assertRaises(ValueError):
            bind(plan,dict(selected,motion=dict(selected['motion'],version=2)))
        with self.assertRaises(ValueError):
            bind(plan,selected,None)
        with self.assertRaises(ValueError):
            bind(dict(plan,raw=raw+b'\n'),selected)

    def test_hold_and_missing_metric_return(self):
        h,prepared,s = S.Tests.prepare(self,F.A)
        row = S.Tests.propose(self,h,prepared,s)['plan']
        self.assertEqual(row['status'],'WAIT_LOCAL_PLAN')
        self.assertEqual(len(row[B.FIELD]),2)
        self.assertIn(SP.M.KIND,row['missing'])
        self.assertIn(SP.LM.RETURN,row['missing'])
        self.assertIsNone(row['proposal'])
        h,p,s,d,pins = fixture(self)
        d['metric_returns'].pop()
        held = B.advance(p,h,d,pins,scope=s)
        self.assertIsNone(held['project'])
        self.assertEqual(held['requests'],[])
        self.assertNotIn('scope',held)

    def test_replaced_reordered_and_unbound(self):
        h,p,s,d,pins = fixture(self)
        result = B.advance(p,h,d,pins,scope=s)
        doc,scope = result['project'],result['scope']
        graph = PC.project_structure(doc,RUN.PL.POLICY,ROOT,h)
        for fault in ('omit','duplicate','reverse','alias','order','location','actor','clock','auxiliary','global'):
            bad = deepcopy(scope)
            rows = bad[B.FIELD]
            a,b = rows
            if fault=='omit':rows.pop()
            if fault=='duplicate':rows[1]=a
            if fault=='reverse':rows.reverse()
            if fault=='alias':b['plan']=a['plan']
            if fault=='order':a['local_metric'],b['local_metric']=b['local_metric'],a['local_metric']
            if fault=='location':b['location']=a['location']
            if fault=='actor':a['actors']=b['actors']
            if fault=='clock':b['native_range'][0]+=1
            if fault=='auxiliary':bad['auxiliary'].append(a['stages']['plan'])
            if fault=='global':bad['bindings']['plan']=[a['stages']['plan']]
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                B.verify_scope(doc,bad,h,graph)
        for fault in ('guard','wrong','draft','duplicate','extra','camera','actor-packages'):
            bad = deepcopy(doc)
            by = {x['id']:x for x in bad['stages']}
            a,b = scope[B.FIELD]
            stage = by[a['stages']['plan']]
            if fault=='guard':stage['guard_inputs']=[stage['inputs'].pop()]
            if fault=='wrong':
                other = by[b['stages']['plan']]
                stage.update(inputs=other['inputs'],needs=other['needs'])
            if fault=='draft':stage['diagnostic']=True
            if fault=='duplicate':bad['stages'].append(deepcopy(stage))
            if fault=='extra':stage['run']=['{py}','studio/source_normalization.py','compile-plan']
            if fault=='camera':by[b['stages']['camera']]['guard_inputs']=[]
            if fault=='actor-packages':
                actor, = [x for x in by.values() if x.get('run',[None])[-1]==B.TL.AB.A.MODE]
                ids = actor['inputs']
                n = len(B.TL.AB.ROLES)
                ids[3:] = ids[3+n:]+ids[3:3+n]
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                graph2 = PC.project_structure(bad,RUN.PL.POLICY,ROOT,h)
                B.verify_scope(bad,dict(scope,project_sha256=PC.digest(bad)),h,graph2)
        for key in ('scene_bindings','ordinary_scenes'):
            changed = deepcopy(result)
            changed[key].reverse()
            with self.assertRaises(ValueError):
                B.from_result(p,h,d,pins,changed)
        d['metric_returns'].reverse()
        with self.assertRaises(ValueError):
            B.advance(p,h,d,pins,scope=s)


if __name__=='__main__':
    unittest.main(verbosity=2)
