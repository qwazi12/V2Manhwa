"""Pure metadata and tiny arrays only. No codec, file/media, or execution."""
import sys,unittest,copy
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'render'),str(R/'regress')]
from render import native_raster_materialize as M,native_raster_plan as N
from regress.native_raster_plan import fixture,pin
from finish import production_cels as PC
from unittest.mock import patch
H='1'*64;H2='2'*64
def intended(complete=False):
    a=list(fixture())
    if complete:
        q,X,P=a[0],a[2],a[3]
        q['layers'].remove('fx');P['layers']=[x for x in P['layers'] if x['id']!='fx']
        i={f['i'] for v in q['rates'].values() for f in v['frames']}
        a[8]=[dict(asset=pin('plate-'+str(k),'plate'),catalog=pin('catalog','background-plate-catalog'),plate=dict(guide_shot='s',guide_i=k,size=q['size'],role='background-only',actor_placeholders=False)) for k in sorted(i)]
    d=N.compile_recipe(*a);q=a[0]
    return M.intend(d,q,pin('req','renderrequest'),pin('plan',N.KIND)),q
def receipts(intent):
    return {i:dict(id=i,sha256=H,decoded_bgra_sha256=(
        v['recipe']['source']['decoded_bgra_sha256'] if v['recipe']['source']['kind']=='part' else H2),
        bytes=10,width=intent['size'][0],height=intent['size'][1],recipe_id=v['recipe_id']) for i,v in intent['recipe_roster'].items()}
class Tests(unittest.TestCase):
    def test_blocked_intent(self):
        d,q=intended();self.assertEqual(len(d['blocked']),19);self.assertFalse(d['complete_source_roster'])
        self.assertFalse(d['production_eligible'])
        with self.assertRaisesRegex(ValueError,'missing native'):M.ledger_from_encoded(d,q,receipts(d))
    def test_exact_complete_mock_ledger(self):
        d,q=intended(True);self.assertTrue(d['complete_source_roster'])
        r=receipts(d);v=M.ledger_from_encoded(d,q,r)
        self.assertEqual(v['request'],q['id']);self.assertEqual(v['inputs'],q['inputs'])
        for rate in ('24','48','60'):
            self.assertEqual(len(v['rates'][rate]),q['rates'][rate]['frames_n'])
            self.assertEqual([x['id'] for x in v['rates'][rate][0]['layers']],q['layers'])
        ids=[v['rates'][k][0]['layers'][1]['raster']['id'] for k in ('24','48','60')]
        self.assertEqual(len(set(ids)),1)
        self.assertFalse(d['raster_execution_verified'])
    def test_parent_roles(self):
        d,q=intended(True)
        for r in d['recipe_roster'].values():
            ks={x['kind'] for x in r['parents']}
            self.assertIn(ks,({'renderrequest','production-cel','production-cel-return-set'},{'renderrequest','plate','background-plate-catalog'}))
            self.assertNotIn(N.KIND,ks)
    def test_no_partial_receipts(self):
        d,q=intended(True);r=receipts(d);r.pop(next(iter(r)))
        with self.assertRaisesRegex(ValueError,'missing/foreign'):M.ledger_from_encoded(d,q,r)
    def test_stale_receipt(self):
        d,q=intended(True);r=receipts(d);i=next(i for i,x in d['recipe_roster'].items() if x['recipe']['source']['kind']=='part');r[i]['decoded_bgra_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'cel differs'):M.ledger_from_encoded(d,q,r)
    def test_exact_pixels(self):
        a=np.array([[[10,20,30,255],[1,2,3,0]]],np.uint8)
        rec=dict(operation='COPY_FULL_CANVAS_RGBA',source=dict(decoded_bgra_sha256=M.P.sha(a.tobytes())))
        b=M.pixels(rec,a,[2,1]);np.testing.assert_array_equal(a,b);self.assertFalse(np.shares_memory(a,b))
        a[0,0,0]+=1
        with self.assertRaisesRegex(ValueError,'cel mismatch'):M.pixels(rec,a,[2,1])
    def test_plate_alpha(self):
        a=np.array([[[10,20,30],[1,2,3]]],np.uint8);rec=dict(operation='COPY_OR_ADD_OPAQUE_ALPHA',source={})
        b=M.pixels(rec,a,[2,1]);np.testing.assert_array_equal(a,b[:,:,:3]);self.assertTrue(np.all(b[:,:,3]==255))
        b[0,0,3]=254
        with self.assertRaisesRegex(ValueError,'not opaque'):M.pixels(rec,b,[2,1])
    def test_explicit_switch_no_calls(self):
        with patch.object(M,'current',side_effect=AssertionError('must not access source')):
            for x in (True,None,0,'false'):
                with self.assertRaisesRegex(ValueError,'code-only'):M.materialize_memory(None,code_only=x)
    def test_permission_block(self):
        with patch.object(M.RQ,'permitted',return_value=['not signed']):
            with self.assertRaisesRegex(ValueError,'signed owner'):M.require_execution(False,None,None,'req')
    def test_foreign_source_role(self):
        d,q=intended(True);r=next(iter(d['recipe_roster'].values()))
        v=copy.deepcopy(r['recipe']);k='cel' if v['source']['kind']=='part' else 'plate';v['source'][k]['kind']='data'
        with self.assertRaisesRegex(ValueError,'source pair'):M.recipe_parents(d['request'],v)
if __name__=='__main__':unittest.main()
