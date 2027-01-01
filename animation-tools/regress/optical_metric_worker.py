"""Pure metadata, two unrelated source rosters, no image/codec/process."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates')]
from render import optical_metric_worker as M
from studio import run as RUN,department_graph as DG,gateset as GS,policy as PL,registry as REG

def pin(id,kind):return dict(id=id,kind=kind,version=1,fp='a'*64,sha256='b'*64)
def declaration(mode,id,shot='quay',fps=24,i=4,logical='all'):
    p=dict(output_id=id)
    if mode!=M.ER.KIND:p.update(fps=fps,shot=shot,i=i,logical=logical)
    return DG.declaration(mode,id,p)[2][0]
def rec_row(id,kind,data=None):return (None,pin(id,kind)|{'data':data})
class T(unittest.TestCase):
    def case(self,scene,rate,i,surfaces,actors):
        out=declaration(M.EV.KIND,'env',scene,rate,i);q=pin('request','renderrequest');pkg=pin('package',M.ER.KIND)
        rec={'request':rec_row('request','renderrequest'),'package':rec_row('package',M.ER.KIND)}
        common=dict(rate=str(rate),shot=scene,i=i,request=q,package=pkg)
        for k in surfaces:
            raw='raw-'+k;meas='measure-'+k;rec[raw]=rec_row(raw,M.EV.RAW_KIND)
            rec[meas]=rec_row(meas,M.EV.OBS_KIND,dict(common,surface=k,raster=pin(raw,M.EV.RAW_KIND)))
        with patch.object(M,'json',side_effect=lambda r,j:r[j][1]['data']),patch.object(M,'pin',side_effect=lambda r,j:pin(j,r[j][1]['kind'])):
            env=M.env_aggregate(rec,list(rec),out,q,pkg,surfaces)
            self.assertEqual([r['surface'] for r in env['layers']],sorted(surfaces))
            rec['env']=rec_row('env',M.EV.KIND,env)
            actor_ids=['request','package','env']
            for k in actors:
                raw='actor-'+k;cover='cover-'+k;dep='depth-'+k;actor_ids.extend([raw,cover,dep])
                rec[raw]=rec_row(raw,'bloodshot-raster');v=dict(common,layer=k,raster=pin(raw,'bloodshot-raster'),cel=pin('cel-'+k,'production-cel'),scope_sha256='c'*64)
                rec[cover]=rec_row(cover,M.N.COVER,v)
                rec[dep]=rec_row(dep,M.N.DEPTH,dict(v,coverage=pin(cover,M.N.COVER)))
            noc=M.noc_aggregate(rec,actor_ids,declaration(M.N.KIND,'noc',scene,rate,i),q,pkg,actors)
            self.assertEqual([r['layer'] for r in noc['actors']],sorted(actors))
            self.assertEqual(noc['environment_observation'],pin('env',M.EV.KIND))
        return rec,q,pkg,out
    def test_two_sources(self):
        self.case('quay',24,20,['wall','floor'],['porter','sailor'])
        self.case('observatory',60,4,['dome'],[])
    def test_wrong_sources(self):
        rec,q,pkg,out=self.case('quay',24,20,['floor'],[])
        rec['measure-floor'][1]['data']['i']=21
        with patch.object(M,'json',side_effect=lambda r,j:r[j][1]['data']),patch.object(M,'pin',side_effect=lambda r,j:pin(j,r[j][1]['kind'])):
            with self.assertRaises(ValueError):M.env_aggregate(rec,['request','package','raw-floor','measure-floor'],out,q,pkg,['floor'])
        with self.assertRaises(ValueError):M.aggregates(M.N.KIND,q,pkg,out,['unknown'],{})
        o=declaration(M.N.COVER,'cover',logical='actor')
        p=[q,pkg];d=dict(format=M.INTENT+'-1',mode=M.N.COVER,output=o,inputs=p,document={},owner=None,reviewer=None)
        self.assertEqual(M.intent_shape(d,M.N.COVER,o,p),{})
        with self.assertRaises(ValueError):M.intent_shape(d,M.N.COVER,o,[q,pin('other',M.ER.KIND)])
    def test_no_scope(self):
        with patch.object(M.CW,'selected_tree',side_effect=AssertionError('source accessed')),patch.object(M.W,'atomic_stage',side_effect=AssertionError('write attempted')):
            for mode in M.MODES:
                with self.assertRaises(ValueError):M.stage(None,None,None,[],[],None,declaration(mode,'item'),mode=mode,approved_media=True)
    def test_finite_surface_controls(self):
        import numpy as np
        # Numeric ownership/geometry only, no raster arrays or art.
        for geometry,known,tie in [([True,True,False],[True,True,False],[False,False,False]),([False,True,True,True],[False,True,True,True],[False]*4)]:
            x={k:np.array(v,dtype=bool) for k,v in [('geometric',geometry),('known',known)]};g={'tie':np.array(tie,dtype=bool)};x['required']=x['geometric'].copy()
            M.require_complete_surface(x,g)
            x['known'][next(i for i,v in enumerate(geometry) if v)]=False
            with self.assertRaises(M.PC.Hold):M.require_complete_surface(x,g)
    def test_actor_bound_to_receiver(self):
        for shot,rate,i,label in [('quay',24,20,'coat'),('observatory',60,4,'glove')]:
            q=dict(size=[2,2],inputs={'layerplan':{'id':'plan'}})
            rec={k:rec_row(k,kind) for k,kind in [('q','renderrequest'),('r','bloodshot-raster'),('p',M.ER.KIND),('plan','picture-plan'),('c',M.N.COVER)]}
            base=dict(request=pin('q','renderrequest'),raster=pin('r','bloodshot-raster'),cel=pin('art','production-cel'),rate=str(rate),shot=shot,i=i,layer=label)
            target=dict(shot=shot,i=i,location=shot);common=dict(base,scope_sha256=M.B.digest(target));part=dict(id=label,drawn_i=i)
            cd=dict(format=M.N.COVER+'-1',**common,plan=pin('plan','picture-plan'),expected_part_sha256=M.B.digest(part),support_runs=[[2,True],[2,False]],source_basis='INDEPENDENT_EXPECTED_SUPPORT',reviewer=None)
            dd=dict(format=M.N.DEPTH+'-1',**common,coverage=pin('c',M.N.COVER),observed_alpha_known_runs=[[4,True]],near_runs=[[2,2.],[2,None]],far_runs=[[2,2.2],[2,None]],observer=None,metric_depth_witness=None)
            rec['c'][1]['data']=cd
            with patch.object(M,'actor_scope',return_value=(base,{'part':part})),patch.object(M,'expected_environment',return_value=(None,None,None,target)),patch.object(M.N,'checked_review'),patch.object(M,'json',side_effect=lambda r,j:r[j][1]['data']),patch.object(M,'pin',side_effect=lambda r,j:pin(j,r[j][1]['kind'])):
                o=declaration(M.N.COVER,'cover',shot,rate,i,label);self.assertEqual(M.actor_import(None,None,rec,['q','r','p','plan'],q,{},o,cd),cd)
                o=declaration(M.N.DEPTH,'depth',shot,rate,i,label);self.assertEqual(M.actor_import(None,None,rec,['q','r','p','c'],q,{},o,dd),dd)
                with self.assertRaises(ValueError):M.actor_import(None,None,rec,['q','r','p','c'],q,{},o,dict(dd,scope_sha256='0'*64))
                with self.assertRaises(ValueError):M.actor_import(None,None,rec,['q','r','p','c'],q,{},o,dict(dd,metric_depth_witness={'approved':True}))
                with self.assertRaises(ValueError):M.actor_import(None,None,rec,['q','r','p','c'],q,{},o,dict(dd,near_runs=[[4,1.]],far_runs=[[4,2.]]))
    def test_lineage_receipt(self):
        from studio import lineage
        k=M.EV.RAW_KIND;o=declaration(k,'obj',logical='floor')
        pins=[pin('q','renderrequest'),pin('p',M.ER.KIND)]
        st=dict(run=['{py}',M.WORKER,k],inputs=['q','p'],makes=[o])
        w=dict(format=M.RULES,mode=k,output=o|{'sha256':'a'*64},selected=pins,guards=[],production_eligible=False,authority='EXACT_NUMERIC_OR_INDEPENDENT_INPUT_WRITER_ONLY')
        files={o['path']:{'sha256':'a'*64}}
        self.assertTrue(lineage.environment_matches(st,w,files))
        self.assertFalse(lineage.environment_matches(st,dict(w,selected=pins[::-1]),files))
    def test_routes_and_holds(self):
        for k in M.MODES:
            o=declaration(k,'obj');s=dict(id='s',run=['{py}',M.WORKER,k],inputs=['source'],makes=[o])
            self.assertEqual(RUN.coordinator_mode(s),k);self.assertIn(k,RUN.MEDIA_MODES);self.assertIn(k,RUN.PRIVATE_GATE_READ_MODES)
            self.assertEqual(GS.ROUTES[k]['optical-metric-writer'][0],M.gate)
            self.assertEqual(PL.POLICY['gates'][k]['optical-metric-writer'],M.RULES)
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,diagnostic=True))
        for k,g in [(M.N.KIND,'production-depth'),(M.N.DEPTH,'independent-observer'),(M.EV.OBS_KIND,'independent-depth'),(M.ER.KIND,'production-visual')]:
            self.assertEqual(PL.POLICY['gates'][k][g],'optical-independent-metric-1')
        from render import optical_metric_proof as MP
        self.assertFalse(MP.CAPABILITIES);self.assertFalse(MP.REFERENCE_CAPABILITIES);self.assertEqual(PL.POLICY['gates']['optical-calibrated-pose-view']['calibrated-source-acquisition'],'optical-calibrated-acquisition-1')
        for r in M.REGISTRY:self.assertFalse(REG.checker_problem(r))
if __name__=='__main__':unittest.main()
