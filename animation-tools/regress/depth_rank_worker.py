"""Original numeric/mocked boundary/refusal tests, no encoding, media or renderer."""
import os,sys,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import depth_rank_worker as W,depth_rank_consumer as D
from regress.depth_rank_consumer import sample
from regress.native_raster_worker import controls
from regress.native_raster_plan import pin
from studio import media_authority as MA
from finish import production_cels as PC,background_observation as V
from manifest import Manifest
def fixture():
    q,o,k,e,rows,records,actual,owners=sample();p=[actual[r['raster']['id']] for r in rows]
    obs={'rate':k['rate'],'i':k['i'],'shot':k['shot']};scope=e['lineage']['scope']
    spec=D.rank_spec(q,o,k['rate'],k['n'],k['i'],k['shot'],e['passes'][0])
    declared=dict(id=spec['id'],kind=D.RASTER,path='rank-rasters/'+spec['id']+'.png',shot=k['shot'],frames=[k['i'],k['i']],draws=dict(rate=k['rate'],n=k['n'],i=k['i'],rank=0))
    return q,o,obs,scope,e,p,owners,declared

class Test(unittest.TestCase):
    def test_rank_recipe(self):
        f=fixture();s,a=W.raster_recipe(*f);self.assertEqual(s['id'],f[-1]['id']);self.assertEqual(V.digest(a),s['rgba_sha256'])
        self.assertTrue(f[4]['holds']) # numeric private draft only
    def test_foreign_declaration(self):
        f=list(fixture());f[-1]['path']='../wrong.png'
        with self.assertRaisesRegex(PC.Invalid,'declaration'):W.raster_recipe(*f)
    def test_rank_scope_changed(self):
        f=list(fixture());f[-1]['draws']['n']+=1
        with self.assertRaisesRegex(PC.Invalid,'different native frame'):W.raster_recipe(*f)
    def test_ownership_changed(self):
        f=list(fixture());f[6][0][0,0]=2
        with self.assertRaisesRegex(PC.Invalid,'ownership digest changed'):W.raster_recipe(*f)
    def test_no_declared_draft_override(self):
        f=list(fixture());f[-1]['draft']=False
        with self.assertRaisesRegex(PC.Invalid,'declaration'):W.raster_recipe(*f)
    def test_unauthorized_before_encoding_and_staging(self):
        with patch.object(W.cv2,'imencode',side_effect=AssertionError('never encode')),patch.object(W,'select',side_effect=AssertionError('never access sources')),patch.object(W.W,'atomic_stage',side_effect=AssertionError('never write')):
            with self.assertRaises(PC.Invalid):W.stage_raster(None,None,None,[],[],None,{},approved_media=False)
            with self.assertRaises(MA.Refused):W.stage_raster(None,None,None,[],[],None,{},approved_media=True)
            with self.assertRaises(MA.Refused):W.encode_rank(None,None,None)
    def test_ledger_document_full(self):
        q,F,_,_=controls(True);want=D.expected_frames(q,F);rows={}
        for key,f in want.items():
            rate,n=key;rows[key]=dict(**f,observation=pin('obs-'+rate+'-'+str(n),W.N.KIND),passes=[dict(rank=0,raster=pin('rank-'+rate+'-'+str(n),D.RASTER))])
        d=W.ledger_document(pin('req','renderrequest'),q,F,rows)
        self.assertEqual(set(d['rates']),{'24','48','60'})
        for rate,R in d['rates'].items():self.assertEqual(len(R),q['rates'][rate]['frames_n'])
        rows.pop(next(iter(rows)))
        with self.assertRaisesRegex(PC.Invalid,'missing/foreign'):W.ledger_document(pin('req','renderrequest'),q,F,rows)
    def test_ledger_metadata_refusal(self):
        with patch.object(W.W,'atomic_stage',side_effect=AssertionError('never write')):
            with self.assertRaises(PC.Invalid):W.stage_ledger(None,None,None,[],[],None,{},code_only=True)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();m=Manifest(root/'manifest.json',project='original');(root/'q.json').write_text('{}');m.register('q','renderrequest','q.json')
            p=root/'.staging'/f'run-{os.getpid()}'/'rank-ledger-1';p.mkdir(parents=True)
            with patch.object(W.W,'atomic_stage',side_effect=AssertionError('never write')):
                with self.assertRaises(PC.Invalid):W.stage_ledger(m,ROOT,{'name':'original'},['q'],[],p,dict(id='ledger',kind=D.KIND,path=W.LEDGER_PATH),code_only=False)
            self.assertEqual(list(p.iterdir()),[])
    def test_ledger_path(self):
        with self.assertRaises(PC.Invalid):W.declaration(W.LEDGER_MODE,dict(id='ledger',kind=D.KIND,path='other.json'))
if __name__=='__main__':unittest.main()
