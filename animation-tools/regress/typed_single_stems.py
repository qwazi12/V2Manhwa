"""Static native stem and master declarations. No audio or approval is made."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_sound as P

S, PC, RUN = P.S, P.PC, P.RUN
CS, graph_for, repin = S.CS, P.graph_for, P.W.repin


def fixture(test):
    h,p,scope,orders = P.fixture(test)
    row, = scope[S.TP.FIELD]
    graph = graph_for(p,h)
    doc,requests,waiting = S.mix_batch(p,h,graph,scope,orders)
    test.assertFalse(waiting)
    test.assertEqual([q['mode'] for q in requests],
                     ['sound-stems',CS.LM.MODE,CS.A.MODE,CS.MIX.PCM,CS.MIX.MASTER])
    test.assertEqual(doc['stages'][:len(p['stages'])],p['stages'])
    by,out,_,_,selected,guards = graph_for(doc,h)
    stems,local,admit,pcm,master = [q['id'] for q in requests]
    plan = p['stages'][-1]['id']
    makes = by[stems]['makes']
    package = CS._package(makes)
    test.assertEqual(out[stems],[dict(o,fps=None) for o in makes])
    source,reading,original = [out[s][0]['id'] for s in
                               ('source-normalization','reading-normalization','src-audio-intent')]
    intent, = [i for i,(_,o) in selected[stems].items() if o['kind']==CS.LA.KIND]
    test.assertEqual(set(selected[stems]),{*selected[plan],source,reading,row['runtime_plan'],
                                           row['plan'],row['stage'],plan,intent})
    test.assertEqual(set(guards[stems]),set(guards[plan]))
    test.assertTrue(guards[stems])
    test.assertEqual(list(selected[local]),[row['motion'],list(selected[plan])[1],plan,intent,
                                            *(package[k] for k in CS.SC.STEMS)])
    test.assertEqual(list(selected[admit]),[source,reading,intent,local,original])
    test.assertEqual(list(selected[pcm]),[admit,package[CS.EFFECTS]])
    test.assertEqual(set(guards[pcm]),set(package.values())-{package[CS.EFFECTS]})
    test.assertTrue(CS.pcm_siblings(by.values(),list(selected[pcm]),guards[pcm]))
    test.assertEqual(list(selected[master]),[admit,pcm])
    test.assertTrue(all(not by[q['id']].get('diagnostic') and RUN.media_stage(by[q['id']])
                        for q in requests))
    return h,doc,repin(doc,scope),orders


class Tests(unittest.TestCase):
    def test_wordless_mix_replay_rejects_crossed_roles_and_changed_package(self):
        h,p,scope,orders = fixture(self)
        path = h/'wordless-mix-declarations.json'
        path.write_text(PC.canon(p).decode('utf8'),encoding='utf8',newline='')
        loaded,*_ = RUN.load(path,None,expected_project_sha=scope['project_sha256'])
        self.assertEqual(loaded,p)
        self.assertEqual(S.mix_batch(loaded,h,graph_for(loaded,h),scope,orders),(p,[],[]))
        # Test only. Reconstruct the selected and guard receipts on inert
        # declarations. Neither the files nor a live manifest are created.
        from types import SimpleNamespace
        from studio import scene_production_roles as roles
        by,out,_,_,selected,guards = graph_for(loaded,h)
        pcm = loaded['stages'][-2]
        si,gi = set(pcm['inputs']),set(pcm['guard_inputs'])
        D = roles.NRS.declarations(loaded)
        records = {}
        files = {}
        for s,items in out.items():
            for o in items:
                i = o['id']
                fp = PC.digest(['unsigned-test',i])
                records[i] = dict(id=i,kind=o['kind'],path='.store/'+s+'/1/'+o['path'],
                                  version=1,fp=fp,sha256=fp,parents=[],guard_parents=[])
                files[i] = dict(version=1,fingerprint=fp,sha256=fp)
        for i in si|gi:
            producer,_ = D[i]
            for key,table in [('parents',selected),('guard_parents',guards)]:
                records[i][key] = [roles.NRS.pin(records[j]) for j in table[producer['id']]]
        def package(rec,guarded=gi):
            return roles.current_pcm_package(SimpleNamespace(d=dict(artifacts=rec)),files,D,
                                             pcm,si,guarded,None,False)
        self.assertTrue(package(records))
        guard = pcm['guard_inputs'][0]
        with self.assertRaises(ValueError):
            package(records,gi-{guard})
        for change in (dict(path=records[guard]['path'].replace('/1/','/2/')),
                       dict(parents=[]),dict(guard_parents=[]),dict(draft=True),
                       dict(fp='0'*64),dict(id=pcm['inputs'][-1])):
            with self.assertRaises(ValueError):
                package({**records,guard:dict(records[guard],**change)})
        partial = dict(p,stages=p['stages'][:-3])
        restored,missing,holds = S.mix_batch(partial,h,graph_for(partial,h),repin(partial,scope),orders)
        self.assertEqual(restored,p)
        self.assertFalse(holds)
        self.assertEqual([q['mode'] for q in missing],[CS.A.MODE,CS.MIX.PCM,CS.MIX.MASTER])

        # Chapter setup must continue to reject a correctly typed story package.
        _,out,_,_,selected,guards = graph_for(p,h)
        st = p['stages'][-5]
        owners = {o['id']:(s,o) for s,items in out.items() for o in items}
        args = (st['id'],st['inputs'],st['guard_inputs'],dict(scoped=True),st['needs'],
                p,h,ROOT,[],owners,out,selected,guards)
        with self.assertRaisesRegex(ValueError,'foreign chapter stem role'):
            CS.register_stems(*args)
        row, = scope[S.TP.FIELD]
        sid,o = owners[row['runtime_plan']]
        owners[row['runtime_plan']] = (sid,dict(o,kind=CS.LA.runtime_kind(CS.LA.CHAPTER_KIND)))
        with self.assertRaises(ValueError):
            CS._register_stems(CS.LA.KIND,*args)

        for fault in ('voice-in-mix','wrong-local-intent','missing-guard','swapped-siblings','draft-master'):
            with self.subTest(fault=fault):
                bad = deepcopy(p)
                stems,local,admit,pcm,master = bad['stages'][-5:]
                if fault=='voice-in-mix':
                    voice = next(o['id'] for o in stems['makes'] if o['path'].endswith('/voice.wav'))
                    idx = pcm['guard_inputs'].index(voice)
                    pcm['inputs'][1],pcm['guard_inputs'][idx] = voice,pcm['inputs'][1]
                elif fault=='wrong-local-intent':
                    admit['inputs'][2],admit['inputs'][-1] = admit['inputs'][-1],admit['inputs'][2]
                elif fault=='missing-guard':
                    stems['guard_inputs'].pop()
                elif fault=='swapped-siblings':
                    stems['makes'][0],stems['makes'][1] = stems['makes'][1],stems['makes'][0]
                else:
                    master['diagnostic'] = True
                with self.assertRaises((ValueError,RUN.Invalid)):
                    S.mix_batch(bad,h,graph_for(bad,h),repin(bad,scope),orders)


if __name__=='__main__':
    unittest.main(verbosity=2)
