"""Original independent source-model arithmetic and metadata controls.
No live material measurements, renderer, images, models or media."""
import sys,unittest,copy,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'world'),str(ROOT/'regress'),str(ROOT/'gates')]
from finish import native_effect_material as M,native_effect_work as N
from regress.native_effect_work import fixture
sys.path.insert(0,str(ROOT/"world"))

def f(idx=0):
    frame,m,s,t,w,source,picture,cam,size=fixture(idx)
    work=N.frame_work(frame,m,s,t,w,source,picture,cam,size)
    scope=[];ro=[]
    for j,e in enumerate(s['entities']):
        sha=f'{j+1:064x}';x=dict(id=e['id'],kind=e['kind'],mode=e['mode'],anchor=e.get('anchor'),source=e['material_source'],source_sha256=sha)
        scope.append(x);ro.append(copy.deepcopy(x))
    world=dict(format='world-directives-1',plan_sha256='a'*64,stage_sha256='b'*64,actors={},props={},air=dict(source='test source',scope=scope,entities=copy.deepcopy(s['entities']),coverage=[],gravity_mps2=s['gravity_mps2'],field=s['field']))
    expected,missing=M.WSP.slots(world,m['samples_n']-1,{})
    assert not missing
    claims=[]
    for path,v in expected.items():
        bits=path.split('/');asset_index=int(bits[3]) if bits[1:3]==['air','scope'] else 0
        source_hash=scope[asset_index]['source_sha256']
        p=dict(id='synthetic-source-'+str(asset_index),kind='data',version=1,fp='a'*64,sha256=source_hash)
        claims.append(dict(v,relation='artifact-hash' if path.endswith('/source_sha256') else 'engineering-assumption',evidence=dict(artifact=p)))
    return [world,dict(format='air-roster-1',entities=ro),s,t,work,dict(claims=claims),expected,frame['i']]

class T(unittest.TestCase):
    def test_two_unrelated_models(self):
        for idx in (0,1):
            x=f(idx);d=M.air_materials(*x)
            self.assertEqual(set(d),{e['id'] for e in x[2]['entities']})
            self.assertTrue(any(r['mode']=='tether' and r['calibration_required'] for r in d.values()))
            self.assertTrue(any(r['mode']=='free' and r['calibration_required'] for r in d.values()))
            self.assertTrue(any(r['physical_authority']=='RIGID_NOT_EFFECT' for r in d.values()))
            self.assertTrue(all(r['physical_authority']!='MEASURED' for r in d.values()))
    def test_changed_material(self):
        for fault in ('mass','anchor','source_hash','claim','track','work'):
            x=f(1)
            if fault=='mass':next(e for e in x[2]['entities'] if e['mode']=='free')['mass_kg']*=2
            elif fault=='anchor':next(e for e in x[2]['entities'] if e['mode']=='tether')['anchor']['actor']='other'
            elif fault=='source_hash':x[1]['entities'][0]['source_sha256']='f'*64
            elif fault=='claim':
                q=next(r for r in x[5]['claims'] if r['path'].endswith('/source_sha256'));q['evidence']['artifact']['sha256']='c'*64
            elif fault=='track':x[3]['tracks'][0]['provenance']['material_source']='foreign cloth'
            else:x[4]['orders'].pop()
            with self.assertRaises(ValueError,msg=fault):M.air_materials(*x)
    def test_missing_material_claim(self):
        x=f();x[5]['claims']=[q for q in x[5]['claims'] if not q['path'].endswith('/source_sha256')]
        with self.assertRaises(M.PC.Hold):M.air_materials(*x)
    def test_wrong_weather_source(self):
        from regress.precipitation import fixture as weather,raw
        for k in (0,1):
            D,p=weather(k);t=N.PREC.simulate(raw(D),p);i=t['event_schedule'][1]['i'];f0,_,_,_,_,_,picture,cam,size=fixture()
            f0.update(i=i,physical_actors={},drawing_actors={},objects={})
            obs=[dict(field=e['field'],event=e['event']) for e in D['plan']['reader']['source_effects'] if e['field'] in ('precipitation','residual_water')]
            work=N.frame_work(f0,D['motion'],{'entities':[]},{'tracks':[],'wind_events':[]},D['wind-field'],dict(compiled=dict(obligations=obs),findings=[]),picture,cam,size,precip=t)
            r=M.weather_material(D['spec'],t,work,obs,i);self.assertEqual(r['physical_authority'],'AUTHOR_MODELED_WATER_NOT_MEASURED')
            self.assertGreater(r['weighted_parcels'],0)
            bad=copy.deepcopy(work);bad['precipitation']['weighted_parcels'][0]['source_event']='invented'
            with self.assertRaises(ValueError):M.weather_material(D['spec'],t,bad,obs,i)
            bad=copy.deepcopy(D['spec']);bad['receiver_surface']='wrong'
            with self.assertRaises(ValueError):M.weather_material(bad,t,work,obs,i)
    def test_calibration_not_enrolled(self):
        c=SimpleNamespace(id='work',m=SimpleNamespace(d={'artifacts':{'work':dict(version=1,fp='a'*64,sha256='b'*64)}}))
        with patch.object(M,'derive',return_value=dict(air={'cloth':dict(calibration_required={'mass_kg':.1})},weather=None,pending=['independent material measurement absent'],uncalibrated_units=['cloth'])):
            out=M.gate(c);self.assertEqual([(r['rule'],r['verdict']) for r in out],[(M.PROVENANCE,'PASS'),(M.CALIBRATION,'NEEDS REVIEW')])
        self.assertFalse(M.CALIBRATIONS)
    def test_missing_registered(self):
        from manifest import Manifest
        from gateset import Ctx
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'work.json').write_text('{}');m=Manifest(p/'manifest.json',project='fixture')
            m.register('work',N.KIND,'work.json',draft=True,shot='s',frames=[0,0]);c=Ctx(ROOT,dict(name='fixture',stages=[]),p/'work.json',m=m,id='work')
            self.assertEqual(M.gate(c)[0]['verdict'],'FAIL')
    def test_current_source_witness_required(self):
        import run as RUN
        import gateset as G
        rec={'a':(None,dict(kind='air-spec',version=1,fp='a'*64))}
        with patch.object(G,'witness_rows',return_value=None):
            with self.assertRaises(M.PC.Hold):M.current_source_witness(None,rec,'a','material-proof')
        rows=[dict(rule='WSP-01',verdict='PASS'),dict(rule='WSP-02',verdict='NEEDS REVIEW')]
        with patch.object(G,'witness_rows',return_value=rows):
            self.assertEqual(M.current_source_witness(None,rec,'a','material-proof'),rows)
        with patch.object(G,'witness_rows',return_value=rows+[dict(rule='WSP-01',verdict='FAIL')]):
            with self.assertRaises(ValueError):M.current_source_witness(None,rec,'a','material-proof')
    def test_actual_gate_route(self):
        import run as RUN
        import policy as P,gateset as G,registry as R
        self.assertEqual(P.POLICY['gates'][N.KIND]['source-material'],M.RULES)
        self.assertEqual(G.ROUTES[N.KIND]['source-material'][0],M.gate)
        self.assertEqual(P.POLICY['gates'][N.KIND]['effect-visual'],'not-built')
        for row in M.REGISTRY:self.assertFalse(R.checker_problem(row))
if __name__=='__main__':unittest.main()
