"""Wordless local sound-plan declarations only, on inert one-scene metadata."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_wind as W
from studio import typed_sound_requests as S

PC, RUN = S.PC, S.RUN


def graph_for(p,h):
    return PC.project_structure(p,RUN.PL.POLICY,ROOT,h)


def fixture(test):
    h,p,scope,orders = W.fixture(test)
    graph = graph_for(p,h)
    row, = scope[S.TP.FIELD]
    test.assertEqual(scope['rates'],[24,48,60])
    test.assertEqual(scope['audio_mode'],'wordless')
    doc,requests,waiting = S.batch(p,h,graph,scope,orders)
    test.assertFalse(waiting)
    q, = requests
    test.assertEqual(q['mode'],S.ROLE)
    test.assertIs(q['params']['scoped'],True)
    test.assertEqual(doc['stages'][:-1],p['stages'])
    st = doc['stages'][-1]
    test.assertEqual(RUN.articulation_guard_worker(st),S.ROLE)
    test.assertFalse(st.get('diagnostic') or RUN.media_stage(st))
    _,out,_,_,selected,guards = graph_for(doc,h)
    sid = st['id']
    camera = row['stages']['camera']
    rigs = [i for i,(_,o) in selected[camera].items() if o['kind']=='skeleton']
    test.assertEqual(len(rigs),len(row['actors']))
    test.assertEqual(set(guards[sid]),set(guards[camera]))
    wind = S.TW.bindings(graph,[row])[row['scene']]
    shot, = [o['id'] for s,items in out.items() for o in items
             if o['kind']=='shot-plan' and row['motion'] in selected[s]]
    ids = [row['motion'],shot,*(out[wind[k][0]][0]['id'] for k in S.WIND),*rigs]
    test.assertEqual(list(selected[sid]),ids)
    test.assertEqual(st['run'],S.CS.sound_plan_command(st,out))
    updated = dict(scope,project_sha256=PC.digest(doc),auxiliary=scope['auxiliary']+[sid])
    return h,doc,updated,orders


class Tests(unittest.TestCase):
    def test_same_plan_on_replay_and_reject_foreign_or_incomplete_roles(self):
        h,p,scope,orders = fixture(self)
        path = h/'wordless-declarations.json'
        path.write_text(PC.canon(p).decode('utf8'),encoding='utf8',newline='')
        loaded,*_ = RUN.load(path,None,expected_project_sha=scope['project_sha256'])
        self.assertEqual(loaded,p)
        self.assertEqual(S.batch(loaded,h,graph_for(loaded,h),scope,orders),(p,[],[]))
        for fault in ('spoken','wrong-clock','missing-guard','swapped-wind','changed-command','duplicate'):
            with self.subTest(fault=fault):
                bad,current = deepcopy((p,scope))
                st = bad['stages'][-1]
                if fault=='spoken':
                    current['audio_mode'] = 'spoken'
                elif fault=='wrong-clock':
                    current['rates'] = [24]
                elif fault=='missing-guard':
                    st['guard_inputs'] = []
                elif fault=='swapped-wind':
                    ids = st['inputs']
                    ids[3],ids[4] = ids[4],ids[3]
                elif fault=='changed-command':
                    st['run'][-1] = st['run'][3]
                else:
                    sid = 'duplicate-sound-plan'
                    q = dict(id=sid,mode=S.ROLE,needs=st['needs'],inputs=st['inputs'],
                             params=dict(scoped=True,output_id=sid))
                    bad = S.DG.extend(p,[q],h)['project']
                    current['auxiliary'].append(sid)
                current['project_sha256'] = PC.digest(bad)
                with self.assertRaises((ValueError,RUN.Invalid)):
                    S.batch(bad,h,graph_for(bad,h),current,orders)


if __name__=='__main__':
    unittest.main(verbosity=2)
