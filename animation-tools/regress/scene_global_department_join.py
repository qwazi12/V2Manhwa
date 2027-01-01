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
def fixture(text,h):
    args,ex=source_cases(text,h,include_departments=True);work,wp,I,ip,scenes=args
    src,reading=ex['source'],ex['reading'];evs=[];views=[];sounds=[];records=[]
    intent=dict(format='audio-intent-1',narration='wordless',effects=True,reason='Explicit source numerical test; no sound')
    aip=docpin('global-audio-intent','audio-intent',intent)
    for i,x in enumerate(ex['departments']):
        P,pp,Z,sp,n,np,c,cp,d,dp,v,vp,m,mp=(x[k] for k in ('plan','plan_pin','stage','stage_pin','motion','motion_pin','camera','camera_pin','drawing','drawing_pin','view','view_pin','metric','metric_pin'))
        P.update(production_release=False,physical_state_verified=False)
        # Pure fixture upstream helper used a placeholder pin digest. Bind
        # exact actual numerical candidate bytes consistently through the
        # diagnostic role references; no claimed current manifest witness.
        old=np;np={**old,'sha256':G.W.sha(G.W.canon(n)+b'\n')}
        assert d['motion_candidate']==v['native']==c['native']==old
        d['motion_candidate']=v['native']=c['native']=np
        # All actual geometry/camera/actor data remains unchanged.
        rigs={q['skeleton']:x['rig_bytes'][q['id']] for q in Z['stage']['people']}
        e=EI.source_inputs(P,pp,Z,sp,m,mp);ep=docpin('env'+str(i),EI.KIND,e)
        vv=EV.prepare(e,ep,c,cp,n,np,P,Z,m);evp=docpin('env-view'+str(i),EV.KIND,vv);evs.append((ep,e));views.append((evp,vv))
        sw=SW.scope(src,reading,P,pp,Z,sp,m,mp,intent);sw.update(global_audio_intent_pin=aip,local_narrator_timing_pin=None)
        swp=docpin('sound'+str(i),SW.KIND,sw);sounds.append((swp,sw))
        phys=PW.scope(P,pp,Z,sp,n,np,m,mp,rigs,G.W.MODEL.read_bytes());php=docpin('physical'+str(i),PW.KIND,phys)
        ds=dict(plan=P,stage=Z,motion=n,camera_world=c,actor_drawing=d,environment_views=vv,sound=sw,physical=phys,actor_view=v)
        ps=dict(plan=pp,stage=sp,motion=np,camera_world=cp,actor_drawing=dp,environment_views=evp,sound=swp,physical=php,actor_view=vp)
        j=G.J.scope(ds,ps);jp=docpin('join'+str(i),G.J.KIND,j);records.append((jp,j,pp,P))
    actor=AG.prepare(*args);ap=docpin('global-actor',AG.KIND,actor)
    env=ER.scope(work,wp,src,reading,evs,views);enp=docpin('global-env',ER.KIND,env)
    sound=G.SR.scope(src,reading,work['source'],work['reading'],sounds);sp=docpin('global-sound',G.SR.KIND,sound)
    acoustic=G.AC.work(src,reading,sound,sp);acp=docpin('global-acoustic',G.AC.KIND,acoustic)
    return [work,wp,records,sound,sp,actor,ap,env,enp,acoustic,acp]
