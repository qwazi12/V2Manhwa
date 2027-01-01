"""Two canonical chapter source-local native numeric controls. Existing
chapter fixture is explicitly inert header-only source metadata, no media or
real chapter/owner/reviewer approval. Real stage replays selected gates.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import chapter_global_state_admission as A,source_proof as SP,actor_state as ACT,continuity_directives as CD,plan_world as PW,visibility_worker as VIS
from motion import chapter_scene_runtime as RT,chapter_scene_local_metric as LM,solve as SOL,camera as CAM,worker as W
from plan import continuity_obligations as CO
from regress.chapter_scene_local_metric import cases
from regress.scene_intrinsic_binding import pin

def doc(i,k,d,*,plan=False):
    return dict(pin(i,k),sha256=W.sha(W.canon(d)+(b'' if plan else b'\n')))
def fixture(h,label,actor,places,props):
    args=list(cases(h,label,actor,places,props,explicit=True));req,src,rd,work=args[0][:4];wp=doc('metric-work',A.CILM.KIND,work);local=[];payload=[]
    for i,x in enumerate(args):
        p=LM.numeric(*x);metric=dict(format=LM.AR,work=wp,source_event=work['source_event'],proof=p,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',physical_state_verified=False,physical_support_verified=False,production_release=False)
        mp=doc('metric-'+str(i),LM.RETURN,metric);r=RT.source_plan(req,src,rd,work,wp,metric,mp);runtime=dict(format=RT.rules(RT.PLAN),review=pin('inert-review-'+str(i),RT.REVIEW),scope=r,reviews={},authority='CURRENT_SIGNED_CHAPTER_LOCAL_RUNTIME_PLAN_ONLY',production_release=False,physical_state_verified=False)
        rp=doc('runtime-'+str(i),RT.PLAN,runtime);P=r['plan'];pp=doc('ordinary-plan-'+str(i),'plan-2',P,plan=True)
        st=RT.numeric_stage(runtime,rp,metric,mp,x[5]);S=A.CO.stage_scope(W.canon(P),runtime,rp,metric,mp,x[5],p['layout'],st);sp=doc('stage-'+str(i),'stage',S)
        paths={};rb={};dir=h/('numeric-'+str(i));dir.mkdir()
        for k,b in x[8].items():
            f=dir/(k+'.json');f.write_bytes(b);paths[k]=f;rb[W.sha(b)]=b
        M,why=SOL.solve(S,paths)
        if M is None:raise AssertionError('actual numeric chapter motion refused '+str(why))
        cpbytes={q['id']:x[8][q['skeleton']] for q in S['people']};C=CAM.solve_camera(S,M,width=160,height=120,sensor_width_mm=36.,rig_bytes=cpbytes)
        mop=doc('motion-'+str(i),'motion',M);cp=doc('camera-'+str(i),'camera',C);L=CO.derive(P);n=M['samples_n'];raw=[PW.canon(q) for q in (P,S,M,L)]
        author=dict(format=CD.FORMAT,plan_sha256=W.sha(raw[0]),stage_sha256=W.sha(raw[1]),ledger_sha256=W.sha(raw[3]),actors={v['id']:[dict(i=[0,n-1],condition='healthy',breathing=True,source='inert source-local numerical world fixture',fallback_attention={'kind':'point','point_m':[0,1.45,4]},idle_intent='waits in place',still_reason='source wait')] for v in S['people']},props={v['id']:dict(source='inert independently specified fixture prop handling only',max_speed_mps=1.,attachments=[]) for v in S['things']},air=None)
        who=next(iter(M['skeletons']));author['air']=dict(source='inert rigid numerical fixture',scope=[dict(id='rigid-numeric',kind='rigid',mode='rigid',anchor=None,source='inert independent material fixture',source_sha256='1'*64,fixture=True)],gravity_mps2=[0,-9.81,0],field=dict(source='inert calm numerical samples',samples=[dict(i=k,velocity_mps=[0,0,0]) for k in range(n)]),entities=[dict(id='rigid-numeric',kind='rigid',mode='rigid',position_m=[10,0,0],material_source='inert independent material fixture')],coverage=[dict(id=v['id'],effects=['rigid-numeric'] if v['id']==who else [],source='inert complete material inventory',fixture=True,none_reason='rigid numerical fixture only') for v in S['people']+S['things']+S['objects']])
        raw.append(PW.canon(author));world=CD.compile(*raw,dict(zip(('plan','stage','motion','ledger','author'),map(W.sha,raw))),diagnostic=True)['world'];V=VIS.derive(M,C,rb);T=ACT.compile_state(M,world['actor_state_plan'],V);air=world['tracks']['air'];tp=doc('actor-track-'+str(i),'actor-state-tracks',T);ap=doc('air-track-'+str(i),'air-tracks',air)
        z=A.J.numeric(r['projection_source'],r['projected_reader'],P,S,M,C,L,world['actor_state_plan'],T,V,world['air_roster'],world['air_spec'],air,rb)
        # Inert descriptor scope only, actual private J/prop approval never
        # simulated: pure numerical chapter provenance is not production.
        F=dict(format=A.PP.FORMAT,roles=dict(plan=pp,stage=sp,motion=mop,camera=cp,actor_tracks=tp,air_tracks=ap));fp=doc('prop-proof-'+str(i),A.PP.KIND,F)
        proj=SP.chapter_projection_scope(r,rp,src,work['normalized'],work['reading'],P,work['source_event']);proj.pop('story')
        met=next(v for v in work['scenes'] if v['scene']==r['scene'])
        j=dict(format=A.J.RULES,authority='CURRENT_SOURCE_NATIVE_NUMERICAL_JOIN_ONLY',source_projection=proj,current_source_event=work['source_event'],roles={'source':work['normalized'],'reading':work['reading'],'plan':pp,'stage':sp,'motion':mop,'camera':cp,'actor-tracks':tp,'air-tracks':ap,'prop-proof':fp},rigs=[q['rig'] for q in met['actor_intrinsics']],native=z,physical_verified=False,visual_verified=False,production_release=False)
        jp=doc('state-join-'+str(i),A.J.KIND,j)
        payload.append(dict(join=j,join_pin=jp,runtime=runtime,runtime_pin=rp,plan=P,plan_pin=pp,stage=S,stage_pin=sp,motion=M,motion_pin=mop,camera=C,camera_pin=cp,tracks=T,tracks_pin=tp,air=air,air_pin=ap,prop_proof=F,prop_pin=fp,physical_witnesses=None))
        local.append(dict(scene=r['scene'],runtime=runtime,runtime_pin=rp,metric=metric,metric_pin=mp,plan=P,plan_pin=pp))
    cg=A.CG.scope(req,src,rd,work,wp,local);cgp=doc('chapter-source-scope',A.CG.KIND,cg)
    return [cg,cgp,work,wp,payload]

class Tests(unittest.TestCase):
    def test_two_chapter_state_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for n,(label,actor,places,props) in enumerate((('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail']))):
                h=Path(t).resolve()/label;h.mkdir();args=fixture(h,label,actor,places,props);d=A.scope(*args);self.assertEqual(d['origin'],'canonical-chapter-panels');self.assertFalse(d['source_panel_coverage_verified']);self.assertEqual(len(d['scenes']),len(places));self.assertFalse(d['actual_global_transport_verified']);self.assertFalse(d['actual_diegetic_elapsed_verified']);self.assertEqual(d['status'],'HOLD_EXACT_CHAPTER_PHYSICAL_OR_CROSS_CUT_PROOF')
                self.assertEqual(len(d['editorial_cuts']),len(places)-1);self.assertTrue(all(q['physical_elapsed'] is None and q['physical_transport'] is None for q in d['editorial_cuts']));self.assertEqual(bool(d['source_identity_transitions']),n==1)
                self.assertTrue(all(r['local_native_i'][0]==0 and r['opening']['canonical_identities'] and r['local_review_debts'] and any(q['role']=='prop' for q in r['identities'].values()) for r in d['scenes']))
                self.assertTrue(all(q['physical_elapsed'] is None and q['physical_transfer'] is None for q in d['source_identity_transitions']))
                for f in ('missing-scene','duplicate','foreign-origin','foreign-panel','source-event','local-clock','wrong-source','rig','prop-proof','forged-physical'):
                    z=copy.deepcopy(args);p=z[-1][0];j=p['join']
                    if f=='missing-scene':z[-1].pop()
                    elif f=='duplicate':z[-1].append(copy.deepcopy(p))
                    elif f=='foreign-origin':j['source_projection']['origin']='typed-original'
                    elif f=='foreign-panel':j['source_projection']['source_panels'].clear()
                    elif f=='source-event':j['source_projection']['source_event']='other'
                    elif f=='local-clock':j['source_projection']['global_native_range']=[20,30]
                    elif f=='wrong-source':j['source_projection']['chapter_source']['id']='foreign'
                    elif f=='rig':j['rigs'][0]['id']='different-rig'
                    elif f=='prop-proof':j['roles']['prop-proof']=dict(j['roles']['prop-proof'],id='foreign')
                    else:j['physical_verified']=True
                    p['join_pin']=doc(p['join_pin']['id'],A.J.KIND,j)
                    with self.subTest(fault=f):self.assertRaises(ValueError,A.scope,*z)
                print('actual chapter local state',label,'scenes',len(d['scenes']),'recurring canonical',len(d['source_identity_transitions']),'held',len(d['holds']),flush=True)
    def test_no_scope(self):
        c=NS(m=NS(d={'artifacts':{'x':dict(kind=A.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
        with patch.object(A.MA,'active',side_effect=A.MA.Refused('no exact private chapter scope')),patch.object(A.TREE,'selected_tree') as tree,patch.object(A.PC,'exact') as exact:
            self.assertEqual(A.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,A.stage_metadata,None,None,{},[],[],None,A.declaration('x'),approved_media=True);tree.assert_not_called();exact.assert_not_called()
        self.assertTrue(A.roles([A.CG.KIND,A.J.KIND]));self.assertTrue(A.roles([A.CG.KIND,A.J.KIND,A.J.KIND]));self.assertFalse(A.roles(['typed-scene-local-metric-work-orders',A.J.KIND]))
    def test_exact_private_role_and_receipt_routes(self):
        from studio import run as RUN,department_graph as DG,media_authority as MA,studio_app as APP,scene_runtime_receipts as RR,policy as POL
        import gateset as GS
        for n in (1,2):
            plans=['plan-'+str(i) for i in range(n)];rt=['runtime-'+str(i) for i in range(n)];js=['join-'+str(i) for i in range(n)];prior=[]
            for p,r,j in zip(plans,rt,js):
                prior.append(dict(id=p,run=['{py}',A.CO.WORKER,A.CO.PLAN],inputs=[r],makes=[A.CO.declaration(A.CO.PLAN,p)]))
                # Inert declaration controls; exact semantic role counts,
                # not fake registered native/source approval.
                ins=[p]+[j+'-role-'+k for k in A.J.ROLES if k!='plan']+[j+'-rig']
                prior.append(dict(id=j,run=['{py}',A.J.WORKER,A.J.KIND],inputs=ins,makes=[A.J.declaration(j,scoped=True)]))
            prior.append(dict(id='global-source',run=['{py}',A.CG.WORKER,A.CG.MODE],inputs=['metric-work']+rt+plans,makes=[A.CG.declaration('global-source')]))
            ids=['global-source']+js;o=A.declaration('state-'+str(n));st=dict(id='global-state',run=['{py}',A.WORKER,A.MODE],needs=ids,inputs=ids,makes=[o])
            self.assertTrue(RUN.chapter_global_state_inputs(st,prior,ids))
            self.assertEqual(RUN.coordinator_mode(st),A.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(A.MODE,RUN.PRIVATE_GATE_READ_MODES);self.assertEqual(DG.declaration(A.MODE,st['id'],{'output_id':o['id']})[2],[o]);self.assertEqual(GS.ROUTES[A.KIND]['chapter-global-state-admission'][0],A.gate);self.assertEqual(POL.POLICY['gates'][A.KIND]['chapter-global-state-admission'],A.RULES)
            for fault in ('foreign','draft','guard','typed','omit'):
                bad=copy.deepcopy(prior);x=next(v for v in bad if v['id']==js[0]);cs=copy.deepcopy(st);ini=ids[:]
                if fault=='foreign':x['inputs'][0]='foreign'
                elif fault=='draft':x['diagnostic']=True
                elif fault=='guard':x['guard_inputs']=['foreign']
                elif fault=='typed':p=next(v for v in bad if v['id']==plans[0]);p['run']=['{py}','studio/scene_ordinary_plan.py','approved-scene-ordinary-plan']
                else:cs['needs'].pop();ini.pop()
                with self.subTest(fault=fault):self.assertRaises(ValueError,RUN.chapter_global_state_inputs,cs,bad,ini)
            graph=dict(name='chapter-private-scope',stages=[st]);self.assertIn(st,MA.ordinary_scene_stages(graph));self.assertEqual(MA.roster(graph,[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],A.MODE)
            with self.assertRaises(APP.Held):APP.verify_data_graph(graph)
            with tempfile.TemporaryDirectory() as t:
                p=Path(t)/'project.json';p.write_bytes(W.canon(graph))
                with patch.object(RUN,'load',side_effect=AssertionError('private chapter source before authority')),patch.object(RUN,'_run',side_effect=AssertionError('private chapter state before authority')):
                    for args in ({},{'approved_media':True},{'approved_media':True,'media_authorization':{}}):
                        report,status=RUN.run(p,quiet=True,**args);self.assertEqual(status,3);self.assertTrue(report['release']['blocked'])
            ks=[A.CG.KIND]+[A.J.KIND]*n;rec={i:{**pin(i,k),'draft':False} for i,k in zip(ids,ks)};guards=['src:'+A.WORKER,'src:studio/scene_runtime_receipts.py'];rec.update({i:{**pin(i,'code'),'draft':False} for i in guards});actual={i:(None,v) for i,v in rec.items()};b=b'INERT METADATA ONLY';w=RR.build(A.MODE,False,o,b,actual,ids,guards);files={o['path']:dict(sha256=W.sha(b),bytes=len(b))}
            self.assertTrue(RR.matches(st,w,files,w['selected'],w['guards'],rec));bad=copy.deepcopy(w);bad['selected'][0]['sha256']='f'*64;self.assertFalse(RR.matches(st,bad,files,w['selected'],w['guards'],rec))
if __name__=='__main__':unittest.main(verbosity=2)
