"""Static source-local picture and numerical guide declarations only.

Use the ordinary synthetic text and JSON setup and RUN.load. No drawing,
guides, signatures, worker outputs or authority are fabricated or requested.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_shot_requests as S
from studio import typed_picture_requests as P

F, PC, RUN = S.F, P.PC, P.RUN


def requests(report):
    return [q for q in report['bundle']['requests'] if q['mode'] in P.MODES.values()]


def fixture(test,story=F.A,*,partial=False):
    h,p,s,orders,prior,private = S.fixture(test,story)
    p,s = S.successor(h,p,s,[*prior,*private])
    setup = S.prepare(h,p,s,orders)
    test.assertFalse(requests(setup))
    for scene in setup['scenes']:
        for k in P.MODES:
            test.assertIsNone(scene['roles'][k]['proposal'])
            test.assertEqual(scene['roles'][k]['status'],'WAIT_DEPENDENCIES')
    shots = [q for q in setup['bundle']['requests'] if q['mode'] in (S.R.SHOT,S.R.EXPOSURE)]
    test.assertEqual(len(shots),2*len(story))
    p,s = S.successor(h,p,s,shots[:2] if partial else shots)
    report = S.prepare(h,p,s,orders)
    return h,p,s,orders,report


class Tests(unittest.TestCase):
    def test_exact_local_geometry_and_resume(self):
        h,p,s,orders,report = fixture(self)
        batch = requests(report)
        self.assertEqual([q['mode'] for q in batch],list(P.MODES.values())*2)
        doc,saved = S.successor(h,p,s,batch)
        ref = F.ref(h,'picture-declarations.json',doc)
        current,*_ = RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
        self.assertEqual(current,doc)
        by,out,_,_,selected,guards = PC.project_structure(doc,RUN.PL.POLICY,ROOT,h)
        for row,scene in zip(s[P.TP.FIELD],report['scenes']):
            roles = scene['roles']
            self.assertEqual(scene['scene'],row['scene'])
            self.assertEqual(roles['exposure']['status'],'DECLARED_NOT_APPROVED')
            xs, = roles['exposure']['stages']
            motion,camera = row['motion'],row['camera']
            cs = row['stages']['camera']
            rigs = [i for i,(_,o) in selected[cs].items() if o['kind']=='skeleton']
            picture,guide = [roles[k]['proposal'] for k in P.MODES]
            self.assertEqual(picture['inputs'],[motion,camera,out[xs][0]['id'],*rigs])
            self.assertEqual(guide['inputs'],[row['stage'],motion,camera,out[xs][0]['id'],picture['id'],*rigs])
            self.assertTrue(rigs and guards[cs])
            for request,tag in ((picture,'picture'),(guide,'guides-numerical')):
                sid = request['id']
                self.assertTrue(request['params']['scoped'])
                self.assertEqual(RUN.articulation_guard_worker(by[sid]),tag)
                self.assertFalse(RUN.media_stage(by[sid]) or by[sid].get('diagnostic'))
                self.assertEqual(list(selected[sid]),request['inputs'])
                self.assertEqual(set(guards[sid]),set(guards[cs]))
                self.assertTrue(set(guards[sid]).isdisjoint(selected[sid]))
                self.assertIn(out[sid][0]['kind'],P.KINDS)
        again = S.prepare(h,doc,saved,orders)
        self.assertFalse(requests(again))
        for scene in again['scenes']:
            for k in P.MODES:
                self.assertEqual(scene['roles'][k]['status'],'DECLARED_NOT_APPROVED')
        self.assertFalse(again['media_authorized'] or again['execution_authorized'] or again['production_ready'])

    def test_only_current_scene_can_advance(self):
        h,p,s,orders,report = fixture(self,[('hangar','Lia'),('tower','Tim')],partial=True)
        first,second = report['scenes']
        self.assertEqual([q['mode'] for q in requests(report)],list(P.MODES.values()))
        for k in P.MODES:
            self.assertTrue(first['roles'][k]['proposal'])
            self.assertIsNone(second['roles'][k]['proposal'])
        picture,guide = requests(report)
        one,scope = S.successor(h,p,s,[picture])
        resumed = S.prepare(h,one,scope,orders)
        self.assertEqual(requests(resumed),[guide])
        self.assertIsNone(resumed['scenes'][1]['roles']['guides']['proposal'])

    def test_foreign_selected_or_guard_roles_refused(self):
        h,p,s,orders,report = fixture(self)
        batch = requests(report)
        doc,saved = S.successor(h,p,s,batch)
        p1,g1,p2,g2 = [q['id'] for q in batch]
        for fault in ('wrong-camera','wrong-rig','different-exposure','wrong-picture',
                      'swapped-guard','dropped-guard','draft','wrong-worker','unscoped'):
            altered = deepcopy(doc)
            by = {st['id']:st for st in altered['stages']}
            owners = {o['id']:sid for sid,st in by.items() for o in st.get('makes',())}
            def replace(sid,key,n,foreign):
                st = by[sid]
                own = st[key][n]
                st[key][n] = foreign
                st['needs'][st['needs'].index(owners[own])] = owners[foreign]
            if fault=='wrong-camera':replace(p2,'inputs',1,by[p1]['inputs'][1])
            if fault=='wrong-rig':replace(p2,'inputs',-1,by[p1]['inputs'][-1])
            if fault=='different-exposure':replace(p2,'inputs',2,by[p1]['inputs'][2])
            if fault=='wrong-picture':replace(g2,'inputs',4,by[g1]['inputs'][4])
            if fault=='swapped-guard':replace(g2,'guard_inputs',0,by[g1]['guard_inputs'][0])
            if fault=='dropped-guard':by[p2]['needs'].remove(owners[by[p2]['guard_inputs'].pop()])
            if fault=='draft':by[g2]['diagnostic']=True
            if fault=='wrong-worker':by[p2]['run'][1]='finish/layerplan.py'
            if fault=='unscoped':by[g2]['makes'][0]['path']=P.GW.PATH
            changed = dict(saved,project_sha256=PC.digest(altered))
            with self.subTest(fault=fault),self.assertRaises((ValueError,RUN.Invalid)):
                S.prepare(h,altered,changed,orders)
        dupe = dict(batch[0],id='second-picture',params=dict(output_id='second-picture',scoped=True))
        with self.assertRaises((ValueError,RUN.Invalid)):
            other,sc = S.successor(h,doc,saved,[dupe])
            S.prepare(h,other,sc,orders)


if __name__=='__main__':
    unittest.main(verbosity=2)
