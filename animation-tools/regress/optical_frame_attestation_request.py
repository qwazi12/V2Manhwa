"""Two real unrelated numeric source worlds, disposable signatures and
simulated upstream media standing, never actual image/observer access."""
import sys,tempfile,unittest,copy,uuid,os
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import run as _bootstrap_runner
from render import optical_production as OP,optical_frame_attestation_request as FR,optical_physical_light as OPL
from regress.f6_motion import fixture,numeric_skeleton,S
from world import approved_native_state_join as NJ,source_proof as SP
from finish import production_cels as PC,production_cel_worker as CW
from manifest import Manifest
from gateset import Ctx
from motion import worker as W
from character.common import signed
import keys
class Tests(unittest.TestCase):
    def test_two_native_frame_source_cycles(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                base=Path(t).resolve();home=base/'project';home.mkdir();trust,people=keys.make(base/'keys',{'owner':'owner','reviewer':'reviewer','second':'owner'})
                m=Manifest(home/'manifest.json',project='opt-frame-fixture-'+str(k),trust=trust);project=dict(name=m.project,stages=[])
                p,_,stage=fixture(k);rigs={n:numeric_skeleton(base,n) for n in ('small','tall')};M,cam,why=S.solve_bundle(stage,rigs,width=160,height=120);self.assertIsNotNone(M,why)
                shot=cam['shots'][0]['id'];clock=dict(rate='24',n=0,i=0,shot=shot,time=[0,1],t_ns=0);scope=W.sha(W.canon(dict(clock=clock,body=k)))
                def put(i,kind,d,parents=(),guards=(),draft=False,scoped=False,path=None):
                    f=home/(path or i+'.json');f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(W.canon(d)+b'\n');m.register(i,kind,str(f.relative_to(home)),parents=parents,guard_parents=guards,draft=draft,**(dict(shot=shot,frames=[0,0]) if scoped else {}));return f
                def pin(i):return PC.pin(m.d['artifacts'][i])
                put('source','data',dict(format='fixture-original',text=p['source']));m.source('DISPOSABLE original numerical metadata test',True,people['owner'])
                put('story','story-source',p['source'],['source']);put('reading','story-reading',dict(fixture=True),['story']);put('plan','plan-2',p,['story','reading']);put('stage','stage',stage,['plan']);put('motion','motion',M,['stage','plan']);put('camera','camera',cam,['motion','stage','plan']);put('shots','shot-plan',dict(shots=cam['shots']),['motion','camera'])
                world_ids=['story','reading','plan','stage','motion']
                ids=['request','baseline','plan','shots','directive-evidence','depth','light','raw'];rawparents=['request','baseline','depth','directive-evidence','delivery'];o=FR.declaration('attestation',24,shot,0)
                out=dict(id='source-proof',kind=OP.SOURCE,path=OP.SOURCE_PATH)
                raw=dict(id='raw',kind=OP.RAW,path=f'production-optical-source-frames/raw-24-0.png',fps=24,shot=shot,frames=[0,0]);light=OPL.declaration(dict(id='light',kind=OPL.KIND,path='optical-light/light.json',fps=24,shot=shot,frames=[0,0],logical='all'))
                lightparents=['request','package','environment-observation','depth','camera','light-design','light-intent']
                project['stages']=[dict(id='raw-stage',run=['{py}','render/optical_production.py',OP.RAW],inputs=rawparents,makes=[raw]),dict(id='light-stage',run=['{py}',OPL.WORKER,OPL.KIND],inputs=lightparents,makes=[light]),dict(id='request-stage',run=['{py}',FR.WORKER,FR.KIND],inputs=ids,makes=[o]),dict(id='source-stage',run=['{py}','render/optical_production.py',OP.SOURCE],inputs=[*ids,o['id']],makes=[out])]
                def build():
                    doc=dict(format=SP.NATIVE_FORMAT,context={i:pin(i) for i in ('story','plan','stage','motion')},reading=pin('reading'),project_identity=m.source_scope()['identity']);put('directive-evidence',SP.KIND,doc,world_ids)
                    put('directives','world-directives',dict(fixture=True),['plan','stage','motion','directive-evidence'])
                    join=dict(format=NJ.RULES,current_source_event=m.d['source']['event'],authority='CURRENT_SOURCE_NATIVE_NUMERICAL_JOIN_ONLY',production_release=False,roles={**{i:pin(i) for i in ('reading','plan','stage','motion','camera','directives')},'source':pin('story')});put('join',NJ.KIND,join,[*world_ids,'camera','directives'])
                    def qpin(i):
                        a=pin(i);a['fingerprint']=a.pop('fp');return a
                    q=dict(inputs={'movement':qpin('motion'),'camera':qpin('camera')})
                    put('request','renderrequest',q,['motion','camera'],['join']);put('catalog','background-plate-catalog',dict(fixture=True),['request'])
                    put('background-raster','bloodshot-raster',dict(fixture=True),['request','catalog']);put('actor-raster','bloodshot-raster',dict(fixture=True),['request'])
                    baseline=dict(rates={'24':[dict(layers=[dict(id='background',raster=pin('background-raster')),dict(id='actor-part',raster=pin('actor-raster'))])]});put('baseline','bloodshotlayers',baseline,['request','background-raster','actor-raster'])
                    put('package',OPL.ER.KIND,dict(fixture=True),['request','catalog']);put('environment-observation',OPL.EV.KIND,dict(fixture=True),['request','package'])
                    nd=dict(request=pin('request'),rate='24',shot=shot,i=0,package=pin('package'),actors=[dict(layer='actor-part',raster=pin('actor-raster'))]);put('depth',OP.N.KIND,nd,['request','package','environment-observation','actor-raster'],scoped=True)
                    put('light-design',OPL.E.LIGHT,dict(fixture=True),['request']);put('light-intent',OPL.REQUEST,dict(fixture=True),['request']);put('light',OPL.KIND,dict(fixture=True),lightparents,scoped=True)
                    # No real PNG or content access: disposable metadata source.
                    put('delivery',OP.DELIVERY,dict(fixture=True),['source']);put('raw',OP.RAW,dict(fixture=True),rawparents,scoped=True)
                    return q
                # Actual current world/source grant/role lineage is checked.
                # Only upstream art, complete renderer numeric roster and
                # actual instrument/media standing are simulated.
                def frame(q):
                    return (q,dict(movement=M,xsheet={},layerplan={'layers':[{'id':'background','kind':'background'},{'id':'actor-part','kind':'part'}]}))
                def doc():
                    d=dict(format=OP.INTENT+'-1',**dict(zip(('request','baseline','plan','shots','world','occlusion'),[pin(i) for i in ids[:6]])),raw=pin('raw'),clock=clock,frame_scope_sha256=scope,baseline_frame_sha256='a'*64,approved_frame_sha256='b'*64,capability='not-enrolled',observer=None,owner=None,reviewer=None,authority='INDEPENDENT_APPROVED_NATIVE_OPTICAL_SOURCE_ONLY')
                    e={i:dict(clock=clock,requirement=i,frame_scope_sha256=scope,baseline_frame_sha256=d['baseline_frame_sha256'],approved_frame_sha256=d['approved_frame_sha256']) for i in OP.Q.SOURCE_UNITS};d['source_evidence']=[dict(id=i,scope_sha256=OP.B.digest(e[i]),verdict='PASS',evidence_sha256='c'*64) for i in sorted(e)]
                    return d
                q=build();old=doc()
                for role in ('owner','reviewer'):old[role]=signed(OP.observation_facts(m,old,role),people[role],'2027-01-01T00:00:00Z',uuid.uuid4().hex)
                OP.signatures(m,old,OP.observation_facts)
                put('late-detached',OP.INTENT,old);self.assertFalse(m.source_ok())
                m.source('DISPOSABLE regrant after late root',True,people['owner']);q=build();self.assertNotEqual(old['raw'],pin('raw'))
                with self.assertRaises(PC.Invalid):OP.source_shape(old,clock,*[pin(i) for i in ids[:5]],pin('depth'),pin('raw'),scope,old['approved_frame_sha256'])
                rows={('24',0):{**clock,'frame_scope_sha256':scope}}
                with patch.object(PC,'approved'),patch.object(OP.Q.D,'verified_request',return_value=frame(q)),patch.object(OP.Q,'expected',return_value=(rows,[])),patch.object(OP.P,'native'),patch.object(OP.RW,'read_png',side_effect=AssertionError('no pixel decode')):
                    live,c,rec=CW.selected_tree(m,R,project,ids,[]);d=FR.context(live,c,rec,ids,[],o);self.assertEqual(d['clock'],clock);self.assertFalse(d['independent_observer_verified'])
                    oldgrant=copy.deepcopy(m.d['source']);attempt=home/'.staging'/('fixture-'+str(os.getpid()))/'request-1';attempt.mkdir(parents=True)
                    self.assertFalse(FR.stage_metadata(None,None,None,None,None,None,None)['production_release'])
                    from studio import run as RUN,department_graph as DG,lineage as LIN,studio_app as APP,policy as PL
                    import gateset as GS
                    actual=project['stages'][2]
                    worker,dept,declared=DG.declaration(FR.KIND,actual['id'],dict(output_id=o['id'],fps=24,shot=shot,i=0))
                    self.assertEqual((worker,declared),(FR.WORKER,[o]));self.assertEqual(RUN.coordinator_mode(actual),FR.KIND);self.assertFalse(RUN.media_stage(actual));self.assertTrue(APP.verify_data_graph({'stages':[actual]}))
                    with self.assertRaises(ValueError):RUN.coordinator_mode(dict(actual,diagnostic=True))
                    receipt=RUN.coordinator_call(FR.KIND,m,project,ids,[],attempt,declared=o)
                    files={o['path']:dict(sha256=receipt['output']['sha256'])}
                    self.assertTrue(LIN.optical_frame_request_matches(actual,receipt,files,[pin(i) for i in ids],[]));badreceipt=copy.deepcopy(receipt);badreceipt['selected'][5]['id']='foreign'
                    self.assertFalse(LIN.optical_frame_request_matches(actual,badreceipt,files,[pin(i) for i in ids],[]))
                    self.assertFalse(receipt['production_release']);self.assertEqual(receipt['source_grant'],d['source_grant'])
                    f=home/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((attempt/o['path']).read_bytes());m.register('attestation',FR.KIND,o['path'],parents=ids,shot=shot,frames=[0,0]);ctx=Ctx(R,project,f,m=m,id='attestation')
                    self.assertTrue(m.source_ok());self.assertEqual(m.d['source'],oldgrant);self.assertEqual(FR.gate(ctx)[0]['verdict'],'PASS');self.assertEqual(GS.run_gates(m,'attestation',PL.POLICY,ctx)['frame-attestation-request'],'PASS')
                    project['stages'][-1]['inputs'][7]='foreign'
                    self.assertEqual(FR.gate(ctx)[0]['verdict'],'FAIL')
                    project['stages'][-1]['inputs'][7]='raw'
                    project['stages'][0]['makes'][0]['fps']=60
                    self.assertEqual(FR.gate(ctx)[0]['verdict'],'FAIL')
                    project['stages'][0]['makes'][0]['fps']=24
                    def resolve():
                        ll,cc,rr=CW.selected_tree(m,R,project,[*ids,'attestation'],[]);return FR.response(ll,cc,rr,'attestation',ids,out)
                    with self.assertRaises(PC.Hold):resolve()
                    packet=dict(format=FR.PACKET,request=pin('attestation'),output=out,document=doc())
                    m.record('attestation',FR.OWNER,'PASS',FR.owner_evidence(packet),FR.OWNER_RULE,by=people['owner']);m.record('attestation',FR.REVIEW,'PASS',FR.reviewer_evidence(packet),FR.REVIEW_RULE,by=people['reviewer']);self.assertEqual(resolve(),packet['document'])
                    with self.assertRaisesRegex(PC.Hold,'not enrolled'):OP._observer_measurement(resolve(),pin('raw'))
                    bad=copy.deepcopy(packet);bad['document']['clock']['i']=1
                    m.record('attestation',FR.OWNER,'PASS',FR.owner_evidence(bad),FR.OWNER_RULE,by=people['owner']);m.record('attestation',FR.REVIEW,'PASS',FR.reviewer_evidence(bad),FR.REVIEW_RULE,by=people['reviewer'])
                    with self.assertRaises(PC.Invalid):resolve()
                    m.record('attestation',FR.OWNER,'PASS',FR.owner_evidence(packet),FR.OWNER_RULE,by=people['second']);m.record('attestation',FR.REVIEW,'PASS',FR.reviewer_evidence(packet),FR.REVIEW_RULE,by=people['reviewer'])
                    with self.assertRaises(PC.Invalid):resolve()
                    m.source('DISPOSABLE revoke',False,people['owner'])
                    with self.assertRaises(PC.Hold):resolve()
                    self.assertEqual(FR.gate(ctx)[0]['verdict'],'NEEDS REVIEW')
                pre=FR.ROLES[:5];suffix=[FR.ROLES[5],FR.ROLES[6],FR.ROLES[7]]
                self.assertEqual(OP.source_roles(pre+suffix+[FR.KIND]),1);self.assertEqual(OP.source_roles(pre+suffix+[OP.INTENT]),1)
                with self.assertRaises(PC.Invalid):OP.source_roles(pre+[suffix[0]]*2+[suffix[1]]*2+[suffix[2]]*2+[FR.KIND,OP.INTENT])
                print('OPTICAL FRAME REQUEST',k,M['samples_n'],'source cycle reproduced, signed metadata only',flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
