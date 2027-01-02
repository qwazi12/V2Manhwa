"""Numeric clocks, role pins and inert visual metadata. Not a suite.

No paths marked as pictures or clips are opened. All hashes describing
observations are synthetic data and never attest a real production.
"""
from fractions import Fraction
from film import scene_global_visual_admission as V
from studio.chapter_visual_requests import EVIDENCE_ROLES
from regress.source_fixture_helpers import pin
from regress.typed_actor_fixture import source_cases
from regress.typed_scene_fixture import A,B

def docpin(i,k,d,nl=True):return pin(i,k,V.W.sha(V.W.canon(d)+(b'\n' if nl else b'')))
def fixture(text,h,*,source_pair=None):
    args,ex=source_cases(text,h,include_departments=True,source_pair=source_pair);work,wp,_,_,_=args;S,R=ex['source'],ex['reading'];wp=docpin('source-work',V.M.KIND,work)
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
        qp=docpin(tag+'request','renderrequest',Q);C['request']=dict(request_id=qp['id'],request_sha256=qp['sha256'],request_fp=qp['fp']);cp=docpin(tag+'candidate',EVIDENCE_ROLES['candidate'],C);rp0=docpin(tag+'observed','rendered',rend);np=docpin(tag+'obligation',V.NOI.KIND,noi)
        locals.append(dict(scene=sid,pins=dict(runtime=pp,plan=pi,motion=mi,camera=ci,shots=sh,intent=np,rendered=rp0,binding=bp),runtime=rp,plan=P,motion=motion,camera=camera,shots=shots,intent=noi,rendered=rend,candidate=C,request=Q,clips=clips,candidate_pin=cp,request_pin=qp,binding=b))
    return S,R,work['source'],work['reading'],work,wp,locals
