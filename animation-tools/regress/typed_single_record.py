"""Inert one-scene joins. No approval, runtime producer, media or release."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import chapter_scene_record_checks as C, typed_single_clip as F
from regress.source_fixture_helpers import pin
from studio import typed_scene_record_requests as T

PC,SC = T.PC,T.CSCO


def fixture(home):
    """Use the native clip graph and only structural stand-ins for earlier departments."""
    doc,scene,ids,frames,outputs,_ = F.fixture(home)
    graph = F.graph(doc,home)
    visual = T._visual(graph,scene,ids,frames,outputs,'cuts')
    _,owners,selected,guards = T.V.FR._graph(doc,home)
    f = C.Scene(scene['scene'])
    z = f.local
    for k,kind in SC.TYPED_PROP.items():
        f.owners[z[k]][1]['kind'] = kind
    del f.guards[z['render_request']][f.chapter]
    f.selected[z['audio_intent']].clear()
    f.owners['original'] = ('original',dict(id='original',kind='audio-intent'))
    f.bind(z['audio_intent'],z['runtime_plan'],'original')
    names = dict(plan='projected',stage='stage',motion=ids[1],camera=ids[2],picture=ids[3],
                 shot_plan='cuts',render_request=ids[0],rendered=visual['rendered'],
                 native_obligation_intent='expect',xsheet='sheet',background_observation='observed',
                 background_layout='layout',state_join='join',cel_jobs='jobs',cel_returns='returns',
                 sound_plan='sound',light='light')
    aliases = {z[k]:v for k,v in names.items()}
    aliases['original'] = 'src-audio-intent'
    def artifact(i):
        return aliases.get(i,i)
    for i,pair in f.owners.items():
        if i not in aliases:
            owners[i] = pair
    for target,source in ((selected,f.selected),(guards,f.guards)):
        for child,items in source.items():
            if child in (z['rendered'],z['render_request']):
                continue
            sid = owners[artifact(child)][0]
            edges = {artifact(i):owners[artifact(i)] for i in items}
            if target is selected and child == z['state_join']:
                # Retain the native tracks, air and prop proof alongside the scene rigs.
                edges = {**target[sid], **edges}
            target[sid] = edges
    z.update(names)
    del z['cel_jobs'],z['preview_accepts']
    return doc,scene,ids,frames,outputs,graph,visual,(owners,selected,guards,z,visual)


def unsigned_record(local,pins):
    """Symbolic expected pin and timing fields only. No signed reviews."""
    row = dict(scene=local['scene'],location='room',metric_work='metric',native_range=[0,20])
    pins['metric'] = pin('metric','typed-scene-local-metric-work-orders')
    source = dict(source=pin('normalized','story-source'),reading=pin('reading','story-reading'),
                  source_work=pins['metric'],assembly_sha256='a'*64,source_event='test-only')
    scene = dict(scene=row['scene'],canonical_location='inert',source_units=['unit'],source_events=[],
                 local_native_range=[0,20],global_native_range=[0,20],local_samples=[0,4000],
                 global_samples=[0,4000],exports={'24':[0,2],'48':[0,4],'60':[0,5]})
    roles = {k:pins[local[k]] for k in SC.TYPED_PROP}
    roles.update({k:[pins[i] for i in sorted(local[k])] for k in SC.MANY})
    reviews = [dict(acceptance=p,rate=r,event='inert') for p,r in
               zip(roles['preview_accepts'],[24,48,60,24,48,60])]
    doc = deepcopy(dict(format=SC.RULES,authority='CURRENT_REVIEWED_TYPED_SCENE_ONLY',
          origin='typed-original',location=row['location'],production_release=False,
          roles=roles,clips={r:pins[i] for r,i in local['clips'].items()},
          independent_reviews=reviews,**source,**scene))
    return doc,local,row,pins,source,dict(scene,plan=roles['plan'],runtime=roles['runtime_plan']),reviews


class Tests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        data = fixture(self.home)
        self.doc,self.scene,self.ids,self.frames,self.outputs,self.graph,self.visual,self.args = data
        self.pins = {i:pin(i,o['kind'],PC.digest(i)) for i,(_,o) in self.args[0].items()}

    def test_exact_request_and_unsigned_hold(self):
        q,local = T._request(*self.args)
        worker,dept,makes = T.S.DG.declaration(q['mode'],q['id'],q['params'])
        st = dict(id=q['id'],needs=q['needs'],inputs=q['inputs'],department=dept,
                  makes=makes,run=['{py}',worker,q['mode']])
        self.assertEqual(SC.validate_stage(st),SC.MODE)
        self.assertTrue(SC.roles(self.pins[i]['kind'] for i in q['inputs']))
        self.assertEqual(len(local['preview_accepts']),6)
        self.assertEqual(local['cel_jobs'],'jobs')
        self.assertEqual(local['rendered'],self.visual['rendered'])
        self.assertEqual(local['clips'],self.visual['clips'])
        self.assertEqual(T._request(*self.args),(q,local))
        same,pending,holds = T.after_rendered(None,self.doc,self.home,PC.digest(self.doc),[],self.graph,
                                            None,None,None,None,self.ids,self.frames,self.outputs)
        self.assertEqual((same,pending),(self.doc,[]))
        self.assertIn('signed',holds[0]['reason'])
        for child,parent in (('camera','motion'),('shot_plan','audio_intent'),
                             ('effects_master','sound_plan'),('light','background_layout')):
            owners,selected,guards,z,v = deepcopy(self.args)
            sid = owners[z[child]][0]
            guards[sid][z[parent]] = selected[sid].pop(z[parent])
            with self.subTest(edge=child),self.assertRaises(ValueError):
                T._request(owners,selected,guards,z,v)

    def test_exact_prop_raster_ancestry(self):
        from studio import scene_production_roles as SPR
        rq,ledger,raster,candidate,complete = (self.ids[k] for k in (0,4,5,6,7))
        owners,selected,guards,_,_ = self.args
        _,local = T._request(*self.args)
        _,work,layer = selected[owners[raster][0]]
        owners['implementation'] = ('implementation',dict(id='implementation',kind='code'))
        selected[owners[work][0]]['implementation'] = owners['implementation']
        guards[owners[layer][0]]['implementation'] = owners['implementation']
        self.assertEqual(T._request(*self.args)[1],local)

        def replay(args, stale=False):
            # The registered checker sees current semantic pins, without stage IDs.
            outputs,chosen,protected,_,_ = args
            refs = {i:pin(i,o['kind'],PC.digest(i)) for i,(_,o) in outputs.items()}
            def rows(table,sid):
                return [dict(refs[i]) for i in reversed(table.get(sid,{}))]
            records = {i:dict(refs[i],fps=o.get('fps'),parents=rows(chosen,sid),
                              guard_parents=rows(protected,sid)) for i,(sid,o) in outputs.items()}
            if stale:
                records[work]['version'] += 1
            m = SimpleNamespace(d={'artifacts':records})
            return SC.check_links(local,{i:(None,o) for i,o in records.items()},
                                  lambda i:list(SPR.semantic(m,i)),
                                  lambda i:list(SPR.semantic(m,i,True)))

        self.assertCountEqual(replay(self.args),local['clips'].values())
        with self.assertRaises(ValueError):
            replay(self.args,stale=True)
        for child,parents in ((raster,[rq,work,layer]),(layer,[rq,work]),
                              (work,[rq,'layout','prop','stage','tracks']),
                              (ledger,[rq,raster,work,layer]),(candidate,[rq,raster,ledger]),
                              (complete,[candidate,raster]),('join',['prop','tracks'])):
            for parent in parents:
                for change in ('absent','substitute','guard-only'):
                    args = deepcopy(self.args)
                    outputs,chosen,protected,_,_ = args
                    sid = outputs[child][0]
                    src,o = chosen[sid].pop(parent)
                    if change == 'substitute':
                        outputs['foreign'] = ('foreign',dict(o,id='foreign'))
                        chosen['foreign'] = chosen[src].copy()
                        protected['foreign'] = protected[src].copy()
                        chosen[sid]['foreign'] = outputs['foreign']
                    elif change == 'guard-only':
                        protected[sid][parent] = outputs[parent]
                    with self.subTest(child=child,parent=parent,change=change):
                        with self.assertRaises(ValueError):
                            T._request(*args)
                        with self.assertRaises(ValueError):
                            replay(args)
        for child in (work,layer,raster,rq):
            args = deepcopy(self.args)
            args[2][owners[child][0]]['tracks'] = owners['tracks']
            with self.subTest(hidden_guard=child),self.assertRaises(ValueError):
                T._request(*args)
            with self.subTest(hidden_registered_guard=child),self.assertRaises(ValueError):
                replay(args)
        for i in guards[owners[rq][0]]:
            args = deepcopy(self.args)
            del args[2][owners[rq][0]][i]
            with self.subTest(missing_guard=i),self.assertRaises(ValueError):
                T._request(*args)
            with self.subTest(missing_registered_guard=i),self.assertRaises(ValueError):
                replay(args)
        request = owners[rq][0]
        perf, = [i for i in guards[request] if owners[i][1]['kind']=='source-performance-requirements']
        other, = [i for i,(_,o) in owners.items() if i!=perf and o['kind']==owners[perf][1]['kind']]
        del guards[request][perf]
        guards[request][other] = owners[other]
        with self.assertRaises(ValueError):
            T._request(*self.args)
        with self.assertRaises(ValueError):
            replay(self.args)

    def test_wrong_native_roster_and_changed_visual_receipt(self):
        ids,pins,v = self.ids,self.pins,self.visual
        for frames in (self.frames[:-1],self.frames[::-1],self.frames[:1]+self.frames[:-1]):
            with self.assertRaises(ValueError):
                T._visual(self.graph,self.scene,ids,frames,self.outputs,'cuts')
        with self.assertRaises(ValueError):
            T._visual(self.graph,self.scene,ids,self.frames,self.outputs,'other-cuts')
        grant = PC.digest('test-only')
        source = dict(actor_sequence=pins[v['sequence']],story_review=pins[v['review']],
            visuals={int(r):pins[i] for r,i in v['clips'].items()},
            frames=[pins[i] for i in v['proofs']],production_release=False)
        receipt = T.SB.visual_receipt({pins[i]['kind']:pins[i] for i in ids[:-1]},source,grant)
        T._receipt(v,ids,pins,grant,receipt)
        for change in (lambda x:x['visuals'].pop('48'),lambda x:x['frame_proofs'].reverse(),
                       lambda x:x['story_review'].update(version=2),lambda x:x['actor_sequence'].clear(),
                       lambda x:x.update(source_grant_sha256='a'*64),lambda x:x.update(audio_verified=True)):
            q = deepcopy(receipt)
            change(q)
            with self.assertRaises(ValueError):
                T._receipt(v,ids,pins,grant,q)

    def test_foreign_record_or_stale_review(self):
        _,local = T._request(*self.args)
        doc,*rest = unsigned_record(local,self.pins)
        T._record(doc,*rest)
        for change in (lambda x:x['roles']['effects_master'].update(version=2),
                       lambda x:x['roles']['rendered'].update(kind='rendered'),
                       lambda x:x['independent_reviews'].pop(),lambda x:x['clips'].pop('60'),
                       lambda x:x['exports']['24'].reverse(),lambda x:x['global_samples'].reverse(),
                       lambda x:x.update(production_release=True),lambda x:x.update(source_panels=[])):
            stale = deepcopy(doc)
            change(stale)
            with self.assertRaises(ValueError):
                T._record(stale,*rest)


if __name__=='__main__':
    unittest.main()
