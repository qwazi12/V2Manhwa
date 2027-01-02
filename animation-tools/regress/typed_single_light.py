"""Unsigned text and layout topology only. No worker, key or light response."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import run as RUN
from regress.source_fixture_helpers import pin
from studio import typed_light_requests as T

L,PC,SA = T.L,T.PC,T.TP.SAS


def fixture(home):
    # Unopened documentary placeholders. The production path must recheck
    # every source, job, layout, render guard and independent receipt.
    f = str(home/'inert.json')
    raw = dict(id='src-story',department='intake',kind='data',files=[f],
               assets={f:{'sha256':PC.digest('inert'),'is':'unsigned test only'}})
    stages = [raw]
    root, = PC.source_outputs(raw,home,T.RUN.PL.POLICY,ROOT)
    def slot(i,kind):
        stages.append(dict(id=i,department='layout',needs=[],run=['{py}','studio/project_factory.py',
            'fixture'],makes=[dict(id=i,kind=kind,path=i+'.json')]))
    def stage(i,mode,ids,guards=(),**params):
        worker,dept,makes = L.DG.declaration(mode,i,dict(params,output_id=i))
        deps = ['src-story' if j==root['id'] else j for j in ids+list(guards)]
        stages.append(dict(id=i,department=dept,needs=deps,inputs=ids,guard_inputs=list(guards),
                           run=['{py}',worker,mode],makes=makes,retries=0))
    source,reading = 'source-normalization','reading-normalization'
    stage(source,'normalize-source',[root['id']])
    for i in ('primary','second','review'):
        slot(i,'data')
    stage(reading,'normalize-reading',[root['id'],source,'primary','second','review'])
    stage('authority',SA.SOURCE,[root['id'],source,reading])
    for i,k in [('local','plan-2'),('original','plan-2'),('stage','stage'),('motion','motion'),
                ('camera','camera'),('picture','picture-plan'),('continuity','approved-continuity-compile'),
                ('src-world-directive-source','data'),('src-wind-authoring-source','data'),
                ('src-world-directive-review-packet','data'),('src-wind-transition-review-packet','data')]:
        slot(i,k)
    base = ['local','stage','motion']
    for name,src,review in [('world','src-world-directive-source','src-world-directive-review-packet'),
                            ('wind','src-wind-authoring-source','src-wind-transition-review-packet')]:
        stage(name,L.WSP.MODE,[source,reading,*base,src,review],scoped=True)
    stage('directive',T.RUN.APPROVED_DIRECTIVES_MODE,[*base,'src-world-directive-source','world'],
          ['continuity'],scoped=True)
    stage('prompt',L.NLA.REQUEST,[source,'authority',*base,'camera','picture','directive'])
    stage('response',L.NLA.RESULT,['prompt'])
    stage('layout',L.EJ.LAYOUT_MODE,['motion','camera','picture','prompt','response'])
    row = dict(scene='local-scene',plan='local',stage='stage',motion='motion',camera='camera',
               runtime_plan='runtime',global_frames=[0,2],native_range=[0,20])
    z = dict(scene=row['scene'],stage='stage',motion='motion',camera='camera',picture='picture',
             background_layout='layout',background_layout_result='response')
    return dict(name='local',fps=[24,48,60],stages=stages),row,z


def private_fixture(home):
    """Only the original packet topology changes. No response bytes or grants."""
    from regress import typed_directive_intake as D
    project,row,z = fixture(home)
    project['source'] = dict(origin=SA.OS.ORIGIN)
    roots,targets = D.fixture()
    stages = project['stages']
    slots = {s['id']:s for s in stages}
    prefix = stages[:stages.index(slots['src-world-directive-source'])]
    suffix = stages[stages.index(slots['world']):]
    # Match real file ownership and distinct normalization artifact IDs.
    rename = {'source-normalization':'story-source','reading-normalization':'story-reading'}
    for sid,st in roots[0].items():
        if 'files' not in st:
            continue
        path = str(home/st['files'][0])
        prefix.append(dict(st,files=[path],assets={path:st['assets'][st['files'][0]]}))
        rename[sid] = roots[1][sid][0]['id']
    for sid in ('source-normalization','reading-normalization'):
        slots[sid]['makes'][0]['id'] = rename[sid]
    for s in prefix+suffix:
        if 'inputs' in s:
            s['inputs'] = [rename.get(i,i) for i in s['inputs']]
    slots['stage']['needs'] = ['local']
    slots['motion']['needs'] = ['stage']
    project['stages'] = prefix
    graph = PC.project_structure(project,RUN.PL.POLICY,ROOT,home)
    for name,key in [('world',T.I.WORLD),('wind',T.I.WIND)]:
        proof = slots[name]
        ids,deps = targets[key]
        parents = proof['inputs'][:6]+ids[6:]
        producers = proof['needs'][:6]+deps[6:]
        q = D.declare(graph,parents,producers,'unsigned-'+name)
        prefix.append(graph[0][q['id']])
        proof['inputs'] = [*parents[:6],q['id'],*parents[6:]]
        proof['needs'] = [*producers[:6],q['id'],*producers[6:]]
    prefix.extend(suffix)
    return project,row,z


class Tests(unittest.TestCase):
    def test_direct_layout_evidence_and_unsigned_hold(self):
        with tempfile.TemporaryDirectory() as root:
            home = Path(root).resolve()
            p,row,z = fixture(home)
            def propose(doc):
                b = T.B.E._Batch(doc,home)
                local,work = T._orders(b,row,z)
                return b.finish(),b.pending,local,work
            doc,q,local,work = propose(p)
            self.assertEqual([i['mode'] for i in q],[L.NL.REQUEST,L.E.LIGHT])
            refs = ['source-normalization','world']
            self.assertEqual(q[0]['inputs'],['layout',*refs])
            self.assertEqual(q[1]['inputs'],['layout',q[0]['id'],*refs])
            self.assertEqual(local['light_world_evidence'],'world')
            self.assertEqual(propose(doc),(doc,[],local,work))
            for sid,old,new in [('prompt','local','original'),('prompt','authority','original'),
                                ('directive','world','wind'),('world','src-world-directive-review-packet','src-wind-transition-review-packet'),
                                (q[1]['id'],'world','wind')]:
                bad = deepcopy(doc)
                st, = [s for s in bad['stages'] if s['id']==sid]
                for k in ('needs','inputs'):
                    st[k][st[k].index(old)] = new
                with self.subTest(stage=sid,changed=old),self.assertRaises(ValueError):
                    propose(bad)
            same,pending,holds = T.after_request(None,doc,home,PC.digest(doc),[],None,None,None,{})
            self.assertEqual((same,pending),(doc,[]))
            self.assertIn('signed',holds[0]['reason'])

    def test_distinct_private_directives_before_lighting(self):
        with tempfile.TemporaryDirectory() as root:
            home = Path(root).resolve()
            p,row,z = private_fixture(home)
            def propose(doc):
                b = T.B.E._Batch(doc,home)
                local,work = T._orders(b,row,z)
                return b.finish(),b.pending,local,work
            doc,q,local,work = propose(p)
            refs = sorted(['story-source','world'])
            self.assertEqual([r['inputs'] for r in q],[['layout',*refs],['layout',q[0]['id'],*refs]])
            self.assertEqual(local['light_world_evidence'],'world')
            self.assertEqual(local['wind_evidence'],'wind')
            self.assertEqual(propose(doc),(doc,[],local,work))
            for fault in ('swap','repeat','omit','support','original','command','packet','origin'):
                bad = deepcopy(doc)
                by = {s['id']:s for s in bad['stages']}
                world,wind = by['world'],by['wind']
                intake = by[world['inputs'][6]]
                if fault=='swap':
                    for k in ('inputs','needs'):
                        world[k][6],wind[k][6] = wind[k][6],world[k][6]
                elif fault=='repeat':
                    for k in ('inputs','needs'):
                        wind[k][6] = world[k][6]
                elif fault=='omit':
                    for k in ('inputs','needs'):
                        wind[k].pop(6)
                elif fault=='support':
                    for k in ('inputs','needs'):
                        world[k][7:] = reversed(world[k][7:])
                elif fault=='original':
                    for k in ('inputs','needs'):
                        world[k][2] = 'original'
                elif fault=='command':
                    intake['run'].append('unrelated')
                elif fault=='packet':
                    intake['makes'][0]['path'] = 'foreign.json'
                else:
                    bad['source']['origin'] = 'foreign'
                with self.subTest(fault=fault),self.assertRaises(ValueError):
                    propose(bad)
            held,pending,holds = T.after_request(None,doc,home,PC.digest(doc),[],None,None,None,{})
            self.assertEqual((held,pending),(doc,[]))
            self.assertIn('signed',holds[0]['reason'])

    def test_text_projection_only(self):
        row = dict(scene='local',runtime_plan='runtime',global_frames=[0,2],native_range=[0,20])
        origin = dict(id='local',source_units=['unit'],global_frames=[0,2],window=dict(native_range=[0,20]))
        z = dict(scene='local',background_layout='layout',light_world_evidence='world')
        pins = {i:pin(i,k) for i,k in [('source','story-source'),('reading','story-reading'),
            ('layout','background-layout'),('world',L.WSP.KIND),('runtime',T.TP.SP.RT.PLAN)]}
        work = dict(normalized=pins['source'],reading=pins['reading'])
        grant = dict(origin=SA.OS.ORIGIN,event='unsigned')
        projection = dict(runtime=pins['runtime'],source=pins['source'],reading=pins['reading'],
            source_event='unsigned',scene='local',source_units=['unit'],global_frames=[0,2],
            global_native_range=[0,20])
        req = dict(format=L.NL.RULES,layout=pins['layout'],sources=[pins['source'],pins['world']],
                   source_grant=grant,source_projection=projection,source_claim_count=1,
                   source_claims_sha256=PC.digest('inert'),physical_light_verified=False,
                   production_release=False,authority='CURRENT_LAYOUT_AUTHORING_REQUIREMENTS_ONLY')
        def check(d):
            T._prompt(d,z,work,row,origin,pins,grant)
        check(req)
        for change in [dict(source_units=[]),dict(global_native_range=[0,10]),dict(source_panels=[]),
                       dict(source_event='moved'),dict(runtime=dict(pins['runtime'],version=2))]:
            with self.subTest(change=change),self.assertRaises(ValueError):
                check(dict(req,source_projection=dict(projection,**change)))
        for change in [dict(sources=list(reversed(req['sources']))),dict(physical_light_verified=True),
                       dict(source_claim_count=0),dict(production_release=True)]:
            with self.assertRaises(ValueError):
                check(dict(req,**change))


if __name__=='__main__':
    unittest.main()
