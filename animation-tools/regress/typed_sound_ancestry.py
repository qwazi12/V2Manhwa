"""Inert JSON only. No worker, approvals, media, source grants or private files."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from finish import local_audio_scope as LA, procedural_sound_source as PS, sound_coordinator as SC
from motion import scene_runtime as RT

E = PS.E
IDS = dict(runtime_plan='runtime',source='source',reading='reading')
DIRECT = ['runtime','source','reading','intent','sound']


def fixture():
    artifacts = {}
    def add(i,kind,parents=()):
        refs = [{k:artifacts[j][k] for k in ('id','version','fp','sha256')} for j in parents]
        a = dict(id=i,kind=kind,version=1,fp=E.W.sha(('inert '+i).encode()),
                 sha256=E.W.sha(E.W.canon([i,kind,refs])),parents=refs,draft=False)
        artifacts[i] = a
        return RT.PC.pin(a)

    source = add('source','story-source')
    reading = add('reading','story-reading',['source'])
    add('binding',RT.M.I.KIND)
    work = add('work',RT.M.KIND,['binding','source','reading'])
    add('rig','skeleton')
    add('joint','articulation')
    roots = ['doc'+str(n) for n in range(5)]
    for i in roots:
        add(i,'data')
    add('metric-review',RT.L.REVIEW,['work','rig','joint',*roots])
    metric = add('metric',RT.L.RETURN,['metric-review'])
    review = add('review',RT.REVIEW,['metric'])
    add('runtime',RT.PLAN,['review'])
    add('original','audio-intent')
    add('intent',LA.KIND,['runtime','original'])
    add('sound','sound-plan')
    add('report','sound-worker-report',DIRECT)
    scope = dict(source=source,reading=reading,metric_return=metric,work=work,scene='local')
    intent = dict(source=source,reading=reading,scene='local')
    return artifacts,dict(scope=scope,review=review),intent


def records(artifacts):
    return {i:(ROOT/(i+'.json'),a) for i,a in artifacts.items()}


class Tests(unittest.TestCase):
    def test_same_selected_chain_at_coordinator_and_registered_report(self):
        artifacts,doc,intent = fixture()
        rec = records(artifacts)
        expected = SC.snap(rec,DIRECT)
        manifest = SimpleNamespace(d=dict(artifacts=artifacts),file=lambda i: rec[i][0])
        actual = SC.SW._snapshot(SimpleNamespace(m=manifest,id='report'))
        self.assertEqual(expected,actual)
        self.assertEqual(set(actual),set(DIRECT))
        links = actual['runtime']['runtime_ancestry']
        self.assertEqual(set(links),{'review','metric','metric-review','work'})
        self.assertTrue(all('path' not in a for a in links.values()))
        pins = E.runtime_ancestry(actual,IDS,doc,intent)
        self.assertEqual(pins,{a['kind']:RT.PC.pin(a) for i,a in artifacts.items() if i in links})
        for fault in ('missing','stale','foreign','guard','draft','direct','duplicate','different-reader'):
            with self.subTest(fault=fault):
                bad = deepcopy(artifacts)
                if fault=='missing':del bad['metric']
                if fault=='stale':bad['metric-review']['version'] += 1
                if fault=='foreign':bad['work']['kind'] = 'data'
                if fault=='guard':
                    bad['runtime']['guard_parents'] = bad['runtime']['parents']
                    bad['runtime']['parents'] = []
                if fault=='draft':bad['review']['draft'] = True
                if fault=='direct':bad['runtime']['parents'] = bad['work']['parents'][1:]
                if fault=='duplicate':bad['metric']['parents'] *= 2
                if fault=='different-reader':bad['reading']['fp'] = '0'*64
                with self.assertRaises(ValueError):
                    SC.snap(records(bad),DIRECT)

    def test_no_runtime_shortcut_or_substituted_review(self):
        artifacts,doc,intent = fixture()
        snapshot = SC.snap(records(artifacts),DIRECT)
        for fault in ('other-proof','missing-review','stale-edge','wrong-work','wrong-source','other-scene'):
            with self.subTest(fault=fault):
                data,r,i = deepcopy((snapshot,doc,intent))
                links = data['runtime']['runtime_ancestry']
                if fault=='other-proof':r['review']['version'] += 1
                if fault=='missing-review':del links['metric-review']
                if fault=='stale-edge':links['metric']['parents'][0]['fp'] = '0'*64
                if fault=='wrong-work':r['scope']['work']['sha256'] = '0'*64
                if fault=='wrong-source':i['source']['id'] = 'foreign'
                if fault=='other-scene':i['scene'] = 'foreign'
                with self.assertRaises(ValueError):
                    E.runtime_ancestry(data,IDS,r,i)
        bare = snapshot['runtime']
        del bare['runtime_ancestry']
        bare['parents'] = artifacts['work']['parents'][1:]
        with self.assertRaisesRegex(ValueError,'registered typed runtime ancestry'):
            PS.preflight(snapshot)


if __name__=='__main__':
    unittest.main(verbosity=2)
