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
