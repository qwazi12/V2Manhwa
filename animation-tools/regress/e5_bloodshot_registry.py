"""No rendered or encoded media: actual gate calls with fake byte readback
and explicitly mocked decoder/owner authority. Scope, native roster and
stale source faults exercise real gate code; mock cannot approve production."""
import sys,tempfile,unittest,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'render'),str(R/'regress')]
from e5_render_on_record import Fixture
import proof_on_record as P,bloodshot_layers as BL,bloodshot_scene as BS,worker as BW
import policy as PL

class FakeManifest:
    def __init__(self,root):
        self.root=Path(root).resolve();self.d={'artifacts':{}};self.v=None
    def file(self,i):return self.root/self.d['artifacts'][i]['path']
    def problems(self,*args):return []
    def verdict(self,*args):return self.v
    def put(self,i,kind,raw,parents=()):
        A=self.d['artifacts'];ps=[dict(id=j,**{k:A[j][k] for k in ('sha256','fp','version')}) for j in parents]
        a=dict(id=i,kind=kind,path=i,sha256=P.sha(raw),parents=ps,version=1,draft=False,frames=None,shot=None)
        a['fp']=P.record_fingerprint(a);A[i]=a;self.file(i).write_bytes(raw)
        return dict(id=i,sha256=a['sha256'],version=1,kind=kind,fingerprint=a['fp'])
def standin(i,w,h):
    # Only PNG header and arbitrary hash; impossible to actually decode.
    return b'\x89PNG\r\n\x1a\n'+(13).to_bytes(4,'big')+b'IHDR'+w.to_bytes(4,'big')+h.to_bytes(4,'big')+b'\x08\x06\x00\x00\x00'+bytes.fromhex(P.sha(i.encode()))

