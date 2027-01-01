"""Two complete independently compared source contexts; actual four local
numeric native/camera/actor/environment/physical work, inert art descriptor
fixtures only, never enrolled approvals, media or provider execution."""
import sys,tempfile,unittest,copy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import scene_global_department_join as G
from assets import scene_actor_global_work as AG
from world import scene_environment_input as EI,scene_environment_views as EV,scene_environment_roster as ER
from finish import scene_runtime_sound as SW
from motion import scene_runtime_physical_work as PW
from regress.scene_actor_global_work import source_cases
from regress.scene_intrinsic_binding import pin
from regress.typed_story_scene_assembly import A,B

def docpin(i,k,d):return {**pin(i,k),'sha256':G.W.sha(G.W.canon(d)+b'\n')}
def fixture(text,h,single=None):
    if single:
        from regress import scene_actor_global_work as AGFIX
        with patch.object(AGFIX,'pair',return_value=single):args,ex=source_cases(text,h,include_departments=True)
    else:args,ex=source_cases(text,h,include_departments=True)
    work,wp,I,ip,scenes=args;src,reading=ex['source'],ex['reading']
    # Bind every test-only receipt to its actual canonical bytes. The
    # fixture source helper uses inert identity digests; physical roster
    # intentionally requires exact bytes even in pure numerical tests.
    work['source']={**work['source'],'sha256':G.W.sha(G.W.canon(src,ascii=False)+b'\n')}
    work['reading']={**work['reading'],'sha256':G.W.sha(G.W.canon(reading,ascii=False)+b'\n')}
    work=G.SA.seal({k:v for k,v in work.items() if k!='work_sha256'},'work_sha256')
    wp=docpin(wp['id'],G.M.KIND,work)
    evs=[];views=[];sounds=[];records=[];physical_inputs=[];actor_views=[]
    intent=dict(format='audio-intent-1',narration='wordless',effects=True,reason='Explicit source numerical test; no sound')
    aip=docpin('global-audio-intent','audio-intent',intent)
    for i,x in enumerate(ex['departments']):
        P0,pp0,Z0,sp0,n0,np0,c0,cp0,d0,dp0,v0,vp0,m0,mp0=(x[k] for k in ('plan','plan_pin','stage','stage_pin','motion','motion_pin','camera','camera_pin','drawing','drawing_pin','view','view_pin','metric','metric_pin'))
        m={**m0,'work':wp};mp=docpin(mp0['id'],mp0['kind'],m)
        P={**P0,'scope':G.RT.source_plan(src,reading,work,wp,m,mp),'production_release':False,'physical_state_verified':False};pp=docpin(pp0['id'],pp0['kind'],P)
        Z=G.RT.numeric_stage(P,pp,m,mp);sp=docpin(sp0['id'],sp0['kind'],Z)
        assert Z['stage']==Z0['stage'] and P['scope']['plan']==P0['scope']['plan']
        n={**n0,'plan':pp,'stage':sp,'metric_return':mp};np=docpin(np0['id'],np0['kind'],n)
        rigs={q['skeleton']:x['rig_bytes'][q['id']] for q in Z['stage']['people']}
        # Existing actual camera and actor guide numeric results came from
        # identical native samples and local stage. Rebind source pointers
        # only; independently remeasure F3 and all actual department scopes.
        c={**c0,'plan':pp,'stage':sp,'native':np};cp=docpin(cp0['id'],cp0['kind'],c)
        d=G.J.A.prepare(P,pp,Z,sp,n,np,work,wp,I,ip,x['assets']);dp=docpin(dp0['id'],dp0['kind'],d)
        v={**v0,'plan':pp,'stage':sp,'native':np,'drawing_work':dp,'camera_candidate':cp};vp=docpin(vp0['id'],vp0['kind'],v)
        actor_views.append((vp,v,dp,d))
        e=EI.source_inputs(P,pp,Z,sp,m,mp);ep=docpin('env'+str(i),EI.KIND,e)
        vv=EV.prepare(e,ep,c,cp,n,np,P,Z,m);evp=docpin('env-view'+str(i),EV.KIND,vv);evs.append((ep,e));views.append((evp,vv))
        sw=SW.scope(src,reading,P,pp,Z,sp,m,mp,intent);sw.update(global_audio_intent_pin=aip,local_narrator_timing_pin=None)
        swp=docpin('sound'+str(i),SW.KIND,sw);sounds.append((swp,sw))
        phys=PW.scope(P,pp,Z,sp,n,np,m,mp,rigs,G.W.MODEL.read_bytes());php=docpin('physical'+str(i),PW.KIND,phys)
        ds=dict(plan=P,stage=Z,motion=n,camera_world=c,actor_drawing=d,environment_views=vv,sound=sw,physical=phys,actor_view=v)
        ps=dict(plan=pp,stage=sp,motion=np,camera_world=cp,actor_drawing=dp,environment_views=evp,sound=swp,physical=php,actor_view=vp)
        j=G.J.scope(ds,ps);jp=docpin('join'+str(i),G.J.KIND,j);records.append((jp,j,pp,P,ds,ps))
        physical_inputs.append(dict(plan=P,plan_pin=pp,stage=Z,stage_pin=sp,candidate=n,candidate_pin=np,work=phys,work_pin=php))
    actor=AG.prepare(work,wp,I,ip,actor_views);ap=docpin('global-actor',AG.KIND,actor)
    env=ER.scope(work,wp,src,reading,evs,views);enp=docpin('global-env',ER.KIND,env)
    sound=G.SR.scope(src,reading,work['source'],work['reading'],sounds);sp=docpin('global-sound',G.SR.KIND,sound)
    acoustic=G.AC.work(src,reading,sound,sp);acp=docpin('global-acoustic',G.AC.KIND,acoustic)
    physical=G.GP.scope(src,reading,work,wp,physical_inputs);php=docpin('global-physics',G.GP.KIND,physical)
    return [work,wp,records,sound,sp,actor,ap,env,enp,acoustic,acp,physical,php]
