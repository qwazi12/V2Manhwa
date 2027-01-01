"""Data-only environment rank controls: no raster bytes or media execution."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import environment_rank_consumer as C
from regress.environment_rank_layers import fixture
from regress.native_raster_plan import pin
from finish import production_cels as PC
from studio import media_authority as MA

def build(other=False):
    *_,g,e,layers,base,props=fixture(other)
    d,p,o=C.E.rank_recipe(g,e,layers,base,['postface'],props)
    qr=pin('request','renderrequest');er=pin('environment',C.E.KIND)
    k=dict(rate='24',n=0,i=0,shot='shot')
    doc=dict(request=qr,rate='24',i=0,shot='shot',production_eligible=False,authority='DISTINCT_ENVIRONMENT_RANK_CANDIDATE_ONLY',environment=d,holds=['source uncertainty','actor shadows/effects unresolved'],unresolved_native_layers=['shadow','effects'])
    return qr,er,k,doc,p,o
class Test(unittest.TestCase):
    def test_two_layouts(self):
        for other in (False,True):
            q,e,k,d,p,o=build(other)
            r=C.frame_recipe(q,e,k,d,p,o)
            self.assertEqual(r['rgba_sha256'],d['environment']['depth_rank_candidate']['rgba_sha256'])
            self.assertGreater(r['hidden_clean_underpaint_unknown_pixels'],0)
            self.assertEqual(r['unresolved_native_layers'],['shadow','effects'])
            for s in r['specs']:
                self.assertTrue(s['id'].startswith('environment-rank-'))
                self.assertEqual(s['kind'],C.RASTER)
    def test_foreign_native_source(self):
        q,e,k,d,p,o=build()
        for x,y in [('i',1),('shot','foreign'),('rate','48')]:
            with self.assertRaises(PC.Invalid):C.frame_recipe(q,e,dict(k,**{x:y}),d,p,o)
        with self.assertRaises(PC.Invalid):C.frame_recipe(pin('foreign','renderrequest'),e,k,d,p,o)
        s=C.frame_recipe(q,e,k,d,p,o)['specs'][0]
        with self.assertRaises(PC.Invalid):C.validate_raster(dict(s,draft=True,kind=C.D.RASTER),s)
    def test_hidden_evidence(self):
        q,e,k,d,p,o=build();d['environment']['hidden_clean_underpaint_unknown_sha256']='x'
        with self.assertRaises(PC.Invalid):C.frame_recipe(q,e,k,d,p,o)
        q,e,k,d,p,o=build();d['holds']=[]
        with self.assertRaises(PC.Invalid):C.frame_recipe(q,e,k,d,p,o)
    def test_raster_pixel_fault(self):
        q,e,k,d,p,o=build();p[0][0,0,0]^=1
        with self.assertRaises(PC.Invalid):C.frame_recipe(q,e,k,d,p,o)
    def test_ledger_scope(self):
        q,e,k,d,p,o=build();r=C.frame_recipe(q,e,k,d,p,o)
        r['passes']=[dict(rank=s['rank'],raster=pin(s['id'],C.RASTER)) for s in r.pop('specs')]
        want={('24',0):k}
        z=C.ledger_document(q,want,{('24',0):r})
        self.assertFalse(z['production_eligible'])
        for w,rows in [(dict(want,**{})|{('48',0):dict(k,rate='48')},{('24',0):r}),(want,{('24',0):dict(r,i=1)}),(want,{('24',0):dict(r,passes=[])})]:
            with self.assertRaises(PC.Invalid):C.ledger_document(q,w,rows)
    def test_no_media_without_scope(self):
        with patch.object(C.CW,'selected_tree') as select,patch.object(C.W,'atomic_stage') as write:
            with self.assertRaises(MA.Refused):C.select(None,None,{},[],[],C.RASTER_MODE,{})
            with self.assertRaises(MA.Refused):C.select(None,None,{},[],[],C.LEDGER_MODE,{})
            with self.assertRaises(PC.Invalid):C.stage_ledger(None,None,{},[],[],None,{})
            with self.assertRaises(PC.Invalid):C.stage_raster(None,None,{},[],[],None,{})
            select.assert_not_called();write.assert_not_called()
    def test_exact_declaration(self):
        q,e,k,d,p,o=build();s=C.frame_recipe(q,e,k,d,p,o)['specs'][0]
        decl=dict(id=s['id'],kind=C.RASTER,path=C.PATH+s['id']+'.png',shot=s['shot'],frames=[s['i'],s['i']],draws={k:s[k] for k in ('rate','n','i','rank')})
        self.assertEqual(C.declaration(C.RASTER_MODE,decl),decl)
        for change in (dict(path='other.png'),dict(kind=C.D.RASTER),dict(frames=[0,1]),dict(draft=False)):
            with self.assertRaises(PC.Invalid):C.declaration(C.RASTER_MODE,dict(decl,**change))
    def route(self,mode):
        from studio import run as RUN
        if mode==C.RASTER_MODE:
            q,e,k,d,p,o=build();s=C.frame_recipe(q,e,k,d,p,o)['specs'][0]
            out=dict(id=s['id'],kind=C.RASTER,path=C.PATH+s['id']+'.png',shot=s['shot'],frames=[s['i'],s['i']],draws={k:s[k] for k in ('rate','n','i','rank')})
            ins=['request','environment']
        else:
            out=dict(id='ledger',kind=C.LEDGER,path=C.LEDGER_PATH);ins=['request','environment','rank']
        return dict(id=mode,diagnostic=True,inputs=ins,run=['{py}',RUN.ENV_RANK_CONSUMER,mode],makes=[out])
    def test_routes_owner_only(self):
        from studio import run as RUN,studio_app as APP
        for mode in (C.RASTER_MODE,C.LEDGER_MODE):
            st=self.route(mode);p={'stages':[st]}
            self.assertEqual(RUN.coordinator_mode(st),mode);self.assertTrue(RUN.media_stage(st))
            self.assertEqual(MA.roster(p,[mode],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],mode)
            with self.assertRaises(ValueError):APP.verify_data_graph(p)
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=False))
            with patch.object(C,'stage_raster') as r,patch.object(C,'stage_ledger') as l:
                with self.assertRaises(MA.Refused):RUN.coordinator_call(mode,None,p,st['inputs'],[],None,declared=st['makes'][0],approved_media=True)
                with self.assertRaises(ValueError):RUN.coordinator_call(mode,None,p,st['inputs'],[],None,declared=st['makes'][0])
                r.assert_not_called();l.assert_not_called()
    def test_lineage_distinct(self):
        from studio import lineage as L
        for mode in (C.RASTER_MODE,C.LEDGER_MODE):
            st=self.route(mode);o=st['makes'][0];f={o['path']:{'sha256':'1'*64,'bytes':10}}
            roles=['renderrequest',C.E.KIND]+([C.RASTER] if mode==C.LEDGER_MODE else [])
            selected=[pin(i,k) for i,k in zip(st['inputs'],roles)]
            w=dict(format=C.RULES,mode=mode,must_register_draft=True,production_eligible=False,authority='PRIVATE_ENVIRONMENT_RANK_BYTES_ONLY' if mode==C.RASTER_MODE else 'PRIVATE_ENVIRONMENT_RANK_LEDGER_ONLY',selected=selected,guards=[],output={k:o[k] for k in ('id','kind','path')}|{'sha256':'1'*64})
            if mode==C.RASTER_MODE:
                w.update(spec=dict(id=o['id'],shot=o['shot'],request=selected[0],environment_plan=selected[1],**o['draws']),holds=['unknown'])
            self.assertTrue(L.depth_rank_matches(st,w,f,selected,[]))
            self.assertFalse(L.depth_rank_matches(st,dict(w,production_eligible=True),f,selected,[]))
            self.assertFalse(L.depth_rank_matches(st,dict(w,selected=selected[::-1]),f,selected,[]))
    def test_policy_distinct(self):
        from studio import policy as P,gateset as G,registry as REG
        self.assertEqual(G.ROUTES[C.RASTER]['environment-rank-raster'][0],C.raster_gate)
        self.assertEqual(G.ROUTES[C.LEDGER]['environment-rank-ledger'][0],C.gate)
        for kind in (C.RASTER,C.LEDGER):
            self.assertNotIn(kind,P.POLICY['given']);self.assertEqual(P.POLICY['gates'][kind]['production-depth'],'not-built')
        for row in C.REGISTRY:self.assertFalse(REG.checker_problem(row))
    def test_department_roster(self):
        from studio import department_graph as D
        import tempfile
        st=self.route(C.RASTER_MODE);o=st['makes'][0]
        with tempfile.TemporaryDirectory() as tmp:
            p=dict(name='original numerical world',fps=24,stages=[dict(id=i,department='planning',diagnostic=True,run=['{py}','motion/worker.py'],makes=[dict(id=i,kind=k,path=i+'.json')]) for i,k in [('request','renderrequest'),('environment',C.E.KIND)]])
            r=dict(id='rank',mode=C.RASTER_MODE,needs=['request','environment'],inputs=['request','environment'],params={'output_id':o['id'],'shot':o['shot'],'draws':o['draws']})
            a=D.extend(p,[r],Path(tmp))['project']
            l=dict(id='ledger',mode=C.LEDGER_MODE,needs=['request','environment','rank'],inputs=['request','environment',o['id']],params={'output_id':'ledger'})
            b=D.extend(a,[l],Path(tmp))['project'];self.assertTrue(b['stages'][-1]['diagnostic'])
            with self.assertRaises(ValueError):D.extend(a,[dict(l,inputs=['request',o['id'],'environment'])],Path(tmp))
if __name__=='__main__':unittest.main()
