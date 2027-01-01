"""Actual numerical stage optional documentary material map; no source approval."""
import copy,tempfile,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress import chapter_scene_metric_scope as F,layout_requirements as QF
from motion import worker as W,layout_requirements as Q,stage as ST
class Tests(unittest.TestCase):
    def test_actual_named_surface_map_only_no_raw_layout_fallback(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            for args in [('oak','Mira','waits',['hall'],['cup']),('ash','Niko','waits',['garden','garden'],['clock','bench'])]:
                q,S,R,C,jobs,sc=F.Tests().source(h,*args)
                for n,z in enumerate(sc['scenes']):
                    p=z['plan'];d=h/(args[0]+str(n));d.mkdir();K,B,Pr,ss=QF.fixture(p,d);sr,pr=W.canon(z['source']),W.canon(p);_,_,L=Q.compare_candidate(Q.request(sr,pr),sr,pr,W.canon(K),W.canon(B),W.canon(Pr),ss);layout=L['layout']
                    legacy=ST.from_plan(p,layout);self.assertFalse(ST.problems(legacy));self.assertTrue(all('material_source' not in s for s in legacy['surfaces']))
                    ids={s['id'] for pl in p['places'] for s in pl['surfaces']};mats={s['id']:dict(id=s['material'] if s.get('material') not in (None,'','unknown','not stated','unresolved') else 'tile',source='inert independent documentary material reference',sha256='a'*64) for pl in p['places'] for s in pl['surfaces']}
                    stage=ST.from_plan(p,layout,environment_surface_materials=mats);self.assertFalse(ST.problems(stage));self.assertEqual({s['id']:s['material_source'] for s in stage['surfaces'] if s['id'] in ids},mats)
                    fake=copy.deepcopy(layout)
                    for i in ids:fake['surfaces'][i].update(material='invented',material_source=dict(id='invented',source='raw layout',sha256='b'*64))
                    self.assertEqual(ST.from_plan(p,fake),legacy)
                    for fault in ('missing','foreign','bad-hash','bad-source'):
                        v=copy.deepcopy(mats);i=next(iter(ids))
                        if fault=='missing':v.pop(i)
                        elif fault=='foreign':v['fictional-surface']=dict(v[i])
                        elif fault=='bad-hash':v[i]['sha256']='wrong'
                        else:v[i]['source']=''
                        self.assertRaises(ValueError,ST.from_plan,p,layout,environment_surface_materials=v)
                    # Literal source negative synthetic control, no source
                    # approval: a separately supplied known material cannot
                    # be silently overwritten by a calibration label.
                    p2=copy.deepcopy(p);p2['places'][0]['surfaces'][0]['material']='stone';i=p2['places'][0]['surfaces'][0]['id']
                    v=copy.deepcopy(mats);v[i]['id']='wood';self.assertRaisesRegex(ValueError,'literal source',ST.from_plan,p2,layout,environment_surface_materials=v)
                    bad=copy.deepcopy(stage);bad['surfaces'][0]['material']='unrelated';self.assertTrue(any('surface' in x and 'differs from source' in x for x in ST.problems(bad)))
if __name__=='__main__':unittest.main(verbosity=2)
