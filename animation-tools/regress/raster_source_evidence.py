import sys,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parents[1]/'studio')]
from render import raster_source_evidence as N
from finish import production_cels as PC
from studio import media_authority as MA
def pin(i,k):
    return dict(id=i,kind=k,version=1,fp='1'*64,sha256='2'*64)
def fixture():
    ids=['request','cel','returns'];A={i:pin(i,k) for i,k in zip(ids,N.ROLES[0])};A['code']=pin('code','code')
    recipe={'operation':'COPY_FULL_CANVAS_RGBA'}
    s=dict(id='native-raster-'+'3'*64,parents=[A[i] for i in ids],uses=[dict(rate='24',n=0,layer='left')],recipe=recipe,recipe_id=N.M.digest(recipe))
    a=pin(s['id'],'bloodshot-raster')|dict(draft=False,parents=[dict(id=i) for i in ids],guard_parents=[dict(id='code')])
    return SimpleNamespace(d={'artifacts':A|{a['id']:a}}),a,s,{i:(None,p) for i,p in A.items()},ids
class Tests(unittest.TestCase):
    def test_exact(self):
        m,a,s,rec,ids=fixture();self.assertEqual(N.selected(m,a),(ids,['code']));N.match_spec(a,s,rec,ids);self.assertEqual(N.exact_hash('a'*64,'a'*64),'a'*64)
    def test_foreign(self):
        m,a,s,rec,ids=fixture()
        for changed in [s|{'id':'foreign'},s|{'parents':list(reversed(s['parents']))},s|{'uses':s['uses']*2},s|{'recipe_id':'5'*64},s|{'uses':[]}]:
            with self.assertRaises(PC.Invalid):N.match_spec(a,changed,rec,ids)
        with self.assertRaises(PC.Invalid):N.exact_hash('a'*64,'b'*64)
    def test_no_scope(self):
        m,a,s,rec,ids=fixture();c=SimpleNamespace(m=m,project={},id=a['id'])
        with patch.object(N.RPV,'closure',side_effect=AssertionError('read before scope')):
            self.assertEqual(N.gate(c)[0]['verdict'],'NEEDS REVIEW')
    def test_source_roles(self):
        m,a,s,rec,ids=fixture()
        for kinds in N.ROLES:
            for i,k in zip(ids,kinds):m.d['artifacts'][i]['kind']=k
            self.assertEqual(N.selected(m,a)[0],ids)
        with self.assertRaises(PC.Hold):N.selected(m,a|{'parents':[dict(id='request')]})
        with self.assertRaises(PC.Invalid):N.selected(m,a|{'draft':True})
        with self.assertRaises(PC.Invalid):N.selected(m,a|{'guard_parents':[dict(id='cel')]})
    def test_wrong_producer(self):
        from assets import historical_character_archive as HA
        m,a,s,rec,ids=fixture();o=dict(id=a["id"],kind="bloodshot-raster",path="rasters/"+a["id"]+".png")
        stage=dict(makes=[o],run=["{py}",N.WORKER,"raster"],inputs=ids,guard_inputs=["code"]);project={"stages":[stage]}
        with patch.object(MA,"active"),patch.object(HA,"require_read_scope",return_value=o):
            self.assertEqual(N.raster_scope(m,project,a["id"]),o)
            for wrong in [stage|{"inputs":ids[::-1]},stage|{"guard_inputs":["foreign"]}]:
                with self.assertRaises(PC.Invalid):N.raster_scope(m,{"stages":[wrong]},a["id"])
    def test_route(self):
        from studio import gateset,policy
        self.assertEqual(policy.POLICY['gates']['bloodshot-raster']['raster-source-evidence'],N.RULES)
if __name__=='__main__':unittest.main()
