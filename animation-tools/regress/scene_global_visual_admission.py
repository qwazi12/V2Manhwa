"""Numerical source/clock and inert observation descriptor controls only.
No actual rendered media, provider, observer, key, production signature or
approval. Mocked record-shaped image hashes never grant real scope."""
import copy,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from film import scene_global_visual_admission as V
from regress.scene_actor_global_work import source_cases
from regress.typed_story_scene_assembly import A,B
from regress.scene_intrinsic_binding import pin

def docpin(i,k,d,nl=True):return pin(i,k,V.W.sha(V.W.canon(d)+(b'\n' if nl else b'')))
def fixture(text,h):
    args,ex=source_cases(text,h,include_departments=True);work,wp,_,_,_=args;S,R=ex['source'],ex['reading'];wp=docpin('source-work',V.M.KIND,work)
    assembly=V.SA.compile(S,R);jobs=V.J.compile(S,R,assembly);locals=[]
    for ix,(a,j,x) in enumerate(zip(assembly['scenes'],jobs['scenes'],ex['departments'])):
        sid=a['id'];lo,hi=j['window']['native_range'];n=hi-lo;tag=f'local{ix}-'
        rp=dict(x['plan'],scope=dict(x['plan']['scope'],work=wp),production_release=False,physical_state_verified=False);pp=docpin(tag+'runtime',V.RT.PLAN,rp)
        P=a['plan'];pi=docpin(tag+'plan','plan-2',P,False)
        motion=x['motion']['motion'];camera=x['camera']['camera'];mi=docpin(tag+'motion','motion',motion);ci=docpin(tag+'camera','camera',camera)
        shots=dict(format='shots-1',shots=[dict(id=z['local_shot'],i=[z['window']['native_range'][0]-lo,z['window']['native_range'][1]-lo]) for z in assembly['global_shots'] if z['scene']==sid],narration=[],dialogue=[],local_audio_scope=dict(scene=sid,source_event=work['source_event'],local_samples=[0,n*200],global_samples=[lo*200,hi*200],global_narration='wordless',local_voice_authorized=False))
        sh=docpin(tag+'shots','shot-plan',shots)
        noi=dict(format=V.NOI.RULES,authority='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT',production_release=False,roles=dict(plan=pi,motion=mi,picture=pin(tag+'picture','picture-plan')),rates={})
        b=dict(format=V.AB.RULES,scene=sid,plan=pi,runtime_plan=pp,source_event=work['source_event'],work=wp,global_frames=a['global_frames'],native_range=[lo,hi],source_units=j['source_units'],source_events=j['source_events'],production_release=False)
        bp=docpin(tag+'binding',V.AB.KIND,b)
        canvas=[camera['width'],camera['height']]
        Q=dict(size=canvas,inputs=dict(movement=mi,camera=ci,layerplan=noi['roles']['picture']),rates={})
        C=dict(format=V.RPO.FORMAT,authority=V.RPO.CA,size=canvas,rates={})
        rend=dict(format='rendered-2',rates={});clips={}
        # These digest strings describe deterministic fake data, not images
        # nor signed observations, and are never registered as production.
        for rate in V.RATES:
            r=str(rate);ticks=list(V.MotionClock.from_motion(motion).full_export(rate));rows=[];obs=[];fr=[]
            noi['rates'][r]=dict(fps=rate,frames=len(ticks),clock_sha256=V.PC.digest(ticks))
            for m,i in enumerate(ticks):
                shot=next(z['id'] for z in shots['shots'] if z['i'][0]<=i<z['i'][1]);pix=V.W.sha((text+sid+str(i)).encode());img=V.W.sha(('not-image'+text+sid+str(i)).encode());f=dict(n=m,i=i,shot=shot);fr.append(f)
                t=Fraction(m,rate);rows.append(dict(f,path=f'{r}/f{m}.png',time=[t.numerator,t.denominator],t_ns=m*10**9//rate,width=canvas[0],height=canvas[1],bytes=10,image_sha256=img,decoded_bgr_sha256=pix))
                obs.append(dict(format='parts-2',fps=[rate,1],frame=m,i=i,shot=shot,image=dict(sha256=img,width=canvas[0],height=canvas[1]),observed=dict(source='observer',receipt=dict(picture=img,pixels=pix))))
            Q['rates'][r]=dict(fps=[rate,1],frames_n=len(ticks),frames=fr);C['rates'][r]=rows;clip=pin(tag+'clip'+r,'video',V.W.sha((text+sid+r).encode()));path=tag+r+'.mov';clips[r]=dict(pin=clip,path=path);rend['rates'][r]=dict(video=dict(path=path,sha256=clip['sha256']),frames=obs)
        qp=docpin(tag+'request','renderrequest',Q);C['request']=dict(request_id=qp['id'],request_sha256=qp['sha256'],request_fp=qp['fp']);cp=docpin(tag+'candidate','bloodshot-render-candidate',C);rp0=docpin(tag+'observed','rendered',rend);np=docpin(tag+'obligation',V.NOI.KIND,noi)
        locals.append(dict(scene=sid,pins=dict(runtime=pp,plan=pi,motion=mi,camera=ci,shots=sh,intent=np,rendered=rp0,binding=bp),runtime=rp,plan=P,motion=motion,camera=camera,shots=shots,intent=noi,rendered=rend,candidate=C,request=Q,clips=clips,candidate_pin=cp,request_pin=qp,binding=b))
    return S,R,work['source'],work['reading'],work,wp,locals

class Tests(unittest.TestCase):
    def test_two_source_global_visual_scope(self):
        with tempfile.TemporaryDirectory() as t:
            for ix,text in enumerate((A,B)):
                h=Path(t)/str(ix);h.mkdir();v=fixture(text,h);out=V.scope(*v)
                self.assertEqual(len(out['scenes']),2);self.assertFalse(out['actual_video_written']);self.assertFalse(out['whole_visual_reviewed']);self.assertFalse(out['production_release']);self.assertEqual(set(out['rates']),{'24','48','60'})
                self.assertGreaterEqual(len(out['cut_review']),1)
                if text==B:self.assertTrue(any(x['kind']=='source-recurrence' for x in out['cut_review']))
                for r in V.RATES:
                    hashes=[p for s in out['scenes'] for p in s['rates'][str(r)]['ordered_bgr_sha256']];frames=[(Fraction(n,r),Fraction(1,r),out['canvas'][0]*out['canvas'][1]*3,p) for n,p in enumerate(hashes)]
                    self.assertEqual(V.verify_decoded_rows(out,r,frames),V.hashrows(hashes))
                    for z in (frames[:-1],list(reversed(frames)),[frames[0],*frames[:-1]]):self.assertRaises(ValueError,V.verify_decoded_rows,out,r,z)
                    bad=frames.copy();a=bad[-1];bad[-1]=(a[0],a[1],a[2],'f'*64);self.assertRaises(ValueError,V.verify_decoded_rows,out,r,bad)
                for fault in ('missing','order','duplicate','source','clock','foreign-plan','same-byte-clip-id','wrong-clip','missing-rate','wrong-tick','wrong-observation','cross-rate','wrong-request','wrong-canvas','wrong-obligation','audio-marker'):
                    x=list(v);L=copy.deepcopy(v[-1]);x[-1]=L;q=L[1]
                    if fault=='missing':L.pop()
                    elif fault=='order':L.reverse()
                    elif fault=='duplicate':L.append(L[0])
                    elif fault=='source':q['binding']['source_event']='foreign'
                    elif fault=='clock':q['binding']['native_range'][0]+=10
                    elif fault=='foreign-plan':q['runtime']['scope']['scene']=L[0]['scene']
                    elif fault=='same-byte-clip-id':q['clips']['24']['pin']['id']=L[0]['clips']['24']['pin']['id']
                    elif fault=='wrong-clip':q['rendered']['rates']['24']['video']['sha256']='f'*64
                    elif fault=='missing-rate':q['clips'].pop('60')
                    elif fault=='wrong-tick':q['candidate']['rates']['48'][0]['i']+=1
                    elif fault=='wrong-observation':q['rendered']['rates']['24']['frames'][0]['observed']['receipt']['pixels']='f'*64
                    elif fault=='cross-rate':
                        q['candidate']['rates']['48'][0]['decoded_bgr_sha256']='e'*64;q['rendered']['rates']['48']['frames'][0]['observed']['receipt']['pixels']='e'*64
                    elif fault=='wrong-request':q['candidate']['request']['request_fp']='f'*64
                    elif fault=='wrong-canvas':q['camera']['height']+=2
                    elif fault=='wrong-obligation':q['intent']['rates']['60']['frames']-=1
                    else:q['shots']['local_audio_scope']['global_samples'][0]+=200
                    with self.subTest(fault=fault):self.assertRaises(ValueError,V.scope,*x)
    def test_no_private_scope(self):
        c=NS(m=NS(d={'artifacts':{'test':dict(kind=V.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='test')
        with patch.object(V.MA,'active',side_effect=V.MA.Refused('no current private scope')),patch.object(V.PC,'exact',side_effect=AssertionError('private source read')) as read,patch.object(V.TREE,'selected_tree',side_effect=AssertionError('private selected scope read')) as tree:
            self.assertEqual(V.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,V.stage_metadata,None,None,None,[],[],None,{},approved_media=True);read.assert_not_called();tree.assert_not_called()
        self.assertTrue(V.roles([V.M.KIND,*V.LOCAL,'video','video','video']))
        self.assertFalse(V.roles([V.M.KIND,*V.LOCAL,'video','video']))
        self.assertFalse(V.roles([V.M.KIND,*V.LOCAL,'video','video','ordinary-prop-visual-video']))
if __name__=='__main__':unittest.main(verbosity=2)
