"""Actual source-local numerical geometry and exact registered rig identity.

No source grant, sampled real physical data, private read, media, or reviewer
approval is manufactured. Structural valid control passes identity ONLY;
live current source/metric/actor gates remain independently mandatory.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import swept_source_intent as SI,swept_body_authority as SBA
from motion import scene_ordinary_geometry as G,scene_local_metric as LM,scene_runtime as RT,worker as W
from plan import schema as X,scene_metric_work as MW,scene_intrinsic_binding as IN
from studio import scene_ordinary_plan as OP
from manifest import Manifest
from regress.scene_local_metric import case
from regress.scene_pipeline_requests import source
from regress.scene_ordinary_geometry import docs

def fixture(h,k):
    source_text,src,reading=source(k,single=True);args=case(source_text,h,source_pair=(src,reading))
    m=Manifest(h/'manifest.json',project='inert-local-physical-'+str(k));stages=[]
    def put(i,kind,d,parents=(),worker=None,mode=None,output=None):
        f=h/(i+'.json');f.write_bytes(d if type(d) is bytes else W.canon(d)+b'\n');m.register(i,kind,f.name,parents=list(parents),draft=False)
        if worker:stages.append(dict(id=i+'-stage',run=['{py}',worker,mode],makes=[output],inputs=list(parents)))
        return G.PC.pin(m.d['artifacts'][i])
    wk=args[2];j=wk['scenes'][0];a=j['actor_intrinsics'][0];who=a['source_entity'];key=args[5]['bindings'][who]
    sk=W.exact_json(args[7][key],'inert numeric rig');sk['character']=a['asset_actor'];raw=W.canon(sk)+b'\n'
    args[7][key]=raw;args[5]['rig_sha256'][key]=W.sha(raw)
    rp=put('rig','skeleton',raw);a['rig']=rp;a['source_geometry_sha256']=rp['sha256']
    # Pure exact role envelope only. No claim of actual owner/art/rig
    # approval; production gate replay is intentionally not invoked.
    ibp=put('intrinsic',IN.KIND,dict(source_event=wk['source_event'],actors=[dict(source_entity=who,asset_actor=a['asset_actor'],canonical_entity=a['canonical_entity'],rig=rp)]),['rig'])
    j['local_work_sha256']=X.sha({q:v for q,v in j.items() if q!='local_work_sha256'});wk['intrinsic']=ibp;wk['work_sha256']=X.sha({q:v for q,v in wk.items() if q!='work_sha256'})
    args[3]['intent']=LM.intent(wk,j);args[9]['cal']['scene_intent']=args[3]['intent']
    wp=put('work',MW.KIND,wk,['intrinsic'])
    d=docs(args,explicit=True);z=d[3]['proof']
    review=dict(format=LM.RR,authority='LOCAL_DOCUMENTARY_REVIEW_REQUEST_ONLY',source_event=wk['source_event'],proof=z,work=wp,rigs=[rp])
    vp=put('metric-review',LM.REVIEW,review,['work','rig'])
    metric=dict(d[3],work=wp,review=vp);mp=put('metric',LM.RETURN,metric,['metric-review'])
    scope=RT.source_plan(src,reading,wk,wp,metric,mp)
    runtime=dict(d[1],scope=scope);rtp=put('runtime',RT.PLAN,runtime,['metric'])
    rawp=W.canon(scope['plan']);put('plan','plan-2',rawp,['runtime'],OP.WORKER,OP.MODE,OP.declaration('plan'))
    L=G.layout_scope(rawp,runtime,rtp,metric,mp);put('layout','metric-layout',L,['plan','metric'],G.WORKER,G.LAYOUT,G.declaration(G.LAYOUT,'layout'))
    rtstage=RT.numeric_stage(runtime,rtp,metric,mp);put('runtime-stage',RT.STAGE,rtstage,['runtime','metric'])
    S=G.stage_scope(rawp,runtime,rtp,metric,mp,L,rtstage);put('stage','stage',S,['plan','layout','runtime-stage'],G.WORKER,G.STAGE,G.declaration(G.STAGE,'stage'))
    put('foreign-identical-rig','skeleton',raw)
    c=NS(project={'name':m.project,'stages':stages},root=ROOT);rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
    args=[m,c,rec,'plan','layout','stage',['plan','layout','stage','rig'],wk['source_event']]
    return args,who,rp

class Tests(unittest.TestCase):
    def test_two_actual_source_local_registered_identity_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                h=Path(t).resolve()/str(k);h.mkdir();args,who,rp=fixture(h,k);m,c,rec,p,l,s,direct,event=args
                self.assertFalse(m.source_ok());self.assertTrue(SI.local_indicated(rec,p,l,s));z=SI.local_geometry_identity(*args)
                self.assertEqual(z['actors'][who]['rig'],rp);self.assertEqual(z['metric_review'],G.PC.pin(rec['metric-review'][1]));self.assertEqual(z['scene'],'typed-scene-001')
                self.assertFalse(m.source_ok());self.assertNotIn('authority',z)
                # Existing reusable body/path calibration validates the
                # genuine numerical local motion on the SAME source rig.
                # Only synthetic measurement class is constructed.
                from motion import solve as SOL
                from regress.swept_body_authority import docs as physical_docs
                P=SI.W.exact_json(rec[p][0].read_bytes(),'fixture plan');S=SI.W.exact_json(rec[s][0].read_bytes(),'fixture stage')
                M,problems=SOL.solve(S,{z['actors'][who]['skeleton']:str(rec['rig'][0])});self.assertIsNotNone(M,problems)
                mat,path,rigs=physical_docs(P,S,M,h)
                w0=SBA.validate(P,S,rigs,mat,path,SBA.commitment(M),capture='SYNTHETIC_NUMERIC')
                self.assertEqual(w0['actors'][who]['rig_sha256'],rp['sha256'])
                self.assertRaises(ValueError,SBA.validate,P,S,rigs,mat,path,'f'*64,capture='SYNTHETIC_NUMERIC')
                with self.assertRaises(ValueError):SBA.validate(P,S,rigs,mat,path,SBA.commitment(M),capture='INDEPENDENT_MEASURED')
                # Same-byte foreign artifact, guard-only/missing role,
                # wrong source event, wrong exact declared producer refuse.
                self.assertRaises(ValueError,SI.local_geometry_identity,*args[:6],['plan','layout','stage','foreign-identical-rig'],event)
                self.assertRaises(ValueError,SI.local_geometry_identity,*args[:6],['plan','layout','stage'],event)
                self.assertRaises(ValueError,SI.local_geometry_identity,*args[:7],'foreign-event')
                bad=NS(project=copy.deepcopy(c.project),root=ROOT);bad.project['stages'][1]['run']=['{py}','motion/worker.py','stage']
                self.assertRaises(ValueError,SI.local_geometry_identity,m,bad,*args[2:])
                # Same current local target binding includes actor identity
                # and metric review; exact source packet IDs may differ.
                b=dict(actual_plan={'id':'plan'},actual_stage={'id':'stage'},actual_layout={'id':'layout'},source_event=event,local_geometry=z,packet='body')
                w=dict(b,packet='world');self.assertTrue(SI.same_target(b,w))
                q=copy.deepcopy(w);q['local_geometry']['actors'][who]['rig']['id']='foreign-identical-rig'
                self.assertFalse(SI.same_target(b,q));self.assertFalse(SI.same_target(b,{i:v for i,v in w.items() if i!='local_geometry'}))
                # Real source scope remains absent and no private source
                # read happens merely because structural data matched.
                with patch.object(SBA,'approved_source_root') as read:
                    with self.assertRaises(ValueError):SI.bind(m,c,rec,direct,['foreign-identical-rig'],'foreign-identical-rig',expected_format=SBA.PACKET)
                    read.assert_not_called()
                print('exact local fixture',k,who,'rig',rp['id'],'metric review',z['metric_review']['id'],flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
