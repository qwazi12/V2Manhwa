"""Canonical chapter local world source inputs, numerical fixtures only."""
import copy,tempfile,unittest,sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import source_proof as SP,chapter_environment_native_material as EM,native_layout_authoring as NLA
from motion import chapter_scene_runtime as CRT,worker as W,solve
from studio import chapter_scene_ordinary as CRO,run as RUN
from series import chapter_scene_asset_source as CA
from regress.chapter_scene_runtime import case
from regress.chapter_scene_local_metric import cases
from plan import continuity_obligations as CO
from world import source_state_effects as SSE

class Tests(unittest.TestCase):
    def test_two_chapter_numeric_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('oak','Nia',['gallery'],['cup']),('ash','Ivo',['station','hall'],['clock','pail'])]:
                h=Path(t).resolve()/label;h.mkdir()
                for raw in cases(h,label,who,places,props,explicit=True):
                    a,b=case(raw);q,src,reader,work,wp,metric,mp=a;runtime,rp,metric,mp,kit=b;r=runtime['scope'];p=r['plan']
                    projection=SP.chapter_projection_scope(r,rp,src,r['normalized'],r['reading'],p,r['source_event'])
                    self.assertEqual(projection['source_panels'],r['source_panels']);self.assertEqual(projection['origin'],'canonical-chapter-panels')
                    self.assertEqual(projection['chapter_source'],r['source']);self.assertEqual(projection['story'],p['source'])
                    self.assertTrue(SSE.compile_obligations(projection['story'],p,r['projected_reader'])['source_reading_bound'])
                    self.assertRaises(ValueError,SSE.compile_obligations,src,p,reader) if src!=projection['story'] else None
                    doc=CRT.numeric_stage(*b);st=CRO.stage_scope(W.canon(p),runtime,rp,metric,mp,kit,metric['proof']['layout'],doc)
                    self.assertEqual(SP.numeric_context_values(dict(story=projection['story'],plan=p,stage=st))[1].terminal_i,r['local_native_range'][1]-r['local_native_range'][0])
                    self.assertEqual(projection['environment_material_scope_sha256'],SP.digest(doc['environment_scope']))
                    self.assertFalse(doc['environment_scope']['physical_verified'])
                    for f in ('source','panel','event','origin','reader'):
                        x=copy.deepcopy(r)
                        if f=='source':x['source_units']=['foreign']
                        elif f=='panel':x['source_panels']=['foreign']
                        elif f=='event':x['source_event']='foreign'
                        elif f=='origin':x['origin']='original-typed-story'
                        else:x['projected_reader']['recorded_as']='live'
                        self.assertRaises(ValueError,SP.chapter_projection_scope,x,rp,src,r['normalized'],r['reading'],p,r['source_event'])
    def test_static_chapter_layout_roles(self):
        stages=[dict(id='authority',run=['{py}',CA.WORKER,CA.SOURCE],inputs=['raw','story','reading','chapter','research'],makes=[CA.declaration(CA.SOURCE,'authority')]),dict(id='plan',run=['{py}',CRO.WORKER,CRO.PLAN],inputs=['runtime'],makes=[CRO.declaration(CRO.PLAN,'plan')]),dict(id='stage',run=['{py}',CRO.WORKER,CRO.STAGE],inputs=['plan','layout','runtime-stage'],makes=[CRO.declaration(CRO.STAGE,'stage')])]
        for k,i in [('story-source','story'),('motion','motion'),('camera','camera'),('picture-plan','picture'),('world-directives','directives')]:stages.append(dict(id=i,makes=[dict(id=i,kind=k,path=i+'.json')]))
        ids=[o['id'] for st in stages for o in st['makes']];st=dict(id='nla',run=['{py}',NLA.WORKER,NLA.REQUEST],needs=[x['id'] for x in stages],inputs=ids,makes=[NLA.declaration(NLA.REQUEST,'nla')]);self.assertTrue(RUN.native_layout_source_inputs(st,stages,ids,ROOT))
        for key in ('source','stage','plan','draft'):
            z=copy.deepcopy(stages)
            if key=='source':z[0]['makes'][0]['kind']='typed-scene-asset-source-authority'
            elif key=='stage':z[2]['inputs'][0]='foreign'
            elif key=='plan':z[1]['run']=['{py}','foreign.py','foreign']
            else:z[1]['diagnostic']=True
            self.assertRaises(ValueError,RUN.native_layout_source_inputs,st,z,ids,ROOT)
        project={'stages':stages};m=NS(d={'artifacts':{'plan':{'parents':[]}}},_upstream=lambda i:set())
        with patch.object(SP.MA,'stage_scope',side_effect=SP.MA.Refused('no private scope')):
            self.assertRaises(SP.MA.Refused,SP.require_local_scope,m,project,['plan'])
if __name__=='__main__':unittest.main(verbosity=2)
