"""Native background guard at the typed light handoff. Inert declarations only."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_render_request as F
from studio import typed_light_requests as T

E,BG = T.B.E,T.B.E.BG


def fixture(home):
    p,row,scene,roles,perf,react = F.fixture(home)
    # Replace both placeholder background stages with the native requests.
    p['stages'] = [s for s in p['stages'] if s['id'] not in
                   (roles['background_requests'],roles['background_observation'])]
    def slot(i,kind):
        p['stages'].append(dict(id=i,department='layout',needs=[],
            run=['{py}','studio/project_factory.py','fixture'],
            makes=[dict(id=i,kind=kind,path=i+'.json')]))
    slot('prompt',T.L.NLA.REQUEST)
    slot('response',T.L.NLA.RESULT)
    slot('plate','plate')
    b = E._Batch(p,home)
    layout = b.add(E.EJ.LAYOUT_MODE,['motion','camera','picture','prompt','response'])
    geo = [layout,'motion','camera','picture']
    work = b.add(E.EJ.KIND,[*geo,'stage','tracks','response'])
    catalog = b.add(E.EAR.CATALOG,[*geo,'plate'])
    base = [*geo,catalog,work]
    plan = b.add(BG.PLAN,base)
    obs = b.add(BG.OBS,[*base,plan])
    p = b.finish()
    roles.update(background_catalog=catalog,background_requests=plan,background_observation=obs)
    z = dict(scene=row['scene'],background_layout=layout,motion='motion',camera='camera',
             picture='picture',stage='stage',environment_art_work=work,actor_tracks='tracks',
             background_layout_result='response')
    graph = F.graph(p,home)
    q,_ = F.T.request(graph,row,scene,F.F.PROFILE,roles,perf,react)
    doc,_,_ = F.T.TW._replay(p,home,graph,[q],[])
    return doc,row,z,dict(roles,render_request=q['id'])


class Tests(unittest.TestCase):
    def test_native_background_is_only_a_guard(self):
        with tempfile.TemporaryDirectory() as root:
            home = Path(root).resolve()
            p,row,z,roles = fixture(home)
            obs,plan,rq = [roles[k] for k in ('background_observation','background_requests','render_request')]
            scope = dict(auxiliary=[s['id'] for s in p['stages']])
            def check(doc):
                graph = F.graph(doc,home)
                b = E._Batch(doc,home)
                return T._render_guard(b,row,z,roles,graph,scope)
            before = deepcopy(p)
            self.assertEqual(check(p),(rq,rq,obs))
            self.assertEqual(p,before)
            by,owners,selected,guards = E.FR._graph(p,home)
            self.assertEqual(guards[rq][obs],owners[obs])
            self.assertNotIn(obs,selected[rq])
            self.assertEqual(owners[obs][1]['kind'],'background-observation')
            self.assertEqual(T.RUN.coordinator_mode(by[owners[obs][0]]),BG.OBS)
            self.assertNotEqual(owners[obs][1]['kind'],BG.OBS)
            # Even a valid declaration cannot stand in for signed approval.
            saved,pending,holds = T.after_request(None,p,home,T.PC.digest(p),[],
                                                   F.graph(p,home),scope,{},roles)
            self.assertEqual((saved,pending),(p,[]))
            self.assertIn('signed',holds[0]['reason'])
            for change in ('producer','kind','draft','plan-producer','order','missing','selected'):
                bad = deepcopy(p)
                stages = {s['id']:s for s in bad['stages']}
                st = stages[obs]
                if change in ('producer','plan-producer'):
                    stages[obs if change=='producer' else plan]['run'] = [
                        '{py}','studio/project_factory.py','fixture']
                if change=='kind':st['makes'][0]['kind'] = BG.OBS
                if change=='draft':st['diagnostic'] = True
                if change=='order':
                    for k in ('needs','inputs'):
                        st[k][:2] = reversed(st[k][:2])
                if change in ('missing','selected'):
                    stages[rq]['guard_inputs'].remove(obs)
                    if change=='missing':stages[rq]['needs'].remove(obs)
                    else:stages[rq]['inputs'].append(obs)
                with self.subTest(change=change),self.assertRaises(ValueError):
                    check(bad)


if __name__=='__main__':
    unittest.main(verbosity=2)
