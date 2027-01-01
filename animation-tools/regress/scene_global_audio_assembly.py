"""Pure global sample-addressed assembly controls; no audio or actual approval."""
import copy,sys,unittest,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import scene_global_audio_assembly as G,scene_local_effects_master as LM,local_audio_scope as LA,scene_local_audio_intent as I,sound_master as SM,scene_runtime_sound_roster as R
from motion import scene_local_metric as L,scene_runtime as RT,worker as W
from regress.scene_runtime_sound_roster import records,A,B
from regress.scene_local_metric import case
from regress.scene_intrinsic_binding import pin
def fixture(text,h,spoken):
    x=records(text,h,spoken);src,rd,sp,rp,rows,timing=x;roster=R.scope(*x);out=[]
    S=R.S.SA.compile(src,rd)
    for n,s in enumerate(S['scenes']):
        p=h/('m'+str(n));p.mkdir();args=case(text,p,scene_index=n,source_pair=(src,rd));z=L.numeric(*args);w=args[2];wp=pin('work',RT.M.KIND);mp=pin('metric'+str(n),L.RETURN)
        met=dict(format=L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=w['source_event'],proof=z,physical_state_verified=False,physical_support_verified=False,production_release=False)
        r=RT.source_plan(src,rd,w,wp,met,mp);r['source']=sp;r['reading']=rp
        plan=dict(format=RT.rules(RT.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=r,production_release=False,physical_state_verified=False);pp=pin('runtime'+str(n),RT.PLAN)
        intent=I.scope(src,rd,plan,pp,rows[n][1]['global_audio_intent'],roster['global_audio_intent']);ip=pin('local'+str(n),I.KIND);N=intent['local_samples'][1]
        refs={k:dict(id=k+str(n),version=1,fingerprint='b'*64,sha256='a'*64) for k in SM.BASE};refs['audio_intent']=G.oldpin(ip);e=pin('effects'+str(n),'sound-worker-pcm');motion=pin('motion'+str(n),'motion')
        refs['effects']=G.oldpin(e);refs['motion']=G.oldpin(motion)
        # Inert descriptor-shaped data only; not evidence of actual source,
        # PCM, approved media or a listening event.
        D=dict(format=SM.FORMAT,version=SM.VERSION,authority='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE',roles=refs,local_audio_scope=LA.marker(intent),global_mix_authorized=False,clock=dict(sample_rate=48000,channels=2,samples_per_channel=N,rates=[24,48,60]),source_voice=None,voice_slots=[],pcm=dict(samples_per_channel=N,protected_samples=0,pcm_sha256=dict(effects='a'*64,mix='a'*64,voice='b'*64),peak=2),cue_scope=[] if spoken else [dict(id='cue',cause={'type':'contact','id':'example'},samples=[0,1],asset_pcm_sha256='c'*64)])
        doc=LM.scope(intent,ip,D,refs)
        out.append(dict(intent=intent,intent_pin=ip,master=doc,master_pin=pin('master'+str(n),LM.KIND),ordinary_plan=pin('plan'+str(n),'plan-2'),effects_pin=e,motion_pin=motion))
    narrator=np=None
    if spoken:
        np=pin('global-review',G.G.KIND);ap=pin('original-audio',G.G.AUDIO);N=roster['global_samples'][1]
        timing['reviewed_global']=np
        narrator=dict(format=G.G.RULES,source_event=roster['source_event'],reviewed_global_original_clock=True,actual_pcm_identity_replayed=True,actual_mix_verified=False,retimed=False,production_blocking=True,production_release=False,gap_ownership=timing['source_timing']['gap_ownership'],original_audio=ap,independent_review=dict(original_pcm=dict(raw_sha256=ap['sha256'],pcm_sha256='c'*64,samples_per_channel=N,rate=48000,width=2,channels=1,duration=[N,48000])))
    return [roster,pin('roster',R.KIND),out,narrator,np,timing]
class Tests(unittest.TestCase):
    def test_two_actual_source_clocks(self):
        with tempfile.TemporaryDirectory() as td:
            for n,text in enumerate((A,B)):
                for spoken in (False,True):
                    h=Path(td)/f'{n}-{spoken}';h.mkdir();a=fixture(text,h,spoken);d=G.scope(*a)
                    self.assertEqual([x['destination_samples'] for x in d['local_effects']],[s['global_samples'] for s in a[0]['scenes']])
                    self.assertEqual(bool(d['original_narrator']),spoken);self.assertFalse(d['actual_pcm_written']);self.assertFalse(d['production_release']);self.assertIsNone(d['whole_master_pcm_sha256'])
                    for f in ('missing','duplicate','reordered','clock','foreign-source','local-voice','wrong-kind','cue-tail','cut-carry','narrator'):
                        q=copy.deepcopy(a);r=q[2];x=r[-1]
                        if f=='missing':r.pop()
                        elif f=='duplicate':r[1]=copy.deepcopy(r[0])
                        elif f=='reordered':r.reverse()
                        elif f=='clock':x['intent']['global_samples'][0]+=1
                        elif f=='foreign-source':x['intent']['source_event']='foreign'
                        elif f=='local-voice':x['master']['master']['source_voice']={'id':'foreign'}
                        elif f=='wrong-kind':x['master_pin']['kind']='sound-master'
                        elif f=='cue-tail':x['master']['master']['cue_scope']=[dict(id='bad',cause={},samples=[0,x['intent']['local_samples'][1]+1],asset_pcm_sha256='c'*64)]
                        elif f=='cut-carry':q[0]['cuts'][0]['tail_carry_authorized']=True
                        elif spoken:q[5]['reviewed_global']={**q[5]['reviewed_global'],'id':'foreign'}
                        else:q[3]={}
                        with self.subTest(f=f):self.assertRaises(ValueError,G.scope,*q)
                    if spoken:
                        q=copy.deepcopy(a);q[2][0]['master']['master']['cue_scope']=[dict(id='bad',cause={},samples=[0,1],asset_pcm_sha256='c'*64)];self.assertRaises(ValueError,G.scope,*q)
    def test_scalar_only(self):
        self.assertEqual(G.combine_sample((2,-1),(4,)),(6,3));self.assertEqual(G.combine_sample((2,-1),(4,5)),(6,4))
        self.assertEqual(G.combine_sample((0,0),(6,),protected=True),(6,6));self.assertEqual(G.combine_sample((-2,5)),(-2,5))
        for e,o,p in [((1,0),(4,),True),((32000,0),(2000,),False),((True,0),None,False),((0,0),(32767,),False)]:
            self.assertRaises(ValueError,G.combine_sample,e,o,protected=p)
    def test_no_scope(self):
        from types import SimpleNamespace as NS
        from unittest.mock import patch
        with patch.object(G.PC,'exact',side_effect=AssertionError('private source read')) as exact,patch.object(G.TREE,'selected_tree',side_effect=AssertionError('private source read')) as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=G.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
            self.assertEqual(G.gate(c)[0]['verdict'],'NEEDS REVIEW')
            self.assertRaises(ValueError,G.stage_metadata,None,None,None,[],[],None,G.declaration('x'),approved_media=True)
            exact.assert_not_called();tree.assert_not_called()
    def test_exact_diagnostic_route(self):
        from studio import run as RUN,department_graph as DG,media_authority as MA,studio_app as APP,scene_runtime_receipts as RR
        from unittest.mock import patch
        for n in (1,2):
            kinds=[R.KIND]+[I.KIND,LM.KIND]*n+([G.G.KIND] if n==2 else []);ids=['a'+str(i) for i in range(len(kinds))]
            st=dict(id='global-audio',run=['{py}',G.WORKER,G.MODE],inputs=ids,makes=[G.declaration('o')],diagnostic=True)
            self.assertEqual(RUN.coordinator_mode(st),G.MODE);self.assertTrue(RUN.media_stage(st));self.assertIn(G.MODE,RUN.PRIVATE_GATE_READ_MODES)
            self.assertEqual(DG.declaration(G.MODE,st['id'],{'output_id':'o'})[2],st['makes'])
            graph=dict(name='source',stages=[st]);self.assertEqual(MA.roster(graph,[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],G.MODE)
            with self.assertRaises(APP.Held):APP.verify_data_graph(graph)
            with tempfile.TemporaryDirectory() as td:
                path=Path(td)/'project.json';path.write_bytes(G.W.canon(graph))
                with patch.object(RUN,'load',side_effect=AssertionError('private input accessed')),patch.object(RUN,'_run',side_effect=AssertionError('unauthorized global assembly')):
                    for q in ({},{'approved_media':True},{'approved_media':True,'media_authorization':{}}):
                        report,status=RUN.run(path,quiet=True,**q);self.assertEqual(status,3);self.assertTrue(report['release']['blocked'])
            a={i:{**pin(i,k),'draft':k in (R.KIND,G.G.KIND)} for i,k in zip(ids,kinds)}
            guards=['src:'+G.WORKER,'src:studio/scene_runtime_receipts.py'];a.update({i:{**pin(i,'code'),'draft':False} for i in guards})
            rec={i:(None,v) for i,v in a.items()};raw=b'INERT METADATA';o=st['makes'][0]
            receipt=RR.build(G.MODE,True,o,raw,rec,ids,guards);files={o['path']:dict(sha256=G.W.sha(raw),bytes=len(raw))}
            self.assertTrue(RR.matches(st,receipt,files,receipt['selected'],receipt['guards'],a))
            for q in (dict(st,diagnostic=False),dict(st,guard_inputs=['foreign']),dict(st,inputs=ids[:2])):self.assertRaises(ValueError,RUN.coordinator_mode,q)
if __name__=='__main__':unittest.main(verbosity=2)
