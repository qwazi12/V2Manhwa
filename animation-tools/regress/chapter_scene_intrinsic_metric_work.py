"""Exact chapter-origin intrinsic metadata routing with inert documentary fixtures."""
import copy,tempfile,sys,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace as NS
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.chapter_actor_global_boundary import F,header_only
from regress.scene_intrinsic_binding import pin
from plan import chapter_scene_intrinsic_metric_work as M,story,readings as RD,schema as X
from motion import worker as W
from series import chapter_scene_asset_source as C
from assets import chapter_scene_actor_intrinsic as A
from world import chapter_scene_prop_intrinsic as P,chapter_environment_intrinsic as E
class Tests(unittest.TestCase):
    def fixture(self,h,name,who,verb,places,props,*,height=1.75):
        with patch.object(F,'png',side_effect=header_only):q=F.fixture(h,name,who,verb,places,props)
        ctx=q['chapter_context'];entity=name+':'+who.lower();panel=ctx['panels'][0];sp=[dict(chapter=1,panel=panel['panel'],sha256=panel['crop_sha256'])]
        # Synthetic source-context fact control, no actual catalog grant or
        # signed asset. Actual registered derive must replay current CSR/CAT/BIND.
        facts=[dict(id='state',kind='fact',subject=entity,field='state',value='work',spans=sp),dict(id='height',kind='fact',subject=entity,field='height_m',value=height,spans=sp)]
        asof=dict(series_id=name,chapter=1,facts=facts,conflicts=[]);asof['answer_sha256']=X.sha(asof)
        ctx['world_reference']=dict(format='authorized-series-context-1',registry_world=ctx.get('world_reference'),catalog_as_of=asof);ctx['response_contract']['required']=RD.chapter_requirements(ctx)
        ctx['context_sha256']=X.sha({k:v for k,v in ctx.items() if k!='context_sha256'});q['request_sha256']=X.sha({k:v for k,v in q.items() if k!='request_sha256'})
        files,reg=F.envelopes(q,who,verb,places,props);r=RD.compare(q['text'],files,reg,chapter_request=q)['reading'];s=story.text_source(q['text'],'typed story');c=C.source_scope(q,s,r);jobs=C.jobs(c)
        wp=pin('source-work',C.WORK);work=dict(format=C.WORK_RULE,source_authority=pin('source-authority',C.SOURCE),source=pin('canonical-package','data'),normalized=pin('normalized','story-source'),reading=pin('reading','story-reading'),chapter_record=pin('chapter-record','chapter-source-record'),source_event='inert-fixture-only',scene_scope=c,jobs=jobs,production_release=False)
        common={k:work[k] for k in ('source_authority','source','chapter_record','source_event')};common.update(source_work=wp,series=name,chapter=1,metric_placement=False,production_release=False)
        # Inert source intrinsic role shapes only; no fake C2/C3 artwork or
        # actual approval. Actual worker refuses non-current/unsigned fixtures.
        j=next(j for j in jobs if j['subject']['kind']=='character');e=j['subject'];a=dict(source_entity=e['source_entity'],canonical_entity=e['canonical_entity'],asset_actor=e['asset_actor'],source_work_job=j['job_id'],state='work',state_evidence=j['source_state_candidate'],height_m=height,height_fact='height',source_geometry_sha256='a'*64,source_panel_occurrences=M.actor_occurrences(j),**{k:pin(k+'-fixture',v) for k,v in A.ROLES.items()})
        actor=dict(format=A.rules(A.BIND),actors=[a],authority='APPROVED_CURRENT_CHAPTER_ACTOR_INTRINSIC_ONLY_NO_PLACEMENT_OR_PHYSICAL_STATE',physical_state_verified=False,provider_authorized=False,**common)
        geometry=dict(format='metric-prop-geometry-1',props={});docs={}
        for n,j in enumerate(jobs):
            if j['subject']['kind']!='prop':continue
            i=j['subject']['source_entity'];common_doc=dict(anchor=P.source_anchor(c,j),basis='rh-yup-m',units=W.UNITS,method='calibrated-reference',origin='inert independent numeric fixture')
            p=dict(shape=dict(kind='box',size=[.2,.3+n*.02,.2]),mass=dict(value=1.,source='inert mass measurement'),source='inert shape measurement');mat=dict(id='wood',source='inert calibrated material')
            docs['m'+i]=W.canon(dict(format=P.MATERIAL,measurements=mat,**common_doc));docs['g'+i]=W.canon(dict(format=P.GEOMETRY,measurements=p,**common_doc));geometry['props'][i]=dict(p,material=dict(mat,sha256=W.sha(docs['m'+i])))
        fields=P.scope(q,s,r,c,jobs,geometry,docs);prop=dict(format=P.rules(P.BIND),fields=fields,authority='CURRENT_SIGNED_CANONICAL_CHAPTER_PROP_INTRINSIC_DOCUMENTARY_SCOPE_ONLY',documentary_metric_approved=True,art_approved=False,physical_support_verified=False,**common)
        er=E.source_roster(q,s,r,c,jobs);cal={}
        for n,(scene,z) in enumerate(er.items()):
            pid=z['plan']['places'][0]['surfaces'][0]['id'];obj='floor-'+str(n);width=4+n
            geom=dict(objects=[dict(id=obj,static=True,p=[0,0,0],q=[1,0,0,0])],surfaces={pid:dict(object=obj,local=[[-width,0,-width],[-width,0,width],[width,0,width],[width,0,-width]],friction=dict(value=.5,source='inert friction'),source='inert finite geometry')},anchors={'spawn':dict(surface=pid,polygon_xz=[[-.3,-.3],[.3,-.3],[.3,.3],[-.3,.3]],role='entry',source='inert placement region')})
            mat=z['plan']['places'][0]['surfaces'][0]['material'];mat=mat if mat not in (None,'','unknown','not stated','unresolved') else 'tile'
            app=dict(surface_materials={pid:mat},palette={mat:[40+n,80,120]},panel_states=[dict(panel=p['panel'],crop_sha256=p['crop_sha256'],analysis_sha256=p['analysis_sha256'],source_claims_sha256=E.sha(dict(environment=p['environment_claims'],facts=p['source_environment_facts'],events=p['source_environment_events'],elements=p['elements'])),weather=None,lighting=None,sky=None) for p in z['environment']['panels']])
            for k,v in ((E.GEOMETRY,geom),(E.APPEARANCE,app)):cal[scene+k]=W.canon(dict(format=k,anchor=z['anchor'],basis='rh-yup-m',units=W.UNITS,method='calibrated-reference',origin='inert independent documentary fixture',measurements=v))
        env=dict(format=E.rules(E.BIND),scenes=E.scope(q,s,r,c,jobs,cal),authority='CURRENT_SIGNED_CANONICAL_CHAPTER_ENVIRONMENT_DOCUMENTARY_SCOPE_ONLY',documentary_approved=True,art_approved=False,physical_support_verified=False,**common)
        return q,s,r,work,wp,actor,pin('actor',A.BIND),prop,pin('prop',P.BIND),geometry,env,pin('env',E.BIND)
    def test_exact_current_source_local_metric_roster(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            for a in [('oak','Mira','walks',['shop','yard'],['cup','crate']),('ash','Niko','waits',['hall','hall'],['clock','bench'])]:
                x=self.fixture(h,*a);z=M.compile_scope(*x)
                self.assertEqual(z['origin'],'canonical-chapter-panels');self.assertFalse(z['actual_source_coverage_verified']);self.assertFalse(z['metric_placement']);self.assertFalse(z['production_release']);self.assertEqual(len(z['scenes']),len(set(a[-2])))
                self.assertEqual([p for s in z['scenes'] for p in s['source_panels']],x[0]['chapter_context']['ordered_panels'])
                for scene in z['scenes']:
                    self.assertTrue(scene['actor_intrinsics'] and scene['prop_intrinsics']);self.assertEqual(scene['metric_request']['semantic_plan_sha256'],scene['local_plan_sha256']);self.assertFalse(scene['physical_verified']);self.assertIsNone(scene['opening_coordinates'])
                    self.assertTrue(all(v['environment_scope'] if 'environment_scope' in v else v['unknown_fields'] for v in scene['environment_intrinsic']['panel_states']))
                for fault in ('source','actor','state','height','prop','shape','set','clock','missing','foreign-prop-role'):
                    b=copy.deepcopy(list(x))
                    if fault=='source':b[5]['source_event']='foreign'
                    elif fault=='actor':b[5]['actors'][0]['source_panel_occurrences'].pop()
                    elif fault=='state':b[5]['actors'][0]['state']='other'
                    elif fault=='height':b[5]['actors'][0]['height_m']=1.8
                    elif fault=='prop':b[7]['fields'][0]['canonical_entity']='foreign'
                    elif fault=='shape':next(iter(b[9]['props'].values()))['shape']['size'][0]*=2
                    elif fault=='set':b[10]['scenes'][0]['set_geometry']['objects'][0]['p'][0]+=1
                    elif fault=='clock':b[10]['scenes'][0]['anchor']['local_plan_sha256']='b'*64
                    elif fault=='missing':b[10]['scenes'].pop()
                    else:b[8]['kind']='typed-scene-prop-intrinsic-binding'
                    with self.subTest(fault=fault):self.assertRaises(ValueError,M.compile_scope,*b)
    def test_no_private_scope(self):
        with patch.object(M,'derive',side_effect=AssertionError('private source read before authority')) as read:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=M.KIND,draft=False,version=1,fp='a'*64,sha256='b'*64)}}),id='x');self.assertEqual(M.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,M.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called()
        self.assertTrue(M.roles([C.WORK,A.BIND,E.BIND]));self.assertTrue(M.roles([C.WORK,A.BIND,P.BIND,E.BIND]));self.assertFalse(M.roles([C.WORK,'chapter-local-metric-scope',E.BIND]))
    def test_exact_registered_private_procurement_graph(self):
        from studio import run as RUN,department_graph as DG,policy as POL,scene_runtime_receipts as REC
        import gateset as GS
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            preds=[dict(id='work',run=['{py}',C.WORKER,C.WORK],inputs=['auth'],makes=[C.declaration(C.WORK,'work')])]
            for mod,id in ((A,'actor'),(P,'prop'),(E,'environment')):preds.append(dict(id=id,run=['{py}',mod.WORKER,mod.BIND],inputs=['review'],makes=[mod.declaration(mod.BIND,id)]))
            st=dict(id='metric-work',needs=[x['id'] for x in preds],inputs=[x['id'] for x in preds],run=['{py}',M.WORKER,M.MODE],makes=[M.declaration('metric-work')])
            self.assertEqual(RUN.coordinator_mode(st),M.MODE);self.assertTrue(RUN.chapter_intrinsic_metric_inputs(st,preds,st['inputs']));self.assertTrue(RUN.chapter_intrinsic_metric_inputs(dict(st,needs=['work','actor','environment'],inputs=['work','actor','environment']),[x for x in preds if x['id']!='prop'],['work','actor','environment']))
            for i in range(len(preds)):
                bad=copy.deepcopy(preds);bad[i]['diagnostic']=True;self.assertRaises(ValueError,RUN.chapter_intrinsic_metric_inputs,st,bad,st['inputs'])
            self.assertRaises(ValueError,RUN.coordinator_mode,dict(st,diagnostic=True));self.assertRaises(ValueError,RUN.coordinator_mode,dict(st,guard_inputs=['other']))
            self.assertEqual(DG.declaration(M.MODE,'metric-work',{'output_id':'metric-work'}),(M.WORKER,'planning',st['makes']))
            self.assertIn(M.MODE,RUN.MEDIA_MODES);self.assertIn(M.MODE,RUN.PRIVATE_GATE_READ_MODES);self.assertEqual(POL.POLICY['gates'][M.KIND]['chapter-intrinsic-metric-work'],M.RULES);self.assertIs(GS.routed(M.KIND,'chapter-intrinsic-metric-work')[0],M.gate)
            p=h/'project.json';p.write_bytes(W.canon(dict(name='private-chapter-metric',stages=[st])))
            with patch.object(RUN,'load',side_effect=AssertionError('private source read before authorization')) as read:
                for approved in (False,True):
                    r,code=RUN.run(p,h/'out',approved_media=approved);self.assertEqual(code,3);self.assertEqual(r['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
                read.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
