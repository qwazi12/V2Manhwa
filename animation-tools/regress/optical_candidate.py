"""Scalar-only optical candidate runtime boundary. No media, codec or renderer."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress.optical_successor import fixture,pin
from render import optical_candidate as C
from finish import production_cels as PC
from studio import media_authority as MA

def make():
    q,F,r=fixture()
    with patch.object(C.O.BS,'MAX_IMAGES',2):p=C.O.mapping(q,F,r)
    refs=[pin('provider',C.O.KIND),pin('request','renderrequest'),pin('base',C.O.ERC.LEDGER),pin('exe',C.O.IB.EXE_KIND)]
    p.update(request_pin=refs[1],base_ledger=refs[2],executable=refs[3])
    w=C.expected(p,*refs)
    rows=[dict(**v,path=f'{rate}/f{n}.png',image_sha256='a'*64,decoded_bgr_sha256='c'*64,decoded_rgba_sha256=v['expected_rgba_sha256'],width=p['size'][0],height=p['size'][1],bytes=100) for (rate,n),v in w.items()]
    d=dict(format=C.RULES,provider=refs[0],request=refs[1],base_ledger=refs[2],executable=refs[3],frames=rows,authority='PRIVATE_OPTICAL_CANDIDATE_ONLY',execution=None)
    return p,refs,d
class T(unittest.TestCase):
    def test_complete_receipt(self):
        p,r,d=make();self.assertEqual(C.receipt_scope(d,p,*r),d['frames'])
        x=C.commands(p,Path('/tmp').resolve()/'exe',Path('/tmp').resolve()/'job',Path('/tmp').resolve()/'output')
        self.assertEqual(sum(len(b['scope']) for c in x for b in c['batches']),len(d['frames']))
        self.assertTrue(all(c['batches'][0]['scope'][0]['local_n']==0 for c in x))
        self.assertTrue(all(a['source']['kind']==C.O.C.KIND for c in x for b in c['batches'] for a in b['scope']))
    def test_bad_receipt(self):
        p,r,d=make()
        for key,value in [('decoded_rgba_sha256','f'*64),('local_n',99),('source',pin('wrong',C.O.C.KIND)),('i',99999)]:
            x=copy.deepcopy(d);x['frames'][0][key]=value
            with self.assertRaises(PC.Invalid):C.receipt_scope(x,p,*r)
        with self.assertRaises(PC.Invalid):C.receipt_scope(dict(d,execution={}),p,*r)
        with self.assertRaises(PC.Invalid):C.receipt_scope(dict(d,frames=d['frames'][:-1]),p,*r)
    def test_no_scope(self):
        from studio import run as R,department_graph as D,studio_app as APP,policy as P,registry as REG
        w,dept,os=D.declaration(C.MODE,'cand',{'output_id':'cand'})
        s=dict(id='cand',diagnostic=True,run=['{py}',w,C.MODE],inputs=['q','l','e','p'],makes=os)
        self.assertEqual(R.coordinator_mode(s),C.MODE)
        self.assertEqual(MA.roster({'stages':[s]},['cand'],R.coordinator_mode,R.MEDIA_MODES)[0]['mode'],C.MODE)
        with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
        with self.assertRaises(ValueError):R.coordinator_mode(dict(s,diagnostic=False))
        with patch.object(C.CW,'selected_tree') as tree:
            with self.assertRaises(MA.Refused):R.coordinator_call(C.MODE,None,{'stages':[s]},s['inputs'],[],None,declared=os[0],approved_media=True)
            tree.assert_not_called()
        with self.assertRaises(PC.Invalid):C.stage(None,None,None,[],[],None,{},approved_media=False)
        self.assertEqual(P.POLICY['gates'][C.KIND]['final-sequence'],'not-built')
        for rule in C.REGISTRY:self.assertFalse(REG.checker_problem(rule))
if __name__=='__main__':unittest.main()
