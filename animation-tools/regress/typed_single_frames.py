"""Inert candidate, observer and graph declarations. No approval or execution."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from regress import typed_single_ledger as B
from regress.source_fixture_helpers import pin
from studio import typed_frame_requests as T

FR,SB,PC,DG=T.FR,T.SB,T.PC,T.FR.DG


def fixture(home):
    p,row,scene,roles,z,specs=B.fixture(home)
    profile=B.B.PROFILE
    g=B.B.F.graph(p,home)
    req=B.T.request(p,home,g,row,scene,profile,roles,z,specs)
    qi,ri=req['inputs'][:2]
    li=req['id']
    def source(i,kind):
        path=home/(i+'.json')
        path.write_text('{}',encoding='utf8')
        st=dict(id=i,department='intake',kind=kind,files=[str(path)],
                assets={str(path):{'sha256':PC.sha(path.read_bytes()),'is':'inert'}})
        p['stages'].append(st)
        return PC.source_outputs(st,home,FR.PL.POLICY,ROOT)[0]['id']
    cap=source('observer',SB.NRA.CAP)
    second=source('independent',SB.OPA.CAP)
    for i,k in (('backend',SB.RT.KIND),('force',SB.OPA.NF.KIND)):
        p['stages'].append(dict(id=i,department='layout',needs=[],
            run=['{py}','studio/project_factory.py','fixture'],makes=[dict(id=i,kind=k,path=i+'.json')]))
    stages=[req]
    def stage(i,mode,items):
        needs=[{cap:'observer',second:'independent'}.get(x,x) for x in items]
        stages.append(dict(id=i,mode=mode,needs=needs,inputs=items,params=dict(output_id=i)))
    stage('scene',SB.PP.SCENE,[qi,ri,li])
    stage('candidate',SB.PP.CANDIDATE,[qi,ri,li,'scene','backend'])
    stage('readback',SB.PP.PROOF,[qi,ri,li,'scene','candidate',cap])
    stage('complete',SB.OPA.ALL,['candidate',ri,'force',li,'readback',second])
    doc=DG.extend(p,stages,home)['project']
    g=FR._graph(doc,home)
    pins={i:pin(i,o['kind'],o.get('hash','a'*64)) for i,(_,o) in g[1].items()}
    def named(i):
        d=dict(pins[i])
        d['fingerprint']=d.pop('fp')
        return d
    inputs={k:named(z[key]) for k,key in [('movement','motion'),('camera','camera'),
                                           ('layerplan','picture'),('xsheet','xsheet')]}
    inputs['designs']=[named(i) for i in z['packs']]
    frames=FR.clocks(scene)
    rates={r:dict(fps=[int(r),1],frames_n=len(group),
             frames=[{k:f[k] for k in ('shot','n','i')} for f in group]) for r,group in frames.items()}
    q=dict(format=SB.RQ.FORMAT,version=SB.RQ.VERSION,inputs=inputs,rates=rates,size=[16,9])
    q['id']=SB.RQ.digest(q)[:24]
    refs=dict(request=pins[qi],work=pins[z['prop_render_work']],layer_scope=pins[z['prop_layer_scope']])
    raster=dict(format=SB.PR.RULES,profile=SB.PR.request_profile(doc),production_release=False,
                provider_authorized=False,inputs=refs,declarations=[],
                frames=[dict(clock=f,props=[],ordinary_holds=[],ordinary_deferred_auxiliary=[])
                        for group in frames.values() for f in group])
    common=dict(request=pins[qi],prop_requests=pins[ri],production_release=False)
    ledger=dict(format=SB.LED.FORMAT,version=SB.LED.RULES,inputs=inputs,size=q['size'],
                rates={r:[dict(clock=f) for f in group] for r,group in frames.items()},
                prop_measurements=[],**common)
    candidate=dict(format=SB.PP.RULES,kind=SB.PP.CANDIDATE,size=q['size'],ledger=pins[li],
                   scene=pins['scene'],backend=pins['backend'],rates=SB.PP.native_roster(q),
                   authority=SB.RT.AUTHORITY,**common)
    for r,group in candidate['rates'].items():
        for v in group:
            v.update(path=r+'/f'+str(v['n'])+'.png',image_sha256='a'*64,decoded_bgr_sha256='b'*64)
    empty=dict(request=pins[qi],ledger=pins[li],prop_requests=pins[ri],readback=pins['readback'],
               capability=pins[second],frame_counts={r:len(group) for r,group in frames.items()})
    complete=dict(format=SB.OPA.RULES,kind=SB.OPA.ALL,candidate=pins['candidate'],holds=[],units=[],
                  force_proof=pins['force'],force_coverage=[],empty_scope=empty,production_release=False)
    return doc,scene,z,cap,pins,[q,raster,ledger,candidate,complete]


class Tests(unittest.TestCase):
    def test_observation_roster_and_unsigned_stop(self):
        with tempfile.TemporaryDirectory() as root:
            home=Path(root).resolve()
            p,scene,z,cap,pins,docs=fixture(home)
            def offer(project,values=docs):
                g=FR._graph(project,home)
                records={i:dict(v,draft=False) for i,v in pins.items()}
                ids,stages=FR._parents(g,z,None,pins[cap],pins,records,typed_scene=scene)
                return T.declarations(project,home,g,scene,B.B.PROFILE,z,ids,stages,pins,values)
            doc,qs,outputs,frames=offer(p)
            self.assertEqual((len(qs),len(set(outputs)),len(frames)),(11,11,11))
            self.assertEqual([q['params']['clock'] for q in qs],frames)
            self.assertEqual(offer(doc),(doc,[],outputs,frames))
            same,pending,holds=T.after_complete(None,p,home,PC.digest(p),[],None,None,None,{},z)
            self.assertEqual((same,pending),(p,[]))
            self.assertIn('signed',holds[0]['reason'])
            for fault in ('base','request','force','count','observer','time','cap','extra'):
                changed=deepcopy(docs)
                q,r,l,c,a=changed
                if fault=='base':l['prop_measurements'].append({})
                if fault=='request':r['declarations'].append({})
                if fault=='force':a['force_coverage'].append({})
                if fault=='count':a['empty_scope']['frame_counts']['48']-=1
                if fault=='observer':a['empty_scope']['readback']=dict(pins['readback'],version=2)
                if fault=='time':c['rates']['24'][1]['t_ns']+=1
                if fault=='cap':a['empty_scope']['capability']=pins[cap]
                if fault=='extra':r['frames'].append(r['frames'][0])
                with self.subTest(fault=fault),self.assertRaises(ValueError):
                    offer(p,changed)


if __name__=='__main__':
    unittest.main()
