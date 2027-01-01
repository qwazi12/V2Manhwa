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
    commands = [s for s in prior['stages'][len(before['stages']):] if 'run' in s]
    project = dict(prepared,stages=prepared['stages']+commands)
    layout = B.advance(project,home,packet,pins)
    test.assertEqual([q['mode'] for q in layout['requests']],list(SP.LM.MODES)*len(story))
    project = layout['project']
    graph = PC.project_structure(project,RUN.PL.POLICY,ROOT,home)
    by,out = graph[:2]
    for sid,items in out.items():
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
    existing = {s['id'] for s in prepared['stages']}
    scope['project_sha256'] = PC.digest(project)
    scope['auxiliary'].extend(i for i in by if i not in existing)
    return home,project,scope,inputs,pins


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
        for fault in ('guard','wrong','draft','duplicate','extra','camera'):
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
