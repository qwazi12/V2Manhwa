"""Exact source-scoped material inputs and stage readback (numeric only).
Current legacy ST lacks the approved material parameter; the independent
stage replay must HOLD, even though a pure candidate geometry can be checked.
"""
import copy,tempfile,unittest,sys,inspect
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import chapter_environment_native_material as N
from world import chapter_environment_intrinsic as E
from regress import chapter_scene_metric_scope as F,layout_requirements as QF
from motion import layout_requirements as Q,stage as ST,worker as W
from plan import planner as PP,chapter_scene_native as CN

class Tests(unittest.TestCase):
    def test_two_source_scoped_exact_material_contracts(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            for a in [('ivy','Mira','waits',['workshop','workshop'],['cup','lamp']),('fir','Niko','waits',['orchard','orchard'],['basket','pail'])]:
                q,S,R,C,jobs,sc=F.Tests().source(h,*a);roster=E.source_roster(q,S,R,C,jobs);docs={};fixtures={}
                for z in sc['scenes']:
                    scene=z['scene'];p=z['plan'];d=h/(a[0]+'-'+scene);d.mkdir();K,B,Pr,ss=QF.fixture(p,d);r=roster[scene];G={k:K[k] for k in ('objects','surfaces','anchors')};mats={v['id']:v['material'] if v['material'] not in N.UNKNOWN else 'tile' for v in p['places'][0]['surfaces']};A=dict(surface_materials=mats,palette={m:[44,66,88] for m in set(mats.values())},panel_states=[dict(panel=v['panel'],crop_sha256=v['crop_sha256'],analysis_sha256=v['analysis_sha256'],source_claims_sha256=E.sha(dict(environment=v['environment_claims'],facts=v['source_environment_facts'],events=v['source_environment_events'],elements=v['elements'])),weather=None,lighting=None,sky=None) for v in r['environment']['panels']]);fixtures[scene]=(p,z['source'],K,B,Pr,ss)
                    for k,d in ((E.GEOMETRY,G),(E.APPEARANCE,A)):docs[scene+k]=W.canon(dict(format=k,anchor=r['anchor'],basis='rh-yup-m',units=W.UNITS,method='calibrated-reference',origin='inert numerical fixture source',measurements=d))
                rows=E.scope(q,S,R,C,jobs,docs);binding=dict(format=E.rules(E.BIND),documentary_approved=True,production_release=False,scenes=rows)
                for r in rows:
                    scene=r['anchor']['scene'];p,s,K,B,Pr,ss=fixtures[scene];check=E.check_kit(binding,scene,p,K);mats=N.material_inputs(binding,scene,p,K);self.assertEqual(set(mats),set(K['surfaces']));self.assertTrue(all(v['sha256']==r['appearance_document']['sha256'] for v in mats.values()))
                    proof=dict(format=N.FORMAT,environment=check,environment_surface_materials=mats,physical_verified=False,production_release=False);sr,pr=W.canon(s),W.canon(p);_,_,L=Q.compare_candidate(Q.request(sr,pr),sr,pr,W.canon(K),W.canon(B),W.canon(Pr),ss);legacy=ST.from_plan(p,L['layout']);self.assertFalse(ST.problems(legacy))
                    with self.assertRaises(ValueError):N.stage_material_scope(p,K,legacy,proof)
                    if 'environment_surface_materials' in inspect.signature(ST.from_plan).parameters:
                        # Actual future ST numeric adapter, not a candidate copy.
                        stage=ST.from_plan(p,L['layout'],environment_surface_materials=mats);self.assertFalse(ST.problems(stage));self.assertEqual(N.numeric_stage_scope(p,L,K,stage,proof)['stage_sha256'],E.sha(stage))
                    else:
                        with self.assertRaisesRegex(ValueError,'adapter not available'):N.numeric_stage_scope(p,L,K,legacy,proof)
                        # Inert proposed material metadata on the exact numeric
                        # geometry proves only the field-consistency checker.
                        stage=copy.deepcopy(legacy)
                        for face in stage['surfaces']:
                            if face['id'] in mats:face.update(material=mats[face['id']]['id'],material_source=mats[face['id']])
                    candidate=N.stage_material_scope(p,K,stage,proof);self.assertFalse(candidate['actual_background_layout_approved']);self.assertFalse(candidate['actual_weather_verified']);self.assertFalse(candidate['actual_visibility_verified'])
                    for fault in ('material','source','geometry','clock','extra','unknown'):
                        b=copy.deepcopy(stage);v=b['surfaces'][0]
                        if fault=='material':v['material']='other'
                        elif fault=='source':v['material_source']['sha256']='f'*64
                        elif fault=='geometry':v['local'][0][0]+=1
                        elif fault=='clock':b['samples_n']+=1
                        elif fault=='unknown':v.pop('material_source')
                        else:b['surfaces'].append(dict(v,id='unexpected-face'))
                        with self.subTest(fault=fault):self.assertRaises(ValueError,N.stage_material_scope,p,K,b,proof)
                    m=dict(format='motion-3',basis='rh-yup-m',parents=dict(stage=E.sha(stage)),samples_n=stage['samples_n'],hz=stage['hz'],samples=[dict(i=i) for i in range(stage['samples_n'])],surfaces=stage['surfaces'],objects=[dict(id=o['id'],static=True,transforms=[dict(p=o['p'],q=o['q'])]) for o in stage['objects']]);w=N.motion_material_scope(stage,m,candidate);self.assertFalse(w['physical_verified'])
                    location=p['places'][0]['id'];layout=dict(format=E.BG.LAYOUT,scene=scene,locations=[dict(id=location,palette=check['palette'])],shots=[dict(id=x['id'],location=location) for x in p['shots']],surface_materials=check['surface_materials']);view=N.background_material_scope(layout,location,m,w);self.assertFalse(view['actual_source_art_verified'])
                    bad=copy.deepcopy(layout);bad['locations'][0]['id']='other';bad['shots']=[dict(v,location='other') for v in bad['shots']];self.assertRaises(ValueError,N.background_material_scope,bad,'other',m,w)
                    bad=copy.deepcopy(layout);next(iter(bad['locations'][0]['palette'].values()))[0]+=1;self.assertRaises(ValueError,N.background_material_scope,bad,location,m,w)
                    bad=copy.deepcopy(m);bad['surfaces'][0]['material_source']['sha256']='e'*64;self.assertRaises(ValueError,N.motion_material_scope,stage,bad,candidate)
    def test_live_material_inputs_refuse_draft_or_missing_private_scope(self):
        record=dict(kind=E.BIND,draft=False);c=NS(project={'stages':[dict(run=['{py}',E.WORKER,E.BIND],makes=[E.declaration(E.BIND,'env')])]});m=NS()
        with patch.object(E.MA,'stage_scope',side_effect=E.MA.Refused('missing exact private scope')) as scoped,patch.object(E.PC,'approved',side_effect=AssertionError('source read without scope')) as read:
            with self.assertRaises(ValueError):N.live_material_inputs(m,c,{'env':(Path('/not-read'),record)},'env','work','scene',{},{} )
            scoped.assert_called_once();read.assert_not_called()
        with patch.object(E.MA,'stage_scope',side_effect=AssertionError('draft cannot enter private scope')) as scoped:
            with self.assertRaises(ValueError):N.live_material_inputs(m,c,{'env':(Path('/not-read'),dict(record,draft=True))},'env','work','scene',{},{} )
            scoped.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
