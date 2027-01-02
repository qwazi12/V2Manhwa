"""One typed drawing declaration on unsigned disposable text and JSON.

No worker, observation, approval, credential or private execution is supplied.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_sound as S, typed_preview_requests as P
from regress import department_stage_bindings as F
from regress.source_fixture_helpers import pin
from studio import typed_cel_requests as C

PC, DB, V = C.PC, F.DB, P.V


def fixture(test):
    from regress import design_work_inputs as inputs
    original = inputs.entry
    def entry(home,*args,**kwargs):
        spec,other = original(home,*args,**kwargs)
        spec = P.add(home,spec,(P.B,P.C))
        spec['factory'][C.FIELD] = P.F.ref(home,'painter.json',dict(format=C.VR.PC.CEL.MODEL,
            provider='unsigned',model='fixture',version='test',adapter='inert'))
        return spec,other
    # Pin these test inputs at the first prepare, before any actor work.
    # The subsequent relocation must preserve every original source hash.
    with patch.object(inputs,'entry',entry):
        h,p,scope,orders = S.fixture(test)
    graph = S.graph_for(p,h)
    row, = scope[C.TP.FIELD]
    scene, = orders['scenes']
    _,_,source = C.TP._original(p,h,graph,scope)
    plan = source['scenes'][0]['plan']
    # Reuse the inert numerical guide sample clock, replacing only its
    # fixture identifiers with the declarations of this typed local scene.
    sample = F.metadata(P.F.Tests.home(test),orders['profile'],scene,plan)
    guide = PC.strict(sample['guide']['raw'])
    by,out,_,_,selected,guards = graph
    owners = {o['id']:(s,o) for s,items in out.items() for o in items}
    pins = {i:pin(i,o['kind'],o.get('hash') or PC.digest([s,i])) for i,(s,o) in owners.items()}
    pe = F.envelope(row['plan'],'plan-2',plan)
    pins[row['plan']] = pe['pin']
    g, = V.guide_ids(graph,[row])
    gs = owners[g][0]
    stage,motion,camera,xs,pic,*rigs = selected[gs]
    shot, = [i for i,(_,o) in selected[owners[xs][0]].items() if o['kind']=='shot-plan']
    guide.update(ordinary_scene_scope=dict(plan=pe['pin'],stage=pins[stage],motion=pins[motion],
        camera=pins[camera],xsheet=pins[xs],picture_plan=pins[pic],shots=pins[shot],
        actor_binding=pins[row['actor_binding']]),inputs=dict(stage=pins[stage],motion=pins[motion],
        camera=pins[camera],xsheet=pins[xs],plan=pins[pic]),
        skeletons={a:pins[i] for a,i in zip(row['actors'],rigs)},
        registered_scope=dict(selected=[pins[i] for i in sorted(selected[gs])],
                              guards=[pins[i] for i in sorted(guards[gs])]))
    ge = F.envelope(g,DB.GW.NUMERICAL_KIND,guide)
    pins[g] = ge['pin']
    roots = V.sources(p,h,graph,scope)
    requests = [dict(pin=pins[i],raw=Path(owners[i][1]['path']).read_bytes())
                for k,i in roots.items() if k not in V.ROLES]
    def preview(project,current):
        return DB.preview(project,h,orders['profile'],scene,pins,plan=pe,guide=ge,request_roots=requests,
                          backend=pins[roots[P.B]],capability=pins[roots[P.C]],
                          scope=(PC.canon(current),PC.digest(current)))
    doc = preview(p,scope)['project']
    current = S.W.repin(doc,scope)
    batch = preview(doc,current)
    test.assertEqual(batch['requests'],[])
    return h,doc,current,orders,[batch]


class Tests(unittest.TestCase):
    def test_closed_metadata_and_guard_attacks(self):
        h,p,scope,orders,batches = fixture(self)
        def propose(project, previews=batches):
            return C.batch(project,h,S.graph_for(project,h),S.W.repin(project,scope),orders,previews)
        missing = dict(p,stages=[s for s in p['stages'] if s['id']!=C.ROOT])
        _,waiting,holds = propose(missing)
        self.assertEqual([q['mode'] for q in waiting],[C.INTENT])
        self.assertTrue(any('painter' in x['reason'] for x in holds))
        result,requests,holds = propose(p)
        self.assertEqual([q['mode'] for q in requests],[C.INTENT,'jobs'])
        self.assertTrue(any('drawings' in x['reason'] for x in holds))
        self.assertEqual(result['stages'][:-2],p['stages'])
        by,out,_,anc,selected,guards = S.graph_for(result,h)
        job = requests[-1]['id']
        self.assertEqual(C.RUN.coordinator_mode(by[job]),'jobs')
        self.assertEqual([o['kind'] for _,o in selected[job].values()],
                         ['motion','camera','xsheet','picture-plan','shot-plan','data','asset-pack'])
        self.assertIn(out[C.ROOT][0]['id'],selected[job])
        self.assertEqual({i for i,(_,o) in guards[job].items() if o['kind']==DB.T.ACCEPT},
                         set(batches[0]['acceptance_guard_ids']))
        self.assertEqual(sum(o['kind']=='actor-visibility' for _,o in guards[job].values()),1)
        self.assertIn(scope[C.TP.FIELD][0]['stages']['motion'],anc[job])
        ref = P.F.ref(h,'unsigned-declarations.json',result)
        loaded,*_ = C.RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
        self.assertEqual(propose(loaded),(result,[],holds))
        for fault in ('drop','exchange','changed-command','repeat-guard','foreign-painter'):
            bad = deepcopy(result)
            st = bad['stages'][-1]
            if fault=='drop':
                st['guard_inputs'].pop()
            elif fault=='exchange':
                st['inputs'][-1],st['guard_inputs'][0] = st['guard_inputs'][0],st['inputs'][-1]
            elif fault=='changed-command':
                st['run'][-1] = 'returns'
            elif fault=='repeat-guard':
                st['guard_inputs'][1] = st['guard_inputs'][0]
            else:
                next(s for s in bad['stages'] if s['id']==C.ROOT)['department']='intake'
            with self.subTest(fault=fault), self.assertRaises((ValueError,C.RUN.Invalid)):
                propose(bad)
        with self.assertRaises(ValueError):
            propose(p,[dict(batches[0],acceptance_guard_ids=batches[0]['acceptance_guard_ids'][:-1])])
        (h/'painter.json').write_text('{}')
        with self.assertRaises(ValueError):
            propose(p)


if __name__=='__main__':
    unittest.main(verbosity=2)
