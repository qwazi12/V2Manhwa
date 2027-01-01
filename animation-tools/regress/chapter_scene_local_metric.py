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

def cases(home,series,actor,locations,props):
    args=list(Fixture().fixture(home,series,actor,'waits',locations,props,height=F.BODIES['tall']['height']))
    q,S,R,work,wp,actors,ap,prop,pp,geometry,env,ep=args
    schedule=CN.propose_schedule(PP.make(S,reading=R,delivery_rates=(24,48,60)),R,q)
    er=E.source_roster(q,S,R,work['scene_scope'],work['jobs']);cal={};binds={}
    for n,local in enumerate(schedule['scenes']):
        scene=local['scene'];z=er[scene];p=local['plan'];h=home/('local-'+str(n));h.mkdir()
        K,B,_,rigs=metric_fixture(p,h)
        for a in actors['actors']:
            if a['source_entity'] not in B['bindings']:continue
            key=B['bindings'][a['source_entity']];r=W.exact_json(rigs[key],'fixture rig');r['character']=a['asset_actor'];rigs[key]=W.canon(r);B['rig_sha256'][key]=W.sha(rigs[key]);a['rig']['sha256']=W.sha(rigs[key])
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
def load_tests(loader,tests,pattern):return loader.loadTestsFromTestCase(Tests)
if __name__=='__main__':unittest.main(verbosity=2)
