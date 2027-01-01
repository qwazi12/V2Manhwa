"""Pure fixed metadata receipt proof; no media."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from world import precipitation_coordinator as C
import lineage as L
class Cases(unittest.TestCase):
    def test_current_receipt_scope(self):
        mode=C.AUTH;ids=['raw','source','reading','plan'];o=C.declaration(mode,'weather')
        st=dict(run=['{py}',C.WORKER,mode],makes=[o],inputs=ids,diagnostic=True)
        p=lambda i,k:dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64)
        sel=[p(i,k) for i,k in zip(ids,['data','story-source','story-reading','plan-2'])];g=[p('code','code')]
        files={o['path']:dict(sha256='c'*64)}
        w=dict(format='precipitation-coordinator-1',mode=mode,output=dict(o,sha256='c'*64),selected=sel,guards=g,must_register_draft=True,production_eligible=False,authority='NATIVE_WEATHER_METADATA_ONLY')
        self.assertTrue(L.precipitation_matches(st,w,files,list(reversed(sel)),g))
        for field,value in [('must_register_draft',False),('selected',list(reversed(sel))),('guards',[]),('production_eligible',True),('output',dict(o,sha256='d'*64))]:
            bad=copy.deepcopy(w);bad[field]=value;self.assertFalse(L.precipitation_matches(st,bad,files,sel,g),field)
        self.assertFalse(L.precipitation_matches(dict(st,diagnostic=False),w,files,sel,g))
        self.assertFalse(L.precipitation_matches(st,w,files,sel[1:],g+[sel[0]]))
if __name__=='__main__':unittest.main(verbosity=2)
