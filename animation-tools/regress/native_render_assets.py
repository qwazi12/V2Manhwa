"""Exact root-scoped native asset references with dummy non-media bytes only."""
import copy,tempfile,unittest,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
import policy,run,gateset
import rendered as RD
from render import native_render_assets as NA,native_layer_provenance as N
from manifest import Manifest,sha

class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve();self.m=Manifest(self.root/'manifest.json',project='scope')
        self.candidate=self.put('candidate','bloodshot-render-candidate',b'candidate receipt dummy')
        self.ledger=self.put('ledger','bloodshotlayers',b'ledger dummy')
        cp=self.root/'candidate-frame.bytes';cp.write_bytes(b'opaque readback dummy')
        self.scope=dict(rate='48',n=1,i=5,shot='s',candidate=N.pin(self.m.d['artifacts']['candidate']),ledger_id='ledger',
                        logical={'h.hand':dict(kind='part',actor='h',side='L',part='hand',raster=dict(id='raster',version=1,fingerprint='f'*64,sha256='a'*64))},
                        layers=[dict(id='raster',version=1,fingerprint='f'*64,sha256='a'*64)],
                        candidate_image=dict(path=cp.name,sha256=sha(cp),width=32,height=18))
        self.acq=self.put('acq','native-render-visible-acquisition',b'dummy independent acquisition metadata',['candidate'])
        self.mask=self.put('mask',NA.VISIBLE,b'dummy non-media mask sentinel',['candidate','acq'],draws=NA.expected_draws(self.scope,NA.VISIBLE,'h.hand'),shot='s',frames=[5,6])
        self.f=dict(shot='s',frame=1,i=5,fps=[48,1],image=dict(self.scope['candidate_image']),bound_to=dict(layers=self.scope['layers']),observed=dict(source='observer',parts=[dict(id='h.hand',visible=dict(path=self.mask.name,sha256=sha(self.mask)))]))
        self.bundle=dict(format='rendered-2',path_scope=NA.SCOPE,rates={'48':dict(frames=[self.f])})
    def put(self,i,k,b,parents=(),**kw):
        p=self.root/(i+'.bytes');p.write_bytes(b);self.m.register(i,k,p.name,parents=parents,**kw);return p
    def records(self):return {i:(self.m.file(i),a) for i,a in self.m.d['artifacts'].items()}
    def actual(self,b=None,s=None,selected=None,records=None):
        return NA.registered_assets(self.root,b or self.bundle,{('48',1):s or self.scope},records or self.records(),selected or ['candidate','ledger','mask'],verify_bytes=lambda i:self.assertEqual(sha(self.m.file(i)),self.m.d['artifacts'][i]['sha256']))
    def test_exact_root_paths_and_blind_observer_no_layer_label(self):
        A=self.actual();self.assertEqual(A['used'],{'mask'});self.assertEqual(A['visible'][('48',1)],{'h.hand':self.f['observed']['parts'][0]['visible']})
        self.assertEqual(len(A['paths']),2)
        # The observer's raw record contains no renderer artifact ID; the
        # separately selected native mapping carries it. No receipt mutation.
        self.assertNotIn('layer',self.f['observed']['parts'][0])
        j=RD.Judge.__new__(RD.Judge);j.native_layers={('48',1):self.scope};j.native_assets=A
        self.assertEqual(j.path(self.f['observed']['parts'][0]['visible'],'mask'),self.mask)
        self.assertRaises(RD.Bad,j.path,dict(path='../elsewhere',sha256='0'*64),'foreign')
    def test_wrong_path_hash_role_scope_guard_and_alias_rejected(self):
        for value in ('../mask.bytes',str(self.mask),'./mask.bytes'):
            b=copy.deepcopy(self.bundle);b['rates']['48']['frames'][0]['observed']['parts'][0]['visible']['path']=value
            with self.assertRaises(ValueError):self.actual(b)
        changed=copy.deepcopy(self.bundle);changed['rates']['48']['frames'][0]['image']['path']='other.bytes'
        with self.assertRaises(ValueError):self.actual(changed)
        with self.assertRaises(ValueError):self.actual(selected=['candidate','ledger'])
        r=copy.deepcopy(self.records());r['mask'][1]['draws']['item']='f'*64
        with self.assertRaises(ValueError):self.actual(records=r)
        r=copy.deepcopy(self.records());r['mask'][1]['kind']=NA.AMODAL
        with self.assertRaises(ValueError):self.actual(records=r)
        b=copy.deepcopy(self.bundle);b['path_scope']='adjacent'
        with self.assertRaises(ValueError):self.actual(b)
    def test_no_production_media_authority_or_generic_raw(self):
        for k in NA.KINDS:
            self.assertIn(k,policy.POLICY['internal']);self.assertNotIn(k,policy.POLICY['raw']);self.assertNotIn(k,policy.POLICY['given'])
            self.assertTrue(all(not str(v).startswith('not-') for v in policy.POLICY['gates'][k].values())) # route built; actual witness absent
            self.assertTrue(run.media_stage({'makes':[dict(kind=k,path='fake.json')]}))
    def test_actual_manifest_unbuilt_mask_gate_holds(self):
        import json
        f=self.root/'observed.json';f.write_text(json.dumps(self.bundle));self.m.register('observed','rendered',f.name,parents=['candidate','ledger','mask'])
        c=gateset.Ctx(self.root,{},f,m=self.m,id='observed')
        # No actual authority or source witness; pure path match must not
        # promote this dummy metadata to independent observer pixels.
        with self.assertRaises(N.Hold):NA.live(c,self.bundle,{('48',1):self.scope})

if __name__=='__main__':unittest.main(verbosity=2)
