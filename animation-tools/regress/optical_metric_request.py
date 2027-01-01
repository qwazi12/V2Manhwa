"""Two source-derived numerical layouts and disposable signed records only."""
import copy,os,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import native_light_authoring as NL,optical_metric_request as R,optical_metric_worker as MW0,native_environment_package as NEP
from regress.f6_motion import fixture,numeric_skeleton,S
from world import native_layout_authoring as NLA,environment_art_jobs as EJ,background_gate as BG,source_proof as SP,background_plan as B
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
from character.common import signed
import keys

class Tests(unittest.TestCase):
    def test_two_native_metric_source_cycles(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                base=Path(t).resolve();home=base/'project';home.mkdir();trust,people=keys.make(base/'keys',{'owner':'owner','reviewer':'reviewer'})
                m=Manifest(home/'manifest.json',project='native-light-fixture-'+str(k),trust=trust);project=dict(name=m.project,stages=[])
                P,_,St=fixture(k);paths={n:numeric_skeleton(base,n) for n in ('small','tall')}
                # Original synthetic numerical material assumptions only.
                for f in St['surfaces']:f['material']='fixture-stone' if not k else 'fixture-wood'
                for r in St['things']:r['material']='fixture-wood'
                M,C,why=S.solve_bundle(St,paths,width=160,height=120);self.assertIsNotNone(M,why)
                Pic=dict(format='picture-plan-2',size=[160,120],fps=[24,48,60],shots=[dict(id=q['id'],i=q['i']) for q in C['shots']])
                def put(i,kind,d,parents=(),draft=False):
                    path=str(Path('.store')/(i+'-stage')/'fixture-generation'/NL.declaration(i)['path']) if kind==NL.REQUEST else i+'.json';f=home/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(d if type(d) is bytes else W.canon(d)+b'\n');m.register(i,kind,path,parents=parents,draft=draft);return Ctx(ROOT,project,f,m=m,id=i)
                put('source','data',dict(format='fixture-source-root',text=P['source']))
                put('story','story-source',P['source'],['source']);put('plan','plan-2',P,['story']);put('source-record','original-story-source-record',dict(format='original-story-source-record-1',fixture=True),['story','plan'])
                put('stage','stage',St,['plan']);put('motion','motion',M,['stage']);put('camera','camera',C,['motion','stage']);put('picture','picture-plan',Pic,['motion','camera'])
                put('world-proof','world-source-evidence',dict(format='fixture-world-source-evidence',fixture=True),['source','plan','stage'])
                put('directives','world-directives',dict(format='world-directives-1',fixture=True),['plan','stage','world-proof'])
                source=['story','plan','stage','motion','camera','picture','directives','source-record']
                m.source('DISPOSABLE synthetic numerical source grant',True,people['owner'])
                loc=P['places'][0]['id'];materials={s['material'] for s in M['surfaces']}
                L=dict(format=B.LAYOUT,scene='fixture-scene',parents={k:BG.pin(m.d['artifacts'][i]) for k,i in (('motion','motion'),('camera','camera'),('plan','picture'))},
                    locations=[dict(id=loc,palette={mat:[80,90,100] for mat in materials},sky=None,states=[dict(i=i,id='fixture-day',weather='fixture-calm',lighting='fixture-daylight') for i in range(M['samples_n'])])],
                    objects=[dict(id=o['id'],location=loc,role='prop' if o['id'] in M['things'] else 'set-static') for o in M['objects']],
                    surface_materials={s['id']:s['material'] for s in M['surfaces']},anchors=[],shots=[dict(id=q['id'],location=loc) for q in C['shots']])
                # Actual layout authoring signatures on the existing request.
                # Only upstream actor/source standing is simulated, never
                # actual physical/visual measurements or owner keys.
                with patch.object(PC,'approved'):
                    def layout():
                        live,c,rec=CW.selected_tree(m,ROOT,project,source,[]);req=NLA.request(live,c,rec,source,[])
                        _,_,_,clock,units,first,shots,*_=NLA.numeric_context(live,c,rec,source,[])
                        put('layout-request',NLA.REQUEST,req,source)
                        u=min(first,key=lambda z:first[z]);text=units[u]['text'];expected,values=NLA.expected(L,clock.terminal_i,shots)
                        packet=dict(format=NLA.PACKET,request=PC.pin(m.d['artifacts']['layout-request']),author='owner',layout=L,
                                    claims=[dict(**x,relation='engineering-assumption',evidence=dict(artifact=req['context']['story'],unit=u,span=[0,len(text)],quote=text,method='author-choice',units=SP.field_units(key,values[key]),reason='explicit disposable fixture numeric layout; no real artwork')) for key,x in sorted(expected.items())])
                        m.record('layout-request',NLA.OWNER,'PASS',NLA.owner_evidence(packet),NLA.OWNER_RULE,by=people['owner'])
                        m.record('layout-request',NLA.REVIEW,'PASS',NLA.reviewer_evidence(packet),NLA.REVIEW_RULE,by=people['reviewer'])
                        live,c,rec=CW.selected_tree(m,ROOT,project,['layout-request'],[]);d=NLA.result(live,c,rec,['layout-request'],[])
                        put('layout-result',NLA.RESULT,d,['layout-request'])
                        ids=['motion','camera','picture','layout-request','layout-result'];live,c,rec=CW.selected_tree(m,ROOT,project,ids,[]);raw=EJ.layout_adopt(live,c,rec,ids,[])
                        return put('layout','background-layout',raw,ids)
                    old=layout();oldpin=PC.pin(m.d['artifacts']['layout']);oldraw=old.file.read_bytes()
                    from finish import cel_on_record as CEL
                    def pin(i):return PC.pin(m.d['artifacts'][i])
                    shot=C['shots'][0]['id'];clock=dict(rate='24',shot=shot,i=0)
                    def geometry():
                        # Explicit synthetic source-art metadata ancestry.
                        # NLA actual signed layout/geometry is real; no pixels
                        # or independent art/actor metric witnesses supplied.
                        put('env-obs',EJ.KIND,dict(fixture=True),['layout'])
                        from world import environment_art_returns as EAR
                        put('plate-observation',EAR.OBS,dict(fixture=True),['env-obs'])
                        put('plate','plate',dict(fixture=True),['layout','plate-observation'])
                        put('catalog','background-plate-catalog',dict(fixture=True),['layout','plate'])
                        put('background-proof','background-observation',dict(fixture=True),['layout','catalog'])
                        from render import request as RQ
                        q=dict(inputs={'layerplan':RQ._name(m,'picture'),'camera':RQ._name(m,'camera')},rates={'24':{'frames':[{'shot':shot,'i':0,'n':0}]}})
                        path=home/'rq.json';path.write_bytes(W.canon(q)+b'\n');m.register('rq','renderrequest',path.name,parents=['motion','camera','picture'],guard_parents=['background-proof'])
                        put('package',MW0.ER.KIND,dict(format=NEP.FORMAT,inputs={'renderrequest':pin('rq')}),['rq','layout','catalog'])
                        raw=dict(id='raw-layer',kind=MW0.EV.RAW_KIND,path='optical-metric/raw-layer.png',fps=24,shot=shot,frames=[0,0],logical=MW0.EV.BACKGROUND)
                        f=home/'raw-layer-metadata.json';f.write_bytes(W.canon({'fixture':True})+b'\n');m.register('raw-layer',MW0.EV.RAW_KIND,f.name,parents=['rq','package'],shot=shot,frames=[0,0])
                        return raw
                    raw=geometry()
                    def out(id,mode,logical):return dict(id=id,kind=mode,path=f'optical-metric/{id}.json',fps=24,shot=shot,frames=[0,0],logical=logical)
                    env_ids=['rq','package','raw-layer'];eo=out('measurement',MW0.EV.OBS_KIND,MW0.EV.BACKGROUND);oldpins=[pin(i) for i in env_ids]
                    detached=dict(format=MW0.INTENT+'-1',mode=MW0.EV.OBS_KIND,output=eo,inputs=oldpins,document={},owner=None,reviewer=None)
                    for role in ('owner','reviewer'):detached[role]=signed(MW0.facts(m,detached,role),people[role],'2027-01-01T00:00:00Z',uuid.uuid4().hex)
                    MW0.OP.signatures(m,detached,MW0.facts)
                    put('legacy-late-metric-root',MW0.INTENT,detached);self.assertFalse(m.source_ok())
                    m.source('DISPOSABLE regrant after late metric root',True,people['owner']);current=layout()
                    self.assertEqual(current.file.read_bytes(),oldraw);self.assertNotEqual(pin('layout'),oldpin)
                    raw=geometry();newpins=[pin(i) for i in env_ids];self.assertNotEqual(oldpins,newpins)
                    self.assertNotEqual(oldpins[0]['fp'],newpins[0]['fp'])
                    with self.assertRaises(ValueError):MW0.intent_shape(detached,MW0.EV.OBS_KIND,eo,newpins)
                    project['stages'].append(dict(id='raw-layer-stage',run=['{py}',MW0.WORKER,MW0.EV.RAW_KIND],inputs=['rq','package'],makes=[raw]))
                    # Metadata-only exact actor work source roster: no actual
                    # returned cel, geometry observation or private raster.
                    body=dict(actor='fixture',side='C',part='head',layer='fixture.head')
                    job=dict(body,id=PC.digest(body),uses=[dict(rate='24',frame=0,i=0,shot=shot)])
                    numeric=dict(format=CEL.JOBS,version=CEL.RULES,inputs={},shots={},painter_model={},packs={},jobs=[job],authority='DIAGNOSTIC_NUMERIC_GUIDE_ONLY',production_eligible=False,provider_authorized=False,limitations=['native motion/camera artistic and physical approval not asserted','source shot reference and unseen material must be independently reviewed','legacy whole-actor art_worker request is not a native part-cel adapter'])
                    put('jobs',PC.JOB_KIND,PC.recipe(numeric,[pin('picture')],[]),['picture'])
                    f=home/'cel-metadata.json';f.write_bytes(W.canon({'fixture':True})+b'\n');m.register('cel',PC.CEL_KIND,f.name,parents=['jobs'],draws=dict(actor='fixture',side='C',part='head',item=job['id']))
                    put('returns',PC.RETURN_KIND,dict(format=PC.RETURN_FORMAT,version=PC.RULES,job_set=pin('jobs'),returns=[dict(job=job['id'],cel=pin('cel'))],art_approved=False,production_release=False),['jobs','cel'])
                    put('actor-raster','bloodshot-raster',dict(fixture=True),['rq','cel','returns'])
                    co=out('coverage',MW0.N.COVER,'fixture.head');do=out('depth',MW0.N.DEPTH,'fixture.head')
                    from render import optical_metric_proof as OMP
                    # Registered numerical reference scope only. No actual
                    # acquisition/observer standing or calibrated mesh asserted.
                    reference=dict(format=OMP.REFERENCE+'-1',request=pin('rq'),package=pin('package'),raster=pin('actor-raster'),cel=pin('cel'),plan=pin('picture'),camera=pin('camera'),clock=dict(fps=24,shot=shot,i=0,frame=0),layer='fixture.head',vertices=[],triangles=[],views=[],measurements=[],capability='fixture-unmeasured',owner=None,reviewer=None)
                    refparents=['rq','package','actor-raster','cel','picture','camera']
                    put('reference',OMP.REFERENCE,reference,refparents)
                    cov_ids=['rq','actor-raster','picture','package','reference'];depth_ids=['rq','actor-raster','coverage','package','reference']
                    for selected,target in ((env_ids,eo),(cov_ids,co),(depth_ids,do)):
                        mode=target['kind'];ro=R.declaration(target['id']+'-request',24,shot,0,target['logical'])
                        request_id=ro['id'];project['stages'] += [dict(id=request_id+'-stage',run=['{py}',R.WORKER,R.KIND],inputs=selected,makes=[ro]),dict(id=target['id']+'-stage',run=['{py}',MW0.WORKER,mode],inputs=[*selected,request_id],makes=[target])]
                        # Each actually selected and re-registered foreign reference
                        # retains the same pose/layer/tick except its exact
                        # source pin or exported frame. Prior request checked
                        # only package/request and native tick, so these passed.
                        if mode==MW0.N.COVER:
                            for field in ('raster','cel','plan','camera','clock'):
                                foreign=copy.deepcopy(reference)
                                if field=='clock':foreign[field]['frame']=1
                                else:foreign[field]['fp']='1'*64
                                put('reference',OMP.REFERENCE,foreign,refparents)
                                lm,lc,lr=CW.selected_tree(m,ROOT,project,selected,[])
                                with self.assertRaisesRegex(ValueError,'foreign exact calibrated actor pose/frame'):
                                    R.context(lm,lc,lr,selected,[],ro)
                            put('reference',OMP.REFERENCE,reference,refparents)
                        source_before=copy.deepcopy(m.d['source']);output=home/'.staging'/('fixture-'+str(os.getpid()))/(request_id+'-1');output.mkdir(parents=True)
                        from studio import run as RUN,department_graph as DG,lineage as LIN,studio_app as APP,policy as PL
                        import gateset as GS
                        actual=project['stages'][-2]
                        ww,dd,decls=DG.declaration(R.KIND,actual['id'],dict(output_id=request_id,fps=24,shot=shot,i=0,logical=target['logical']))
                        self.assertEqual((ww,decls),(R.WORKER,[ro]));self.assertEqual(RUN.coordinator_mode(actual),R.KIND);self.assertFalse(RUN.media_stage(actual));self.assertTrue(APP.verify_data_graph({'stages':[actual]}))
                        with self.assertRaises(ValueError):RUN.coordinator_mode(dict(actual,diagnostic=True))
                        with patch.object(MW0.RPV,'decode_image',side_effect=AssertionError('no media decode in request')),patch.object(MW0,'expected_environment',side_effect=AssertionError('no pixels')),patch.object(MW0.OP.RW,'read_png',side_effect=AssertionError('no media')):
                            receipt=RUN.coordinator_call(R.KIND,m,project,selected,[],output,declared=ro)
                        pins=[pin(i) for i in selected];files={ro['path']:dict(sha256=receipt['output']['sha256'])}
                        self.assertTrue(LIN.optical_metric_request_matches(actual,receipt,files,pins,[]));bad=copy.deepcopy(receipt);bad['selected'][0]['id']='foreign'
                        self.assertFalse(LIN.optical_metric_request_matches(actual,bad,files,pins,[]))
                        self.assertEqual(PL.POLICY['human'][R.OWNER],'owner');self.assertEqual(PL.POLICY['human'][R.REVIEW],'reviewer')

                        path=home/ro['path'];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((output/ro['path']).read_bytes());m.register(request_id,R.KIND,ro['path'],parents=selected,shot=shot,frames=[0,0])
                        ctx=Ctx(ROOT,project,path,m=m,id=request_id);self.assertEqual(R.gate(ctx)[0]['verdict'],'PASS');self.assertEqual(GS.run_gates(m,request_id,PL.POLICY,ctx)['metric-request'],'PASS');self.assertEqual(m.d['source'],source_before);self.assertTrue(m.source_ok())
                        # Mutated consumer output still fails before any
                        # observer or source pixel read. Request is immutable.
                        consumer=project['stages'][-1]
                        for field,badvalue in (('logical','foreign-role'),('fps',48),('frames',[10,10])):
                            old_target=consumer['makes'][0];bad_target=copy.deepcopy(old_target);bad_target[field]=badvalue;consumer['makes']=[bad_target]
                            self.assertEqual(R.gate(ctx)[0]['verdict'],'FAIL')
                            consumer['makes']=[old_target]
                        allids=[*selected,request_id];packet=dict(format=R.PACKET,request=pin(request_id),output=target,document=dict(fixture_unmeasured=True))
                        def response():
                            ll,cc,rr=CW.selected_tree(m,ROOT,project,allids,[])
                            return R.response(ll,cc,rr,allids,target)
                        with self.assertRaises(PC.Hold):response()
                        m.record(request_id,R.OWNER,'PASS',R.owner_evidence(packet),R.OWNER_RULE,by=people['owner'])
                        m.record(request_id,R.REVIEW,'PASS',R.reviewer_evidence(packet),R.REVIEW_RULE,by=people['owner'])
                        with self.assertRaises(ValueError):response()
                        m.record(request_id,R.REVIEW,'PASS',R.reviewer_evidence(packet),R.REVIEW_RULE,by=people['reviewer'])
                        self.assertEqual(response(),packet['document'])
                        ll,cc,rr=CW.selected_tree(m,ROOT,project,[*allids,'legacy-late-metric-root'],[])
                        if mode==MW0.EV.OBS_KIND:
                            self.assertTrue(MW0.EV.metric_source_kind(ll,cc,rr,'package',{request_id}))
                            with self.assertRaises(ValueError):MW0.EV.metric_source_kind(ll,cc,rr,'package',{'legacy-late-metric-root'})
                        else:
                            MW0.N.metric_input_kind(ll,cc,rr,{'package'},{request_id})
                            with self.assertRaises(ValueError):MW0.N.metric_input_kind(ll,cc,rr,{'package'},{'legacy-late-metric-root'})

                        # Native import cannot replace the actual independent
                        # observer/receiver measurement by signed metadata.
                        with patch.object(MW0.MA,'active'),patch.object(MW0.Q.D,'verified_request',return_value=({'size':[160,120]},{})),patch.object(MW0,'expected_environment',side_effect=PC.Hold('fixture independent source metric unavailable')),patch.object(MW0,'actor_import',side_effect=PC.Hold('fixture independent actor observation unavailable')):
                            ll,cc,rr=CW.selected_tree(m,ROOT,project,allids,[])
                            with self.assertRaises(PC.Hold):MW0.derive(ll,cc,rr,allids,[],target)
                        bad=copy.deepcopy(packet);bad['request']['id']='foreign'
                        m.record(request_id,R.OWNER,'PASS',R.owner_evidence(bad),R.OWNER_RULE,by=people['owner']);m.record(request_id,R.REVIEW,'PASS',R.reviewer_evidence(bad),R.REVIEW_RULE,by=people['reviewer'])
                        with self.assertRaises(ValueError):response()
                        if mode==MW0.N.COVER:
                            f=home/'coverage-metadata.json';f.write_bytes(W.canon(dict(clock,request=pin('rq'),raster=pin('actor-raster'),cel=pin('cel'),plan=pin('picture'),layer='fixture.head'))+b'\n');m.register('coverage',MW0.N.COVER,f.name,parents=allids,shot=shot,frames=[0,0])
                    m.source('DISPOSABLE revoked exact source',False,people['owner']);self.assertEqual(R.gate(ctx)[0]['verdict'],'NEEDS REVIEW')
                    m.source('DISPOSABLE renewed exact source',True,people['owner']);self.assertEqual(R.gate(ctx)[0]['verdict'],'FAIL')
                    print('NATIVE METRIC SOURCE CYCLE',k,'3 current request modes, old source root stale',flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
