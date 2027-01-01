"""Canonical chapter panel source plus inert BGR/PTS metadata controls.
No actual image, audio, video, private panel file, provider or reviewer."""
import copy,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from film import scene_global_visual_admission as V,scene_global_visual_review as VR,scene_global_visual_master as VM
from regress.chapter_global_source_scope import numeric,G
from regress.scene_global_visual_admission import docpin,pin

def fixture(h,label,who,places,props,*,timed=False,details=False):
    args=numeric(h,label,who,places,props,timed=timed);cg=G.scope(*args);cg['scope_sha256']=V.X.sha({k:v for k,v in cg.items() if k!='scope_sha256'});sp=docpin('scope',G.KIND,cg);out=[]
    for ix,(a,x) in enumerate(zip(cg['scenes'],args[-1])):
        sid=a['scene'];lo,hi=a['global_native_range'];n=hi-lo;tag=f'{label}-local{ix}-';rp=x['runtime'];pp=a['runtime'];P=x['plan'];pi=a['plan']
        motion=dict(format='motion-3',hz=[240,1],samples_n=n+1,samples=[dict(i=i) for i in range(n+1)])
        camera=dict(format='camera-1',hz=[240,1],samples_n=n+1,width=1280,height=720,samples={q['local_shot']:[] for q in a['source_shots']})
        mi=docpin(tag+'motion','motion',motion);ci=docpin(tag+'camera','camera',camera)
        shots=dict(format='shots-1',shots=[dict(id=q['local_shot'],i=[10*k for k in q['local_frames']]) for q in a['source_shots']],narration=[],dialogue=[],local_audio_scope=dict(scene=sid,source_event=cg['source_event'],local_samples=[0,n*200],global_samples=[lo*200,hi*200],global_narration='spoken' if timed else 'wordless',local_voice_authorized=False));sh=docpin(tag+'shots','shot-plan',shots)
        noi=dict(format=V.NOI.RULES,authority='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT',production_release=False,roles=dict(plan=pi,motion=mi,picture=pin(tag+'picture','picture-plan')),rates={})
        b=dict(format=V.CAB.RULES,origin=cg['origin'],series=cg['series'],chapter=cg['chapter'],chapter_record=cg['chapter_record'],source_panels=a['source_panels'],scene=sid,plan=pi,runtime_plan=pp,source_event=cg['source_event'],work=cg['source_work'],global_frames=a['global_frames'],native_range=[0,n],source_units=a['source_units'],source_events=a['source_events'],production_release=False);bp=docpin(tag+'binding',V.CAB.KIND,b)
        canvas=[1280,720];Q=dict(size=canvas,inputs=dict(movement=mi,camera=ci,layerplan=noi['roles']['picture']),rates={});C=dict(format=V.RPO.FORMAT,authority=V.RPO.CA,size=canvas,rates={});rend=dict(format='rendered-2',rates={});clips={}
        for rate in V.RATES:
            r=str(rate);ticks=list(V.MotionClock.from_motion(motion).full_export(rate));rows=[];obs=[];fr=[]
            noi['rates'][r]=dict(fps=rate,frames=len(ticks),clock_sha256=V.PC.digest(ticks))
            for m,i in enumerate(ticks):
                shot=next(z['id'] for z in shots['shots'] if z['i'][0]<=i<z['i'][1]);pix=V.W.sha((tag+str(i)).encode());img=V.W.sha(('not-image'+tag+str(i)).encode());f=dict(n=m,i=i,shot=shot);fr.append(f);t=Fraction(m,rate)
                rows.append(dict(f,path=f'{r}/f{m}.png',time=[t.numerator,t.denominator],t_ns=m*10**9//rate,width=canvas[0],height=canvas[1],bytes=10,image_sha256=img,decoded_bgr_sha256=pix))
                obs.append(dict(format='parts-2',fps=[rate,1],frame=m,i=i,shot=shot,image=dict(sha256=img,width=canvas[0],height=canvas[1]),observed=dict(source='observer',receipt=dict(picture=img,pixels=pix))))
            Q['rates'][r]=dict(fps=[rate,1],frames_n=len(ticks),frames=fr);C['rates'][r]=rows;clip=pin(tag+'clip'+r,'video',V.W.sha((tag+r).encode()));path=tag+r+'.mov';clips[r]=dict(pin=clip,path=path);rend['rates'][r]=dict(video=dict(path=path,sha256=clip['sha256']),frames=obs)
        qp=docpin(tag+'request','renderrequest',Q);C['request']=dict(request_id=qp['id'],request_sha256=qp['sha256'],request_fp=qp['fp']);cp=docpin(tag+'candidate','bloodshot-render-candidate',C);rp0=docpin(tag+'observed','rendered',rend);np=docpin(tag+'obligation',V.NOI.KIND,noi)
        out.append(dict(scene=sid,pins=dict(runtime=pp,plan=pi,motion=mi,camera=ci,shots=sh,intent=np,rendered=rp0,binding=bp),runtime=rp,plan=P,motion=motion,camera=camera,shots=shots,intent=noi,rendered=rend,candidate=C,request=Q,clips=clips,candidate_pin=cp,request_pin=qp,binding=b))
    return (cg,sp,out,args) if details else (cg,sp,out)

class Tests(unittest.TestCase):
    def test_two_origin_distinct_chapter_numeric_visual_scopes(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();v=fixture(h,label,who,places,props);o=V.chapter_scope(*v);self.assertEqual(o['origin'],'canonical-chapter-panels');self.assertEqual(o['chapter_scope_sha256'],v[0]['scope_sha256']);self.assertEqual(o['source_work'],v[1]);self.assertFalse(o['whole_visual_reviewed']);self.assertFalse(o['actual_video_written']);self.assertEqual(o['canonical_panels'],v[0]['canonical_panels'])
                for r in (24,48,60):
                    self.assertEqual(o['rates'][str(r)]['frames'],v[0]['exports'][str(r)])
                    z=V.chapter_semantic_roster(o,r);self.assertEqual({q['source']['panel'] for q in z if q['kind']=='chapter-canonical-panel'},set(o['canonical_panels']));self.assertEqual({q['source']['event']['event'] for q in z if q['kind']=='chapter-source-event'},set(v[0]['source_events']))
                    bad=copy.deepcopy(o);bad['canonical_panels']=[];self.assertRaises(ValueError,V.chapter_semantic_roster,bad,r)
                    ap=docpin('visual-admission',V.KIND,o);cp=pin('visual-clip'+str(r),VM.CLIP);descriptor=VM.descriptor(o,ap,cp,r,dict(sha256=cp['sha256'],bytes=100),{},'a'*64);mp=docpin('visual-master'+str(r),VM.MASTER,descriptor)
                    u=VR.units(o,descriptor,ap,mp,cp);self.assertTrue(all(q['id'] in {x['id'] for x in u} for q in z));self.assertFalse(descriptor['visual_reviewed']);self.assertEqual(descriptor['chapter_record'],o['chapter_record'])
                    self.assertEqual([f for q in u if q['scope']['kind']=='whole-visual-scene' for f in q['scope']['frame_ids']],list(range(o['rates'][str(r)]['frames'])))
                for f in ('wrong-origin','wrong-panel','wrong-clock','missing','wrong-local-plan','foreign-runtime','wrong-side-identity','pixel-cross-rate','foreign-shot','foreign-grant'):
                    z=copy.deepcopy(v);cg,sp,local=z
                    if f=='wrong-origin':cg['origin']='original-typed-story'
                    elif f=='wrong-panel':cg['canonical_panels']=[]
                    elif f=='wrong-clock':cg['global_samples'][1]+=200
                    elif f=='missing':local.pop()
                    elif f=='wrong-local-plan':local[0]['pins']['plan']['id']='other'
                    elif f=='foreign-runtime':local[0]['runtime']['scope']['origin']='other'
                    elif f=='wrong-side-identity':local[0]['binding']['chapter_record']['id']='foreign'
                    elif f=='pixel-cross-rate':local[0]['candidate']['rates']['60'][0]['decoded_bgr_sha256']='8'*64
                    elif f=='foreign-shot':cg['scenes'][0]['source_shots'][0]['panels']=['foreign']
                    elif f=='foreign-grant':cg['source_event']='different'
                    if f in ('wrong-origin','wrong-panel','wrong-clock','foreign-shot','foreign-grant'):
                        cg['scope_sha256']=V.X.sha({k:x for k,x in cg.items() if k!='scope_sha256'});sp['sha256']=V.W.sha(V.W.canon(cg)+b'\n')
                    with self.subTest(f=f):self.assertRaises((ValueError,KeyError),V.chapter_scope,*z)
    def test_reviewed_timing_binding_preserved_in_actual_visual_metadata(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();cg,sp,ls=fixture(h,label,who,places,props,timed=True)
                v=V.chapter_scope(cg,sp,ls);self.assertEqual(v['narration_timing'],cg['narration_timing']);self.assertEqual(v['narration_clock_binding'],cg['narration_clock_binding']);self.assertFalse(v['original_narrator_clock_verified'])
                for x in V.RATES:self.assertEqual(v['rates'][str(x)]['frames'],cg['exports'][str(x)])
                bad=copy.deepcopy(ls);bad[0]['shots']['local_audio_scope']['global_narration']='wordless';self.assertRaises(ValueError,V.chapter_scope,cg,sp,bad)
if __name__=='__main__':unittest.main(verbosity=2)
