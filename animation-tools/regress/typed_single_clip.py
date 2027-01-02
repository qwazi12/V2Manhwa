"""Inert graph and numeric metadata only. Never invoke a clip or review worker."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_frame_proof as F
from regress.source_fixture_helpers import pin
from studio import typed_scene_clip_requests as T

SB,PC,PROFILE = T.SB,T.PC,F.F.B.B.PROFILE


def graph(p,home):
    return PC.project_structure(p,T.RUN.PL.POLICY,ROOT,home)


def prepared(home):
    p,scene,ids,frames,outputs,args = F.fixture(home)
    records = {i:F.T.frame(*a) for i,a in args.items()}
    doc,_,_ = F.T.declarations(p,home,graph(p,home),scene,ids,frames,outputs,records)
    proofs = T.proofs(graph(doc,home),scene,ids,frames,outputs)
    actor, = scene['actors']
    # Symbolic parent IDs of the inert typed scene from typed_single_performance.
    src = {'plan':'projected','stage':'stage','shots':'cuts','audio-intent':'src-audio-intent',
           'skeleton@'+actor:'rig','asset-pack@'+actor:'pack'}
    groups = T.batches(graph(doc,home),scene,PROFILE,ids,frames,proofs,src)
    return doc,scene,ids,frames,outputs,groups,proofs


def fixture(home):
    doc,scene,ids,frames,outputs,groups,_ = prepared(home)
    for group in groups:
        doc,pending,_ = T.replay(doc,home,graph(doc,home),groups)
        if pending!=group:
            raise ValueError('crossed an independent review boundary')
    return doc,scene,ids,frames,outputs,groups


def numeric(home):
    p,scene,ids,frames,outputs,_,proofs = prepared(home)
    _,_,_,_,pins,docs = F.F.fixture(home)
    q,_,_,candidate,complete = docs
    movement = dict(format='motion-3',hz=240,samples_n=21,samples=[dict(i=i) for i in range(21)])
    shots = dict(format='shots-1',shots=[dict(id=s['id'],i=s['native_range']) for s in scene['shots']])
    folder = Path('candidate')
    records = {}
    for f,ai,fi in zip(frames,outputs,proofs):
        pins[ai] = pin(ai,SB.ACQ)
        pins[fi] = pin(fi,SB.FRAME)
        row = candidate['rates'][f['rate']][f['n']]
        row.update(width=q['size'][0],height=q['size'][1])
        records[fi] = dict(kind=SB.FRAME,format=SB.RULES,clock=T._clock(f),acquisition=pins[ai],
                           candidate=pins[ids[6]],prop_complete=pins[ids[7]],production_release=False,
                           image=dict(path=(folder/row['path']).as_posix(),sha256=row['image_sha256'],
                                      width=row['width'],height=row['height']),
                           pixels_sha256=row['decoded_bgr_sha256'])
    return scene,ids,frames,outputs,proofs,pins,[q,movement,shots,candidate,complete,records],folder


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()

    def test_visual_only_clocks_and_distinct_guards(self):
        home = self.home
        p,scene,ids,frames,outputs,groups = fixture(home)
        clips,actors,(sequence,),(job,),(review,),(rendered,) = groups
        self.assertEqual([x['params']['fps'] for x in clips],[24,48,60])
        self.assertEqual([x['params']['clock'] for x in actors],[T._clock(f) for f in frames])
        g = graph(p,home)
        self.assertEqual(T.replay(p,home,g,groups)[:2],(p,[]))
        self.assertEqual(list(g[5][job['id']]),[sequence['id']])
        self.assertEqual(set(g[5][rendered['id']]),{sequence['id'],review['id']})
        self.assertEqual(rendered['inputs'][:8],ids[:-1])
        self.assertEqual(rendered['inputs'][-3:],[v['id'] for v in clips])
        self.assertNotIn('film',{o['kind'] for s in p['stages'] for o in s.get('makes',[])})
        for label in ('guard','rate','proof','duplicate','order'):
            bad = deepcopy(p)
            by = {s['id']:s for s in bad['stages']}
            if label=='guard':
                stage = by[rendered['id']]
                stage['needs'].remove(review['id'])
                stage['guard_inputs'].remove(review['id'])
            if label=='rate':by[clips[2]['id']]['makes'][0]['fps'] = 24
            if label=='proof':by[actors[0]['id']]['inputs'].reverse()
            if label=='duplicate':
                bad['stages'].append(dict(by[rendered['id']],id='extra',
                                     makes=[SB.declaration(SB.RENDERED,'extra')]))
            if label=='order':by[rendered['id']]['inputs'].reverse()
            with self.subTest(label=label),self.assertRaises(ValueError):
                T.replay(bad,home,graph(bad,home),groups)
        same,pending,held = T.after_frames(None,p,home,PC.digest(p),[],g,{},None,None,None,
                                            ids,frames,outputs)
        self.assertEqual((same,pending),(p,[]))
        self.assertIn('signed',held[0]['reason'])

    def test_exact_native_scene_record_boundary(self):
        from studio import chapter_scene_completion as SC
        p,_,ids,_,_,groups = fixture(self.home)
        clips,_,(seq,),(job,),(review,),(result,) = groups
        _,owners,selected,guards = T.FR._graph(p,self.home)
        z = dict(plan='projected',stage='stage',shot_plan='cuts',rendered=result['id'],background_layout='layout',
                 render_request=ids[0],motion=ids[1],camera=ids[2],picture=ids[3])
        def replay():
            return SC.prop_links(z,owners,lambda i:list(selected[owners[i][0]]),
                                 lambda i:list(guards[owners[i][0]]))
        self.assertEqual(replay(),[c['id'] for c in clips])
        z['background_layout'] = 'foreign-layout'
        with self.assertRaises(ValueError):
            replay()
        z['background_layout'] = 'layout'
        for table,child,parent in [
            (guards,result['id'],review['id']),(guards,job['id'],seq['id']),
            (selected,review['id'],ids[6]),(selected,job['id'],'cuts'),
            (selected,seq['id'],'stage'),(selected,clips[1]['id'],ids[7]),
            (selected,result['id'],clips[2]['id'])]:
            with self.subTest(edge=(child,parent)):
                copy = table[child].copy()
                del table[child][parent]
                with self.assertRaises(ValueError):
                    replay()
                table[child] = copy
        owners[clips[-1]['id']][1]['fps'] = 24
        with self.assertRaises(ValueError):
            replay()

    def test_missed_swapped_repeated_or_stale_observation(self):
        args = numeric(self.home)
        T.coverage(*args)
        for rate in ('24','48','60'):
            for label in ('missing','swap','repeat','pts','source','path','pixels'):
                bad = deepcopy(args)
                frames,proofs,docs = bad[2],bad[4],bad[6]
                rows = docs[3]['rates'][rate]
                d = docs[5][proofs[next(n for n,f in enumerate(frames) if f['rate']==rate)]]
                if label=='missing':rows.pop()
                if label=='swap':rows[0],rows[1] = rows[1],rows[0]
                if label=='repeat':rows[1] = deepcopy(rows[0])
                if label=='pts':rows[0]['t_ns'] += 1
                if label=='source':d['acquisition'] = dict(d['acquisition'],version=2)
                if label=='path':d['image']['path'] = 'other'
                if label=='pixels':d['pixels_sha256'] = PC.digest('foreign')
                with self.subTest(rate=rate,label=label),self.assertRaises(ValueError):
                    T.coverage(*bad)


if __name__=='__main__':
    unittest.main(verbosity=2)