class Tests(unittest.TestCase):
    def test_two_complete_source_contexts(self):
        with tempfile.TemporaryDirectory() as t:
            for i,text in enumerate((A,B)):
                h=Path(t)/str(i);h.mkdir();q=fixture(text,h);d=G.scope(*q)
                self.assertEqual(len(d['scenes']),2);self.assertFalse(d['production_ready']);self.assertFalse(d['production_release']);self.assertEqual(d['global_audio_samples'],q[3]['global_samples']);self.assertEqual(set(d['global_delivery']),{'24','48','60'})
                self.assertEqual(d['scenes'][0]['global_native_range'][0],0);self.assertGreater(d['scenes'][1]['global_native_range'][0],0)
                self.assertEqual(G.scope(*q),d)
                for fault in ('omitted','reorder','foreign_scene','source','metric','clock','actor','environment','sound','acoustic','tail','packet','unbound_packet','visibility','old_join','promoted'):
                    # Copy only affected metadata to avoid duplicating huge
                    # actual projected numerical geometry for unrelated tests.
                    r=q.copy()
                    if fault=='omitted':r[2]=r[2][:-1]
                    elif fault=='reorder':r[2]=list(reversed(r[2]))
                    elif fault=='foreign_scene':
                        rr=r[2].copy();jp,j,pp,p=rr[0];rr[0]=(jp,{**j,'scene':'foreign'},pp,p);r[2]=rr
                    elif fault in ('source','clock','actor','environment','sound','acoustic','tail','packet','unbound_packet'):
                        ix={'source':3,'clock':3,'actor':5,'environment':7,'sound':3,'acoustic':9,'tail':9,'packet':9,'unbound_packet':9}[fault]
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
                    elif fault=='metric':r[1]={**r[1],'id':'foreign'}
                    else:
                        rr=r[2].copy();jp,j,pp,p=rr[0];j=copy.copy(j)
                        if fault=='visibility':j['actual_visibility_verified']=True
                        elif fault=='old_join':j['format']=G.J.KIND+'-1'
                        elif fault=='promoted':j['production_ready']=True
                        rr[0]=(jp,j,pp,p);r[2]=rr
                    with self.subTest(fault=fault):self.assertRaises(ValueError,G.scope,*r)
    def test_private_read_refused(self):
        with patch.object(G.MA,'active',side_effect=G.MA.Refused('no owner scope')),patch.object(G.PC,'exact') as read,patch.object(G.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=G.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(G.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):G.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        from studio import run as RUN,department_graph as DG,studio_app as APP,media_authority as MA,scene_runtime_receipts as RR
        for count in (1,2,3):
            ids=['m','s','a','e','ac']+['join'+str(i) for i in range(count)]
            st=dict(id='global',run=['{py}',G.WORKER,G.MODE],inputs=ids,makes=[G.declaration('o')],diagnostic=True)
            self.assertEqual(RUN.coordinator_mode(st),G.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(G.MODE,RUN.PRIVATE_GATE_READ_MODES)
            self.assertEqual(DG.declaration(G.MODE,'stage',{'output_id':'o'})[2],st['makes'])
            self.assertEqual(MA.roster({'stages':[st]},['global'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],G.MODE)
            with self.assertRaisesRegex(ValueError,'exact signed private source read scope'):APP.verify_data_graph({'stages':[st]})
            kinds=[G.M.KIND,G.SR.KIND,G.ACTOR,G.ENV,G.AC.KIND]+[G.J.KIND]*count
            self.assertTrue(G.roles(kinds));self.assertFalse(G.roles(kinds[:-count]))
            d={i:{**pin(i,k),'draft':k!=G.M.KIND} for i,k in zip(ids,kinds)}
            guards=['src:'+G.WORKER,'src:studio/scene_runtime_receipts.py'];d.update({i:{**pin(i,'code'),'draft':False} for i in guards})
            rec={i:(None,a) for i,a in d.items()};b=b'exact inert receipt bytes';o=st['makes'][0]
            r=RR.build(G.MODE,True,o,b,rec,ids,guards);files={o['path']:{'sha256':G.W.sha(b),'bytes':len(b)}}
            self.assertTrue(RR.matches(st,r,files,r['selected'],r['guards'],d))
            self.assertFalse(RR.matches(st,{**r,'production_release':True},files,r['selected'],r['guards'],d))
            self.assertFalse(RR.matches(st,r,files,r['selected'][:-1],r['guards'],d))
            for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['extra']),dict(st,inputs=ids[:5])):self.assertRaises(ValueError,RUN.coordinator_mode,bad)
if __name__=='__main__':unittest.main(verbosity=2)
