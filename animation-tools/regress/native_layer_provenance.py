"""Pure native raster identity controls; in-memory fake bytes only. No media."""
import copy,sys,unittest,tempfile
from pathlib import Path
from types import SimpleNamespace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
import policy,gateset
import bodies as B,rendered as RD
from render import native_layer_provenance as N
from e5_render_on_record import Fixture
from manifest import Manifest

class Controls(unittest.TestCase):
    def setUp(self):
        self.w=Fixture();w=self.w;self.A={};self.jobs={}
        def add(i,k,parents=(),**extra):
            self.A[i]=dict(id=i,kind=k,version=1,fp=N.P.sha((i+'fp').encode()),sha256=N.P.sha(i.encode()),parents=[dict(id=x) for x in parents],draft=False,**extra)
        add('req','renderrequest');add('cat','background-plate-catalog');add('ret','production-cel-return-set');rasters=set()
        for rate,rows in w.L['rates'].items():
            for row,e in zip(rows,w.F['layerplan']['expected'][rate]):
                by={x['layer']:x for x in e['parts']}
                for l in row['layers']:
                    rid=l['raster']['id'];part=l['id'];i=row['i'];rasters.add(rid)
                    if rid not in self.A:
                        if part=='bg':
                            source='plate-'+rid;add(source,'plate');add(rid,'bloodshot-raster',['req',source,'cat'])
                        elif part=='fx':add(rid,'bloodshot-raster',['req'])
                        else:
                            cid='cel-'+rid;job='job-'+rid;expected=by[part];add(cid,'production-cel',draws=dict(actor='h',side='L',part=part,item=job))
                            add(rid,'bloodshot-raster',['req',cid,'ret'])
                            self.jobs[cid]=dict(id=job,actor='h',side='L',part=part,layer=part,shot=row['shot'],i=i,drawn_i=expected['drawn_i'],drawing=row['show']['h'],state=expected['state'],expected=expected,canvas=w.q['size'],uses=[])
                    if part not in ('bg','fx'):self.jobs['cel-'+rid]['uses'].append(dict(rate=rate,frame=row['n'],i=i,shot=row['shot']))
        add('ledger','bloodshotlayers',['req',*sorted(rasters)])
    def derive(self):
        w=self.w;return N.scopes(w.q,w.F['movement'],w.F['xsheet'],w.F['layerplan'],w.L,self.A,'ledger','req',lambda cid,ret:self.jobs[cid])
    def test_exact_native_held_exposure_and_rate(self):
        D=self.derive();self.assertEqual(len(D),11)
        for (r,n),x in D.items():
            near=x['logical']['near'];self.assertEqual(near['source']['id'],'cel-near-'+str(x['i']));self.assertEqual(x['drawn']['h'],x['i']//10*10);self.assertTrue(x['logical']['fx']['unproven_role'])
        self.assertEqual(D['24',1]['i'],10);self.assertEqual(D['48',1]['i'],5);self.assertEqual(D['60',1]['i'],4)
    def test_foreign_native_use_wrong_side_and_stale_raster(self):
        x=self.w.row('48',1,'near');x['drawn_i']=10
        with self.assertRaises(ValueError):self.derive()
        x['drawn_i']=0;self.A['cel-near-5']['draws']['side']='R'
        with self.assertRaises(ValueError):self.derive()
        self.A['cel-near-5']['draws']['side']='L';x['raster']['sha256']='0'*64
        with self.assertRaises(ValueError):self.derive()
    def test_observed_raster_and_roster_exact_not_logical_alias(self):
        x=self.derive()['48',1];f=dict(shot='s',frame=1,i=5,fps=[48,1],bound_to=dict(layers=x['layers']),observed=dict(parts=[dict(id='near',layer='near-5',visible='mask')]))
        self.assertEqual(N.binding(x,f),x)
        x['candidate_image']=dict(sha256='a'*64,width=32,height=18);f['image']=dict(x['candidate_image'],path='mock')
        self.assertEqual(N.binding(x,f),x)
        changed=copy.deepcopy(f);changed['image']['sha256']='b'*64
        with self.assertRaises(ValueError):N.binding(x,changed)
        changed=copy.deepcopy(f);changed['fps']=[24,1]
        with self.assertRaises(ValueError):N.binding(x,changed)
        bad=copy.deepcopy(f);bad['observed']['parts'][0]['layer']='near'
        with self.assertRaises(ValueError):N.binding(x,bad)
        bad=copy.deepcopy(f);bad['bound_to']['layers'][0]['version']+=1
        with self.assertRaises(ValueError):N.binding(x,bad)
        self.assertEqual([z['verdict'] for z in B.native_layer_lines(SimpleNamespace(id='f'),{'rates':{'48':{'frames':[f]}}},{('48',1):x})],['PASS']*3)
    def test_native_actual_gate_missing_ledger_never_falls_back(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder).resolve();m=Manifest(p/'manifest.json',project='native-no-ledger')
            def put(i,k,d,parents=()):
                import json
                f=p/(i+'.json');f.write_text(json.dumps(d));m.register(i,k,f.name,parents=parents);return f
            put('plan','picture-plan',dict(format='picture-plan-2',expected={}))
            put('motion','motion',dict(format='motion-3'))
            put('camera','camera',dict(format='camera-1'))
            f=put('rendered','rendered',dict(format='rendered-2',rates={}),['plan','motion','camera'])
            F=B.pictures(gateset.Ctx(p,{},f,m=m,id='rendered'))
            self.assertTrue(any(x['rule']=='BND-06' and x['verdict']=='NEEDS REVIEW' and x['evidence']['kind']=='declared' for x in F),F)
            direct=RD.check({'format':'rendered-2'},{'format':'picture-plan-2','expected':{}},{'format':'motion-3'},{'format':'camera-1'},p)
            self.assertTrue(any(x['rule']=='RND-13' and x['verdict']=='NEEDS REVIEW' for x in direct),direct)

if __name__=='__main__':unittest.main(verbosity=2)
