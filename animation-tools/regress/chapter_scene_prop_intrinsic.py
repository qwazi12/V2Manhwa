"""Canonical source prop documentary fixtures only; no media/provider/real approval."""
import copy,tempfile,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.chapter_actor_global_boundary import F,header_only
from series import chapter_scene_asset_source as C
from plan import story,readings as RD
from world import chapter_scene_prop_intrinsic as P
from motion import worker as W
class Tests(unittest.TestCase):
    def test_two_canonical_source_prop_calibration_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            for args in [('oak','Mira','walks',['shop','yard'],['cup','crate']),('ash','Niko','waits',['hall','hall'],['clock','bench'])]:
                with patch.object(F,'png',side_effect=header_only):q=F.fixture(h,*args)
                files,reg=F.envelopes(q,*args[1:]);r=RD.compare(q['text'],files,reg,chapter_request=q)['reading'];s=story.text_source(q['text'],'typed story');c=C.source_scope(q,s,r);j=C.jobs(c)
                geometry=dict(format='metric-prop-geometry-1',props={});docs={}
                for n,job in enumerate(j):
                    if job['subject']['kind']!='prop':continue
                    who=job['subject']['source_entity'];anchor=P.source_anchor(c,job)
                    shape=dict(kind='box',size=[.2+n*.01,.4,.2]);mass=dict(value=1+n*.1,source='disposable exact independent source measurement');mat=dict(id='wood',source='disposable material measurement')
                    common=dict(anchor=anchor,basis='rh-yup-m',units=W.UNITS,method='calibrated-reference',origin='synthetic independent numerical control only')
                    docs['material-'+who]=W.canon(dict(format=P.MATERIAL,measurements=mat,**common))
                    p=dict(shape=shape,mass=mass,source='synthetic calibrated reference only');docs['geometry-'+who]=W.canon(dict(format=P.GEOMETRY,measurements=p,**common))
                    geometry['props'][who]=dict(p,material=dict(mat,sha256=W.sha(docs['material-'+who])))
                rows=P.scope(q,s,r,c,j,geometry,docs);self.assertEqual({x['source_entity'] for x in rows},set(geometry['props']));self.assertTrue(all(x['metric_placement'] is None and not x['art_approved'] and not x['physical_support_verified'] for x in rows))
                a=next(iter(docs));g=next(k for k in docs if k.startswith('geometry-'))
                for fault in ('wrong-panel','wrong-registry','wrong-scene','future-chapter','wrong-material','stale-shape','missing-document','foreign-prop','source-work'):
                    d=copy.deepcopy(docs);x=copy.deepcopy(geometry);jobs=copy.deepcopy(j)
                    if fault in ('wrong-panel','wrong-registry','wrong-scene','future-chapter','foreign-prop'):
                        co=W.exact_json(d[a],'fixture')
                        if fault=='wrong-panel':co['anchor']['source_panels'].pop()
                        elif fault=='wrong-registry':co['anchor']['registry']['version']+=1
                        elif fault=='wrong-scene':co['anchor']['scene_occurrences']=['foreign']
                        elif fault=='future-chapter':co['anchor']['chapter']+=1
                        else:co['anchor']['source_entity']='foreign'
                        d[a]=W.canon(co)
                    elif fault=='wrong-material':x['props'][next(iter(x['props']))]['material']['sha256']='a'*64
                    elif fault=='stale-shape':co=W.exact_json(d[g],'geometry');co['measurements']['shape']['size'][0]*=2;d[g]=W.canon(co)
                    elif fault=='missing-document':d.pop(a)
                    else:jobs.pop()
                    with self.subTest(fault=fault):self.assertRaises(ValueError,P.scope,q,s,r,c,jobs,x,d)
    def test_disposable_distinct_exact_documentary_review_signatures(self):
        from manifest import Manifest
        import keys
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();trust,people=keys.make(h/'keys',{'owner':'owner','reviewer':'reviewer'});h=h/'project';h.mkdir();m=Manifest(h/'manifest.json',project='chapter-prop-fixture',trust=trust)
            (h/'input.json').write_text('{}');m.register('source','data','input.json',draft=False);m.source('disposable signature fixture only',True,people['owner'])
            d=dict(format=P.rules(P.REVIEW),source_event=m.d['source']['event'],fields=[dict(canonical_entity='independent-fixture:clock',intrinsic_sha256='a'*64)])
            (h/'review.json').write_bytes(W.canon(d));m.register('review',P.REVIEW,'review.json',parents=['source'],draft=False);a=m.d['artifacts']['review']
            m.record('review',P.OWNER,'PASS',P.decision(P.OWNER,d),rule_version=P.OWNER+'-1',by=people['owner'])
            m.record('review',P.REVIEWER,'PASS',P.decision(P.REVIEWER,d),rule_version=P.REVIEWER+'-1',by=people['owner'])
            self.assertRaises(ValueError,P.verify_reviews,m,a,d)
            m.record('review',P.REVIEWER,'PASS',P.decision(P.REVIEWER,d),rule_version=P.REVIEWER+'-1',by=people['reviewer'])
            self.assertNotEqual(*P.verify_reviews(m,a,d).values())
            bad=copy.deepcopy(d);bad['fields'][0]['intrinsic_sha256']='b'*64;self.assertRaises(ValueError,P.verify_reviews,m,a,bad)
            bad=copy.deepcopy(d);bad['source_event']='foreign';self.assertRaises(ValueError,P.verify_reviews,m,a,bad)
    def test_no_private_scope(self):
        from types import SimpleNamespace as NS
        for mode in P.MODES:
            with patch.object(P,'review',side_effect=AssertionError('private source read before permission')) as read,patch.object(P,'binding',side_effect=AssertionError('private source read before permission')) as bind:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,fp='a'*64,sha256='b'*64)}}),id='x')
                self.assertEqual(P.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,P.stage_metadata,None,None,None,[],[],None,{},mode=mode,approved_media=True);read.assert_not_called();bind.assert_not_called()
        self.assertTrue(P.roles(P.REVIEW,[C.WORK,'data','data','data']));self.assertFalse(P.roles(P.REVIEW,['typed-scene-design-work-orders','data','data','data']))
    def test_registered_prop_intrinsic_route_boundary(self):
        from studio import run as RUN,department_graph as DG,policy as POL,scene_runtime_receipts as REC,media_authority as MA
        import gateset as GS
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();w=dict(id='chapter-work',run=['{py}',C.WORKER,C.WORK],inputs=['chapter-auth'],makes=[C.declaration(C.WORK,'chapter-work')])
            data=[]
            for i in ('geometry','measure','material'):
                path=h/(i+'.json');path.write_text('{}');data.append(dict(id=i,kind='data',files=[str(path)]))
            st=dict(id='chapter-review',needs=[w['id'],*[x['id'] for x in data]],inputs=['chapter-work',*[RUN.stage_artifact_ids(x,h)[0] for x in data]],run=['{py}',P.WORKER,P.REVIEW],makes=[P.declaration(P.REVIEW,'chapter-review')])
            self.assertTrue(RUN.chapter_prop_intrinsic_inputs(st,[w,*data],st['inputs'],h))
            st2=dict(id='chapter-bind',needs=['chapter-review'],inputs=['chapter-review'],run=['{py}',P.WORKER,P.BIND],makes=[P.declaration(P.BIND,'chapter-bind')])
            self.assertTrue(RUN.chapter_prop_intrinsic_inputs(st2,[st],st2['inputs'],h))
            for mode,stage in ((P.REVIEW,st),(P.BIND,st2)):
                self.assertEqual(RUN.coordinator_mode(stage),mode);self.assertIn(mode,RUN.MEDIA_MODES);self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(mode,RUN.CODE_GUARD_MODES)
                self.assertEqual(DG.declaration(mode,stage['id'],{'output_id':stage['id']}),(P.WORKER,'layout',stage['makes']))
                gate='chapter-prop-intrinsic-review' if mode==P.REVIEW else 'chapter-prop-intrinsic-binding'
                self.assertIs(GS.routed(mode,gate)[0],P.gate);self.assertIn('studio/scene_runtime_receipts.py',GS.routed(mode,gate)[1]);self.assertEqual(POL.POLICY['gates'][mode][gate],P.rules(mode))
                self.assertRaises(ValueError,RUN.coordinator_mode,dict(stage,diagnostic=True));self.assertRaises(ValueError,RUN.coordinator_mode,dict(stage,guard_inputs=['extra']))
                self.assertTrue(MA.roster({'stages':[stage]},[stage['id']],RUN.coordinator_mode,RUN.MEDIA_MODES))
            self.assertRaises(ValueError,RUN.chapter_prop_intrinsic_inputs,st,[dict(w,diagnostic=True),*data],st['inputs'],h)
            self.assertRaises(ValueError,RUN.chapter_prop_intrinsic_inputs,st,[dict(w,run=['{py}','fake.py','wrong']),*data],st['inputs'],h)
            project=h/'project.json';project.write_bytes(W.canon(dict(name='private-prop',stages=[st2])))
            with patch.object(RUN,'load',side_effect=AssertionError('private source read before signed grant')) as read:
                for approved in (False,True):
                    r,code=RUN.run(project,h/'out',approved_media=approved);self.assertEqual(code,3);self.assertEqual(r['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
                read.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