class Tests(unittest.TestCase):
    def test_two_complete_source_contexts(self):
        with tempfile.TemporaryDirectory() as t:
            for i,text in enumerate((A,B)):
                h=Path(t)/str(i);h.mkdir();q=fixture(text,h);d=G.scope(*q)
                self.assertEqual(len(d['scenes']),2);self.assertFalse(d['production_ready']);self.assertFalse(d['production_release']);self.assertEqual(d['global_audio_samples'],q[3]['global_samples']);self.assertEqual(set(d['global_delivery']),{'24','48','60'})
                self.assertEqual(d['scenes'][0]['global_native_range'][0],0);self.assertGreater(d['scenes'][1]['global_native_range'][0],0)
                self.assertEqual(G.scope(*q),d)
                # Recompute join hash after planting exact independent review
                # faults. Old pure evaluator only checked holds non-empty
                # and all(empty required_work) vacuously passed.
                for fault in ('no-required-work','rewritten-holds','foreign-native-pin','foreign-camera-pin','missing-local-role','old-role-bytes'):
                    r=q.copy();rr=list(r[2]);jp,j,pp,p,docs,pins=rr[0];bad=copy.deepcopy(j);dd=docs.copy();ps=pins.copy()
                    if fault=='no-required-work':bad['required_work']=[]
                    elif fault=='rewritten-holds':bad['department_holds']={'motion':['fake hold']}
                    elif fault=='foreign-native-pin':bad['roles']['motion']={**bad['roles']['motion'],'id':'foreign-native'}
                    elif fault=='foreign-camera-pin':bad['roles']['camera_world']={**bad['roles']['camera_world'],'id':'foreign-camera'}
                    elif fault=='missing-local-role':dd.pop('physical')
                    elif fault=='old-role-bytes':dd['motion']={**dd['motion'],'holds':['forged native hold']}
                    jp=docpin(jp['id'],G.J.KIND,bad);rr[0]=(jp,bad,pp,p,dd,ps);r[2]=rr
                    with self.subTest(resealed=fault):self.assertRaises(ValueError,G.scope,*r)
                for fault in ('omitted','reorder','foreign_scene','source','metric','clock','actor','environment','sound','acoustic','tail','packet','unbound_packet','physics','physics_measurement','physics_contact','physics_action','visibility','old_join','promoted'):
                    # Copy only affected metadata to avoid duplicating huge
                    # actual projected numerical geometry for unrelated tests.
                    r=q.copy()
                    if fault=='omitted':r[2]=r[2][:-1]
                    elif fault=='reorder':r[2]=list(reversed(r[2]))
                    elif fault=='foreign_scene':
                        rr=r[2].copy();jp,j,pp,p,docs,pins=rr[0];rr[0]=(jp,{**j,'scene':'foreign'},pp,p,docs,pins);r[2]=rr
                    elif fault in ('source','clock','actor','environment','sound','acoustic','tail','packet','unbound_packet','physics','physics_measurement','physics_contact','physics_action'):
                        ix={'source':3,'clock':3,'actor':5,'environment':7,'sound':3,'acoustic':9,'tail':9,'packet':9,'unbound_packet':9,'physics':11,'physics_measurement':11,'physics_contact':11,'physics_action':11}[fault]
                        r[ix]=copy.deepcopy(r[ix])
                        if fault=='source':r[ix]['source_event']='foreign'
                        elif fault=='clock':r[ix]['global_samples'][1]+=1
                        elif fault=='actor':r[ix]['scenes'][0]['view_work']['id']='foreign'
                        elif fault=='environment':r[ix]['scenes'][0]['view_work']['id']='foreign'
                        elif fault=='sound':r[ix]['scenes'][0]['local_sound_work']['id']='foreign'
                        elif fault=='acoustic':r[ix]['source_roster']['id']='foreign'
                        elif fault=='tail':r[ix]['cross_cut_review'][0]['actual_tail']='invented'
                        elif fault=='packet':r[ix]['scenes'][0]['work_ids'].pop()
                        elif fault=='unbound_packet':r[ix]['packets'][0]['actual_acoustic_onset_sample']=0
                        elif fault=='physics':r[ix]['scenes'][0]['physical_work']['id']='foreign'
                        elif fault=='physics_measurement':r[ix]['physical_measurements_verified']=True
                        elif fault=='physics_contact':r[ix]['contacts'].pop()
                        elif fault=='physics_action':r[ix]['scenes'][0]['actions'][0]['physical_verified']=True
                    elif fault=='metric':r[1]={**r[1],'id':'foreign'}
                    else:
                        rr=r[2].copy();jp,j,pp,p,docs,pins=rr[0];j=copy.copy(j)
                        if fault=='visibility':j['actual_visibility_verified']=True
                        elif fault=='old_join':j['format']=G.J.KIND+'-1'
                        elif fault=='promoted':j['production_ready']=True
                        rr[0]=(jp,j,pp,p,docs,pins);r[2]=rr
                    with self.subTest(fault=fault):self.assertRaises(ValueError,G.scope,*r)
    def test_single_complete_source_context(self):
        from regress.scene_runtime_sound_roster import single_source
        with tempfile.TemporaryDirectory() as td:
            text,raw=single_source(0);q=fixture(text,Path(td),raw);d=G.scope(*q)
            self.assertEqual(len(d['scenes']),1);self.assertFalse(d['production_ready']);self.assertEqual(d['cuts'],[])
            self.assertEqual(q[9]['cross_cut_review'],[]);self.assertEqual(q[11]['editorial_cuts'],[])
            r=q.copy();r[2]=[];self.assertRaises(ValueError,G.scope,*r)
    def test_private_read_refused(self):
        with patch.object(G.MA,'active',side_effect=G.MA.Refused('no owner scope')),patch.object(G.PC,'exact') as read,patch.object(G.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=G.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(G.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):G.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        from studio import run as RUN,department_graph as DG,studio_app as APP,media_authority as MA,scene_runtime_receipts as RR
        for count in (1,2,3):
            ids=['m','s','a','e','ac','ph']+['join'+str(i) for i in range(count)]
            st=dict(id='global',run=['{py}',G.WORKER,G.MODE],inputs=ids,makes=[G.declaration('o')],diagnostic=True)
            self.assertEqual(RUN.coordinator_mode(st),G.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(G.MODE,RUN.PRIVATE_GATE_READ_MODES)
            self.assertEqual(DG.declaration(G.MODE,'stage',{'output_id':'o'})[2],st['makes'])
            self.assertEqual(MA.roster({'stages':[st]},['global'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],G.MODE)
            with self.assertRaisesRegex(ValueError,'exact signed private source read scope'):APP.verify_data_graph({'stages':[st]})
            kinds=[G.M.KIND,G.SR.KIND,G.ACTOR,G.ENV,G.AC.KIND,G.GP.KIND]+[G.J.KIND]*count
            self.assertTrue(G.roles(kinds));self.assertFalse(G.roles(kinds[:-count]))
            d={i:{**pin(i,k),'draft':k!=G.M.KIND} for i,k in zip(ids,kinds)}
            guards=['src:'+G.WORKER,'src:studio/scene_runtime_receipts.py'];d.update({i:{**pin(i,'code'),'draft':False} for i in guards})
            rec={i:(None,a) for i,a in d.items()};b=b'exact inert receipt bytes';o=st['makes'][0]
            r=RR.build(G.MODE,True,o,b,rec,ids,guards);files={o['path']:{'sha256':G.W.sha(b),'bytes':len(b)}}
            self.assertTrue(RR.matches(st,r,files,r['selected'],r['guards'],d))
            self.assertFalse(RR.matches(st,{**r,'production_release':True},files,r['selected'],r['guards'],d))
            self.assertFalse(RR.matches(st,r,files,r['selected'][:-1],r['guards'],d))
            for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['extra']),dict(st,inputs=ids[:6])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
if __name__=='__main__':unittest.main(verbosity=2)
