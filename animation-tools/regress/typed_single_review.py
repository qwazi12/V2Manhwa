"""Inert typed review requests. No real enrollment, keys, media or verdicts."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import independent_reviewer as IR, typed_single_final as B
from studio import typed_review_handoff as T


def orders(test):
    h,p,row,local,sound,visual = B.fixture(test)
    doc,requests,_,bound,_ = T.TF.batch(p,h,B.G(p,h),row,local,sound,visual)
    jobs = []
    for rate in T.TF.FR.RATES:
        for worker,i in ((T.VR,visual['rates'][str(rate)]['review']),
                         (T.F,bound['rates'][rate]['review'])):
            n, = [n for n,s in enumerate(doc['stages']) if s['id']==i]
            prefix = dict(doc,stages=doc['stages'][:n+1])
            st = prefix['stages'][-1]
            q = dict(id=i,mode=st['makes'][0]['kind'],inputs=st['inputs'],needs=st['needs'],
                     params=dict(output_id=i,fps=rate))
            if worker is T.F:
                test.assertIn(q,requests)
            jobs.append((prefix,q,worker))
    return h,jobs


def synthetic(case,project,q,worker,metric,v,ids):
    """Re-pin the existing unsigned example to the actual declared identities."""
    rate = q['params']['fps']
    case.scope(worker,rate)
    plan = IR.pin(metric,T.TF.GS.MW.KIND)
    work = IR.pin(ids[1],T.M.V_CLIP if worker is T.VR else T.M.OUTPUT)
    target = IR.pin(ids[2],T.M.V_MASTER if worker is T.VR else T.M.DECODED)
    case.req.update(source_work=plan,project=project['name'])
    if worker is T.VR:
        case.req.update(clip=work,master=target)
    else:
        case.req.update(mixed_output=work,decoded=target)
    selected = [plan,work,target,IR.pin(v,T.M.V_ADMISSION)]
    if ids[0]!=v:
        selected.append(IR.pin(ids[0],T.M.ADMISSION))
    case.m.d['artifacts'] = {p['id']:dict(p,draft=False) for p in selected}
    case.assign()
    rec = {i:(None,a) for i,a in case.m.d['artifacts'].items()}
    visual = dict(source_work=plan,source_event=case.m.d['source']['event'],
                  visual_profile='ordinary-prop')
    return rec,visual


class Tests(unittest.TestCase):
    def test_selected_blind_review_and_replay(self):
        h,jobs = orders(self)
        case = IR.Tests()
        self.addCleanup(case.doCleanups)
        case.setUp()
        case.m.project = jobs[0][0]['name']
        case.m.source_ok = lambda: True
        case.exam()
        for project,q,worker in jobs:
            declared,metric,v,ids = T._selection(project,h,q)
            hold = T.pending(project,h,q)
            self.assertEqual((hold['stage'],hold['rate'],hold['gate']),
                             (q['id'],declared['fps'],worker.HUMAN))
            self.assertFalse(hold['approved'] or hold['release'] or hold['provider_authorized'])
            self.assertEqual(T.stage(None,project,h,q),hold)
            with patch.object(T.R,'QUALIFICATIONS',{}):
                self.assertEqual(T.stage(None,project,h,q,case.proof),hold)
            for key in ('inputs','needs'):
                with self.assertRaises(ValueError):
                    T.pending(project,h,dict(q,**{key:list(reversed(q[key]))}))
            edited = dict(project,stages=[*project['stages'][:-1],
                        dict(project['stages'][-1],guard_inputs=[metric])])
            with self.assertRaises(ValueError):
                T.pending(edited,h,q)
            if declared['fps']==60:
                # Earlier complete groups must still be present and ordered,
                # even if the last review's direct parents are unchanged.
                width = 3 if worker is T.VR else len(T.M.MODES)+1
                stages = project['stages']
                before = stages[:-3*width]
                first,second,last = [stages[len(before)+n*width:len(before)+(n+1)*width]
                                     for n in range(3)]
                for tail in (last,first+last,second+last,second+first+last,
                             first+first+last,first+second[:-1]+last):
                    bad = dict(project,stages=before+tail)
                    with self.assertRaises(ValueError):
                        T.pending(bad,h,q)
                    with patch.object(T.MA,'require',side_effect=AssertionError('late order check')):
                        with self.assertRaises(ValueError):
                            T.frontier(case.m,bad,h,case.proof)
                for field,value in (('retries',False),('guard_inputs',[metric]),
                                    ('inputs',list(reversed(first[-1]['inputs'])))):
                    changed = dict(first[-1],**{field:value})
                    bad = dict(project,stages=before+first[:-1]+[changed]+second+last)
                    with self.assertRaises(ValueError):
                        T._last(bad,h)
                self.assertEqual(case.m.d['verdicts'],[])
            rec,visual = synthetic(case,project,q,worker,metric,v,ids)
            # Keep the real pending checks, department declaration replay,
            # qualification, assignment, witness and observation validators.
            # Only the unavailable live worker and private records are inert.
            with patch.object(T.MA,'active'), patch.object(T.MA,'require',return_value={}), \
                 patch.object(T.VR.TREE,'selected_tree',return_value=(case.m,None,rec)), \
                 patch.object(T.VR.CW,'snapshot_same',return_value=case.m), \
                 patch.object(T.TF.A.D.LN,'proven',return_value=True), \
                 patch.object(T.VR.V,'read',return_value=visual), \
                 patch.object(worker,'request',return_value=case.req) as rebuild:
                def send(reply=None):
                    return T.stage(case.m,project,h,q,case.proof,reply)
                from contextlib import nullcontext
                self.assertEqual(T.frontier(case.m,project,h,case.proof),
                                 [s['id'] for s in project['stages'][:-1]])
                changed = deepcopy(case.proof)
                changed['assignment']['body']['scope_id'] = 'foreign'
                self.assertRaises(ValueError,T.frontier,case.m,project,h,changed)
                with patch.object(T.MA,'stage_scope',return_value=nullcontext()) as scope:
                    handoff = T.exchange(case.m,project,h,case.proof,None)
                    self.assertEqual(handoff['status'],'HELD')
                    self.assertFalse(handoff['execution_authorized'] or handoff['release_authorized'])
                    scope.assert_called_once_with(case.m,project,q['mode'],declared)
                    packet = handoff['review']
                rebuild.assert_called_once_with(None,case.m,rec,ids,[],declared,recorded=False)
                self.assertEqual(set(packet),{'format','work','approved_plan','rate','units'})
                self.assertEqual(packet['approved_plan'],case.req['source_work'])
                self.assertEqual(packet['work']['id'],ids[1])
                self.assertNotIn('omitted',str(packet))
                self.assertNotIn('qualification',str(packet))
                result = send(case.reply())
                self.assertEqual(result['status'],'GATE_REPLAY_REQUIRED')
                self.assertFalse(result['approved'] or result['release'] or result['provider_authorized'])
                self.assertEqual(case.m.d['verdicts'],[])
                if declared['fps']!=24:
                    continue
                with patch.object(T.R,'_witness',return_value=[]):
                    self.assertRaises(ValueError,send)
                prior = deepcopy(case.answers)
                case.answers.pop()
                self.assertRaises(ValueError,send,case.reply())
                case.answers = prior
                case.answers[0]['observation']['verdict'] = 'UNSURE'
                self.assertRaises(ValueError,send,case.reply())
                case.answers[0]['observation'].update(verdict='FAIL',
                    defects=[dict(frame=1,observed='Synthetic fault')])
                retake = send(case.reply())
                self.assertEqual(retake['status'],'RETAKE_REQUIRED')
                symptom, = retake['retake']['defects']
                self.assertEqual(symptom['frame'],1)
                self.assertEqual(symptom['native_i'],10)
                self.assertEqual(symptom['status'],'INDEPENDENT_DIAGNOSIS_REQUIRED')
                self.assertFalse(retake['retake']['actionable'])
                self.assertFalse(retake['approved'] or retake['release'])
                case.assign(expires=19)
                self.assertRaises(ValueError,send)
                case.assign(makers=[case.reviewer])
                self.assertRaises(ValueError,send)



if __name__ == '__main__':
    unittest.main()
