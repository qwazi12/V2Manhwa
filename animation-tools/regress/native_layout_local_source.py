"""Original local scene source provenance; actual numeric stages only.
Private signed-gate standing is explicitly mocked for isolated integration
control, never a real owner/reviewer or production media authorization.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from contextlib import nullcontext
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import source_proof as SP,native_layout_authoring as NLA,environment_art_jobs as EJ
from motion import scene_runtime as RT,scene_runtime_motion as N,scene_runtime_camera as CAM,scene_ordinary_geometry as OG,worker as W
from studio import scene_ordinary_plan as OP,source_normalization as SN
from series import scene_asset_source as SA
from regress.scene_ordinary_geometry import docs
from regress.scene_local_metric import case
from regress.scene_pipeline_requests import source
from regress.scene_intrinsic_binding import pin

class Tests(unittest.TestCase):
    def test_two_actual_local_numeric_source_contexts(self):
        with tempfile.TemporaryDirectory() as t:
            for n in (0,1):
                h=Path(t).resolve()/str(n);h.mkdir();text,src,reading=source(n);args=case(text,h,scene_index=n,source_pair=(src,reading));raw,rp0,rpin,metric,mp,L,st=docs(args,explicit=True)
                # Exact actual source-local ordinary stage, no live authority.
                rec={};modes=[]
                def put(i,k,d,parents=()):
                    b=W.canon(d)+(b'' if k=='plan-2' else b'\n');f=h/(i+'.json');f.write_bytes(b);a=dict(pin(i,k,W.sha(b)),draft=False,parents=[{'id':j} for j in parents]);rec[i]=(f,a);return SP.pin(a)
                raw_source=h/'original.txt';raw_source.write_text(text);rec['raw']=(raw_source,dict(pin('raw','data',W.sha(raw_source.read_bytes())),draft=False,parents=[]))
                si=put('story','story-source',src,['raw']);ri=put('reading','story-reading',reading,['raw','story']);r=rp0['scope'];r['source']=si;r['reading']=ri
                au=put('authority',SA.SOURCE,dict(format=SA.SOURCE_RULE,source=SP.pin(rec['raw'][1]),normalized=si,reading=ri,source_event=r['source_event']),['raw','story','reading'])
                runtime=put('runtime',RT.PLAN,rp0,['authority','story','reading']);P=OP.scope(rp0,runtime,src,reading,r['source_event']);pi=put('plan','plan-2',P,['runtime']);st=RT.numeric_stage(rp0,runtime,metric,mp);S=st['stage'];sp=put('stage','stage',S,['plan'])
                # Use actual numerical local solver and camera; these inputs
                # remain fixture candidates, not actual independently signed.
                native=N.scope(rp0,runtime,st,sp,metric,mp,args[7],W.MODEL.read_bytes());self.assertEqual(native['status'],'NUMERIC_CANDIDATE',native.get('refusals'));M=native['motion'];mi=put('motion','motion',M,['stage']);rigs={x['id']:args[7][x['skeleton']] for x in S['people']};cd=CAM.scope(rp0,runtime,st,sp,native,mi,rigs,[160,120]);camera=cd['camera'];ci=put('camera','camera',camera,['motion','stage']);pic=dict(format='picture-plan-2',size=[160,120],fps=[24,48,60],shots=[dict(id=x['id'],i=x['i']) for x in camera['shots']]);pp=put('picture','picture-plan',pic,['motion','camera']);put('directives','world-directives',dict(format='world-directives-1',fixture='numeric control only'),['plan','stage','motion'])
                stages=[dict(id='ordinary-plan',run=['{py}',OP.WORKER,OP.MODE],makes=[OP.declaration('plan')],inputs=['runtime']),dict(id='ordinary-stage',run=['{py}',OG.WORKER,OG.STAGE],makes=[OG.declaration(OG.STAGE,'stage')],inputs=['plan','layout','runtime-stage']),dict(id='original-authority',run=['{py}',SA.WORKER,SA.SOURCE],makes=[SA.declaration(SA.SOURCE,'authority')],inputs=['raw','story','reading'])]
                project={'stages':stages};A={i:a for i,(_,a) in rec.items()}
                def up(i):
                    out=set()
                    for p in A[i]['parents']:out.add(p['id']);out.update(up(p['id']))
                    return out
                m=NS(d=dict(artifacts=A,source=dict(event=r['source_event'],scope={},origin='original-typed-story')),source_ok=lambda:True,source_scope=lambda:{'identity':'inert-control'},_upstream=up);c=NS(root=ROOT,project=project,m=m);selected=['story','plan','stage','motion','camera','picture','directives','authority']
                # Explicit isolated permissions mock. OP numeric replay is
                # independently executed above; signature claims are NOT made.
                with patch.object(SP.MA,'stage_scope',side_effect=lambda *a,**k:nullcontext()),patch.object(SP.MA,'active'),patch.object(OP,'gate',return_value=[{'verdict':'PASS'}]),patch.object(SA,'gate',return_value=[{'verdict':'PASS'}]),patch.object(NLA.PC,'approved'):
                    req=NLA.request(m,c,rec,selected,[]);ctx,C,values,clock,units,first,shots,_,_,_,by=NLA.numeric_context(m,c,rec,selected,[])
                    self.assertEqual(req['context']['story'],si);self.assertEqual(req['source_projection']['runtime'],runtime);self.assertEqual(req['source_projection']['global_native_range'],r['local_native_range']);self.assertEqual(set(units),set(r['source_units']));self.assertEqual(values['story'],P['source']);self.assertEqual(clock.terminal_i,r['local_native_range'][1]-r['local_native_range'][0]);self.assertFalse(req['production_release']);self.assertFalse(by)
                    self.assertNotEqual(values['story'],src);self.assertEqual({u['id'] for u in req['obligations']['units']},set(first))
                    # Actual existing source/native continuity computation from
                    # the exact current source projection, never a new reader.
                    from world import continuity_record as CR,source_state_effects as SSE
                    from plan import continuity_obligations as CO
                    ss,rr,sc=SP.continuity_projection(c,m,rec,'plan','story','reading')
                    self.assertEqual(ss,P['source']);self.assertEqual(sc['source'],si);self.assertEqual(sc['reading'],ri)
                    from world import precipitation as PREC
                    source_docs=dict(source=src,reading=reading,plan=P,motion=M);source_pins=dict(source=si,reading=ri)
                    weather_src,weather_reader=PREC.projected_source(source_docs,source_pins,sc)
                    self.assertEqual(weather_src,ss);self.assertEqual(weather_reader,rr)
                    # The true quiet local source has no rain, so the current
                    # source schedule remains explicitly refused (not implied rain).
                    self.assertRaises(ValueError,PREC.source_schedule,P,{},M['hz'])
                    for k in ('source','reading','scene','global_native_range','source_units'):
                        z=copy.deepcopy(sc);z[k]=None
                        self.assertRaises(ValueError,PREC.projected_source,source_docs,source_pins,z)

                    self.assertTrue(SSE.compile_obligations(ss,P,rr)['source_reading_bound'])
                    self.assertRaises(ValueError,SSE.compile_obligations,src,P,reading)
                    self.assertRaises(ValueError,SP.continuity_projection,c,m,rec,'plan','story','authority')
                    q=CR.approved_requirements(m,c,rec,['plan'],[]);self.assertEqual(q['obligations'],CO.derive(P));self.assertFalse(q['production_release'])
                    put('requirements',CR.SOURCE_REQUIREMENTS,q,['plan']);A['requirements']=rec['requirements'][1]
                    self.assertEqual(CR.approved_ledger(m,c,rec,['plan','requirements'],[]),CO.canon(CO.derive(P)))
                    # Actual approved wind consumer, original global source
                    # evidence held exact while native local field is authored
                    # explicitly. Only actual upstream signed-gate standing is
                    # mocked; no inference of source weather or measured force.
                    from world import approved_wind as AW,approved_world_compile as AWC,motion3_air as AIR,wind_worker as WW,wind_adapter as WA
                    spec=dict(format=AIR.INPUT,field=dict(source='explicit independent fixture wind model',samples=[dict(i=i,velocity_mps=[float(n+1),0.,0.]) for i in range(M['samples_n'])]))
                    author=dict(format=WW.AUTHOR,source='independent hypothetical steady fixture field',commit='a'*40,motion_sha256=WA.digest(M),field_sha256=WA.digest(spec['field']),events=[dict(id='steady',kind='wind',i=[0,M['samples_n']-1],source='explicit author-only fixture',reason='unchanged field')],gusts=[],ramps=[])
                    ap=put('wind-author','data',author);put('air-spec','air-spec',spec,['motion','stage','plan','directives'])
                    ep=put('wind-proof',SP.KIND,{'format':SP.NATIVE_FORMAT},['wind-author','plan','story','reading','motion','stage']);A.update({i:a for i,(_,a) in rec.items()})
                    slots,_=SP.slots(author,M['samples_n']-1,{})
                    claims={k:dict(z,relation='engineering-assumption',evidence={'artifact':si}) for k,z in slots.items()}
                    ledger=dict(format=SP.NATIVE_FORMAT,context=C,reading=ri)
                    proof=dict(raw=rec['wind-author'][1],ledger=ledger,missing=[],expected=slots,claims=claims)
                    ws=['motion','air-spec','wind-author','wind-proof']
                    with patch.object(AW.PC,'exact',return_value=rec),patch.object(AWC,'approved_replay',return_value=proof),patch.object(SP,'ledger_inspect',return_value=proof):
                        rawwind,windproof=AW.derive(m,c,rec,ws,[],'wind-source')
                        self.assertEqual(W.exact_json(rawwind,'actual numeric wind'),WW.raw_wind(M,spec,author))
                        scope=windproof['source_wind_transition_scope'];self.assertEqual(scope['source_projection'],sc);self.assertFalse(scope['physical_verified']);self.assertFalse(scope['acoustic_silence_verified']);self.assertEqual(scope['events'],[])
                        for mutation in ('foreign-reading','source-pin','wrong-clock','missing-reader'):
                            q=copy.deepcopy(proof)
                            if mutation=='foreign-reading':q['ledger']['reading']=au
                            elif mutation=='source-pin':q['ledger']['context']['story']['sha256']='f'*64
                            elif mutation=='missing-reader':q['ledger'].pop('reading')
                            else:
                                other=copy.deepcopy(author);other['motion_sha256']='f'*64
                                saved=rec['wind-author'];put('wind-author','data',other)
                            with patch.object(SP,'ledger_inspect',return_value=q):
                                self.assertRaises(ValueError,AW.derive,m,c,rec,ws,[],'wind-source')
                            if mutation=='wrong-clock':rec['wind-author']=saved;saved[0].write_bytes(W.canon(author)+b'\n')
                    # Explicitly authored steady fields do not assert source
                    # silence or physical force even in quiet scenes.


                    # Legacy direct global source path cannot replace exact local ancestry.
                    refs={'parents':[dict(id=i) for i in selected]}
                    self.assertRaises(ValueError,SP.context,{'context':C},rec,refs,native_story=True)
                    foreign=next(u['id'] for u in src['units'] if u['id'] not in units);self.assertNotIn(foreign,first)
                    # Actual source-ledger context path, independent upstream
                    # gate standing mocked explicitly. Global evidence stays
                    # selected while exact native local clock is rederived.
                    packet=dict(context=C,reading=ri,project_identity='inert-control');ledger={'parents':[dict(id=i) for i in selected+['reading']]}
                    with patch.object(SN,'source_gate',return_value=[{'verdict':'PASS'}]),patch.object(SN,'reading_gate',return_value=[{'verdict':'PASS'}]):
                        rid,projection=SP.native_context(c,m,rec,ledger,packet);self.assertEqual(rid,'reading');self.assertEqual(projection['story'],P['source']);self.assertRaises(ValueError,SP.native_context,c,m,rec,{'parents':ledger['parents'][:-1]},packet)
                    # Actual art source reference helper used by derive;
                    # exact original authorized raw root not projection bytes.
                    rqpin=put('request','background-layout-authoring-request',req,selected);A['request']=rec['request'][1];put('layout','background-layout',{'format':'background-layout-1'},['request']);A['layout']=rec['layout'][1]
                    proof={'ledger':{'source_projection':req['source_projection'],'context':req['context']}};unit=r['source_units'][0];actual=EJ.local_original_art_reference(m,rec,'layout',proof,'request',au,NLA.data(rec,'authority'),unit);self.assertEqual(actual,[SP.pin(rec['raw'][1])]);self.assertRaises(ValueError,EJ.local_original_art_reference,m,rec,'layout',proof,'request',au,NLA.data(rec,'authority'),foreign)
                    alias=NLA.data(rec,'authority');alias['source']=si;self.assertRaises(ValueError,EJ.local_original_art_reference,m,rec,'layout',proof,'request',au,alias,unit)
                    for fault in ('source','scene-clock','unit','runtime','authority','draft','producer'):
                        bad=copy.deepcopy(req['source_projection']);bad['story']=P['source'];old=copy.deepcopy(rec['authority'][1]);oldp=stages[0]['run'][:]
                        if fault=='source':bad['source']['sha256']='f'*64
                        elif fault=='scene-clock':bad['global_native_range'][1]+=1
                        elif fault=='unit':bad['source_units'].append(foreign)
                        elif fault=='runtime':bad['runtime']['fp']='e'*64
                        if fault in ('source','scene-clock','unit','runtime'):
                            with self.subTest(fault=fault):self.assertRaises(ValueError,SP.local_context,{'context':C},rec,refs,bad)
                        elif fault=='producer':
                            stages[0]['run']=['{py}','fake.py','fake'];self.assertRaises(ValueError,NLA.request,m,c,rec,selected,[]);stages[0]['run']=oldp
                        elif fault=='draft':
                            rec['authority'][1]['draft']=True;self.assertRaises(ValueError,NLA.request,m,c,rec,selected,[]);rec['authority'][1]['draft']=False
                        else:
                            rec['authority'][1]['kind']='original-story-source-record';self.assertRaises(ValueError,NLA.request,m,c,rec,selected,[]);rec['authority'][1]['kind']=old['kind']
    def test_exact_static_local_layout_roles(self):
        from studio import run as RUN
        stages=[dict(id='authority',run=['{py}',SA.WORKER,SA.SOURCE],inputs=['raw','story','reading'],makes=[SA.declaration(SA.SOURCE,'authority')]),dict(id='plan',run=['{py}',OP.WORKER,OP.MODE],inputs=['runtime'],makes=[OP.declaration('plan')]),dict(id='stage',run=['{py}',OG.WORKER,OG.STAGE],inputs=['plan','layout','runtime-stage'],makes=[OG.declaration(OG.STAGE,'stage')])]
        for k,i in [('story-source','story'),('motion','motion'),('camera','camera'),('picture-plan','picture'),('world-directives','directives')]:stages.append(dict(id=i,makes=[dict(id=i,kind=k,path=i+'.json')]))
        ids=[o['id'] for st in stages for o in st['makes']];st=dict(id='nla',run=['{py}',NLA.WORKER,NLA.REQUEST],needs=[x['id'] for x in stages],inputs=ids,makes=[NLA.declaration(NLA.REQUEST,'nla')]);self.assertTrue(RUN.native_layout_source_inputs(st,stages,ids,ROOT))
        for fault in ('plan','stage','authority','origin','draft'):
            bad=copy.deepcopy(stages)
            if fault=='plan':bad[1]['run']=['{py}','other.py','other']
            elif fault=='stage':bad[2]['inputs'][0]='foreign-plan'
            elif fault=='authority':bad[0]['run']=['{py}','other.py','other']
            elif fault=='origin':bad[0]['makes'][0]['kind']='original-story-source-record'
            else:bad[1]['diagnostic']=True
            self.assertRaises(ValueError,RUN.native_layout_source_inputs,st,bad,ids,ROOT)
    def test_repeated_world_declared_paths(self):
        from studio import run as RUN,department_graph as DG,role_output as RO
        from world import approved_native_state_join as NJ,continuity_record as CR
        import json
        # Pure ordinary graph load: two typed plan declarations only, no
        # execution or approval. RUN catches the actual duplicate output path.
        with tempfile.TemporaryDirectory() as d:
            h=Path(d);project=dict(name='world-scopes',fps=[24,48,60],stages=[])
            for x in ('a','b'):
                project['stages'].append(dict(id='plan-'+x,department='planning',run=['{py}','plan/schema.py'],makes=[dict(id='plan-'+x,kind='plan-2',path='plan-'+x+'.json')]))
                worker,dept,makes=DG.declaration(CR.SOURCE_REQUIREMENTS,'req-'+x,{'output_id':'req-'+x})
                project['stages'].append(dict(id='req-'+x,department=dept,run=['{py}',worker,CR.SOURCE_REQUIREMENTS],needs=['plan-'+x],inputs=['plan-'+x],makes=makes))
            path=h/'p.json';path.write_text(json.dumps(project))
            with self.assertRaises(RUN.Invalid) as e:RUN.load(path,h/'out')
            self.assertIn('same file',str(e.exception))
            for st in project['stages'][1::2]:
                o=st['makes'][0];o['path']=RO.scoped(o['id'],o['path'])
                self.assertEqual(RUN.coordinator_mode(st),CR.SOURCE_REQUIREMENTS)
            path.write_text(json.dumps(project));RUN.load(path,h/'out')
            for x in ('a','b'):
                _,_,out=DG.declaration(NJ.KIND,'join-'+x,{'output_id':'join-'+x,'scoped':True})
                self.assertEqual(out,[NJ.declaration('join-'+x,scoped=True)])
                st=dict(id='join-'+x,run=['{py}',NJ.WORKER,NJ.KIND],inputs=['role-'+str(i) for i in range(len(NJ.ROLES)+1)],makes=out)
                self.assertEqual(RUN.coordinator_mode(st),NJ.KIND)
                st['makes'][0]['path']=RO.scoped('foreign-'+x,NJ.PATH)
                self.assertRaises(ValueError,RUN.coordinator_mode,st)
            for mode,n,g in ((CR.SOURCE_REQUIREMENTS,1,0),(CR.APPROVED_LEDGER,2,0),(CR.APPROVED_AUTHOR,4,1),('approved-continuity-compile',5,0),('native-world-source-evidence',6,0),('approved-world-directives',5,1),('approved-world-compile',4,0),('approved-actor-state-plan',4,0),('approved-air-roster',4,0),('approved-air-spec',5,0),('approved-wind-source',4,0),('approved-wind-contract',5,0),('approved-wind-pin',6,0),('approved-wind-field',8,0),('air-model-calibration-request',7,0),('air-model-calibration',3,0)):
                if mode=='native-world-source-evidence':mode=RUN.NATIVE_WSP_MODE
                for x in ('a','b'):
                    i='out-'+x;worker,dept,out=DG.declaration(mode,i,{'output_id':i,'scoped':True})
                    st=dict(id=i,run=['{py}',worker,mode],inputs=['role-'+str(j) for j in range(n)],makes=out)
                    if g:st['guard_inputs']=['guard-'+str(j) for j in range(g)]
                    self.assertEqual(RUN.coordinator_mode(st),mode)
                    out[0]['path']=RO.scoped('foreign',DG.SINGLE[mode][3])
                    self.assertRaises(ValueError,RUN.coordinator_mode,st)
    def test_no_local_scope_before_tree(self):
        op=dict(id='ordinary-plan',run=['{py}',OP.WORKER,OP.MODE],makes=[OP.declaration('plan')]);m=NS(d={'artifacts':{'plan':{}}},_upstream=lambda i:set())
        with patch.object(SP.MA,'stage_scope',side_effect=SP.MA.Refused('no private scope')),patch.object(NLA.CW,'selected_tree',side_effect=AssertionError('unexpected private read')) as read:
            self.assertRaises(ValueError,NLA.stage,m,ROOT,{'stages':[op]},['plan'],[],None,NLA.declaration(NLA.REQUEST,'x'),mode=NLA.REQUEST,code_only=False);read.assert_not_called()
            from world import approved_native_state_join as NJ,approved_continuity_compile as ACC,approved_world_directives as AWD
            self.assertRaises(ValueError,NJ.derive,m,ROOT,{'stages':[op]},['plan'],[]);read.assert_not_called()
            self.assertRaises(ValueError,ACC.derive,m,ROOT,{'stages':[op]},['plan'],[]);read.assert_not_called()
            self.assertRaises(ValueError,AWD.derive,m,ROOT,{'stages':[op]},['plan'],[]);read.assert_not_called()
            from world import approved_wind as AW,air_model_qualification as AQ
            self.assertRaises(ValueError,AW.stage_metadata,m,ROOT,{'stages':[op]},['plan'],[],None,AW.declaration('approved-wind-source','x'),mode='approved-wind-source',code_only=False);read.assert_not_called()
            self.assertRaises(ValueError,AQ.stage_metadata,m,ROOT,{'stages':[op]},['plan'],[],None,AQ.declaration(AQ.REQUEST,'x'),mode=AQ.REQUEST,code_only=False);read.assert_not_called()


if __name__=='__main__':unittest.main(verbosity=2)
