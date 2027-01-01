"""Canonical chapter local native metric documentary numeric controls.
No actual approved source design/art, model or media generation.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from motion import chapter_scene_local_metric as L,worker as W
from plan import chapter_scene_intrinsic_metric_work as M,chapter_scene_native as CN,planner as PP,schema as X
from world import chapter_environment_intrinsic as E,chapter_environment_native_material as N
from regress.chapter_scene_intrinsic_metric_work import Tests as Fixture
from regress.layout_requirements import fixture as metric_fixture
from regress.f6_motion import F

def cases(home,series,actor,locations,props,*,explicit=False,production_shaped_rig=False):
    args=list(Fixture().fixture(home,series,actor,'waits',locations,props,height=F.BODIES['tall']['height']))
    q,S,R,work,wp,actors,ap,prop,pp,geometry,env,ep=args
    schedule=CN.propose_schedule(PP.make(S,reading=R,delivery_rates=(24,48,60)),R,q)
    er=E.source_roster(q,S,R,work['scene_scope'],work['jobs']);cal={};binds={}
    for n,local in enumerate(schedule['scenes']):
        scene=local['scene'];z=er[scene];p=local['plan'];h=home/('local-'+str(n));h.mkdir()
        K,B,_,rigs=metric_fixture(p,h)
        if explicit:
            for act in p['actions']:
                assert act['verb']=='wait';i,j=p['timing']['actions'][act['id']]['f'];K['action_bindings'][act['id']]=dict(source='independent explicit numerical fixture idle phase',motion_phases={'breathe':[10*i,10*j]})
        for a in actors['actors']:
            if a['source_entity'] not in B['bindings']:continue
            key=B['bindings'][a['source_entity']];r=W.exact_json(rigs[key],'fixture rig');r['character']=a['asset_actor']
            if production_shaped_rig:r['fixture']=False # inert metadata specimen only, not an actual enrolled production rig
            a['sheet']['sha256']=r['sheet']['sha256'];rigs[key]=W.canon(r);B['rig_sha256'][key]=W.sha(rigs[key]);a['rig']['sha256']=W.sha(rigs[key])
            a['source_geometry_sha256']=L.sha(r)
        G={k:K[k] for k in ('objects','surfaces','anchors')};sid=p['places'][0]['surfaces'][0]['id'];mat=p['places'][0]['surfaces'][0]['material'];mat=mat if mat not in N.UNKNOWN else 'brick'
        app=dict(surface_materials={sid:mat},palette={mat:[30+n,70,120]},panel_states=[dict(panel=panel['panel'],crop_sha256=panel['crop_sha256'],analysis_sha256=panel['analysis_sha256'],source_claims_sha256=E.sha(dict(environment=panel['environment_claims'],facts=panel['source_environment_facts'],events=panel['source_environment_events'],elements=panel['elements'])),weather=None,lighting=None,sky=None) for panel in z['environment']['panels']])
        for kind,measurements in ((E.GEOMETRY,G),(E.APPEARANCE,app)):
            cal[scene+kind]=W.canon(dict(format=kind,anchor=z['anchor'],basis='rh-yup-m',units=W.UNITS,method='calibrated-reference',origin='independent numerical fixture only',measurements=measurements))
        binds[scene]=K,B,rigs
    env['scenes']=E.scope(q,S,R,work['scene_scope'],work['jobs'],cal)
    Mwork=M.compile_scope(*args)
    for j,local in zip(Mwork['scenes'],schedule['scenes']):
        K,B,rigs=binds[j['scene']];Pr=dict(format='metric-prop-geometry-1',props={x['source_entity']:geometry['props'][x['source_entity']] for x in j['prop_intrinsics']})
        intent=L.intent(Mwork,j);packet=dict(format=L.PACKET,intent=intent,kit='kit',binding='binding',claims='claims',calibrations=['cal'])
        fields=[];values={};unit=local['source']['units'][0]
        for role,obj in [('kit',K),('bindings',B),('props',Pr)]:
            for path,v in L.LA.leaves(obj):
                k=role+path;values[k]=v;fields.append(dict(role=role,path=path,calibration='cal',measurement=k))
        C=dict(format=L.LA.CAL,origin='independent disposable numeric control',basis='rh-yup-m',units=W.UNITS,source_unit=unit['id'],quote=unit['text'],span=[0,len(unit['text'])],method='surveyed-metric',values=values,scene_intent=intent)
        envproof=dict(format=N.FORMAT,environment=dict(E.check_kit(env,j['scene'],local['plan'],K),binding=ep,source_work=wp,source_event=work['source_event']),environment_surface_materials=N.material_inputs(env,j['scene'],local['plan'],K),physical_verified=False,production_release=False)
        yield [q,S,R,Mwork,packet,K,B,Pr,rigs,dict(format=L.LA.CLAIMS,fields=fields),{'cal':C},envproof]

class Tests(unittest.TestCase):
    def test_two_actual_numeric_source_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('spruce','Ira',['station'],['cup']),('willow','Sora',['garden','hall'],['pail','clock'])]:
                h=Path(t).resolve()/label;h.mkdir()
                for args in cases(h,label,who,places,props):
                    d=L.numeric(*args);self.assertEqual(d['origin'],'canonical-chapter-panels');self.assertFalse(d['physical_state_verified']);self.assertFalse(d['production_release']);self.assertFalse(d['source_coverage']);self.assertFalse(L.ST.problems(d['stage']));self.assertTrue(d['fields'])
                    self.assertTrue(d['environment_scope']['named_set_surfaces'])
                    for fault in ('scene','clock','source','rig','prop','claim','cal','env','geometry'):
                        b=copy.deepcopy(args)
                        if fault=='scene':b[4]['intent']['scene']='foreign'
                        elif fault=='clock':b[4]['intent']['global_frames'][1]+=2
                        elif fault=='source':b[0]['request_sha256']='f'*64
                        elif fault=='rig':b[8][next(iter(b[8]))]+=b' '
                        elif fault=='prop':next(iter(b[7]['props'].values()))['mass']['value']+=1
                        elif fault=='claim':b[9]['fields'].pop()
                        elif fault=='cal':b[10]['cal']['scene_intent']['location']='foreign'
                        elif fault=='env':next(iter(b[11]['environment_surface_materials'].values()))['id']='wrong'
                        else:b[5]['objects'][0]['p'][0]+=1
                        with self.subTest(fault=fault):self.assertRaises(ValueError,L.numeric,*b)
    def test_private_read_refused(self):
        for mode in L.MODES:
            with patch.object(L.MA,'active',side_effect=L.MA.Refused('no exact source permission')),patch.object(L.PC,'exact') as read,patch.object(L.TREE,'selected_tree') as tree:
                c=NS(m=NS(d={'artifacts':{'x':dict(kind=mode,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
                self.assertEqual(L.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,L.stage_metadata,None,None,None,[],[],None,{},mode=mode,approved_media=True);read.assert_not_called();tree.assert_not_called()
    def test_exact_review_scope_and_roles(self):
        self.assertTrue(L.roles(L.REVIEW,['data']*5+['skeleton','articulation',M.KIND,E.BIND]));self.assertFalse(L.roles(L.REVIEW,['data']*5+['skeleton','articulation',M.KIND]));self.assertFalse(L.roles(L.REVIEW,['data']*5+['skeleton',M.KIND,E.BIND]));self.assertTrue(L.roles(L.RETURN,[L.REVIEW]));self.assertFalse(L.roles(L.RETURN,[M.KIND]))
        d={'format':L.RR,'source_event':'fixture','proof':{'scene':'A'}}
        o=dict(by='Owner',key_id='fixture-o',event='o',evidence=L.decision(L.OWNER,d));r=dict(by='Reviewer',key_id='fixture-r',event='r',evidence=L.decision(L.REVIEWER,d));m=NS(d={'source':{'by':'Owner','key_id':'fixture-o'}})
        with patch.object(L,'signed',side_effect=[o,r]):self.assertEqual(L.verify_reviews(m,{},d),{'owner_event':'o','review_event':'r'})
        for ro,rr in ((o,{**r,'by':' owner '}),(o,{**r,'key_id':'fixture-o'}),({**o,'by':'other'},r),(o,{**r,'evidence':L.decision(L.REVIEWER,{**d,'proof':{'scene':'B'}})})):
            with patch.object(L,'signed',side_effect=[ro,rr]):self.assertRaises(ValueError,L.verify_reviews,m,{},d)
    def test_actual_disposable_review_signature_scope(self):
        from manifest import Manifest
        import keys
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();trust,people=keys.make(h/'keys',{'owner':'owner','reviewer':'reviewer'});h=h/'project';h.mkdir();m=Manifest(h/'manifest.json',project='chapter-local-metric-fixture',trust=trust)
            (h/'input.json').write_text('{}');m.register('source','data','input.json',draft=False);m.source('disposable signatures only',True,people['owner'])
            d=dict(format=L.RR,source_event=m.d['source']['event'],proof=dict(scene='scene-001',origin='canonical-chapter-panels'))
            (h/'review.json').write_bytes(W.canon(d));m.register('review',L.REVIEW,'review.json',parents=['source'],draft=False);a=m.d['artifacts']['review']
            m.record('review',L.OWNER,'PASS',L.decision(L.OWNER,d),rule_version=L.OWNER_RULE,by=people['owner'])
            m.record('review',L.REVIEWER,'PASS',L.decision(L.REVIEWER,d),rule_version=L.REVIEWER_RULE,by=people['owner']);self.assertRaises(ValueError,L.verify_reviews,m,a,d)
            m.record('review',L.REVIEWER,'PASS',L.decision(L.REVIEWER,d),rule_version=L.REVIEWER_RULE,by=people['reviewer']);self.assertNotEqual(*L.verify_reviews(m,a,d).values())
            bad=copy.deepcopy(d);bad['proof']['scene']='scene-002';self.assertRaises(ValueError,L.verify_reviews,m,a,bad)
    def test_exact_review_return_runner_boundary(self):
        from studio import run as RUN,department_graph as DG,policy as POL,scene_runtime_receipts as REC
        from regress.scene_intrinsic_binding import pin
        import gateset as GS
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve();inputs=['metric-work','environment','rig','articulation'];kinds=[M.KIND,E.BIND,'skeleton','articulation'];preds=[dict(id=i,run=['{py}',worker,mode],makes=[dict(id=i,kind=k,path=i+'.json')],inputs=['source']) for i,k,worker,mode in zip(inputs,kinds,[M.WORKER,E.WORKER,'character/worker.py','assets/articulation_pipeline.py'],[M.MODE,E.BIND,'canonical-skeleton','articulation-adopt'])]
            from assets import rig_successors as RS,articulation_pipeline as AP
            # Correct output declarations and closed predecessor worker modes.
            preds[0].update(inputs=['work','actors','environment'],makes=[M.declaration('metric-work')])
            preds[1].update(inputs=['env-review'],makes=[E.declaration(E.BIND,'environment')])
            preds[2].update(run=['{py}',RUN.RIG_SUCCESSOR_WORKER,'canonical-skeleton'],makes=[RS.declaration('canonical-skeleton','rig')])
            preds[3].update(run=['{py}',RUN.ARTICULATION_WORKER,'articulation-adopt'],makes=[AP.declaration('articulation-adopt','articulation')])
            o=L.declaration(L.REVIEW,'review');roots=[]
            for i in range(5):
                f=h/(str(i)+'.json');f.write_text('{}');roots.append(dict(id='raw'+str(i),kind='data',files=[str(f)]))
            raw=[RUN.stage_artifact_ids(x,h)[0] for x in roots];st=dict(id='review',run=['{py}',L.WORKER,L.REVIEW],inputs=inputs+raw,needs=[x['id'] for x in preds+roots],makes=[o])
            self.assertTrue(RUN.chapter_local_metric_inputs(st,preds+roots,st['inputs'],h))
            for j in range(4):
                bad=copy.deepcopy(preds);bad[j]['diagnostic']=True;self.assertRaises(ValueError,RUN.chapter_local_metric_inputs,st,bad+roots,st['inputs'],h)
                bad=copy.deepcopy(preds);bad[j]['run']=['{py}','foreign.py'];self.assertRaises(ValueError,RUN.chapter_local_metric_inputs,st,bad+roots,st['inputs'],h)
            ret=dict(id='return',run=['{py}',L.WORKER,L.RETURN],inputs=['review'],needs=['review'],makes=[L.declaration(L.RETURN,'return')]);self.assertTrue(RUN.chapter_local_metric_inputs(ret,[st],ret['inputs'],h))
            for mode,stage,gate in ((L.REVIEW,st,'chapter-local-metric-review-data'),(L.RETURN,ret,'chapter-local-metric-return')):
                self.assertEqual(RUN.coordinator_mode(stage),mode);self.assertIn(mode,RUN.MEDIA_MODES);self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(mode,RUN.CODE_GUARD_MODES)
                self.assertEqual(DG.declaration(mode,stage['id'],{'output_id':stage['id']}),(L.WORKER,'layout',stage['makes']));self.assertIs(GS.routed(mode,gate)[0],L.gate);self.assertEqual(POL.POLICY['gates'][mode][gate],L.rules(mode))
                self.assertRaises(ValueError,RUN.coordinator_mode,dict(stage,diagnostic=True));self.assertRaises(ValueError,RUN.coordinator_mode,dict(stage,guard_inputs=['foreign']))
                ks=kinds+['data']*5 if mode==L.REVIEW else [L.REVIEW];ss=stage['inputs'];gg=['src:'+L.WORKER,'src:studio/scene_runtime_receipts.py'];rows=[pin(i,k) for i,k in zip(ss+gg,ks+['code']*2)];A={x['id']:dict(x,draft=False) for x in rows};rec={i:(h/i,a) for i,a in A.items()};b=b'inert exact receipt fixture';ob=stage['makes'][0];receipt=REC.build(mode,False,ob,b,rec,ss,gg);files={ob['path']:dict(sha256=W.sha(b),bytes=len(b))}
                self.assertTrue(REC.matches(stage,receipt,files,receipt['selected'],receipt['guards'],A))
                bad=copy.deepcopy(A);bad[ss[0]]['draft']=True;self.assertFalse(REC.matches(stage,receipt,files,receipt['selected'],receipt['guards'],bad))
                project=h/(mode+'.json');project.write_bytes(W.canon(dict(name='private-chapter-metric',stages=[stage])))
                with patch.object(RUN,'load',side_effect=AssertionError('private source before permission')) as read:
                    for approval in (False,True):
                        r,c=RUN.run(project,h/('out-'+mode),approved_media=approval);self.assertEqual(c,3);self.assertEqual(r['release']['problems'][0]['code'],'MEDIA_AUTHORITY_BLOCKED')
                    read.assert_not_called()
def load_tests(loader,tests,pattern):return loader.loadTestsFromTestCase(Tests)
if __name__=='__main__':unittest.main(verbosity=2)