class Cases(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.m=FakeManifest(self.tmp.name);m=self.m;w=self.w=Fixture()
        self.data={}
        for i,b in w.raw.items():self.data[standin(i,*w.q['size'])]=w.arr[b]
        inputs={r:m.put(r,k,P.canonical(w.F.get(r,{}))) for r,k in [('movement','motion'),('xsheet','xsheet'),('layerplan','picture-plan'),('camera','camera')]}
        inputs['designs']=[m.put('des','design',b'{}')];w.q['inputs']=w.L['inputs']=inputs
        m.put('req','renderrequest',P.canonical(w.q),['movement','xsheet','layerplan','camera','des'])
        for i in w.raw:m.put(i,'bloodshot-raster',standin(i,*w.q['size']),['req'])
        for r,rows in w.L['rates'].items():
            for f in rows:
                for l in f['layers']:l['raster']['sha256']=m.d['artifacts'][l['raster']['id']]['sha256']
        self.parents=['req',*w.raw];self.reledger()
        self.policy=dict(gates={'bloodshot-raster':{'bloodshot-raster':BL.RASTER_RULES},'bloodshotlayers':{'bloodshot-pixels':BL.RULES,'bloodshot-art':'v'}},human={'bloodshot-art':'owner'})
        self.patcher=patch.object(BL.RQ,'verify',return_value=[]);self.patcher.start();self.addCleanup(self.patcher.stop)
        # Mock only the actual byte decoder; every file read/hash, native
        # comparison and gate code still executes. No cv2 encode or image saved.
        self.patcher=patch.object(BL.cv2,'imdecode',side_effect=lambda buf,mode:self.data[bytes(buf)]);self.patcher.start();self.addCleanup(self.patcher.stop)
    def reledger(self):self.m.put('ledger','bloodshotlayers',P.canonical(self.w.L),self.parents)
    def test_raster_live(self):
        self.assertEqual(BL.raster_findings(self.m,self.policy,'far-0')[0]['verdict'],'PASS')
        self.assertIn('no artwork provenance',BL.raster_findings(self.m,self.policy,'far-0')[0]['observed'])
    def test_raster_changed(self):
        self.m.file('far-0').write_bytes(b'bad');self.assertEqual(BL.raster_findings(self.m,self.policy,'far-0')[0]['verdict'],'FAIL')
    def test_layer_live(self):
        F=BL.findings(self.m,self.policy,'ledger');self.assertEqual(F[0]['verdict'],'PASS',F);self.assertEqual({r['verdict'] for r in F[1:]},{'NEEDS REVIEW'})
        # Declared out layer with None depth is legitimate and transparent;
        # active depth ordering must not crash or require fake positive rank.
        self.assertEqual(len(F),4,F)
    def test_layer_missing_source(self):
        self.parents.remove('near-0');self.reledger();self.assertEqual(BL.findings(self.m,self.policy,'ledger')[0]['verdict'],'FAIL')
    def test_layer_actual_raster_stale(self):
        self.m.file('bg-0').write_bytes(b'altered');self.assertEqual(BL.findings(self.m,self.policy,'ledger')[0]['verdict'],'FAIL')
    def test_layer_wrong_source_tick(self):
        self.w.row('24',0,'near')['drawn_i']=10;self.reledger();self.assertEqual(BL.findings(self.m,self.policy,'ledger')[0]['verdict'],'FAIL')
    def test_layer_missing_active_depth(self):
        p=self.w.F['layerplan'];p['expected']['24'][0]['parts'][0]['order']=None
        # Mock authority only, but rewrite current registered geometry file.
        self.m.put('layerplan','picture-plan',P.canonical(p))
        f=BL.findings(self.m,self.policy,'ledger')[0];self.assertEqual(f['verdict'],'FAIL');self.assertIn('active part has no exact integer depth order',f['observed'])
    def test_scene_duplicate_active_depth(self):
        p=self.w.F['layerplan'];p['expected']['24'][0]['parts'][0]['order']=1
        with self.assertRaisesRegex(BL.RQ.Refused,'duplicate active part depth'):
            BS.plan(self.w.q,self.w.F,self.w.L,lambda ref:self.m.file(ref['id']).read_bytes())
    def test_layer_visible_out(self):
        self.w.row('24',0,'out')['raster']=copy.deepcopy(self.w.row('24',0,'near')['raster']);self.reledger();self.assertEqual(BL.findings(self.m,self.policy,'ledger')[0]['verdict'],'FAIL')
    def test_layer_fake_review_refused(self):
        self.m.v={'verdict':'PASS','evidence':[]}
        with patch.object(BL.RQ,'permitted',return_value=[]),patch.object(BL.RQ,'_approved',return_value=[]):
            with self.assertRaisesRegex(BL.RQ.Refused,'live raster evidence'): BS.export(self.m,self.policy,'req','ledger',self.m.root/'none',Path('/usr/bin/false'),'0'*64)
            self.assertFalse((self.m.root/'none').exists())
    def worker(self,mutation=None):
        w,m=self.w,self.m
        if mutation=='timestamp':
            b=w.d['batches'][0];b['cli_receipt']['pictures'][0]['t_ns']=1;b['cli_sha256']=P.sha(P.canonical(b['cli_receipt']))
        if mutation=='wrong-native':w.d['rates']['24'][0]['i']=1
        if mutation=='changed-pixel':w.arr[w.output['24',0]][0,0,0]^=12
        m.put('candidate','bloodshot-render-candidate',P.canonical(w.d),['req','ledger'])
        for (r,n),raw in w.output.items():
            p=m.root/r/f'f{n}.png';p.parent.mkdir(exist_ok=True);p.write_bytes(raw)
        if mutation=='missing':(m.root/'24/f0.png').unlink()
        c=SimpleNamespace(m=m,id='candidate',file=m.file('candidate'))
        with patch.object(BW,'fresh',return_value=(m,w.q,w.pin)),patch.object(BW.RQ,'files',return_value=w.F),patch.object(BW,'read_png',side_effect=lambda p,*args:(p.read_bytes(),w.arr[p.read_bytes()])):
            return BW.gate(c)
    def test_worker_gate_live(self):self.assertEqual([r['verdict'] for r in self.worker()],['PASS','NEEDS REVIEW'])
    def test_worker_gate_bad_timestamp(self):self.assertEqual(self.worker('timestamp')[0]['verdict'],'FAIL')
    def test_worker_gate_wrong_native(self):self.assertEqual(self.worker('wrong-native')[0]['verdict'],'FAIL')
    def test_worker_gate_missing_frame(self):self.assertEqual(self.worker('missing')[0]['verdict'],'FAIL')
    def test_worker_gate_actual_pixel_mismatch(self):self.assertEqual(self.worker('changed-pixel')[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
